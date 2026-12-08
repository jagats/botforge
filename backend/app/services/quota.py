"""Per-tenant plan quota enforcement (finding H-04).

Limits come from the superadmin-managed `plans` table (doc 21). If a plan row is
missing (e.g. a legacy plan name), we fall back to the config defaults so quotas never
silently vanish. A NULL limit on a plan means unlimited.
"""

import datetime
import uuid
from typing import Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.chat_message import ChatMessage
from app.models.document import Document
from app.models.plan import Plan

_DEFAULT_DOC_LIMIT = 10
_DEFAULT_MSG_LIMIT = 500


def _plan_limits(db: Session, plan_name: str) -> Tuple[Optional[int], Optional[int]]:
    """Return (max_documents, max_messages_per_month) for a plan; None means unlimited.

    Reads the active plan from the DB, falling back to config defaults if absent.
    """
    plan = (
        db.query(Plan)
        .filter(Plan.name == plan_name, Plan.is_active.is_(True))
        .first()
    )
    if plan:
        return plan.max_documents, plan.max_messages_per_month
    return (
        settings.PLAN_MAX_DOCUMENTS.get(plan_name, _DEFAULT_DOC_LIMIT),
        settings.PLAN_MAX_MESSAGES_PER_MONTH.get(plan_name, _DEFAULT_MSG_LIMIT),
    )


def enforce_document_quota(db: Session, tenant_id: uuid.UUID, plan: str) -> None:
    """Reject a new document when the tenant is at its plan's document limit."""
    limit, _ = _plan_limits(db, plan)
    if limit is None:  # unlimited
        return
    count = (
        db.query(func.count(Document.id))
        .filter(Document.tenant_id == tenant_id)
        .scalar()
        or 0
    )
    if count >= limit:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=(
                f"Document limit ({limit}) reached for the '{plan}' plan. "
                "Delete a document or upgrade your plan."
            ),
        )


def enforce_message_quota(db: Session, tenant_id: uuid.UUID, plan: str) -> None:
    """Reject a new chat message when the tenant is at its monthly message limit."""
    _, limit = _plan_limits(db, plan)
    if limit is None:  # unlimited
        return
    now = datetime.datetime.now(datetime.timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    count = (
        db.query(func.count(ChatMessage.id))
        .filter(
            ChatMessage.tenant_id == tenant_id,
            ChatMessage.role == "user",
            ChatMessage.created_at >= month_start,
        )
        .scalar()
        or 0
    )
    if count >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Monthly message limit reached for your plan. Please try again next month or upgrade.",
        )
