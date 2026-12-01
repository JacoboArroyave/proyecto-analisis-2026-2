"""Solver exacto por fuerza bruta con poda para cobertura ponderada por costo."""

from collections.abc import Iterable, Sequence
from time import perf_counter

from auditoria.domain.weighted_audit_option import WeightedAuditOption
from auditoria.domain.weighted_audit_result import WeightedAuditResult
from auditoria.services.weighted_feasibility_checker import WeightedFeasibilityChecker


class WeightedBruteForceAuditSolver:
    """Encuentra el subconjunto de costo mínimo con a lo sumo una variación por etapa."""

    @property
    def name(self) -> str:
        return "weighted_fuerza_bruta"

    def solve(
        self,
        universe: Iterable[str],
        options: Sequence[WeightedAuditOption],
        *,
        record_trace: bool = False,
    ) -> WeightedAuditResult:
        """Explora asignaciones por etapa con poda exacta por costo y cobertura alcanzable."""
        del record_trace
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
                nodes_evaluated=0,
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
                nodes_evaluated=0,
            )

        ordered_risks = sorted(universe_set)
        risk_to_bit = {risk: 1 << idx for idx, risk in enumerate(ordered_risks)}
        full_mask = (1 << len(ordered_risks)) - 1

        stage_entries: list[list[tuple[WeightedAuditOption, int]]] = []
        for stage_options in grouped.values():
            useful: list[tuple[WeightedAuditOption, int]] = []
            for option in stage_options:
                mask = 0
                for risk in option.covered_risks:
                    mask |= risk_to_bit[risk]
                if mask:
                    useful.append((option, mask))
            if useful:
                useful.sort(key=lambda item: (item[0].cost, -item[1].bit_count()))
                stage_entries.append(useful)

        num_stages = len(stage_entries)
        suffix_masks = [0] * (num_stages + 1)
        for idx in range(num_stages - 1, -1, -1):
            combined = suffix_masks[idx + 1]
            for _, mask in stage_entries[idx]:
                combined |= mask
            suffix_masks[idx] = combined

        best_cost: int | None = None
        best_selection: tuple[WeightedAuditOption, ...] = ()
        nodes_evaluated = 0
        current_selection: list[WeightedAuditOption] = []

        def dfs(idx: int, covered_mask: int, current_cost: int) -> None:
            nonlocal best_cost, best_selection, nodes_evaluated
            nodes_evaluated += 1

            if best_cost is not None and (
                current_cost > best_cost
                or (
                    current_cost == best_cost
                    and len(current_selection) >= len(best_selection)
                )
            ):
                return

            if covered_mask == full_mask:
                best_cost = current_cost
                best_selection = tuple(current_selection)
                return

            if idx == num_stages or (covered_mask | suffix_masks[idx]) != full_mask:
                return

            for option, opt_mask in stage_entries[idx]:
                if (opt_mask & ~covered_mask) == 0:
                    continue
                next_cost = current_cost + option.cost
                if best_cost is not None and next_cost > best_cost:
                    break
                current_selection.append(option)
                dfs(idx + 1, covered_mask | opt_mask, next_cost)
                current_selection.pop()

            if (covered_mask | suffix_masks[idx + 1]) == full_mask:
                dfs(idx + 1, covered_mask, current_cost)

        dfs(0, 0, 0)
        elapsed_ms = round((perf_counter() - start_time) * 1000, 6)

        if best_cost is None:
            return WeightedAuditResult(
                algorithm=self.name,
                feasible=False,
                selected_options=(),
                total_cost=0,
                selected_count=0,
                universe_size=len(universe_set),
                covered_risks=(),
                uncovered_risks=tuple(ordered_risks),
                execution_time_ms=elapsed_ms,
                nodes_evaluated=nodes_evaluated,
            )

        return WeightedAuditResult(
            algorithm=self.name,
            feasible=True,
            selected_options=best_selection,
            total_cost=best_cost,
            selected_count=len(best_selection),
            universe_size=len(universe_set),
            covered_risks=tuple(ordered_risks),
            uncovered_risks=(),
            execution_time_ms=elapsed_ms,
            nodes_evaluated=nodes_evaluated,
        )


def weighted_fuerza_bruta(
    universe: Iterable[str],
    options: Sequence[WeightedAuditOption],
) -> WeightedAuditResult:
    """Función pura de conveniencia que delega en WeightedBruteForceAuditSolver."""
    return WeightedBruteForceAuditSolver().solve(universe, options)
