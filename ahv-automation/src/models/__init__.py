"""Pydantic models for AHV automation API."""
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class PowerState(str, Enum):
    ON = "ON"
    OFF = "OFF"
    PAUSED = "PAUSED"


class VmCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    description: Optional[str] = ""
    cluster_ext_id: str
    memory_size_mib: int = Field(1024, ge=512, le=65536)
    num_sockets: int = Field(1, ge=1, le=8)
    num_cores_per_socket: int = Field(1, ge=1, le=32)


class VmResponse(BaseModel):
    ext_id: str
    name: str
    description: Optional[str] = ""
    power_state: PowerState
    memory_size_mib: int
    num_sockets: int
    num_cores_per_socket: int
    cluster_ext_id: Optional[str] = None


class VmListResponse(BaseModel):
    data: List[VmResponse]
    total: int


class PowerActionRequest(BaseModel):
    action: str = Field(..., pattern="^(on|off|restart)$")
