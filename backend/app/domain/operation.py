"""Operation domain entity. Audit record for every action on a VM."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class OperationStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class OperationAction(StrEnum):
    CREATE = "create"
    POWER_ON = "power:on"
    POWER_OFF = "power:off"
    RESTART = "power:restart"
    DELETE = "delete"


@dataclass
class Operation:
    """An auditable action performed on a VM.

    `user_id` records WHO performed the operation. None for system-initiated
    actions (future: cleanup jobs, scheduled ops).
    """

    vm_ext_id: str
    action: str
    user_id: int | None = None
    status: OperationStatus = OperationStatus.PENDING
    message: str = ""
    id: int | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None

    def succeed(self, message: str = "") -> None:
        self.status = OperationStatus.SUCCEEDED
        self.message = message
        self.finished_at = datetime.now(UTC)

    def fail(self, message: str) -> None:
        self.status = OperationStatus.FAILED
        self.message = message
        self.finished_at = datetime.now(UTC)
