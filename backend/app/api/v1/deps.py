"""FastAPI dependency providers.

Wires concrete adapters into the application service. Tests override these
via app.dependency_overrides — production gets SQL + HTTP.
"""

from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.application.vm_service import VMService
from app.infrastructure.db.repositories import SqlVMRepository
from app.infrastructure.db.session import get_db
from app.infrastructure.integrations.ahv_client import HttpAHVClient


def get_vm_service(db: Session = Depends(get_db)) -> Generator[VMService, None, None]:
    repo = SqlVMRepository(db)
    ahv = HttpAHVClient()
    service = VMService(repo, ahv)
    # Attach session so route handlers can commit if needed
    service._session = db  # type: ignore[attr-defined]
    yield service
