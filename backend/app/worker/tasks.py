"""Celery tasks.

Session 8.1: ping_task — proves the broker → worker → backend round-trip.
Session 8.2: create_vm_task — runs VM creation as a background job.
Session 8.4a: retry + exponential backoff on transient upstream failures.
Session 8.4b: dead-letter queue for permanently-failed tasks.
"""

import json
import logging
import os
from datetime import UTC, datetime
from typing import Any, cast

import redis
from celery import Task
from sqlalchemy.orm import sessionmaker

from app.application.errors import UpstreamError
from app.application.vm_service import VMService
from app.domain.operation import OperationStatus
from app.infrastructure.db.repositories import (
    SqlOperationRepository,
)
from app.infrastructure.db.session import engine
from app.infrastructure.db.unit_of_work import UnitOfWork
from app.infrastructure.integrations.ahv_client import HttpAHVClient
from app.worker.celery_app import celery_app

log = logging.getLogger(__name__)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _get_redis() -> redis.Redis:
    """Redis client for SSE pub/sub. Uses CELERY_RESULT_BACKEND's Redis."""
    redis_url = os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")

    return cast(
        redis.Redis,
        redis.from_url(redis_url, decode_responses=True),  # type: ignore[no-untyped-call]
    )


@celery_app.task(name="worker.ping")  # type: ignore[untyped-decorator]
def ping_task(message: str = "pong") -> dict[str, str]:
    """Trivial task to prove the broker → worker → backend round-trip."""
    log.info("ping_task received: %s", message)
    return {"echo": message, "worker": "ok"}


@celery_app.task(name="worker.dead_letter")  # type: ignore[untyped-decorator]
def dead_letter_task(payload: dict[str, Any]) -> dict[str, Any]:
    """Handle a permanently-failed task — log it for inspection.

    In production this might: write to a failures table, send an alert,
    create a ticket. For now: log the payload so it's visible in worker logs.

    Operators can inspect the dead_letter queue via:
      - RabbitMQ management UI: http://localhost:15672/#/queues
      - Or call the management API: GET /api/queues/%2f/dead_letter
    """
    log.error("DEAD LETTER: %s", payload)
    return {"received": True, "task": payload.get("task")}


class CreateVMTask(Task):  # type: ignore[misc,no-any-unimported]
    """Celery task with custom on_failure — transitions op to FAILED
    and publishes to the dead-letter queue after max_retries.
    """

    def on_failure(
        self,
        exc: Exception,
        task_id: str,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        einfo: Any,
    ) -> None:
        operation_id = args[0] if args else kwargs.get("operation_id")
        if operation_id is None:
            log.error("create_vm_task.on_failure: no operation_id in args/kwargs")
            return

        log.error(
            "create_vm_task exhausted retries for op %s: %s",
            operation_id,
            exc,
        )

        # 1. Transition the operation to FAILED (audit trail)
        db = SessionLocal()
        try:
            op_repo = SqlOperationRepository(db)
            op = op_repo.get_by_id(operation_id)
            if op is not None and op.status == OperationStatus.RUNNING:
                op.fail(f"max retries ({self.max_retries}) exceeded: {exc}")
                op_repo.update(op)
        finally:
            db.close()

        # 2. Publish to the dead-letter queue for operator inspection
        try:
            celery_app.send_task(
                "worker.dead_letter",
                args=[
                    {
                        "task": "worker.create_vm",
                        "operation_id": operation_id,
                        "task_id": task_id,
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                        "args": list(args),
                        "kwargs": kwargs,
                        "failed_at": datetime.now(UTC).isoformat(),
                    }
                ],
                queue="dead_letter",
                routing_key="dead_letter",
            )
            log.info("published dead letter for op %s", operation_id)
        except Exception as dlq_exc:
            log.exception("failed to publish dead letter: %s", dlq_exc)


