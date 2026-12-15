"""Auth dependencies — get_current_user and require_role.

These are the building blocks that protect endpoints. In session 7.4 they
are applied to every VM route. For 7.3 only /me uses them.
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.api.v1.deps import get_auth_service
from app.application.auth_service import AuthService, InvalidCredentialsError
from app.domain.user import Role, User

# FastAPI parses Authorization: Bearer <token> → this exact header
_BEARER_PREFIX = "bearer "


def _extract_bearer(authorization: str | None) -> str:
    """Pull the token out of an Authorization header. Raises 401 if malformed."""
    if not authorization or not authorization.lower().startswith(_BEARER_PREFIX):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="missing or malformed Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return authorization[len(_BEARER_PREFIX) :].strip()


def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
    auth: AuthService = Depends(get_auth_service),
) -> User:
    """Resolve the current user from the Bearer access token.

    Raises 401 on missing/malformed/invalid/expired token, or inactive user.
    """
    token = _extract_bearer(authorization)
    try:
        return auth.verify_access_token(token)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def require_role(*allowed: Role) -> Callable[..., User]:
    """Dependency factory: require the current user to have one of these roles.

    Usage:
        @router.post("/vms", dependencies=[Depends(require_role(Role.ADMIN, Role.OPERATOR))])
        def create_vm(...): ...

    Returns the User so handlers can also read the current identity.
    """
    allowed_set = set(allowed)

    def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"role '{user.role.value}' not permitted; "
                    f"requires one of: {', '.join(r.value for r in allowed)}"
                ),
            )
        return user

    return _checker
