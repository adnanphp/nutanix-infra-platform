"""Unit tests for the circuit breaker."""

import pytest
from app.application.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
    CircuitState,
)


def test_closed_circuit_allows_calls():
    cb = CircuitBreaker("test", failure_threshold=3)
    result = cb.call(lambda: "ok")
    assert result == "ok"
    assert cb.state == CircuitState.CLOSED


def test_opens_after_threshold_failures():
    cb = CircuitBreaker("test", failure_threshold=3)

    def fail():
        raise RuntimeError("boom")

    for _ in range(3):
        with pytest.raises(RuntimeError):
            cb.call(fail)

    assert cb.state == CircuitState.OPEN
    # Next call fails fast without invoking fn
    called = {"n": 0}

    def should_not_run():
        called["n"] += 1
        return "nope"

    with pytest.raises(CircuitOpenError):
        cb.call(should_not_run)
    assert called["n"] == 0


def test_half_open_after_cooldown():
    cb = CircuitBreaker("test", failure_threshold=2, cooldown_seconds=0.05)

    def fail():
        raise RuntimeError("boom")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            cb.call(fail)
    assert cb.state == CircuitState.OPEN

    import time

    time.sleep(0.06)
    assert cb.state == CircuitState.HALF_OPEN


def test_half_open_success_closes_circuit():
    cb = CircuitBreaker("test", failure_threshold=2, cooldown_seconds=0.05)

    def fail():
        raise RuntimeError("boom")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            cb.call(fail)

    import time

    time.sleep(0.06)

    result = cb.call(lambda: "recovered")
    assert result == "recovered"
    assert cb.state == CircuitState.CLOSED


def test_half_open_failure_reopens():
    cb = CircuitBreaker("test", failure_threshold=2, cooldown_seconds=0.05)

    def fail():
        raise RuntimeError("boom")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            cb.call(fail)

    import time

    time.sleep(0.06)

    with pytest.raises(RuntimeError):
        cb.call(fail)
    assert cb.state == CircuitState.OPEN
