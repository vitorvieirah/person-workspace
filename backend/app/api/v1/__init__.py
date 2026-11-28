from fastapi import APIRouter

from app.api.v1.financial.router import router as financial_router
from app.api.v1.productivity import router as productivity_router
from app.api.v1.health import router as health_router
from app.api.v1.weekly_reports import router as weekly_reports_router

__all__ = [
    "financial_router",
    "productivity_router",
    "weekly_reports_router",
    "health_router",
]
