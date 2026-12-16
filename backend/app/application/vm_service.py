"""VMService — the use-case layer. All operations are organization-scoped
and audit-attributed (user_id recorded on every operation).

Operations are persisted via an OperationRepository — no more in-memory list.
"""

import logging

from app.application.circuit_breaker import CircuitOpenError
from app.application.errors import UpstreamError, VMNotFoundError
from app.domain.operation import Operation, OperationAction
from app.domain.outbox import EventType, OutboxEvent
from app.domain.ports import AHVClient, UnitOfWork
from app.domain.vm import VM

log = logging.getLogger(__name__)


class VMService:
    def __init__(
        self,
        uow: UnitOfWork,
        ahv: AHVClient,
    ) -> None:
        self._uow = uow
        self._repo = uow.vms
        self._ops = uow.operations
        self._outbox = uow.outbox
        self._ahv = ahv

    def create_vm(
        self,
        name: str,
        cluster_ext_id: str,
        organization_id: int,
        user_id: int | None = None,
        memory_size_mib: int = 1024,
        num_sockets: int = 1,
        num_cores_per_socket: int = 1,
    ) -> VM:
        vm = VM(
            name=name,
            cluster_ext_id=cluster_ext_id,
            organization_id=organization_id,
            memory_size_mib=memory_size_mib,
            num_sockets=num_sockets,
            num_cores_per_socket=num_cores_per_socket,
        )
        try:
            upstream = self._ahv.create_vm(
                {
                    "name": vm.name,
                    "cluster_ext_id": vm.cluster_ext_id,
                    "memory_size_mib": vm.memory_size_mib,
                    "num_sockets": vm.num_sockets,
                    "num_cores_per_socket": vm.num_cores_per_socket,
                }
            )
        except CircuitOpenError as exc:
            self._record("", OperationAction.CREATE, "failed", str(exc), user_id)
            raise UpstreamError(f"AHV circuit open: {exc}") from exc
        except Exception as exc:
            self._record("", OperationAction.CREATE, "failed", str(exc), user_id)
            raise UpstreamError(f"AHV create failed: {exc}") from exc

        vm.ext_id = str(upstream["ext_id"])

        # Atomic outbox write — VM + event commit together via UnitOfWork
        saved = self._uow.vms.add_no_commit(vm)
        self._uow.outbox.add_no_commit(
            OutboxEvent(
                event_type=EventType.VM_CREATED,
                payload={
                    "vm_id": saved.id,
                    "ext_id": saved.ext_id,
                    "name": saved.name,
                    "organization_id": saved.organization_id,
                    "user_id": user_id,
                },
            )
        )
        self._record(
            saved.ext_id or "",
            OperationAction.CREATE,
            "succeeded",
            "",
            user_id,
            commit=False,  # UoW commits everything together
        )
        self._uow.commit()
        return saved

    def get_vm(self, vm_id: int, organization_id: int) -> VM:
        vm = self._repo.get_by_id(vm_id)
        if not vm or vm.organization_id != organization_id:
            raise VMNotFoundError(vm_id)
        return vm

    def list_vms(
        self,
        organization_id: int,
        limit: int = 100,
        offset: int = 0,
        power_state: str | None = None,
        name_contains: str | None = None,
    ) -> tuple[list[VM], int]:
        vms = self._repo.list_all(
            limit=limit,
            offset=offset,
            organization_id=organization_id,
            power_state=power_state,
            name_contains=name_contains,
        )
        total = self._repo.count(
            organization_id=organization_id,
            power_state=power_state,
            name_contains=name_contains,
        )
        return vms, total

    def power_vm(
        self,
        vm_id: int,
        action: str,
        organization_id: int,
        user_id: int | None = None,
    ) -> VM:
        vm = self.get_vm(vm_id, organization_id)
        action_map: dict[str, OperationAction] = {
            "on": OperationAction.POWER_ON,
            "off": OperationAction.POWER_OFF,
            "restart": OperationAction.RESTART,
        }
        op_action = action_map.get(action)
        if not op_action:
            raise ValueError(f"invalid action: {action}")

        try:
            self._ahv.power(vm.ext_id or "", action)
        except Exception as exc:
            self._record(vm.ext_id or "", op_action, "failed", str(exc), user_id)
            raise UpstreamError(f"AHV power {action} failed: {exc}") from exc

        if action == "on":
            vm.power_on()
        elif action == "off":
            vm.power_off()
        else:
            vm.restart()

        updated = self._repo.update(vm)
        self._record(vm.ext_id or "", op_action, "succeeded", "", user_id)
        return updated

    def delete_vm(
        self,
        vm_id: int,
        organization_id: int,
        user_id: int | None = None,
    ) -> None:
        vm = self.get_vm(vm_id, organization_id)
        try:
            self._ahv.delete(vm.ext_id or "")
        except Exception as exc:
            self._record(vm.ext_id or "", OperationAction.DELETE, "failed", str(exc), user_id)
            raise UpstreamError(f"AHV delete failed: {exc}") from exc
        self._repo.delete(vm_id)
        self._record(vm.ext_id or "", OperationAction.DELETE, "succeeded", "", user_id)

    def list_operations(self, vm_ext_id: str) -> list[Operation]:
        """Return operations for a VM, newest first (from the repository)."""
        return self._ops.list_for_vm(vm_ext_id)

    def _record(
        self,
        ext_id: str,
        action: OperationAction,
        status: str,
        message: str = "",
        user_id: int | None = None,
        commit: bool = True,
    ) -> None:
        op = Operation(vm_ext_id=ext_id, action=action.value, user_id=user_id)
        if status == "succeeded":
            op.succeed(message)
        else:
            op.fail(message)
        if commit:
            self._ops.add(op)
        else:
            self._ops.add_no_commit(op)
