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

    def add_no_commit(self, vm: VM) -> VM:
        """Fake — alias for add() (no real transaction)."""
        return self.add(vm)

    def update(self, vm: VM) -> VM:
        if vm.id is None or vm.id not in self._vms:
            raise ValueError(f"VM {vm.id} not found")
        self._vms[vm.id] = vm
        return vm

    def get_by_id(self, vm_id: int) -> VM | None:
        return self._vms.get(vm_id)

    def get_by_ext_id(self, ext_id: str) -> VM | None:
        for vm in self._vms.values():
            if vm.ext_id == ext_id:
                return vm
        return None

    def list_all(
        self,
        limit: int = 100,
        offset: int = 0,
        organization_id: int | None = None,
        power_state: str | None = None,
        name_contains: str | None = None,
    ) -> list[VM]:
        vms = list(self._vms.values())
        if organization_id is not None:
            vms = [v for v in vms if v.organization_id == organization_id]
        if power_state:
            vms = [v for v in vms if v.power_state.value == power_state]
        if name_contains:
            needle = name_contains.lower()
            vms = [v for v in vms if needle in v.name.lower()]
        ordered = sorted(vms, key=lambda v: v.id or 0, reverse=True)
        return ordered[offset : offset + limit]

    def count(
        self,
        organization_id: int | None = None,
        power_state: str | None = None,
        name_contains: str | None = None,
    ) -> int:
        return len(
            self.list_all(
                limit=10**9,
                offset=0,
                organization_id=organization_id,
                power_state=power_state,
                name_contains=name_contains,
            )
        )

    def delete(self, vm_id: int) -> bool:
        return self._vms.pop(vm_id, None) is not None
