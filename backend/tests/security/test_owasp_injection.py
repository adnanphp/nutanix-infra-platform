"""OWASP API8:2023 — Security Misconfiguration / Injection.

SQL injection via query params must be neutralized by SQLAlchemy
parameterization. The ORM already handles this — these tests prove it
at the API boundary.
"""

import pytest
from app.domain.user import Role

pytestmark = pytest.mark.unit


def test_sql_injection_in_name_filter(app_with_auth_override):
    """`' OR 1=1 --` in the name filter must not return all VMs."""
    client, set_user, service = app_with_auth_override
    set_user(Role.ADMIN, org=1)

    # Seed some VMs so we can tell whether the filter actually filtered
    client.post("/api/v1/vms", json={"name": "web-01", "cluster_ext_id": "c1"})
    client.post("/api/v1/vms", json={"name": "db-01", "cluster_ext_id": "c1"})

    r = client.get("/api/v1/vms", params={"name": "' OR 1=1 --"})
    assert r.status_code == 200
    # SQLAlchemy parameterizes — the name filter is a substring match,
    # and no VM has that substring in its name → 0 results
    assert r.json()["total"] == 0


def test_sql_injection_drop_table_attempt(app_with_auth_override):
    """`'; DROP TABLE vms --` must not drop anything."""
    client, set_user, _ = app_with_auth_override
    set_user(Role.ADMIN, org=1)

    client.post("/api/v1/vms", json={"name": "safe-vm", "cluster_ext_id": "c1"})

    r = client.get("/api/v1/vms", params={"name": "'; DROP TABLE vms --"})
    assert r.status_code == 200
    assert r.json()["total"] == 0

    # Confirm table still works
    r2 = client.get("/api/v1/vms")
    assert r2.status_code == 200
    assert r2.json()["total"] >= 1


def test_path_param_non_integer_returns_422(app_with_auth_override):
    """`/vms/1; DROP TABLE vms` — path expects int, must fail validation."""
    client, set_user, _ = app_with_auth_override
    set_user(Role.ADMIN, org=1)

    r = client.get("/api/v1/vms/1;DROP TABLE vms")
    assert r.status_code == 422


def test_xss_payload_in_vm_name_not_escaped_backend_side(app_with_auth_override):
    """Backend stores names verbatim — escaping is the frontend's job."""
    client, set_user, _ = app_with_auth_override
    set_user(Role.ADMIN, org=1)

    payload = "<script>alert('xss')</script>"
    r = client.post(
        "/api/v1/vms",
        json={"name": payload[:80], "cluster_ext_id": "c1"},
    )
    assert r.status_code == 202, r.text
    op_id = r.json()["operation_id"]

    # Poll to get the created VM data
    poll = client.get(f"/api/v1/operations/{op_id}")
    assert poll.status_code == 200
    op_data = poll.json()
    assert op_data["status"] == "succeeded"
    body = op_data["result"]
    # FastAPI JSON response encodes the string as JSON — literal characters
    # are preserved; escaping is not applied (the JSON serializer handles it)
    assert body["name"] == payload[:80]
