"""Servicio comparador entre solver voraz y exacto en cobertura ponderada."""

from collections.abc import Iterable, Sequence

from auditoria.domain.weighted_audit_comparison_result import (
    WeightedAuditComparisonResult,
)
from auditoria.domain.weighted_audit_option import WeightedAuditOption
from auditoria.ports.weighted_audit_solver import WeightedAuditSolver


class WeightedAuditComparator:
    """Compara el costo voraz ponderado contra el óptimo exacto y valida H(d)."""

    def __init__(
        self,
        heuristic_solver: WeightedAuditSolver,
        exact_solver: WeightedAuditSolver,
    ) -> None:
        self._heuristic_solver = heuristic_solver
        self._exact_solver = exact_solver

    def compare(
        self,
        universe: Iterable[str],
        options: Sequence[WeightedAuditOption],
        *,
        scenario_name: str = "",
        record_trace: bool = False,
    ) -> WeightedAuditComparisonResult:
        """Ejecuta ambos solvers ponderados y calcula H(d), H(r) y sobrecosto."""
        universe_set = frozenset(universe)
        greedy_result = self._heuristic_solver.solve(
            universe_set,
            options,
            record_trace=record_trace,
        )
        exact_result = self._exact_solver.solve(
            universe_set,
            options,
            record_trace=record_trace,
        )

        max_coverage_d = max(
            (len(universe_set.intersection(opt.covered_risks)) for opt in options),
            default=0,
        )
        harmonic_bound_d = sum(1.0 / i for i in range(1, max_coverage_d + 1))
        harmonic_bound_r = sum(1.0 / i for i in range(1, len(universe_set) + 1))
        candidate_stages = len({opt.stage_id for opt in options})

        if greedy_result.feasible and exact_result.feasible:
            cost_excess: int | None = greedy_result.total_cost - exact_result.total_cost
            if exact_result.total_cost == 0:
                if greedy_result.total_cost == 0:
                    cost_ratio: float | None = 1.0
                    respects_bound: bool | None = True
                else:
                    cost_ratio = None
                    respects_bound = False
            else:
                ratio = greedy_result.total_cost / exact_result.total_cost
                cost_ratio = round(ratio, 6)
                respects_bound = ratio <= harmonic_bound_d + 1e-12
        else:
            cost_excess = None
            cost_ratio = None
            respects_bound = None

        return WeightedAuditComparisonResult(
            scenario=scenario_name,
            universe_size=len(universe_set),
            candidate_stages=candidate_stages,
            candidate_options=len(options),
            max_coverage_per_option_d=max_coverage_d,
            harmonic_bound_H_d=round(harmonic_bound_d, 6),
            harmonic_bound_H_r=round(harmonic_bound_r, 6),
            cost_ratio=cost_ratio,
            cost_excess=cost_excess,
            respects_harmonic_bound=respects_bound,
            greedy=greedy_result,
            exact=exact_result,
        )
