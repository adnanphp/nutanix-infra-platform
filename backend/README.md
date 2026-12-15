# Backend — Phase 6

FastAPI backend for the Nutanix Infrastructure Management Platform. Clean-architecture modular monolith backed by PostgreSQL. Consumes the Phase 1 AHV API as its upstream Prism adapter.

## Architecture
api → application → domain ← infrastructure

text

- **domain/** — pure Python entities (`VM`, `Operation`) and Protocol ports (`VMRepository`, `AHVClient`). No I/O imports.
- **application/** — `VMService` use cases. Constructor-injected ports.
- **infrastructure/** — SQLAlchemy ORM + repository adapters, HTTP AHV client, test fakes.
- **api/** — thin FastAPI routes, Pydantic schemas, error envelope, request-ID + metrics middleware.

Boundary purity is enforced by `tests/unit/test_architecture.py`.

## Quick start

### 1. Start PostgreSQL

```bash
cd ..
docker compose -f docker-compose.backend.yml up -d postgres
2. Install and start the backend
bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Phase 1 must be running on :8000 for upstream calls
cd ../ahv-automation && docker compose up -d && cd ../backend

./run-dev.sh    # applies alembic migrations + starts uvicorn on :8001
3. Open the API
Swagger UI: http://localhost:8001/api/v1/docs

OpenAPI: http://localhost:8001/api/v1/openapi.json

Health: http://localhost:8001/health

Metrics: http://localhost:8001/metrics (Prometheus exposition format)

4. Run the demo
bash
./scripts/demo.sh
Endpoints (v1)
Method	Path	Description
POST	/api/v1/vms	Create a VM (calls Phase 1 upstream, persists locally)
GET	/api/v1/vms	List VMs — supports ?power_state= and ?name= filters + limit/offset
GET	/api/v1/vms/{id}	Get one VM
POST	/api/v1/vms/{id}/power	Power on / off / restart
DELETE	/api/v1/vms/{id}	Delete a VM
GET	/api/v1/vms/{id}/operations	Operation audit trail for this VM
Meta: GET /api/v1/ping, GET /health, GET /metrics.

Error envelope
All errors share one shape:

json
{
  "error": {
    "code": "not_found",
    "message": "VM 999 not found"
  }
}
Codes: not_found (404), validation_error (422), upstream_error (502), http_error (other).

Metrics
GET /metrics exposes Prometheus counters:

backend_http_requests_total{method,path,status}

backend_http_request_duration_seconds{method,path} (histogram)

backend_http_requests_in_flight

backend_vm_operations_total{action,status}

Scraped by the Phase 3 Prometheus (monitoring/prometheus/prometheus.yml, job backend).

Tests
bash
# all
pytest

# unit only (no DB, no Docker)
pytest -m unit

# integration only (testcontainers PostgreSQL)
pytest -m integration

# specific file
pytest tests/e2e/test_full_stack.py -v
Test categories:

Unit (tests/unit/) — pure logic, fakes, architecture rules

Integration (tests/integration/) — real PostgreSQL via testcontainers

E2E (tests/e2e/) — real FastAPI + real DB + fake AHV

Coverage target: ≥80% on app/.

Lint / type / format
bash
ruff check app tests
ruff format --check app tests
mypy app
Strict on all three.

ADRs
docs/adr/0001-modular-monolith.md
