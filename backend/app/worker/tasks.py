"""Celery tasks.

Session 8.1: only a placeholder ping task to prove the round-trip works.
Session 8.2 will add real VM operation tasks.
"""

import logging

from app.worker.celery_app import celery_app

log = logging.getLogger(__name__)


@celery_app.task(name="worker.ping")  # type: ignore[misc]
def ping_task(message: str = "pong") -> dict[str, str]:
    """Trivial task to prove the broker → worker → backend round-trip."""
    log.info("ping_task received: %s", message)
    return {"echo": message, "worker": "ok"}
