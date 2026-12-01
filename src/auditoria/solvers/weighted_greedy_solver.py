"""Solver voraz para cobertura ponderada por costo (Chvátal, 1979)."""

from collections.abc import Iterable, Sequence
from time import perf_counter

from auditoria.domain.weighted_audit_option import WeightedAuditOption
from auditoria.domain.weighted_audit_result import WeightedAuditResult
from auditoria.domain.weighted_audit_trace_step import WeightedAuditTraceStep
from auditoria.services.weighted_feasibility_checker import WeightedFeasibilityChecker


class WeightedGreedyAuditSolver:
    """Minimiza costo / nuevos riesgos cubiertos eligiendo a lo sumo una variación por etapa."""

    @property
    def name(self) -> str:
        return "weighted_greedy"

    def solve(
        self,
        universe: Iterable[str],
        options: Sequence[WeightedAuditOption],
        *,
        record_trace: bool = False,
    ) -> WeightedAuditResult:
        """Ejecuta Set Cover ponderado con soporte de upgrade parcial -> completa por etapa."""
        start_time = perf_counter()
        universe_set = frozenset(universe)
        grouped = WeightedFeasibilityChecker.group_by_stage(universe_set, options)
        normalized_options = [opt for opts in grouped.values() for opt in opts]

        es_factible, uncovered = WeightedFeasibilityChecker.check(
            universe_set, normalized_options
        )
        if not es_factible:
            elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
            return WeightedAuditResult(
                algorithm=self.name,
                feasible=False,
                selected_options=(),
                total_cost=0,
                selected_count=0,
                universe_size=len(universe_set),
                covered_risks=tuple(sorted(universe_set - uncovered)),
                uncovered_risks=tuple(sorted(uncovered)),
                execution_time_ms=elapsed_ms,
            )

        if not universe_set:
            elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
            return WeightedAuditResult(
                algorithm=self.name,
                feasible=True,
                selected_options=(),
                total_cost=0,
                selected_count=0,
                universe_size=0,
                covered_risks=(),
                uncovered_risks=(),
                execution_time_ms=elapsed_ms,
            )

        restantes = set(universe_set)
        chosen_by_stage: dict[str, WeightedAuditOption] = {}
        trace: list[WeightedAuditTraceStep] = []
        step = 0

        while restantes:
            best_key: tuple[float, int, int] | None = None
            best_choice: tuple[
                str, str, WeightedAuditOption, int, frozenset[str], float
            ] | None = None

            for stage_id, stage_options in grouped.items():
                prev_opt = chosen_by_stage.get(stage_id)
                for option in stage_options:
                    if prev_opt is not None:
                        if (
                            option.variation_id == prev_opt.variation_id
                            or not prev_opt.covered_risks.issubset(option.covered_risks)
                        ):
                            continue
                        action = "upgrade"
                        delta_cost = max(0, option.cost - prev_opt.cost)
                    else:
                        action = "select"
                        delta_cost = option.cost

                    newly = option.covered_risks & restantes
                    gain = len(newly)
                    if gain == 0:
                        continue

                    ratio = delta_cost / gain
                    candidate_key = (ratio, -gain, delta_cost)
                    if best_key is None or candidate_key < best_key:
                        best_key = candidate_key
                        best_choice = (action, stage_id, option, delta_cost, newly, ratio)

            if best_choice is None:
                elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
                selected = tuple(chosen_by_stage.values())
                return WeightedAuditResult(
                    algorithm=self.name,
                    feasible=False,
                    selected_options=selected,
                    total_cost=sum(opt.cost for opt in selected),
                    selected_count=len(selected),
                    universe_size=len(universe_set),
                    covered_risks=tuple(sorted(universe_set - restantes)),
                    uncovered_risks=tuple(sorted(restantes)),
                    execution_time_ms=elapsed_ms,
                    trace=tuple(trace),
                )

            action, stage_id, option, delta_cost, newly, ratio = best_choice
            chosen_by_stage[stage_id] = option
            restantes -= newly
            cumulative_cost = sum(opt.cost for opt in chosen_by_stage.values())
            step += 1

            if record_trace:
                trace.append(
                    WeightedAuditTraceStep(
                        step=step,
                        action=action,
                        stage_id=stage_id,
                        variation_id=option.variation_id,
                        marginal_cost=delta_cost,
                        newly_covered=tuple(sorted(newly)),
                        cost_per_new_risk=round(ratio, 6),
                        cumulative_cost=cumulative_cost,
                        remaining_count=len(restantes),
                    )
                )

        selected = tuple(chosen_by_stage.values())
        elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
        return WeightedAuditResult(
            algorithm=self.name,
            feasible=True,
            selected_options=selected,
            total_cost=sum(opt.cost for opt in selected),
            selected_count=len(selected),
            universe_size=len(universe_set),
            covered_risks=tuple(sorted(universe_set)),
            uncovered_risks=(),
            execution_time_ms=elapsed_ms,
            trace=tuple(trace),
        )


def weighted_greedy(
    universe: Iterable[str],
    options: Sequence[WeightedAuditOption],
    *,
    record_trace: bool = False,
) -> WeightedAuditResult:
    """Función pura de conveniencia que delega en WeightedGreedyAuditSolver."""
    return WeightedGreedyAuditSolver().solve(
        universe,
        options,
        record_trace=record_trace,
    )
