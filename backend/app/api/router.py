from fastapi import APIRouter

from app.api.routes import habits, system, tracking, views

api_router = APIRouter(prefix="/api")
for module in (habits, tracking, views, system):
    api_router.include_router(module.router)
