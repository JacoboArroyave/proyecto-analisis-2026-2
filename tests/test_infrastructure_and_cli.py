"""Pruebas unitarias de infraestructura, inyección de dependencias y CLI."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from auditoria import BruteForceAuditSolver, GreedyAuditSolver
from ruta_optima.application.null_logger import NullLogger
from ruta_optima.application.optimize_acceleration import OptimizeAcceleration
from ruta_optima.application.scenario_runner import ScenarioRunner
from ruta_optima.domain.acceleration_result import AccelerationResult
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.stage import Stage
from ruta_optima.infrastructure.file_result_exporter import FileResultExporter
from ruta_optima.infrastructure.json_scenario_reader import JsonScenarioReader
from ruta_optima.infrastructure.logging import configure_logging


def test_json_scenario_reader_official_and_simplified(
    tmp_path: Path,
    official_scenario_path: Path,
) -> None:
    official = JsonScenarioReader().read(official_scenario_path)
    assert len(official.stages) == 20
    assert len(official.flow) == 19
    assert len(official.risk_categories) == 12
    assert official.budget == 72
    assert official.joint_budget == 100
    assert all(len(stage.audit_variations) >= 1 for stage in official.stages)

    simplified_file = tmp_path / "simple.json"
    simplified_file.write_text(
        json.dumps(
            {
                "budget": 6,
                "joint_budget": 10,
                "risk_categories": [{"id": "R1", "name": "seguridad", "importance": 5}],
                "flow": [{"source": "A", "target": "B"}],
                "stages": [
                    {
                        "name": "A",
                        "duration": 10,
                        "cost": 3,
                        "reduction": 4,
                        "complete_audit_risks": ["R1"],
                        "audit_variations": [{"id": "parcial", "cost": 2, "covered_risks": ["R1"]}],
                    },
                    {"name": "B", "duration": 8, "cost": 3, "reduction": 2},
                ],
            }
        ),
        encoding="utf-8",
    )
    simplified = JsonScenarioReader().read(simplified_file)
    assert len(simplified.stages) == 2
    assert simplified.joint_budget == 10
    assert simplified.flow[0].source == "A"
    assert simplified.stages[0].audit_variations[0].cost == 2


@pytest.mark.parametrize(
    "payload",
    [
        {"parametros": {"numero_etapas": 2, "presupuesto_aceleracion_B": 5}, "etapas": []},
        {
            "parametros": {
                "numero_etapas": 0,
                "numero_categorias_riesgo": 2,
                "presupuesto_aceleracion_B": 5,
            },
            "etapas": [],
            "categorias_riesgo": [],
        },
        {"unexpected": True},
    ],
)
def test_json_scenario_reader_rejects_inconsistent_payloads(
    tmp_path: Path,
    payload: dict[str, object],
) -> None:
    bad_file = tmp_path / "bad.json"
    bad_file.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError):
        JsonScenarioReader().read(bad_file)


def test_logging_creates_unique_historical_files_and_controls_debug(tmp_path: Path) -> None:
    logger1 = configure_logging(tmp_path, enable_trace=False)
    logger1.debug("mensaje debug oculto")
    logger1.info("mensaje info visible")

    logger2 = configure_logging(tmp_path, enable_trace=True)
    logger2.debug("mensaje debug trazado")

    historical_logs = sorted(tmp_path.rglob("ruta_optima_*.log"))
    assert len(historical_logs) == 2

    first_content = historical_logs[0].read_text(encoding="utf-8")
    second_content = historical_logs[1].read_text(encoding="utf-8")
    assert "mensaje info visible" in first_content
    assert "mensaje debug oculto" not in first_content
    assert "mensaje debug trazado" in second_content
    assert "mensaje debug trazado" in (tmp_path / "last_ruta_optima.log").read_text(
        encoding="utf-8"
    )


def test_file_result_exporter_writes_all_evidences(
    tmp_path: Path,
    official_scenario: AccelerationScenario,
) -> None:
    out_dir = tmp_path / "evidencias"
    exporter = FileResultExporter(out_dir)

    runner = ScenarioRunner(
        reader=JsonScenarioReader(),
        acceleration_solver=OptimizeAcceleration(),
        greedy_solver=GreedyAuditSolver(),
        exact_solver=BruteForceAuditSolver(),
        exporter=exporter,
    )
    runner.run_scenario(official_scenario, mode="todo", record_trace=True)

    expected_files = [
        "entrada_G3_aceleracion.json",
        "entrada_G3_aceleracion_traza.json",
        "entrada_G3_auditoria_greedy.json",
        "entrada_G3_auditoria_fuerza_bruta.json",
        "entrada_G3_auditoria_comparativa.json",
        "comparativa_rendimiento.csv",
    ]
    for name in expected_files:
        assert (out_dir / name).exists(), f"Falta archivo exportado: {name}"

    greedy_data = json.loads((out_dir / "entrada_G3_auditoria_greedy.json").read_text())
    assert len(greedy_data["trace"]) == 4

    with (out_dir / "comparativa_rendimiento.csv").open(encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))
    assert len(rows) == 3


def test_scenario_runner_dip_with_fake_dependencies() -> None:
    class FakeReader:
        def read(self, source: Path) -> AccelerationScenario:
            return AccelerationScenario(
                stages=(
                    Stage("S1", 10, 4, 3, frozenset({"R1"})),
                    Stage("S2", 8, 3, 2, frozenset({"R2"})),
                ),
                budget=5,
                source_name=source.name,
            )

    class SpyExporter:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def export_acceleration(
            self,
            scenario: AccelerationScenario,
            result: AccelerationResult,
            execution_time_ms: float,
            *,
            include_full_trace: bool = False,
        ) -> tuple[Path, ...]:
            self.calls.append(f"accel:{include_full_trace}:{result.total_reduction}")
            return ()

        def export_audit(self, scenario: AccelerationScenario, result: object) -> tuple[Path, ...]:
            self.calls.append("audit")
            return ()

        def export_audit_comparison(
            self, scenario: AccelerationScenario, comparison: object
        ) -> tuple[Path, ...]:
            self.calls.append("comparison")
            return ()

    spy = SpyExporter()
    runner = ScenarioRunner(
        reader=FakeReader(),
        acceleration_solver=OptimizeAcceleration(),
        greedy_solver=GreedyAuditSolver(),
        exact_solver=BruteForceAuditSolver(),
        logger=NullLogger(),
        exporter=spy,
    )

    out = runner.run(Path("fake.json"), mode="aceleracion", full_output=True)
    assert out["total_reduction"] == 3
    assert list(out["dp_last_row"]) == [0, 0, 0, 2, 3, 3]
    assert spy.calls == ["accel:True:3"]

    with pytest.raises(ValueError, match="Modo no soportado"):
        runner.run(Path("fake.json"), mode="desconocido")


@pytest.mark.parametrize("mode", ["aceleracion", "auditoria"])
def test_cli_subprocess_emits_valid_json_on_stdout(
    tmp_path: Path,
    mode: str,
    project_root: Path,
    official_scenario_path: Path,
) -> None:
    log_dir = tmp_path / "cli_logs"
    proc = subprocess.run(
        [
            sys.executable,
            str(project_root / "src" / "main.py"),
            "--mode",
            mode,
            "--log-dir",
            str(log_dir),
            str(official_scenario_path),
        ],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=True,
    )

    payload = json.loads(proc.stdout)
    if mode == "aceleracion":
        assert payload["total_reduction"] == 55
        assert payload["total_duration"] == 446
    else:
        assert payload["respects_harmonic_bound"] is True
        assert payload["greedy"]["stage_count"] == 4
        assert payload["fuerza_bruta"]["stage_count"] == 4
