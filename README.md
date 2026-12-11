
# 🏗️ Nutanix Infrastructure Automation & Monitoring Platform

<p align="center">
  <strong>A modular infrastructure engineering and automation platform built around Nutanix AHV, Terraform, Kubernetes, monitoring, and disaster recovery.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Project-Portfolio-blue?style=for-the-badge" alt="Portfolio Project">
  <img src="https://img.shields.io/badge/Phases-5%2F5%20Complete-brightgreen?style=for-the-badge" alt="5 of 5 phases complete">
  <img src="https://img.shields.io/badge/CI-6%20Jobs%20Passing-brightgreen?style=for-the-badge" alt="CI passing">
  <img src="https://img.shields.io/badge/Infrastructure-as%20Code-purple?style=for-the-badge" alt="Infrastructure as Code">
</p>

A hands-on portfolio project demonstrating **Nutanix AHV automation, Terraform Infrastructure as Code (IaC), Kubernetes deployment, infrastructure monitoring, and disaster recovery** — built with Python, FastAPI, Docker, Prometheus, Grafana, and GitHub Actions.

> 🎯 **Project goal:** Demonstrate practical infrastructure automation and operations skills relevant to **Nutanix Administrator, Infrastructure Engineer, Cloud Engineer, and DevOps Engineer** roles.

> ✅ **All 5 development phases completed.** Six GitHub Actions CI jobs validate the project on every push: pytest, Terraform validation, monitoring smoke tests, kubeconform, kind smoke tests, and disaster recovery RTO/RPO checks.

---

## 📌 Project Overview

The platform is organized into five independent but connected modules. Each phase addresses a different infrastructure engineering responsibility, from API-based VM lifecycle automation to Kubernetes deployment and disaster recovery.

## 🚀 Modules & Development Phases

| Phase | Module | Status | Main Focus |
|---|---|---|---|
| 1 | [`ahv-automation/`](./ahv-automation) | ✅ Complete | FastAPI + Nutanix Prism v4 API integration, VM lifecycle automation |
| 2 | [`terraform/`](./terraform) | ✅ Complete | Nutanix Terraform modules, VM provisioning definitions, subnet data lookup |
| 3 | [`monitoring/`](./monitoring) | ✅ Complete | Python Nutanix exporter, Prometheus, Grafana dashboards |
| 4 | [`k8s/`](./k8s) | ✅ Complete | Kubernetes manifests, kind deployment, configuration validation and smoke tests |
| 5 | [`disaster-recovery/`](./disaster-recovery) | ✅ Complete | S3-compatible backup and restore, measured RTO/RPO |

---

## 🧩 Architecture

The project brings together infrastructure automation, infrastructure as code, container orchestration, observability, and recovery workflows.

```mermaid
flowchart TB
    subgraph DEV["Developer Workflow"]
        GH["GitHub Repository"]
        CI["GitHub Actions<br/>6 CI Jobs"]
        GH --> CI
    end

    subgraph P1["Phase 1 — AHV Automation"]
        API["FastAPI Application"]
        PRISM["Nutanix Prism v4 Adapter<br/>Mock Client"]
        API --> PRISM
    end

    subgraph P2["Phase 2 — Terraform IaC"]
        TF["Terraform Modules"]
        VM["Nutanix VM v2 Resource"]
        TF --> VM
    end

    subgraph P3["Phase 3 — Monitoring"]
        EXP["Custom Nutanix Exporter"]
        PROM["Prometheus"]
        GRAF["Grafana"]
        EXP --> PROM --> GRAF
    end

    subgraph P4["Phase 4 — Kubernetes"]
        K8S["kind Cluster"]
        MAN["Kubernetes Manifests"]
        MAN --> K8S
    end

    subgraph P5["Phase 5 — Disaster Recovery"]
        BACKUP["Backup Workflow"]
        S3[("S3-Compatible Storage")]
        RESTORE["Restore Workflow"]
        REPORT["RTO / RPO Report"]
        BACKUP --> S3 --> RESTORE
        RESTORE --> REPORT
    end

    CI -. "Validates" .-> P1
    CI -. "Validates" .-> P2
    CI -. "Validates" .-> P3
    CI -. "Validates" .-> P4
    CI -. "Validates" .-> P5

    API --> EXP
    API -. "Backup" .-> BACKUP
```

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| API Development | FastAPI, Pydantic |
| Infrastructure | Nutanix AHV, Prism v4 API |
| Infrastructure as Code | Terraform |
| Containers | Docker, Docker Compose |
| Orchestration | Kubernetes, kind |
| Monitoring | Prometheus, Grafana |
| Disaster Recovery | boto3, S3-compatible storage |
| Testing | Pytest, kubeconform |
| CI/CD | GitHub Actions |
| Documentation | Markdown, Mermaid |

