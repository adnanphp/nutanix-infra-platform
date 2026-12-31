# 🏗️ Nutanix Infrastructure Automation & Management Platform

<p align="center">
  <strong>An end-to-end infrastructure automation, observability, disaster recovery, and full-stack management platform.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-TypeScript-3178C6?style=for-the-badge&logo=react&logoColor=white" alt="React">
  <img src="https://img.shields.io/badge/Terraform-IaC-7B42BC?style=for-the-badge&logo=terraform&logoColor=white" alt="Terraform">
  <img src="https://img.shields.io/badge/Docker-Containers-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Kubernetes-Orchestration-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white" alt="Kubernetes">
  <img src="https://img.shields.io/badge/CI-Green-brightgreen?style=for-the-badge&logo=githubactions&logoColor=white" alt="CI passing">
</p>

<p align="center">
  <a href="https://github.com/adnanphp/nutanix-infra-platform/actions">GitHub Actions</a> ·
  <a href="https://github.com/adnanphp/nutanix-infra-platform/tree/main/docs">Documentation</a> ·
  <a href="https://github.com/adnanphp/nutanix-infra-platform/issues">Issues</a>
</p>

---

## 🎯 Project Overview

**Nutanix Infrastructure Platform** is a modular infrastructure engineering and full-stack software project that brings together infrastructure automation, infrastructure as code, container orchestration, monitoring, disaster recovery, backend engineering, frontend development, and production deployment practices.

The platform is built around the Nutanix AHV ecosystem and demonstrates how infrastructure services can be managed through a modern application architecture.

Rather than implementing isolated demonstrations, the project connects multiple engineering disciplines into a unified platform.

### What the platform demonstrates

- **Infrastructure automation:** Nutanix AHV VM lifecycle management using FastAPI and a Prism API adapter.
- **Infrastructure as Code:** Terraform modules for Nutanix resource configuration and provisioning.
- **Monitoring and observability:** Custom infrastructure exporter, Prometheus, Grafana, dashboards, and alerting.
- **Container orchestration:** Docker, Docker Compose, Kubernetes manifests, and kind-based deployment validation.
- **Disaster recovery:** S3-compatible backup, restore workflows, and measured RTO/RPO.
- **Backend engineering:** FastAPI, PostgreSQL, clean architecture, authentication, authorization, asynchronous operations, and event processing.
- **Frontend engineering:** React, TypeScript, infrastructure dashboards, VM management, and real-time operation tracking.
- **Production engineering:** CI/CD, container security checks, deployment strategies, Kubernetes scaling, contract testing, and load testing.

> **Project objective:** Demonstrate practical engineering skills relevant to Infrastructure Engineer, Nutanix Administrator, Cloud Engineer, DevOps Engineer, Backend Developer, and Full-Stack Developer roles.

---

## 📊 Project Status

The twelve development phases have been implemented across the infrastructure, application, and production-engineering components.

| Area | Phases | Status |
|---|---:|---|
| Nutanix AHV automation | 1 | ✅ Implemented |
| Terraform infrastructure as code | 2 | ✅ Implemented |
| Infrastructure monitoring | 3 | ✅ Implemented |
| Kubernetes deployment | 4 | ✅ Implemented |
| Disaster recovery | 5 | ✅ Implemented |
| Backend application architecture | 6 | ✅ Implemented |
| Authentication and authorization | 7 | ✅ Implemented |
| Asynchronous operations engine | 8 | ✅ Implemented |
| Observability and reliability | 9 | ✅ Implemented |
| Frontend application | 10 | ✅ Implemented |
| Advanced frontend capabilities | 11 | ✅ Implemented |
| Production engineering and deployment | 12 | ✅ Implemented |

**Current CI status: Passing.**

The repository includes automated validation across infrastructure, backend, frontend, deployment, security, and testing workflows.

---

## 🧩 System Architecture

The platform is organized into cooperating infrastructure and application components.

