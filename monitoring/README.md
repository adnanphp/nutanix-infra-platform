# Phase 3 — Nutanix Infrastructure Monitoring

Prometheus + Grafana stack that scrapes the Phase 1 AHV API via a custom
Python exporter. **Runs fully on mock data** — no Nutanix hardware.

## Stack

| Component | Port | Purpose |
|---|---|---|
| ahv-api (Phase 1) | 8000 | Mock Prism VM inventory |
| nutanix-exporter | 9101 | Converts `/vms` JSON → Prometheus gauges |
| Prometheus | 9090 | Scrapes exporter every 15s |
| Grafana | 3000 | "Nutanix Overview" dashboard (anonymous admin) |

## Quick start

From repo root:

```bash
docker compose -f docker-compose.monitoring.yml up --build
Then open:

Grafana → http://localhost:3000 → folder "Nutanix" → "Nutanix Overview"

Prometheus → http://localhost:9090 → Status → Targets (both should be UP)

Exporter raw metrics → http://localhost:9101/metrics

Metrics exposed
text
nutanix_vm_memory_mib{vm,name}       VM memory in MiB
nutanix_vm_power_state{vm,name}      1=ON, 0=OFF, -1=PAUSED
nutanix_vm_sockets{vm,name}          CPU sockets
nutanix_vm_cores_per_socket{vm,name} Cores per socket
nutanix_vm_count                     Total VM count
nutanix_exporter_up                  1 if last poll succeeded
Honesty note
Metrics are derived from mock Prism data in ahv-automation/src/prism/mock_client.py.
Point AHV_API_URL at a real Prism-backed deployment when a lab cluster is available —
the exporter itself is production-pattern (labels, clear(), failure gauge).

## Screenshots

![Grafana — Nutanix Overview](docs/screenshots/grafana-overview.png)
![Prometheus — targets](docs/screenshots/prometheus-targets.png)

## Backend Observability (Phase 9)

The monitoring stack now includes the backend application:

### Backend metrics

Scraped from `http://backend:8001/metrics` (job `backend` in `prometheus.yml`):

- HTTP RED: `backend_http_requests_total`, `backend_http_request_duration_seconds`, `backend_http_requests_in_flight`
- Celery RED: `backend_celery_task_total`, `backend_celery_task_duration_seconds`
- Circuit breaker: `backend_circuit_breaker_state{service}` (0=CLOSED, 1=HALF-OPEN, 2=OPEN)
- Business: `backend_vm_operations_total{action,status}`

### Backend dashboard

**Grafana → Backend — Observability** (`/d/backend-observability`)

3 rows:
1. **Overview — RED Metrics**: request rate, error ratio, latency p50/p95/p99
2. **Celery Tasks**: task rate by status, task duration p95
3. **Circuit Breaker**: state stat with value mappings

### Alert rules

`monitoring/prometheus/alerts.yml` — 6 rules loaded via `rule_files`:

- `HighErrorRate` (5xx > 5% for 5m)
- `HighLatencyP95` (p95 > 1s for 5m)
- `CeleryTaskFailureRate` (failure > 10% for 5m)
- `CeleryTaskSlow` (p95 > 30s for 5m)
- `CircuitBreakerOpen` (state == 2 for 1m)
- `CircuitBreakerHalfOpen` (state == 1 for 2m)

View firing alerts: http://localhost:9090/alerts
