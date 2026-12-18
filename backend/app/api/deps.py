from datetime import date
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db

DbSession = Annotated[Session, Depends(get_db)]

# The client says what "today" is (its local calendar day), so streaks never depend on the
# server's timezone. Falls back to the server date for simple API use (curl, tests).
TodayParam = Annotated[
    date | None, Query(description="The caller's local date (YYYY-MM-DD). Defaults to server date.")
]


def resolve_today(today: date | None) -> date:
    return today or date.today()
