"""Resultado de aceleración de un flujo representado como grafo acíclico dirigido."""

from dataclasses import dataclass

from .dag_heuristic_step import DagHeuristicStep


@dataclass(frozen=True)
class DagAccelerationResult:
    """Resultado inmutable de un solver exacto o heurístico sobre un DAG."""

    algorithm: str
    base_makespan: int
    final_makespan: int
    makespan_reduction: int
    budget: int
    total_cost: int
    accelerated_stages: tuple[str, ...]
    base_critical_path: tuple[str, ...]
    final_critical_path: tuple[str, ...]
    execution_time_ms: float
    subsets_evaluated: int = 0
    trace: tuple[DagHeuristicStep, ...] = ()
