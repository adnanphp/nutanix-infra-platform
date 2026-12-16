"""Saga pattern tests — happy path + per-step failure compensation."""

from unittest.mock import MagicMock

from app.application.saga_orchestrator import SagaOrchestrator
from app.domain.saga import Saga, SagaStatus, SagaStep, StepStatus


def _ok(value: dict) -> callable:
    return lambda ctx: value


def _fail(message: str) -> callable:
    def _handler(ctx):
        raise RuntimeError(message)

    return _handler


def _make_saga() -> Saga:
    return Saga(
        saga_type="test",
        organization_id=1,
        steps=[
            SagaStep(name="a", forward="a", compensate="comp_a"),
            SagaStep(name="b", forward="b", compensate="comp_b"),
            SagaStep(name="c", forward="c", compensate="comp_c"),
        ],
    )


def test_happy_path_completes_all_steps():
    handlers = {"a": lambda ctx: {"ra": 1}, "b": lambda ctx: {"rb": 2}, "c": lambda ctx: {"rc": 3}}
    comps = {"comp_a": MagicMock(), "comp_b": MagicMock(), "comp_c": MagicMock()}
    orch = SagaOrchestrator(handlers, comps)

    saga = _make_saga()
    result = orch.run(saga)

    assert result.status == SagaStatus.COMPLETED
    assert all(s.status == StepStatus.COMPLETED for s in result.steps)
    assert comps["comp_a"].call_count == 0  # no compensation on happy path


def test_failure_at_step_b_compensates_a():
    handlers = {
        "a": lambda ctx: {"ra": 1},
        "b": lambda ctx: (_ for _ in ()).throw(RuntimeError("b failed")),
        "c": lambda ctx: {},
    }
    comps = {"comp_a": MagicMock(), "comp_b": MagicMock(), "comp_c": MagicMock()}
    orch = SagaOrchestrator(handlers, comps)

    result = orch.run(_make_saga())

    assert result.status == SagaStatus.COMPENSATED
    assert result.steps[0].status == StepStatus.COMPENSATED
    assert result.steps[1].status == StepStatus.FAILED
    assert comps["comp_a"].call_count == 1  # a was compensated
    assert comps["comp_b"].call_count == 0  # b never completed
    assert comps["comp_c"].call_count == 0


def test_failure_at_step_c_compensates_b_and_a():
    handlers = {
        "a": lambda ctx: {"ra": 1},
        "b": lambda ctx: {"rb": 2},
        "c": lambda ctx: (_ for _ in ()).throw(RuntimeError("c failed")),
    }
    comps = {"comp_a": MagicMock(), "comp_b": MagicMock(), "comp_c": MagicMock()}
    orch = SagaOrchestrator(handlers, comps)

    result = orch.run(_make_saga())

    assert result.status == SagaStatus.COMPENSATED
    assert result.steps[0].status == StepStatus.COMPENSATED
    assert result.steps[1].status == StepStatus.COMPENSATED
    assert result.steps[2].status == StepStatus.FAILED
    assert comps["comp_a"].call_count == 1
    assert comps["comp_b"].call_count == 1
    assert comps["comp_c"].call_count == 0  # c never completed


def test_compensation_failure_marks_saga_failed():
    handlers = {
        "a": lambda ctx: {"ra": 1},
        "b": lambda ctx: (_ for _ in ()).throw(RuntimeError("b failed")),
        "c": lambda ctx: {},
    }
    comps = {
        "comp_a": MagicMock(side_effect=RuntimeError("comp a failed")),
        "comp_b": MagicMock(),
        "comp_c": MagicMock(),
    }
    orch = SagaOrchestrator(handlers, comps)

    result = orch.run(_make_saga())

    assert result.status == SagaStatus.FAILED
    assert result.steps[0].status == StepStatus.COMPENSATION_FAILED
