"""Puerto para optimización conjunta de auditoría ponderada y aceleración."""

from collections.abc import Sequence
from typing import Protocol

from auditoria.domain.weighted_audit_option import WeightedAuditOption
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.joint_budget_result import JointBudgetResult


class JointBudgetSolver(Protocol):
    """Contrato para coordinar presupuesto compartido entre auditoría y aceleración."""

    def execute(
        self,
        scenario: AccelerationScenario,
        options: Sequence[WeightedAuditOption],
        *,
        joint_budget: int | None = None,
        record_trace: bool = False,
    ) -> JointBudgetResult:
        ...
