"""OWASP API3:2023 — Broken Object Property Level Authorization.

Pydantic schemas must silently ignore unknown body fields. Extra properties
in a request body must NEVER leak into the response or override server-set
values.
"""

import pytest
from app.domain.user import Role

pytestmark = pytest.mark.unit


def test_create_vm_ignores_extra_body_fields(app_with_auth_override):
    """Extra fields in POST /vms body must be ignored — the VM is created
    with server-assigned values from the authenticated user and Pydantic
    validation, not the attacker's organization_id/power_state/ext_id/id."""
    client, set_user, _ = app_with_auth_override
    set_user(Role.ADMIN, org=1)

    r = client.post(
        "/api/v1/vms",
        json={
            "name": "web-01",
            "cluster_ext_id": "c1",
            "memory_size_mib": 2048,
            # Extra attacker-controlled fields — must be ignored:
            "organization_id": 999,
            "power_state": "ON",
            "ext_id": "spoofed-ext-id",
            "id": 99999,
        },
    )
    assert r.status_code == 202, r.text
    op_id = r.json()["operation_id"]

    # Poll to get the created VM data
    poll = client.get(f"/api/v1/operations/{op_id}")
    assert poll.status_code == 200
    op_data = poll.json()
    assert op_data["status"] == "succeeded"
    body = op_data["result"]

    # Server-assigned values, not attacker-supplied
    assert body["organization_id"] == 1  # from the authenticated user, not 999
    assert body["power_state"] == "OFF"  # fresh VM default, not "ON"
    assert body["ext_id"] != "spoofed-ext-id"  # from FakeAHVClient
    assert body["id"] != 99999  # server-assigned


def test_response_does_not_leak_password_hash(app_with_auth_override):
    """GET /auth/me should never expose password_hash."""
    client, set_user, _ = app_with_auth_override
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 200
    body = r.json()
    assert "password_hash" not in body
    assert "password" not in body


def test_register_forces_server_defaults(app_with_auth_override):
    """Extra fields in register body must not override is_active or other defaults."""
    # Not testing the real register endpoint here — just verify UserResponse
    # doesn't expose is_active override. This is a placeholder for future
    # register flow tests once auth flow tests move to security/.
    pass
