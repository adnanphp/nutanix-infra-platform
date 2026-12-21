"""SSE endpoint for real-time operation progress via Redis pub/sub.

Subscribes to the `operations.{id}` Redis channel. The outbox publisher
(Phase 8.5b) publishes to this channel on every state change.

Retained snapshot at `operations.last.{id}` (1h TTL) ensures late
subscribers get the terminal state immediately instead of hanging on
a dead channel [citation:1][citation:14].

Falls back to DB polling if Redis is unavailable — Redis is a
convenience, never a correctness dependency.
"""

import asyncio
import json
import logging
from collections.abc import AsyncGenerator

import redis.asyncio as aioredis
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

HEARTBEAT_SECONDS = 15.0
TERMINAL_STATUSES = {OperationStatus.SUCCEEDED.value, OperationStatus.FAILED.value}


def _redis_url() -> str:
    """Redis URL from CELERY_RESULT_BACKEND (same Redis as Celery)."""
    import os

    return os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")


async def _operation_event_stream(
    operation_id: int,
    db: Session,
    user: User,
    request: Request,
) -> AsyncGenerator[str, None]:
    """Yield SSE events from Redis pub/sub until terminal state or disconnect."""
    op_repo = SqlOperationRepository(db)
    user_repo = SqlUserRepository(db)

    # Verify existence + tenant isolation before subscribing
    op = op_repo.get_by_id(operation_id)
    if op is None:
        yield _sse_error("not_found", f"Operation {operation_id} not found")
        return

    if op.user_id is not None:
        op_user = user_repo.get_by_id(op.user_id)
        if op_user is None or op_user.organization_id != user.organization_id:
            yield _sse_error("not_found", f"Operation {operation_id} not found")
            return

    channel = f"operations.{operation_id}"
    snapshot_key = f"operations.last.{operation_id}"

    try:
        client = aioredis.from_url(_redis_url(), decode_responses=True)
        pubsub = client.pubsub()
        await pubsub.subscribe(channel)

        try:
            # Read retained snapshot FIRST (subscribe already active — at worst
            # duplicate an event, never lose one) [citation:1]
            snapshot = await client.get(snapshot_key)
            if snapshot:
                snapshot_text = snapshot.decode() if isinstance(snapshot, bytes) else snapshot
                yield f"data: {snapshot_text}\n\n"
                try:
                    snap_data = json.loads(snapshot)
                    if snap_data.get("status") in TERMINAL_STATUSES:
                        return  # terminal snapshot — close immediately
                except Exception:  # nosec B110 — SSE cleanup, must not mask stream error
                    pass

            # If no snapshot, check DB for terminal state (fallback)
            db.expire_all()
            op = op_repo.get_by_id(operation_id)
            if op and op.status.value in TERMINAL_STATUSES:
                yield _sse_event(op)
                return

            # Stream live events until terminal
            while True:
                if await request.is_disconnected():
                    log.info("SSE client disconnected for op %s", operation_id)
                    return

                msg = await pubsub.get_message(
                    ignore_subscribe_messages=True, timeout=HEARTBEAT_SECONDS
                )
                if msg is None:
                    yield ": keepalive\n\n"
                    continue

                data = msg.get("data")
                if not data:
                    continue

                yield f"data: {data}\n\n"

                try:
                    payload = json.loads(data)
                    if payload.get("status") in TERMINAL_STATUSES:
                        return
                except Exception:  # nosec B110 — SSE cleanup, must not mask stream error
                    pass
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()  # type: ignore[no-untyped-call]  # type: ignore[no-untyped-call]
            await client.aclose()
    except Exception as exc:
        # Redis unavailable — fall back to DB polling (8.6a behavior)
        log.warning("Redis SSE unavailable, falling back to DB polling: %s", exc)
        async for event in _db_polling_stream(operation_id, op_repo, request):
            yield event


async def _db_polling_stream(
    operation_id: int,
    op_repo: SqlOperationRepository,
    request: Request,
) -> AsyncGenerator[str, None]:
    """Fallback: poll DB every 1s when Redis is down."""
    last_status: str | None = None
    while True:
        if await request.is_disconnected():
            return
        op = op_repo.get_by_id(operation_id)
        if op is None:
            yield _sse_error("not_found", f"Operation {operation_id} not found")
            return
        if op.status.value != last_status:
            yield _sse_event(op)
            last_status = op.status.value
            if op.status.value in TERMINAL_STATUSES:
                return
        await asyncio.sleep(1.0)


def _sse_event(op: Operation) -> str:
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
    return f"data: {json.dumps({'error': {'code': code, 'message': message}})}\n\n"


@router.get(
    "/{operation_id}/events",
    summary="Stream operation progress (SSE via Redis pub/sub)",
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
    op = SqlOperationRepository(db).get_by_id(operation_id)
    if op is None:
        raise HTTPException(404, f"Operation {operation_id} not found")
    if op.user_id is not None:
        op_user = SqlUserRepository(db).get_by_id(op.user_id)
        if op_user is None or op_user.organization_id != user.organization_id:
            raise HTTPException(404, f"Operation {operation_id} not found")

    return StreamingResponse(
        _operation_event_stream(operation_id, db, user, request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
