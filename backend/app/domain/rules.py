"""Pure business rules. No database, no HTTP: everything here takes plain data and a `today`
argument, so it is deterministic, timezone-safe (the client decides what "today" is) and
trivially unit-testable."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta

GRACE_MISSES = 2  # a streak survives one miss; two scheduled misses in a row reset it
MILESTONES = (7, 30, 100, 365)

Logs = Mapping[str, Mapping[date, float]]  # habit_id -> {day: value}


@dataclass(frozen=True)
class HabitSpec:
    id: str
    name: str
    icon: str
    type: str  # check | count | duration | avoid
    target: float
    unit: str
    days: tuple[int, ...]  # 0 = Sunday … 6 = Saturday
    why: str
    reminder: str
    baseline: float
    cost: float
    created_on: date


@dataclass(frozen=True)
class Streak:
    current: int
    longest: int
    at_risk: bool


@dataclass(frozen=True)
class DayCompletion:
    done: int
    total: int

    @property
    def ratio(self) -> float:
        return self.done / self.total


def round_half_up(x: float) -> int:
    return int(x + 0.5)


def js_weekday(d: date) -> int:
    """Sunday = 0 … Saturday = 6 (Python's weekday() starts on Monday)."""
    return (d.weekday() + 1) % 7


def days_between(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def value_on(logs: Logs, h: HabitSpec, d: date) -> float:
    return logs.get(h.id, {}).get(d, 0.0)


def is_scheduled(h: HabitSpec, d: date) -> bool:
    if d < h.created_on:
        return False
    if h.type == "avoid":
        return True
    return js_weekday(d) in h.days


def is_done(logs: Logs, h: HabitSpec, d: date) -> bool:
    v = value_on(logs, h, d)
    if h.type == "check":
        return v >= 1
    if h.type == "avoid":
        return v <= h.target
    return v >= h.target


def progress(logs: Logs, h: HabitSpec, d: date) -> float:
    """0..1 for progress rings."""
    v = value_on(logs, h, d)
    if h.type == "check":
        return 1.0 if v >= 1 else 0.0
    if h.type == "avoid":
        return 1.0 if v <= h.target else 0.0
    return min(1.0, v / h.target) if h.target > 0 else 0.0


def day_completion(habits: list[HabitSpec], logs: Logs, d: date) -> DayCompletion | None:
    scheduled = [h for h in habits if is_scheduled(h, d)]
    if not scheduled:
        return None
    return DayCompletion(sum(is_done(logs, h, d) for h in scheduled), len(scheduled))


def compute_streaks(logs: Logs, h: HabitSpec, today: date) -> Streak:
    """Current and longest streak over *scheduled* days.

    - Rest days never break a streak.
    - Today is "pending": not being done yet doesn't break anything.
    - Normal habits forgive one miss; two scheduled misses in a row reset the streak.
    - Avoid habits are strict: any slip resets "days clean".
    """
    strict = h.type == "avoid"
    limit = 1 if strict else GRACE_MISSES
    run = longest = misses = 0
    for d in days_between(h.created_on, today):
        if not is_scheduled(h, d):
            continue
        if is_done(logs, h, d):
            run += 1
            misses = 0
            longest = max(longest, run)
        elif d == today and not strict:
            continue  # pending: today isn't over
        else:
            misses += 1
            if misses >= limit:
                run = misses = 0
    return Streak(current=run, longest=longest, at_risk=not strict and misses == 1)


def consistency(logs: Logs, h: HabitSpec, today: date, n: int = 30) -> int | None:
    """% of scheduled days completed over the last n days (today only counts once done)."""
    total = done = 0
    for d in days_between(today - timedelta(days=n - 1), today):
        if not is_scheduled(h, d):
            continue
        ok = is_done(logs, h, d)
        if d == today and not ok:
            continue
        total += 1
        done += ok
    return round_half_up(done / total * 100) if total else None


def money_saved(logs: Logs, h: HabitSpec, today: date) -> float:
    if h.type != "avoid" or not h.baseline or not h.cost:
        return 0.0
    return sum(
        max(0.0, h.baseline - value_on(logs, h, d)) * h.cost for d in days_between(h.created_on, today)
    )


def milestone_for(streak: int) -> int | None:
    return max((m for m in MILESTONES if streak >= m), default=None)
