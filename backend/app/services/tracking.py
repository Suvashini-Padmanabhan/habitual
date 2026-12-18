from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidRequestError, NotFoundError
from app.models import Habit, HabitLog, HabitType, Mood, Slip, TimerSession, Urge, utcnow
from app.schemas import TimerStart
from app.services.habits import get_or_404


def _check_not_far_future(day: date) -> None:
    # The server does not know the client's timezone, so allow one day of slack.
    if day > datetime.now(UTC).date() + timedelta(days=1):
        raise InvalidRequestError("Cannot log a day in the future")


def _locked_log(db: Session, habit_id: str, day: date) -> HabitLog | None:
    return db.scalar(
        select(HabitLog).where(HabitLog.habit_id == habit_id, HabitLog.date == day).with_for_update()
    )


def _upsert(db: Session, habit_id: str, day: date, compute) -> HabitLog:
    """Create-or-update one day's log. Retries once if a concurrent request inserted the row
    first (unique constraint), so rapid taps never lose or double-count an increment."""
    for attempt in (1, 2):
        row = _locked_log(db, habit_id, day)
        try:
            if row is None:
                row = HabitLog(habit_id=habit_id, date=day, value=compute(0.0))
                db.add(row)
            else:
                row.value = compute(row.value)
            db.commit()
            return row
        except IntegrityError:
            db.rollback()
            if attempt == 2:
                raise
    raise AssertionError("unreachable")


def set_log(db: Session, habit_id: str, day: date, value: float) -> HabitLog:
    get_or_404(db, habit_id)
    _check_not_far_future(day)
    return _upsert(db, habit_id, day, lambda _old: value)


def increment_log(db: Session, habit_id: str, day: date, delta: float) -> HabitLog:
    get_or_404(db, habit_id)
    _check_not_far_future(day)
    return _upsert(db, habit_id, day, lambda old: max(0.0, old + delta))


def _require_avoid(habit: Habit) -> None:
    if habit.type != HabitType.avoid:
        raise ConflictError("Only avoid/limit habits can record slips and cravings")


def add_slip(db: Session, habit_id: str, day: date, trigger: str, reason: str = "") -> Slip:
    habit = get_or_404(db, habit_id)
    _require_avoid(habit)
    _check_not_far_future(day)
    _upsert(db, habit_id, day, lambda old: old + 1)
    slip = Slip(habit_id=habit_id, date=day, trigger=trigger, reason=reason)
    db.add(slip)
    db.commit()
    return slip


def undo_slip(db: Session, habit_id: str, day: date) -> None:
    habit = get_or_404(db, habit_id)
    _require_avoid(habit)
    latest = db.scalar(
        select(Slip)
        .where(Slip.habit_id == habit_id, Slip.date == day)
        .order_by(Slip.created_at.desc(), Slip.id.desc())
        .limit(1)
    )
    if latest is None:
        raise NotFoundError("No slip recorded for that day")
    _upsert(db, habit_id, day, lambda old: max(0.0, old - 1))
    db.delete(latest)
    db.commit()


def add_urge(db: Session, habit_id: str, day: date) -> Urge:
    habit = get_or_404(db, habit_id)
    _require_avoid(habit)
    urge = Urge(habit_id=habit_id, date=day)
    db.add(urge)
    db.commit()
    return urge


def set_mood(db: Session, day: date, value: int) -> Mood:
    _check_not_far_future(day)
    mood = db.get(Mood, day)
    if mood is None:
        mood = Mood(date=day, value=value)
        db.add(mood)
    else:
        mood.value = value
    db.commit()
    return mood


# ---------- timer ----------
def as_utc(dt: datetime) -> datetime:
    """SQLite returns naive datetimes; everything we store is UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def active_timer(db: Session) -> TimerSession | None:
    return db.scalar(select(TimerSession).where(TimerSession.stopped_at.is_(None)).limit(1))


def start_timer(db: Session, data: TimerStart) -> TimerSession:
    habit = get_or_404(db, data.habit_id)
    if habit.type != HabitType.duration:
        raise ConflictError("Timers only work for time-based habits")
    if active_timer(db) is not None:
        raise ConflictError("A timer is already running")
    session = TimerSession(habit_id=habit.id, log_date=data.date, limit_min=data.limit_min)
    db.add(session)
    db.commit()
    return session


def stop_timer(db: Session) -> tuple[TimerSession, int, float]:
    session = active_timer(db)
    if session is None:
        raise NotFoundError("No timer is running")
    now = utcnow()
    elapsed = (now - as_utc(session.started_at)).total_seconds()
    minutes = max(1, round(elapsed / 60)) if elapsed >= 30 else 0  # ignore accidental taps
    row = _upsert(db, session.habit_id, session.log_date, lambda old: old + minutes)
    session.stopped_at = now
    db.commit()
    return session, minutes, row.value


def discard_timer(db: Session) -> None:
    session = active_timer(db)
    if session is None:
        raise NotFoundError("No timer is running")
    db.execute(delete(TimerSession).where(TimerSession.id == session.id))
    db.commit()
