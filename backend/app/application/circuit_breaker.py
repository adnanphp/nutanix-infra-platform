"""Circuit breaker for downstream dependencies.

CLOSED → OPEN after N consecutive failures.
OPEN → HALF-OPEN after cooldown.
HALF-OPEN → CLOSED on success, OPEN on failure.

Fail-fast: when OPEN, calls raise CircuitOpenError immediately —
no network call, no timeout wait.

State changes update the backend_circuit_breaker_state Prometheus
gauge (0=closed, 1=half_open, 2=open) for observability.
"""

import contextlib
import logging
import time
from collections.abc import Callable
from enum import StrEnum
from typing import Any, TypeVar

from app.core.metrics import CIRCUIT_BREAKER_STATE

log = logging.getLogger(__name__)

T = TypeVar("T")


class CircuitState(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(Exception):
    """Raised when the circuit is OPEN — fail fast."""

    def __init__(self, service: str, retry_after: float) -> None:
        self.service = service
        self.retry_after = retry_after
        super().__init__(f"Circuit breaker OPEN for {service} — retry after {retry_after:.1f}s")


_STATE_VALUE = {
    CircuitState.CLOSED: 0,
    CircuitState.HALF_OPEN: 1,
    CircuitState.OPEN: 2,
}


def _update_state_metric(service: str, state: CircuitState) -> None:
    """Update the circuit breaker state gauge (best-effort)."""
    with contextlib.suppress(Exception):
        CIRCUIT_BREAKER_STATE.labels(service=service).set(_STATE_VALUE[state])


class CircuitBreaker:
    """Stateful circuit breaker for a single downstream service.

    Not thread-safe for concurrent mutations — use one breaker per process
    (the AHV client is per-request, but the breaker is module-level).
    """

    def __init__(
        self,
        service: str,
        failure_threshold: int = 5,
        cooldown_seconds: float = 30.0,
        half_open_max_calls: int = 1,
    ) -> None:
        self.service = service
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self.half_open_max_calls = half_open_max_calls

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._opened_at: float | None = None
        self._half_open_calls = 0

    @property
    def state(self) -> CircuitState:
        self._maybe_transition_to_half_open()
        return self._state

    def _maybe_transition_to_half_open(self) -> None:
        if self._state == CircuitState.OPEN and self._opened_at is not None:
            elapsed = time.monotonic() - self._opened_at
            if elapsed >= self.cooldown_seconds:
                self._state = CircuitState.HALF_OPEN
                self._half_open_calls = 0
                _update_state_metric(self.service, self._state)
                log.info("circuit %s: OPEN → HALF_OPEN (cooldown elapsed)", self.service)

    def call(self, fn: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Execute fn through the breaker. Raises CircuitOpenError if OPEN."""
        self._maybe_transition_to_half_open()

        if self._state == CircuitState.OPEN:
            remaining = self.cooldown_seconds - (time.monotonic() - (self._opened_at or 0))
            raise CircuitOpenError(self.service, max(0.0, remaining))

        if self._state == CircuitState.HALF_OPEN:
            if self._half_open_calls >= self.half_open_max_calls:
                raise CircuitOpenError(self.service, self.cooldown_seconds)
            self._half_open_calls += 1

        try:
            result = fn(*args, **kwargs)
        except Exception as exc:
            self._on_failure(exc)
            raise

        self._on_success()
        return result

    def _on_success(self) -> None:
        if self._state == CircuitState.HALF_OPEN:
            log.info("circuit %s: HALF_OPEN → CLOSED (probe succeeded)", self.service)
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._opened_at = None
        self._half_open_calls = 0
        _update_state_metric(self.service, self._state)

    def _on_failure(self, exc: Exception) -> None:
        self._failure_count += 1
        if self._state == CircuitState.HALF_OPEN:
            log.warning(
                "circuit %s: HALF_OPEN → OPEN (probe failed: %s)",
                self.service,
                exc,
            )
            self._state = CircuitState.OPEN
            self._opened_at = time.monotonic()
            _update_state_metric(self.service, self._state)
            return

        if self._failure_count >= self.failure_threshold:
            if self._state != CircuitState.OPEN:
                log.warning(
                    "circuit %s: CLOSED → OPEN (%d failures)",
                    self.service,
                    self._failure_count,
                )
            self._state = CircuitState.OPEN
            self._opened_at = time.monotonic()
            _update_state_metric(self.service, self._state)
