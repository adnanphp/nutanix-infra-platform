"""Unit tests for get_current_user and require_role dependencies."""

import pytest
from app.api.v1.auth_deps import get_current_user, require_role
from app.api.v1.deps import get_auth_service
from app.application.auth_service import AuthService
from app.domain.user import Organization, Role, User
from app.infrastructure.security.jwt_codec import PyJwtTokenCodec
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

# --- In-memory fakes (same shape as test_auth_service.py) ---


class FakeOrgRepo:
    def __init__(self):
        self._orgs: dict[int, Organization] = {}
        self._next_id = 1

    def add(self, org: Organization) -> Organization:
        org.id = self._next_id
        self._next_id += 1
        self._orgs[org.id] = org
        return org

    def get_by_id(self, org_id: int) -> Organization | None:
        return self._orgs.get(org_id)

    def get_by_name(self, name: str) -> Organization | None:
        return next((o for o in self._orgs.values() if o.name == name), None)

    def list_all(self):
        return list(self._orgs.values())


class FakeUserRepo:
    def __init__(self):
        self._users: dict[int, User] = {}
        self._next_id = 1

    def add(self, user: User) -> User:
        user.id = self._next_id
        self._next_id += 1
        self._users[user.id] = user
        return user

    def get_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    def get_by_email(self, email: str) -> User | None:
        return next((u for u in self._users.values() if u.email == email), None)

    def list_by_org(self, org_id: int) -> list[User]:
        return [u for u in self._users.values() if u.organization_id == org_id]

    def count_by_org(self, org_id: int) -> int:
        return len(self.list_by_org(org_id))


# --- Test app with one protected route ---


@pytest.fixture
def app_and_service():
    """Build a minimal FastAPI app with one protected route, plus the AuthService."""
    svc = AuthService(
        FakeUserRepo(),
        FakeOrgRepo(),
        Argon2PasswordHasher(),
        PyJwtTokenCodec(),
    )
    app = FastAPI()

    def override_auth():
        return svc

    app.dependency_overrides[get_auth_service] = override_auth

    @app.get("/protected")
    def protected(user: User = Depends(get_current_user)) -> dict[str, str]:
        return {"email": user.email, "role": user.role.value}

    @app.get("/admin-only")
    def admin_only(
        user: User = Depends(require_role(Role.ADMIN)),
    ) -> dict[str, str]:
        return {"email": user.email}

    @app.get("/operator-or-admin")
    def op_or_admin(
        user: User = Depends(require_role(Role.ADMIN, Role.OPERATOR)),
    ) -> dict[str, str]:
        return {"email": user.email}

    return app, svc


def _make_user_and_token(svc: AuthService, email: str, role: Role) -> tuple[User, str]:
    svc.register(
        email=email,
        password="password123",
        organization_name=f"org-{email}",  # unique per test user
        role=role,
    )
    user, tokens = svc.login(email, "password123")
    return user, tokens.access_token


def _make_user_in_existing_org(
    svc: AuthService, email: str, role: Role, org_id: int
) -> tuple[User, str]:
    svc.register(
        email=email,
        password="password123",
        organization_id=org_id,
        role=role,
    )
    user, tokens = svc.login(email, "password123")
    return user, tokens.access_token


def test_protected_with_valid_token(app_and_service):
    app, svc = app_and_service
    _user, token = _make_user_and_token(svc, "a@acme.com", Role.ADMIN)
    client = TestClient(app)
    r = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "a@acme.com"
    assert r.json()["role"] == "admin"


def test_protected_without_header_401(app_and_service):
    app, _ = app_and_service
    client = TestClient(app)
    r = client.get("/protected")
    assert r.status_code == 401


def test_protected_with_wrong_scheme_401(app_and_service):
    app, svc = app_and_service
    _user, token = _make_user_and_token(svc, "b@acme.com", Role.VIEWER)
    client = TestClient(app)
    # Use "Token" instead of "Bearer"
    r = client.get("/protected", headers={"Authorization": f"Token {token}"})
    assert r.status_code == 401


def test_protected_with_malformed_token_401(app_and_service):
    app, _ = app_and_service
    client = TestClient(app)
    r = client.get("/protected", headers={"Authorization": "Bearer not-a-jwt"})
    assert r.status_code == 401


def test_protected_with_refresh_token_401(app_and_service):
    app, svc = app_and_service
    _user, _access = _make_user_and_token(svc, "c@acme.com", Role.VIEWER)
    _user2, tokens = svc.login("c@acme.com", "password123")
    client = TestClient(app)
    r = client.get(
        "/protected",
        headers={"Authorization": f"Bearer {tokens.refresh_token}"},
    )
    assert r.status_code == 401


def test_protected_with_inactive_user_401(app_and_service):
    app, svc = app_and_service
    user, token = _make_user_and_token(svc, "d@acme.com", Role.ADMIN)
    # Simulate deactivation after token was issued
    user.is_active = False
    # Persist it back via the fake repo (need to go through add()? we mutated
    # the same instance — the fake repo holds a reference so this works)
    client = TestClient(app)
    r = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


# --- RBAC matrix ---


def test_admin_allowed_on_admin_endpoint(app_and_service):
    app, svc = app_and_service
    _user, token = _make_user_and_token(svc, "admin@acme.com", Role.ADMIN)
    client = TestClient(app)
    r = client.get("/admin-only", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200


def test_operator_denied_on_admin_endpoint(app_and_service):
    app, svc = app_and_service
    _user, token = _make_user_and_token(svc, "op@acme.com", Role.OPERATOR)
    client = TestClient(app)
    r = client.get("/admin-only", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403


def test_viewer_denied_on_admin_endpoint(app_and_service):
    app, svc = app_and_service
    _user, token = _make_user_and_token(svc, "v@acme.com", Role.VIEWER)
    client = TestClient(app)
    r = client.get("/admin-only", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403


def test_operator_allowed_on_operator_or_admin_endpoint(app_and_service):
    app, svc = app_and_service
    _user, token = _make_user_and_token(svc, "op2@acme.com", Role.OPERATOR)
    client = TestClient(app)
    r = client.get("/operator-or-admin", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200


def test_viewer_denied_on_operator_or_admin_endpoint(app_and_service):
    app, svc = app_and_service
    _user, token = _make_user_and_token(svc, "v2@acme.com", Role.VIEWER)
    client = TestClient(app)
    r = client.get("/operator-or-admin", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403
