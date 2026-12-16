"""API tests for /api/v1/vms — auth + RBAC + org scoping."""

import pytest
from app.api.main import app
from app.api.v1.auth_deps import get_current_user
from app.api.v1.deps import get_vm_service
from app.application.vm_service import VMService
from app.domain.user import Role, User
from app.infrastructure.db.fake_repository import FakeVMRepository
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient
from fastapi.testclient import TestClient


class FakeOperationRepository:
    """In-memory operation repo for API tests."""

    def __init__(self) -> None:
        self._ops: list = []
        self._next_id = 1

    def add(self, op):
        op.id = self._next_id
        self._next_id += 1
        self._ops.append(op)
        return op

    def list_for_vm(self, vm_ext_id: str, limit: int = 50):
        matching = [o for o in self._ops if o.vm_ext_id == vm_ext_id]
        return list(reversed(matching))[:limit]


def _make_user(role: Role, organization_id: int = 1) -> User:
    return User(
        id=1,
        email="test@acme.com",
        password_hash="x",
        organization_id=organization_id,
        role=role,
    )


def _build_client(
    role: Role = Role.ADMIN,
    organization_id: int = 1,
) -> tuple[TestClient, VMService, FakeVMRepository]:
    """Build a TestClient with auth overridden to a user of the given role."""
    repo = FakeVMRepository()
    service = VMService(repo, FakeAHVClient(), FakeOperationRepository())
    user = _make_user(role, organization_id)

    def override_service():
        return service

    def override_user():
        return user

    app.dependency_overrides[get_vm_service] = override_service
    app.dependency_overrides[get_current_user] = override_user
    return TestClient(app), service, repo


@pytest.fixture
def admin_client():
    client, service, repo = _build_client(Role.ADMIN)
    yield client, service, repo
    app.dependency_overrides.clear()


@pytest.fixture
def operator_client():
    client, service, repo = _build_client(Role.OPERATOR)
    yield client, service, repo
    app.dependency_overrides.clear()


@pytest.fixture
def viewer_client():
    client, service, repo = _build_client(Role.VIEWER)
    yield client, service, repo
    app.dependency_overrides.clear()


# --- Basic authenticated CRUD ---


