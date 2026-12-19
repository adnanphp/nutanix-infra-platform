# 🏗️ Nutanix Infrastructure Automation & Monitoring Platform

<p align="center">
  <strong>A modular infrastructure engineering and full-stack application platform built around Nutanix AHV, Terraform, Kubernetes, monitoring, disaster recovery, and modern web services.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Project-Portfolio-blue?style=for-the-badge" alt="Portfolio Project">
  <img src="https://img.shields.io/badge/Infrastructure-5%2F5%20Complete-brightgreen?style=for-the-badge" alt="Infrastructure phases complete">
  <img src="https://img.shields.io/badge/Full--Stack-Phases%206--7%20complete-brightgreen?style=for-the-badge" alt="Full-stack phases 6-7 complete">
  <img src="https://img.shields.io/badge/CI-passing-brightgreen?style=for-the-badge" alt="CI passing">
</p>

A hands-on portfolio project demonstrating **Nutanix AHV automation, Terraform Infrastructure as Code (IaC), Kubernetes deployment, infrastructure monitoring, disaster recovery**, and an evolving **full-stack infrastructure management application** — built with Python, FastAPI, PostgreSQL, React, Docker, Prometheus, Grafana, and GitHub Actions.

> 🎯 **Project goal:** Demonstrate practical infrastructure automation, backend engineering, frontend development, and DevOps skills relevant to **Nutanix Administrator, Infrastructure Engineer, Cloud Engineer, DevOps Engineer, Backend Developer, and Full-Stack Developer** roles.

> ✅ **Infrastructure phases 1–5 complete.** Six GitHub Actions CI jobs validate the infrastructure on every push: pytest, Terraform validation, monitoring smoke tests, kubeconform, kind smoke tests, and disaster recovery RTO/RPO checks.

> ✅ **Phases 6–7 complete.** Backend with JWT auth, RBAC, multi-tenancy, audit trail, OWASP security tests, security headers. 145 passing tests (unit + integration + e2e + security), Prometheus `/metrics`, rich OpenAPI docs. Phase 8 (async jobs) is next.

---

## 📌 Project Overview

The platform is organized into twelve development phases grouped into two major areas:

1. **Infrastructure engineering (Phases 1–5, complete):** AHV automation, Terraform IaC, monitoring, Kubernetes, and disaster recovery.
2. **Full-stack application (Phases 6–12, in progress):** A production-quality backend and frontend layered on top of the infrastructure foundation.

Each phase delivers a working, tested increment. Later phases reuse earlier work — the backend consumes the Phase 1 API, the frontend consumes the backend, and the whole stack deploys through the Kubernetes and CI pipelines from Phases 4 and 12.

---

## 🚀 Modules & Development Phases

### Infrastructure (Phases 1–5, complete)

| Phase | Module | Status | Main Focus |
|---|---|---|---|
| 1 | [`ahv-automation/`](./ahv-automation) | ✅ Complete | FastAPI + Nutanix Prism v4 API integration, VM lifecycle automation |
| 2 | [`terraform/`](./terraform) | ✅ Complete | Nutanix Terraform modules, VM provisioning definitions, subnet data lookup |
| 3 | [`monitoring/`](./monitoring) | ✅ Complete | Python Nutanix exporter, Prometheus, Grafana dashboards |
| 4 | [`k8s/`](./k8s) | ✅ Complete | Kubernetes manifests, kind deployment, configuration validation and smoke tests |
| 5 | [`disaster-recovery/`](./disaster-recovery) | ✅ Complete | S3-compatible backup and restore, measured RTO/RPO |

### Full-Stack Application (Phases 6–12, in progress)

| Phase | Module | Status | Main Focus |
|---|---|---|---|
| 6 | [`backend/`](./backend) | ✅ Complete | FastAPI + PostgreSQL + Alembic, clean architecture, modular monolith |
| 7 | [`backend/`](./backend) (auth) | ✅ Complete | JWT + RBAC + multi-tenancy, Argon2id, OWASP API Top 10, security headers, audit trail |
| 8 | `backend/` (jobs) | 🔜 Planned | Celery + RabbitMQ + Redis, idempotency, retries, saga, SSE progress |
| 9 | `backend/` (observability) | 🔜 Planned | OpenTelemetry (traces/metrics/logs), app metrics, circuit breakers |
| 10 | [`frontend/`](./frontend) | 🔜 Planned | React + TypeScript + Vite + Tailwind + shadcn/ui + TanStack Query |
| 11 | `frontend/` (advanced) | 🔜 Planned | SSE live updates, Recharts, virtualized tables, Playwright E2E |
| 12 | `deploy/` (production) | 🔜 Planned | Multi-stage Docker, Trivy/Bandit, HPA, blue-green, Locust, contract tests |