```mermaid
flowchart TB
    USER["Infrastructure Administrator"]

    subgraph FRONTEND["Frontend Application"]
        UI["React + TypeScript"]
        DASH["Infrastructure Dashboard"]
        VMUI["VM Management"]
        OPSUI["Operations & Events"]
        UI --> DASH
        UI --> VMUI
        UI --> OPSUI
    end

    subgraph BACKEND["Backend Platform"]
        API["FastAPI REST API"]
        AUTH["JWT Authentication / RBAC"]
        APP["Application Services"]
        DOMAIN["Domain Layer"]
        INFRA["Infrastructure Adapters"]
        API --> AUTH
        API --> APP
        APP --> DOMAIN
        APP --> INFRA
    end

    subgraph ASYNC["Asynchronous Processing"]
        WORKER["Celery Workers"]
        MQ["RabbitMQ"]
        REDIS["Redis"]
        EVENTS["Event Processing / SSE"]
        MQ --> WORKER
        REDIS --> WORKER
        WORKER --> EVENTS
    end

    subgraph DATA["Persistence"]
        DB[("PostgreSQL")]
    end

    subgraph NUTANIX["Infrastructure Automation"]
        AHV["AHV Automation API"]
        PRISM["Prism API Adapter"]
        TF["Terraform"]
        AHV --> PRISM
    end

    subgraph OBS["Monitoring"]
        EXP["Nutanix Exporter"]
        PROM["Prometheus"]
        GRAF["Grafana"]
        EXP --> PROM --> GRAF
    end

    subgraph DR["Disaster Recovery"]
        BACKUP["Backup Workflow"]
        S3[("S3-Compatible Storage")]
        RESTORE["Restore Workflow"]
        BACKUP --> S3 --> RESTORE
    end

    USER --> UI
    UI --> API
    API --> DB
    APP --> AHV
    APP --> MQ
    APP --> REDIS
    WORKER --> DB
    EVENTS --> UI
    AHV --> EXP
    TF --> AHV
    DB --> BACKUP
```

### Architectural principles

- Modular separation of infrastructure and application responsibilities.
- Clean architecture and dependency inversion in the backend.
- API-driven infrastructure management.
- Stateless authentication with controlled authorization.
- Asynchronous processing for long-running operations.
- Persistent operation and event records.
- Containerized services with reproducible configurations.
- Automated validation throughout the development lifecycle.

---

## 🚀 Modules & Engineering Capabilities

### 1. Nutanix AHV Infrastructure Automation

**Directory:** [`ahv-automation/`](./ahv-automation)

A Python-based infrastructure automation API built with FastAPI and designed around the Nutanix Prism v4 API.

**Capabilities:**
- VM lifecycle management workflows.
- FastAPI endpoints and Pydantic validation.
- Prism API adapter architecture.
- Mock infrastructure client for reproducible development.
- Docker-based application environment.
- Automated API tests.

**Quick start:**

```bash
cd ahv-automation
docker compose up --build
```

Swagger documentation:

`http://localhost:8000/docs`

Run tests:

```bash
pytest -v
```

**Implementation note:** The current adapter uses a mock Prism Central client. Live Nutanix hardware is not required to run the demonstration. Real infrastructure integration requires an appropriately configured Nutanix environment.

---

### 2. Terraform Infrastructure as Code

**Directory:** [`terraform/`](./terraform)

Terraform configurations for defining and validating Nutanix infrastructure resources.

**Capabilities:**
- Nutanix VM resource definitions.
- Provider configuration and API-key authentication.
- Environment-specific configuration.
- VM and subnet configuration.
- Reproducible infrastructure definitions.
- Automated formatting and validation in CI.

**Quick start:**

```bash
cd terraform/environments/dev

cp terraform.tfvars.example terraform.tfvars

terraform init
terraform validate
terraform plan
```

Live provisioning requires a reachable Prism Central endpoint, valid credentials, and an appropriate Nutanix environment.

---

### 3. Infrastructure Monitoring & Observability

**Directory:** [`monitoring/`](./monitoring)

A containerized monitoring environment combining a custom Nutanix exporter with Prometheus and Grafana.

**Capabilities:**
- Custom Python infrastructure metrics exporter.
- Prometheus scraping and metrics collection.
- Grafana dashboards and provisioning.
- Infrastructure monitoring.
- Alert rules and monitoring configuration.
- Automated monitoring smoke tests.

**Quick start:**

From the repository root:

```bash
docker compose -f docker-compose.monitoring.yml up --build
```

| Service | Address |
|---|---|
| Grafana | `http://localhost:3000` |
| Prometheus | `http://localhost:9090` |
| Exporter metrics | `http://localhost:9101/metrics` |