def test_admin_create_vm_via_api(admin_client):
    client, _service, _repo = admin_client
    r = client.post(
        "/api/v1/vms",
        json={"name": "web-01", "cluster_ext_id": "c1", "memory_size_mib": 2048},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == "web-01"
    assert body["power_state"] == "OFF"


def test_list_vms_empty(admin_client):
    client, _service, _repo = admin_client
    r = client.get("/api/v1/vms")
    assert r.status_code == 200
    assert r.json()["total"] == 0


def test_create_then_get_vm(admin_client):
    client, _service, _repo = admin_client
    created = client.post("/api/v1/vms", json={"name": "vm-1", "cluster_ext_id": "c1"}).json()
    r = client.get(f"/api/v1/vms/{created['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "vm-1"


def test_get_missing_vm_returns_404(admin_client):
    client, _service, _repo = admin_client
    r = client.get("/api/v1/vms/999")
    assert r.status_code == 404


def test_power_vm(admin_client):
    client, _service, _repo = admin_client
    created = client.post("/api/v1/vms", json={"name": "p", "cluster_ext_id": "c1"}).json()
    r = client.post(f"/api/v1/vms/{created['id']}/power", json={"action": "on"})
    assert r.status_code == 200
    assert r.json()["power_state"] == "ON"


def test_power_invalid_action_returns_422(admin_client):
    client, _service, _repo = admin_client
    created = client.post("/api/v1/vms", json={"name": "p", "cluster_ext_id": "c1"}).json()
    r = client.post(f"/api/v1/vms/{created['id']}/power", json={"action": "explode"})
    assert r.status_code == 422


def test_delete_vm(admin_client):
    client, _service, _repo = admin_client
    created = client.post("/api/v1/vms", json={"name": "d", "cluster_ext_id": "c1"}).json()
    r = client.delete(f"/api/v1/vms/{created['id']}")
    assert r.status_code == 204
    assert client.get(f"/api/v1/vms/{created['id']}").status_code == 404


def test_operations_endpoint(admin_client):
    client, _service, _repo = admin_client
    created = client.post("/api/v1/vms", json={"name": "op-test", "cluster_ext_id": "c1"}).json()
    r = client.get(f"/api/v1/vms/{created['id']}/operations")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    op = body["data"][0]
    assert op["user_id"] == 1


def test_error_envelope_for_404(admin_client):
    client, _service, _repo = admin_client
    r = client.get("/api/v1/vms/9999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_filter_query_params_accepted(admin_client):
    client, _service, _repo = admin_client
    created = client.post("/api/v1/vms", json={"name": "web-01", "cluster_ext_id": "c1"}).json()
    client.post(f"/api/v1/vms/{created['id']}/power", json={"action": "on"})
    r = client.get("/api/v1/vms?power_state=ON")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["data"][0]["name"] == "web-01"


# --- RBAC: viewer cannot write ---


def test_viewer_can_list(viewer_client):
    client, _service, _repo = viewer_client
    r = client.get("/api/v1/vms")
    assert r.status_code == 200


def test_viewer_cannot_create(viewer_client):
    client, _service, _repo = viewer_client
    r = client.post("/api/v1/vms", json={"name": "v", "cluster_ext_id": "c1"})
    assert r.status_code == 403


def test_viewer_cannot_power(viewer_client):
    client, _service, repo = viewer_client
    from app.domain.vm import VM

    vm = repo.add(VM(name="seeded", cluster_ext_id="c1", organization_id=1))
    r = client.post(f"/api/v1/vms/{vm.id}/power", json={"action": "on"})
    assert r.status_code == 403


def test_viewer_cannot_delete(viewer_client):
    client, _service, repo = viewer_client
    from app.domain.vm import VM

    vm = repo.add(VM(name="seeded", cluster_ext_id="c1", organization_id=1))
    r = client.delete(f"/api/v1/vms/{vm.id}")
    assert r.status_code == 403


# --- Operator can write ---


def test_operator_can_create(operator_client):
    client, _service, _repo = operator_client
    r = client.post("/api/v1/vms", json={"name": "op-vm", "cluster_ext_id": "c1"})
    assert r.status_code == 201


# --- Cross-org isolation ---


def test_cross_org_get_returns_404(admin_client):
    """User in org 2 tries to access VM belonging to org 1 → 404 (no leak)."""
    client, _service, repo = admin_client
    from app.domain.vm import VM

    vm = repo.add(VM(name="org1-vm", cluster_ext_id="c1", organization_id=1))

    def override_user_org2():
        return _make_user(Role.ADMIN, organization_id=2)

    app.dependency_overrides[get_current_user] = override_user_org2

    r = client.get(f"/api/v1/vms/{vm.id}")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_cross_org_delete_returns_404(admin_client):
    client, _service, repo = admin_client
    from app.domain.vm import VM

    vm = repo.add(VM(name="org1-vm", cluster_ext_id="c1", organization_id=1))

    def override_user_org2():
        return _make_user(Role.ADMIN, organization_id=2)

    app.dependency_overrides[get_current_user] = override_user_org2

    r = client.delete(f"/api/v1/vms/{vm.id}")
    assert r.status_code == 404


def test_list_only_shows_own_org(admin_client):
    client, _service, repo = admin_client
    from app.domain.vm import VM

    repo.add(VM(name="org1-vm", cluster_ext_id="c1", organization_id=1))
    repo.add(VM(name="org2-vm", cluster_ext_id="c1", organization_id=2))

    r = client.get("/api/v1/vms")
    assert r.json()["total"] == 1
    assert r.json()["data"][0]["name"] == "org1-vm"
