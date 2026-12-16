"""Celery tasks.

Session 8.1: ping_task — proves the broker → worker → backend round-trip.
Session 8.2: create_vm_task — runs VM creation as a background job.
"""

import logging
from typing import Any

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


@celery_app.task(  # type: ignore[misc]
    name="worker.create_vm",
    bind=True,
    max_retries=0,
)
def create_vm_task(self: Any, operation_id: int) -> dict[str, Any]:
    """Execute a VM creation from a pending operation record.

    Flow:
      1. Load the operation — abort if missing or already processed
      2. Transition to RUNNING (commit)
      3. Call VMService.create_vm (synchronous — calls Phase 1 + inserts DB)
      4. On success: SUCCEEDED with the VM data in `result`
      5. On failure: FAILED with the error message

    The task can be called synchronously for tests (in `test` environment
    the route calls it directly instead of via `.delay()`).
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

        op.start()
        op_repo.update(op)

        # The request payload is stored in `result` at enqueue time.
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
            op.fail(str(exc))
            op_repo.update(op)
            log.exception("create_vm_task upstream failure for op %s", operation_id)
            return {"operation_id": operation_id, "status": "failed", "error": str(exc)}
        except Exception as exc:
            op.fail(f"unexpected error: {exc}")
            op_repo.update(op)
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
        op_repo.update(op)
        log.info("create_vm_task succeeded: op=%s vm=%s", operation_id, vm.id)
        return {"operation_id": operation_id, "status": "succeeded", "vm": vm_data}
    finally:
        db.close()
