"""Punto de entrada y raíz de composición CLI del Subproyecto 3 (Grupo 3)."""

import argparse
import json
import sys
from pathlib import Path

# Asegurar que src/ esté en sys.path al ejecutar como script directo
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from auditoria.services.audit_comparator import AuditComparator
from auditoria.services.weighted_audit_comparator import WeightedAuditComparator
from auditoria.solvers.brute_force_solver import BruteForceAuditSolver
from auditoria.solvers.greedy_solver import GreedyAuditSolver
from auditoria.solvers.weighted_brute_force_solver import WeightedBruteForceAuditSolver
from auditoria.solvers.weighted_greedy_solver import WeightedGreedyAuditSolver
from ruta_optima.application.dag.comparator import DagAccelerationComparator
from ruta_optima.application.dag.exact_solver import DagExactAccelerationSolver
from ruta_optima.application.dag.heuristic_solver import (
    DagHeuristicAccelerationSolver,
)
from ruta_optima.application.optimize_acceleration import OptimizeAcceleration
from ruta_optima.application.optimize_joint_budget import OptimizeJointBudget
from ruta_optima.application.scenario_runner import ScenarioRunner
from ruta_optima.constants.base import DEFAULT_LOG_DIRECTORY, DEFAULT_SCENARIO_PATH
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.infrastructure.file_result_exporter import FileResultExporter
from ruta_optima.infrastructure.json_scenario_reader import JsonScenarioReader
from ruta_optima.infrastructure.logging import configure_logging

MODES = (
    "aceleracion",
    "auditoria-greedy",
    "auditoria-fuerza-bruta",
    "auditoria",
    "todo",
    "variante1",
    "variante2",
    "variante3",
    "variantes",
)


def _print_menu() -> None:
    print("\n================ ADA - MENÚ PRINCIPAL ================", file=sys.stderr)
    print("1. Optimización estándar (Parte 1: Mochila DP)", file=sys.stderr)
    print("2. Auditoría Greedy / Voraz (Parte 2)", file=sys.stderr)
    print("3. Auditoría Fuerza Bruta (Parte 2)", file=sys.stderr)
    print("4. Auditoría Comparativa + Cota H(d) (Parte 2)", file=sys.stderr)
    print("5. Ejecutar Todo Base (Parte 1 + Parte 2)", file=sys.stderr)
    print("6. Variante 1: Cobertura Ponderada por Costo", file=sys.stderr)
    print("7. Variante 2: Presupuesto Conjunto (Aceleración + Auditoría)", file=sys.stderr)
    print("8. Variante 3: Etapas en Paralelo (DAG Exacto vs. Heurística)", file=sys.stderr)
    print("9. Ejecutar Todas las Variantes (1, 2 y 3)", file=sys.stderr)
    print("0. Salir", file=sys.stderr)
    print("======================================================", file=sys.stderr)


def _run_interactive_menu(
    runner: ScenarioRunner,
    scenario: AccelerationScenario,
    args: argparse.Namespace,
) -> None:
    option_to_mode = {
        "1": "aceleracion",
        "2": "auditoria-greedy",
        "3": "auditoria-fuerza-bruta",
        "4": "auditoria",
        "5": "todo",
        "6": "variante1",
        "7": "variante2",
        "8": "variante3",
        "9": "variantes",
    }
    while True:
        _print_menu()
        option = input("Seleccione una opción (0-9): ").strip()
        if option == "0":
            print("Saliendo del programa...", file=sys.stderr)
            break
        mode = option_to_mode.get(option)
        if mode is None:
            print("Opción inválida. Elija entre 0 y 9.", file=sys.stderr)
            continue
        payload = runner.run_scenario(
            scenario,
            mode=mode,
            record_trace=args.trace,
            full_output=args.full_output,
            log_dir=args.log_dir,
        )
        print(json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False))


def build_parser() -> argparse.ArgumentParser:
    """Construye el parser de argumentos de la CLI."""
    parser = argparse.ArgumentParser(
        description="Subproyecto 3 (Grupo 3): Ruta crítica con aceleración bajo presupuesto y cobertura mínima de auditoría",
    )
    parser.add_argument(
        "scenario",
        type=Path,
        nargs="?",
        default=DEFAULT_SCENARIO_PATH,
        help="Ruta al escenario JSON (por defecto: entrada oficial G3)",
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=MODES,
        default="aceleracion",
        help="Modo de ejecución no interactivo (por defecto: aceleracion)",
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=DEFAULT_LOG_DIRECTORY,
        help="Directorio de logs (por defecto: logs)",
    )
    parser.add_argument(
        "--trace",
        action="store_true",
        help="Habilita logging DEBUG y recolección de trazas detalladas",
    )
    parser.add_argument(
        "--full-output",
        action="store_true",
        help="Imprime también la traza completa y dp_last_row en la salida JSON",
    )
    parser.add_argument(
        "--save-results",
        type=Path,
        default=None,
        help="Directorio opcional donde exportar evidencias JSON y CSV",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Abre el menú interactivo opcional usando los parámetros cargados",
    )
    return parser


def build_runner(args: argparse.Namespace) -> ScenarioRunner:
    """Ensambla las dependencias concretas e inyecta abstracciones en ScenarioRunner."""
    enable_trace = bool(args.trace or args.full_output)
    logger = configure_logging(args.log_dir, enable_trace=enable_trace)
    acceleration_solver = OptimizeAcceleration(logger)
    greedy_solver = GreedyAuditSolver()
    exact_solver = BruteForceAuditSolver()
    weighted_greedy = WeightedGreedyAuditSolver()
    weighted_exact = WeightedBruteForceAuditSolver()
    dag_exact = DagExactAccelerationSolver()
    dag_heuristic = DagHeuristicAccelerationSolver()

    exporter = (
        FileResultExporter(args.save_results)
        if args.save_results is not None
        else None
    )
    return ScenarioRunner(
        reader=JsonScenarioReader(logger),
        acceleration_solver=acceleration_solver,
        greedy_solver=greedy_solver,
        exact_solver=exact_solver,
        comparator=AuditComparator(greedy_solver, exact_solver),
        logger=logger,
        exporter=exporter,
        weighted_comparator=WeightedAuditComparator(weighted_greedy, weighted_exact),
        joint_budget_solver=OptimizeJointBudget(
            acceleration_solver=acceleration_solver,
            exact_audit_solver=weighted_exact,
            greedy_audit_solver=weighted_greedy,
            logger=logger,
        ),
        dag_comparator=DagAccelerationComparator(dag_exact, dag_heuristic),
    )


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    runner = build_runner(args)
    scenario = runner.load_scenario(args.scenario)

    if args.interactive:
        _run_interactive_menu(runner, scenario, args)
        return

    payload = runner.run_scenario(
        scenario,
        mode=args.mode,
        record_trace=args.trace,
        full_output=args.full_output,
        log_dir=args.log_dir,
    )
    print(json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
