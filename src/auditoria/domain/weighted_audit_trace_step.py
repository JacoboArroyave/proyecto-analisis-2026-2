"""Paso individual de trazabilidad en cobertura ponderada por costo."""

from dataclasses import dataclass


@dataclass(frozen=True)
class WeightedAuditTraceStep:
    """Registra cada selección o actualización de variación en el algoritmo voraz."""

    step: int
    action: str
    stage_id: str
    variation_id: str
    marginal_cost: int
    newly_covered: tuple[str, ...]
    cost_per_new_risk: float
    cumulative_cost: int
    remaining_count: int
