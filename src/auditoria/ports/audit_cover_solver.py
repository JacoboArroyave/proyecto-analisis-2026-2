"""Puerto de resolución de cobertura mínima de auditoría."""

from collections.abc import Iterable, Mapping
from typing import Protocol

from auditoria.domain.audit_cover_result import AuditCoverResult


class AuditCoverSolver(Protocol):
    """Contrato intercambiable (LSP) para algoritmos exactos y heurísticos de auditoría."""

    @property
    def name(self) -> str:
        ...

    def solve(
        self,
        universe: Iterable[str],
        interactions: Mapping[str, Iterable[str]],
        *,
        record_trace: bool = False,
    ) -> AuditCoverResult:
        ...
