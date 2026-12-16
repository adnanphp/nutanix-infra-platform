"""Unit tests for VMService with in-memory fakes — no DB, no network."""

import pytest
from app.application.errors import UpstreamError, VMNotFoundError
from app.application.vm_service import VMService
from app.domain.operation import OperationAction
from app.domain.vm import PowerState
from app.infrastructure.db.fake_repository import FakeVMRepository
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient

from tests._fake_uow import FakeOutboxRepository, FakeUnitOfWork


class FakeOperationRepository:
    def __init__(self) -> None:
        self._ops: list = []
        self._next_id = 1

    def add(self, op):
        op.id = self._next_id
        self._next_id += 1
        self._ops.append(op)
        return op

    def add_no_commit(self, op):
        return self.add(op)

    def get_by_id(self, op_id: int):
        for op in self._ops:
            if op.id == op_id:
                return op
        return None

    def update(self, op):
        for i, existing in enumerate(self._ops):
            if existing.id == op.id:
                self._ops[i] = op
                return op
        raise ValueError(f"operation {op.id} not found")

    def get_by_idempotency_key(self, user_id: int, idempotency_key: str):
        for op in self._ops:
            if op.user_id == user_id and op.idempotency_key == idempotency_key:
                return op
        return None

    def list_for_vm(self, vm_ext_id: str, limit: int = 50):
        matching = [o for o in self._ops if o.vm_ext_id == vm_ext_id]
        return list(reversed(matching))[:limit]


@pytest.fixture
def service():
    uow = FakeUnitOfWork(
        FakeVMRepository(),
        FakeOperationRepository(),
        FakeOutboxRepository(),
    )
    return VMService(uow, FakeAHVClient())


def test_create_vm_persists_and_records_operation(service):
    vm = service.create_vm("web-01", "cluster-1", organization_id=1, memory_size_mib=2048)
    assert vm.id is not None
    assert vm.ext_id is not None
    assert vm.name == "web-01"
    assert vm.power_state == PowerState.OFF

    ops = service.list_operations(vm.ext_id or "")
    assert len(ops) == 1
    assert ops[0].action == OperationAction.CREATE.value
    assert ops[0].status.value == "succeeded"


def test_create_vm_records_failure_when_upstream_fails(service):
    service._ahv.fail_create = True  # type: ignore[attr-defined]
    with pytest.raises(UpstreamError):
        service.create_vm("fail-vm", "cluster-1", organization_id=1)
    # The failed operation has vm_ext_id="" since no VM was created
    ops = service.list_operations("")
    assert len(ops) == 1
    assert ops[0].status.value == "failed"
    assert "create failed" in ops[0].message


def test_get_vm_raises_when_missing(service):
    with pytest.raises(VMNotFoundError):
        service.get_vm(999, organization_id=1)


def test_list_vms_returns_total(service):
    service.create_vm("a", "c1", organization_id=1)
    service.create_vm("b", "c1", organization_id=1)
    service.create_vm("c", "c1", organization_id=1)
    vms, total = service.list_vms(organization_id=1)
    assert total == 3
    assert len(vms) == 3


def test_power_vm_on_updates_state_and_records_operation(service):
    vm = service.create_vm("web", "c1", organization_id=1)
    updated = service.power_vm(vm.id, "on", organization_id=1)  # type: ignore[arg-type]
    assert updated.power_state == PowerState.ON
    ops = service.list_operations(vm.ext_id or "")
    # first op = create, second op = power:on (list_operations reverses)
    assert ops[0].action == OperationAction.POWER_ON.value


def test_power_vm_invalid_action_raises(service):
    vm = service.create_vm("web", "c1", organization_id=1)
    with pytest.raises(ValueError, match="invalid action"):
        service.power_vm(vm.id, "explode", organization_id=1)  # type: ignore[arg-type]


def test_power_vm_records_failure_when_upstream_fails(service):
    vm = service.create_vm("web", "c1", organization_id=1)
    service._ahv.fail_power = True  # type: ignore[attr-defined]
    with pytest.raises(UpstreamError):
        service.power_vm(vm.id, "on", organization_id=1)  # type: ignore[arg-type]
    ops = service.list_operations(vm.ext_id or "")
    assert ops[0].status.value == "failed"


def test_delete_vm_removes_and_records_operation(service):
    vm = service.create_vm("web", "c1", organization_id=1)
    service.delete_vm(vm.id, organization_id=1)  # type: ignore[arg-type]
    with pytest.raises(VMNotFoundError):
        service.get_vm(vm.id, organization_id=1)  # type: ignore[arg-type]
    ops = service.list_operations(vm.ext_id or "")
    assert ops[0].action == OperationAction.DELETE.value


def test_create_vm_validates_domain_rules(service):
    with pytest.raises(ValueError, match="memory"):
        service.create_vm("bad", "c1", organization_id=1, memory_size_mib=100)
    with pytest.raises(ValueError, match="name"):
        service.create_vm("", "c1", organization_id=1)


def test_create_vm_records_user_id(service):
    vm = service.create_vm("attributed", "c1", organization_id=1, user_id=42)
    ops = service.list_operations(vm.ext_id or "")
    assert ops[0].user_id == 42


def test_power_vm_records_user_id(service):
    vm = service.create_vm("p", "c1", organization_id=1, user_id=1)
    service.power_vm(vm.id, "on", organization_id=1, user_id=99)  # type: ignore[arg-type]
    ops = service.list_operations(vm.ext_id or "")
    # newest op is power:on
    assert ops[0].user_id == 99


def test_delete_vm_records_user_id(service):
    vm = service.create_vm("d", "c1", organization_id=1, user_id=1)
    service.delete_vm(vm.id, organization_id=1, user_id=77)  # type: ignore[arg-type]
    ops = service.list_operations(vm.ext_id or "")
    assert ops[0].user_id == 77
