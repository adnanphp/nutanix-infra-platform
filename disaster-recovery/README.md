# Phase 5 — Disaster Recovery Simulation

End-to-end backup → fail → restore → measure cycle. **Runs fully on mock data** — no Nutanix hardware.

## What it proves

| Metric | Definition | Measured by |
|---|---|---|
| **RTO** | Time from restore start to verified healthy state | `restore.py` monotonic timer |
| **RPO** | Gap between last backup and simulated failure | `report.py` timestamp diff |

Both must pass thresholds (default: RTO ≤ 60s, RPO ≤ 120s) for CI to go green.

## Quick start

```bash
docker compose -f docker-compose.dr.yml up -d --build

# 1. Seed a VM
curl -s -X POST http://localhost:8000/vms -H "Content-Type: application/json" \
  -d '{"name":"demo","cluster_ext_id":"mock-cluster-001"}'

# 2. Backup
python disaster-recovery/scripts/backup.py

# 3. Simulate failure
python disaster-recovery/scripts/simulate_failure.py

# 4. Restore
python disaster-recovery/scripts/restore.py

# 5. Report
RESTORE_SECONDS=2.5 BACKUP_TIME=$(date -u +%Y-%m-%dT%H:%M:%S+00:00) \
  python disaster-recovery/scripts/report.py

# Open disaster-recovery/reports/dr-report.html
Honesty note
Backup target is MinIO (S3-compatible), not Nutanix Objects or a real S3 bucket.

Failure simulation deletes VMs via the API — it does not kill the container.

RTO/RPO are real measurements of the mock workflow, not estimates.

In production, replace backup.py's requests.get("/vms") with Prism Central API calls and restore.py's requests.post("/vms") with real VM creation.
