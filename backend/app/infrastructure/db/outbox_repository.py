"""SQLAlchemy implementation of the OutboxRepository port."""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.outbox import OutboxEvent
from app.infrastructure.db.models import OutboxEventModel


def _to_domain(row: OutboxEventModel) -> OutboxEvent:
    return OutboxEvent(
        id=row.id,
        event_type=row.event_type,
        payload=row.payload,
        created_at=row.created_at,
        published_at=row.published_at,
        attempts=row.attempts,
        last_error=row.last_error,
    )


class SqlOutboxRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, event: OutboxEvent) -> OutboxEvent:
        """Insert + commit (backward-compatible standalone use)."""
        row = OutboxEventModel(
            event_type=event.event_type,
            payload=event.payload,
            created_at=event.created_at,
            published_at=event.published_at,
            attempts=event.attempts,
            last_error=event.last_error,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _to_domain(row)

    def add_no_commit(self, event: OutboxEvent) -> OutboxEvent:
        """Insert + flush only. Caller must commit via UnitOfWork."""
        row = OutboxEventModel(
            event_type=event.event_type,
            payload=event.payload,
            created_at=event.created_at,
            published_at=event.published_at,
            attempts=event.attempts,
            last_error=event.last_error,
        )
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return _to_domain(row)

    def list_unpublished(self, limit: int = 100) -> list[OutboxEvent]:
        rows = (
            self._session.execute(
                select(OutboxEventModel)
                .where(OutboxEventModel.published_at.is_(None))
                .order_by(OutboxEventModel.id.asc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
        return [_to_domain(r) for r in rows]

    def mark_published(self, event_id: int) -> None:
        row = self._session.get(OutboxEventModel, event_id)
        if row is None:
            raise ValueError(f"outbox event {event_id} not found")
        row.published_at = datetime.now(UTC)
        self._session.commit()

    def record_attempt(self, event_id: int, error: str) -> None:
        """Increment attempts and store last_error for a failed publish."""
        row = self._session.get(OutboxEventModel, event_id)
        if row is None:
            raise ValueError(f"outbox event {event_id} not found")
        row.attempts += 1
        row.last_error = error[:500]
        self._session.commit()

    def list_all(
        self, limit: int = 100, offset: int = 0, event_type: str | None = None
    ) -> list[OutboxEvent]:
        stmt = select(OutboxEventModel)
        if event_type:
            stmt = stmt.where(OutboxEventModel.event_type == event_type)
        stmt = stmt.order_by(OutboxEventModel.id.desc()).limit(limit).offset(offset)
        rows = self._session.execute(stmt).scalars().all()
        return [_to_domain(r) for r in rows]

    def count(self, event_type: str | None = None) -> int:
        stmt = select(func.count()).select_from(OutboxEventModel)
        if event_type:
            stmt = stmt.where(OutboxEventModel.event_type == event_type)
        return self._session.execute(stmt).scalar_one()
