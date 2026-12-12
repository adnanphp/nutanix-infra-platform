"""In-memory implementation of VMRepository — used in unit tests, no DB."""

from app.domain.vm import VM


class FakeVMRepository:
    def __init__(self) -> None:
        self._vms: dict[int, VM] = {}
        self._next_id = 1

    def add(self, vm: VM) -> VM:
        vm.id = self._next_id
        self._next_id += 1
        self._vms[vm.id] = vm
        return vm

    def get_by_id(self, vm_id: int) -> VM | None:
        return self._vms.get(vm_id)

    def get_by_ext_id(self, ext_id: str) -> VM | None:
        for vm in self._vms.values():
            if vm.ext_id == ext_id:
                return vm
        return None

    def list_all(self, limit: int = 100, offset: int = 0) -> list[VM]:
        ordered = sorted(self._vms.values(), key=lambda v: v.id or 0, reverse=True)
        return ordered[offset : offset + limit]

    def count(self) -> int:
        return len(self._vms)

    def delete(self, vm_id: int) -> bool:
        return self._vms.pop(vm_id, None) is not None
