"""Unit tests for dead-letter queue publication.

Verifies that on_failure publishes a structured payload to the
dead_letter queue — for operator inspection after max retries.
"""

from unittest.mock import patch

import pytest
from app.domain.operation import Operation, OperationAction, OperationStatus
from app.worker.tasks import CreateVMTask


class _FakeOpRepo:
    def __init__(self) -> None:
        self._ops: list = []
        self._next = 1

    def add(self, op):
        op.id = self._next
        self._next += 1
        self._ops.append(op)
        return op

    def get_by_id(self, op_id: int):
        for op in self._ops:
            if op.id == op_id:
                return op
        return None

    def update(self, op):
        for i, existing in enumerate(self._ops):
            if existing.id == op.id:
                self._ops[i] = op
                return op
        raise ValueError(f"operation {op.id} not found")


@pytest.fixture
def op_repo():
    return _FakeOpRepo()


def _seed_running_op(op_repo) -> Operation:
    op = Operation(
        vm_ext_id="",
        action=OperationAction.CREATE.value,
        user_id=1,
        status=OperationStatus.RUNNING,
    )
    return op_repo.add(op)


def test_on_failure_publishes_to_dead_letter_queue(op_repo):
    """on_failure publishes a dead_letter message via celery_app.send_task."""
    op = _seed_running_op(op_repo)
    task = CreateVMTask()
    task.max_retries = 3  # type: ignore[attr-defined]

    with (
        patch("app.worker.tasks.SqlOperationRepository", return_value=op_repo),
        patch("app.worker.tasks.celery_app.send_task") as mock_send_task,
    ):
        task.on_failure(
            exc=RuntimeError("some permanent error"),
            task_id="task-123",
            args=(op.id,),
            kwargs={},
            einfo=None,
        )

    # send_task was called with dead_letter routing
    mock_send_task.assert_called_once()
    args, kwargs = mock_send_task.call_args
    assert args[0] == "worker.dead_letter"
    assert kwargs.get("queue") == "dead_letter"
    assert kwargs.get("routing_key") == "dead_letter"

    # Payload is in kwargs['args'] (a list of args to the dead_letter task)
    payload = kwargs["args"][0]
    assert payload["task"] == "worker.create_vm"
    assert payload["operation_id"] == op.id
    assert payload["task_id"] == "task-123"
    assert payload["error_type"] == "RuntimeError"
    assert "some permanent error" in payload["error"]
    assert "failed_at" in payload


def test_on_failure_transitions_op_to_failed(op_repo):
    """on_failure also transitions the operation to FAILED (existing behavior)."""
    op = _seed_running_op(op_repo)
    task = CreateVMTask()
    task.max_retries = 3  # type: ignore[attr-defined]

    with (
        patch("app.worker.tasks.SqlOperationRepository", return_value=op_repo),
        patch("app.worker.tasks.celery_app.send_task"),
    ):
        task.on_failure(
            exc=RuntimeError("boom"),
            task_id="task-456",
            args=(op.id,),
            kwargs={},
            einfo=None,
        )

    # Operation is now FAILED
    final_op = op_repo.get_by_id(op.id)
    assert final_op is not None
    assert final_op.status == OperationStatus.FAILED
    assert "max retries" in final_op.message.lower()


def test_on_failure_handles_no_operation_id():
    """If args/kwargs don't have operation_id, on_failure logs and returns."""
    task = CreateVMTask()
    task.max_retries = 3  # type: ignore[attr-defined]

    with patch("app.worker.tasks.celery_app.send_task") as mock_send_task:
        # No args, no kwargs → no operation_id
        task.on_failure(
            exc=RuntimeError("no id"),
            task_id="task-789",
            args=(),
            kwargs={},
            einfo=None,
        )

    # send_task was NOT called (no payload)
    assert mock_send_task.call_count == 0
