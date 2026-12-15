"""Integration test — register → login → refresh → me via the API."""

import pytest
from app.api.main import app
from app.api.v1.deps import get_auth_service
from app.application.auth_service import AuthService
from app.infrastructure.db.repositories_auth import (
    SqlOrganizationRepository,
    SqlUserRepository,
)
from app.infrastructure.security.jwt_codec import PyJwtTokenCodec
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

pytestmark = pytest.mark.integration


@pytest.fixture
def client(pg_engine):
    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)

    def _override():
        db = SessionLocal()
        try:
            yield AuthService(
                user_repo=SqlUserRepository(db),
                org_repo=SqlOrganizationRepository(db),
                hasher=Argon2PasswordHasher(),
                codec=PyJwtTokenCodec(),
            )
        finally:
            db.close()

    app.dependency_overrides[get_auth_service] = _override
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_register_login_refresh_me_flow(client):
    # Register — creates org + user
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@acme.com",
            "password": "supersecret123",
            "organization_name": "Acme",
            "role": "admin",
            "full_name": "Alice",
        },
    )
    assert r.status_code == 201, r.text
    user = r.json()
    assert user["email"] == "alice@acme.com"
    assert user["role"] == "admin"
    assert user["organization_id"] > 0

    # Login
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@acme.com", "password": "supersecret123"},
    )
    assert r.status_code == 200, r.text
    tokens = r.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["token_type"] == "bearer"
    assert tokens["expires_in"] > 0

    # Me — using access token
    r = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["email"] == "alice@acme.com"

    # Refresh — new pair
    r = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert r.status_code == 200, r.text
    new_tokens = r.json()
    assert new_tokens["access_token"]
    assert new_tokens["refresh_token"]
    # Every issued token has a unique jti, so even two refreshes in the
    # same second produce different tokens
    assert new_tokens["access_token"] != tokens["access_token"]

    # The refreshed access token still authenticates /me
    r = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["email"] == "alice@acme.com"


def test_login_wrong_password_returns_401(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "bob@acme.com",
            "password": "goodpassword123",
            "organization_name": "Acme2",
        },
    )
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@acme.com", "password": "wrong"},
    )
    assert r.status_code == 401


def test_register_duplicate_email_returns_409(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "dup@acme.com",
            "password": "password123",
            "organization_name": "DupOrg",
        },
    )
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dup@acme.com",
            "password": "password123",
            "organization_name": "DupOrg2",
        },
    )
    assert r.status_code == 409


def test_me_without_token_returns_401(client):
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_refresh_with_access_token_returns_401(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "x@y.com",
            "password": "password123",
            "organization_name": "XY",
        },
    )
    tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "x@y.com", "password": "password123"},
    ).json()
    r = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["access_token"]},
    )
    assert r.status_code == 401
