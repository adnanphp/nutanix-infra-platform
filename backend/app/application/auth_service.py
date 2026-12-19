"""AuthService — register, login, refresh use cases.

Depends on Protocols only (ports_auth). No infrastructure imports.
"""

import logging
from dataclasses import dataclass

from app.application.ports_auth import (
    OrganizationRepository,
    PasswordHasher,
    TokenCodec,
    UserRepository,
)
from app.domain.user import Organization, Role, User

log = logging.getLogger(__name__)


class AuthError(Exception):
    """Base error for auth failures. Mapped to HTTP in api layer."""


class InvalidCredentialsError(AuthError):
    """Email/password mismatch or inactive user."""


class InvalidRefreshTokenError(AuthError):
    """Refresh token missing, malformed, expired, or wrong type."""


class EmailAlreadyExistsError(AuthError):
    """Registration attempted with an email that's already in use."""


class OrganizationNotFoundError(AuthError):
    """Registration references an org that doesn't exist."""


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    @property
    def expires_in(self) -> int:
        from app.core.config import settings

        return settings.jwt_access_expire_minutes * 60


class AuthService:
    def __init__(
        self,
        user_repo: UserRepository,
        org_repo: OrganizationRepository,
        hasher: PasswordHasher,
        codec: TokenCodec,
    ) -> None:
        self._users = user_repo
        self._orgs = org_repo
        self._hasher = hasher
        self._codec = codec

    def register(
        self,
        email: str,
        password: str,
        organization_name: str | None = None,
        organization_id: int | None = None,
        role: Role = Role.VIEWER,
        full_name: str = "",
    ) -> User:
        if (organization_name is None) == (organization_id is None):
            raise AuthError("provide exactly one of organization_name or organization_id")

        if self._users.get_by_email(email) is not None:
            raise EmailAlreadyExistsError(f"email {email} already registered")

        org_id: int
        if organization_name is not None:
            if self._orgs.get_by_name(organization_name) is not None:
                raise AuthError(f"organization {organization_name} already exists")
            new_org = self._orgs.add(Organization(name=organization_name))
            assert new_org.id is not None  # nosec B101 — flushed org always has an id
            org_id = new_org.id
        else:
            assert organization_id is not None  # nosec B101 — validated above
            existing = self._orgs.get_by_id(organization_id)
            if existing is None or existing.id is None:
                raise OrganizationNotFoundError(f"organization {organization_id} not found")
            org_id = existing.id

        user = User(
            email=email,
            password_hash=self._hasher.hash(password),
            organization_id=org_id,
            role=role,
            full_name=full_name,
        )
        saved = self._users.add(user)
        log.info("registered user %s in org %s", saved.email, saved.organization_id)
        return saved

    def login(self, email: str, password: str) -> tuple[User, TokenPair]:
        user = self._users.get_by_email(email)
        if user is None or not user.is_active:
            raise InvalidCredentialsError("invalid email or password")
        if not self._hasher.verify(password, user.password_hash):
            raise InvalidCredentialsError("invalid email or password")

        assert user.id is not None  # nosec B101 — persisted user always has an id
        tokens = TokenPair(
            access_token=self._codec.encode_access_token(
                user_id=user.id,
                role=user.role.value,
                organization_id=user.organization_id,
            ),
            refresh_token=self._codec.encode_refresh_token(user_id=user.id),
        )
        return user, tokens

    def refresh(self, refresh_token: str) -> TokenPair:
        try:
            payload = self._codec.decode_refresh_token(refresh_token)
        except Exception as exc:
            raise InvalidRefreshTokenError(str(exc)) from exc

        user_id = int(str(payload["sub"]))
        user = self._users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise InvalidRefreshTokenError("user not found or inactive")

        assert user.id is not None  # nosec B101 — persisted user always has an id
        return TokenPair(
            access_token=self._codec.encode_access_token(
                user_id=user.id,
                role=user.role.value,
                organization_id=user.organization_id,
            ),
            refresh_token=self._codec.encode_refresh_token(user_id=user.id),
        )

    def verify_access_token(self, token: str) -> User:
        try:
            payload = self._codec.decode_access_token(token)
        except Exception as exc:
            raise InvalidCredentialsError(str(exc)) from exc

        user = self._users.get_by_id(int(str(payload["sub"])))
        if user is None or not user.is_active:
            raise InvalidCredentialsError("user not found or inactive")
        return user
