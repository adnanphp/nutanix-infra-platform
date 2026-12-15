"""JWT encoding and decoding using PyJWT.

Implements the TokenCodec port from app.application.ports_auth.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import jwt
from jwt.exceptions import InvalidTokenError

from app.core.config import settings

ACCESS = "access"
REFRESH = "refresh"


class TokenError(Exception):
    """Raised when a token is invalid, expired, or of the wrong type."""


class PyJwtTokenCodec:
    """Concrete TokenCodec backed by PyJWT."""

    def _encode(self, payload: dict[str, Any], expires_delta: timedelta) -> str:
        now = datetime.now(UTC)
        full_payload = {
            **payload,
            "iat": int(now.timestamp()),
            "exp": int((now + expires_delta).timestamp()),
            "iss": settings.jwt_issuer,
            # jti = unique token ID — every issued token is distinct even
            # when issued in the same second. Enables future revocation.
            "jti": uuid.uuid4().hex,
        }
        return jwt.encode(full_payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

    def encode_access_token(self, user_id: int, role: str, organization_id: int) -> str:
        return self._encode(
            {
                "sub": str(user_id),
                "type": ACCESS,
                "role": role,
                "org": organization_id,
            },
            timedelta(minutes=settings.jwt_access_expire_minutes),
        )

    def encode_refresh_token(self, user_id: int) -> str:
        return self._encode(
            {"sub": str(user_id), "type": REFRESH},
            timedelta(days=settings.jwt_refresh_expire_days),
        )

    def _decode(self, token: str, expected_type: str) -> dict[str, Any]:
        try:
            payload = jwt.decode(
                token,
                settings.jwt_secret,
                algorithms=[settings.jwt_algorithm],
                issuer=settings.jwt_issuer,
            )
        except InvalidTokenError as exc:
            raise TokenError(f"invalid token: {exc}") from exc

        if payload.get("type") != expected_type:
            raise TokenError(f"expected {expected_type} token")
        if "sub" not in payload:
            raise TokenError("token missing sub")
        return cast(dict[str, Any], payload)

    def decode_access_token(self, token: str) -> dict[str, object]:
        return self._decode(token, ACCESS)

    def decode_refresh_token(self, token: str) -> dict[str, object]:
        return self._decode(token, REFRESH)
