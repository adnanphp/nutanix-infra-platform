"""Ports (Protocols) — interfaces the application layer depends on.

Concrete implementations live in app/infrastructure/.
"""

from typing import Protocol

from app.domain.operation import Operation
from app.domain.vm import VM


class VMRepository(Protocol):
    """Persistence interface for VM entities. All queries are org-scoped."""

    def add(self, vm: VM) -> VM: ...
    def update(self, vm: VM) -> VM: ...
    def get_by_id(self, vm_id: int) -> VM | None: ...
    def get_by_ext_id(self, ext_id: str) -> VM | None: ...
    def list_all(
        self,
        limit: int = 100,
        offset: int = 0,
        organization_id: int | None = None,
        power_state: str | None = None,
        name_contains: str | None = None,
    ) -> list[VM]: ...
    def count(
        self,
        organization_id: int | None = None,
        power_state: str | None = None,
        name_contains: str | None = None,
    ) -> int: ...
    def delete(self, vm_id: int) -> bool: ...


class AHVClient(Protocol):
    """Interface to the Phase 1 AHV API (mock Prism)."""

    def create_vm(self, payload: dict[str, object]) -> dict[str, object]: ...
    def power(self, ext_id: str, action: str) -> dict[str, object]: ...
    def delete(self, ext_id: str) -> None: ...


class OperationRepository(Protocol):
    """Persistence for Operation entities."""

    def add(self, op: Operation) -> Operation: ...
    def get_by_id(self, op_id: int) -> Operation | None: ...
    def update(self, op: Operation) -> Operation: ...
    def get_by_idempotency_key(self, user_id: int, idempotency_key: str) -> Operation | None: ...
    def list_for_vm(self, vm_ext_id: str, limit: int = 50) -> list[Operation]: ...
