"""Global pytest fixtures and test configuration."""

import uuid
import pytest
from app.core.config import settings
from app.core.rate_limiter import limiter
from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.models.plan import Plan
from app.models.tenant import Tenant
from app.schemas.admin import BrandCreateRequest
from app.services.admin_service import onboard_brand

# Tests run without a real OpenAI key, so force deterministic mock AI for the suite.
settings.USE_MOCK_AI = True
# Mock embeddings have no meaningful similarity scores, so don't filter on them;
# the confidence gate is exercised explicitly where needed, not via a global threshold.
settings.RETRIEVAL_MIN_SCORE = 0.0
# Keep guardrail screening deterministic (rules only) in tests.
settings.GUARDRAIL_LLM_ENABLED = False

# Tests must be hermetic and not depend on an ambient Redis (rate limiter / semantic
# cache). Force both to their in-process / disabled forms regardless of REDIS_URL.
settings.REDIS_URL = ""
import app.core.rate_limiter as _rate_limiter  # noqa: E402
_rate_limiter.limiter = _rate_limiter.InMemoryRateLimiter()
import app.services.semantic_cache as _semantic_cache  # noqa: E402
_semantic_cache._redis = None
_semantic_cache._redis_init = True  # mark initialized-and-disabled


@pytest.fixture(scope="session", autouse=True)
def _purge_test_tenants():
    """Remove tenants the suite provisions into the live DB, so test data never leaks
    into the real brand list. Pre-existing tenants (e.g. roast-and-root, system-admin)
    are snapshotted and preserved; only tenants created during the run are deleted,
    along with their Qdrant vectors.
    """
    db = SessionLocal()
    try:
        preexisting = {row[0] for row in db.query(Tenant.id).all()}
        preexisting_plans = {row[0] for row in db.query(Plan.name).all()}
    finally:
        db.close()

    yield

    db = SessionLocal()
    try:
        created = [row[0] for row in db.query(Tenant.id).all() if row[0] not in preexisting]
        if created:
            db.query(Tenant).filter(Tenant.id.in_(created)).delete(synchronize_session=False)
        # Remove test-created plans too, keeping the seeded ones (trial/starter/pro).
        new_plans = [row[0] for row in db.query(Plan.name).all() if row[0] not in preexisting_plans]
        if new_plans:
            db.query(Plan).filter(Plan.name.in_(new_plans)).delete(synchronize_session=False)
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

    # Best-effort purge of the test tenants' vectors from the shared Qdrant collection.
    try:
        from qdrant_client.http import models
        from app.core.qdrant import get_qdrant_client
        if preexisting:
            get_qdrant_client().delete(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                points_selector=models.FilterSelector(
                    filter=models.Filter(must_not=[
                        models.FieldCondition(
                            key="tenant_id",
                            match=models.MatchAny(any=[str(t) for t in preexisting]),
                        )
                    ])
                ),
            )
    except Exception:
        pass


@pytest.fixture(autouse=True)
def reset_test_state(request):
    """Reset rate limiter and clear test client cookies before and after each test."""
    limiter.reset()
    client = getattr(request.module, "client", None)
    if client and hasattr(client, "cookies"):
        client.cookies.clear()
    yield
    limiter.reset()
    if client and hasattr(client, "cookies"):
        client.cookies.clear()


def provision_test_brand(
    company_name: str = "Test Brand",
    email: str = None,
    password: str = "Password123!",
    plan: str = "starter",
):
    """Helper for test suites to provision a brand tenant, owner user, and widget API key."""
    if not email:
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    db = SessionLocal()
    try:
        brand = onboard_brand(
            db,
            BrandCreateRequest(
                company_name=company_name,
                email=email,
                password=password,
                plan=plan,
            ),
        )
        token = create_access_token(
            {
                "user_id": str(brand.owner_user_id),
                "tenant_id": str(brand.tenant_id),
                "role": "owner",
            }
        )
        return {
            "tenant_id": str(brand.tenant_id),
            "user_id": str(brand.owner_user_id),
            "access_token": token,
            "public_key": brand.public_api_key,
            "email": email,
            "password": password,
        }
    finally:
        db.close()
