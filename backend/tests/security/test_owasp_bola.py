"""OWASP API1:2023 — Broken Object Level Authorization (BOLA).

A user must never be able to access or mutate a resource that doesn't
belong to their organization, regardless of role.

Contract: cross-org access returns 404 (not 403), so existence is not leaked.
"""

import pytest
from app.domain.user import Role
from app.domain.vm import VM

pytestmark = pytest.mark.unit


def _seed_vm_in_org(repo, org_id: int) -> int:
    vm = repo.add(VM(name="secret-vm", cluster_ext_id="c1", organization_id=org_id))
    assert vm.id is not None
    return vm.id


def test_get_cross_org_returns_404(app_with_auth_override):
    client, set_user, service = app_with_auth_override
    vm_id = _seed_vm_in_org(service._repo, org_id=1)  # type: ignore[attr-defined]
    set_user(Role.ADMIN, org=2)

    r = client.get(f"/api/v1/vms/{vm_id}")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_power_cross_org_returns_404(app_with_auth_override):
    client, set_user, service = app_with_auth_override
    vm_id = _seed_vm_in_org(service._repo, org_id=1)  # type: ignore[attr-defined]
    set_user(Role.ADMIN, org=2)

    r = client.post(f"/api/v1/vms/{vm_id}/power", json={"action": "on"})
    assert r.status_code == 404


def test_delete_cross_org_returns_404(app_with_auth_override):
    client, set_user, service = app_with_auth_override
    vm_id = _seed_vm_in_org(service._repo, org_id=1)  # type: ignore[attr-defined]
    set_user(Role.ADMIN, org=2)

    r = client.delete(f"/api/v1/vms/{vm_id}")
    assert r.status_code == 404


def test_operations_cross_org_returns_404(app_with_auth_override):
    client, set_user, service = app_with_auth_override
    vm_id = _seed_vm_in_org(service._repo, org_id=1)  # type: ignore[attr-defined]
    set_user(Role.ADMIN, org=2)

    r = client.get(f"/api/v1/vms/{vm_id}/operations")
    assert r.status_code == 404


def test_sequential_id_enumeration_returns_404(app_with_auth_override):
    """User in org 2 tries IDs 1..5 — org 1's VMs are all 404, not 403 or 200."""
    client, set_user, service = app_with_auth_override
    org1_ids = [_seed_vm_in_org(service._repo, org_id=1) for _ in range(5)]  # type: ignore[attr-defined]

    set_user(Role.ADMIN, org=2)
    for vm_id in org1_ids:
        r = client.get(f"/api/v1/vms/{vm_id}")
        assert r.status_code == 404, f"ID {vm_id} leaked org-1 VM existence"


def test_list_only_shows_own_org(app_with_auth_override):
    client, set_user, service = app_with_auth_override
    _seed_vm_in_org(service._repo, org_id=1)  # type: ignore[attr-defined]
    _seed_vm_in_org(service._repo, org_id=1)  # type: ignore[attr-defined]
    _seed_vm_in_org(service._repo, org_id=2)  # type: ignore[attr-defined]

    set_user(Role.ADMIN, org=2)
    r = client.get("/api/v1/vms")
    assert r.json()["total"] == 1
    assert all(vm["name"] == "secret-vm" for vm in r.json()["data"])
