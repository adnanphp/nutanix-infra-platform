"""End-to-end test — real FastAPI app, real PostgreSQL, fake AHV upstream.

The auth user and organization are seeded in the DB so FK constraints
(vms.organization_id, operations.user_id) are satisfied on real inserts.
"""

import pytest
from app.api.main import app
from app.api.v1.auth_deps import get_current_user
from app.api.v1.deps import (
    get_db_session,
    get_operation_repo,
    get_user_repo,
    get_vm_service,
)
from app.application.vm_service import VMService
from app.domain.user import Role, User
from app.infrastructure.db.repositories import (
    SqlOperationRepository,
    SqlVMRepository,
)
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

pytestmark = pytest.mark.integration


@pytest.fixture
def fake_ahv() -> FakeAHVClient:
    return FakeAHVClient()


@pytest.fixture
def client(pg_engine, seeded_org, seeded_user, fake_ahv):
    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)

    def _override_service():
        db = SessionLocal()
        try:
            yield VMService(
                SqlVMRepository(db),
                fake_ahv,
                SqlOperationRepository(db),
            )
        finally:
            db.close()

    def _override_db_session():
        # Routes that take a raw Session (e.g. GET /operations/{id}) must
        # use the SAME testcontainers DB as the overridden service — not
        # the default engine which points to the dev postgres.
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def _override_op_repo():
        db = SessionLocal()
        try:
            yield SqlOperationRepository(db)
        finally:
            db.close()

    def _override_user_repo():
        from app.infrastructure.db.repositories_auth import SqlUserRepository

        db = SessionLocal()
        try:
            yield SqlUserRepository(db)
        finally:
            db.close()

    def _override_user():
        return User(
            id=seeded_user,
            email="seeded@test.local",
            password_hash="not-a-real-hash",
            organization_id=seeded_org,
            role=Role.ADMIN,
            full_name="Seeded User",
        )

    app.dependency_overrides[get_vm_service] = _override_service
    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_db_session] = _override_db_session
    app.dependency_overrides[get_operation_repo] = _override_op_repo
    app.dependency_overrides[get_user_repo] = _override_user_repo
    yield TestClient(app)
    app.dependency_overrides.clear()


def _create_vm_sync(client, **payload) -> dict:
    """POST /vms (202) then poll for the result. Works in test env where
    the task runs synchronously after enqueue."""
    r = client.post("/api/v1/vms", json=payload)
    assert r.status_code == 202, f"expected 202, got {r.status_code}: {r.text}"
    op_id = r.json()["operation_id"]
    poll = client.get(f"/api/v1/operations/{op_id}")
    assert poll.status_code == 200, poll.text
    data = poll.json()
    assert data["status"] == "succeeded", f"operation failed: {data}"
    assert data["result"] is not None
    return data["result"]


def test_full_lifecycle(client):
    vm = _create_vm_sync(client, name="web-01", cluster_ext_id="c1")
    vm_id = vm["id"]
    assert vm["power_state"] == "OFF"

    r = client.get(f"/api/v1/vms/{vm_id}")
    assert r.status_code == 200

    r = client.post(f"/api/v1/vms/{vm_id}/power", json={"action": "on"})
    assert r.status_code == 200, r.text
    assert r.json()["power_state"] == "ON"

    r = client.get(f"/api/v1/vms/{vm_id}")
    assert r.json()["power_state"] == "ON"

    r = client.get("/api/v1/vms?power_state=ON")
    assert r.json()["total"] == 1

    r = client.delete(f"/api/v1/vms/{vm_id}")
    assert r.status_code == 204

    r = client.get(f"/api/v1/vms/{vm_id}")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_error_envelope_from_real_db(client):
    r = client.get("/api/v1/vms/99999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_request_id_roundtrip(client):
    r = client.get("/api/v1/vms", headers={"X-Request-ID": "e2e-trace-42"})
    assert r.headers["X-Request-ID"] == "e2e-trace-42"
