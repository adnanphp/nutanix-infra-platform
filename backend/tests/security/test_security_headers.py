"""Security headers must be present on every response."""

import pytest
from app.domain.user import Role

pytestmark = pytest.mark.unit


def test_security_headers_present_on_api_response(app_with_auth_override):
    client, set_user, _ = app_with_auth_override
    set_user(Role.ADMIN, org=1)

    r = client.get("/api/v1/vms")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"
    assert r.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


def test_hsts_not_set_on_plain_http_in_dev(app_with_auth_override):
    """HSTS only meaningful over HTTPS — skip for local HTTP."""
    client, set_user, _ = app_with_auth_override
    set_user(Role.ADMIN, org=1)

    r = client.get("/api/v1/vms")
    # In dev environment without X-Forwarded-Proto: https, no HSTS
    assert "Strict-Transport-Security" not in r.headers


def test_hsts_set_when_forwarded_https(app_with_auth_override):
    """When a TLS-terminating proxy sets X-Forwarded-Proto: https, HSTS is added."""
    client, set_user, _ = app_with_auth_override
    set_user(Role.ADMIN, org=1)

    r = client.get("/api/v1/vms", headers={"X-Forwarded-Proto": "https"})
    assert r.headers.get("Strict-Transport-Security") == ("max-age=31536000; includeSubDomains")
