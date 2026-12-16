"""Events endpoint — query the durable outbox event log."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.v1.auth_deps import get_current_user
from app.api.v1.deps import get_db_session
from app.api.v1.schemas.error import ErrorEnvelope
from app.domain.user import User
from app.infrastructure.db.outbox_repository import SqlOutboxRepository

router = APIRouter(prefix="/events", tags=["events"])


class EventOut:
    pass  # placeholder for response — see below


@router.get(
    "",
    summary="List outbox events",
    description=(
        "Query the durable event log. Each event records a VM state change. "
        "Events are org-scoped — only events for the caller's organization "
        "are returned."
    ),
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
    },
)
def list_events(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    event_type: str | None = Query(None, min_length=1, max_length=64),
    db: Session = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    repo = SqlOutboxRepository(db)
    events = repo.list_all(limit=limit, offset=offset, event_type=event_type)

    # Filter to caller's org (tenant isolation)
    org_events = [e for e in events if e.payload.get("organization_id") == user.organization_id]

    return {
        "data": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "payload": e.payload,
                "created_at": e.created_at.isoformat(),
                "published_at": e.published_at.isoformat() if e.published_at else None,
                "attempts": e.attempts,
            }
            for e in org_events
        ],
        "total": len(org_events),
        "limit": limit,
        "offset": offset,
    }
