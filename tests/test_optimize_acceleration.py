"""Pruebas unitarias para el algoritmo DP de aceleración bajo presupuesto."""

import random

import pytest

from ruta_optima.application.optimize_acceleration import OptimizeAcceleration
from ruta_optima.domain.accelerated_stage import AcceleratedStage
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.stage import Stage


def _knapsack_bruteforce_max_reduction(stages: list[Stage], budget: int) -> int:
    best = 0
    n = len(stages)
    for mask in range(1 << n):
        cost = 0
        reduction = 0
        for idx in range(n):
            if mask & (1 << idx):
                cost += stages[idx].cost
                reduction += stages[idx].reduction
        if cost <= budget and reduction > best:
            best = reduction
    return best


def test_empty_stages_returns_zero_result_without_error() -> None:
    result = OptimizeAcceleration().execute([], 10)

    assert result.base_duration == 0
    assert result.total_duration == 0
    assert result.total_cost == 0
    assert result.total_reduction == 0
    assert result.accelerated_stages == ()
    assert result.accelerated_stage_details == ()
    assert result.dp_trace == ()
    assert result.dp_last_row == (0,) * 11


def test_zero_budget_handles_zero_cost_stages_correctly() -> None:
    stages = [
        Stage("E01", duration=10, cost=3, reduction=5),
        Stage("E02", duration=8, cost=0, reduction=4),
        Stage("E03", duration=6, cost=0, reduction=0),
    ]
    result = OptimizeAcceleration().execute(stages, 0)

    assert result.base_duration == 24
    assert result.total_reduction == 4
    assert result.total_duration == 20
    assert result.total_cost == 0
    assert result.accelerated_stages == ("E02",)
    assert result.dp_last_row == (4,)


@pytest.mark.parametrize("bad_budget", [-1, True, False])
def test_invalid_budget_raises_value_error(bad_budget: object) -> None:
    with pytest.raises(ValueError, match="budget"):
        OptimizeAcceleration().execute([], bad_budget)  # type: ignore[arg-type]


def test_no_stage_fits_or_all_stages_fit() -> None:
    stages = [
        Stage("E01", duration=10, cost=5, reduction=3),
        Stage("E02", duration=12, cost=6, reduction=4),
        Stage("E03", duration=8, cost=2, reduction=0),
    ]

    tight = OptimizeAcceleration().execute(stages, 4)
    assert tight.total_reduction == 0
    assert tight.total_duration == 30
    assert tight.accelerated_stages == ()

    generous = OptimizeAcceleration().execute(stages, 20)
    assert generous.total_reduction == 7
    assert generous.total_cost == 11
    assert generous.total_duration == 23
    assert generous.accelerated_stages == ("E01", "E02")


def test_index_reconstruction_handles_duplicate_stage_names() -> None:
    stages = [
        Stage("DUP", duration=10, cost=4, reduction=3),
        Stage("DUP", duration=10, cost=5, reduction=9),
    ]
    result = OptimizeAcceleration().execute(stages, 5)

    assert result.total_reduction == 9
    assert result.total_cost == 5
    assert result.total_duration == 11
    assert result.accelerated_stages == ("DUP",)
    assert result.accelerated_stage_details == (AcceleratedStage("DUP", 5, 9),)


def test_optional_trace_behavior() -> None:
    stages = [
        Stage("E01", duration=10, cost=3, reduction=4),
        Stage("E02", duration=12, cost=4, reduction=5),
    ]
    without_trace = OptimizeAcceleration().execute(stages, 5, record_trace=False)
    with_trace = OptimizeAcceleration().execute(stages, 5, record_trace=True)

    assert without_trace.dp_trace == ()
    assert len(with_trace.dp_trace) == len(stages) * (5 + 1)
    assert without_trace.dp_last_row == with_trace.dp_last_row == (0, 0, 0, 4, 5, 5)


def test_dp_matches_bruteforce_oracle_across_random_instances() -> None:
    rng = random.Random(2026)
    solver = OptimizeAcceleration()

    for instance_idx in range(15):
        n = rng.randint(1, 9)
        stages = []
        for idx in range(n):
            duration = rng.randint(5, 30)
            reduction = rng.randint(0, duration)
            cost = rng.randint(0, 15)
            stages.append(Stage(f"S{instance_idx}_{idx}", duration, cost, reduction))

        max_budget = rng.randint(5, 35)
        result = solver.execute(stages, max_budget)

        expected_row = tuple(
            _knapsack_bruteforce_max_reduction(stages, b)
            for b in range(max_budget + 1)
        )
        assert result.dp_last_row == expected_row
        assert result.total_reduction == expected_row[max_budget]
        assert result.total_cost <= max_budget
        assert sum(d.cost for d in result.accelerated_stage_details) == result.total_cost
        assert sum(d.reduction for d in result.accelerated_stage_details) == result.total_reduction
        assert result.total_duration == result.base_duration - result.total_reduction


def test_official_g3_scenario_regression(official_scenario: AccelerationScenario) -> None:
    result = OptimizeAcceleration().execute(
        official_scenario.stages,
        official_scenario.budget,
        record_trace=True,
    )

    assert result.base_duration == 501
    assert result.total_duration == 446
    assert result.total_cost == 72
    assert result.total_reduction == 55
    assert result.accelerated_stages == ("E02", "E03", "E04", "E06", "E08", "E12")
    assert len(result.dp_trace) == 20 * 73
    assert len(result.dp_last_row) == 73
    assert result.dp_last_row[72] == 55
    assert all(
        result.dp_last_row[i] <= result.dp_last_row[i + 1]
        for i in range(len(result.dp_last_row) - 1)
    )
