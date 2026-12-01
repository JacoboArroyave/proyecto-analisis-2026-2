"""Resultado comparativo de la Variante 2: presupuesto conjunto aceleración + auditoría."""

from dataclasses import dataclass

from .joint_plan_outcome import JointPlanOutcome


@dataclass(frozen=True)
class JointBudgetResult:
    """Compara la solución conjunta exacta frente a la aproximada usando DP[n][·]."""

    scenario: str
    joint_budget: int
    exact: JointPlanOutcome
    approximate: JointPlanOutcome
    audit_cost_excess: int | None
    reduction_loss: int | None
    duration_penalty: int | None
    harmonic_bound_H_d: float
    max_audit_cost_upper_bound: float | None
    dp_table_budget_computed: int
    execution_time_ms: float
