from datetime import date

from fastapi import APIRouter, status

from app.api.deps import DbSession
from app.models import utcnow
from app.schemas import MoodIn, MoodOut, TimerOut, TimerStart, TimerStopped
from app.services import tracking

router = APIRouter(tags=["tracking"])


@router.put("/moods/{day}", response_model=MoodOut)
def set_mood(day: date, body: MoodIn, db: DbSession):
    mood = tracking.set_mood(db, day, body.value)
    return MoodOut(date=mood.date, value=mood.value)


def _timer_out(session) -> TimerOut:
    return TimerOut(
        habit_id=session.habit_id,
        log_date=session.log_date,
        started_at=tracking.as_utc(session.started_at),
        limit_min=session.limit_min,
        server_now=utcnow(),
    )


@router.get("/timer", response_model=TimerOut | None, summary="The running timer, if any")
def get_timer(db: DbSession):
    session = tracking.active_timer(db)
    return _timer_out(session) if session else None


@router.post("/timer/start", response_model=TimerOut, status_code=status.HTTP_201_CREATED)
def start_timer(body: TimerStart, db: DbSession):
    return _timer_out(tracking.start_timer(db, body))


@router.post("/timer/stop", response_model=TimerStopped, summary="Stop and log the minutes")
def stop_timer(db: DbSession):
    session, minutes, value = tracking.stop_timer(db)
    return TimerStopped(
        habit_id=session.habit_id, log_date=session.log_date, minutes_logged=minutes, value=value
    )


@router.delete("/timer", status_code=status.HTTP_204_NO_CONTENT, summary="Discard without logging")
def discard_timer(db: DbSession):
    tracking.discard_timer(db)
