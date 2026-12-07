"""Solver heurístico iterativo en O(n * (n + m)) para aceleración en DAG."""

from collections.abc import Sequence
from fractions import Fraction
from time import perf_counter

from ruta_optima.application.dag.critical_path_calculator import (
    DagCriticalPathCalculator,
)
from ruta_optima.domain.dag_acceleration_result import DagAccelerationResult
from ruta_optima.domain.dag_critical_path import DagCriticalPath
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
        rule: int | None = None,
    ) -> DagAccelerationResult:
        """Ejecuta la heurística recalculando la ruta crítica; soporta reglas 1, 2 y 3."""
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
            raise ValueError("budget must be a non-negative integer")
        if rule not in (None, 1, 2, 3):
            raise ValueError("rule must be None, 1, 2, or 3")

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
        stage_index = {stage.name: idx for idx, stage in enumerate(stages)}

        if rule == 2:
            selected_order, total_cost, current_cp, trace = self._solve_rule_2(
                stages,
                flow,
                budget,
                base_cp,
                stage_map,
                stage_index,
                record_trace=record_trace,
            )
        elif rule == 3:
            mid = len(stages) // 2
            halves = (
                frozenset(stage.name for stage in stages[:mid]),
                frozenset(stage.name for stage in stages[mid:]),
            )
            best_run: tuple[list[str], int, DagCriticalPath, list[DagHeuristicStep]] | None = None
            for allowed in halves:
                run = self._run_greedy(
                    stages,
                    flow,
                    budget,
                    base_cp,
                    stage_map,
                    stage_index,
                    allowed_stages=allowed,
                    record_trace=record_trace,
                )
                if best_run is None or (run[2].makespan, run[1]) < (
                    best_run[2].makespan,
                    best_run[1],
                ):
                    best_run = run
            assert best_run is not None
            selected_order, total_cost, current_cp, trace = best_run
        else:
            selected_order, total_cost, current_cp, trace = self._run_greedy(
                stages,
                flow,
                budget,
                base_cp,
                stage_map,
                stage_index,
                record_trace=record_trace,
            )
            if rule == 1:
                selected_order, total_cost, current_cp = self._apply_rule_1_local_search(
                    stages,
                    flow,
                    budget,
                    stage_map,
                    selected_order,
                    total_cost,
                    current_cp,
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

    @staticmethod
    def _rank_candidates(
        critical_path: tuple[str, ...],
        stage_map: dict[str, Stage],
        stage_index: dict[str, int],
        accelerated: set[str] | frozenset[str],
        remaining_budget: int,
        allowed_stages: frozenset[str] | None = None,
    ) -> list[Stage]:
        """Ordena las etapas críticas factibles por razón d_i / c_i y desempate oficial."""
        ranked: list[tuple[tuple[int, Fraction, int, int], Stage]] = []
        for stage_name in critical_path:
            if stage_name in accelerated:
                continue
            if allowed_stages is not None and stage_name not in allowed_stages:
                continue
            stage = stage_map[stage_name]
            if stage.cost > remaining_budget or stage.reduction == 0:
                continue

            # Regla de desempate oficial (ADAG 2026-B):
            # 1) mayor razón d_i / c_i (cost == 0 tiene razón +inf),
            # 2) mayor reducción d_i,
            # 3) menor índice en la lista de etapas.
            candidate_key = (
                0 if stage.cost == 0 else 1,
                Fraction(0) if stage.cost == 0 else Fraction(-stage.reduction, stage.cost),
                -stage.reduction,
                stage_index[stage_name],
            )
            ranked.append((candidate_key, stage))

        ranked.sort(key=lambda item: item[0])
        return [stage for _, stage in ranked]

    def _run_greedy(
        self,
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
        budget: int,
        base_cp: DagCriticalPath,
        stage_map: dict[str, Stage],
        stage_index: dict[str, int],
        *,
        allowed_stages: frozenset[str] | None = None,
        record_trace: bool = False,
    ) -> tuple[list[str], int, DagCriticalPath, list[DagHeuristicStep]]:
        accelerated: set[str] = set()
        selected_order: list[str] = []
        remaining_budget = budget
        total_cost = 0
        current_cp = base_cp
        trace: list[DagHeuristicStep] = []
        step = 0

        while True:
            candidates = self._rank_candidates(
                current_cp.critical_path,
                stage_map,
                stage_index,
                accelerated,
                remaining_budget,
                allowed_stages,
            )
            if not candidates:
                break

            best_stage = candidates[0]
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

        return selected_order, total_cost, current_cp, trace

    @staticmethod
    def _apply_rule_1_local_search(
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
        budget: int,
        stage_map: dict[str, Stage],
        selected_order: list[str],
        total_cost: int,
        current_cp: DagCriticalPath,
    ) -> tuple[list[str], int, DagCriticalPath]:
        """Regla 1: intercambia una etapa acelerada por otra crítica factible si baja la duración."""
        accelerated = set(selected_order)
        improved = True
        while improved:
            improved = False
            for idx, out_name in enumerate(list(selected_order)):
                trial_acc = accelerated - {out_name}
                trial_cost = total_cost - stage_map[out_name].cost
                trial_cp = DagCriticalPathCalculator.compute(
                    stages, flow, accelerated=frozenset(trial_acc)
                )
                critical_candidates = dict.fromkeys(
                    (*current_cp.critical_path, *trial_cp.critical_path)
                )
                for in_name in critical_candidates:
                    if in_name in accelerated:
                        continue
                    in_stage = stage_map[in_name]
                    if in_stage.reduction == 0 or trial_cost + in_stage.cost > budget:
                        continue
                    new_acc = trial_acc | {in_name}
                    new_cp = DagCriticalPathCalculator.compute(
                        stages, flow, accelerated=frozenset(new_acc)
                    )
                    if new_cp.makespan < current_cp.makespan:
                        accelerated = new_acc
                        selected_order[idx] = in_name
                        total_cost = trial_cost + in_stage.cost
                        current_cp = new_cp
                        improved = True
                        break
                if improved:
                    break
        return selected_order, total_cost, current_cp

    def _solve_rule_2(
        self,
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
        budget: int,
        base_cp: DagCriticalPath,
        stage_map: dict[str, Stage],
        stage_index: dict[str, int],
        *,
        record_trace: bool = False,
    ) -> tuple[list[str], int, DagCriticalPath, list[DagHeuristicStep]]:
        """Regla 2: en cada paso guarda las 2 mejores etapas d_i/c_i y sigue ambos planes."""
        visited: set[frozenset[str]] = set()
        best_result: tuple[list[str], int, DagCriticalPath, list[DagHeuristicStep]] | None = None

        def dfs(
            acc: frozenset[str],
            order: list[str],
            rem_budget: int,
            cost_used: int,
            cp: DagCriticalPath,
            trace: list[DagHeuristicStep],
        ) -> None:
            nonlocal best_result
            if acc in visited:
                return
            visited.add(acc)

            candidates = self._rank_candidates(
                cp.critical_path, stage_map, stage_index, acc, rem_budget
            )
            if not candidates:
                if best_result is None or (cp.makespan, cost_used) < (
                    best_result[2].makespan,
                    best_result[1],
                ):
                    best_result = (list(order), cost_used, cp, list(trace))
                return

            for candidate in candidates[:2]:
                new_acc = acc | {candidate.name}
                new_cp = DagCriticalPathCalculator.compute(
                    stages, flow, accelerated=new_acc
                )
                new_trace = list(trace)
                if record_trace:
                    ratio_val: float | None = (
                        None
                        if candidate.cost == 0
                        else round(candidate.reduction / candidate.cost, 6)
                    )
                    new_trace.append(
                        DagHeuristicStep(
                            step=len(order) + 1,
                            selected_stage=candidate.name,
                            cost=candidate.cost,
                            reduction=candidate.reduction,
                            ratio_d_over_c=ratio_val,
                            remaining_budget=rem_budget - candidate.cost,
                            makespan_before=cp.makespan,
                            makespan_after=new_cp.makespan,
                            critical_path_before=cp.critical_path,
                        )
                    )
                dfs(
                    new_acc,
                    [*order, candidate.name],
                    rem_budget - candidate.cost,
                    cost_used + candidate.cost,
                    new_cp,
                    new_trace,
                )

        dfs(frozenset(), [], budget, 0, base_cp, [])
        assert best_result is not None
        return best_result
