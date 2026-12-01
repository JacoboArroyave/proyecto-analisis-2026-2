"""Resultado comparativo entre solución exacta y heurística en un DAG."""

from dataclasses import dataclass

from .dag_acceleration_result import DagAccelerationResult


@dataclass(frozen=True)
class DagComparisonResult:
    """Compara el makespan óptimo contra la heurística de ruta crítica en un DAG."""

    scenario: str
    stage_count: int
    edge_count: int
    budget: int
    exact: DagAccelerationResult
    heuristic: DagAccelerationResult
    makespan_gap: int
    reduction_gap: int
    heuristic_is_optimal: bool
