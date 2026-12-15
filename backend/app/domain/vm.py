"""VM domain entity. Pure Python — no I/O imports allowed."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class PowerState(StrEnum):
    ON = "ON"
    OFF = "OFF"
    PAUSED = "PAUSED"


@dataclass
class VM:
    """A virtual machine managed by the platform.

    The `ext_id` is the identifier assigned by the upstream Prism API.
    The `id` is the platform's own database ID (None until persisted).
    The `organization_id` ties the VM to exactly one tenant.
    """

    name: str
    cluster_ext_id: str
    organization_id: int
    memory_size_mib: int = 1024
    num_sockets: int = 1
    num_cores_per_socket: int = 1
    power_state: PowerState = PowerState.OFF
    ext_id: str | None = None
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.name or len(self.name) > 80:
            raise ValueError("VM name must be 1-80 characters")
        if self.memory_size_mib < 512:
            raise ValueError("VM memory must be at least 512 MiB")
        if self.num_sockets < 1:
            raise ValueError("VM must have at least 1 socket")
        if self.num_cores_per_socket < 1:
            raise ValueError("VM must have at least 1 core per socket")
        if self.organization_id < 1:
            raise ValueError("VM must belong to an organization")

    def power_on(self) -> None:
        self.power_state = PowerState.ON

    def power_off(self) -> None:
        self.power_state = PowerState.OFF

    def restart(self) -> None:
        self.power_state = PowerState.ON
