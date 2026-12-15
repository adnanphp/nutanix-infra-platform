"""Unit tests for AuthService with in-memory fakes."""

import pytest
from app.application.auth_service import (
    AuthError,
    AuthService,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    OrganizationNotFoundError,
)
from app.domain.user import Organization, Role, User
from app.infrastructure.security.jwt_codec import PyJwtTokenCodec
from app.infrastructure.security.password_hasher import Argon2PasswordHasher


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


@pytest.fixture
def service():
    return AuthService(
        FakeUserRepo(),
        FakeOrgRepo(),
        Argon2PasswordHasher(),
        PyJwtTokenCodec(),
    )


def test_register_creates_org_and_user(service):
    user = service.register(
        email="alice@acme.com",
        password="supersecret123",
        organization_name="Acme",
        role=Role.ADMIN,
    )
    assert user.id is not None
    assert user.role == Role.ADMIN
    assert user.organization_id > 0


def test_register_requires_exactly_one_org_source(service):
    with pytest.raises(AuthError, match="exactly one"):
        service.register(email="a@b.com", password="password123")
    with pytest.raises(AuthError, match="exactly one"):
        service.register(
            email="a@b.com",
            password="password123",
            organization_name="X",
            organization_id=1,
        )


def test_register_rejects_duplicate_email(service):
    service.register(email="a@b.com", password="password123", organization_name="X")
    with pytest.raises(EmailAlreadyExistsError):
        service.register(email="a@b.com", password="password123", organization_name="Y")


def test_register_rejects_duplicate_org(service):
    service.register(email="a@b.com", password="password123", organization_name="X")
    with pytest.raises(AuthError, match="already exists"):
        service.register(email="b@b.com", password="password123", organization_name="X")


def test_register_rejects_missing_org_id(service):
    with pytest.raises(OrganizationNotFoundError):
        service.register(email="a@b.com", password="password123", organization_id=999)


def test_login_returns_token_pair(service):
    service.register(email="a@b.com", password="password123", organization_name="X")
    user, tokens = service.login("a@b.com", "password123")
    assert user.email == "a@b.com"
    assert tokens.access_token
    assert tokens.refresh_token
    assert tokens.access_token != tokens.refresh_token


def test_login_rejects_wrong_password(service):
    service.register(email="a@b.com", password="password123", organization_name="X")
    with pytest.raises(InvalidCredentialsError, match="invalid"):
        service.login("a@b.com", "wrong-password")


def test_login_rejects_missing_user(service):
    with pytest.raises(InvalidCredentialsError, match="invalid"):
        service.login("nobody@example.com", "password123")


def test_refresh_returns_new_tokens(service):
    service.register(email="a@b.com", password="password123", organization_name="X")
    _, tokens = service.login("a@b.com", "password123")
    new_tokens = service.refresh(tokens.refresh_token)
    assert new_tokens.access_token
    assert new_tokens.refresh_token


def test_refresh_rejects_access_token(service):
    service.register(email="a@b.com", password="password123", organization_name="X")
    _, tokens = service.login("a@b.com", "password123")
    with pytest.raises(InvalidRefreshTokenError):
        service.refresh(tokens.access_token)


def test_verify_access_token_returns_user(service):
    service.register(email="a@b.com", password="password123", organization_name="X")
    _, tokens = service.login("a@b.com", "password123")
    user = service.verify_access_token(tokens.access_token)
    assert user.email == "a@b.com"


def test_verify_access_token_rejects_refresh_token(service):
    service.register(email="a@b.com", password="password123", organization_name="X")
    _, tokens = service.login("a@b.com", "password123")
    with pytest.raises(InvalidCredentialsError):
        service.verify_access_token(tokens.refresh_token)
