"""Operation domain entity. Audit record + async job status."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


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

    `result` carries JSON-serializable output from the worker — for a
    create operation it's the created VM record; for a failure it's None
    and `message` holds the error.
    """

    vm_ext_id: str
    action: str
    user_id: int | None = None
    status: OperationStatus = OperationStatus.PENDING
    message: str = ""
    result: dict[str, Any] | None = None
    idempotency_key: str | None = None
    id: int | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None

    def start(self) -> None:
        self.status = OperationStatus.RUNNING

    def succeed(self, message: str = "", result: dict[str, Any] | None = None) -> None:
        self.status = OperationStatus.SUCCEEDED
        self.message = message
        if result is not None:
            self.result = result
        self.finished_at = datetime.now(UTC)

    def fail(self, message: str) -> None:
        self.status = OperationStatus.FAILED
        self.message = message
        self.finished_at = datetime.now(UTC)
