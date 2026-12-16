"""Superadmin plan management: create, list, get, update, delete."""

import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.plan import Plan
from app.models.tenant import Tenant
from app.schemas.plan import PlanCreateRequest, PlanListResponse, PlanResponse, PlanUpdateRequest


def create_plan(db: Session, req: PlanCreateRequest) -> PlanResponse:
    name = req.name.lower().strip()
    if db.query(Plan).filter(Plan.name == name).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A plan named '{name}' already exists.",
        )
    plan = Plan(
        name=name,
        display_name=req.display_name,
        description=req.description,
        price_cents=req.price_cents,
        currency=req.currency.upper(),
        max_documents=req.max_documents,
        max_messages_per_month=req.max_messages_per_month,
        features=req.features.model_dump(),
        is_active=req.is_active,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return PlanResponse.model_validate(plan)


def list_plans(db: Session) -> PlanListResponse:
    plans = db.query(Plan).order_by(Plan.created_at.asc()).all()
    return PlanListResponse(
        plans=[PlanResponse.model_validate(p) for p in plans],
        total=len(plans),
    )


def _get_plan_or_404(db: Session, plan_id: uuid.UUID) -> Plan:
    plan = db.query(Plan).filter(Plan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    return plan


def get_plan(db: Session, plan_id: uuid.UUID) -> PlanResponse:
    return PlanResponse.model_validate(_get_plan_or_404(db, plan_id))


def update_plan(db: Session, plan_id: uuid.UUID, req: PlanUpdateRequest) -> PlanResponse:
    plan = _get_plan_or_404(db, plan_id)
    data = req.model_dump(exclude_unset=True)
    if "currency" in data and data["currency"]:
        data["currency"] = data["currency"].upper()
    # Merge feature flags (only the keys sent change) and assign a NEW dict so SQLAlchemy
    # detects the JSONB change.
    if "features" in data:
        incoming = data.pop("features")
        if incoming:
            plan.features = {**(plan.features or {}), **incoming}
    for field, value in data.items():
        setattr(plan, field, value)
    db.commit()
    db.refresh(plan)
    return PlanResponse.model_validate(plan)


def delete_plan(db: Session, plan_id: uuid.UUID) -> None:
    plan = _get_plan_or_404(db, plan_id)
    # Block deletion while any brand is on this plan — deactivate instead, so no tenant
    # is left referencing a non-existent plan (billing integrity).
    in_use = db.query(Tenant).filter(Tenant.plan == plan.name).count()
    if in_use:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot delete plan '{plan.name}': {in_use} brand(s) are using it. "
                "Reassign those brands or deactivate the plan instead."
            ),
        )
    db.delete(plan)
    db.commit()
