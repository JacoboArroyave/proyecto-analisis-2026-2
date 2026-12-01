"""Objeto de dominio que representa una instancia completa del Subproyecto 3."""

from dataclasses import dataclass

from .flow_edge import FlowEdge
from .risk_category import RiskCategory
from .stage import Stage


@dataclass(frozen=True)
class AccelerationScenario:
    """Instancia unificada con etapas, presupuestos, flujo y categorías de riesgo."""

    stages: tuple[Stage, ...]
    budget: int
    joint_budget: int | None = None
    flow: tuple[FlowEdge, ...] = ()
    risk_categories: tuple[RiskCategory, ...] = ()
    source_name: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.stages, tuple):
            object.__setattr__(self, "stages", tuple(self.stages))
        if not isinstance(self.flow, tuple):
            object.__setattr__(self, "flow", tuple(self.flow))
        if not isinstance(self.risk_categories, tuple):
            object.__setattr__(self, "risk_categories", tuple(self.risk_categories))

        if isinstance(self.budget, bool) or not isinstance(self.budget, int) or self.budget < 0:
            raise ValueError("budget must be a non-negative integer")
        if self.joint_budget is not None and (
            isinstance(self.joint_budget, bool)
            or not isinstance(self.joint_budget, int)
            or self.joint_budget < 0
        ):
            raise ValueError("joint_budget must be a non-negative integer")

        stage_names: set[str] = set()
        for stage in self.stages:
            if stage.name in stage_names:
                raise ValueError(f"duplicate stage name: {stage.name}")
            stage_names.add(stage.name)

        risk_ids: set[str] = set()
        for risk in self.risk_categories:
            if risk.id in risk_ids:
                raise ValueError(f"duplicate risk category id: {risk.id}")
            risk_ids.add(risk.id)

        for edge in self.flow:
            if edge.source not in stage_names or edge.target not in stage_names:
                raise ValueError(
                    f"flow edge {edge.source} -> {edge.target} references unknown stage"
                )

    @property
    def risk_universe(self) -> frozenset[str]:
        """Conjunto de identificadores de categorías de riesgo del escenario."""
        return frozenset(risk.id for risk in self.risk_categories)

    @property
    def audit_interactions(self) -> dict[str, frozenset[str]]:
        """Mapa etapa -> riesgos cubiertos en auditoría completa."""
        return {stage.name: stage.complete_audit_risks for stage in self.stages}
