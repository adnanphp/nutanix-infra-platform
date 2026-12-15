"""Unit tests for JWT encode/decode."""

import pytest
from app.infrastructure.security.jwt_codec import (
    ACCESS,
    REFRESH,
    PyJwtTokenCodec,
    TokenError,
)


@pytest.fixture
def codec():
    return PyJwtTokenCodec()


def test_access_token_roundtrip(codec):
    token = codec.encode_access_token(user_id=42, role="admin", organization_id=7)
    payload = codec.decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "admin"
    assert payload["org"] == 7
    assert payload["type"] == ACCESS


def test_refresh_token_roundtrip(codec):
    token = codec.encode_refresh_token(user_id=42)
    payload = codec.decode_refresh_token(token)
    assert payload["sub"] == "42"
    assert payload["type"] == REFRESH


def test_wrong_token_type_rejected(codec):
    token = codec.encode_refresh_token(user_id=42)
    with pytest.raises(TokenError, match="expected access token"):
        codec.decode_access_token(token)


def test_malformed_token_rejected(codec):
    with pytest.raises(TokenError):
        codec.decode_access_token("not.a.jwt")


def test_tampered_token_rejected(codec):
    token = codec.encode_access_token(1, "admin", 1)
    tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
    with pytest.raises(TokenError):
        codec.decode_access_token(tampered)


def test_two_access_tokens_for_same_user_differ(codec):
    """Two tokens issued in the same second must differ because of the jti claim."""
    t1 = codec.encode_access_token(1, "admin", 1)
    t2 = codec.encode_access_token(1, "admin", 1)
    assert t1 != t2


def test_decoded_token_carries_jti(codec):
    token = codec.encode_access_token(1, "admin", 1)
    payload = codec.decode_access_token(token)
    assert "jti" in payload
    assert isinstance(payload["jti"], str)
    assert len(payload["jti"]) > 0
