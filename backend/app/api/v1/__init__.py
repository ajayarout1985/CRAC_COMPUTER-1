"""CRAC COMPUTER — API v1 routes."""

from fastapi import APIRouter

router = APIRouter(prefix="/v1", tags=["v1"])
from app.api.v1.auth import router as auth_router
from app.api.v1.management import router as management_router
from app.api.v1.public import router as public_router
from app.api.v1.student import router as student_router
from app.api.v1.system import router as system_router

router.include_router(auth_router)
router.include_router(management_router)
router.include_router(student_router)
router.include_router(public_router)
router.include_router(system_router)
