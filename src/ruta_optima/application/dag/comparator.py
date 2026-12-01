"""Comparador entre solución exacta y heurística de ruta crítica en DAG."""

from collections.abc import Sequence

from ruta_optima.application.ports.dag_acceleration_solver import DagAccelerationSolver
from ruta_optima.domain.dag_comparison_result import DagComparisonResult
from ruta_optima.domain.flow_edge import FlowEdge
from ruta_optima.domain.stage import Stage


class DagAccelerationComparator:
    """Evalúa brecha de makespan entre DagExactAccelerationSolver y heurística d/c."""

    def __init__(
        self,
        exact_solver: DagAccelerationSolver,
        heuristic_solver: DagAccelerationSolver,
    ) -> None:
        self._exact_solver = exact_solver
        self._heuristic_solver = heuristic_solver

    def compare(
        self,
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
        budget: int,
        *,
        scenario_name: str = "",
        record_trace: bool = False,
    ) -> DagComparisonResult:
        """Ejecuta ambos solvers DAG y cuantifica la brecha respecto al óptimo."""
        exact_result = self._exact_solver.solve(
            stages, flow, budget, record_trace=record_trace
        )
        heuristic_result = self._heuristic_solver.solve(
            stages, flow, budget, record_trace=record_trace
        )

        makespan_gap = heuristic_result.final_makespan - exact_result.final_makespan
        reduction_gap = exact_result.makespan_reduction - heuristic_result.makespan_reduction

        return DagComparisonResult(
            scenario=scenario_name,
            stage_count=len(stages),
            edge_count=len(flow),
            budget=budget,
            exact=exact_result,
            heuristic=heuristic_result,
            makespan_gap=makespan_gap,
            reduction_gap=reduction_gap,
            heuristic_is_optimal=(makespan_gap == 0),
        )
