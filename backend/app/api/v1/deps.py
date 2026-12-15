"""FastAPI dependency providers."""

from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.application.auth_service import AuthService
from app.application.vm_service import VMService
from app.infrastructure.db.repositories import SqlVMRepository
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
    ahv = HttpAHVClient()
    service = VMService(repo, ahv)
    service._session = db  # type: ignore[attr-defined]
    yield service


def get_auth_service(db: Session = Depends(get_db)) -> Generator[AuthService, None, None]:
    service = AuthService(
        user_repo=SqlUserRepository(db),
        org_repo=SqlOrganizationRepository(db),
        hasher=Argon2PasswordHasher(),
        codec=PyJwtTokenCodec(),
    )
    yield service
