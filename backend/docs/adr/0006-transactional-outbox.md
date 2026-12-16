# ADR-006: Transactional Outbox for Event Durability

- **Status:** Accepted
- **Date:** 2026-12-17
- **Deciders:** Adnan (project owner)
- **Context:** Phase 8.5 requires VM state changes to emit events for downstream consumers. Writing state + publishing event in separate operations is a dual-write hazard: if the event publish fails after the DB commit, the event is lost (downstream never knows about the VM).

## Decision

Use the **transactional outbox pattern**:

1. VM state changes and their outbox events are written in a **single DB transaction** via `UnitOfWork.commit()`.
2. Events are stored in an `outbox_events` table with `published_at = NULL`.
3. A future publisher (Phase 8.5b) will poll unpublished events and deliver them to a message broker.
4. On successful publish, `published_at` is set — removing the event from the "unpublished" set.

## Consequences

**Positive:**
- **No lost events** — event is in the DB before commit; even if the process crashes after commit, the event persists and the publisher picks it up on restart
- **Atomic state + event** — no partial failure states
- **Audit-friendly** — the outbox is a complete history of events
- **Extensible** — new event types just add rows

**Negative:**
- **At-least-once delivery** — if publish succeeds but `published_at` update fails, the event is republished (consumers must be idempotent)
- **Polling overhead** — the publisher polls the outbox table (partially mitigated by the partial index on unpublished rows)
- **Ordering** — events are published in `id ASC` order, but no cross-partition ordering guarantee
- **UnitOfWork refactor** — the service now needs a UoW instead of individual repositories (this is a net positive — proper transaction management — but changes constructor signatures)

## Alternatives considered

- **Publish after commit, best-effort** — rejected: loses events on publish failure (the dual-write hazard)
- **2PC (two-phase commit) with broker** — rejected: RabbitMQ doesn't support 2PC; complex; brittle
- **Change Data Capture (Debezium)** — rejected: overkill for this scale; requires Kafka; not yet in the stack
- **Database triggers → notifications** — rejected: PostgreSQL LISTEN/NOTIFY is fire-and-forget, not durable

## Implementation notes

- `UnitOfWork` wraps a session + repositories (`vms`, `operations`, `outbox`), exposes `commit()` / `rollback()`
- Existing repository `add()` / `update()` methods still commit (backward compatible) — `_no_commit` variants use `flush()` only
- `VMService` uses `UnitOfWork` for atomic writes; `_record` supports `commit=False` to defer to the UoW
- The partial index `ix_outbox_events_unpublished` on `published_at IS NULL` makes `list_unpublished()` fast

## References

- [Microservices.io — Transactional Outbox](https://microservices.io/patterns/data/transactional-outbox.html)
- Chris Richardson, *Microservices Patterns*
- [Debezium blog — Reliable Microservices Data Exchange](https://debezium.io/blog/2019/02/19/reliable-microservices-data-exchange-with-the-outbox-pattern/)
