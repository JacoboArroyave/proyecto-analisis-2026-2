"""Value object que representa una arista dirigida de precedencia en el flujo."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FlowEdge:
    """Arista dirigida desde una etapa origen hacia una etapa destino."""

    source: str
    target: str

    def __post_init__(self) -> None:
        if not self.source or not self.target:
            raise ValueError("flow edge source and target cannot be empty")
        if self.source == self.target:
            raise ValueError("flow edge cannot be a self-loop")
