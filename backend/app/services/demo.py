"""Deterministic sample data so a visitor (or a recruiter) can explore the app immediately."""

import random
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.domain.rules import days_between, js_weekday
from app.models import Habit, HabitLog, HabitType, Mood, Slip
from app.services.data import reset_all

TRIGGERS = ("Stress", "Social", "Boredom", "Stress", "After meals")


def _habits(today: date) -> list[dict]:
    start = today - timedelta(days=84)

    def habit(name, icon, type_, target, why, **extra):
        return {
            "name": name, "icon": icon, "type": type_, "target": target,
            "why": why, "created_on": start, **extra,
        }  # fmt: skip

    return [
        habit("Gym", "🏋️", "check", 1, "Strong body, clear head.", days=[1, 2, 4, 5, 6], reminder="18:00"),
        habit("Drink water", "💧", "count", 8, "Fewer headaches, better focus.", unit="glasses"),
        habit("Deep work", "💻", "duration", 180, "Ship the thing I care about.", days=[1, 2, 3, 4, 5]),
        habit("Relax", "🧘", "duration", 30, "Rest is part of the work."),
        habit("Sleep", "😴", "duration", 420, "7 hours keeps me sharp."),
        habit("Yoga", "🤸", "check", 1, "Mobility and calm.", days=[0, 3, 6]),
        habit(
            "No smoking", "🚭", "avoid", 0, "I want to breathe easy on the stairs.",
            unit="cigarettes", baseline=8, cost=0.6, created_on=today - timedelta(days=40),
        ),
    ]  # fmt: skip


def seed_demo(db: Session, today: date) -> int:
    reset_all(db)
    rng = random.Random(42)
    habits: list[Habit] = []
    for spec in _habits(today):
        spec.setdefault("days", list(range(7)))
        habits.append(Habit(**{**spec, "type": HabitType(spec["type"])}))
    db.add_all(habits)
    db.flush()

    start = today - timedelta(days=84)
    for d in days_between(start, today - timedelta(days=1)):
        good = rng.random() < 0.78  # "good days" lift most habits, so correlations show up
        done = 0
        for h in habits:
            if h.type == HabitType.avoid:
                if d >= h.created_on and rng.random() < 0.07:
                    db.add(HabitLog(habit_id=h.id, date=d, value=1 + int(rng.random() * 2)))
                    db.add(Slip(habit_id=h.id, date=d, trigger=rng.choice(TRIGGERS)))
                continue
            if js_weekday(d) not in h.days:
                continue
            if rng.random() < (0.88 if good else 0.35):
                done += 1
                value = {
                    HabitType.check: 1,
                    HabitType.count: h.target + int(rng.random() * 2),
                    HabitType.duration: h.target + int(rng.random() * 40) - 10,
                }[h.type]
            elif h.type == HabitType.count:
                value = int(rng.random() * h.target * 0.7)
            elif h.type == HabitType.duration:
                value = int(rng.random() * h.target * 0.6)
            else:
                continue
            db.add(HabitLog(habit_id=h.id, date=d, value=value))
        if rng.random() < 0.8:
            mood = round(2 + done * 0.5 + (rng.random() - 0.5) * 1.4)
            db.add(Mood(date=d, value=max(1, min(5, mood))))
    db.commit()
    return len(habits)
