# ADR-009: Saga Pattern for Multi-Step Operations

- **Status:** Accepted
- **Date:** 2026-12-17
- **Deciders:** Adnan (project owner)
- **Context:** Some VM operations span multiple steps (create → power → configure → verify). If a later step fails, earlier steps must be undone — otherwise the system is left in a partial state. Options: 2PC, distributed transactions, saga (orchestration or choreography).

## Decision

Use **orchestration-based sagas** with reverse-order compensation.

- **Forward steps**: run sequentially via `SagaOrchestrator.run()`
- **Compensation**: on step failure, run compensation handlers for **completed** steps in **reverse order**
- **Best-effort**: if a compensation fails, remaining compensations still run
- **State machine**: `PENDING → RUNNING → COMPLETED` or `RUNNING → COMPENSATING → COMPENSATED / FAILED`
- **Context propagation**: each step's output merges into the saga context for subsequent steps

## Why orchestration over choreography

Orchestration is a **central coordinator** that knows the workflow. Choreography is event-driven — each step reacts to events without a central controller.

| Aspect | Orchestration | Choreography |
|---|---|---|
| Visibility | Central state machine — easy to inspect | Distributed state — hard to trace |
| Testing | Failure matrix (steps × failure points) is the test suite | Requires event simulation |
| Debugging | One place to look | Events scattered across services |

**Orchestration wins** for this project — the failure matrix is the test suite, and the saga state is inspectable via DB.

## Consequences

**Positive:**
- **No partial state** — failed steps are compensated cleanly
- **Testable** — `SagaOrchestrator` + 4 failure-matrix tests
- **Explicit** — the orchestrator code is the workflow definition
- **Composable** — new saga types just add step + compensation handlers

**Negative:**
- **Compensation is not always possible** — some actions can't be undone (e.g., an email sent). In those cases: log + manual intervention.
- **Compensation failure is a real risk** — if `comp_a` fails, the system is left in an inconsistent state. We mark the saga `FAILED` and store the error for operator inspection.
- **At-least-once compensation** — a compensation that succeeds may be retried on crash (idempotent compensations are the caller's responsibility).
- **Orchestrator is in-process** — a saga runs in one worker. Long-running sagas need async saga execution (future).

## Alternatives considered

- **Two-phase commit (2PC)** — rejected: requires distributed transaction coordinator, blocks resources, not supported by RabbitMQ/AHV
- **Choreography** — rejected: no central visibility; harder to test
- **Retry-only without compensation** — rejected: leaves partial state on permanent failure

## Implementation notes

- `app/domain/saga.py` — `Saga`, `SagaStep`, `SagaStatus`, `StepStatus`
- `app/application/saga_orchestrator.py` — `SagaOrchestrator` with `run()` + `_compensate()`
- `app/application/saga_service.py` — `ProvisionVMSaga` (4-step VM provisioning)
- `tests/unit/test_saga.py` — failure matrix tests (happy path + 3 failure scenarios)

## References

- [Microservices.io — Saga Pattern](https://microservices.io/patterns/data/saga.html)
- Chris Richardson, *Microservices Patterns*
- [Temporal — Saga pattern](https://docs.temporal.io/application-design/compensation)
