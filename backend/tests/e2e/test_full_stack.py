"""End-to-end test — real FastAPI app, real PostgreSQL, fake AHV upstream.

This is the closest test to "manual curl walkthrough" that runs in CI.
No mocks for the app layer, no mocks for the DB. Only the AHV upstream
is faked (since Phase 1 isn't deployed in CI for the backend job).

Important: the FakeAHVClient instance must be SHARED across requests —
it stores its VM state in memory, and create_vm persists the upstream
ext_id there. If a new FakeAHVClient were created per request, power
operations would fail because the VM wouldn't exist in the fake's state.
"""

import pytest
from app.api.main import app
from app.api.v1.deps import get_vm_service
from app.application.vm_service import VMService
from app.infrastructure.db.repositories import SqlVMRepository
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

pytestmark = pytest.mark.integration


@pytest.fixture
def fake_ahv() -> FakeAHVClient:
    """Shared fake AHV client for a single test — VM state persists across requests."""
    return FakeAHVClient()


@pytest.fixture
def client(pg_engine, fake_ahv):
    """Full-stack client: real FastAPI + real SQL + shared fake AHV."""
    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)

    def _override():
        db = SessionLocal()
        try:
            service = VMService(SqlVMRepository(db), fake_ahv)
            yield service
        finally:
            db.close()

    app.dependency_overrides[get_vm_service] = _override
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_full_lifecycle(client):
    # Create
    r = client.post("/api/v1/vms", json={"name": "web-01", "cluster_ext_id": "c1"})
    assert r.status_code == 201
    vm = r.json()
    vm_id = vm["id"]
    assert vm["power_state"] == "OFF"
    assert vm["ext_id"]

    # Read
    r = client.get(f"/api/v1/vms/{vm_id}")
    assert r.status_code == 200
    assert r.json()["name"] == "web-01"

    # Power on — uses the same fake_ahv instance that holds this VM
    r = client.post(f"/api/v1/vms/{vm_id}/power", json={"action": "on"})
    assert r.status_code == 200, f"power failed: {r.status_code} {r.text}"
    assert r.json()["power_state"] == "ON"

    # Confirm the DB row was updated
    r = client.get(f"/api/v1/vms/{vm_id}")
    assert r.json()["power_state"] == "ON"

    # Filter by power state
    r = client.get("/api/v1/vms?power_state=ON")
    assert r.json()["total"] == 1
    assert r.json()["data"][0]["id"] == vm_id

    # Delete
    r = client.delete(f"/api/v1/vms/{vm_id}")
    assert r.status_code == 204

    # Confirm gone
    r = client.get(f"/api/v1/vms/{vm_id}")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_error_envelope_from_real_db(client):
    r = client.get("/api/v1/vms/99999")
    assert r.status_code == 404
    body = r.json()
    assert body["error"]["code"] == "not_found"


def test_request_id_roundtrip(client):
    r = client.get("/api/v1/vms", headers={"X-Request-ID": "e2e-trace-42"})
    assert r.headers["X-Request-ID"] == "e2e-trace-42"
