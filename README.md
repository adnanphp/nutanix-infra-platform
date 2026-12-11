# Nutanix Infrastructure Automation & Monitoring Platform

A modular portfolio project demonstrating **Nutanix AHV automation, Terraform IaC, monitoring, Kubernetes, hybrid cloud, and disaster recovery** — built around Python, FastAPI, Docker, and GitHub Actions.

> 🎯 **Goal:** one coherent story for **Nutanix Administrator / Infrastructure Engineer / Cloud Engineer / DevOps Engineer** roles.

> ✅ **All 5 phases complete.** All 6 CI jobs green on every push:
> pytest · terraform validate · monitoring smoke · kubeconform · kind smoke · DR RTO/RPO


## Modules

| Phase | Module | Status | Focus |
|-------|--------|--------|-------|
| 1 | [`ahv-automation/`](./ahv-automation) | ✅ Done | FastAPI + Nutanix Prism v4 API (mock client), VM lifecycle |
| 2 | [`terraform/`](./terraform) | ✅ Done | Nutanix v2 Terraform modules, VM + subnet data lookup |
| 3 | [`monitoring/`](./monitoring) | ✅ Done | Prometheus + Grafana + Nutanix exporter |
| 4 | `k8s/` | ⏳ Planned | Kubernetes on AHV |
| 5 | [`disaster-recovery/`](./disaster-recovery) | ✅ Done | Backup/restore + RTO/RPO measurement |

## Architecture (target)
GitHub Actions
│
Terraform
│
┌───────┴───────┐
│ │
AWS Cloud Nutanix AHV
EC2 / VPC VMs (Prism)
│ │
└───────┬───────┘
│
Applications
│
Monitoring
(Prometheus + Grafana)

text

## Phase 1 quick start

```bash
cd ahv-automation
docker compose up --build
# Swagger UI: http://localhost:8000/docs
pytest -v   # 5/5 passing
https://ahv-automation/docs/screenshots/swagger-ui.png

Honesty note
Phase 1 uses a mock Prism Central adapter — no Nutanix hardware required. The real-client skeleton is present and ready for a lab cluster. See each module's README for details on what's simulated vs. real.

Skills demonstrated
Python · FastAPI · Pydantic · Pytest · Docker · Docker Compose · GitHub Actions · Nutanix Prism v4 API · Terraform (upcoming) · Prometheus/Grafana (upcoming) · Kubernetes (upcoming)

## Phase 2 quick start (Terraform)

```bash
cd terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars
# Fill in prism_endpoint, prism_api_key, cluster_ext_id, subnet_name
terraform init
terraform validate
terraform plan
# terraform apply   # requires a real Nutanix lab
What this demonstrates: Terraform modules for nutanix_virtual_machine_v2 (v4 API), API-key provider auth, environment separation, and safe subnet lookup via data source (no network mutation).

Honesty note: Phase 2 code is syntactically valid and terraform validate-clean. terraform plan requires a Prism Central endpoint. Without a lab, it is validated structurally only — not applied against live infrastructure.

## Phase 3 quick start (Monitoring)

```bash
docker compose -f docker-compose.monitoring.yml up --build
# Grafana:    http://localhost:3000 → "Nutanix Overview"
# Prometheus: http://localhost:9090 → Targets
# Exporter:   http://localhost:9101/metrics
What this demonstrates: a custom Prometheus exporter in Python, scrape
configuration, Grafana provisioning (datasources + dashboards as code),
and a full-stack CI smoke test.

## Phase 5 quick start (Disaster Recovery)

```bash
docker compose -f docker-compose.dr.yml up -d --build
python disaster-recovery/scripts/backup.py
python disaster-recovery/scripts/simulate_failure.py
python disaster-recovery/scripts/restore.py
# See disaster-recovery/reports/dr-report.html
What this demonstrates: S3-compatible backup via boto3, measured RTO/RPO (not assumed), HTML report generation, CI assertion that RTO stays under threshold.

---

## Architecture

```mermaid
flowchart TB
    subgraph Dev["Developer workflow"]
        GH[GitHub push]
        CI[GitHub Actions<br/>6 jobs]
    end

    subgraph P1["Phase 1 — AHV Automation"]
        API[FastAPI + mock Prism]
    end

    subgraph P2["Phase 2 — Terraform IaC"]
        TF[nutanix_virtual_machine_v2]
    end

    subgraph P3["Phase 3 — Monitoring"]
        EXP[nutanix_exporter]
        PROM[Prometheus]
        GRAF[Grafana]
    end

    subgraph P4["Phase 4 — Kubernetes"]
        K8S[kind cluster<br/>same 4 services]
    end

    subgraph P5["Phase 5 — Disaster Recovery"]
        S3[(Silo / S3)]
        RPT[RTO/RPO report]
    end

    GH --> CI
    CI -.validates.-> P1 & P2 & P3 & P4 & P5
    API --> EXP --> PROM --> GRAF
    API -.backup.-> S3
    S3 -.restore.-> API
    API --> RPT
    TF -.provisions.-> API
    K8S -.runs.-> P1 & P3
