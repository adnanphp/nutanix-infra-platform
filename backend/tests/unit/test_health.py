"""Smoke test for the FastAPI application factory."""

from app.api.main import app
from fastapi.testclient import TestClient


def test_health_endpoint() -> None:
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["module"] == "backend"


def test_v1_ping() -> None:
    client = TestClient(app)
    r = client.get("/api/v1/ping")
    assert r.status_code == 200
    assert r.json() == {"pong": "v1"}
