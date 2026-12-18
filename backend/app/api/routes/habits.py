from datetime import date

from fastapi import APIRouter, status

from app.api.deps import DbSession
from app.schemas import (
    HabitIn,
    HabitOut,
    LogIncrement,
    LogOut,
    LogSet,
    SlipIn,
    SlipOut,
    UrgeIn,
)
from app.services import habits as svc
from app.services import tracking

router = APIRouter(prefix="/habits", tags=["habits"])


@router.get("", response_model=list[HabitOut])
def list_habits(db: DbSession):
    return svc.list_all(db)


@router.post("", response_model=HabitOut, status_code=status.HTTP_201_CREATED)
def create_habit(body: HabitIn, db: DbSession):
    return svc.create(db, body)


@router.get("/{habit_id}", response_model=HabitOut)
def get_habit(habit_id: str, db: DbSession):
    return svc.get_or_404(db, habit_id)


@router.put("/{habit_id}", response_model=HabitOut)
def update_habit(habit_id: str, body: HabitIn, db: DbSession):
    return svc.update(db, svc.get_or_404(db, habit_id), body)


@router.delete("/{habit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_habit(habit_id: str, db: DbSession):
    svc.delete(db, svc.get_or_404(db, habit_id))


@router.put("/{habit_id}/logs/{day}", response_model=LogOut, summary="Set the value for a day")
def set_log(habit_id: str, day: date, body: LogSet, db: DbSession):
    row = tracking.set_log(db, habit_id, day, body.value)
    return LogOut(habit_id=habit_id, date=day, value=row.value)


@router.post(
    "/{habit_id}/logs/{day}/increment",
    response_model=LogOut,
    summary="Atomically add to (or subtract from) a day's value",
)
def increment_log(habit_id: str, day: date, body: LogIncrement, db: DbSession):
    row = tracking.increment_log(db, habit_id, day, body.delta)
    return LogOut(habit_id=habit_id, date=day, value=row.value)


@router.post("/{habit_id}/slips", response_model=SlipOut, status_code=status.HTTP_201_CREATED)
def add_slip(habit_id: str, body: SlipIn, db: DbSession):
    slip = tracking.add_slip(db, habit_id, body.date, body.trigger, body.reason)
    return SlipOut(
        id=slip.id, habit_id=habit_id, date=slip.date, trigger=slip.trigger, reason=slip.reason
    )


@router.delete("/{habit_id}/slips/latest", status_code=status.HTTP_204_NO_CONTENT)
def undo_slip(habit_id: str, date: date, db: DbSession):
    tracking.undo_slip(db, habit_id, date)


@router.post("/{habit_id}/urges", status_code=status.HTTP_201_CREATED)
def add_urge(habit_id: str, body: UrgeIn, db: DbSession):
    tracking.add_urge(db, habit_id, body.date)
    return {"habit_id": habit_id, "date": body.date}
