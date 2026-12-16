"""SagaOrchestrator — runs steps in order, compensates in reverse on failure.

Orchestration-based saga:
  1. Run steps sequentially
  2. On failure: run compensations in REVERSE order for completed steps
  3. Compensation is best-effort — if one fails, remaining still run
  4. Persist saga state after each transition
"""

import logging
from collections.abc import Callable
from typing import Any

from app.domain.saga import Saga, SagaStatus, StepStatus

log = logging.getLogger(__name__)


class SagaOrchestrator:
    """Runs a saga: forward steps, then reverse compensations on failure."""

    def __init__(
        self,
        step_handlers: dict[str, Callable[..., dict[str, Any]]],
        compensation_handlers: dict[str, Callable[..., None]],
        persist: Callable[[Saga], Saga] | None = None,
    ) -> None:
        self._steps = step_handlers
        self._compensations = compensation_handlers
        self._persist = persist or (lambda s: s)

    def run(self, saga: Saga) -> Saga:
        saga.status = SagaStatus.RUNNING
        self._persist(saga)

        for step in saga.steps:
            step.status = StepStatus.RUNNING
            self._persist(saga)

            try:
                handler = self._steps[step.forward]
                result = handler(saga.context)
                step.output = result or {}
                step.status = StepStatus.COMPLETED
                # Merge step output into saga context for subsequent steps
                if result:
                    saga.context.update(result)
                self._persist(saga)
            except Exception as exc:
                step.status = StepStatus.FAILED
                step.error = str(exc)
                saga.status = SagaStatus.COMPENSATING
                saga.error = str(exc)
                self._persist(saga)
                log.warning(
                    "saga %s: step %s failed: %s — compensating",
                    saga.id,
                    step.name,
                    exc,
                )
                self._compensate(saga)
                return saga

        saga.status = SagaStatus.COMPLETED
        self._persist(saga)
        return saga

    def _compensate(self, saga: Saga) -> None:
        """Run compensations for completed steps in REVERSE order."""
        any_failed = False
        for step in reversed(saga.completed_steps):
            if not step.compensate:
                continue
            handler = self._compensations.get(step.compensate)
            if handler is None:
                log.error(
                    "saga %s: no compensation handler for %s",
                    saga.id,
                    step.compensate,
                )
                any_failed = True
                continue
            try:
                # Compensation receives the step's output + saga context
                handler(saga.context, step.output or {})
                step.status = StepStatus.COMPENSATED
                self._persist(saga)
            except Exception as exc:
                step.status = StepStatus.COMPENSATION_FAILED
                step.error = str(exc)
                any_failed = True
                log.exception(
                    "saga %s: compensation %s failed: %s",
                    saga.id,
                    step.compensate,
                    exc,
                )
                self._persist(saga)

        saga.status = SagaStatus.FAILED if any_failed else SagaStatus.COMPENSATED
        self._persist(saga)
