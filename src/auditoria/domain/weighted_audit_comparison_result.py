"""Resultado comparativo de cobertura ponderada: voraz vs. exacto."""

from dataclasses import dataclass

from .weighted_audit_result import WeightedAuditResult


@dataclass(frozen=True)
class WeightedAuditComparisonResult:
    """Consolida sobrecosto, razón de aproximación y cota H(d) en cobertura ponderada."""

    scenario: str
    universe_size: int
    candidate_stages: int
    candidate_options: int
    max_coverage_per_option_d: int
    harmonic_bound_H_d: float
    harmonic_bound_H_r: float
    cost_ratio: float | None
    cost_excess: int | None
    respects_harmonic_bound: bool | None
    greedy: WeightedAuditResult
    exact: WeightedAuditResult
