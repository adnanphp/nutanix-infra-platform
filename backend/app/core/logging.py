"""Structured JSON logging with OpenTelemetry trace correlation.

Every log record is enriched with trace context from the current span:
- trace_id   — 32-char hex (or "no-trace" if no active span)
- span_id    — 16-char hex (or "no-span")
- trace_flags — W3C trace flags string

This makes logs grep-able by trace_id — a single request's API,
worker, and DB log lines all share the same trace_id.
"""

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from opentelemetry import trace


class JsonFormatter(logging.Formatter):
    """JSON formatter that injects OTel trace context into each record."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Extract trace context from the current span (OTel spec pattern)
        span = trace.get_current_span()
        ctx = span.get_span_context()
        if ctx and ctx.is_valid:
            payload["trace_id"] = format(ctx.trace_id, "032x")
            payload["span_id"] = format(ctx.span_id, "016x")
            payload["trace_flags"] = format(ctx.trace_flags, "02x")
        else:
            payload["trace_id"] = "no-trace"
            payload["span_id"] = "no-span"

        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        for key in ("request_id", "user_id"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    root.setLevel(level)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
