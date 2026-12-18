"""Read models: load data once, hand plain values to the pure domain layer, shape the result."""

from collections import Counter
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import InvalidRequestError
from app.domain import insights as ins
from app.domain import rules
from app.domain.motivation import get_message
from app.models import Mood, Slip, Urge
from app.schemas import (
    CalendarDay,
    CompletionOut,
    DayItem,
    DayView,
    HabitOut,
    HabitSummary,
    InsightsOut,
    MessageOut,
    StreakOut,
    TriggerCount,
    WeekBar,
    WeekdayBar,
)
from app.services import habits as habit_svc

MAX_CALENDAR_DAYS = 400


def _specs(db: Session):
    return habit_svc.list_all(db)


def day_view(db: Session, day: date, today: date) -> DayView:
    rows = _specs(db)
    specs = [habit_svc.to_spec(h) for h in rows]
    logs = habit_svc.load_logs(db, until=max(day, today))
    urges = dict(db.execute(select(Urge.habit_id, func.count()).group_by(Urge.habit_id)).all())
    mood = db.get(Mood, day)

    visible = [(h, s) for h, s in zip(rows, specs, strict=True) if s.created_on <= day]
    items = []
    for h, s in visible:
        streak = rules.compute_streaks(logs, s, today)
        items.append(
            DayItem(
                habit=HabitOut.model_validate(h),
                value=rules.value_on(logs, s, day),
                done=rules.is_done(logs, s, day),
                progress=rules.progress(logs, s, day),
                scheduled=rules.is_scheduled(s, day),
                streak=StreakOut(current=streak.current, longest=streak.longest, at_risk=streak.at_risk),
                consistency_30d=rules.consistency(logs, s, today),
                milestone=rules.milestone_for(streak.current),
                money_saved=round(rules.money_saved(logs, s, today), 2),
                urges_beaten=urges.get(s.id, 0),
            )
        )

    comp = rules.day_completion([s for _, s in visible], logs, day)
    message = None
    if day == today:
        icon, text = get_message(specs, logs, today)
        message = MessageOut(icon=icon, text=text)
    return DayView(
        date=day,
        is_today=day == today,
        items=items,
        completion=CompletionOut(done=comp.done, total=comp.total, ratio=comp.ratio) if comp else None,
        mood=mood.value if mood else None,
        message=message,
    )


def calendar(db: Session, start: date, end: date, habit_id: str | None) -> list[CalendarDay]:
    if end < start:
        raise InvalidRequestError("end must not be before start")
    if (end - start).days + 1 > MAX_CALENDAR_DAYS:
        raise InvalidRequestError(f"Range is limited to {MAX_CALENDAR_DAYS} days")
    rows = _specs(db)
    if habit_id:
        habit_svc.get_or_404(db, habit_id)
        rows = [h for h in rows if h.id == habit_id]
    specs = [habit_svc.to_spec(h) for h in rows]
    logs = habit_svc.load_logs(db, until=end)

    out = []
    for d in rules.days_between(start, end):
        if habit_id:
            s = specs[0]
            if not rules.is_scheduled(s, d):
                out.append(CalendarDay(date=d, done=0, total=0, ratio=None))
            else:
                out.append(
                    CalendarDay(
                        date=d, done=int(rules.is_done(logs, s, d)), total=1,
                        ratio=rules.progress(logs, s, d),
                    )
                )  # fmt: skip
        else:
            c = rules.day_completion(specs, logs, d)
            out.append(
                CalendarDay(date=d, done=c.done, total=c.total, ratio=c.ratio)
                if c
                else CalendarDay(date=d, done=0, total=0, ratio=None)
            )
    return out


def insights(db: Session, today: date) -> InsightsOut:
    rows = _specs(db)
    specs = [habit_svc.to_spec(h) for h in rows]
    logs = habit_svc.load_logs(db, until=today)
    moods = {m.date: m.value for m in db.scalars(select(Mood))}
    slips = db.scalars(select(Slip.trigger)).all()

    last7 = [c.ratio for d in ins.last_n(today, 8)[:7] if (c := rules.day_completion(specs, logs, d))]
    avg_7d = rules.round_half_up(sum(last7) / len(last7) * 100) if last7 else None
    streaks = {s.id: rules.compute_streaks(logs, s, today) for s in specs}
    month = ins.last_n(today, 30)
    mood_vals = [moods[d] for d in month if d in moods]
    sleep = next((s for s in specs if s.type == "duration" and "sleep" in s.name.lower()), None)
    sleep_avg = sum(rules.value_on(logs, sleep, d) for d in month) / len(month) if sleep else None
    weekly = ins.weekly_series(specs, logs, today)
    wd = ins.weekday_stats(specs, logs, today)

    return InsightsOut(
        avg_7d=avg_7d,
        best_streak=max((s.current for s in streaks.values()), default=0),
        avg_mood_30d=round(sum(mood_vals) / len(mood_vals), 1) if mood_vals else None,
        avg_sleep_minutes=sleep_avg,
        total_saved=round(sum(rules.money_saved(logs, s, today) for s in specs), 2),
        insights=ins.headline_insights(specs, logs, moods, today),
        weekly=[WeekBar(start=d, pct=p) for d, p in weekly],
        weekdays=[
            WeekdayBar(day=name, pct=None if v is None else rules.round_half_up(v * 100))
            for name, v in zip(ins.DAY_NAMES, wd, strict=True)
        ],
        habits=[
            HabitSummary(
                habit=HabitOut.model_validate(h),
                consistency_30d=rules.consistency(logs, s, today),
                current=streaks[s.id].current,
                longest=streaks[s.id].longest,
            )
            for h, s in zip(rows, specs, strict=True)
        ],
        triggers=[TriggerCount(trigger=t, count=c) for t, c in Counter(slips).most_common()],
    )
