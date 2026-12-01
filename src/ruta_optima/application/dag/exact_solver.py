"""Solver exacto por enumeración de subconjuntos para aceleración en DAG."""

from collections.abc import Sequence
from time import perf_counter

from ruta_optima.application.dag.critical_path_calculator import (
    DagCriticalPathCalculator,
)
from ruta_optima.domain.dag_acceleration_result import DagAccelerationResult
from ruta_optima.domain.flow_edge import FlowEdge
from ruta_optima.domain.stage import Stage


class DagExactAccelerationSolver:
    """Enumera subconjuntos factibles en O(2^n * (n + m)) para hallar el makespan mínimo."""

    @property
    def name(self) -> str:
        return "dag_exacto"

    def solve(
        self,
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
        budget: int,
        *,
        record_trace: bool = False,
    ) -> DagAccelerationResult:
        """Evalúa todos los subconjuntos con suma de costos <= budget."""
        del record_trace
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
                subsets_evaluated=1,
            )

        stage_map, _, predecessors, _ = DagCriticalPathCalculator.build_adjacency(
            stages, flow
        )
        topo_order = base_cp.topological_order
        topo_index = {name: idx for idx, name in enumerate(topo_order)}
        n = len(topo_order)

        preds_by_idx = tuple(
            tuple(topo_index[pred] for pred in predecessors[name])
            for name in topo_order
        )
        norm_dur = [stage_map[name].duration for name in topo_order]
        acc_dur = [
            stage_map[name].duration - stage_map[name].reduction for name in topo_order
        ]
        costs = [stage_map[name].cost for name in topo_order]
        orig_pos = {stage.name: i for i, stage in enumerate(stages)}

        chosen = [False] * n
        ef = [0] * n
        best_makespan: int | None = None
        best_cost = 0
        best_mask: tuple[bool, ...] = (False,) * n
        subsets_evaluated = 0

        def dfs(idx: int, current_cost: int) -> None:
            nonlocal best_makespan, best_cost, best_mask, subsets_evaluated
            if idx == n:
                subsets_evaluated += 1
                max_ef = 0
                for u in range(n):
                    best_pred = 0
                    for p in preds_by_idx[u]:
                        val = ef[p]
                        if val > best_pred:
                            best_pred = val
                    val_u = best_pred + (acc_dur[u] if chosen[u] else norm_dur[u])
                    ef[u] = val_u
                    if val_u > max_ef:
                        max_ef = val_u

                if (
                    best_makespan is None
                    or max_ef < best_makespan
                    or (
                        max_ef == best_makespan
                        and (
                            current_cost < best_cost
                            or (
                                current_cost == best_cost
                                and sum(chosen) < sum(best_mask)
                            )
                        )
                    )
                ):
                    best_makespan = max_ef
                    best_cost = current_cost
                    best_mask = tuple(chosen)
                return

            dfs(idx + 1, current_cost)
            stage_cost = costs[idx]
            if current_cost + stage_cost <= budget:
                chosen[idx] = True
                dfs(idx + 1, current_cost + stage_cost)
                chosen[idx] = False

        dfs(0, 0)

        selected_names = sorted(
            (topo_order[i] for i, is_selected in enumerate(best_mask) if is_selected),
            key=lambda name: orig_pos[name],
        )
        selected_set = frozenset(selected_names)
        final_cp = DagCriticalPathCalculator.compute(
            stages, flow, accelerated=selected_set
        )
        elapsed_ms = round((perf_counter() - start_time) * 1000, 6)

        return DagAccelerationResult(
            algorithm=self.name,
            base_makespan=base_cp.makespan,
            final_makespan=final_cp.makespan,
            makespan_reduction=base_cp.makespan - final_cp.makespan,
            budget=budget,
            total_cost=best_cost,
            accelerated_stages=tuple(selected_names),
            base_critical_path=base_cp.critical_path,
            final_critical_path=final_cp.critical_path,
            execution_time_ms=elapsed_ms,
            subsets_evaluated=subsets_evaluated,
        )
