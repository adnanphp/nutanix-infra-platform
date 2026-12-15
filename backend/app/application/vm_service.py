"""VMService — the use-case layer.

All operations are organization-scoped. A user can only see and mutate
VMs belonging to their own organization. Cross-org access returns
VMNotFoundError (404) rather than 403, to avoid leaking existence.
"""

import logging

from app.application.errors import UpstreamError, VMNotFoundError
from app.domain.operation import Operation, OperationAction
from app.domain.ports import AHVClient, VMRepository
from app.domain.vm import VM

log = logging.getLogger(__name__)


class VMService:
    def __init__(self, repository: VMRepository, ahv: AHVClient) -> None:
        self._repo = repository
        self._ahv = ahv
        self._operations: list[Operation] = []

    def create_vm(
        self,
        name: str,
        cluster_ext_id: str,
        organization_id: int,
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
        except Exception as exc:
            self._record("", OperationAction.CREATE, "failed", str(exc))
            raise UpstreamError(f"AHV create failed: {exc}") from exc

        vm.ext_id = str(upstream["ext_id"])
        saved = self._repo.add(vm)
        self._record(saved.ext_id or "", OperationAction.CREATE, "succeeded")
        return saved

    def get_vm(self, vm_id: int, organization_id: int) -> VM:
        """Fetch a VM by ID — returns VMNotFoundError if missing OR not in caller's org.

        Returning 404 (not 403) for cross-org access avoids leaking whether
        a VM with that ID exists in another org.
        """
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

    def power_vm(self, vm_id: int, action: str, organization_id: int) -> VM:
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
            self._record(vm.ext_id or "", op_action, "failed", str(exc))
            raise UpstreamError(f"AHV power {action} failed: {exc}") from exc

        if action == "on":
            vm.power_on()
        elif action == "off":
            vm.power_off()
        else:
            vm.restart()

        updated = self._repo.update(vm)
        self._record(vm.ext_id or "", op_action, "succeeded")
        return updated

    def delete_vm(self, vm_id: int, organization_id: int) -> None:
        vm = self.get_vm(vm_id, organization_id)
        try:
            self._ahv.delete(vm.ext_id or "")
        except Exception as exc:
            self._record(vm.ext_id or "", OperationAction.DELETE, "failed", str(exc))
            raise UpstreamError(f"AHV delete failed: {exc}") from exc
        self._repo.delete(vm_id)
        self._record(vm.ext_id or "", OperationAction.DELETE, "succeeded")

    def list_operations(self, organization_id: int) -> list[Operation]:
        return list(reversed(self._operations))

    def _record(self, ext_id: str, action: OperationAction, status: str, message: str = "") -> None:
        op = Operation(vm_ext_id=ext_id, action=action.value)
        if status == "succeeded":
            op.succeed(message)
        else:
            op.fail(message)
        self._operations.append(op)
