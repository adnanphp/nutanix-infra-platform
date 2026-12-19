# ADR-012: Production Deployment Strategy

## Status

Accepted

## Context

Phase 12 hardens the platform for production: container images must be
minimal and secure, CI must gate on vulnerabilities, workloads must
autoscale, deployments must be zero-downtime, and contracts between
frontend and backend must be verified.

## Decision

### 1. Multi-stage Dockerfiles

Backend: `python:3.12-slim` builder with `uv`/`pip`, runtime adds `curl`
for healthcheck, runs as non-root `appuser` (uid 1000).

Frontend: `node:22-alpine` builder runs `npm run build`, runtime is
`nginx:1.27-alpine` serving `/dist` with SPA fallback and `/api` proxy
to `backend:8001`.

### 2. Security gates in CI

Trivy scans both images for HIGH/CRITICAL vulnerabilities with
`ignore-unfixed: true` (fail only on fixable findings). Bandit scans
backend Python for common security issues. Both run on every push
to `main`.

### 3. HPA

Backend: CPU 50%, min 2, max 10. Frontend: CPU 60%, min 2, max 6.
Requires Metrics Server in the cluster. The kind smoke test installs
metrics-server before applying manifests.

### 4. Blue-green with Argo Rollouts

Backend and frontend use Argo `Rollout` with `activeService` and
`previewService`. `autoPromotionEnabled: false` — promotion is manual
(`kubectl argo rollouts promote`). `scaleDownDelaySeconds: 30` keeps
the old ReplicaSet alive briefly for rollback.

### 5. Locust load testing

`loadtest/locustfile.py` simulates authenticated users listing VMs,
creating VMs (polling the operation), and reading events. CI runs a
10-user 30s smoke against the local backend.

### 6. Contract tests (Pact)

Frontend consumer tests define expectations for `GET /vms` and
`POST /vms`. The generated pact file is the contract. Provider
verification runs against the live backend when `/_pact/provider_states`
is implemented.

## Consequences

### Positive

- Images are minimal and run as non-root.
- Vulnerabilities are gated before merge.
- HPA scales on CPU; blue-green gives zero-downtime deploys with
  manual promotion.
- Locust catches performance regressions.
- Pact prevents frontend/backend drift.

### Negative / Trade-offs

- Trivy scans add ~2–3 min to CI.
- Metrics Server is an extra cluster dependency.
- Argo Rollouts is a CRD — requires installation in the cluster.
- Pact provider verification needs a backend test endpoint.

## References

- Phase 10–11: frontend + E2E (ADR-011)
- k8s manifests: `k8s/`
- CI: `.github/workflows/ci.yml`
