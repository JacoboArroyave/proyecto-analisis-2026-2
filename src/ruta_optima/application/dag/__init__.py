"""Subpaquete de aceleración sobre grafos acíclicos dirigidos (Variante 3)."""

from .comparator import DagAccelerationComparator
from .critical_path_calculator import DagCriticalPathCalculator
from .exact_solver import DagExactAccelerationSolver
from .heuristic_solver import DagHeuristicAccelerationSolver

__all__ = [
    "DagAccelerationComparator",
    "DagCriticalPathCalculator",
    "DagExactAccelerationSolver",
    "DagHeuristicAccelerationSolver",
]
