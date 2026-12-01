"""Value object con la ruta crítica calculada sobre un DAG en O(n + m)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DagCriticalPath:
    """Resultado del cálculo de ruta más larga sobre un grafo acíclico dirigido."""

    makespan: int
    critical_path: tuple[str, ...]
    topological_order: tuple[str, ...]
    earliest_finish: tuple[tuple[str, int], ...]
