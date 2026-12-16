"""Outbox event domain entity. Pure Python — no I/O imports."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


class EventType:
    """Known event types (string constants — extensible)."""

    VM_CREATED = "vm.created"
    VM_POWERED_ON = "vm.powered_on"
    VM_POWERED_OFF = "vm.powered_off"
    VM_RESTARTED = "vm.restarted"
    VM_DELETED = "vm.deleted"


@dataclass
class OutboxEvent:
    """A durable event record. `published_at` is None until delivered."""

    event_type: str
    payload: dict[str, Any]
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    published_at: datetime | None = None
    attempts: int = 0
    last_error: str | None = None

    def __post_init__(self) -> None:
        if not self.event_type or len(self.event_type) > 64:
            raise ValueError("event_type must be 1-64 characters")
        if not isinstance(self.payload, dict):
            raise ValueError("payload must be a dict")

    @property
    def is_published(self) -> bool:
        return self.published_at is not None
