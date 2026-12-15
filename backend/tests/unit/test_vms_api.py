"""API tests for /api/v1/vms — override VMService with a fake."""

from collections.abc import Generator

import pytest
from app.api.main import app
from app.api.v1.deps import get_vm_service
from app.application.vm_service import VMService
from app.infrastructure.db.fake_repository import FakeVMRepository
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient
from fastapi.testclient import TestClient


@pytest.fixture
def client_with_fake_service() -> Generator[TestClient, None, None]:
    service = VMService(FakeVMRepository(), FakeAHVClient())
    app.dependency_overrides[get_vm_service] = lambda: service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_create_vm_via_api(client_with_fake_service):
    r = client_with_fake_service.post(
        "/api/v1/vms",
        json={"name": "web-01", "cluster_ext_id": "cluster-1", "memory_size_mib": 2048},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "web-01"
    assert body["power_state"] == "OFF"
    assert body["ext_id"] is not None
    assert body["id"] > 0


def test_list_vms_empty(client_with_fake_service):
    r = client_with_fake_service.get("/api/v1/vms")
    assert r.status_code == 200
    body = r.json()
    assert body["data"] == []
    assert body["total"] == 0


def test_create_then_get_vm(client_with_fake_service):
    created = client_with_fake_service.post(
        "/api/v1/vms",
        json={"name": "vm-1", "cluster_ext_id": "c1"},
    ).json()
    r = client_with_fake_service.get(f"/api/v1/vms/{created['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "vm-1"


def test_get_missing_vm_returns_404(client_with_fake_service):
    r = client_with_fake_service.get("/api/v1/vms/999")
    assert r.status_code == 404


def test_power_vm(client_with_fake_service):
    created = client_with_fake_service.post(
        "/api/v1/vms",
        json={"name": "p", "cluster_ext_id": "c1"},
    ).json()
    r = client_with_fake_service.post(f"/api/v1/vms/{created['id']}/power", json={"action": "on"})
    assert r.status_code == 200
    assert r.json()["power_state"] == "ON"


def test_power_invalid_action_returns_422(client_with_fake_service):
    created = client_with_fake_service.post(
        "/api/v1/vms",
        json={"name": "p", "cluster_ext_id": "c1"},
    ).json()
    r = client_with_fake_service.post(
        f"/api/v1/vms/{created['id']}/power", json={"action": "explode"}
    )
    assert r.status_code == 422  # Pydantic pattern validation


def test_delete_vm(client_with_fake_service):
    created = client_with_fake_service.post(
        "/api/v1/vms",
        json={"name": "d", "cluster_ext_id": "c1"},
    ).json()
    r = client_with_fake_service.delete(f"/api/v1/vms/{created['id']}")
    assert r.status_code == 204
    assert client_with_fake_service.get(f"/api/v1/vms/{created['id']}").status_code == 404


def test_create_vm_upstream_failure_returns_502(client_with_fake_service):
    # Reach into the fake service to make the upstream fail
    service: VMService = app.dependency_overrides[get_vm_service]()
    service._ahv.fail_create = True  # type: ignore[attr-defined]
    r = client_with_fake_service.post("/api/v1/vms", json={"name": "x", "cluster_ext_id": "c1"})
    assert r.status_code == 502
    body = r.json()
    assert "error" in body
    assert body["error"]["code"] == "upstream_error"
    assert "create failed" in body["error"]["message"].lower()


def test_operations_endpoint(client_with_fake_service):
    created = client_with_fake_service.post(
        "/api/v1/vms",
        json={"name": "op-test", "cluster_ext_id": "c1"},
    ).json()
    r = client_with_fake_service.get(f"/api/v1/vms/{created['id']}/operations")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    assert body["data"][0]["action"] == "create"


def test_error_envelope_for_404(client_with_fake_service):
    r = client_with_fake_service.get("/api/v1/vms/9999")
    assert r.status_code == 404
    body = r.json()
    assert "error" in body
    assert body["error"]["code"] == "not_found"


def test_request_id_header_present(client_with_fake_service):
    r = client_with_fake_service.get("/api/v1/vms")
    assert "X-Request-ID" in r.headers
    assert r.headers["X-Request-ID"]


def test_request_id_echoed_if_provided(client_with_fake_service):
    r = client_with_fake_service.get("/api/v1/vms", headers={"X-Request-ID": "test-123"})
    assert r.headers["X-Request-ID"] == "test-123"


def test_filter_query_params_accepted(client_with_fake_service):
    # Create two VMs and power one on
    created1 = client_with_fake_service.post(
        "/api/v1/vms",
        json={"name": "web-01", "cluster_ext_id": "c1"},
    ).json()
    client_with_fake_service.post(
        "/api/v1/vms",
        json={"name": "db-01", "cluster_ext_id": "c1"},
    )
    client_with_fake_service.post(f"/api/v1/vms/{created1['id']}/power", json={"action": "on"})
    r = client_with_fake_service.get("/api/v1/vms?power_state=ON")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["data"][0]["name"] == "web-01"
