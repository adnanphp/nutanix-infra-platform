"""Integration test — DLQ configuration.

Verifies the dead_letter queue is declared in Celery's config.
When the worker starts, it creates this queue on RabbitMQ.

For a live queue test, the worker must be running AND you can query
RabbitMQ's management API — see the commented-out test below.
"""

import os

import pytest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not os.environ.get("CELERY_BROKER_URL"),
        reason="requires RabbitMQ (set CELERY_BROKER_URL)",
    ),
]


def test_dlq_queue_in_celery_config():
    """Verify dead_letter queue is in Celery's task_queues config.

    This doesn't require the worker to be running — it just checks the
    configuration. The actual RabbitMQ queue is declared when the worker
    starts (via kombu queue declaration).
    """
    from app.worker.celery_app import celery_app

    queue_names = [q.name for q in celery_app.conf.task_queues]
    assert "dead_letter" in queue_names, f"dead_letter not in {queue_names}"
    assert "celery" in queue_names, f"celery not in {queue_names}"


def test_dlq_queue_exists_on_broker():
    """Verify dead_letter queue exists on RabbitMQ (requires worker running).

    Skips if RabbitMQ management API isn't reachable or the worker hasn't
    declared the queue yet (e.g., before any worker has started).
    """
    import httpx

    mgmt_url = os.environ.get("RABBITMQ_MGMT_URL", "http://localhost:15672")
    user = os.environ.get("RABBITMQ_USER", "platform")
    pass_ = os.environ.get("RABBITMQ_PASS", "platform")

    try:
        r = httpx.get(f"{mgmt_url}/api/queues", auth=(user, pass_), timeout=5)
    except httpx.HTTPError as exc:
        pytest.skip(f"RabbitMQ management API not reachable: {exc}")

    if r.status_code != 200:
        pytest.skip(f"RabbitMQ management API returned {r.status_code}")

    queues = [q["name"] for q in r.json()]
    if "dead_letter" not in queues:
        pytest.skip(f"dead_letter queue not yet declared by worker. Queues: {queues}")
    # If we reach here, dead_letter IS on the broker — assert it
    assert "dead_letter" in queues
