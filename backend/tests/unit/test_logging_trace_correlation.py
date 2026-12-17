"""Verify that log records include trace context from the current span."""

import json
import logging

import pytest
from app.core.logging import JsonFormatter
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider


def _format_record(record: logging.LogRecord) -> dict:
    """Format a log record through JsonFormatter and parse the JSON."""
    formatter = JsonFormatter()
    return json.loads(formatter.format(record))


@pytest.fixture
def tracer_provider():
    """Set up a TracerProvider for the test."""
    provider = TracerProvider()
    trace.set_tracer_provider(provider)
    yield provider
    trace.set_tracer_provider(None)


def test_log_without_active_span_has_no_trace():
    """Log outside a span → trace_id='no-trace'."""
    record = logging.LogRecord(
        name="test.logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg="hello",
        args=(),
        exc_info=None,
    )
    payload = _format_record(record)

    assert payload["message"] == "hello"
    assert payload["trace_id"] == "no-trace"
    assert payload["span_id"] == "no-span"


def test_log_inside_span_has_trace_id(tracer_provider):
    """Log inside a span → trace_id/span_id match the span context."""
    tracer = trace.get_tracer("test")
    with tracer.start_as_current_span("test-span") as span:
        span_ctx = span.get_span_context()

        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="in-span",
            args=(),
            exc_info=None,
        )
        payload = _format_record(record)

    assert payload["trace_id"] == format(span_ctx.trace_id, "032x")
    assert payload["span_id"] == format(span_ctx.span_id, "016x")
    assert payload["trace_id"] != "no-trace"


def test_nested_spans_share_trace_id(tracer_provider):
    """Parent and child spans → same trace_id, different span_id."""
    tracer = trace.get_tracer("test")
    with tracer.start_as_current_span("parent") as parent:
        parent_ctx = parent.get_span_context()
        with tracer.start_as_current_span("child") as child:
            child_ctx = child.get_span_context()
            record = logging.LogRecord(
                name="test.logger",
                level=logging.INFO,
                pathname="test.py",
                lineno=1,
                msg="child-log",
                args=(),
                exc_info=None,
            )
            payload = _format_record(record)

    # Same trace
    assert payload["trace_id"] == format(parent_ctx.trace_id, "032x")
    assert payload["trace_id"] == format(child_ctx.trace_id, "032x")
    # Different span
    assert payload["span_id"] == format(child_ctx.span_id, "016x")
    assert payload["span_id"] != format(parent_ctx.span_id, "016x")
