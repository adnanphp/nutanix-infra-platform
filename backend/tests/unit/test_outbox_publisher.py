"""Unit tests for the outbox publisher task."""

from unittest.mock import MagicMock, patch

from app.domain.outbox import EventType, OutboxEvent
from app.worker.tasks import publish_outbox_events


class _FakeOutboxRepo:
    def __init__(self):
        self._events = []
        self._next = 1
        self.published_ids = []
        self.failed_events = []

    def add(self, event):
        event.id = self._next
        self._next += 1
        self._events.append(event)
        return event

    def list_unpublished(self, limit=100):
        return [e for e in self._events if e.published_at is None][:limit]

    def mark_published(self, event_id):
        for e in self._events:
            if e.id == event_id:
                e.published_at = "marked"
                self.published_ids.append(event_id)
                return
        raise ValueError(f"event {event_id} not found")

    def record_attempt(self, event_id, error):
        for e in self._events:
            if e.id == event_id:
                e.attempts += 1
                e.last_error = error
                self.failed_events.append(event_id)
                return
        raise ValueError(f"event {event_id} not found")


def _seed_event(repo, event_type=EventType.VM_CREATED) -> OutboxEvent:
    event = OutboxEvent(
        event_type=event_type,
        payload={"vm_id": 1, "name": "test-vm", "organization_id": 1, "operation_id": 1},
    )
    return repo.add(event)


def test_publishes_unpublished_events():
    """Events are published and marked published."""
    repo = _FakeOutboxRepo()
    _seed_event(repo, EventType.VM_CREATED)
    _seed_event(repo, EventType.VM_POWERED_ON)

    mock_publisher = MagicMock()
    mock_conn = MagicMock()
    mock_conn.__enter__ = MagicMock(return_value=mock_conn)
    mock_conn.__exit__ = MagicMock(return_value=False)
    mock_conn.channel = MagicMock()
    mock_conn.channel.__enter__ = MagicMock(return_value=MagicMock())
    mock_conn.channel.__exit__ = MagicMock(return_value=False)
    mock_conn.Publisher = MagicMock(return_value=mock_publisher)

    with (
        patch(
            "app.worker.tasks.SqlOperationRepository",
            create=True,
        ),
        patch(
            "app.infrastructure.db.outbox_repository.SqlOutboxRepository",
            return_value=repo,
        ),
        patch(
            "app.worker.tasks.celery_app.connection_for_write",
            return_value=mock_conn,
        ),
        patch("app.worker.tasks._get_redis") as mock_redis,
    ):
        result = publish_outbox_events()

    assert result["published"] == 2
    assert result["failed"] == 0
    assert len(repo.published_ids) == 2
    assert mock_publisher.publish.call_count == 2
    # Redis snapshot + publish called for each event
    assert mock_redis.return_value.setex.call_count == 2
    assert mock_redis.return_value.publish.call_count == 2


def test_empty_outbox_returns_zero():
    """No events → no publish calls."""
    repo = _FakeOutboxRepo()

    with (
        patch(
            "app.infrastructure.db.outbox_repository.SqlOutboxRepository",
            return_value=repo,
        ),
    ):
        result = publish_outbox_events()

    assert result == {"published": 0, "failed": 0}


def test_publish_failure_records_attempt():
    """Publish failure increments attempts, leaves event unpublished."""
    repo = _FakeOutboxRepo()
    event = _seed_event(repo)

    mock_publisher = MagicMock()
    mock_publisher.publish.side_effect = RuntimeError("broker down")

    mock_conn = MagicMock()
    mock_conn.__enter__ = MagicMock(return_value=mock_conn)
    mock_conn.__exit__ = MagicMock(return_value=False)
    mock_conn.channel = MagicMock()
    mock_conn.channel.__enter__ = MagicMock(return_value=MagicMock())
    mock_conn.channel.__exit__ = MagicMock(return_value=False)
    mock_conn.Publisher = MagicMock(return_value=mock_publisher)

    with (
        patch(
            "app.infrastructure.db.outbox_repository.SqlOutboxRepository",
            return_value=repo,
        ),
        patch(
            "app.worker.tasks.celery_app.connection_for_write",
            return_value=mock_conn,
        ),
        patch("app.worker.tasks._get_redis"),
    ):
        result = publish_outbox_events()

    assert result["published"] == 0
    assert result["failed"] == 1
    assert event.published_at is None  # still unpublished
    assert event.attempts == 1
    assert "broker down" in (event.last_error or "")