@celery_app.task(  # type: ignore[untyped-decorator]
    base=CreateVMTask,
    bind=True,
    name="worker.create_vm",
    max_retries=3,
    autoretry_for=(UpstreamError,),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
)
def create_vm_task(self: Any, operation_id: int) -> dict[str, Any]:
    """Execute a VM creation from a pending operation record."""
    db = SessionLocal()
    try:
        uow = UnitOfWork(db)
        ahv = HttpAHVClient()
        service = VMService(uow, ahv)

        op = uow.operations.get_by_id(operation_id)
        if op is None:
            log.error("create_vm_task: operation %s not found", operation_id)
            return {"operation_id": operation_id, "status": "not_found"}

        if op.status != OperationStatus.PENDING:
            log.warning(
                "create_vm_task: operation %s already %s",
                operation_id,
                op.status.value,
            )
            return {"operation_id": operation_id, "status": op.status.value}

        op.start()
        uow.operations.update(op)

        request_data = op.result or {}
        try:
            vm = service.create_vm(
                name=request_data["name"],
                cluster_ext_id=request_data["cluster_ext_id"],
                organization_id=request_data["organization_id"],
                user_id=request_data.get("user_id"),
                memory_size_mib=request_data.get("memory_size_mib", 1024),
                num_sockets=request_data.get("num_sockets", 1),
                num_cores_per_socket=request_data.get("num_cores_per_socket", 1),
            )
        except UpstreamError as exc:
            log.warning(
                "create_vm_task upstream failure for op %s (retry %s/%s): %s",
                operation_id,
                self.request.retries + 1,
                self.max_retries,
                exc,
            )
            raise
        except Exception as exc:
            op.fail(f"unexpected error: {exc}")
            uow.operations.update(op)
            log.exception("create_vm_task unexpected failure for op %s", operation_id)
            return {"operation_id": operation_id, "status": "failed", "error": str(exc)}

        vm_data = {
            "id": vm.id,
            "ext_id": vm.ext_id,
            "name": vm.name,
            "cluster_ext_id": vm.cluster_ext_id,
            "organization_id": vm.organization_id,
            "memory_size_mib": vm.memory_size_mib,
            "num_sockets": vm.num_sockets,
            "num_cores_per_socket": vm.num_cores_per_socket,
            "power_state": vm.power_state.value,
            "created_at": vm.created_at.isoformat(),
        }
        op.vm_ext_id = vm.ext_id or ""
        op.succeed(result=vm_data)
        uow.operations.update(op)
        log.info("create_vm_task succeeded: op=%s vm=%s", operation_id, vm.id)
        return {"operation_id": operation_id, "status": "succeeded", "vm": vm_data}
    finally:
        db.close()


@celery_app.task(name="worker.publish_outbox_events")  # type: ignore[untyped-decorator]
def publish_outbox_events() -> dict[str, int]:
    """Publish unpublished outbox events to the events exchange.

    Called by Celery Beat every 5 seconds. Polls the outbox table,
    publishes each event to RabbitMQ's 'events' topic exchange with
    routing key = event_type, and marks published_at on success.

    On publish failure: increments attempts, stores last_error, leaves
    the event unpublished for the next poll. After max_attempts (10),
    the event is considered poison — still unpublished, but the attempts
    count makes it visible for operator inspection.

    Returns counts for observability.
    """
    from app.infrastructure.db.outbox_repository import SqlOutboxRepository
    from app.worker.celery_app import events_exchange

    db = SessionLocal()
    published = 0
    failed = 0
    try:
        repo = SqlOutboxRepository(db)
        events = repo.list_unpublished(limit=100)

        if not events:
            return {"published": 0, "failed": 0}

        # Publish via the worker's connection (reuses the broker connection)
        with (
            celery_app.connection_for_write() as conn,
            conn.channel() as channel,
        ):
            publisher = conn.Publisher(
                channel=channel,
                exchange=events_exchange,
                routing_key="",  # overridden per publish
            )
            for event in events:
                try:
                    # Routing key = event_type (e.g., "vm.created")
                    publisher.publish(
                        body=event.payload,
                        routing_key=event.event_type,
                        retry=False,
                    )
                    repo.mark_published(event.id)  # type: ignore[arg-type]
                    published += 1

                    # Also publish to Redis for SSE subscribers
                    # Snapshot FIRST, then PUBLISH (at-most-once safety)
                    try:
                        r = _get_redis()
                        op_id = event.payload.get("operation_id")
                        if op_id is not None:
                            channel = f"operations.{op_id}"
                            snapshot_key = f"operations.last.{op_id}"
                            event_json = json.dumps(event.payload)
                            # Snapshot before publish — late subscribers
                            # get terminal state even if they miss the event
                            r.setex(snapshot_key, 3600, event_json)
                            r.publish(channel, event_json)
                    except Exception as redis_exc:
                        log.warning(
                            "Redis SSE publish failed for event %s: %s",
                            event.id,
                            redis_exc,
                        )

                    log.info(
                        "published outbox event %s (%s)",
                        event.id,
                        event.event_type,
                    )
                except Exception as exc:
                    # Publish failed — record attempt, leave unpublished
                    failed += 1
                    try:
                        repo.record_attempt(event.id, str(exc))  # type: ignore[arg-type]
                    except Exception:
                        log.exception(
                            "failed to record outbox attempt for %s",
                            event.id,
                        )
                    log.exception(
                        "failed to publish outbox event %s: %s",
                        event.id,
                        exc,
                    )

        return {"published": published, "failed": failed}
    finally:
        db.close()
