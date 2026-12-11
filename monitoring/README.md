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
