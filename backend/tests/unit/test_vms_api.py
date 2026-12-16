"""API tests for /api/v1/vms — auth + RBAC + org scoping."""

import pytest
from app.api.main import app
from app.api.v1.auth_deps import get_current_user
from app.api.v1.deps import get_operation_repo, get_user_repo, get_vm_service
from app.application.vm_service import VMService
from app.domain.user import Role, User
from app.infrastructure.db.fake_repository import FakeVMRepository
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient
from fastapi.testclient import TestClient

from tests._fake_uow import FakeOutboxRepository, FakeUnitOfWork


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

    def add_no_commit(self, op):
        return self.add(op)

    def get_by_id(self, op_id: int):
        for op in self._ops:
            if op.id == op_id:
                return op
        return None

    def update(self, op):
        for i, existing in enumerate(self._ops):
            if existing.id == op.id:
                self._ops[i] = op
                return op
        raise ValueError(f"operation {op.id} not found")

    def get_by_idempotency_key(self, user_id: int, idempotency_key: str):
        for op in self._ops:
            if op.user_id == user_id and op.idempotency_key == idempotency_key:
                return op
        return None

    def list_for_vm(self, vm_ext_id: str, limit: int = 50):
        matching = [o for o in self._ops if o.vm_ext_id == vm_ext_id]
        return list(reversed(matching))[:limit]


def _create_vm_sync(client, **payload) -> dict:
    """POST /vms (202) then poll GET /operations/{id} for the result.

    In test environment the route runs the task synchronously, so by the
    time POST returns the operation is already SUCCEEDED. We still need to
    poll to extract the VM data from the operation's `result`.

    Returns the VM data dict, matching the shape a client would get from
    GET /vms/{id}.
    """
    r = client.post("/api/v1/vms", json=payload)
    assert r.status_code == 202, f"expected 202, got {r.status_code}: {r.text}"
    op_id = r.json()["operation_id"]

    poll = client.get(f"/api/v1/operations/{op_id}")
    assert poll.status_code == 200, poll.text
    data = poll.json()
    assert data["status"] == "succeeded", f"operation did not succeed: {data}"
    assert data["result"] is not None, "operation has no result"
    return data["result"]


class FakeUserRepo:
    def __init__(self) -> None:
        self._users: dict[int, User] = {}

    def register(self, user: User) -> None:
        if user.id is not None:
            self._users[user.id] = user

    def get_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)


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
    op_repo = FakeOperationRepository()
    user_repo = FakeUserRepo()
    uow = FakeUnitOfWork(repo, op_repo, FakeOutboxRepository())
    service = VMService(uow, FakeAHVClient())
    user = _make_user(role, organization_id)
    user_repo.register(user)

    def override_service():
        return service

    def override_user():
        return user

    def override_op_repo():
        return op_repo

    def override_user_repo():
        return user_repo

    app.dependency_overrides[get_vm_service] = override_service
    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_operation_repo] = override_op_repo
    app.dependency_overrides[get_user_repo] = override_user_repo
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
    body = _create_vm_sync(client, name="web-01", cluster_ext_id="c1", memory_size_mib=2048)
    assert body["name"] == "web-01"
    assert body["power_state"] == "OFF"


def test_list_vms_empty(admin_client):
    client, _service, _repo = admin_client
    r = client.get("/api/v1/vms")
    assert r.status_code == 200
    assert r.json()["total"] == 0


def test_create_then_get_vm(admin_client):
    client, _service, _repo = admin_client
    created = _create_vm_sync(client, name="vm-1", cluster_ext_id="c1")
    r = client.get(f"/api/v1/vms/{created['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "vm-1"


def test_get_missing_vm_returns_404(admin_client):
    client, _service, _repo = admin_client
    r = client.get("/api/v1/vms/999")
    assert r.status_code == 404


def test_power_vm(admin_client):
    client, _service, _repo = admin_client
    created = _create_vm_sync(client, name="p", cluster_ext_id="c1")
    r = client.post(f"/api/v1/vms/{created['id']}/power", json={"action": "on"})
    assert r.status_code == 200
    assert r.json()["power_state"] == "ON"


def test_power_invalid_action_returns_422(admin_client):
    client, _service, _repo = admin_client
    created = _create_vm_sync(client, name="p", cluster_ext_id="c1")
    r = client.post(f"/api/v1/vms/{created['id']}/power", json={"action": "explode"})
    assert r.status_code == 422


def test_delete_vm(admin_client):
    client, _service, _repo = admin_client
    created = _create_vm_sync(client, name="d", cluster_ext_id="c1")
    r = client.delete(f"/api/v1/vms/{created['id']}")
    assert r.status_code == 204
    assert client.get(f"/api/v1/vms/{created['id']}").status_code == 404


def test_operations_endpoint(admin_client):
    client, _service, _repo = admin_client
    created = _create_vm_sync(client, name="op-test", cluster_ext_id="c1")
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
    created = _create_vm_sync(client, name="web-01", cluster_ext_id="c1")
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
    body = _create_vm_sync(client, name="op-vm", cluster_ext_id="c1")
    assert body["name"] == "op-vm"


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
