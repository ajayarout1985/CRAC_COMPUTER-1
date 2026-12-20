"""CRAC COMPUTER — API v1 routes."""

from fastapi import APIRouter

router = APIRouter(prefix="/v1", tags=["v1"])
from app.api.v1.system import router as system_router

router.include_router(system_router)
