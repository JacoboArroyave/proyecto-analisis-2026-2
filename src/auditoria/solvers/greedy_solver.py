"""Solver voraz para cobertura mínima de auditoría (Set Cover cardinal)."""

from collections.abc import Iterable, Mapping
from time import perf_counter

from auditoria.domain.audit_cover_result import AuditCoverResult
from auditoria.domain.audit_trace_step import AuditTraceStep
from auditoria.services.feasibility_checker import FeasibilityChecker


class GreedyAuditSolver:
    """Implementación pura del algoritmo voraz con cota armónica H(d)."""

    @property
    def name(self) -> str:
        return "greedy"

    def solve(
        self,
        universe: Iterable[str],
        interactions: Mapping[str, Iterable[str]],
        *,
        record_trace: bool = False,
    ) -> AuditCoverResult:
        """Selecciona iterativamente la interacción que cubre más riesgos residuales."""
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
            )

        restantes = set(universe_set)
        usadas: set[str] = set()
        seleccionadas: list[str] = []
        trace: list[AuditTraceStep] = []

        while restantes:
            mejor_interaccion: str | None = None
            mejor_nuevos: frozenset[str] = frozenset()
            mejor_cantidad = 0

            for nombre, riesgos in candidatas.items():
                if nombre in usadas:
                    continue
                nuevos = riesgos & restantes
                cantidad = len(nuevos)
                if cantidad > mejor_cantidad:
                    mejor_cantidad = cantidad
                    mejor_interaccion = nombre
                    mejor_nuevos = nuevos

            if mejor_interaccion is None:
                elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
                return AuditCoverResult(
                    algorithm=self.name,
                    feasible=False,
                    selected_stages=tuple(seleccionadas),
                    stage_count=len(seleccionadas),
                    universe_size=len(universe_set),
                    covered_risks=tuple(sorted(universe_set - restantes)),
                    uncovered_risks=tuple(sorted(restantes)),
                    execution_time_ms=elapsed_ms,
                    trace=tuple(trace),
                )

            usadas.add(mejor_interaccion)
            seleccionadas.append(mejor_interaccion)
            restantes -= mejor_nuevos

            if record_trace:
                trace.append(
                    AuditTraceStep(
                        step=len(seleccionadas),
                        selected=mejor_interaccion,
                        newly_covered=tuple(sorted(mejor_nuevos)),
                        total_covered_count=len(universe_set) - len(restantes),
                        remaining_count=len(restantes),
                    )
                )

        elapsed_ms = round((perf_counter() - start_time) * 1000, 6)
        return AuditCoverResult(
            algorithm=self.name,
            feasible=True,
            selected_stages=tuple(seleccionadas),
            stage_count=len(seleccionadas),
            universe_size=len(universe_set),
            covered_risks=tuple(sorted(universe_set)),
            uncovered_risks=(),
            execution_time_ms=elapsed_ms,
            trace=tuple(trace),
        )


def factibilidad(
    universo: Iterable[str],
    interacciones: Mapping[str, Iterable[str]],
) -> bool:
    """Función pura de conveniencia para verificar factibilidad en O(n * r)."""
    es_factible, _ = FeasibilityChecker.check(universo, interacciones)
    return es_factible


def greedy(
    universo: Iterable[str],
    interacciones: Mapping[str, Iterable[str]],
    *,
    record_trace: bool = False,
) -> AuditCoverResult:
    """Función pura de conveniencia que delega en GreedyAuditSolver."""
    return GreedyAuditSolver().solve(
        universo,
        interacciones,
        record_trace=record_trace,
    )