**Grafana dashboard:**

![Nutanix Grafana Dashboard](./monitoring/docs/screenshots/grafana-nutanix-overview.png)

---

### 4. Kubernetes Deployment

**Directory:** [`k8s/`](./k8s)

Kubernetes manifests and deployment validation using a local kind cluster.

**Capabilities:**
- Kubernetes resource definitions.
- Application deployment configuration.
- Local Kubernetes cluster deployment.
- Manifest validation using kubeconform.
- Deployment smoke tests.
- Automated Kubernetes validation in GitHub Actions.

The project demonstrates Kubernetes deployment and validation using kind. This is distinct from deploying a production Kubernetes cluster directly on Nutanix AHV.

---

### 5. Disaster Recovery

**Directory:** [`disaster-recovery/`](./disaster-recovery)

A disaster recovery implementation demonstrating backup, failure simulation, restoration, and measured recovery objectives.

**Capabilities:**
- S3-compatible storage using boto3.
- Automated backup and restore workflows.
- Failure simulation.
- Recovery Time Objective (RTO) measurement.
- Recovery Point Objective (RPO) measurement.
- HTML recovery reports.
- Automated recovery validation.

**Quick start:**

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

`disaster-recovery/reports/dr-report.html`

The important distinction is that recovery objectives are measured through the backup and restore workflow rather than simply documented as theoretical targets.

---

## 🧱 6. Backend Engineering Platform

**Directory:** [`backend/`](./backend)

The backend is a modular FastAPI application designed using clean architecture principles.

### Architecture

The application separates business rules from infrastructure and framework dependencies.

```text
backend/app/
│
├── api/                 # HTTP endpoints and API versioning
├── application/         # Use cases and application services
├── domain/              # Business entities and domain rules
├── infrastructure/      # Database and external service adapters
├── core/                # Configuration, security and shared components
└── worker/              # Background task processing
```

Dependency direction:

```text
API → Application → Domain
          ↑
    Infrastructure
```

The domain layer remains independent of infrastructure-specific implementation details.

Architecture decisions are documented in:

[`backend/docs/adr/`](./backend/docs/adr)

### Backend capabilities

| Area | Implementation |
|---|---|
| API | FastAPI, REST, OpenAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT |
| Password security | Argon2id |
| Authorization | Role-Based Access Control |
| Multi-tenancy | Organization-level isolation |
| Background processing | Celery |
| Message broker | RabbitMQ |
| Cache and event support | Redis |
| Event delivery | Transactional event processing and SSE |
| Testing | Pytest |
| Linting | Ruff |
| Type checking | Strict mypy |

### Security and reliability

The backend includes:

- JWT authentication and token handling.
- Role-based authorization.
- Organization-level resource isolation.
- Password hashing with Argon2id.
- Audit logging.
- API security controls.
- OWASP-oriented security testing.
- Structured application logging.
- Error handling and validation.
- Asynchronous task execution and operation tracking.

### Quick start

Start PostgreSQL:

```bash
docker compose -f docker-compose.backend.yml up -d postgres
```

Install the backend:

```bash
cd backend

python -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
```

Apply database migrations:

```bash
alembic upgrade head
```

Run the backend test and quality checks:

```bash
pytest -q

ruff check app tests

ruff format --check app tests

mypy app
```

Alternatively, run the containerized backend stack:

```bash
docker compose -f docker-compose.backend.yml up --build
```

| Endpoint | Address |
|---|---|
| API documentation | `http://localhost:8001/api/v1/docs` |
| Health check | `http://localhost:8001/health` |

---

## 🎨 7. Frontend Application

**Directory:** [`frontend/`](./frontend)

A modern infrastructure management interface built with React and TypeScript.

### Technology stack

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- TanStack Query
- Zustand
- React Router
- Recharts
- i18next

### Implemented features

**Infrastructure dashboard**
- Overview interface.
- Infrastructure navigation.
- Summary and monitoring-oriented views.

**Virtual machine management**
- VM listing.
- Name and power-state filtering.
- Individual VM detail pages.
- VM creation dialog.
- Power on, power off, and restart operations.
- Delete operations with confirmation.

**Operations management**
- Asynchronous operation tracking.
- Authenticated, fetch-based Server-Sent Events.
- Polling fallback when streaming is unavailable.
- Operation status and progress visibility.

