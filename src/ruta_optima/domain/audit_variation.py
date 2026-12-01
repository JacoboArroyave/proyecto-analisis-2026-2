"""Value object que representa una variación de auditoría en una etapa."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AuditVariation:
    """Opción de auditoría (ej. parcial o completa) con su costo y cobertura."""

    id: str
    cost: int
    covered_risks: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("audit variation id cannot be empty")
        if isinstance(self.cost, bool) or not isinstance(self.cost, int) or self.cost < 0:
            raise ValueError("audit variation cost must be a non-negative integer")
        if isinstance(self.covered_risks, (str, bytes)):
            raise TypeError("covered_risks must be a collection of risk ids")
        if not isinstance(self.covered_risks, frozenset):
            object.__setattr__(self, "covered_risks", frozenset(self.covered_risks))
