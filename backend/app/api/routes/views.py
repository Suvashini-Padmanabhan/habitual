from datetime import date

from fastapi import APIRouter, Query

from app.api.deps import DbSession, TodayParam, resolve_today
from app.schemas import CalendarDay, DayView, InsightsOut
from app.services import views

router = APIRouter(tags=["views"])


@router.get("/days/{day}", response_model=DayView, summary="Everything the Today screen needs")
def get_day(day: date, db: DbSession, today: TodayParam = None):
    return views.day_view(db, day, resolve_today(today))


@router.get("/calendar", response_model=list[CalendarDay], summary="Per-day completion for heatmaps")
def get_calendar(
    db: DbSession,
    start: date,
    end: date,
    habit_id: str | None = Query(default=None, description="Limit to one habit"),
):
    return views.calendar(db, start, end, habit_id)


@router.get("/insights", response_model=InsightsOut)
def get_insights(db: DbSession, today: TodayParam = None):
    return views.insights(db, resolve_today(today))
