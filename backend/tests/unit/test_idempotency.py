"""Idempotency key tests for POST /vms.

Contract:
  - Same X-Idempotency-Key + same user → same operation (no duplicate VM)
  - Different keys → different operations
  - No key → new operation every time
  - Same key + different org → different operations (org-scoped)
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
    user_repo = _FakeUserRepo()
    uow = FakeUnitOfWork(FakeVMRepository(), op_repo, FakeOutboxRepository())
    service = VMService(uow, FakeAHVClient())
    user = User(
        id=1,
        email="idem@acme.com",
        password_hash="x",
        organization_id=1,
        role=Role.ADMIN,
    )
    user_repo.register(user)

    app.dependency_overrides[get_vm_service] = lambda: service
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_operation_repo] = lambda: op_repo
    app.dependency_overrides[get_user_repo] = lambda: user_repo
    yield TestClient(app), op_repo
    app.dependency_overrides.clear()


def test_same_key_returns_same_operation(client):
    """POST twice with the same key → one operation, one VM."""
    c, op_repo = client
    key = "test-key-1"
    headers = {"X-Idempotency-Key": key}

    r1 = c.post("/api/v1/vms", json={"name": "vm-1", "cluster_ext_id": "c1"}, headers=headers)
    r2 = c.post("/api/v1/vms", json={"name": "vm-1", "cluster_ext_id": "c1"}, headers=headers)

    assert r1.status_code == 202
    assert r2.status_code == 202
    assert r1.json()["operation_id"] == r2.json()["operation_id"]
    # r1 creates 2 ops (route handle + service audit). r2 hits idempotency
    # and creates NO new ops. Total stays at 2.
    assert len(op_repo._ops) == 2


def test_different_keys_create_separate_operations(client):
    c, op_repo = client
    r1 = c.post(
        "/api/v1/vms",
        json={"name": "vm-1", "cluster_ext_id": "c1"},
        headers={"X-Idempotency-Key": "key-a"},
    )
    r2 = c.post(
        "/api/v1/vms",
        json={"name": "vm-2", "cluster_ext_id": "c1"},
        headers={"X-Idempotency-Key": "key-b"},
    )
    assert r1.json()["operation_id"] != r2.json()["operation_id"]
    assert len(op_repo._ops) == 4  # 2 POSTs x 2 ops each


def test_no_key_creates_new_operation_each_time(client):
    c, op_repo = client
    r1 = c.post("/api/v1/vms", json={"name": "vm-1", "cluster_ext_id": "c1"})
    r2 = c.post("/api/v1/vms", json={"name": "vm-1", "cluster_ext_id": "c1"})
    assert r1.status_code == 202
    assert r2.status_code == 202
    assert r1.json()["operation_id"] != r2.json()["operation_id"]
    assert len(op_repo._ops) == 4  # 2 POSTs x 2 ops each
