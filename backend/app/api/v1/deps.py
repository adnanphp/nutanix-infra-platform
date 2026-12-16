"""FastAPI dependency providers."""

from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.application.auth_service import AuthService
from app.application.ports_auth import UserRepository
from app.application.vm_service import VMService
from app.domain.ports import OperationRepository
from app.infrastructure.db.repositories import SqlOperationRepository, SqlVMRepository
from app.infrastructure.db.repositories_auth import (
    SqlOrganizationRepository,
    SqlUserRepository,
)
from app.infrastructure.db.session import get_db
from app.infrastructure.integrations.ahv_client import HttpAHVClient
from app.infrastructure.security.jwt_codec import PyJwtTokenCodec
from app.infrastructure.security.password_hasher import Argon2PasswordHasher


def get_vm_service(db: Session = Depends(get_db)) -> Generator[VMService, None, None]:
    repo = SqlVMRepository(db)
    op_repo = SqlOperationRepository(db)
    ahv = HttpAHVClient()
    yield VMService(repo, ahv, op_repo)


def get_auth_service(db: Session = Depends(get_db)) -> Generator[AuthService, None, None]:
    service = AuthService(
        user_repo=SqlUserRepository(db),
        org_repo=SqlOrganizationRepository(db),
        hasher=Argon2PasswordHasher(),
        codec=PyJwtTokenCodec(),
    )
    yield service


def get_db_session(db: Session = Depends(get_db)) -> Session:
    """Direct session dependency for routes that need raw DB access
    (e.g., GET /operations/{id} — needs to query and join)."""
    return db


def get_operation_repo(db: Session = Depends(get_db)) -> "OperationRepository":
    """DI-overridable OperationRepository — tests override this with a fake."""
    from app.infrastructure.db.repositories import SqlOperationRepository

    return SqlOperationRepository(db)


def get_user_repo(db: Session = Depends(get_db)) -> "UserRepository":
    """DI-overridable UserRepository — for tenant checks on operation polls."""
    from app.infrastructure.db.repositories_auth import SqlUserRepository

    return SqlUserRepository(db)