**Events and audit interface**
- Event log table.
- Event-type filtering.
- Publication status.
- Event payload preview.

**User experience**
- Dark, light, and system themes.
- English and French translations.
- Persistent theme preferences.
- Toast notifications.
- Error boundaries.
- Skeleton loading states.

**Testing**
- Frontend unit tests.
- Playwright end-to-end tests.

---

## ⚙️ 8. Production Engineering & Deployment

**Related directories:** [`k8s/`](./k8s), [`contracts/`](./contracts), [`loadtest/`](./loadtest), and [`.github/workflows/`](./.github/workflows)

The production engineering component focuses on making the application reproducible, testable, observable, and deployable.

### Engineering capabilities

| Area | Implementation |
|---|---|
| Containerization | Multi-stage Docker builds |
| Container orchestration | Kubernetes |
| Deployment | Rolling and blue-green deployment patterns |
| Scaling | Kubernetes HPA configuration |
| Security | Trivy and application security checks |
| Backend quality | Ruff, mypy, Pytest |
| Frontend quality | Unit and browser-based E2E tests |
| API integration | Contract testing |
| Performance | Load testing with Locust |
| CI/CD | GitHub Actions |

### Security and quality gates

The CI workflows validate application and infrastructure changes before they are considered complete.

The project includes automated checks for code quality, type correctness, application tests, infrastructure configuration, container security, and deployment-related validation.

### Contract and load testing

- [`contracts/`](./contracts) contains API contract testing components.
- [`loadtest/`](./loadtest) contains load-testing configurations and scenarios.

These components extend testing beyond individual functions and API endpoints to examine integration and operational behaviour.

---

## 🔁 Continuous Integration & Quality Assurance

GitHub Actions is used to automate validation across the repository.

### Validation areas

| Validation | Purpose |
|---|---|
| Backend linting | Ruff code-quality checks |
| Backend formatting | Ruff formatting verification |
| Static type checking | Strict mypy |
| Backend tests | Pytest |
| Infrastructure tests | Automated Python tests |
| Terraform validation | Infrastructure configuration correctness |
| Monitoring smoke tests | Monitoring service validation |
| Kubernetes validation | kubeconform |
| Kubernetes smoke tests | kind deployment validation |
| Disaster recovery | Backup, restore, RTO/RPO validation |
| Frontend tests | Unit and component testing |
| Browser E2E | Playwright |
| Security checks | Container and application security gates |
| Contract tests | API compatibility |
| Load tests | Performance and workload validation |

**Latest backend CI verification:**

```text
Ruff lint:             Passed
Ruff format:           Passed
Mypy:                  Passed
Pytest:                196 passed, 5 skipped
```

The backend test run reported approximately **85% coverage**.

The frontend test suite additionally includes 14 unit tests and 5 Playwright end-to-end tests.

For the latest workflow results, see:

