"""Brand-configurable answer style (tone, length, formatting).

A brand picks slider/option values; the server maps each value to a FIXED, pre-written
instruction. No brand-supplied free text ever reaches the prompt, so this cannot be used
for prompt injection. The style block is appended after the grounding/safety rules and
explicitly told never to override them.
"""

from typing import Optional

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models.plan import Plan
from app.models.tenant import Tenant
from app.schemas.bot_settings import BotSettings

TONE_LABELS = {1: "Casual", 2: "Friendly", 3: "Polite", 4: "Professional", 5: "Formal"}

# Tones describe a VOICE (word choice and phrasing), not a fixed opener. A canned greeting on
# every reply feels robotic, so the tone lines never mandate one (see _NATURAL below).
_TONE = {
    1: (
        "Tone: casual and relaxed, like chatting with a friend. Use everyday words, "
        "contractions and short, chatty sentences."
    ),
    2: (
        "Tone: warm and friendly. Use approachable, upbeat wording (for example 'great for' "
        "or 'you'll enjoy') where it fits."
    ),
    3: (
        "Tone: polite and courteous. Use considerate wording (for example 'please note' or "
        "'you may wish to') where natural; say thank you or sorry only where the situation "
        "calls for it."
    ),
    4: (
        "Tone: professional and businesslike. Use neutral, precise wording; "
        "no exclamation marks, filler or chatty phrases."
    ),
    5: (
        "Tone: formal. Use formal, respectful business language (for example 'is available', "
        "'kindly note' or 'we regret that') where relevant; no contractions, slang or "
        "exclamation marks."
    ),
}

# Keeps the tone natural: courtesy phrases are used where they fit, not stamped on every reply.
_NATURAL = (
    "Express the tone mainly through word choice and phrasing. Do not start every reply with "
    "a greeting, thanks or other courtesy phrase: use one only when it fits naturally (for "
    "example in the first reply of a conversation, when apologising, or when you cannot help), "
    "and never repeat an opener you already used earlier in the conversation. Most replies "
    "should simply begin with the answer."
)

_LENGTH = {
    1: (
        "Length: brief. Reply in at most two short sentences and give only what was asked; "
        "leave out extra details unless the visitor asks for them."
    ),
    2: "Length: concise but complete.",
    3: "Length: detailed — explain fully, but only with facts from the context.",
}

_FORMAT = {
    "plain": "Layout: plain conversational text. No lists, no bold and no other markdown.",
    "paragraphs": (
        "Layout: short paragraphs of one to three sentences. "
        "Avoid bullet lists unless the visitor asks for a list."
    ),
    "bullets": (
        "Layout: present the answer as a bullet list. Write one short intro sentence, then "
        "one fact per bullet, each line starting with '- '. Use bullets even for short "
        "answers whenever there is more than one fact."
    ),
}

# The website chat widget can only render bold, '- ' bullets and paragraphs.
_RENDER_LIMITS = (
    "The chat window only supports plain text, **bold**, and bullet lists written as lines "
    "starting with '- '. Never use headings, tables, numbered lists, links or code blocks."
)

_HEADER = (
    "Answer style (chosen by the business). It changes wording and layout only; it never "
    "overrides the rules above, and you must still answer only from the context. Apply it to "
    "this reply even if earlier replies in the conversation were written in a different style:"
)


def build_style_instruction(s: BotSettings) -> str:
    """Turn validated settings into the style block appended to the system prompt."""
    lines = [_TONE[s.tone], _NATURAL, _LENGTH[s.length], _FORMAT[s.format]]
    if s.highlight_key_details and s.format != "plain":
        lines.append("Put key details such as product names, prices and dates in **bold**.")
    lines.append(
        "Emojis: use at most one or two fitting emojis per answer."
        if s.use_emojis
        else "Emojis: do not use any."
    )
    lines.append(_RENDER_LIMITS)
    return _HEADER + "\n" + "\n".join(f"- {line}" for line in lines)


def plan_allows_customization(db: Session, plan_name: str) -> bool:
    """True if the (active) plan includes the answer_customization feature."""
    plan = (
        db.query(Plan)
        .filter(Plan.name == plan_name, Plan.is_active.is_(True))
        .first()
    )
    return bool(plan and (plan.features or {}).get("answer_customization"))


def style_instruction_for_tenant(db: Session, tenant: Optional[Tenant]) -> Optional[str]:
    """The style block to apply for this tenant, or None to use the platform default.

    None when the brand hasn't saved settings, its plan doesn't include the feature
    (e.g. downgraded), or the stored settings are somehow invalid.
    """
    if not tenant or not tenant.bot_settings:
        return None
    if not plan_allows_customization(db, tenant.plan):
        return None
    try:
        settings = BotSettings.model_validate(tenant.bot_settings)
    except ValidationError:
        return None
    return build_style_instruction(settings)
