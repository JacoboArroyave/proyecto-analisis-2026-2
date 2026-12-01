"""Fixtures compartidas para la suite de pruebas del Grupo 3."""

from pathlib import Path

import pytest

from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.infrastructure.json_scenario_reader import JsonScenarioReader

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OFFICIAL_SCENARIO_PATH = PROJECT_ROOT / "data" / "entrada_G3_mochila_20_nodos.json"


@pytest.fixture(scope="session")
def project_root() -> Path:
    """Devuelve la raíz del repositorio."""
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def official_scenario_path() -> Path:
    """Devuelve la ruta del escenario oficial G3."""
    return OFFICIAL_SCENARIO_PATH


@pytest.fixture(scope="session")
def official_scenario() -> AccelerationScenario:
    """Carga una sola vez la instancia oficial de prueba de la docente."""
    return JsonScenarioReader().read(OFFICIAL_SCENARIO_PATH)
