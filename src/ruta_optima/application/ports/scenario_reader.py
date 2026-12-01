"""Puerto de lectura de escenarios del Subproyecto 3."""

from pathlib import Path
from typing import Protocol

from ruta_optima.domain.acceleration_scenario import AccelerationScenario


class ScenarioReader(Protocol):
    """Contrato para leer un escenario sin acoplarse a su formato de origen."""

    def read(self, source: Path) -> AccelerationScenario:
        ...
