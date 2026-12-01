"""Resultado individual (exacto o aproximado) en presupuesto conjunto."""

from dataclasses import dataclass


@dataclass(frozen=True)
class JointPlanOutcome:
    """Describe la asignación conjunta de auditoría ponderada y aceleración DP."""

    strategy: str
    feasible: bool
    joint_budget: int
    audit_cost: int
    remaining_acceleration_budget: int
    audit_selected_options: tuple[str, ...]
    acceleration_reduction: int
    acceleration_cost: int | None
    accelerated_stages: tuple[str, ...]
    base_duration: int
    final_duration: int
    total_cost_used: int | None
    used_dp_last_row_lookup: bool = False
    infeasibility_reason: str = ""
