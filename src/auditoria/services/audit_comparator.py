"""Servicio comparador entre un solver aproximado y uno exacto de auditoría."""

from collections.abc import Iterable, Mapping

from auditoria.domain.audit_comparison_result import AuditComparisonResult
from auditoria.ports.audit_cover_solver import AuditCoverSolver


class AuditComparator:
    """Evalúa un solver voraz frente a uno exacto y verifica la cota armónica H(d)."""

    def __init__(
        self,
        heuristic_solver: AuditCoverSolver,
        exact_solver: AuditCoverSolver,
    ) -> None:
        self._heuristic_solver = heuristic_solver
        self._exact_solver = exact_solver

    def compare(
        self,
        universe: Iterable[str],
        interactions: Mapping[str, Iterable[str]],
        *,
        scenario_name: str = "",
        record_trace: bool = False,
    ) -> AuditComparisonResult:
        """Ejecuta ambos solvers y calcula las cotas armónicas H(d) y H(r)."""
        universe_set = frozenset(universe)
        greedy_result = self._heuristic_solver.solve(
            universe_set,
            interactions,
            record_trace=record_trace,
        )
        exact_result = self._exact_solver.solve(
            universe_set,
            interactions,
            record_trace=record_trace,
        )

        max_coverage_d = max(
            (len(universe_set.intersection(risks)) for risks in interactions.values()),
            default=0,
        )
        harmonic_bound_d = sum(1.0 / i for i in range(1, max_coverage_d + 1))
        harmonic_bound_r = sum(1.0 / i for i in range(1, len(universe_set) + 1))

        if greedy_result.feasible and exact_result.feasible:
            if exact_result.stage_count == 0:
                empirical_ratio = 1.0 if greedy_result.stage_count == 0 else float("inf")
            else:
                empirical_ratio = greedy_result.stage_count / exact_result.stage_count
            respects_bound: bool | None = empirical_ratio <= harmonic_bound_d + 1e-12
            rounded_ratio: float | None = round(empirical_ratio, 6)
        else:
            rounded_ratio = None
            respects_bound = None

        return AuditComparisonResult(
            scenario=scenario_name,
            universe_size=len(universe_set),
            candidate_stages=len(interactions),
            max_coverage_per_stage_d=max_coverage_d,
            harmonic_bound_H_d=round(harmonic_bound_d, 6),
            harmonic_bound_H_r=round(harmonic_bound_r, 6),
            empirical_ratio=rounded_ratio,
            respects_harmonic_bound=respects_bound,
            greedy=greedy_result,
            exact=exact_result,
        )
