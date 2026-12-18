from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import InvalidRequestError
from app.models import Habit, HabitLog, Mood, Slip, TimerSession, Urge
from app.schemas import (
    ExportData,
    HabitRow,
    ImportResult,
    LogRow,
    MoodRow,
    SlipRow,
    UrgeRow,
)


def export_all(db: Session) -> ExportData:
    habits = db.scalars(select(Habit).order_by(Habit.created_ts, Habit.id))
    return ExportData(
        habits=[HabitRow.model_validate(h, from_attributes=True) for h in habits],
        logs=[LogRow(habit_id=r.habit_id, date=r.date, value=r.value) for r in db.scalars(select(HabitLog))],
        moods=[MoodRow(date=m.date, value=m.value) for m in db.scalars(select(Mood))],
        slips=[
            SlipRow(habit_id=s.habit_id, date=s.date, trigger=s.trigger, reason=s.reason)
            for s in db.scalars(select(Slip))
        ],
        urges=[UrgeRow(habit_id=u.habit_id, date=u.date) for u in db.scalars(select(Urge))],
    )


def reset_all(db: Session) -> None:
    for model in (TimerSession, Urge, Slip, HabitLog, Mood, Habit):
        db.execute(delete(model))
    db.commit()


def import_all(db: Session, data: ExportData) -> ImportResult:
    """Replace everything with a backup, atomically: either all rows land or none."""
    ids = {h.id for h in data.habits}
    for row in [*data.logs, *data.slips, *data.urges]:
        if row.habit_id not in ids:
            raise InvalidRequestError(f"Backup references unknown habit {row.habit_id}")
    try:
        for model in (TimerSession, Urge, Slip, HabitLog, Mood, Habit):
            db.execute(delete(model))
        for h in data.habits:
            db.add(Habit(**h.model_dump()))
        db.flush()
        db.add_all(HabitLog(**r.model_dump()) for r in data.logs)
        db.add_all(Mood(**r.model_dump()) for r in data.moods)
        db.add_all(Slip(**r.model_dump()) for r in data.slips)
        db.add_all(Urge(**r.model_dump()) for r in data.urges)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return ImportResult(habits=len(data.habits), logs=len(data.logs))
