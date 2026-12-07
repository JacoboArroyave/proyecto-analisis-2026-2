"""Ejecuta la heurística DAG sobre data/variante_3.json (soporta base y reglas 1, 2 y 3)."""

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ruta_optima.application.dag.heuristic_solver import DagHeuristicAccelerationSolver
from ruta_optima.infrastructure.json_scenario_reader import JsonScenarioReader


def _format_result(scenario_name: str, label: str, result) -> dict:
    return {
        "scenario": scenario_name,
        "variant": label,
        "budget": result.budget,
        "algorithm": result.algorithm,
        "base_makespan": result.base_makespan,
        "final_makespan": result.final_makespan,
        "makespan_reduction": result.makespan_reduction,
        "total_cost": result.total_cost,
        "accelerated_stages": list(result.accelerated_stages),
        "base_critical_path": list(result.base_critical_path),
        "final_critical_path": list(result.final_critical_path),
        "execution_time_ms": result.execution_time_ms,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecuta heurística DAG sobre Variante 3.")
    parser.add_argument(
        "scenario",
        type=Path,
        nargs="?",
        default=ROOT_DIR / "data" / "variante_3.json",
        help="Ruta al escenario JSON (por defecto: data/variante_3.json)",
    )
    parser.add_argument(
        "--rule",
        choices=("base", "1", "2", "3", "all"),
        default="all",
        help="Regla individual a ejecutar (por defecto: all)",
    )
    args = parser.parse_args()

    scenario = JsonScenarioReader().read(args.scenario)
    solver = DagHeuristicAccelerationSolver()

    if args.rule == "all":
        rules: list[tuple[str, int | None]] = [
            ("base", None),
            ("regla_1", 1),
            ("regla_2", 2),
            ("regla_3", 3),
        ]
        payload = {
            label: _format_result(
                scenario.source_name,
                label,
                solver.solve(scenario.stages, scenario.flow, scenario.budget, rule=r),
            )
            for label, r in rules
        }
    else:
        r = None if args.rule == "base" else int(args.rule)
        label = "base" if r is None else f"regla_{r}"
        payload = _format_result(
            scenario.source_name,
            label,
            solver.solve(scenario.stages, scenario.flow, scenario.budget, rule=r),
        )

    print(json.dumps(payload, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
