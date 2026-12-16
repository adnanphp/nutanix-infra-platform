"""Saga domain entities — multi-step operations with compensation.

Orchestration-based saga: a central orchestrator runs steps in order,
and on failure runs compensations in reverse order.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class SagaStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"
    FAILED = "failed"


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATED = "compensated"
    COMPENSATION_FAILED = "compensation_failed"


@dataclass
class SagaStep:
    """One step in a saga — forward action + compensation."""

    name: str
    forward: str  # action name (e.g. "create_vm")
    compensate: str | None = None  # compensation action (None = last step, no undo)
    status: StepStatus = StepStatus.PENDING
    output: dict[str, Any] | None = None
    error: str | None = None


@dataclass
class Saga:
    """A multi-step operation with compensation."""

    saga_type: str
    organization_id: int
    user_id: int | None = None
    status: SagaStatus = SagaStatus.PENDING
    steps: list[SagaStep] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    id: int | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None
    error: str | None = None

    @property
    def completed_steps(self) -> list[SagaStep]:
        return [s for s in self.steps if s.status == StepStatus.COMPLETED]

    @property
    def failed_step(self) -> SagaStep | None:
        return next((s for s in self.steps if s.status == StepStatus.FAILED), None)
