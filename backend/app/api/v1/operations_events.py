"""SSE endpoint for real-time operation progress.

Polls the operations table every POLL_INTERVAL seconds and streams
status changes to the client. Closes when the operation reaches a
terminal state (succeeded/failed) or when the client disconnects.

Phase 8.6b will swap the polling for Redis pub/sub — same API contract.
"""

import asyncio
import json
import logging
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.v1.auth_deps import get_current_user
from app.api.v1.deps import get_db_session
from app.api.v1.schemas.error import ErrorEnvelope
from app.domain.operation import Operation, OperationStatus
from app.domain.user import User
from app.infrastructure.db.repositories import SqlOperationRepository
from app.infrastructure.db.repositories_auth import SqlUserRepository

log = logging.getLogger(__name__)

router = APIRouter(prefix="/operations", tags=["operations"])

# Polling interval — how often to check the operations table
POLL_INTERVAL_SECONDS = 1.0

# Heartbeat interval — send a comment line to keep proxies from closing
HEARTBEAT_INTERVAL_SECONDS = 15.0


async def _operation_event_stream(
    operation_id: int,
    db: Session,
    user: User,
    request: Request,
) -> AsyncGenerator[str, None]:
    """Yield SSE events for the operation until terminal state or disconnect."""
    op_repo = SqlOperationRepository(db)
    user_repo = SqlUserRepository(db)

    # Verify the operation exists and belongs to the caller's org
    op = op_repo.get_by_id(operation_id)
    if op is None:
        # Can't raise HTTPException inside a StreamingResponse generator —
        # the route already validated before returning the response.
        # This is a defensive check; the route should have caught it.
        yield _sse_error("not_found", f"Operation {operation_id} not found")
        return

    if op.user_id is not None:
        op_user = user_repo.get_by_id(op.user_id)
        if op_user is None or op_user.organization_id != user.organization_id:
            yield _sse_error("not_found", f"Operation {operation_id} not found")
            return

    last_status: str | None = None
    last_heartbeat = asyncio.get_event_loop().time()

    while True:
        # Check for client disconnect
        if await request.is_disconnected():
            log.info("SSE client disconnected for op %s", operation_id)
            return

        # Re-fetch the operation (fresh session state)
        db.expire_all()
        op = op_repo.get_by_id(operation_id)
        if op is None:
            yield _sse_error("not_found", f"Operation {operation_id} not found")
            return

        current_status = op.status.value

        # Send an event if the status changed
        if current_status != last_status:
            yield _sse_event(op)
            last_status = current_status

            # Terminal state — close the stream
            if op.status in (OperationStatus.SUCCEEDED, OperationStatus.FAILED):
                log.info(
                    "SSE stream closing for op %s: terminal status %s",
                    operation_id,
                    current_status,
                )
                return

        # Heartbeat if no event sent recently
        now = asyncio.get_event_loop().time()
        if now - last_heartbeat >= HEARTBEAT_INTERVAL_SECONDS:
            yield ": keepalive\n\n"
            last_heartbeat = now

        await asyncio.sleep(POLL_INTERVAL_SECONDS)


def _sse_event(op: Operation) -> str:
    """Format an Operation as an SSE data event."""
    payload = {
        "operation_id": op.id,
        "action": op.action,
        "status": op.status.value,
        "vm_ext_id": op.vm_ext_id,
        "user_id": op.user_id,
        "message": op.message,
        "result": op.result,
        "started_at": op.started_at.isoformat(),
        "finished_at": op.finished_at.isoformat() if op.finished_at else None,
    }
    return f"data: {json.dumps(payload)}\n\n"


def _sse_error(code: str, message: str) -> str:
    """Format an error as an SSE data event."""
    payload = {"error": {"code": code, "message": message}}
    return f"data: {json.dumps(payload)}\n\n"


@router.get(
    "/{operation_id}/events",
    summary="Stream operation progress (SSE)",
    description=(
        "Opens a Server-Sent Events stream for the operation. Sends a "
        "data event on every status change, and a keepalive comment every "
        "15s. Closes when the operation reaches succeeded/failed."
    ),
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
        404: {"model": ErrorEnvelope, "description": "Operation not found"},
    },
)
async def stream_operation_events(
    operation_id: int,
    request: Request,
    db: Session = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    # Validate before opening the stream — 404 as a normal HTTP response
    op = SqlOperationRepository(db).get_by_id(operation_id)
    if op is None:
        raise HTTPException(status_code=404, detail=f"Operation {operation_id} not found")

    if op.user_id is not None:
        op_user = SqlUserRepository(db).get_by_id(op.user_id)
        if op_user is None or op_user.organization_id != user.organization_id:
            raise HTTPException(status_code=404, detail=f"Operation {operation_id} not found")

    return StreamingResponse(
        _operation_event_stream(operation_id, db, user, request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable nginx buffering
            "Connection": "keep-alive",
        },
    )
