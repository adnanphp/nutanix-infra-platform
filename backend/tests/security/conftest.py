"""Shared fixtures for security tests."""

import pytest
from app.api.main import app
from app.api.v1.auth_deps import get_current_user
from app.api.v1.deps import get_vm_service
from app.application.vm_service import VMService
from app.domain.user import Role, User
from app.infrastructure.db.fake_repository import FakeVMRepository
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient
from fastapi.testclient import TestClient


class _FakeOpRepo:
    def __init__(self) -> None:
        self._ops: list = []
        self._next = 1

    def add(self, op):
        op.id = self._next
        self._next += 1
        self._ops.append(op)
        return op

    def list_for_vm(self, vm_ext_id: str, limit: int = 50):
        return list(reversed([o for o in self._ops if o.vm_ext_id == vm_ext_id]))[:limit]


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
    service = VMService(repo, FakeAHVClient(), _FakeOpRepo())

    def _get_service():
        return service

    current = {"user": _make_user(Role.ADMIN, org=1)}

    def _get_user():
        return current["user"]

    app.dependency_overrides[get_vm_service] = _get_service
    app.dependency_overrides[get_current_user] = _get_user

    def set_user(role: Role = Role.ADMIN, org: int = 1) -> None:
        current["user"] = _make_user(role, org)

    yield TestClient(app), set_user, service
    app.dependency_overrides.clear()
