"""Validate Prometheus alert rules YAML.

Tests verify:
- YAML structure (groups → rules)
- Every rule has required fields (alert, expr, for, labels.severity, annotations.summary)
- Every rule's expr references a known backend_* metric
- No duplicate alert names
"""

from pathlib import Path

import yaml

ALERTS_FILE = Path(__file__).resolve().parents[3] / "monitoring" / "prometheus" / "alerts.yml"

KNOWN_METRICS = {
    "backend_http_requests_total",
    "backend_http_request_duration_seconds_bucket",
    "backend_celery_task_total",
    "backend_celery_task_duration_seconds_bucket",
    "backend_circuit_breaker_state",
}


def _load_alerts():
    with open(ALERTS_FILE) as f:
        return yaml.safe_load(f)


def test_alerts_file_exists_and_valid_yaml():
    assert ALERTS_FILE.exists(), f"Missing: {ALERTS_FILE}"
    data = _load_alerts()
    assert isinstance(data, dict)
    assert "groups" in data


def test_every_rule_has_required_fields():
    data = _load_alerts()
    for group in data["groups"]:
        for rule in group["rules"]:
            if "alert" not in rule:
                continue  # recording rule
            for field in ("expr", "for", "labels", "annotations"):
                assert field in rule, f"Rule {rule['alert']} missing {field}"
            assert "severity" in rule["labels"], f"Rule {rule['alert']} missing severity"
            assert "summary" in rule["annotations"], f"Rule {rule['alert']} missing summary"


def test_alert_names_unique():
    data = _load_alerts()
    names = []
    for group in data["groups"]:
        for rule in group["rules"]:
            if "alert" in rule:
                names.append(rule["alert"])
    assert len(names) == len(set(names)), f"Duplicate alert names: {names}"


def test_alert_expressions_reference_known_metrics():
    import re

    data = _load_alerts()
    found = set()
    for group in data["groups"]:
        for rule in group["rules"]:
            if "expr" not in rule:
                continue
            for m in re.findall(r"(backend_[a-z_]+)", rule["expr"]):
                found.add(m)
    unknown = found - KNOWN_METRICS
    assert not unknown, f"Alert rules reference unknown metrics: {unknown}"
    assert found, "No backend metrics referenced in alert rules"
