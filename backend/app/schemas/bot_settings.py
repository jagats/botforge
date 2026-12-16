"""Pydantic schemas for brand-configurable answer style (tone, length, formatting)."""

from typing import Literal
from pydantic import BaseModel, Field


class BotSettings(BaseModel):
    """The only knobs a brand can turn. Each value maps to a fixed, pre-written style
    instruction on the server, so a brand can never inject free text into the prompt."""

    tone: int = Field(2, ge=1, le=5, description="1 Casual · 2 Friendly · 3 Polite · 4 Professional · 5 Formal")
    length: int = Field(2, ge=1, le=3, description="1 Brief · 2 Balanced · 3 Detailed")
    format: Literal["plain", "paragraphs", "bullets"] = Field(
        "paragraphs", description="Layout of answers."
    )
    highlight_key_details: bool = Field(False, description="Bold key details such as names and prices.")
    use_emojis: bool = Field(False, description="Allow a few fitting emojis.")


class BotSettingsResponse(BaseModel):
    allowed: bool = Field(..., description="Whether the brand's plan includes answer customization.")
    customized: bool = Field(..., description="True once the brand has saved its own style.")
    plan: str
    settings: BotSettings
