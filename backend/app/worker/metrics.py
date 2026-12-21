"""Celery signal handlers — task metrics for Prometheus.

Hooks:
- task_prerun: start timer, increment in-flight
- task_postrun: record duration + status (success/failure)
"""

import logging
import time
from typing import Any

from celery.signals import task_postrun, task_prerun

from app.core.metrics import CELERY_TASK_DURATION_SECONDS, CELERY_TASK_TOTAL

log = logging.getLogger(__name__)

# Track start time per task_id
_start_times: dict[str, float] = {}


@task_prerun.connect(weak=False)  # type: ignore[untyped-decorator]
def _on_task_prerun(
    sender: Any,
    task_id: str,
    task: Any,
    args: Any,
    kwargs: Any,
    **extra: Any,
) -> None:
    _start_times[task_id] = time.monotonic()


@task_postrun.connect(weak=False)  # type: ignore[untyped-decorator]
def _on_task_postrun(
    sender: Any,
    task_id: str,
    task: Any,
    args: Any,
    kwargs: Any,
    retval: Any,
    state: str,
    **extra: Any,
) -> None:
    task_name = getattr(task, "name", "unknown")
    start = _start_times.pop(task_id, None)
    duration = time.monotonic() - start if start is not None else 0.0

    # Celery state: SUCCESS, FAILURE, RETRY, REVOKED, STARTED
    status = (state or "unknown").lower()
    CELERY_TASK_TOTAL.labels(task_name=task_name, status=status).inc()
    CELERY_TASK_DURATION_SECONDS.labels(task_name=task_name).observe(duration)
