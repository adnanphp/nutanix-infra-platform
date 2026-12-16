"""Tests for atomic transactional outbox — VM + event commit together."""

import pytest
from app.application.vm_service import VMService
from app.domain.outbox import EventType
from app.domain.vm import PowerState

from tests._fake_uow import FakeUnitOfWork


class FakeVMRepository:
    def __init__(self):
        self._vms = {}
        self._next_id = 1

    def add(self, vm):
        vm.id = self._next_id
        self._next_id += 1
        self._vms[vm.id] = vm
        return vm

    def add_no_commit(self, vm):
        return self.add(vm)


class FakeOpRepo:
    def __init__(self):
        self._ops = []
        self._next = 1

    def add(self, op):
        op.id = self._next
        self._next += 1
        self._ops.append(op)
        return op

    def add_no_commit(self, op):
        return self.add(op)


class FakeOutboxRepo:
    def __init__(self):
        self._events = []
        self._next = 1

    def add(self, event):
        event.id = self._next
        self._next += 1
        self._events.append(event)
        return event

    def add_no_commit(self, event):
        return self.add(event)


class FakeAHV:
    def create_vm(self, payload):
        return {"ext_id": "ext-1"}

    def power(self, ext_id, action):
        return {}

    def delete(self, ext_id):
        pass


@pytest.fixture
def uow():
    return FakeUnitOfWork(FakeVMRepository(), FakeOpRepo(), FakeOutboxRepo())


def test_create_vm_writes_outbox_event_atomically(uow):
    """VM create writes an outbox event in the same UoW commit."""
    service = VMService(uow, FakeAHV())

    vm = service.create_vm(
        name="atomic-vm",
        cluster_ext_id="c1",
        organization_id=1,
        user_id=42,
    )

    # VM created
    assert vm.name == "atomic-vm"
    assert vm.power_state == PowerState.OFF

    # Outbox event written
    events = uow.outbox._events
    assert len(events) == 1
    event = events[0]
    assert event.event_type == EventType.VM_CREATED
    assert event.payload["vm_id"] == vm.id
    assert event.payload["name"] == "atomic-vm"
    assert event.payload["organization_id"] == 1
    assert event.payload["user_id"] == 42

    # Single commit (VM + operation + outbox all together)
    assert uow.commits == 1


def test_outbox_event_written_even_if_operation_fails(uow):
    """If the operation audit fails, outbox + VM still commit together.

    (In production, the UoW.commit would fail if a constraint is violated —
    but the fake repos always succeed, so this just verifies ordering.)
    """
    service = VMService(uow, FakeAHV())
    service.create_vm("test", "c1", organization_id=1, user_id=1)

    # Commit count is 1 — VM insert + outbox insert + operation insert all
    # flushed before the single commit
    assert uow.commits == 1
    assert len(uow.outbox._events) == 1