---

## 📦 Phase 1 — Nutanix AHV Automation

**Module:** [`ahv-automation/`](./ahv-automation)

A Python-based infrastructure automation API built with FastAPI and designed around the Nutanix Prism v4 API.

### Features

- FastAPI-based infrastructure management API.
- Nutanix Prism v4 integration architecture.
- VM lifecycle operation workflows.
- Pydantic data validation.
- Docker-based application environment.
- Automated unit tests.

### Quick Start

```bash
cd ahv-automation
docker compose up --build
```

Open Swagger UI:

```text
http://localhost:8000/docs
```

Run tests:

```bash
pytest -v
```

**Expected result:** 5/5 tests passing.

### Screenshot

![Swagger UI](./ahv-automation/docs/screenshots/swagger-ui.png)

**Implementation note:** The current Phase 1 implementation uses a mock Prism Central adapter. It does not require Nutanix hardware. The real-client integration skeleton is present for future testing against a Nutanix lab environment.

---

## ⚙️ Phase 2 — Terraform Infrastructure as Code

**Module:** [`terraform/`](./terraform)

Terraform modules for defining and validating Nutanix infrastructure resources.

### Features

- Nutanix `nutanix_virtual_machine_v2` resource.
- Provider authentication using API keys.
- Environment-specific configuration.
- VM configuration and subnet data lookup.
- Reproducible Terraform configuration.
- Automated Terraform validation in CI.

### Quick Start

```bash
cd terraform/environments/dev

cp terraform.tfvars.example terraform.tfvars
```

Configure the required Nutanix variables:

```text
prism_endpoint
prism_api_key
cluster_ext_id
subnet_name
```

Initialize and validate:

```bash
terraform init
terraform validate
terraform plan
```

To apply infrastructure changes:

```bash
terraform apply
```

**Implementation note:** Terraform configuration is formatted and validation-clean. A plan against live infrastructure requires a reachable Prism Central endpoint and valid credentials. Applying changes requires an appropriate Nutanix lab environment.

---

## 📊 Phase 3 — Infrastructure Monitoring

**Module:** [`monitoring/`](./monitoring)

A monitoring stack combining a custom Python-based Nutanix exporter with Prometheus and Grafana.

### Features

- Custom Nutanix metrics exporter.
- Prometheus scrape configuration.
- Grafana dashboard provisioning.
- Automated datasource configuration.
- Infrastructure monitoring dashboard.
- Docker Compose deployment.
- Monitoring smoke tests in GitHub Actions.

### Quick Start

From the repository root:

```bash
docker compose -f docker-compose.monitoring.yml up --build
```

Access the services:

| Service | Address | Purpose |
|---|---|---|
| Grafana | http://localhost:3000 | Nutanix Overview dashboard |
| Prometheus | http://localhost:9090 | Metrics and targets |
| Exporter | http://localhost:9101/metrics | Exported infrastructure metrics |

### Dashboard

The Grafana dashboard provides a centralized view of the monitoring metrics exposed by the custom exporter.

![Grafana Nutanix Overview](./monitoring/docs/screenshots/grafana-nutanix-overview.png)

---

## ☸️ Phase 4 — Kubernetes Deployment

**Module:** [`k8s/`](./k8s)

Kubernetes manifests and deployment validation using a local kind cluster.

### Features

- Kubernetes resource manifests.
- Deployment configuration.
- Local Kubernetes cluster using kind.
- Manifest validation with kubeconform.
- Kubernetes deployment smoke tests.
- Automated Kubernetes validation in GitHub Actions.

This phase extends the platform beyond standalone Docker Compose services and demonstrates Kubernetes resource management and deployment workflows.

**Implementation note:** The repository's Kubernetes deployment and CI smoke tests use kind. This demonstrates Kubernetes deployment and validation; it should not be confused with a live Kubernetes cluster running on Nutanix AHV.

See [`k8s/`](./k8s) for manifests and deployment instructions.

---

## 🔄 Phase 5 — Disaster Recovery

