# ADR-010: Observability Architecture

- **Status:** Accepted
- **Date:** 2026-12-17
- **Deciders:** Adnan (project owner)
- **Context:** Phase 9 adds production observability — traces, metrics, logs, dashboards, alerts. Need to decide: which signals, how they correlate, which backend, and how to keep tests fast.

## Decision

Implement **all three pillars** with **trace context as the correlation key**:

1. **Traces** — OpenTelemetry SDK, OTLP/HTTP exporter, auto-instrumentation for FastAPI, SQLAlchemy, httpx, Celery
2. **Metrics** — Prometheus client, RED for HTTP + Celery, circuit breaker state
3. **Logs** — JSON structured logging with `trace_id` + `span_id` injected via `trace.get_current_span()`

**Correlation**: every log line carries `trace_id` matching the OTel trace. Grep a `trace_id` → see every log line from API → worker → DB.

**Testing**: `OTEL_ENABLED=false` by default — tests don't pay OTel overhead. Manual smoke tests with the OTel Collector verify spans.

## Consequences

**Positive:**
- **Full request traceability** — one `trace_id` across API → broker → worker → DB
- **RED metrics** for HTTP + Celery — rate, errors, duration per endpoint/task
- **Grep-able logs** — `trace_id` appears in every log line
- **Alerts** — 6 Prometheus rules with `for` windows (no single-scrape flapping)
- **Dashboards** — Backend Observability dashboard in Grafana

**Negative:**
- **OTel overhead** in production (mitigated by `OTEL_ENABLED` flag; disabled in tests)
- **Fork-safe worker instrumentation** requires `worker_process_init` — the forked Celery worker inherits a broken TracerProvider
- **Metric naming** — `Counter("foo_total")` creates registry name `foo`; exposition adds `_total` (caused a test mismatch in 9.4)
- **Alert tuning** — thresholds (5% error, 1s p95) are guesses; need baseline data

## Alternatives considered

- **Traces only (no metrics)** — rejected: metrics are cheaper for alerting on rate/error
- **Logs only** — rejected: no aggregation, no correlation across processes
- **Datadog/New Relic** — rejected: external SaaS; portfolio project should be self-contained
- **OpenTelemetry-only metrics** (OTLP metrics) — rejected: Prometheus is already wired (Phase 3); RED via prometheus_client is simpler
- **Grafana Tempo/Loki** — rejected: out of scope; OTLP traces + Prometheus metrics + JSON logs cover the portfolio needs

## References

- [OpenTelemetry docs](https://opentelemetry.io/docs/)
- [OTel semantic conventions — HTTP](https://opentelemetry.io/docs/specs/semconv/http/)
- [Prometheus alerting best practices](https://prometheus.io/docs/practices/alerting/)
- [Google SRE Book — Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)
