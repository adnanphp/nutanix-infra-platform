"""API v1 routes. All endpoints are mounted under /api/v1."""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.events import router as events_router
from app.api.v1.operations import router as operations_router
from app.api.v1.operations_events import router as operations_events_router
from app.api.v1.router import router as meta_router
from app.api.v1.vms import router as vms_router

router = APIRouter()
router.include_router(meta_router)
router.include_router(auth_router)
router.include_router(vms_router)
router.include_router(operations_router)
router.include_router(operations_events_router)
router.include_router(events_router)

__all__ = ["router"]
