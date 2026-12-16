"""Pydantic schemas for superadmin plan management."""

import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class PlanFeatures(BaseModel):
    """Feature flags a plan can unlock. Add new keys here as features are gated by plan."""

    answer_customization: bool = Field(
        False, description="Brand can set answer tone, length and formatting."
    )


class PlanCreateRequest(BaseModel):
    name: str = Field(
        ...,
        min_length=2,
        max_length=50,
        pattern=r"^[a-z0-9][a-z0-9_-]*$",
        description="Unique plan key (lowercase, e.g. 'enterprise'). Referenced by tenants.plan.",
        examples=["enterprise"],
    )
    display_name: Optional[str] = Field(None, max_length=100, examples=["Enterprise"])
    description: Optional[str] = None
    price_cents: Optional[int] = Field(None, ge=0, description="Price in smallest currency unit.")
    currency: str = Field("INR", min_length=3, max_length=3)
    max_documents: Optional[int] = Field(None, ge=0, description="Document limit; null = unlimited.")
    max_messages_per_month: Optional[int] = Field(None, ge=0, description="Monthly message limit; null = unlimited.")
    features: PlanFeatures = Field(default_factory=PlanFeatures)
    is_active: bool = True


class PlanUpdateRequest(BaseModel):
    # All optional — only provided fields are updated. `name` is immutable (it's the key).
    display_name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    price_cents: Optional[int] = Field(None, ge=0)
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    max_documents: Optional[int] = Field(None, ge=0)
    max_messages_per_month: Optional[int] = Field(None, ge=0)
    # Only the feature keys you send are changed; others keep their current value.
    features: Optional[PlanFeatures] = None
    is_active: Optional[bool] = None


class PlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    display_name: Optional[str] = None
    description: Optional[str] = None
    price_cents: Optional[int] = None
    currency: str
    max_documents: Optional[int] = None
    max_messages_per_month: Optional[int] = None
    features: PlanFeatures = Field(default_factory=PlanFeatures)
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PlanListResponse(BaseModel):
    plans: List[PlanResponse]
    total: int
