import datetime as dt
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.models import HabitType

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Time = Annotated[str, Field(pattern=r"^(|([01]\d|2[0-3]):[0-5]\d)$")]


# ---------- habits ----------
class HabitIn(BaseModel):
    name: Name
    icon: str = Field(default="✅", max_length=16)
    type: HabitType
    target: float = Field(default=1, ge=0, le=100_000)
    unit: str = Field(default="", max_length=14)
    days: list[int] = Field(default_factory=lambda: list(range(7)))
    why: str = Field(default="", max_length=140)
    reminder: Time = ""
    baseline: float = Field(default=0, ge=0)
    cost: float = Field(default=0, ge=0)
    created_on: dt.date | None = None  # defaults to the server's date; clients send their local day

    @field_validator("days")
    @classmethod
    def _days(cls, v: list[int]) -> list[int]:
        if any(d < 0 or d > 6 for d in v):
            raise ValueError("days must be 0 (Sunday) to 6 (Saturday)")
        return sorted(set(v))

    @model_validator(mode="after")
    def _rules(self):
        if self.type == HabitType.check:
            self.target = 1
        elif self.type != HabitType.avoid and self.target <= 0:
            raise ValueError("target must be greater than 0")
        if self.type == HabitType.avoid:
            self.days = list(range(7))  # limits apply every day
        elif not self.days:
            raise ValueError("pick at least one day")
        return self


class HabitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    icon: str
    type: HabitType
    target: float
    unit: str
    days: list[int]
    why: str
    reminder: str
    baseline: float
    cost: float
    created_on: dt.date


# ---------- tracking ----------
class LogSet(BaseModel):
    value: float = Field(ge=0, le=100_000)


class LogIncrement(BaseModel):
    delta: float = Field(ge=-100_000, le=100_000)


class LogOut(BaseModel):
    habit_id: str
    date: dt.date
    value: float


class SlipIn(BaseModel):
    date: dt.date
    trigger: str = Field(min_length=1, max_length=20)
    reason: str = Field(default="", max_length=200)

    @model_validator(mode="after")
    def _other_needs_reason(self):
        self.reason = self.reason.strip()
        if self.trigger == "Other" and not self.reason:
            raise ValueError("tell us what happened when the trigger is Other")
        return self


class SlipOut(BaseModel):
    id: int
    habit_id: str
    date: dt.date
    trigger: str
    reason: str = ""


class UrgeIn(BaseModel):
    date: dt.date


class MoodIn(BaseModel):
    value: int = Field(ge=1, le=5)


class MoodOut(BaseModel):
    date: dt.date
    value: int


class TimerStart(BaseModel):
    habit_id: str
    date: dt.date  # the day the minutes should be credited to
    limit_min: int | None = Field(default=None, ge=1, le=600)


class TimerOut(BaseModel):
    habit_id: str
    log_date: dt.date
    started_at: dt.datetime
    limit_min: int | None
    server_now: dt.datetime  # lets the client correct for clock skew


class TimerStopped(BaseModel):
    habit_id: str
    log_date: dt.date
    minutes_logged: int
    value: float


# ---------- views ----------
class StreakOut(BaseModel):
    current: int
    longest: int
    at_risk: bool


class DayItem(BaseModel):
    habit: HabitOut
    value: float
    done: bool
    progress: float
    scheduled: bool
    streak: StreakOut
    consistency_30d: int | None
    milestone: int | None
    money_saved: float
    urges_beaten: int


class CompletionOut(BaseModel):
    done: int
    total: int
    ratio: float


class MessageOut(BaseModel):
    icon: str
    text: str


class DayView(BaseModel):
    date: dt.date
    is_today: bool
    items: list[DayItem]
    completion: CompletionOut | None
    mood: int | None
    message: MessageOut | None


class CalendarDay(BaseModel):
    date: dt.date
    done: int
    total: int
    ratio: float | None  # None = nothing scheduled


class WeekBar(BaseModel):
    start: dt.date
    pct: int | None


class WeekdayBar(BaseModel):
    day: str
    pct: int | None


class HabitSummary(BaseModel):
    habit: HabitOut
    consistency_30d: int | None
    current: int
    longest: int


class TriggerCount(BaseModel):
    trigger: str
    count: int


class InsightsOut(BaseModel):
    avg_7d: int | None
    best_streak: int
    avg_mood_30d: float | None
    avg_sleep_minutes: float | None
    total_saved: float
    insights: list[str]
    weekly: list[WeekBar]
    weekdays: list[WeekdayBar]
    habits: list[HabitSummary]
    triggers: list[TriggerCount]


# ---------- import / export ----------
class LogRow(BaseModel):
    habit_id: str
    date: dt.date
    value: float = Field(ge=0)


class MoodRow(BaseModel):
    date: dt.date
    value: int = Field(ge=1, le=5)


class SlipRow(BaseModel):
    habit_id: str
    date: dt.date
    trigger: str = Field(max_length=20)
    reason: str = Field(default="", max_length=200)


class UrgeRow(BaseModel):
    habit_id: str
    date: dt.date


class HabitRow(HabitIn):
    id: str = Field(min_length=1, max_length=36)
    created_on: dt.date  # required in a backup


class ExportData(BaseModel):
    version: int = 1
    habits: list[HabitRow]
    logs: list[LogRow]
    moods: list[MoodRow]
    slips: list[SlipRow]
    urges: list[UrgeRow]


class ImportResult(BaseModel):
    habits: int
    logs: int
