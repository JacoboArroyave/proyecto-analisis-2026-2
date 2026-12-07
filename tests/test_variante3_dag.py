"""Pruebas unitarias de la Variante 3: Etapas en paralelo (DAG) y contraejemplo."""

import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

from ruta_optima.application.dag import (
    DagAccelerationComparator,
    DagCriticalPathCalculator,
    DagExactAccelerationSolver,
    DagHeuristicAccelerationSolver,
)
from ruta_optima.application.ports import DagAccelerationSolver
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.flow_edge import FlowEdge
from ruta_optima.domain.stage import Stage
from ruta_optima.infrastructure.json_scenario_reader import JsonScenarioReader


def test_critical_path_calculator_dag_cycle_and_empty() -> None:
    empty_cp = DagCriticalPathCalculator.compute([], [])
    assert empty_cp.makespan == 0
    assert empty_cp.critical_path == ()

    # Grafo paralelo diamante: S(4) -> A(5) / B(2) -> T(3) => S->A->T = 12
    stages = [
        Stage("S", duration=4, cost=1, reduction=1),
        Stage("A", duration=5, cost=1, reduction=2),
        Stage("B", duration=2, cost=1, reduction=1),
        Stage("T", duration=3, cost=1, reduction=1),
    ]
    flow = [
        FlowEdge("S", "A"),
        FlowEdge("S", "B"),
        FlowEdge("A", "T"),
        FlowEdge("B", "T"),
    ]
    cp = DagCriticalPathCalculator.compute(stages, flow)
    assert cp.makespan == 12
    assert cp.critical_path == ("S", "A", "T")

    cp_acc = DagCriticalPathCalculator.compute(stages, flow, accelerated=frozenset({"A"}))
    assert cp_acc.makespan == 10
    assert cp_acc.critical_path == ("S", "A", "T")

    # Ciclo detectado en O(n + m)
    cyclic_flow = [FlowEdge("S", "A"), FlowEdge("A", "T"), FlowEdge("T", "S")]
    with pytest.raises(ValueError, match="cycle"):
        DagCriticalPathCalculator.topological_sort(stages, cyclic_flow)

    with pytest.raises(ValueError, match="unknown stage"):
        DagCriticalPathCalculator.topological_sort(stages, [FlowEdge("S", "MISSING")])


@pytest.mark.parametrize(
    "solver", [DagExactAccelerationSolver(), DagHeuristicAccelerationSolver()]
)
def test_dag_solvers_lsp_edge_cases(solver: DagAccelerationSolver) -> None:
    empty = solver.solve([], [], budget=10, record_trace=True)
    assert empty.base_makespan == 0
    assert empty.final_makespan == 0
    assert empty.accelerated_stages == ()

    stages = [
        Stage("S", duration=5, cost=0, reduction=2),
        Stage("T", duration=6, cost=4, reduction=3),
    ]
    flow = [FlowEdge("S", "T")]

    zero_budget = solver.solve(stages, flow, budget=0, record_trace=True)
    assert zero_budget.base_makespan == 11
    assert zero_budget.final_makespan == 9
    assert zero_budget.total_cost == 0
    assert zero_budget.accelerated_stages == ("S",)
    if solver.name == "dag_heuristica":
        assert len(zero_budget.trace) == 1
        assert zero_budget.trace[0].ratio_d_over_c is None

    for bad_budget in (-1, True, False):
        with pytest.raises(ValueError, match="budget"):
            solver.solve(stages, flow, budget=bad_budget)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="cycle"):
        solver.solve(stages, [FlowEdge("S", "T"), FlowEdge("T", "S")], budget=5)


