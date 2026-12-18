from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta

from app.domain.rules import (
    HabitSpec,
    Logs,
    consistency,
    day_completion,
    days_between,
    is_done,
    is_scheduled,
    js_weekday,
    round_half_up,
)

DAY_NAMES = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")


@dataclass(frozen=True)
class MoodEffect:
    habit: HabitSpec
    diff: float
    when_done: float
    when_not: float


def last_n(today: date, n: int) -> list[date]:
    return [today - timedelta(days=n - 1 - i) for i in range(n)]


def weekday_stats(habits: list[HabitSpec], logs: Logs, today: date, n: int = 90) -> list[float | None]:
    """Average completion ratio per weekday (Sun..Sat) over the last n completed days."""
    sums, counts = [0.0] * 7, [0] * 7
    for d in last_n(today, n):
        if d == today:
            continue  # today is still in progress
        c = day_completion(habits, logs, d)
        if c:
            sums[js_weekday(d)] += c.ratio
            counts[js_weekday(d)] += 1
    return [s / c if c else None for s, c in zip(sums, counts, strict=True)]


def _avg_ratio(habits: list[HabitSpec], logs: Logs, days: list[date]) -> float | None:
    vals = [c.ratio for d in days if (c := day_completion(habits, logs, d))]
    return sum(vals) / len(vals) if vals else None


def trend(habits: list[HabitSpec], logs: Logs, today: date) -> tuple[int | None, int | None]:
    """(last 7 completed days, the 7 before) as percentages."""
    days = last_n(today, 15)[:14]  # exclude today
    prev, last = _avg_ratio(habits, logs, days[:7]), _avg_ratio(habits, logs, days[7:])
    pct = lambda v: None if v is None else round_half_up(v * 100)  # noqa: E731
    return pct(last), pct(prev)


def weekly_series(
    habits: list[HabitSpec], logs: Logs, today: date, weeks: int = 8
) -> list[tuple[date, int | None]]:
    days = last_n(today, weeks * 7)
    out = []
    for w in range(weeks):
        chunk = [d for d in days[w * 7 : w * 7 + 7] if d != today]
        v = _avg_ratio(habits, logs, chunk)
        out.append((days[w * 7], None if v is None else round_half_up(v * 100)))
    return out


def mood_effects(
    habits: list[HabitSpec], logs: Logs, moods: Mapping[date, int], today: date, n: int = 90
) -> list[MoodEffect]:
    """Does completing a habit go with a better mood? Needs enough data and a visible gap."""
    days = [d for d in last_n(today, n) if d in moods]
    out = []
    for h in habits:
        yes: list[int] = []
        no: list[int] = []
        for d in days:
            if is_scheduled(h, d):
                (yes if is_done(logs, h, d) else no).append(moods[d])
        if len(yes) < 4 or len(no) < 4:
            continue
        m_yes, m_no = sum(yes) / len(yes), sum(no) / len(no)
        if abs(m_yes - m_no) >= 0.3:
            out.append(MoodEffect(h, m_yes - m_no, m_yes, m_no))
    return sorted(out, key=lambda e: -abs(e.diff))


def slip_triggers(triggers: list[str]) -> list[tuple[str, int]]:
    return Counter(triggers).most_common()


def headline_insights(
    habits: list[HabitSpec], logs: Logs, moods: Mapping[date, int], today: date
) -> list[str]:
    out: list[str] = []

    ws = [(v, i) for i, v in enumerate(weekday_stats(habits, logs, today)) if v is not None]
    if len(ws) >= 5:
        best, worst = max(ws), min(ws)
        if best[0] - worst[0] > 0.1:
            out.append(
                f"{DAY_NAMES[best[1]]} is your strongest day ({round_half_up(best[0] * 100)}%). "
                f"{DAY_NAMES[worst[1]]} is the weakest ({round_half_up(worst[0] * 100)}%) "
                "– try lighter goals there."
            )

    last, prev = trend(habits, logs, today)
    if last is not None and prev is not None and abs(last - prev) >= 3:
        direction = "up" if last > prev else "down"
        out.append(
            f"Last 7 days: {last}% completion, {direction} {abs(last - prev)} points from the week before."
        )

    scored = sorted(
        ((c, h) for h in habits if (c := consistency(logs, h, today, 30)) is not None),
        key=lambda x: x[0],
    )
    if len(scored) > 1 and scored[0][0] < 60:
        c, h = scored[0]
        out.append(
            f"{h.icon} {h.name} is the one slipping ({c}% over 30 days). Consider a smaller daily minimum."
        )

    for e in mood_effects(habits, logs, moods, today)[:2]:
        verb = "do" if e.diff > 0 else "complete"
        out.append(
            f"Mood averages {e.when_done:.1f} on days you {verb} {e.habit.icon} {e.habit.name} "
            f"vs {e.when_not:.1f} on days you don't."
        )
    return out


def average_over(days: list[date], values: Mapping[date, float]) -> float:
    return sum(values.get(d, 0.0) for d in days) / len(days)


__all__ = [
    "DAY_NAMES",
    "MoodEffect",
    "average_over",
    "days_between",
    "headline_insights",
    "last_n",
    "mood_effects",
    "slip_triggers",
    "trend",
    "weekday_stats",
    "weekly_series",
]
