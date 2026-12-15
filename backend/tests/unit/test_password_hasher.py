"""Unit tests for Argon2id password hashing."""

import pytest
from app.infrastructure.security.password_hasher import Argon2PasswordHasher


@pytest.fixture
def hasher():
    return Argon2PasswordHasher()


def test_hash_produces_argon2id_format(hasher):
    h = hasher.hash("correct horse battery staple")
    assert h.startswith("$argon2id$")


def test_hash_is_different_each_call(hasher):
    # Argon2 uses random salt — same password hashes differently every time
    h1 = hasher.hash("password123")
    h2 = hasher.hash("password123")
    assert h1 != h2


def test_verify_accepts_correct_password(hasher):
    h = hasher.hash("password123")
    assert hasher.verify("password123", h) is True


def test_verify_rejects_wrong_password(hasher):
    h = hasher.hash("password123")
    assert hasher.verify("wrong-password", h) is False


def test_verify_rejects_malformed_hash(hasher):
    assert hasher.verify("password123", "not-a-valid-hash") is False


def test_hash_rejects_short_password(hasher):
    with pytest.raises(ValueError, match="at least 8"):
        hasher.hash("short")


def test_hash_rejects_empty_password(hasher):
    with pytest.raises(ValueError):
        hasher.hash("")
