"""Resultado estructurado de cobertura ponderada por costo de auditoría."""

from dataclasses import dataclass

from .weighted_audit_option import WeightedAuditOption
from .weighted_audit_trace_step import WeightedAuditTraceStep


@dataclass(frozen=True)
class WeightedAuditResult:
    """Resultado inmutable de un solver de Set Cover ponderado."""

    algorithm: str
    feasible: bool
    selected_options: tuple[WeightedAuditOption, ...]
    total_cost: int
    selected_count: int
    universe_size: int
    covered_risks: tuple[str, ...]
    uncovered_risks: tuple[str, ...]
    execution_time_ms: float
    nodes_evaluated: int = 0
    trace: tuple[WeightedAuditTraceStep, ...] = ()
