"""Solvers exacto y voraz para cobertura mínima de auditoría."""

from .brute_force_solver import BruteForceAuditSolver, fuerza_bruta
from .greedy_solver import GreedyAuditSolver, factibilidad, greedy

__all__ = [
    "BruteForceAuditSolver",
    "GreedyAuditSolver",
    "factibilidad",
    "fuerza_bruta",
    "greedy",
]
