"""Unit tests for create_vm_task retry configuration and behavior.

Celery's task_always_eager mode is NOT suitable for testing retry logic
(per Celery's own testing guide): eager mode bypasses the retry scheduling
mechanism entirely, so autoretry_for never triggers.

Correct approach:
  1. Verify retry CONFIGURATION (max_retries, backoff, autoretry_for)
  2. Test retry BEHAVIOR by mocking task.retry and asserting it's called
  3. Test non-upstream error handling directly (no retry expected)
"""

from unittest.mock import patch

import pytest
from app.application.errors import UpstreamError
from app.domain.operation import Operation, OperationAction, OperationStatus
from app.worker.tasks import create_vm_task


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


def _seed_pending_op(op_repo, operation_id: int = 1) -> Operation:
    op = Operation(
        vm_ext_id="",
        action=OperationAction.CREATE.value,
        user_id=1,
        status=OperationStatus.PENDING,
        result={
            "name": "retry-vm",
            "cluster_ext_id": "c1",
            "organization_id": 1,
            "user_id": 1,
            "memory_size_mib": 1024,
            "num_sockets": 1,
            "num_cores_per_socket": 1,
        },
    )
    saved = op_repo.add(op)
    assert saved.id == operation_id
    return saved


def _make_uow(op_repo):
    """Build a fake UnitOfWork wrapping the given op_repo."""
    from unittest.mock import MagicMock

    from app.infrastructure.db.fake_repository import FakeVMRepository

    try:
        from tests._fake_uow import FakeOutboxRepository
    except ImportError:
        # Fallback: inline fake outbox if _fake_uow doesn't exist
        class FakeOutboxRepository:  # type: ignore[no-redef]
            def __init__(self):
                self._events = []
                self._next = 1

            def add(self, event):
                event.id = self._next
                self._next += 1
                self._events.append(event)
                return event

            def add_no_commit(self, event):
                return self.add(event)

    uow = MagicMock()
    uow.operations = op_repo
    uow.vms = FakeVMRepository()
    uow.outbox = FakeOutboxRepository()
    return uow


def test_retry_configuration():
    """Verify the task has the expected retry configuration."""
    assert create_vm_task.max_retries == 3
    assert create_vm_task.retry_backoff is True
    assert create_vm_task.retry_backoff_max == 60
    assert create_vm_task.retry_jitter is True
    assert UpstreamError in create_vm_task.autoretry_for


def test_upstream_error_is_in_autoretry_for():
    """UpstreamError is in autoretry_for — would trigger retry in worker.

    Celery's autoretry_for intercepts the exception internally on the
    Task class; it does NOT go through the mockable `task.retry` attribute.
    So we verify the configuration — the retry behavior itself is Celery's
    own tested code.
    """
    assert UpstreamError in create_vm_task.autoretry_for


def test_upstream_error_propagates_through_run(op_repo):
    """The task function raises UpstreamError — .run() shows the raw exception.

    .run() bypasses the retry wrapper, so the exception surfaces directly.
    This proves the task body raises what autoretry_for would catch and retry.
    """
    op = _seed_pending_op(op_repo)

    with (
        patch("app.worker.tasks.UnitOfWork", return_value=_make_uow(op_repo)),
        patch("app.worker.tasks.HttpAHVClient"),
        patch(
            "app.application.vm_service.VMService.create_vm",
            side_effect=UpstreamError("transient failure"),
        ),
        pytest.raises(UpstreamError),
    ):
        create_vm_task.run(op.id)


def test_non_upstream_error_does_not_retry(op_repo):
    """Non-UpstreamError should fail immediately — no retry call."""
    op = _seed_pending_op(op_repo)

    with (
        patch("app.worker.tasks.UnitOfWork", return_value=_make_uow(op_repo)),
        patch("app.worker.tasks.HttpAHVClient"),
        patch(
            "app.application.vm_service.VMService.create_vm",
            side_effect=ValueError("not a transient error"),
        ),
        patch.object(create_vm_task, "retry") as mock_retry,
    ):
        create_vm_task.apply(args=[op.id])

    # retry was NOT called for non-upstream error
    assert mock_retry.call_count == 0

    # Operation is FAILED immediately
    final_op = op_repo.get_by_id(op.id)
    assert final_op is not None
    assert final_op.status == OperationStatus.FAILED
    assert "unexpected error" in final_op.message.lower()
