"""Celery tasks.

Session 8.1: ping_task — proves the broker → worker → backend round-trip.
Session 8.2: create_vm_task — runs VM creation as a background job.
Session 8.4a: retry + exponential backoff on transient upstream failures.
"""

import logging
from typing import Any

from celery import Task
from sqlalchemy.orm import sessionmaker

from app.application.errors import UpstreamError
from app.application.vm_service import VMService
from app.domain.operation import OperationStatus
from app.infrastructure.db.repositories import (
    SqlOperationRepository,
    SqlVMRepository,
)
from app.infrastructure.db.session import engine
from app.infrastructure.integrations.ahv_client import HttpAHVClient
from app.worker.celery_app import celery_app

log = logging.getLogger(__name__)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@celery_app.task(name="worker.ping")  # type: ignore[misc]
def ping_task(message: str = "pong") -> dict[str, str]:
    """Trivial task to prove the broker → worker → backend round-trip."""
    log.info("ping_task received: %s", message)
    return {"echo": message, "worker": "ok"}


class CreateVMTask(Task):  # type: ignore[misc,no-any-unimported]
    """Celery task with custom on_failure — transitions op to FAILED
    after max_retries is exhausted.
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

        db = SessionLocal()
        try:
            op_repo = SqlOperationRepository(db)
            op = op_repo.get_by_id(operation_id)
            if op is None:
                return
            if op.status == OperationStatus.RUNNING:
                op.fail(f"max retries ({self.max_retries}) exceeded: {exc}")
                op_repo.update(op)
        finally:
            db.close()


@celery_app.task(  # type: ignore[misc]
    base=CreateVMTask,
    bind=True,
    name="worker.create_vm",
    max_retries=3,
    autoretry_for=(UpstreamError,),
    retry_backoff=True,  # exponential: 1s, 2s, 4s
    retry_backoff_max=60,  # cap at 60s
    retry_jitter=True,  # randomize to prevent thundering herd
)
def create_vm_task(self: Any, operation_id: int) -> dict[str, Any]:
    """Execute a VM creation from a pending operation record.

    Retries on UpstreamError (AHV transient failures) with exponential
    backoff. Non-upstream errors fail immediately — they're likely code
    bugs that a retry won't fix.

    Operation state transitions:
      PENDING → RUNNING (first attempt, committed)
      RUNNING stays through retries
      SUCCEEDED on success (with VM data in result)
      FAILED after max_retries exhausted (on_failure handler writes it)
    """
    db = SessionLocal()
    try:
        op_repo = SqlOperationRepository(db)
        vm_repo = SqlVMRepository(db)
        ahv = HttpAHVClient()
        service = VMService(vm_repo, ahv, op_repo)

        op = op_repo.get_by_id(operation_id)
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

        # Transition to RUNNING (idempotent across retries)
        op.start()
        op_repo.update(op)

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
            # autoretry_for catches this → schedules retry with backoff
            log.warning(
                "create_vm_task upstream failure for op %s (retry %s/%s): %s",
                operation_id,
                self.request.retries + 1,
                self.max_retries,
                exc,
            )
            raise
        except Exception as exc:
            # Non-upstream error — fail immediately (likely code bug)
            op.fail(f"unexpected error: {exc}")
            op_repo.update(op)
            log.exception("create_vm_task unexpected failure for op %s", operation_id)
            return {"operation_id": operation_id, "status": "failed", "error": str(exc)}

        # Success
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
        op_repo.update(op)
        log.info("create_vm_task succeeded: op=%s vm=%s", operation_id, vm.id)
        return {"operation_id": operation_id, "status": "succeeded", "vm": vm_data}
    finally:
        db.close()
