"""Módulo de cobertura mínima de auditoría (Parte 2 - Grupo 3)."""

from .domain import AuditComparisonResult, AuditCoverResult, AuditTraceStep
from .ports import AuditCoverSolver
from .services import AuditComparator, FeasibilityChecker
from .solvers import (
    BruteForceAuditSolver,
    GreedyAuditSolver,
    factibilidad,
    fuerza_bruta,
    greedy,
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
    "factibilidad",
    "fuerza_bruta",
    "greedy",
]
