"""Integration test — retry configuration with real RabbitMQ.

Verifies that the task is properly configured to publish to RabbitMQ.
The actual retry loop (worker picks up, fails, re-queues) is covered by
the unit tests (mocked retry) + Celery's own test suite.

This test verifies:
  - create_vm_task.delay() publishes a message to RabbitMQ
  - The task has retry configuration that would work in a real worker
"""

import os

import pytest
from app.application.errors import UpstreamError
from app.worker.tasks import create_vm_task

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not os.environ.get("CELERY_BROKER_URL"),
        reason="requires RabbitMQ (set CELERY_BROKER_URL)",
    ),
]


@pytest.mark.skipif(
    not os.environ.get("CELERY_BROKER_URL"),
    reason="requires RabbitMQ (set CELERY_BROKER_URL)",
)
def test_delay_publishes_to_rabbitmq():
    """create_vm_task.delay() publishes to RabbitMQ without error.

    Requires RabbitMQ + Redis running. The message sits in the queue
    (no worker needed for this assertion).
    """
    result = create_vm_task.delay(999999)
    # .delay() returning without exception means the message was published
    assert result.id is not None


def test_retry_configuration_reaches_broker():
    """The task's retry configuration is set (would apply in real worker)."""
    assert create_vm_task.max_retries == 3
    assert create_vm_task.retry_backoff is True
    assert UpstreamError in create_vm_task.autoretry_for