[GitHub Actions — Workflow Runs](https://github.com/adnanphp/nutanix-infra-platform/actions)

---

## 📂 Repository Structure

```text
nutanix-infra-platform/
│
├── .github/
│   └── workflows/              # CI/CD workflows
│
├── ahv-automation/              # Nutanix AHV automation API
│   ├── src/
│   ├── tests/
│   └── docs/
│
├── backend/                     # FastAPI application platform
│   ├── app/
│   │   ├── api/
│   │   ├── application/
│   │   ├── core/
│   │   ├── domain/
│   │   ├── infrastructure/
│   │   └── worker/
│   ├── migrations/
│   ├── tests/
│   ├── docs/
│   └── pyproject.toml
│
├── contracts/                   # API contract testing
│
├── disaster-recovery/           # Backup and restore workflows
│   ├── scripts/
│   ├── reports/
│   └── docs/
│
├── docs/                        # Project documentation
│
├── frontend/                    # React + TypeScript application
│
├── k8s/                         # Kubernetes manifests
│
├── loadtest/                    # Load testing
│
├── monitoring/                  # Prometheus + Grafana
│   ├── exporters/
│   ├── prometheus/
│   ├── grafana/
│   └── docs/
│
├── terraform/                   # Nutanix Terraform modules
│   ├── environments/
│   └── modules/
│
├── docker-compose.backend.yml
├── docker-compose.dr.yml
├── docker-compose.monitoring.yml
│
├── .trivyignore.yaml
├── .gitignore
└── README.md
```

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming languages | Python, TypeScript |
| Backend framework | FastAPI |
| Frontend framework | React |
| API development | REST, OpenAPI, Pydantic |
| Database | PostgreSQL |
| ORM and migrations | SQLAlchemy, Alembic |
| Authentication | JWT, Argon2id |
| Background processing | Celery |
| Messaging | RabbitMQ |
| Caching and event support | Redis |
| Infrastructure | Nutanix AHV, Prism API |
| Infrastructure as Code | Terraform |
| Containers | Docker, Docker Compose |
| Orchestration | Kubernetes, kind |
| Monitoring | Prometheus, Grafana |
| Disaster recovery | boto3, S3-compatible storage |
| Frontend state | TanStack Query, Zustand |
| Frontend styling | Tailwind CSS, shadcn/ui |
| Testing | Pytest, Vitest, Playwright |
| Static analysis | Ruff, mypy |
| Security | Trivy and application security checks |
| Performance testing | Locust |
| CI/CD | GitHub Actions |
| Documentation | Markdown, Mermaid, ADRs |

---

## 📝 Implementation Scope & Technical Boundaries

The repository distinguishes between implemented software, locally validated infrastructure, and operations requiring external infrastructure.

| Component | Implementation scope |
|---|---|
| AHV automation | FastAPI application with mock Prism adapter |
| Terraform | Validated infrastructure configuration; live provisioning requires Nutanix access |
| Monitoring | Containerized Prometheus and Grafana environment |
| Kubernetes | Manifests and deployment validation using kind |
| Disaster recovery | S3-compatible backup and restore with measured recovery objectives |
| Backend | FastAPI, PostgreSQL, authentication, authorization, operations and event processing |
| Frontend | React and TypeScript infrastructure management interface |
| Production engineering | CI/CD, security gates, deployment patterns, contract and load testing |

The platform is designed to be reproducible without requiring immediate access to physical Nutanix infrastructure. Where external infrastructure is necessary, the relevant requirements are documented.

---

## 🎯 Engineering Skills Demonstrated

### Infrastructure & Cloud Engineering
- Nutanix AHV infrastructure automation concepts.
- Prism API integration architecture.
- Terraform infrastructure as code.
- Docker and containerized services.
- Kubernetes deployment and validation.
- Infrastructure monitoring.
- Disaster recovery and RTO/RPO measurement.

### Backend Engineering
- Python and FastAPI.
- REST API design and OpenAPI.
- Clean architecture and modular monoliths.
- PostgreSQL database engineering.
- SQLAlchemy and Alembic.
- JWT authentication and RBAC.
- Multi-tenancy and audit logging.
- Asynchronous processing and event-driven workflows.
- Strict static type checking and automated testing.

### Frontend Engineering
- React and TypeScript.
- Component-based application architecture.
- Infrastructure dashboards.
- Server state and client state management.
- Real-time updates using SSE.
- Internationalization.
- Responsive interface development.
- Browser-based end-to-end testing.

### DevOps & Production Engineering
- GitHub Actions CI/CD.
- Container security scanning.
- Kubernetes deployment patterns.
- Horizontal Pod Autoscaling.
- Contract testing.
- Load testing.
- Automated infrastructure validation.
- Monitoring and operational reliability.

---

## 🗺️ Future Development

Although the twelve planned development phases have been implemented, the platform can continue evolving through:

- Testing the Prism adapter against a real Nutanix lab.
- Executing Terraform provisioning against live infrastructure.
- Expanding infrastructure metrics and Grafana dashboards.
- Adding additional disaster recovery scenarios.
- Improving performance under concurrent workloads.
- Expanding integration and security test coverage.
- Refining deployment automation and operational documentation.

---

## 👨‍💻 Author

**Muhammad Adnan Shahzad**

Machine Learning & AI Engineer | Infrastructure Automation | Cloud & DevOps

- GitHub: [@adnanphp](https://github.com/adnanphp)
- LinkedIn: [adnanphy](https://www.linkedin.com/in/adnanphy/)

---

<p align="center">
  <strong>Built with Python, infrastructure automation, distributed services, modern web technologies, and a strong emphasis on testing and engineering discipline.</strong>
</p>

<p align="center">
  ⭐ If you find this project interesting, consider giving the repository a star.
</p>
