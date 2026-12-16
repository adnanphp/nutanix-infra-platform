"""Pydantic schemas for the VM HTTP API. Separate from domain entities."""

from datetime import datetime

from app.domain.operation import Operation
from app.domain.vm import VM, PowerState
from pydantic import BaseModel, ConfigDict, Field


class VMCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    cluster_ext_id: str = Field(..., min_length=1, max_length=64)
    memory_size_mib: int = Field(1024, ge=512, le=65536)
    num_sockets: int = Field(1, ge=1, le=8)
    num_cores_per_socket: int = Field(1, ge=1, le=32)


class PowerActionRequest(BaseModel):
    action: str = Field(..., pattern="^(on|off|restart)$")


class VMResponse(BaseModel):
    """Public representation of a VM."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ext_id: str | None
    name: str
    cluster_ext_id: str
    organization_id: int
    memory_size_mib: int
    num_sockets: int
    num_cores_per_socket: int
    power_state: str
    created_at: datetime

    @classmethod
    def from_domain(cls, vm: VM) -> "VMResponse":
        return cls(
            id=vm.id or 0,
            ext_id=vm.ext_id,
            name=vm.name,
            cluster_ext_id=vm.cluster_ext_id,
            organization_id=vm.organization_id,
            memory_size_mib=vm.memory_size_mib,
            num_sockets=vm.num_sockets,
            num_cores_per_socket=vm.num_cores_per_socket,
            power_state=vm.power_state.value,
            created_at=vm.created_at,
        )


class VMListResponse(BaseModel):
    data: list[VMResponse]
    total: int
    limit: int
    offset: int


class OperationResponse(BaseModel):
    id: int
    vm_ext_id: str
    action: str
    user_id: int | None = None
    status: str
    message: str
    started_at: datetime
    finished_at: datetime | None

    @classmethod
    def from_domain(cls, op: Operation) -> "OperationResponse":
        return cls(
            id=op.id or 0,
            vm_ext_id=op.vm_ext_id,
            action=op.action,
            user_id=op.user_id,
            status=op.status.value,
            message=op.message,
            started_at=op.started_at,
            finished_at=op.finished_at,
        )


class OperationListResponse(BaseModel):
    data: list[OperationResponse]
    total: int


# Re-export PowerState for the router to validate action → state mapping
__all__ = [
    "OperationListResponse",
    "OperationResponse",
    "PowerActionRequest",
    "PowerState",
    "VMCreateRequest",
    "VMListResponse",
    "VMResponse",
]