def test_dag_counterexample_where_heuristic_is_suboptimal(
    project_root: Path,
) -> None:
    counterexample_path = project_root / "data" / "ejemplo_dag_contraejemplo.json"
    scenario = JsonScenarioReader().read(counterexample_path)

    comparison = DagAccelerationComparator(
        DagExactAccelerationSolver(),
        DagHeuristicAccelerationSolver(),
    ).compare(
        scenario.stages,
        scenario.flow,
        scenario.budget,
        scenario_name=scenario.source_name,
        record_trace=True,
    )

    assert comparison.exact.base_makespan == 22
    assert comparison.exact.final_makespan == 17
    assert comparison.exact.makespan_reduction == 5
    assert comparison.exact.accelerated_stages == ("S",)

    assert comparison.heuristic.final_makespan == 22
    assert comparison.heuristic.makespan_reduction == 0
    assert comparison.heuristic.accelerated_stages == ("A",)
    assert comparison.heuristic.final_critical_path == ("S", "B", "T")
    assert len(comparison.heuristic.trace) == 1

    assert comparison.makespan_gap == 5
    assert comparison.reduction_gap == 5
    assert comparison.heuristic_is_optimal is False


def test_critical_path_tiebreak_is_lexicographically_smallest() -> None:
    # Dos rutas críticas de igual duración (15):
    #   A -> Z -> D (5 + 5 + 5 = 15) vs B -> C -> D (5 + 5 + 5 = 15)
    # Aunque B->C->D se inserte primero y 'C' < 'Z', lexicográficamente ('A', 'Z', 'D') < ('B', 'C', 'D').
    stages = [
        Stage("B", duration=5, cost=2, reduction=1),
        Stage("C", duration=5, cost=2, reduction=1),
        Stage("A", duration=5, cost=2, reduction=1),
        Stage("Z", duration=5, cost=2, reduction=1),
        Stage("D", duration=5, cost=2, reduction=1),
    ]
    flow = [
        FlowEdge("B", "C"),
        FlowEdge("C", "D"),
        FlowEdge("A", "Z"),
        FlowEdge("Z", "D"),
    ]
    cp = DagCriticalPathCalculator.compute(stages, flow)
    assert cp.makespan == 15
    assert cp.critical_path == ("A", "Z", "D")


def test_heuristic_tiebreak_ratio_then_reduction_then_stage_index() -> None:
    # Misma razón d/c = 2.0 y misma reducción d = 4, pero 'E_FIRST' tiene índice 0 en stages
    # aunque en la ruta crítica aparezca después de 'E_SECOND' (índice 1): E_SECOND -> E_FIRST.
    stages = [
        Stage("E_FIRST", duration=10, cost=2, reduction=4),
        Stage("E_SECOND", duration=10, cost=2, reduction=4),
    ]
    flow = [FlowEdge("E_SECOND", "E_FIRST")]
    res = DagHeuristicAccelerationSolver().solve(stages, flow, budget=2, record_trace=True)
    assert res.accelerated_stages == ("E_FIRST",)
    assert res.final_makespan == 16

    # Misma razón d/c = 2.0, pero 'BIGGER_D' tiene mayor d_i (6 > 4) -> debe ganar aunque tenga mayor índice.
    stages2 = [
        Stage("SMALL_D", duration=10, cost=2, reduction=4),
        Stage("BIGGER_D", duration=10, cost=3, reduction=6),
    ]
    flow2 = [FlowEdge("SMALL_D", "BIGGER_D")]
    res2 = DagHeuristicAccelerationSolver().solve(stages2, flow2, budget=3, record_trace=True)
    assert res2.accelerated_stages == ("BIGGER_D",)
    assert res2.final_makespan == 14


def test_dag_official_chain_matches_knapsack_optimum(
    official_scenario: AccelerationScenario,
) -> None:
    cp = DagCriticalPathCalculator.compute(
        official_scenario.stages, official_scenario.flow
    )
    assert cp.makespan == 501
    assert len(cp.critical_path) == 20

    comparison = DagAccelerationComparator(
        DagExactAccelerationSolver(),
        DagHeuristicAccelerationSolver(),
    ).compare(
        official_scenario.stages,
        official_scenario.flow,
        official_scenario.budget,
        scenario_name=official_scenario.source_name,
        record_trace=True,
    )

    assert comparison.exact.final_makespan == 446
    assert comparison.exact.makespan_reduction == 55
    assert comparison.exact.total_cost == 72
    assert comparison.heuristic.final_makespan == 446
    assert comparison.heuristic_is_optimal is True


