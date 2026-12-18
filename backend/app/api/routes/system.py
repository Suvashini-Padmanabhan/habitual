from datetime import date

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import text

from app.api.deps import DbSession, TodayParam, resolve_today
from app.schemas import ExportData, ImportResult
from app.services import data as data_svc
from app.services.demo import seed_demo

router = APIRouter(tags=["system"])


@router.get("/health", summary="Liveness + database connectivity")
def health(db: DbSession):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@router.get("/export", response_model=ExportData, summary="Download a full JSON backup")
def export_data(db: DbSession):
    return data_svc.export_all(db)


@router.post("/import", response_model=ImportResult, summary="Replace all data with a backup")
def import_data(body: ExportData, db: DbSession):
    return data_svc.import_all(db, body)


@router.delete("/data", status_code=status.HTTP_204_NO_CONTENT, summary="Erase everything")
def erase_data(db: DbSession):
    data_svc.reset_all(db)


@router.post("/demo", summary="Replace all data with sample data")
def load_demo(request: Request, db: DbSession, today: TodayParam = None):
    if not request.app.state.settings.enable_demo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Demo data is disabled on this server")
    day: date = resolve_today(today)
    return {"habits": seed_demo(db, day)}
