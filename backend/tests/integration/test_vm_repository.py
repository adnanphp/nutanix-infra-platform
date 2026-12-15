"""Integration tests for SqlVMRepository against real PostgreSQL."""

import pytest
from app.domain.vm import VM, PowerState
from app.infrastructure.db.repositories import SqlVMRepository
from sqlalchemy.exc import IntegrityError

pytestmark = pytest.mark.integration


@pytest.fixture
def repo(db_session, seeded_org):
    """VM repository backed by a session whose org 1 exists."""
    return SqlVMRepository(db_session)


def _make_vm(name: str = "test-vm", **overrides) -> VM:
    return VM(
        ext_id=overrides.get("ext_id", f"ext-{name}"),
        name=name,
        cluster_ext_id="mock-cluster-001",
        organization_id=overrides.get("organization_id", 1),
        memory_size_mib=overrides.get("memory_size_mib", 2048),
    )


def test_add_and_get_by_id(repo):
    saved = repo.add(_make_vm("web-01"))
    assert saved.id is not None
    assert saved.ext_id == "ext-web-01"

    fetched = repo.get_by_id(saved.id)
    assert fetched is not None
    assert fetched.name == "web-01"
    assert fetched.power_state == PowerState.OFF


def test_get_by_ext_id(repo):
    repo.add(_make_vm("db-01"))
    vm = repo.get_by_ext_id("ext-db-01")
    assert vm is not None
    assert vm.name == "db-01"


def test_list_all_and_count(repo):
    repo.add(_make_vm("a"))
    repo.add(_make_vm("b"))
    repo.add(_make_vm("c"))

    assert repo.count() == 3
    vms = repo.list_all()
    assert len(vms) == 3
    assert vms[0].name == "c"  # newest first (id desc)


def test_list_pagination(repo):
    for i in range(5):
        repo.add(_make_vm(f"vm-{i}"))

    page1 = repo.list_all(limit=2, offset=0)
    page2 = repo.list_all(limit=2, offset=2)
    assert len(page1) == 2
    assert len(page2) == 2
    assert page1[0].id != page2[0].id


def test_delete(repo):
    saved = repo.add(_make_vm("to-delete"))
    assert repo.delete(saved.id) is True
    assert repo.get_by_id(saved.id) is None
    assert repo.delete(saved.id) is False


def test_unique_ext_id_enforced(repo, db_session):
    repo.add(_make_vm("dup", ext_id="same-ext"))
    with pytest.raises(IntegrityError):
        repo.add(_make_vm("dup2", ext_id="same-ext"))
    # Explicit rollback so the fixture teardown can truncate cleanly
    db_session.rollback()


def test_update_power_state(repo):
    saved = repo.add(_make_vm("power-test"))
    from app.domain.vm import PowerState

    saved.power_state = PowerState.ON
    updated = repo.update(saved)
    assert updated.power_state == PowerState.ON

    fetched = repo.get_by_id(saved.id)
    assert fetched is not None
    assert fetched.power_state == PowerState.ON


def test_filter_by_power_state(repo):
    from app.domain.vm import PowerState

    repo.add(_make_vm("a"))
    b = repo.add(_make_vm("b"))
    b.power_state = PowerState.ON
    repo.update(b)

    on_vms = repo.list_all(power_state="ON")
    assert len(on_vms) == 1
    assert on_vms[0].name == "b"

    off_vms = repo.list_all(power_state="OFF")
    assert len(off_vms) == 1
    assert off_vms[0].name == "a"


def test_filter_by_name(repo):
    repo.add(_make_vm("web-01"))
    repo.add(_make_vm("db-01"))
    repo.add(_make_vm("web-02"))

    web = repo.list_all(name_contains="web")
    assert len(web) == 2
    assert repo.count(name_contains="web") == 2
