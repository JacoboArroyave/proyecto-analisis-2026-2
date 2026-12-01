"""Módulo de cobertura mínima de auditoría (Parte 2 y Variante 1 - Grupo 3)."""

from .domain import (
    AuditComparisonResult,
    AuditCoverResult,
    AuditTraceStep,
    WeightedAuditComparisonResult,
    WeightedAuditOption,
    WeightedAuditResult,
    WeightedAuditTraceStep,
)
from .ports import AuditCoverSolver, WeightedAuditSolver
from .services import (
    AuditComparator,
    FeasibilityChecker,
    WeightedAuditComparator,
    WeightedFeasibilityChecker,
)
from .solvers import (
    BruteForceAuditSolver,
    GreedyAuditSolver,
    WeightedBruteForceAuditSolver,
    WeightedGreedyAuditSolver,
    factibilidad,
    fuerza_bruta,
    greedy,
    weighted_fuerza_bruta,
    weighted_greedy,
)

__all__ = [
    "AuditComparator",
    "AuditComparisonResult",
    "AuditCoverResult",
    "AuditCoverSolver",
    "AuditTraceStep",
    "BruteForceAuditSolver",
    "FeasibilityChecker",
    "GreedyAuditSolver",
    "WeightedAuditComparator",
    "WeightedAuditComparisonResult",
    "WeightedAuditOption",
    "WeightedAuditResult",
    "WeightedAuditSolver",
    "WeightedAuditTraceStep",
    "WeightedBruteForceAuditSolver",
    "WeightedFeasibilityChecker",
    "WeightedGreedyAuditSolver",
    "factibilidad",
    "fuerza_bruta",
    "greedy",
    "weighted_fuerza_bruta",
    "weighted_greedy",
]