---

## 🧩 Architecture

The project brings together infrastructure automation, infrastructure as code, container orchestration, observability, recovery workflows, and an evolving full-stack application.

```mermaid
flowchart TB
    subgraph DEV["Developer Workflow"]
        GH["GitHub Repository"]
        CI["GitHub Actions<br/>CI Jobs"]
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

    subgraph P6["Phases 6–12 — Full-Stack Application"]
        BE["Backend API<br/>FastAPI + PostgreSQL"]
        FE["Frontend<br/>React + TypeScript"]
        FE --> BE
    end

    CI -. "Validates" .-> P1
    CI -. "Validates" .-> P2
    CI -. "Validates" .-> P3
    CI -. "Validates" .-> P4
    CI -. "Validates" .-> P5
    CI -. "Validates" .-> P6

    API --> EXP
    API -. "Backup" .-> BACKUP
    BE -. "Consumes" .-> API
🛠️ Technology Stack
Category	Technologies
Programming	Python, TypeScript
API Development	FastAPI, Pydantic
Backend Infrastructure	PostgreSQL, SQLAlchemy, Alembic
Infrastructure	Nutanix AHV, Prism v4 API
Infrastructure as Code	Terraform
Containers	Docker, Docker Compose
Orchestration	Kubernetes, kind
Monitoring	Prometheus, Grafana
Disaster Recovery	boto3, S3-compatible storage
Testing	Pytest, kubeconform
CI/CD	GitHub Actions
Documentation	Markdown, Mermaid
Frontend (planned)	React, Vite, Tailwind CSS, TanStack Query
Background Jobs (planned)	Celery, RabbitMQ, Redis
Observability (planned)	OpenTelemetry
📦 Phase 1 — Nutanix AHV Automation
Module: ahv-automation/

A Python-based infrastructure automation API built with FastAPI and designed around the Nutanix Prism v4 API.

Features
FastAPI-based infrastructure management API.

Nutanix Prism v4 integration architecture.

VM lifecycle operation workflows.

Pydantic data validation.

Docker-based application environment.

Automated unit tests.

Quick Start
bash
cd ahv-automation
docker compose up --build
Open Swagger UI:

text
http://localhost:8000/docs
Run tests:

bash
pytest -v
Expected result: 5/5 tests passing.

Screenshot
https://./ahv-automation/docs/screenshots/swagger-ui.png

Implementation note: The current Phase 1 implementation uses a mock Prism Central adapter. It does not require Nutanix hardware. The real-client integration skeleton is present for future testing against a Nutanix lab environment.

⚙️ Phase 2 — Terraform Infrastructure as Code
Module: terraform/

Terraform modules for defining and validating Nutanix infrastructure resources.

Features
Nutanix nutanix_virtual_machine_v2 resource.

Provider authentication using API keys.

Environment-specific configuration.

VM configuration and subnet data lookup.

Reproducible Terraform configuration.

Automated Terraform validation in CI.

Quick Start
bash
cd terraform/environments/dev

cp terraform.tfvars.example terraform.tfvars
Configure the required Nutanix variables:

text
prism_endpoint
prism_api_key
cluster_ext_id
subnet_name
Initialize and validate:

bash
terraform init
terraform validate
terraform plan
To apply infrastructure changes:

bash
terraform apply
Implementation note: Terraform configuration is formatted and validation-clean. A plan against live infrastructure requires a reachable Prism Central endpoint and valid credentials. Applying changes requires an appropriate Nutanix lab environment.

📊 Phase 3 — Infrastructure Monitoring
Module: monitoring/

A monitoring stack combining a custom Python-based Nutanix exporter with Prometheus and Grafana.

Features
Custom Nutanix metrics exporter.

Prometheus scrape configuration.

Grafana dashboard provisioning.

Automated datasource configuration.

Infrastructure monitoring dashboard.

Docker Compose deployment.

Monitoring smoke tests in GitHub Actions.

Quick Start
From the repository root:

bash
docker compose -f docker-compose.monitoring.yml up --build
Access the services:

Service	Address	Purpose
Grafana	http://localhost:3000	Nutanix Overview dashboard
Prometheus	http://localhost:9090	Metrics and targets
Exporter	http://localhost:9101/metrics	Exported infrastructure metrics
Dashboard
The Grafana dashboard provides a centralized view of the monitoring metrics exposed by the custom exporter.

https://./monitoring/docs/screenshots/grafana-nutanix-overview.png

☸️ Phase 4 — Kubernetes Deployment
Module: k8s/

Kubernetes manifests and deployment validation using a local kind cluster.

Features
Kubernetes resource manifests.

Deployment configuration.

Local Kubernetes cluster using kind.

Manifest validation with kubeconform.

Kubernetes deployment smoke tests.

Automated Kubernetes validation in GitHub Actions.

This phase extends the platform beyond standalone Docker Compose services and demonstrates Kubernetes resource management and deployment workflows.

Implementation note: The repository's Kubernetes deployment and CI smoke tests use kind. This demonstrates Kubernetes deployment and validation; it should not be confused with a live Kubernetes cluster running on Nutanix AHV.

See k8s/ for manifests and deployment instructions.

🔄 Phase 5 — Disaster Recovery
Module: disaster-recovery/

A disaster recovery workflow demonstrating backup, simulated failure, restoration, and measured recovery objectives.

Features
S3-compatible backup using boto3.

Backup and restore scripts.

Failure simulation.

Recovery Time Objective (RTO) measurement.

Recovery Point Objective (RPO) measurement.

HTML disaster recovery report.

CI validation of recovery thresholds.

Quick Start
From the repository root:

bash
docker compose -f docker-compose.dr.yml up -d --build
Run the recovery workflow:

bash
python disaster-recovery/scripts/backup.py

python disaster-recovery/scripts/simulate_failure.py

python disaster-recovery/scripts/restore.py
Generated report:

text
disaster-recovery/reports/dr-report.html
What this demonstrates: Recovery objectives are measured through an actual backup and restore workflow rather than simply assumed. The CI pipeline also checks that the measured RTO remains within the configured threshold.

🧱 Phase 6 — Backend Application Platform (In Progress)
Module: backend/

A production-quality FastAPI backend built on clean architecture principles. This is the foundation for the full-stack application that consumes the Phase 1 API and exposes it through a proper service layer with persistence, validation, and audit logging.

Architecture
The backend uses a modular monolith organized into four strict layers:

text
api → application → domain ← infrastructure
domain/ — pure business entities and rules. No FastAPI, SQLAlchemy, or httpx imports. Enforced by tests/unit/test_architecture.py.

application/ — use cases and ports (Protocols). Orchestrates domain entities and infrastructure adapters.

infrastructure/ — adapters to external systems: SQLAlchemy ORM, HTTP clients, S3, etc.

api/ — thin HTTP layer. Delegates to application services.

Decision documented in backend/docs/adr/0001-modular-monolith.md.

Session Progress
Session	Focus	Status
6.1	Clean architecture skeleton, PostgreSQL, Alembic, CI	✅ Complete
6.2	SQLAlchemy models + first real migration	🔜 Next
6.3	Repository pattern + service layer	🔜 Planned
6.4	FastAPI routes under /api/v1/vms	🔜 Planned
6.5	Error envelope, pagination, filtering	🔜 Planned
6.6	Integration tests with testcontainers	🔜 Planned
6.7	OpenAPI customization, demo + screenshots	🔜 Planned
6.8	Backend README + Phase 6 final commit	🔜 Planned
Quick Start
bash
# Start PostgreSQL
docker compose -f docker-compose.backend.yml up -d postgres

# Set up the backend
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Apply migrations
alembic upgrade head

# Run tests, lint, and type check
pytest
ruff check app tests
mypy app
Or run the whole backend stack:

bash
docker compose -f docker-compose.backend.yml up --build
# API:      http://localhost:8001/api/v1/docs
# Health:   http://localhost:8001/health
What Session 6.1 Demonstrates
Clean architecture layers with enforced boundaries

PostgreSQL and Alembic configured from day one

Strict tooling: ruff (lint + format) and mypy (strict type checking)

Architecture tests that prevent the domain layer from importing I/O libraries

Structured JSON logging

API versioning under /api/v1

Automated CI with PostgreSQL service container

ADR documenting the modular monolith decision

🔐 Phase 7 — Authentication & Authorization (Planned)
Module: backend/ (extending Phase 6)

JWT-based authentication with secure token rotation.

Role-Based Access Control: admin, operator, viewer.

Multi-tenancy with organization-level resource isolation.

Argon2id password hashing.

OWASP API Security Top 10 mitigations.

Comprehensive audit logging.

Security tests: authentication bypass, authorization escalation, injection.

Planned demonstration: Every protected endpoint has a corresponding authorization test proving unauthorized access is rejected.

⚙️ Phase 8 — Operations Engine (Planned)
Module: backend/ (extending Phase 6)

Celery + RabbitMQ + Redis for asynchronous job processing.

Idempotency keys preventing duplicate operations.

Retry policies with exponential backoff.

Dead-letter queues for permanently failed tasks.

Transactional outbox pattern for reliable event publication.

Saga pattern for multi-step operations.

Server-Sent Events (SSE) for real-time progress streaming to the frontend.

Planned demonstration: A Terraform deployment submitted twice with the same idempotency key produces exactly one execution. The worker survives restart without duplicating jobs.

📡 Phase 9 — Observability & Reliability (Planned)
Module: backend/ (extending Phase 6)

OpenTelemetry instrumentation for traces, metrics, and logs.

Distributed tracing across API and background worker.

Structured JSON logs with trace IDs.

Application metrics exposed to Prometheus.

Circuit breakers for downstream dependencies.

Request timeouts and graceful shutdown.

Reliability tests: dependency failure, partial degradation, recovery.

Planned demonstration: A single request can be traced from HTTP handler through the service layer, repository, background worker, and back.

🎨 Phase 10 — Frontend Foundation (Planned)
Module: frontend/

React 18 + TypeScript (strict mode).

Vite for development and build.

Tailwind CSS + shadcn/ui component system.

TanStack Query for server state.

Zustand for client state.

React Router for navigation.

Accessible components (WCAG 2.1 AA).

Internationalization (English and French).

Design tokens, dark and light mode.

Planned demonstration: A complete infrastructure dashboard consuming the Phase 6 API, with a consistent design system across every page.

🚀 Phase 11 — Advanced Frontend (Planned)
Module: frontend/ (extending Phase 10)

Server-Sent Events for live operation status.

Recharts for time-series dashboards.

Virtualized tables for large datasets.

Code splitting and lazy loading.

Core Web Vitals measurement and optimization.

Playwright end-to-end tests.

Vitest + React Testing Library unit tests.

Visual regression testing.

Planned demonstration: A live monitoring dashboard with real-time charts, plus an E2E test that logs in, submits a deployment, watches progress stream, and verifies the result.

🏭 Phase 12 — Production Engineering (Planned)
Module: deploy/

Multi-stage Docker builds with distroless or slim base images.

Container security scanning (Trivy, Bandit, pip-audit).

Kubernetes resource limits and Horizontal Pod Autoscaling.

Secrets management via Kubernetes Secrets or external vault.

Blue-green and rolling deployment strategies.

Database migration strategy with rollback procedures.

Load testing with Locust.

Mutation testing with mutmut.

Contract testing between frontend and backend.

Full-stack CI/CD pipeline.

Planned demonstration: A documented blue-green deployment with measured rollback time, plus load test results showing the system handles concurrent users within defined SLOs.

🔁 Continuous Integration & Quality Checks
The repository uses GitHub Actions to automatically validate each development phase.

Current CI Jobs
CI Job	Purpose	Status
pytest	Phase 1 AHV automation tests	✅ Passing
Terraform Validate	Phase 2 Terraform validation	✅ Passing
Monitoring Smoke	Phase 3 monitoring stack validation	✅ Passing
kubeconform	Phase 4 Kubernetes manifest validation	✅ Passing
kind Smoke	Phase 4 Kubernetes deployment smoke test	✅ Passing
DR RTO/RPO	Phase 5 disaster recovery validation	✅ Passing
Backend Tests	Phase 6 lint, type check, migrations, tests	🚧 Added in 6.1
CI runs on every push and pull request. All jobs must pass before merging to main.

📂 Repository Structure
text
nutanix-infra-platform/
│
├── .github/
│   └── workflows/
│
├── ahv-automation/           # Phase 1: AHV VM automation
│   ├── docs/
│   ├── src/
│   └── tests/
│
├── terraform/                # Phase 2: IaC modules
│   ├── environments/
│   └── modules/
│
├── monitoring/               # Phase 3: Prometheus + Grafana
│   ├── exporters/
│   ├── prometheus/
│   ├── grafana/
│   └── docs/
│
├── k8s/                      # Phase 4: Kubernetes manifests
│
├── disaster-recovery/        # Phase 5: Backup and restore
│   ├── scripts/
│   ├── reports/
│   └── docs/
│
├── backend/                  # Phase 6–9: FastAPI backend (in progress)
│   ├── app/
│   │   ├── api/
│   │   ├── application/
│   │   ├── core/
│   │   ├── domain/
│   │   └── infrastructure/
│   ├── migrations/
│   ├── tests/
│   ├── docs/adr/
│   └── pyproject.toml
│
├── frontend/                 # Phase 10–11: React frontend (planned)
│
├── deploy/                   # Phase 12: Production deployment (planned)
│
├── docker-compose.monitoring.yml
├── docker-compose.dr.yml
├── docker-compose.backend.yml
└── README.md
📝 Implementation & Validation Notes
This project distinguishes between locally implemented and tested components, configuration validation, and functionality requiring external infrastructure.

Component	Current implementation
AHV automation	FastAPI application with mock Prism adapter
Terraform	Formatted and validated configuration; live execution requires Nutanix access
Monitoring	Docker-based Prometheus and Grafana stack
Kubernetes	Manifests deployed and smoke-tested with kind
Disaster Recovery	S3-compatible backup/restore workflow with measured RTO/RPO
Backend (Phase 6)	FastAPI + PostgreSQL + Alembic with clean architecture, tested locally and in CI
Backend auth/jobs/observability (Phases 7–9)	Planned; will be added incrementally with tests and documentation
Frontend (Phases 10–11)	Planned; will be built against real Phase 6 APIs
Production engineering (Phase 12)	Planned; will include measured deployment and load test results
CI/CD	Automated GitHub Actions jobs validating each phase
The project is designed to be reproducible without requiring immediate access to a physical Nutanix cluster. Where live infrastructure is required, the repository documents the relevant requirements.

🎯 Skills Demonstrated
Infrastructure & DevOps
Nutanix infrastructure automation concepts.

Nutanix Prism v4 API integration architecture.

Terraform infrastructure as code.

Docker and containerized services.

Kubernetes manifests and kind deployments.

Prometheus metrics and Grafana dashboards.

Backup and disaster recovery workflows.

RTO/RPO measurement.

Automated testing and CI/CD.

Backend Engineering (Phases 6–9)
Python and FastAPI development.

Clean architecture and modular monolith design.

PostgreSQL database design with SQLAlchemy and Alembic.

JWT authentication and role-based access control (planned).

Distributed job processing with Celery and RabbitMQ (planned).

OpenTelemetry observability (planned).

Comprehensive automated testing.

Frontend Engineering (Phases 10–11)
React and TypeScript development.

Component design systems and accessibility.

Server state management with TanStack Query.

Real-time updates via Server-Sent Events (planned).

End-to-end testing with Playwright (planned).

Full-Stack Integration (Phase 12)
API contract management between frontend and backend.

End-to-end type safety.

Secure authentication integration.

Production deployment strategies.

Load testing and performance verification.

🗺️ Future Improvements
Test the Prism adapter against a real Nutanix lab.

Execute Terraform provisioning against live Nutanix infrastructure.

Explore Kubernetes deployment on Nutanix AHV.

Expand infrastructure metrics and Grafana dashboards.

Add additional disaster recovery scenarios.

Complete the full-stack application phases 6–12.

👨‍💻 Author
Muhammad Adnan Shahzad

Machine Learning & AI Engineer | Infrastructure Automation | Cloud & DevOps

GitHub: @adnanphp

LinkedIn: adnanphy

<p align="center"> <strong>Built to demonstrate practical infrastructure engineering and full-stack application development through automation, observability, orchestration, and resilience.</strong> </p>

## Frontend Features (Phase 10)

- **VM Management**: list with name/power-state filters, detail page,
  create dialog, power on/off/restart, delete with confirmation
- **Operations Tracking**: track async operations by ID with SSE live
  updates (fetch-based, authenticated) and polling fallback
- **Events Audit Log**: outbox event table with event-type filter,
  publication status, and payload preview
- **Dark Mode**: light/dark/system toggle persisted to localStorage
- **i18n**: English and French translations via i18next
- **Error Handling**: Sonner toasts for all mutations, ErrorBoundary
  for uncaught render errors, Skeleton loading states
- **Tests**: 201 backend + 14 frontend unit + 5 Playwright E2E = 220 tests
