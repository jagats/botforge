"""API v1 router aggregator."""

from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.tenants import router as tenants_router
from app.api.v1.documents import router as documents_router
from app.api.v1.chat import router as chat_router
from app.api.v1.widget import router as widget_router
from app.api.v1.admin import router as admin_router
from app.api.v1.plans import router as plans_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(tenants_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(widget_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(plans_router)

__all__ = ["api_v1_router"]

