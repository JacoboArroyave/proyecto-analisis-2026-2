"""Value object de dominio para una opción ponderada de auditoría por etapa."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class WeightedAuditOption:
    """Variación auditable de una etapa con costo explícito y riesgos cubiertos."""

    stage_id: str
    variation_id: str
    cost: int
    covered_risks: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        if not self.stage_id or not self.variation_id:
            raise ValueError("stage_id and variation_id cannot be empty")
        if isinstance(self.cost, bool) or not isinstance(self.cost, int) or self.cost < 0:
            raise ValueError("weighted audit option cost must be a non-negative integer")
        if isinstance(self.covered_risks, (str, bytes)):
            raise TypeError("covered_risks must be a collection of risk ids")
        if not isinstance(self.covered_risks, frozenset):
            object.__setattr__(self, "covered_risks", frozenset(self.covered_risks))

    @property
    def label(self) -> str:
        """Etiqueta legible etapa:variación."""
        return f"{self.stage_id}:{self.variation_id}"
