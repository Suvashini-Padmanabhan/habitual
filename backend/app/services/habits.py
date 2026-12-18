from collections import defaultdict
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.domain.rules import HabitSpec
from app.models import Habit, HabitLog
from app.schemas import HabitIn


def to_spec(h: Habit) -> HabitSpec:
    return HabitSpec(
        id=h.id, name=h.name, icon=h.icon, type=h.type.value, target=h.target, unit=h.unit,
        days=tuple(h.days), why=h.why, reminder=h.reminder, baseline=h.baseline, cost=h.cost,
        created_on=h.created_on,
    )  # fmt: skip


def get_or_404(db: Session, habit_id: str) -> Habit:
    habit = db.get(Habit, habit_id)
    if habit is None:
        raise NotFoundError("Habit not found")
    return habit


def list_all(db: Session) -> list[Habit]:
    return list(db.scalars(select(Habit).order_by(Habit.created_ts, Habit.id)))


def create(db: Session, data: HabitIn) -> Habit:
    fields = data.model_dump(exclude={"created_on"})
    habit = Habit(**fields, created_on=data.created_on or date.today())
    db.add(habit)
    db.commit()
    return habit


def update(db: Session, habit: Habit, data: HabitIn) -> Habit:
    for key, value in data.model_dump(exclude={"created_on"}).items():
        setattr(habit, key, value)
    if data.created_on:
        habit.created_on = data.created_on
    db.commit()
    return habit


def delete(db: Session, habit: Habit) -> None:
    db.delete(habit)
    db.commit()


def load_logs(db: Session, until: date | None = None) -> dict[str, dict[date, float]]:
    """All logged values keyed habit_id -> {day: value}."""
    stmt = select(HabitLog.habit_id, HabitLog.date, HabitLog.value)
    if until is not None:
        stmt = stmt.where(HabitLog.date <= until)
    logs: dict[str, dict[date, float]] = defaultdict(dict)
    for habit_id, day, value in db.execute(stmt):
        logs[habit_id][day] = value
    return logs
