"""Celery application instance.

Broker: RabbitMQ (durable message queue).
Result backend: Redis (fast result retrieval).

Queues:
  - celery: main task queue (create_vm, ping, ...)
  - dead_letter: permanently-failed tasks for operator inspection

Dead-letter routing is handled explicitly in CreateVMTask.on_failure —
not via RabbitMQ's native x-dead-letter-exchange (which Celery doesn't
use for retry exhaustion).
"""

import os

from celery import Celery
from kombu import Exchange, Queue  # type: ignore[attr-defined]

# Default to localhost for dev; Docker Compose overrides via env
BROKER_URL = os.environ.get("CELERY_BROKER_URL", "amqp://platform:platform@localhost:5672//")
RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")

celery_app = Celery(
    "nutanix-platform",
    broker=BROKER_URL,
    backend=RESULT_BACKEND,
)

# Exchange for the dead-letter queue
dlq_exchange = Exchange("dlq", type="direct")  # type: ignore[no-untyped-call]

# Events exchange — outbox publisher publishes here; consumers bind here
events_exchange = Exchange("events", type="topic", durable=True)  # type: ignore[no-untyped-call]

celery_app.conf.update(
    # Serialization — JSON only, never pickle
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # Timezone
    timezone="UTC",
    enable_utc=True,
    # Worker behavior
    worker_prefetch_multiplier=1,  # fair dispatch
    task_acks_late=True,  # ack after task completes
    task_reject_on_worker_lost=False,
    # Timeouts
    task_time_limit=300,
    task_soft_time_limit=270,
    # Result expiry
    result_expires=24 * 3600,
    # Task discovery
    imports=["app.worker.tasks"],
    # Queues: main + dead letter
    task_queues=(
        Queue("celery", routing_key="celery"),  # type: ignore[no-untyped-call]
        Queue("dead_letter", dlq_exchange, routing_key="dead_letter"),  # type: ignore[no-untyped-call]
    ),
    # Default queue for new tasks
    task_default_queue="celery",
    # Beat schedule — periodic outbox publisher
    beat_schedule={
        "publish-outbox-events": {
            "task": "worker.publish_outbox_events",
            "schedule": 5.0,  # every 5 seconds
        },
    },
)
