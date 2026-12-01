"""Pruebas unitarias de factibilidad, solvers de auditoría, LSP y cota H(d)."""

import math
import random

import pytest

from auditoria import (
    AuditComparator,
    AuditCoverSolver,
    BruteForceAuditSolver,
    FeasibilityChecker,
    GreedyAuditSolver,
    factibilidad,
    fuerza_bruta,
    greedy,
)
from ruta_optima.domain.acceleration_scenario import AccelerationScenario


def test_feasibility_checker_and_normalization() -> None:
    assert FeasibilityChecker.check(set(), {}) == (True, frozenset())
    assert FeasibilityChecker.check(
        {"R1", "R2"},
        {"E1": {"R1", "EXTRA"}, "E2": {"R2"}},
    ) == (True, frozenset())
    assert FeasibilityChecker.check(
        {"R1", "R2", "R3"},
        {"E1": {"R1", "EXTRA"}},
    ) == (False, frozenset({"R2", "R3"}))

    normalized = FeasibilityChecker.normalize({"R1"}, {"E1": {"R1", "EXTRA1", "EXTRA2"}})
    assert normalized == {"E1": frozenset({"R1"})}


@pytest.mark.parametrize("solver", [GreedyAuditSolver(), BruteForceAuditSolver()])
def test_solvers_lsp_edge_cases(solver: AuditCoverSolver) -> None:
    empty = solver.solve(set(), {})
    assert empty.feasible is True
    assert empty.stage_count == 0
    assert empty.selected_stages == ()
    assert empty.combinations_evaluated == 0

    infeasible = solver.solve({"R1", "R2", "R3"}, {"E1": {"R1"}})
    assert infeasible.feasible is False
    assert infeasible.stage_count == 0
    assert infeasible.combinations_evaluated == 0
    assert infeasible.uncovered_risks == ("R2", "R3")

    # E1 tiene riesgos fuera del universo; solo E2 cubre todo el universo en 1 paso
    filtered = solver.solve(
        {"R1", "R2"},
        {
            "E1": {"R1", "EXTRA1", "EXTRA2", "EXTRA3"},
            "E2": {"R1", "R2"},
        },
    )
    assert filtered.feasible is True
    assert filtered.stage_count == 1
    assert filtered.selected_stages == ("E2",)
    assert filtered.covered_risks == ("R1", "R2")


def test_convenience_functions_match_solvers() -> None:
    universe = {"R1", "R2", "R3"}
    interactions = {"E1": {"R1", "R2"}, "E2": {"R2", "R3"}}

    assert factibilidad(universe, interactions) is True
    assert greedy(universe, interactions).selected_stages == ("E1", "E2")
    assert fuerza_bruta(universe, interactions).selected_stages == ("E1", "E2")


def test_greedy_trace_and_deterministic_tie_breaking() -> None:
    universe = {"R1", "R2", "R3", "R4"}
    interactions = {
        "E_A": {"R1", "R2"},
        "E_B": {"R1", "R2"},
        "E_C": {"R3", "R4"},
    }
    result = GreedyAuditSolver().solve(universe, interactions, record_trace=True)

    assert result.feasible is True
    assert result.selected_stages == ("E_A", "E_C")
    assert len(result.trace) == 2
    assert result.trace[0].selected == "E_A"
    assert result.trace[0].newly_covered == ("R1", "R2")
    assert result.trace[0].total_covered_count == 2
    assert result.trace[0].remaining_count == 2
    assert result.trace[1].selected == "E_C"
    assert result.trace[1].remaining_count == 0


def test_harmonic_bound_holds_when_greedy_is_strictly_suboptimal() -> None:
    # Instancia donde el óptimo requiere 2 conjuntos (S_opt1, S_opt2),
    # pero Greedy elige primero S_trap (4 riesgos) y luego necesita 2 conjuntos más (SOL = 3).
    universe = {"R1", "R2", "R3", "R4", "R5", "R6"}
    interactions = {
        "S_trap": {"R1", "R2", "R4", "R5"},
        "S_opt1": {"R1", "R2", "R3"},
        "S_opt2": {"R4", "R5", "R6"},
    }

    comparison = AuditComparator(
        GreedyAuditSolver(),
        BruteForceAuditSolver(),
    ).compare(universe, interactions, scenario_name="suboptimal_case", record_trace=True)

    assert comparison.exact.stage_count == 2
    assert set(comparison.exact.selected_stages) == {"S_opt1", "S_opt2"}
    assert comparison.greedy.stage_count == 3
    assert comparison.max_coverage_per_stage_d == 4
    assert comparison.empirical_ratio == 1.5
    assert comparison.harmonic_bound_H_d == round(1 + 1 / 2 + 1 / 3 + 1 / 4, 6)
    assert comparison.respects_harmonic_bound is True


def test_harmonic_bound_across_25_random_feasible_instances() -> None:
    rng = random.Random(2026)
    comparator = AuditComparator(GreedyAuditSolver(), BruteForceAuditSolver())

    for idx in range(25):
        r = rng.randint(4, 10)
        n = rng.randint(4, 11)
        universe = {f"R{j}" for j in range(r)}

        interactions: dict[str, set[str]] = {}
        for i in range(n):
            k_items = rng.randint(1, max(2, r // 2))
            interactions[f"E{i}"] = set(rng.sample(sorted(universe), k_items))

        # Garantizar factibilidad agregando los riesgos faltantes a etapas distintas
        missing = universe.difference(*interactions.values())
        for j, risk in enumerate(sorted(missing)):
            interactions[f"E{j % n}"].add(risk)

        comparison = comparator.compare(
            universe,
            interactions,
            scenario_name=f"rand_{idx}",
        )
        assert comparison.greedy.feasible is True
        assert comparison.exact.feasible is True
        assert comparison.respects_harmonic_bound is True
        expected_h_r = sum(1.0 / m for m in range(1, r + 1))
        assert comparison.greedy.stage_count <= expected_h_r * comparison.exact.stage_count + 1e-12


def test_official_g3_audit_regression(official_scenario: AccelerationScenario) -> None:
    comparison = AuditComparator(
        GreedyAuditSolver(),
        BruteForceAuditSolver(),
    ).compare(
        official_scenario.risk_universe,
        official_scenario.audit_interactions,
        scenario_name=official_scenario.source_name,
        record_trace=True,
    )

    assert comparison.universe_size == 12
    assert comparison.candidate_stages == 20
    assert comparison.max_coverage_per_stage_d == 4
    assert math.isclose(comparison.harmonic_bound_H_d, 25 / 12, rel_tol=1e-6)
    assert comparison.empirical_ratio == 1.0
    assert comparison.respects_harmonic_bound is True
    assert comparison.greedy.selected_stages == ("E01", "E16", "E06", "E03")
    assert comparison.exact.selected_stages == ("E01", "E03", "E05", "E10")
    assert comparison.exact.combinations_evaluated == 1524
