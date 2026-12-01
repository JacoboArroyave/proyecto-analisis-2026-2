"""Pruebas unitarias de la Variante 2: Presupuesto conjunto (aceleración + auditoría)."""

import pytest

from auditoria import (
    WeightedAuditOption,
    WeightedBruteForceAuditSolver,
    WeightedGreedyAuditSolver,
)
from ruta_optima import (
    AccelerationResult,
    AccelerationScenario,
    OptimizeAcceleration,
    OptimizeJointBudget,
    RiskCategory,
    Stage,
)


class _CountingAccelerationSolver:
    """Espía que delega en OptimizeAcceleration y cuenta cuántas veces corre DP."""

    def __init__(self) -> None:
        self._inner = OptimizeAcceleration()
        self.calls: list[int] = []

    def execute(
        self,
        stages: list[Stage] | tuple[Stage, ...],
        budget: int,
        *,
        record_trace: bool = False,
    ) -> AccelerationResult:
        self.calls.append(budget)
        return self._inner.execute(stages, budget, record_trace=record_trace)


def test_joint_budget_uses_dp_last_row_lookup_without_recomputing_dp(
    official_scenario: AccelerationScenario,
) -> None:
    spy_dp = _CountingAccelerationSolver()
    joint_solver = OptimizeJointBudget(
        acceleration_solver=spy_dp,
        exact_audit_solver=WeightedBruteForceAuditSolver(),
        greedy_audit_solver=WeightedGreedyAuditSolver(),
    )
    options = [
        WeightedAuditOption(
            stage_id=stage.name,
            variation_id=var.id,
            cost=var.cost,
            covered_risks=var.covered_risks,
        )
        for stage in official_scenario.stages
        for var in stage.audit_variations
    ]

    result = joint_solver.execute(official_scenario, options)

    # Verifica que la DP se ejecuta exactamente UNA vez para B - a* = 100 - 24 = 76
    assert spy_dp.calls == [76]
    assert result.joint_budget == 100
    assert result.dp_table_budget_computed == 76

    assert result.exact.feasible is True
    assert result.exact.audit_cost == 24
    assert result.exact.remaining_acceleration_budget == 76
    assert result.exact.acceleration_reduction == 58
    assert result.exact.final_duration == 443
    assert result.exact.total_cost_used == 100
    assert result.exact.used_dp_last_row_lookup is False

    assert result.approximate.feasible is True
    assert result.approximate.audit_cost == 26
    assert result.approximate.remaining_acceleration_budget == 74
    assert result.approximate.acceleration_reduction == 56
    assert result.approximate.final_duration == 445
    assert result.approximate.used_dp_last_row_lookup is True

    assert result.audit_cost_excess == 2
    assert result.reduction_loss == 2
    assert result.duration_penalty == 2


def test_joint_budget_infeasibility_scenarios() -> None:
    stages = (
        Stage("E1", duration=10, cost=2, reduction=3),
        Stage("E2", duration=10, cost=2, reduction=3),
        Stage("E3", duration=10, cost=2, reduction=3),
    )
    risks = tuple(RiskCategory(f"R{i}", f"risk_{i}", 1) for i in range(1, 5))
    scenario = AccelerationScenario(
        stages=stages,
        budget=4,
        joint_budget=None,
        risk_categories=risks,
        source_name="infeasible_joint.json",
    )
    # Óptimo: E1(4, R1+R2) + E2(4, R3+R4) = 8; Voraz toma E3(5, R1+R2+R3) y E1(4) = 9
    options = [
        WeightedAuditOption("E3", "completa", 5, frozenset({"R1", "R2", "R3"})),
        WeightedAuditOption("E1", "completa", 4, frozenset({"R1", "R2"})),
        WeightedAuditOption("E2", "completa", 4, frozenset({"R3", "R4"})),
    ]
    solver = OptimizeJointBudget(
        acceleration_solver=OptimizeAcceleration(),
        exact_audit_solver=WeightedBruteForceAuditSolver(),
        greedy_audit_solver=WeightedGreedyAuditSolver(),
    )

    # Caso 1: a* <= B_total < a_voraz (B_total = 8: exacto factible, aproximado infactible)
    partial_infeasible = solver.execute(scenario, options, joint_budget=8)
    assert partial_infeasible.exact.feasible is True
    assert partial_infeasible.exact.audit_cost == 8
    assert partial_infeasible.exact.remaining_acceleration_budget == 0
    assert partial_infeasible.approximate.feasible is False
    assert "supera presupuesto conjunto" in partial_infeasible.approximate.infeasibility_reason
    assert partial_infeasible.audit_cost_excess == 1
    assert partial_infeasible.reduction_loss is None

    # Caso 2: a* > B_total (B_total = 5: ambos infactibles)
    both_infeasible = solver.execute(scenario, options, joint_budget=5)
    assert both_infeasible.exact.feasible is False
    assert both_infeasible.approximate.feasible is False
    assert "supera presupuesto conjunto" in both_infeasible.exact.infeasibility_reason

    # Caso 3: Universo de riesgos no cubrible
    uncoverable = solver.execute(
        scenario,
        [WeightedAuditOption("E1", "completa", 2, frozenset({"R1"}))],
        joint_budget=10,
    )
    assert uncoverable.exact.feasible is False
    assert uncoverable.approximate.feasible is False

    # Caso 4: joint_budget ausente o inválido
    with pytest.raises(ValueError, match="joint_budget"):
        solver.execute(scenario, options)
    with pytest.raises(ValueError, match="joint_budget"):
        solver.execute(scenario, options, joint_budget=-1)
    with pytest.raises(ValueError, match="joint_budget"):
        solver.execute(scenario, options, joint_budget=True)  # type: ignore[arg-type]
