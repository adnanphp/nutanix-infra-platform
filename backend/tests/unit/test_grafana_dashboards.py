"""Validate the backend Grafana dashboard JSON.

Tests verify:
- Valid JSON structure
- Required top-level fields (title, uid, schemaVersion, panels)
- Panel IDs are unique
- All PromQL queries reference known backend metrics
"""

import json
import re
from pathlib import Path

DASHBOARD_DIR = Path(__file__).resolve().parents[3] / "monitoring" / "grafana" / "dashboards"
BACKEND_DASHBOARD = DASHBOARD_DIR / "backend-observability.json"

# Metrics defined in app/core/metrics.py — dashboard must only reference these
KNOWN_METRICS = {
    "backend_http_requests_total",
    "backend_http_request_duration_seconds_bucket",
    "backend_http_requests_in_flight",
    "backend_celery_task_total",
    "backend_celery_task_duration_seconds_bucket",
    "backend_circuit_breaker_state",
    "backend_vm_operations_total",
}


def _iter_panels(panels):
    """Yield every panel, descending into row panels."""
    for p in panels:
        yield p
        for nested in p.get("panels", []) or []:
            yield from _iter_panels([nested])


def test_backend_dashboard_exists_and_valid_json():
    assert BACKEND_DASHBOARD.exists(), f"Missing: {BACKEND_DASHBOARD}"
    with open(BACKEND_DASHBOARD) as f:
        data = json.load(f)
    assert isinstance(data, dict)


def test_backend_dashboard_required_fields():
    with open(BACKEND_DASHBOARD) as f:
        data = json.load(f)

    for field in ("title", "uid", "schemaVersion", "panels", "tags", "time"):
        assert field in data, f"Missing required field: {field}"

    assert data["uid"] == "backend-observability"
    assert data["title"] == "Backend — Observability"
    assert isinstance(data["schemaVersion"], int)


def test_backend_dashboard_panel_ids_unique():
    with open(BACKEND_DASHBOARD) as f:
        data = json.load(f)

    panel_ids = []
    for p in _iter_panels(data["panels"]):
        if "id" in p:
            panel_ids.append(p["id"])

    assert len(panel_ids) == len(set(panel_ids)), f"Duplicate panel IDs: {panel_ids}"


def test_backend_dashboard_queries_reference_known_metrics():
    with open(BACKEND_DASHBOARD) as f:
        data = json.load(f)

    found_metrics = set()
    for p in _iter_panels(data["panels"]):
        for target in p.get("targets", []):
            expr = target.get("expr", "")
            if not expr:
                continue
            for m in re.findall(r"(backend_[a-z_]+)", expr):
                found_metrics.add(m)

    unknown = found_metrics - KNOWN_METRICS
    assert not unknown, f"Dashboard references unknown metrics: {unknown}"
    assert found_metrics, "Dashboard references no backend metrics"
