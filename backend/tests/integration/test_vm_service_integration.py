"""Integration test: VMService + real PostgreSQL + fake AHV."""

import pytest
from app.application.vm_service import VMService
from app.domain.vm import PowerState
from app.infrastructure.db.repositories import SqlVMRepository
from app.infrastructure.integrations.fake_ahv_client import FakeAHVClient

pytestmark = pytest.mark.integration


def test_power_vm_persists_to_database(db_session, seeded_org):
    service = VMService(SqlVMRepository(db_session), FakeAHVClient())
    vm = service.create_vm("persist-test", "c1", organization_id=seeded_org)
    assert vm.power_state == PowerState.OFF

    updated = service.power_vm(vm.id, "on", organization_id=seeded_org)  # type: ignore[arg-type]
    assert updated.power_state == PowerState.ON

    fresh = service.get_vm(vm.id, organization_id=seeded_org)  # type: ignore[arg-type]
    assert fresh.power_state == PowerState.ON
