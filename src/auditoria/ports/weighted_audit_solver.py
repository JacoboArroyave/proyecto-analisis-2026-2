"""Puerto de resolución de cobertura ponderada por costo de auditoría."""

from collections.abc import Iterable, Sequence
from typing import Protocol

from auditoria.domain.weighted_audit_option import WeightedAuditOption
from auditoria.domain.weighted_audit_result import WeightedAuditResult


class WeightedAuditSolver(Protocol):
    """Contrato intercambiable (LSP) para solvers ponderados exacto y voraz."""

    @property
    def name(self) -> str:
        ...

    def solve(
        self,
        universe: Iterable[str],
        options: Sequence[WeightedAuditOption],
        *,
        record_trace: bool = False,
    ) -> WeightedAuditResult:
        ...
