"""UnitOfWork — single commit point for a set of repository operations.

Used by VMService to write VM state changes and their outbox events
in one atomic transaction.
"""

from sqlalchemy.orm import Session

from app.domain.ports import (
    OperationRepository,
    OutboxRepository,
    VMRepository,
)
from app.infrastructure.db.outbox_repository import SqlOutboxRepository
from app.infrastructure.db.repositories import (
    SqlOperationRepository,
    SqlVMRepository,
)


class UnitOfWork:
    """Wraps a session + repositories. One commit for the whole unit.

    Usage:
        with UnitOfWork(session) as uow:
            vm = uow.vms.add_no_commit(vm)
            uow.outbox.add_no_commit(event)
            uow.commit()
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self.vms: VMRepository = SqlVMRepository(session)
        self.operations: OperationRepository = SqlOperationRepository(session)
        self.outbox: OutboxRepository = SqlOutboxRepository(session)

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def __enter__(self) -> "UnitOfWork":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if exc_type is not None:
            self.rollback()
