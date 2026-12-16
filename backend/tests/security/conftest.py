"""Shared fixtures for security tests."""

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
        return list(reversed([o for o in self._ops if o.vm_ext_id == vm_ext_id]))[:limit]


class _FakeUserRepo:
    """Minimal user repo — only `get_by_id` needed for tenant checks."""

    def __init__(self) -> None:
        self._users: dict[int, User] = {}

    def register(self, user: User) -> None:
        if user.id is not None:
            self._users[user.id] = user

    def get_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    # Minimal stubs to satisfy the Protocol if needed
    def add(self, user: User) -> User:
        self.register(user)
        return user

    def get_by_email(self, email: str) -> User | None:
        return next((u for u in self._users.values() if u.email == email), None)

    def list_by_org(self, org_id: int) -> list[User]:
        return [u for u in self._users.values() if u.organization_id == org_id]

    def count_by_org(self, org_id: int) -> int:
        return len(self.list_by_org(org_id))


def _make_user(role: Role, org: int) -> User:
    return User(
        id=1,
        email="sec@acme.com",
        password_hash="x",
        organization_id=org,
        role=role,
    )


@pytest.fixture
def app_with_auth_override():
    """Return (client, set_user) — call set_user(role, org) to switch identity."""
    repo = FakeVMRepository()
    op_repo = _FakeOpRepo()
    user_repo = _FakeUserRepo()
    uow = FakeUnitOfWork(repo, op_repo, FakeOutboxRepository())
    service = VMService(uow, FakeAHVClient())

    def _get_service():
        return service

    def _get_op_repo():
        return op_repo

    def _get_user_repo():
        return user_repo

    current = {"user": _make_user(Role.ADMIN, org=1)}
    user_repo.register(current["user"])

    def _get_user():
        return current["user"]

    app.dependency_overrides[get_vm_service] = _get_service
    app.dependency_overrides[get_current_user] = _get_user
    app.dependency_overrides[get_operation_repo] = _get_op_repo
    app.dependency_overrides[get_user_repo] = _get_user_repo

    def set_user(role: Role = Role.ADMIN, org: int = 1) -> None:
        current["user"] = _make_user(role, org)
        user_repo.register(current["user"])

    yield TestClient(app), set_user, service
    app.dependency_overrides.clear()
