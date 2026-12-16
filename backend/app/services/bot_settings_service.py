"""Brand-facing read/update/reset of answer-style settings (plan-gated)."""

import uuid
from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models.tenant import Tenant
from app.schemas.bot_settings import BotSettings, BotSettingsResponse
from app.services import semantic_cache
from app.services.answer_style import plan_allows_customization


def _tenant_or_404(db: Session, tenant_id: uuid.UUID) -> Tenant:
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return tenant


def _response(db: Session, tenant: Tenant) -> BotSettingsResponse:
    try:
        current = BotSettings.model_validate(tenant.bot_settings) if tenant.bot_settings else BotSettings()
    except ValidationError:
        current = BotSettings()
    return BotSettingsResponse(
        allowed=plan_allows_customization(db, tenant.plan),
        customized=bool(tenant.bot_settings),
        plan=tenant.plan,
        settings=current,
    )


def get_bot_settings(db: Session, tenant_id: uuid.UUID) -> BotSettingsResponse:
    return _response(db, _tenant_or_404(db, tenant_id))


def update_bot_settings(db: Session, tenant_id: uuid.UUID, req: BotSettings) -> BotSettingsResponse:
    tenant = _tenant_or_404(db, tenant_id)
    if not plan_allows_customization(db, tenant.plan):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your plan doesn't include answer-style customization. Upgrade your plan to enable it.",
        )
    tenant.bot_settings = req.model_dump()  # new dict -> JSONB change is detected
    db.commit()
    db.refresh(tenant)
    # Cached answers were written in the old style — drop them.
    semantic_cache.bump_version(tenant_id)
    return _response(db, tenant)


def reset_bot_settings(db: Session, tenant_id: uuid.UUID) -> BotSettingsResponse:
    """Back to the platform default style. Always allowed, even if the plan changed."""
    tenant = _tenant_or_404(db, tenant_id)
    tenant.bot_settings = None
    db.commit()
    db.refresh(tenant)
    semantic_cache.bump_version(tenant_id)
    return _response(db, tenant)