**Module:** [`disaster-recovery/`](./disaster-recovery)

A disaster recovery workflow demonstrating backup, simulated failure, restoration, and measured recovery objectives.

### Features

- S3-compatible backup using boto3.
- Backup and restore scripts.
- Failure simulation.
- Recovery Time Objective (RTO) measurement.
- Recovery Point Objective (RPO) measurement.
- HTML disaster recovery report.
- CI validation of recovery thresholds.

### Quick Start

From the repository root:

```bash
docker compose -f docker-compose.dr.yml up -d --build
```

Run the recovery workflow:

```bash
python disaster-recovery/scripts/backup.py

python disaster-recovery/scripts/simulate_failure.py

python disaster-recovery/scripts/restore.py
```

Generated report:

```text
disaster-recovery/reports/dr-report.html
```

**What this demonstrates:** Recovery objectives are measured through an actual backup and restore workflow rather than simply assumed. The CI pipeline also checks that the measured RTO remains within the configured threshold.

---

## 🔁 Continuous Integration & Quality Checks

The repository uses GitHub Actions to automatically validate the five development phases.

| CI Job | Purpose |
|---|---|
| pytest | Python application and unit tests |
| Terraform Validate | Terraform configuration validation |
| Monitoring Smoke | Monitoring stack validation |
| kubeconform | Kubernetes manifest validation |
| kind Smoke | Kubernetes deployment smoke test |
| DR RTO/RPO | Disaster recovery and recovery threshold validation |

**All six CI jobs are passing.**

This provides automated checks for application code, infrastructure configuration, Kubernetes resources, monitoring, and disaster recovery workflows.

---

## 📂 Repository Structure

```text
nutanix-infra-platform/
│
├── .github/
│   └── workflows/
│
├── ahv-automation/
│   ├── docs/
│   ├── app/
│   └── tests/
│
├── terraform/
│   ├── environments/
│   └── modules/
│
├── monitoring/
│   ├── exporter/
│   ├── prometheus/
│   ├── grafana/
│   └── docs/
│
├── k8s/
│   └── Kubernetes manifests
│
├── disaster-recovery/
│   ├── scripts/
│   ├── reports/
│   └── docs/
│
├── docker-compose.monitoring.yml
├── docker-compose.dr.yml
└── README.md
```

---

## 📝 Implementation & Validation Notes

This project distinguishes between locally implemented and tested components, configuration validation, and functionality requiring external infrastructure.

| Component | Current implementation |
|---|---|
| AHV automation | FastAPI application with mock Prism adapter |
| Terraform | Formatted and validated configuration; live execution requires Nutanix access |
| Monitoring | Docker-based Prometheus and Grafana stack |
| Kubernetes | Manifests deployed and smoke-tested with kind |
| Disaster Recovery | S3-compatible backup/restore workflow with measured RTO/RPO |
| CI/CD | Six automated GitHub Actions jobs |

The project is designed to be reproducible without requiring immediate access to a physical Nutanix cluster. Where live infrastructure is required, the repository documents the relevant requirements.

---

## 🎯 Skills Demonstrated

- Nutanix infrastructure automation concepts.
- Nutanix Prism v4 API integration architecture.
- Python and FastAPI development.
- Terraform infrastructure as code.
- Docker and containerized services.
- Kubernetes manifests and kind deployments.
- Prometheus metrics and Grafana dashboards.
- Backup and disaster recovery workflows.
- RTO/RPO measurement.
- Automated testing and CI/CD.
- Infrastructure documentation and architecture design.

---

## 🗺️ Future Improvements

Although all five planned phases are complete, the platform can be extended further:

- Test the Prism adapter against a real Nutanix lab.
- Execute Terraform provisioning against live Nutanix infrastructure.
- Explore Kubernetes deployment on Nutanix AHV.
- Expand infrastructure metrics and Grafana dashboards.
- Add additional disaster recovery scenarios.
- Improve automated integration and end-to-end testing.

---

## 👨‍💻 Author

**Muhammad Adnan Shahzad**

Machine Learning & AI Engineer | Infrastructure Automation | Cloud & DevOps

- GitHub: [@adnanphp](https://github.com/adnanphp)
- LinkedIn: [adnanphy](https://www.linkedin.com/in/adnanphy/)

---

<p align="center">
  <strong>Built to demonstrate practical infrastructure engineering through automation, observability, orchestration, and resilience.</strong>
</p>
