"""Solver heurístico iterativo en O(n * (n + m)) para aceleración en DAG."""

from collections.abc import Sequence
from time import perf_counter

from ruta_optima.application.dag.critical_path_calculator import (
    DagCriticalPathCalculator,
)
from ruta_optima.domain.dag_acceleration_result import DagAccelerationResult
from ruta_optima.domain.dag_heuristic_step import DagHeuristicStep
from ruta_optima.domain.flow_edge import FlowEdge
from ruta_optima.domain.stage import Stage


class DagHeuristicAccelerationSolver:
    """Recalcula la ruta crítica y acelera la etapa crítica factible de mejor razón d_i / c_i."""

    @property
    def name(self) -> str:
        return "dag_heuristica"

    def solve(
        self,
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
        budget: int,
        *,
        record_trace: bool = False,
    ) -> DagAccelerationResult:
        """Ejecuta hasta n pasos recalculando la ruta crítica tras cada aceleración."""
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
            raise ValueError("budget must be a non-negative integer")

        start_time = perf_counter()
        base_cp = DagCriticalPathCalculator.compute(stages, flow)

        if not stages:
            elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
            return DagAccelerationResult(
                algorithm=self.name,
                base_makespan=0,
                final_makespan=0,
                makespan_reduction=0,
                budget=budget,
                total_cost=0,
                accelerated_stages=(),
                base_critical_path=(),
                final_critical_path=(),
                execution_time_ms=elapsed_ms,
            )

        stage_map = {stage.name: stage for stage in stages}
        accelerated: set[str] = set()
        selected_order: list[str] = []
        remaining_budget = budget
        total_cost = 0
        current_cp = base_cp
        trace: list[DagHeuristicStep] = []
        step = 0

        while True:
            best_key: tuple[float, int, int, int] | None = None
            best_stage: Stage | None = None

            for cp_pos, stage_name in enumerate(current_cp.critical_path):
                if stage_name in accelerated:
                    continue
                stage = stage_map[stage_name]
                if stage.cost > remaining_budget or stage.reduction == 0:
                    continue

                ratio_neg = (
                    float("-inf")
                    if stage.cost == 0
                    else -(stage.reduction / stage.cost)
                )
                candidate_key = (ratio_neg, -stage.reduction, stage.cost, cp_pos)
                if best_key is None or candidate_key < best_key:
                    best_key = candidate_key
                    best_stage = stage

            if best_stage is None:
                break

            makespan_before = current_cp.makespan
            cp_before = current_cp.critical_path

            accelerated.add(best_stage.name)
            selected_order.append(best_stage.name)
            remaining_budget -= best_stage.cost
            total_cost += best_stage.cost
            step += 1

            current_cp = DagCriticalPathCalculator.compute(
                stages, flow, accelerated=frozenset(accelerated)
            )

            if record_trace:
                ratio_val: float | None = (
                    None
                    if best_stage.cost == 0
                    else round(best_stage.reduction / best_stage.cost, 6)
                )
                trace.append(
                    DagHeuristicStep(
                        step=step,
                        selected_stage=best_stage.name,
                        cost=best_stage.cost,
                        reduction=best_stage.reduction,
                        ratio_d_over_c=ratio_val,
                        remaining_budget=remaining_budget,
                        makespan_before=makespan_before,
                        makespan_after=current_cp.makespan,
                        critical_path_before=cp_before,
                    )
                )

        elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
        return DagAccelerationResult(
            algorithm=self.name,
            base_makespan=base_cp.makespan,
            final_makespan=current_cp.makespan,
            makespan_reduction=base_cp.makespan - current_cp.makespan,
            budget=budget,
            total_cost=total_cost,
            accelerated_stages=tuple(selected_order),
            base_critical_path=base_cp.critical_path,
            final_critical_path=current_cp.critical_path,
            execution_time_ms=elapsed_ms,
            trace=tuple(trace),
        )
