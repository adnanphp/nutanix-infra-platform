"""Celery application instance.

Broker: RabbitMQ (durable message queue).
Result backend: Redis (fast result retrieval).

Both are configured via environment variables so tests can point at
testcontainers and production can point at managed services.
"""

import os

from celery import Celery

# Default to localhost for dev; Docker Compose overrides via env
BROKER_URL = os.environ.get("CELERY_BROKER_URL", "amqp://platform:platform@localhost:5672//")
RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")

celery_app = Celery(
    "nutanix-platform",
    broker=BROKER_URL,
    backend=RESULT_BACKEND,
)

celery_app.conf.update(
    # Serialization — JSON only, never pickle (security + cross-language compat)
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # Timezone
    timezone="UTC",
    enable_utc=True,
    # Worker behavior
    worker_prefetch_multiplier=1,  # fair dispatch — don't hoard messages
    task_acks_late=True,  # ack after task completes (not on receipt)
    task_reject_on_worker_lost=False,
    # Timeouts (generous for real VM operations; tighten per-task if needed)
    task_time_limit=300,
    task_soft_time_limit=270,
    # Result expiry — clean up Redis after 24h
    result_expires=24 * 3600,
    # Task discovery — import tasks module so workers register them
    imports=["app.worker.tasks"],
)
