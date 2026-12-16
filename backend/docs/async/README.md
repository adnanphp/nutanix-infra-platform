# Async Operations Engine (Phase 8)

## Architecture
┌────────────┐ ┌────────────┐ ┌────────────┐
│ FastAPI │────►│ RabbitMQ │────►│ Celery │
│ :8001 │ │ :5672 │ │ worker │
└────────────┘ └────────────┘ └─────┬──────┘
│
┌────────────┐ │
│ Redis │◄───────┘
│ :6379 │ result backend
└────────────┘

text

### Components

| Component | Role | Why this choice |
|---|---|---|
| **RabbitMQ** | Message broker | Durable queues, native ack/nack, management UI, industry-standard for Celery [citation:2][citation:9] |
| **Redis** | Result backend | Fast result retrieval, TTL expiry, already familiar from Phase 7 [citation:1][citation:15] |
| **Celery** | Task queue framework | Standard Python async task framework, mature, well-documented [citation:15] |
| **Celery worker** | Executes tasks | Separate container, same image as backend, different command [citation:4] |

### Configuration choices

| Setting | Value | Rationale |
|---|---|---|
| `task_serializer` | `json` | Never pickle — security + cross-language compat [citation:15] |
| `worker_prefetch_multiplier` | `1` | Fair dispatch — workers don't hoard messages [citation:15] |
| `task_acks_late` | `True` | Ack after completion — survives worker crash [citation:15] |
| `result_expires` | `24h` | Redis cleanup — don't accumulate results forever [citation:15] |
| `task_time_limit` | `300s` | Hard cap — kill stuck tasks |
| `task_soft_time_limit` | `270s` | Soft cap — allows graceful shutdown |

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `CELERY_BROKER_URL` | `amqp://platform:platform@localhost:5672//` | RabbitMQ connection |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/1` | Redis result storage |

### Running locally

```bash
# Start infrastructure
docker compose -f docker-compose.backend.yml up -d rabbitmq redis

# Start worker (separate terminal)
export CELERY_BROKER_URL="amqp://platform:platform@localhost:5672//"
export CELERY_RESULT_BACKEND="redis://localhost:6379/1"
celery -A app.worker.celery_app worker --loglevel=info

# Or run everything at once
docker compose -f docker-compose.backend.yml up
Verifying the round-trip
python
from app.worker.tasks import ping_task

result = ping_task.delay("hello")
assert result.get(timeout=30) == {"echo": "hello", "worker": "ok"}
RabbitMQ Management UI
http://localhost:15672 — username platform, password platform.

Shows:

Queues (including celery)

Message rates

Connected consumers (workers)

Exchange routing

Phase 8 roadmap
Session	Focus
8.1	Infrastructure + Celery setup (this session)
8.2	First async task — create_vm as background job
8.3	Idempotency keys — same request → same operation
8.4	Retry + backoff + dead-letter queue
8.5	Transactional outbox — reliable event publication
8.6	SSE progress streaming
8.7	Circuit breakers
8.8	Saga pattern — multi-step VM provision
8.9	Docs + ADR-005 + demo
