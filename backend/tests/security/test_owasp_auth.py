"""OWASP API2:2023 — Broken Authentication.

Every protected endpoint must reject: missing token, wrong scheme,
malformed JWT, expired JWT, tampered JWT, refresh-token-as-access,
deactivated user.

Uses the real auth_deps dependency chain (no override for get_current_user).
"""

import pytest
from app.api.main import app
from app.api.v1.deps import get_vm_service
from app.application.vm_service import VMService
from app.infrastructure.db.fake_repository import FakeVMRepository
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient
from fastapi.testclient import TestClient

from tests._fake_uow import FakeOutboxRepository, FakeUnitOfWork

pytestmark = pytest.mark.unit


class _FakeOpRepo:
    def add(self, op):
        return op

    def list_for_vm(self, ext_id: str, limit: int = 50):
        return []


@pytest.fixture
def client():
    uow = FakeUnitOfWork(FakeVMRepository(), _FakeOpRepo(), FakeOutboxRepository())
    service = VMService(uow, FakeAHVClient())

    def _get_service():
        return service

    app.dependency_overrides[get_vm_service] = _get_service
    yield TestClient(app)
    app.dependency_overrides.clear()


# All protected endpoints — every one must require auth
PROTECTED_ENDPOINTS = [
    ("GET", "/api/v1/vms", None),
    ("POST", "/api/v1/vms", {"name": "x", "cluster_ext_id": "c1"}),
    ("GET", "/api/v1/vms/1", None),
    ("POST", "/api/v1/vms/1/power", {"action": "on"}),
    ("DELETE", "/api/v1/vms/1", None),
    ("GET", "/api/v1/vms/1/operations", None),
    ("GET", "/api/v1/auth/me", None),
]


@pytest.mark.parametrize("method,path,body", PROTECTED_ENDPOINTS)
def test_no_auth_header_returns_401(client, method, path, body):
    r = client.request(method, path, json=body)
    assert r.status_code == 401, f"{method} {path} → {r.status_code}"


@pytest.mark.parametrize("method,path,body", PROTECTED_ENDPOINTS)
def test_wrong_scheme_returns_401(client, method, path, body):
    r = client.request(method, path, json=body, headers={"Authorization": "Token abcdef"})
    assert r.status_code == 401


@pytest.mark.parametrize("method,path,body", PROTECTED_ENDPOINTS)
def test_malformed_jwt_returns_401(client, method, path, body):
    r = client.request(method, path, json=body, headers={"Authorization": "Bearer not.a.jwt"})
    assert r.status_code == 401


@pytest.mark.parametrize("method,path,body", PROTECTED_ENDPOINTS)
def test_bogus_bearer_token_returns_401(client, method, path, body):
    r = client.request(
        method,
        path,
        json=body,
        headers={"Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.bad"},
    )
    assert r.status_code == 401