def test_dag_exact_always_dominates_heuristic_across_10_random_dags() -> None:
    rng = random.Random(202604)
    comparator = DagAccelerationComparator(
        DagExactAccelerationSolver(), DagHeuristicAccelerationSolver()
    )

    for idx in range(10):
        n = rng.randint(4, 8)
        stages = []
        for i in range(n):
            dur = rng.randint(4, 20)
            red = rng.randint(1, dur - 1)
            cost = rng.randint(1, 10)
            stages.append(Stage(f"N{i}", dur, cost, red))

        edges = []
        for i in range(n):
            for j in range(i + 1, n):
                if rng.random() < 0.45:
                    edges.append(FlowEdge(f"N{i}", f"N{j}"))
        if not edges:
            edges.append(FlowEdge("N0", f"N{n - 1}"))

        budget = rng.randint(3, 18)
        comparison = comparator.compare(
            stages, edges, budget, scenario_name=f"dag_{idx}"
        )
        assert comparison.exact.final_makespan <= comparison.heuristic.final_makespan
        assert comparison.exact.total_cost <= budget
        assert comparison.heuristic.total_cost <= budget

        check_exact = DagCriticalPathCalculator.compute(
            stages, edges, accelerated=frozenset(comparison.exact.accelerated_stages)
        )
        assert check_exact.makespan == comparison.exact.final_makespan


@pytest.mark.parametrize("mode", ["variante1", "variante2", "variante3", "variantes"])
def test_cli_variants_emit_strict_json_and_export_results(
    tmp_path: Path,
    mode: str,
    project_root: Path,
    official_scenario_path: Path,
) -> None:
    log_dir = tmp_path / "logs"
    save_dir = tmp_path / "resultados_v"
    proc = subprocess.run(
        [
            sys.executable,
            str(project_root / "src" / "main.py"),
            "--mode",
            mode,
            "--log-dir",
            str(log_dir),
            "--save-results",
            str(save_dir),
            str(official_scenario_path),
        ],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)

    if mode == "variante1":
        assert payload["exacto"]["total_cost"] == 24
        assert payload["greedy"]["total_cost"] == 26
        assert (save_dir / "entrada_G3_variante1_auditoria_ponderada.json").exists()
    elif mode == "variante2":
        assert payload["exact"]["acceleration_reduction"] == 58
        assert payload["approximate"]["acceleration_reduction"] == 56
        assert (save_dir / "entrada_G3_variante2_presupuesto_conjunto.json").exists()
    elif mode == "variante3":
        assert payload["exacto"]["final_makespan"] == 446
        assert payload["heuristic_is_optimal"] is True
        assert (save_dir / "entrada_G3_variante3_dag.json").exists()
    else:
        assert "variante_1_auditoria_ponderada" in payload
        assert "variante_2_presupuesto_conjunto" in payload
        assert "variante_3_dag" in payload
        assert (save_dir / "comparativa_rendimiento.csv").exists()


def test_dag_heuristic_individual_rules_respect_budget_and_makespan(
    project_root: Path,
) -> None:
    scenario = JsonScenarioReader().read(project_root / "data" / "variante_3.json")
    solver = DagHeuristicAccelerationSolver()

    base = solver.solve(scenario.stages, scenario.flow, scenario.budget)
    r1 = solver.solve(scenario.stages, scenario.flow, scenario.budget, rule=1)
    r2 = solver.solve(scenario.stages, scenario.flow, scenario.budget, rule=2)
    r3 = solver.solve(scenario.stages, scenario.flow, scenario.budget, rule=3)

    assert r1.final_makespan <= base.final_makespan
    assert r2.final_makespan <= base.final_makespan
    for res in (r1, r2, r3):
        assert res.total_cost <= scenario.budget
        cp = DagCriticalPathCalculator.compute(
            scenario.stages, scenario.flow, accelerated=frozenset(res.accelerated_stages)
        )
        assert cp.makespan == res.final_makespan
