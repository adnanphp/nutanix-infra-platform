"""Unit tests for the async VM creation flow.

Contract:
  POST /vms → 202 {operation_id, status_url}
  GET /operations/{id} → {status, result}

In test environment, the route runs the task synchronously after enqueue,
so by the time POST returns, the operation is already SUCCEEDED.
"""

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


class _FakeOpRepo:
    def __init__(self) -> None:
        self._ops: list = []
        self._next = 1

    def add(self, op):
        op.id = self._next
        self._next += 1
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
        return []


class _FakeUserRepo:
    def __init__(self) -> None:
        self._users: dict[int, User] = {}

    def register(self, user: User) -> None:
        if user.id is not None:
            self._users[user.id] = user

    def get_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)


@pytest.fixture
def client():
    op_repo = _FakeOpRepo()
    uow = FakeUnitOfWork(FakeVMRepository(), op_repo, FakeOutboxRepository())
    service = VMService(uow, FakeAHVClient())
    user = User(
        id=1,
        email="async@acme.com",
        password_hash="x",
        organization_id=1,
        role=Role.ADMIN,
    )
    user_repo = _FakeUserRepo()
    user_repo.register(user)

    def _get_service():
        return service

    def _get_user():
        return user

    def _get_op_repo():
        return op_repo

    def _get_user_repo():
        return user_repo

    app.dependency_overrides[get_vm_service] = _get_service
    app.dependency_overrides[get_current_user] = _get_user
    app.dependency_overrides[get_operation_repo] = _get_op_repo
    app.dependency_overrides[get_user_repo] = _get_user_repo
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_post_vms_returns_202_and_operation_handle(client):
    r = client.post(
        "/api/v1/vms",
        json={"name": "async-vm", "cluster_ext_id": "c1"},
    )
    assert r.status_code == 202, r.text
    body = r.json()
    assert "operation_id" in body
    assert "status_url" in body
    assert body["status_url"].startswith("/api/v1/operations/")
    assert body["operation_id"] > 0


def test_post_vms_validation_error_still_422(client):
    """Bad input still fails fast — no operation enqueued."""
    r = client.post(
        "/api/v1/vms",
        json={"name": "", "cluster_ext_id": "c1"},
    )
    assert r.status_code == 422


def test_operation_poll_returns_succeeded_result(client):
    """After POST, the inline task has run — poll should show succeeded."""
    r = client.post(
        "/api/v1/vms",
        json={"name": "poll-test", "cluster_ext_id": "c1"},
    )
    op_id = r.json()["operation_id"]

    poll = client.get(f"/api/v1/operations/{op_id}")
    assert poll.status_code == 200
    data = poll.json()
    assert data["status"] == "succeeded"
    assert data["action"] == "create"
    assert data["result"] is not None
    assert data["result"]["name"] == "poll-test"
    assert data["result"]["power_state"] == "OFF"


def test_operation_not_found_returns_404(client):
    r = client.get("/api/v1/operations/99999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_operation_requires_auth(client):
    """No auth → 401 on the operations endpoint."""
    # Temporarily remove the user override to force real auth path
    saved = app.dependency_overrides.pop(get_current_user, None)
    try:
        r = client.get("/api/v1/operations/1")
        assert r.status_code == 401
    finally:
        if saved is not None:
            app.dependency_overrides[get_current_user] = saved
