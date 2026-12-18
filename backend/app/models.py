import enum
import uuid
from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return str(uuid.uuid4())


class HabitType(enum.StrEnum):
    check = "check"  # did it / didn't (gym, yoga)
    count = "count"  # reach a quantity (8 glasses of water)
    duration = "duration"  # reach minutes (deep work, sleep)
    avoid = "avoid"  # stay at or under a daily limit (smoking); 0 = quit


class Habit(Base):
    __tablename__ = "habits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(40))
    icon: Mapped[str] = mapped_column(String(16), default="✅")
    type: Mapped[HabitType] = mapped_column(
        Enum(HabitType, native_enum=False, length=16, create_constraint=True, name="habit_type")
    )
    target: Mapped[float] = mapped_column(Float, default=1)
    unit: Mapped[str] = mapped_column(String(14), default="")
    days: Mapped[list[int]] = mapped_column(JSON, default=list)  # 0 = Sunday … 6 = Saturday
    why: Mapped[str] = mapped_column(String(140), default="")
    reminder: Mapped[str] = mapped_column(String(5), default="")  # "HH:MM" or ""
    baseline: Mapped[float] = mapped_column(Float, default=0)  # avoid habits: units/day before
    cost: Mapped[float] = mapped_column(Float, default=0)  # avoid habits: cost per unit
    created_on: Mapped[date] = mapped_column(Date)
    created_ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    logs: Mapped[list["HabitLog"]] = relationship(
        back_populates="habit", cascade="all, delete-orphan", passive_deletes=True
    )


class HabitLog(Base):
    """The value recorded for one habit on one day (minutes, glasses, 1 = done, slips…)."""

    __tablename__ = "habit_logs"
    __table_args__ = (UniqueConstraint("habit_id", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    habit_id: Mapped[str] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date)
    value: Mapped[float] = mapped_column(Float, default=0)

    habit: Mapped[Habit] = relationship(back_populates="logs")


class Mood(Base):
    __tablename__ = "moods"
    __table_args__ = (CheckConstraint("value BETWEEN 1 AND 5", name="range"),)

    date: Mapped[date] = mapped_column(Date, primary_key=True)
    value: Mapped[int] = mapped_column(SmallInteger)


class Slip(Base):
    """A lapse on an avoid-habit, with the trigger that set it off."""

    __tablename__ = "slips"
    __table_args__ = (Index("ix_slips_habit_id_date", "habit_id", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    habit_id: Mapped[str] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date)
    trigger: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(200), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Urge(Base):
    """A craving the user rode out without slipping."""

    __tablename__ = "urges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    habit_id: Mapped[str] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"), index=True)
    date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TimerSession(Base):
    """A running (stopped_at is NULL) or finished timer. Elapsed time is derived from timestamps."""

    __tablename__ = "timer_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    habit_id: Mapped[str] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"), index=True)
    log_date: Mapped[date] = mapped_column(Date)  # the day the minutes are credited to
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    limit_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
