# Backend — Phase 6 & 7

FastAPI backend for the Nutanix Infrastructure Management Platform. Clean-architecture modular monolith backed by PostgreSQL with JWT authentication, RBAC, multi-tenancy, and audit trail.

## Architecture
api → application → domain ← infrastructure

text

- **domain/** — pure Python entities (`VM`, `Operation`, `User`, `Organization`, `Role`) and Protocol ports. No I/O imports, enforced by architecture tests.
- **application/** — `VMService` and `AuthService` use cases. Constructor-injected ports.
- **infrastructure/** — SQLAlchemy ORM + repository adapters, HTTP AHV client, Argon2id hasher, PyJWT codec, test fakes.
- **api/** — FastAPI routes, Pydantic schemas, error envelope, request-ID + security-headers + metrics middleware.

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
3. First-run walkthrough
bash
# Register the first user — creates an organization
curl -X POST http://localhost:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@acme.com","password":"password123","organization_name":"Acme","role":"admin"}'

# Login — get tokens
TOKENS=$(curl -s -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@acme.com","password":"password123"}')
ACCESS=$(echo "$TOKENS" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Use the access token on any protected endpoint
curl http://localhost:8001/api/v1/auth/me \
  -H "Authorization: Bearer $ACCESS"

# Create a VM
curl -X POST http://localhost:8001/api/v1/vms \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -d '{"name":"web-01","cluster_ext_id":"c1"}'
4. Open the API
Swagger UI: http://localhost:8001/api/v1/docs

OpenAPI: http://localhost:8001/api/v1/openapi.json

Health: http://localhost:8001/health

Metrics: http://localhost:8001/metrics

5. Run the demo
bash
./scripts/demo.sh
Authentication flow
Access tokens: 30 minutes TTL, carry sub, role, org, jti

Refresh tokens: 7 days TTL, carry sub, jti

Every token has a jti (JWT ID) — unique fingerprint, enables future revocation

Refresh token CANNOT be used as access token (type check in decode)

Same error message for "user not found" and "wrong password" — no user enumeration

Authorization — RBAC
Three roles. Endpoint requirements:

Endpoint	Method	Auth	Roles	Org-scoped
/auth/register	POST	❌ (open)	—	—
/auth/login	POST	❌ (open)	—	—
/auth/refresh	POST	❌ (refresh token)	—	—
/auth/me	GET	✅	any	—
/vms	POST	✅	admin, operator	✅
/vms	GET	✅	admin, operator, viewer	✅
/vms/{id}	GET	✅	any	✅
/vms/{id}/power	POST	✅	admin, operator	✅
/vms/{id}	DELETE	✅	admin, operator	✅
/vms/{id}/operations	GET	✅	any	✅
Cross-org access returns 404, not 403 — do not leak the existence of resources in another tenant. This is the OWASP BOLA mitigation.

Multi-tenancy
Every VM has an organization_id (DB NOT NULL FK)

Every query filters by the authenticated user's organization_id

Cross-org access on ANY endpoint returns 404

Tested with sequential ID enumeration (tests/security/test_owasp_bola.py)

Audit trail
Every VM action is recorded in operations:

Column	Purpose
vm_ext_id	Snapshot reference (NOT a FK — audit outlives the VM)
user_id	Who performed the action (FK to users, ON DELETE SET NULL)
action	create / power:on / power:off / power:restart / delete
status	pending / running / succeeded / failed
message	Human-readable context (e.g., failure reason)
started_at / finished_at	Timestamp + duration
Deleted VMs leave their audit trail — vm_ext_id is a plain string, not a foreign key.

Security
Password hashing
Argon2id with argon2-cffi defaults (time_cost=3, memory_cost=64MB, parallelism=4). Tested in tests/unit/test_password_hasher.py.

JWT signing
HS256. Secret in JWT_SECRET env var. Must be a strong random value in production — default "change-me-in-prod" is a placeholder.

Security headers
Set on every response:

Header	Value	Purpose
X-Content-Type-Options	nosniff	Prevent MIME sniffing
X-Frame-Options	DENY	Prevent clickjacking
Referrer-Policy	strict-origin-when-cross-origin	Limit referrer leakage
Strict-Transport-Security	max-age=31536000; includeSubDomains	Enforce HTTPS (when behind TLS proxy or in production)
OWASP API Top 10 coverage
Risk	Tested	Evidence
API1 BOLA	✅	tests/security/test_owasp_bola.py
API2 Broken Auth	✅	tests/security/test_owasp_auth.py
API3 BOPLA	✅	tests/security/test_owasp_mass_assignment.py
API8 Injection	✅	tests/security/test_owasp_injection.py
Not yet addressed (planned phases):

API4 Unrestricted Resource Consumption — rate limiting (Phase 8)

API5 BFLA — admin-only routes (future)

API6 Unrestricted Business Flows — approval workflows (future)

API7 SSRF, API9 Improper Inventory, API10 Unsafe Consumption — N/A for current scope

Error envelope
All errors share one shape:

json
{
  "error": {
    "code": "not_found",
    "message": "VM 999 not found"
  }
}
Codes: not_found (404), validation_error (422), upstream_error (502), http_error (other). See docs/adr/0003-error-envelope.md.

Metrics
GET /metrics exposes Prometheus counters:

backend_http_requests_total{method,path,status}

backend_http_request_duration_seconds{method,path}

backend_http_requests_in_flight

backend_vm_operations_total{action,status}

Scraped by the Phase 3 Prometheus (monitoring/prometheus/prometheus.yml, job backend).

Tests
bash
# all
pytest

# by category
pytest -m unit             # pure logic, fakes — no DB
pytest -m integration      # real PostgreSQL via testcontainers

# by directory
pytest tests/unit/
pytest tests/integration/
pytest tests/e2e/
pytest tests/security/
Category	Files	Purpose
tests/unit/	9	Pure logic, architecture tests, fake repos
tests/integration/	7	Real PostgreSQL via testcontainers
tests/e2e/	1	Real FastAPI + real DB + fake AHV
tests/security/	5	OWASP API Top 10
145 tests. Coverage ~93%.

Lint / type / format
bash
ruff check app tests
ruff format --check app tests
mypy app
Strict on all three.

ADRs
docs/adr/0001-modular-monolith.md — modular monolith over microservices

docs/adr/0002-testcontainers-for-integration-tests.md — why testcontainers

docs/adr/0003-error-envelope.md — consistent error shape

docs/adr/0004-security-model.md — JWT + RBAC + multi-tenancy + audit

Screenshots
See docs/screenshots/README.md.

## Saga Pattern (Phase 8.8)

Multi-step VM provisioning uses orchestration-based sagas with reverse-order compensation.

### Steps

| Step | Forward action | Compensation |
|---|---|---|
| 1 | `create_vm` | `delete_vm` |
| 2 | `power_on` | `power_off` |
| 3 | `attach_metadata` | `remove_metadata` |
| 4 | `verify_ready` | (last step — no undo) |

### Flow
PENDING → RUNNING
├── all steps succeed → COMPLETED
└── step fails → COMPENSATING
├── all compensations succeed → COMPENSATED
└── any compensation fails → FAILED

text

### State machine

- `SagaOrchestrator.run()` — runs steps sequentially
- `SagaOrchestrator._compensate()` — runs compensations for completed steps in **reverse order**
- Compensation is **best-effort** — if one fails, remaining still run
- Step statuses: `pending → running → completed | failed → compensated | compensation_failed`

### Tests

`tests/unit/test_saga.py` covers the failure matrix:
- Happy path → `COMPLETED`
- Failure at step 2 → compensates step 1
- Failure at step 3 → compensates steps 2 and 1
- Compensation failure → saga `FAILED`

See ADR-009 for the decision rationale.

---

## Phase 9 — Observability (complete)

Three pillars with trace correlation as the key.

### Traces

- OpenTelemetry SDK with OTLP/HTTP export
- Auto-instrumentation: FastAPI, SQLAlchemy, httpx, Celery
- **Trace propagation** across API → RabbitMQ → worker → DB
- Fork-safe worker OTel via `worker_process_init`
- Disabled by default (`OTEL_ENABLED=false`) — no test overhead

### Metrics

| Metric | Type | Purpose |
|---|---|---|
| `backend_http_requests_total` | Counter | Request rate + status |
| `backend_http_request_duration_seconds` | Histogram | Latency (p50/p95/p99) |
| `backend_celery_task_total` | Counter | Task rate + status |
| `backend_celery_task_duration_seconds` | Histogram | Task duration |
| `backend_circuit_breaker_state` | Gauge | Circuit state (0/1/2) |
| `backend_vm_operations_total` | Counter | Business metric |

All exposed on `GET /metrics` — scraped by Phase 3 Prometheus.

### Logs

- JSON structured logging
- **`trace_id` + `span_id` in every log line** (via `trace.get_current_span()`)
- Grep a `trace_id` → full story from API → worker → DB

### Dashboards

- **Backend — Observability** (`backend-observability` uid)
- 3 rows: RED Overview, Celery Tasks, Circuit Breaker
- Provisioned via `monitoring/grafana/dashboards/backend-observability.json`

### Alerts

`monitoring/prometheus/alerts.yml` — 6 rules:

| Alert | Condition | Severity |
|---|---|---|
| HighErrorRate | 5xx ratio > 5% for 5m | warning |
| HighLatencyP95 | p95 > 1s for 5m | warning |
| CeleryTaskFailureRate | failure ratio > 10% for 5m | warning |
| CeleryTaskSlow | task p95 > 30s for 5m | warning |
| CircuitBreakerOpen | state == 2 for 1m | critical |
| CircuitBreakerHalfOpen | state == 1 for 2m | info |

Validated by `promtool check rules` in CI.

See ADR-010 for the full decision rationale.
