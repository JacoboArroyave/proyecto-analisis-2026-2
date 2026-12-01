"""Entidad de dominio que representa una categoría de riesgo."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RiskCategory:
    """Categoría de riesgo con identificador, nombre e importancia."""

    id: str
    name: str
    importance: int = 1

    def __post_init__(self) -> None:
        if not self.id or not self.name:
            raise ValueError("risk category id and name cannot be empty")
        if (
            isinstance(self.importance, bool)
            or not isinstance(self.importance, int)
            or self.importance < 0
        ):
            raise ValueError("importance must be a non-negative integer")
