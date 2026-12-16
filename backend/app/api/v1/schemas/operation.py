"""Operation response schemas for the async API."""

from datetime import datetime
from typing import Any

from app.domain.operation import Operation
from pydantic import BaseModel


class AcceptedResponse(BaseModel):
    """202 Accepted — operation handle for polling."""

    operation_id: int
    status: str
    status_url: str


class OperationStatusResponse(BaseModel):
    """GET /operations/{id} response."""

    operation_id: int
    action: str
    status: str
    vm_ext_id: str
    user_id: int | None
    message: str
    result: dict[str, Any] | None
    started_at: datetime
    finished_at: datetime | None

    @classmethod
    def from_domain(cls, op: Operation) -> "OperationStatusResponse":
        return cls(
            operation_id=op.id or 0,
            action=op.action,
            status=op.status.value,
            vm_ext_id=op.vm_ext_id,
            user_id=op.user_id,
            message=op.message,
            result=op.result,
            started_at=op.started_at,
            finished_at=op.finished_at,
        )
