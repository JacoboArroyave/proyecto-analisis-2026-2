"""Resultado de ejecución de un algoritmo de cobertura mínima de auditoría."""

from dataclasses import dataclass

from .audit_trace_step import AuditTraceStep


@dataclass(frozen=True)
class AuditCoverResult:
    """Resultado estructurado e inmutable de una búsqueda de cobertura."""

    algorithm: str
    feasible: bool
    selected_stages: tuple[str, ...]
    stage_count: int
    universe_size: int
    covered_risks: tuple[str, ...]
    uncovered_risks: tuple[str, ...]
    execution_time_ms: float
    combinations_evaluated: int = 0
    trace: tuple[AuditTraceStep, ...] = ()
