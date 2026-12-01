"""Paso individual de trazabilidad para algoritmos de auditoría."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AuditTraceStep:
    """Representa una selección individual dentro del proceso de cobertura."""

    step: int
    selected: str
    newly_covered: tuple[str, ...]
    total_covered_count: int
    remaining_count: int
