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


def _tamper_payload(token: str) -> str:
    """Flip a character inside the payload segment.

    Tampering the last character of the signature is unreliable because
    base64url's final character holds only the high bits of the last byte
    — flipping it can produce the same decoded bytes. Tampering the
    payload is guaranteed to change the signed bytes.
    """
    header, payload, signature = token.split(".")
    # Flip the first character of the payload — always meaningful bits
    flipped = ("A" if payload[0] != "A" else "B") + payload[1:]
    return f"{header}.{flipped}.{signature}"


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


def test_tampered_payload_rejected(codec):
    """Flipping a character in the payload breaks the signature."""
    token = codec.encode_access_token(1, "admin", 1)
    tampered = _tamper_payload(token)
    with pytest.raises(TokenError):
        codec.decode_access_token(tampered)


def test_tampered_header_rejected(codec):
    """Flipping the header breaks the signature too."""
    token = codec.encode_access_token(1, "admin", 1)
    header, rest = token.split(".", 1)
    flipped_header = ("A" if header[0] != "A" else "B") + header[1:]
    tampered = f"{flipped_header}.{rest}"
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
