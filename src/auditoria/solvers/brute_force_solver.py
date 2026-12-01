"""Solver exacto por fuerza bruta para cobertura mínima de auditoría."""

import itertools
from collections.abc import Iterable, Mapping
from time import perf_counter

from auditoria.domain.audit_cover_result import AuditCoverResult
from auditoria.services.feasibility_checker import FeasibilityChecker


class BruteForceAuditSolver:
    """Encuentra la cobertura mínima exacta probando combinaciones en orden creciente."""

    @property
    def name(self) -> str:
        return "fuerza_bruta"

    def solve(
        self,
        universe: Iterable[str],
        interactions: Mapping[str, Iterable[str]],
        *,
        record_trace: bool = False,
    ) -> AuditCoverResult:
        """Evalúa combinaciones de tamaño k = 1..n con generadores perezosos."""
        del record_trace
        start_time = perf_counter()
        universe_set = frozenset(universe)
        candidatas = FeasibilityChecker.normalize(universe_set, interactions)

        es_factible, uncovered = FeasibilityChecker.check(universe_set, candidatas)
        if not es_factible:
            elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
            return AuditCoverResult(
                algorithm=self.name,
                feasible=False,
                selected_stages=(),
                stage_count=0,
                universe_size=len(universe_set),
                covered_risks=tuple(sorted(universe_set - uncovered)),
                uncovered_risks=tuple(sorted(uncovered)),
                execution_time_ms=elapsed_ms,
                combinations_evaluated=0,
            )

        if not universe_set:
            elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
            return AuditCoverResult(
                algorithm=self.name,
                feasible=True,
                selected_stages=(),
                stage_count=0,
                universe_size=0,
                covered_risks=(),
                uncovered_risks=(),
                execution_time_ms=elapsed_ms,
                combinations_evaluated=0,
            )

        nombres = list(candidatas.keys())
        total_etapas = len(nombres)
        total_riesgos = len(universe_set)
        combinations_evaluated = 0

        for k in range(1, total_etapas + 1):
            for combinacion in itertools.combinations(nombres, k):
                combinations_evaluated += 1
                cubiertas: set[str] = set()
                for nombre in combinacion:
                    cubiertas.update(candidatas[nombre])
                    if len(cubiertas) == total_riesgos:
                        break

                if len(cubiertas) == total_riesgos:
                    elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
                    return AuditCoverResult(
                        algorithm=self.name,
                        feasible=True,
                        selected_stages=tuple(combinacion),
                        stage_count=k,
                        universe_size=total_riesgos,
                        covered_risks=tuple(sorted(cubiertas)),
                        uncovered_risks=(),
                        execution_time_ms=elapsed_ms,
                        combinations_evaluated=combinations_evaluated,
                    )

        elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
        return AuditCoverResult(
            algorithm=self.name,
            feasible=False,
            selected_stages=(),
            stage_count=0,
            universe_size=total_riesgos,
            covered_risks=(),
            uncovered_risks=tuple(sorted(universe_set)),
            execution_time_ms=elapsed_ms,
            combinations_evaluated=combinations_evaluated,
        )


def fuerza_bruta(
    universo: Iterable[str],
    interacciones: Mapping[str, Iterable[str]],
) -> AuditCoverResult:
    """Función pura de conveniencia que delega en BruteForceAuditSolver."""
    return BruteForceAuditSolver().solve(universo, interacciones)
