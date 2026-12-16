"""Shared fake UnitOfWork for tests."""

from typing import Any


class FakeUnitOfWork:
    """Test double for UnitOfWork — wraps fake repos."""

    def __init__(self, vm_repo: Any, op_repo: Any, outbox_repo: Any) -> None:
        self.vms = vm_repo
        self.operations = op_repo
        self.outbox = outbox_repo
        self.commits = 0
        self.rollbacks = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


class FakeOutboxRepository:
    """In-memory outbox repo for tests."""

    def __init__(self) -> None:
        self._events: list = []
        self._next = 1

    def add(self, event):
        event.id = self._next
        self._next += 1
        self._events.append(event)
        return event

    def add_no_commit(self, event):
        return self.add(event)

    def list_unpublished(self, limit: int = 100):
        return [e for e in self._events if e.published_at is None][:limit]

    def mark_published(self, event_id: int):
        for e in self._events:
            if e.id == event_id:
                e.published_at = "marked"
                return
        raise ValueError(f"event {event_id} not found")

    def list_all(self, limit: int = 100, offset: int = 0, event_type=None):
        events = self._events
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        return events[offset : offset + limit]

    def count(self, event_type=None) -> int:
        return len(self.list_all(limit=10**9, event_type=event_type))
