"""Answer-style customization: style builder, prompt assembly, plan gating, API."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.seed import seed_superadmin
from app.db.session import SessionLocal
from app.main import app
from app.models.plan import Plan
from app.models.tenant import Tenant
from app.schemas.bot_settings import BotSettings
from app.services.answer_style import build_style_instruction, style_instruction_for_tenant
from app.services.llm import SYSTEM_PROMPT, build_messages
from tests.conftest import provision_test_brand

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def ensure_superadmin_seeded():
    db = SessionLocal()
    try:
        seed_superadmin(db)
    finally:
        db.close()


def _make_plan(allowed: bool) -> str:
    name = f"style_{'on' if allowed else 'off'}_{uuid.uuid4().hex[:6]}"
    db = SessionLocal()
    try:
        db.add(Plan(name=name, max_documents=None, max_messages_per_month=None,
                    features={"answer_customization": allowed}, is_active=True))
        db.commit()
    finally:
        db.close()
    return name


def _brand_headers(plan: str):
    brand = provision_test_brand(
        company_name="Style Co", email=f"style_{uuid.uuid4().hex[:8]}@example.com", plan=plan
    )
    return brand, {"Authorization": f"Bearer {brand['access_token']}"}


# ---------------------------------------------------------------- pure builder
def test_style_instruction_reflects_settings():
    formal = build_style_instruction(BotSettings(tone=5, length=1, format="plain"))
    assert "formal" in formal.lower() and "no contractions" in formal.lower()
    assert "brief" in formal.lower() and "at most two short sentences" in formal.lower()
    assert "plain conversational text" in formal
    assert "do not use any" in formal.lower()  # emojis off by default

    casual = build_style_instruction(
        BotSettings(tone=1, length=3, format="bullets", highlight_key_details=True, use_emojis=True)
    )
    assert "casual" in casual.lower()
    assert "detailed" in casual.lower()
    assert "'- '" in casual  # bullet instruction
    assert "**bold**" in casual
    assert "one or two fitting emojis" in casual


def test_tones_never_mandate_a_fixed_opener():
    """A tone is a voice, not a canned greeting stamped on every reply."""
    from app.services.answer_style import _TONE

    for text in _TONE.values():
        lowered = text.lower()
        assert "start with" not in lowered and "open with" not in lowered and "begin with" not in lowered

    block = build_style_instruction(BotSettings(tone=3))
    assert "do not start every reply" in block.lower()
    assert "never repeat an opener" in block.lower()


def test_style_overrides_earlier_replies_in_the_conversation():
    block = build_style_instruction(BotSettings())
    assert "even if earlier replies in the conversation were written in a different style" in block


def test_answer_fingerprint_tracks_style_changes():
    from app.services.llm import answer_fingerprint

    default = answer_fingerprint(None)
    formal = answer_fingerprint(build_style_instruction(BotSettings(tone=5)))
    casual = answer_fingerprint(build_style_instruction(BotSettings(tone=1)))
    assert len({default, formal, casual}) == 3
    # Stable for identical input, so legitimate cache hits still happen.
    assert formal == answer_fingerprint(build_style_instruction(BotSettings(tone=5)))


def test_every_tone_and_length_stop_is_distinct():
    """Each slider stop must produce a different instruction, or the slider would do nothing."""
    tones = {build_style_instruction(BotSettings(tone=t)) for t in range(1, 6)}
    lengths = {build_style_instruction(BotSettings(length=n)) for n in range(1, 4)}
    assert len(tones) == 5 and len(lengths) == 3


def test_style_never_asks_for_unsupported_markdown_and_cannot_override_rules():
    text = build_style_instruction(BotSettings())
    assert "never overrides the rules above" in text
    assert "Never use headings, tables, numbered lists" in text


def test_bold_highlight_ignored_for_plain_format():
    text = build_style_instruction(BotSettings(format="plain", highlight_key_details=True))
    assert "**bold**" not in text.split("The chat window")[0]  # no bold instruction in layout rules


def test_build_messages_appends_style_after_rules():
    style = build_style_instruction(BotSettings(tone=4))
    with_style = build_messages("hi?", [], None, style)
    assert with_style[0]["content"].startswith(SYSTEM_PROMPT)
    assert style in with_style[0]["content"]

    without = build_messages("hi?", [], None, None)
    assert without[0]["content"] == SYSTEM_PROMPT  # default behaviour is unchanged


# ------------------------------------------------------------------ plan gating
def test_plan_without_feature_is_locked():
    _, h = _brand_headers(_make_plan(allowed=False))
    res = client.get("/api/v1/tenants/me/bot-settings", headers=h)
    assert res.status_code == 200
    assert res.json()["allowed"] is False and res.json()["customized"] is False

    put = client.put("/api/v1/tenants/me/bot-settings", headers=h, json={"tone": 4})
    assert put.status_code == 403
    assert "plan" in put.json()["detail"].lower()


def test_plan_with_feature_can_save_and_reset():
    _, h = _brand_headers(_make_plan(allowed=True))
    got = client.get("/api/v1/tenants/me/bot-settings", headers=h).json()
    assert got["allowed"] is True and got["customized"] is False

    saved = client.put("/api/v1/tenants/me/bot-settings", headers=h, json={
        "tone": 4, "length": 3, "format": "bullets",
        "highlight_key_details": True, "use_emojis": False})
    assert saved.status_code == 200
    body = saved.json()
    assert body["customized"] is True
    assert body["settings"]["tone"] == 4 and body["settings"]["format"] == "bullets"

    again = client.get("/api/v1/tenants/me/bot-settings", headers=h).json()
    assert again["settings"]["length"] == 3

    reset = client.delete("/api/v1/tenants/me/bot-settings", headers=h).json()
    assert reset["customized"] is False


@pytest.mark.parametrize("payload", [
    {"tone": 0}, {"tone": 6}, {"length": 4}, {"format": "html"}, {"tone": "loud"},
])
def test_invalid_settings_rejected(payload):
    _, h = _brand_headers(_make_plan(allowed=True))
    assert client.put("/api/v1/tenants/me/bot-settings", headers=h, json=payload).status_code == 422


def test_style_applies_only_while_plan_allows_it():
    plan = _make_plan(allowed=True)
    brand, h = _brand_headers(plan)
    client.put("/api/v1/tenants/me/bot-settings", headers=h, json={"tone": 5})

    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(Tenant.id == uuid.UUID(brand["tenant_id"])).first()
        assert "formal" in style_instruction_for_tenant(db, tenant).lower()

        # Plan loses the feature (e.g. downgrade) -> saved style is ignored, not deleted.
        db.query(Plan).filter(Plan.name == plan).update({"features": {"answer_customization": False}})
        db.commit()
        db.refresh(tenant)
        assert style_instruction_for_tenant(db, tenant) is None
        assert tenant.bot_settings is not None
    finally:
        db.close()


def test_brand_without_saved_settings_gets_default_style():
    brand, _ = _brand_headers(_make_plan(allowed=True))
    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(Tenant.id == uuid.UUID(brand["tenant_id"])).first()
        assert style_instruction_for_tenant(db, tenant) is None
    finally:
        db.close()


# ------------------------------------------------------------ plan feature CRUD
def test_plan_features_can_be_created_and_updated_by_superadmin():
    login = client.post("/api/v1/auth/login", json={
        "email": settings.SUPERADMIN_EMAIL, "password": settings.SUPERADMIN_PASSWORD})
    h = {"Authorization": f"Bearer {login.json()['access_token']}"}
    name = f"feat_{uuid.uuid4().hex[:6]}"

    created = client.post("/api/v1/admin/plans", headers=h, json={
        "name": name, "max_documents": 5, "features": {"answer_customization": True}})
    assert created.status_code == 201
    assert created.json()["features"]["answer_customization"] is True
    pid = created.json()["id"]

    # Default is off when features are omitted
    other = client.post("/api/v1/admin/plans", headers=h, json={"name": f"{name}x", "max_documents": 1})
    assert other.json()["features"]["answer_customization"] is False

    upd = client.patch(f"/api/v1/admin/plans/{pid}", headers=h,
                       json={"features": {"answer_customization": False}})
    assert upd.status_code == 200
    assert upd.json()["features"]["answer_customization"] is False
    # Updating other fields leaves features alone
    keep = client.patch(f"/api/v1/admin/plans/{pid}", headers=h, json={"max_documents": 9})
    assert keep.json()["features"]["answer_customization"] is False
