"""Integration test: VMService + real PostgreSQL + fake AHV."""

import pytest
from app.application.vm_service import VMService
from app.domain.vm import PowerState
from app.infrastructure.db.repositories import (
    SqlOperationRepository,
    SqlVMRepository,
)
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient

pytestmark = pytest.mark.integration


def test_power_vm_persists_to_database(db_session, seeded_org):
    service = VMService(
        SqlVMRepository(db_session),
        FakeAHVClient(),
        SqlOperationRepository(db_session),
    )
    vm = service.create_vm("persist-test", "c1", organization_id=seeded_org)
    assert vm.power_state == PowerState.OFF

    updated = service.power_vm(
        vm.id,
        "on",
        organization_id=seeded_org,  # type: ignore[arg-type]
    )
    assert updated.power_state == PowerState.ON

    fresh = service.get_vm(vm.id, organization_id=seeded_org)  # type: ignore[arg-type]
    assert fresh.power_state == PowerState.ON


def test_operations_persist_to_database(db_session, seeded_org, seeded_user):
    """Operations survive past the VMService instance — they live in PostgreSQL."""
    repo = SqlVMRepository(db_session)
    ops_repo = SqlOperationRepository(db_session)
    ahv = FakeAHVClient()

    service1 = VMService(repo, ahv, ops_repo)
    vm = service1.create_vm("op-persist", "c1", organization_id=seeded_org, user_id=seeded_user)

    # A brand-new service instance (simulates a new HTTP request)
    service2 = VMService(repo, ahv, ops_repo)
    ops = service2.list_operations(vm.ext_id or "")
    assert len(ops) == 1
    assert ops[0].action == "create"
    assert ops[0].user_id == seeded_user
