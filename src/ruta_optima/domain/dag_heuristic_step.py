"""Paso individual de la heurística iterativa sobre ruta crítica de un DAG."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DagHeuristicStep:
    """Registra cada etapa crítica acelerada y el cambio en el makespan del DAG."""

    step: int
    selected_stage: str
    cost: int
    reduction: int
    ratio_d_over_c: float | None
    remaining_budget: int
    makespan_before: int
    makespan_after: int
    critical_path_before: tuple[str, ...]
