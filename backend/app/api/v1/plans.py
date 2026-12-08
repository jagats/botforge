"""Superadmin plan management API endpoints."""

import uuid
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.security import require_superadmin
from app.db.session import get_db
from app.models.user import User
from app.schemas.plan import (
    PlanCreateRequest,
    PlanListResponse,
    PlanResponse,
    PlanUpdateRequest,
)
from app.services.audit import record_audit
from app.services.plan_service import (
    create_plan,
    delete_plan,
    get_plan,
    list_plans,
    update_plan,
)

router = APIRouter(
    prefix="/admin/plans",
    tags=["Admin - Plans"],
    dependencies=[Depends(require_superadmin)],
)


@router.post("", response_model=PlanResponse, status_code=status.HTTP_201_CREATED,
             summary="Create a subscription plan")
def create_plan_endpoint(
    req: PlanCreateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_superadmin),
) -> PlanResponse:
    result = create_plan(db, req)
    record_audit(db, admin.email, "plan.create", actor_id=admin.id, detail=f"plan={result.name}")
    return result


@router.get("", response_model=PlanListResponse, status_code=status.HTTP_200_OK,
            summary="List all subscription plans")
def list_plans_endpoint(
    db: Session = Depends(get_db),
    admin: User = Depends(require_superadmin),
) -> PlanListResponse:
    return list_plans(db)


@router.get("/{plan_id}", response_model=PlanResponse, status_code=status.HTTP_200_OK,
            summary="Get a plan by ID")
def get_plan_endpoint(
    plan_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_superadmin),
) -> PlanResponse:
    return get_plan(db, plan_id)


@router.patch("/{plan_id}", response_model=PlanResponse, status_code=status.HTTP_200_OK,
              summary="Update a plan")
def update_plan_endpoint(
    plan_id: uuid.UUID,
    req: PlanUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_superadmin),
) -> PlanResponse:
    result = update_plan(db, plan_id, req)
    record_audit(db, admin.email, "plan.update", actor_id=admin.id, detail=f"plan={result.name}")
    return result


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Delete a plan (blocked if any brand uses it)")
def delete_plan_endpoint(
    plan_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_superadmin),
) -> None:
    delete_plan(db, plan_id)
    record_audit(db, admin.email, "plan.delete", actor_id=admin.id, detail=f"plan_id={plan_id}")
