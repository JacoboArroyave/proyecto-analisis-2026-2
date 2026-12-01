"""Resultado comparativo entre algoritmo voraz y algoritmo exacto de auditoría."""

from dataclasses import dataclass

from .audit_cover_result import AuditCoverResult


@dataclass(frozen=True)
class AuditComparisonResult:
    """Consolida métricas empíricas y cotas armónicas H(d) y H(r)."""

    scenario: str
    universe_size: int
    candidate_stages: int
    max_coverage_per_stage_d: int
    harmonic_bound_H_d: float
    harmonic_bound_H_r: float
    empirical_ratio: float | None
    respects_harmonic_bound: bool | None
    greedy: AuditCoverResult
    exact: AuditCoverResult
