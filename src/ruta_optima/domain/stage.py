"""Entidad de una etapa de la cadena."""

from dataclasses import dataclass, field

from .audit_variation import AuditVariation


@dataclass(frozen=True)
class Stage:
    """Etapa de la cadena que puede acelerarse una sola vez y auditarse."""

    name: str
    duration: int
    cost: int
    reduction: int
    complete_audit_risks: frozenset[str] = field(default_factory=frozenset)
    audit_variations: tuple[AuditVariation, ...] = ()

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("stage name cannot be empty")
        for value in (self.duration, self.cost, self.reduction):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError("duration, cost and reduction must be non-negative integers")
        if self.reduction > self.duration:
            raise ValueError("reduction cannot exceed duration")
        if isinstance(self.complete_audit_risks, (str, bytes)):
            raise TypeError("complete_audit_risks must be a collection of risk ids")
        if not isinstance(self.complete_audit_risks, frozenset):
            object.__setattr__(
                self, "complete_audit_risks", frozenset(self.complete_audit_risks)
            )
        if not isinstance(self.audit_variations, tuple):
            object.__setattr__(self, "audit_variations", tuple(self.audit_variations))
