"""Superadmin plan management CRUD + quota-from-DB tests."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.seed import seed_superadmin
from app.db.session import SessionLocal
from app.main import app
from tests.conftest import provision_test_brand

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def ensure_superadmin_seeded():
    db = SessionLocal()
    try:
        seed_superadmin(db)
    finally:
        db.close()


def _admin_headers():
    res = client.post(
        "/api/v1/auth/login",
        json={"email": settings.SUPERADMIN_EMAIL, "password": settings.SUPERADMIN_PASSWORD},
    )
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_plan_crud_lifecycle():
    h = _admin_headers()
    name = f"ent_{uuid.uuid4().hex[:6]}"

    # Create
    res = client.post("/api/v1/admin/plans", headers=h, json={
        "name": name, "display_name": "Enterprise", "price_cents": 999900,
        "max_documents": 5000, "max_messages_per_month": None,  # unlimited messages
    })
    assert res.status_code == 201, res.text
    plan = res.json()
    plan_id = plan["id"]
    assert plan["name"] == name
    assert plan["max_messages_per_month"] is None  # unlimited

    # Duplicate name rejected
    dup = client.post("/api/v1/admin/plans", headers=h, json={"name": name, "max_documents": 1})
    assert dup.status_code == 409

    # List includes it (plus the seeded trial/starter/pro)
    lst = client.get("/api/v1/admin/plans", headers=h)
    assert lst.status_code == 200
    names = {p["name"] for p in lst.json()["plans"]}
    assert {"trial", "starter", "pro", name}.issubset(names)

    # Update
    upd = client.patch(f"/api/v1/admin/plans/{plan_id}", headers=h, json={"max_documents": 7000})
    assert upd.status_code == 200
    assert upd.json()["max_documents"] == 7000

    # Delete (not in use) -> 204
    dele = client.delete(f"/api/v1/admin/plans/{plan_id}", headers=h)
    assert dele.status_code == 204
    assert client.get(f"/api/v1/admin/plans/{plan_id}", headers=h).status_code == 404


def test_delete_in_use_plan_blocked():
    h = _admin_headers()
    name = f"used_{uuid.uuid4().hex[:6]}"
    res = client.post("/api/v1/admin/plans", headers=h, json={"name": name, "max_documents": 3})
    plan_id = res.json()["id"]
    # Put a brand on this plan
    provision_test_brand(company_name="Plan Co", email=f"plan_{uuid.uuid4().hex[:8]}@example.com", plan=name)

    blocked = client.delete(f"/api/v1/admin/plans/{plan_id}", headers=h)
    assert blocked.status_code == 409
    assert "using it" in blocked.json()["detail"]


def test_non_superadmin_cannot_manage_plans():
    brand = provision_test_brand(company_name="NoAccess Co", email=f"na_{uuid.uuid4().hex[:8]}@example.com")
    owner_h = {"Authorization": f"Bearer {brand['access_token']}"}
    assert client.get("/api/v1/admin/plans", headers=owner_h).status_code == 403
    assert client.post("/api/v1/admin/plans", headers=owner_h, json={"name": "x", "max_documents": 1}).status_code == 403


def test_quota_reads_limits_from_db_plan():
    """A document quota is enforced from the DB plan's max_documents."""
    h = _admin_headers()
    name = f"q_{uuid.uuid4().hex[:6]}"
    client.post("/api/v1/admin/plans", headers=h, json={"name": name, "max_documents": 1})
    brand = provision_test_brand(company_name="Q Co", email=f"q_{uuid.uuid4().hex[:8]}@example.com", plan=name)
    bh = {"Authorization": f"Bearer {brand['access_token']}"}

    first = client.post("/api/v1/documents/faq", headers=bh,
                        json={"title": "A", "faq_text": "first knowledge entry."})
    assert first.status_code == 202
    second = client.post("/api/v1/documents/faq", headers=bh,
                         json={"title": "B", "faq_text": "second knowledge entry."})
    assert second.status_code == 402  # limit of 1 from the DB plan
