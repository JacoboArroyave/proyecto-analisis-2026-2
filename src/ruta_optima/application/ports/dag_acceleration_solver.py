"""Puerto para solvers exactos y heurísticos de aceleración sobre un DAG."""

from collections.abc import Sequence
from typing import Protocol

from ruta_optima.domain.dag_acceleration_result import DagAccelerationResult
from ruta_optima.domain.flow_edge import FlowEdge
from ruta_optima.domain.stage import Stage


class DagAccelerationSolver(Protocol):
    """Contrato intercambiable (LSP) para algoritmos sobre etapas en paralelo (DAG)."""

    @property
    def name(self) -> str:
        ...

    def solve(
        self,
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
        budget: int,
        *,
        record_trace: bool = False,
    ) -> DagAccelerationResult:
        ...
