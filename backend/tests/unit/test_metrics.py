"""Unit tests for Prometheus metrics — HTTP, Celery, circuit breaker."""

import pytest
from app.application.circuit_breaker import CircuitBreaker
from prometheus_client import REGISTRY


def _get_metric(name: str) -> float:
    """Read a single-value metric from the default registry."""
    for m in REGISTRY.collect():
        if m.name == name:
            for sample in m.samples:
                if sample.value > 0:
                    return sample.value
            return 0.0
    return -1.0


def test_http_metrics_registered():
    """The HTTP RED metrics are registered on the default registry."""
    from app.core import metrics  # noqa: F401

    names = {m.name for m in REGISTRY.collect()}
    assert "backend_http_requests" in names
    assert "backend_http_request_duration_seconds" in names
    assert "backend_http_requests_in_flight" in names


def test_celery_metrics_registered():
    """The Celery task metrics are registered."""
    from app.core import metrics  # noqa: F401

    names = {m.name for m in REGISTRY.collect()}
    assert "backend_celery_task" in names
    assert "backend_celery_task_duration_seconds" in names


def test_circuit_breaker_metric_registered():
    """The circuit breaker state gauge is registered."""
    from app.core import metrics  # noqa: F401

    names = {m.name for m in REGISTRY.collect()}
    assert "backend_circuit_breaker_state" in names


def test_circuit_breaker_updates_gauge_on_open():
    """Circuit breaker OPEN increments the state gauge."""
    from app.core.metrics import CIRCUIT_BREAKER_STATE

    cb = CircuitBreaker("test-service-metric", failure_threshold=2)

    def fail():
        raise RuntimeError("boom")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            cb.call(fail)

    # Gauge should be 2 (OPEN) for test-service-metric
    value = CIRCUIT_BREAKER_STATE.labels(service="test-service-metric")._value.get()
    assert value == 2.0


def test_circuit_breaker_updates_gauge_on_close():
    """Circuit breaker CLOSED resets the gauge to 0."""
    from app.core.metrics import CIRCUIT_BREAKER_STATE

    cb = CircuitBreaker("test-service-close", failure_threshold=2)
    value = CIRCUIT_BREAKER_STATE.labels(service="test-service-close")._value.get()
    assert value == 0.0

    cb.call(lambda: "ok")
    value = CIRCUIT_BREAKER_STATE.labels(service="test-service-close")._value.get()
    assert value == 0.0


def test_metrics_endpoint_returns_prometheus_format():
    """GET /metrics returns Prometheus text format."""
    from app.api.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "text/plain" in r.headers.get("content-type", "")
    assert "backend_http_requests_total" in r.text
