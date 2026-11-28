from fastapi import APIRouter

from app.api.v1.financial.router import router as financial_router

router = APIRouter(prefix="/financial", tags=["financial"])

router.include_router(financial_router)
