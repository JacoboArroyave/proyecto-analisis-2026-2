"""Pruebas unitarias de la Variante 1: Cobertura ponderada por costo (Weighted Set Cover)."""

import random
from dataclasses import FrozenInstanceError

import pytest

from auditoria import (
    WeightedAuditComparator,
    WeightedAuditOption,
    WeightedAuditSolver,
    WeightedBruteForceAuditSolver,
    WeightedFeasibilityChecker,
    WeightedGreedyAuditSolver,
    weighted_fuerza_bruta,
    weighted_greedy,
)
from ruta_optima.domain.acceleration_scenario import AccelerationScenario


def test_weighted_audit_option_invariants() -> None:
    opt = WeightedAuditOption("E01", "parcial", 3, ["R01", "R02"])  # type: ignore[arg-type]
    assert opt.label == "E01:parcial"
    assert opt.covered_risks == frozenset({"R01", "R02"})

    with pytest.raises(FrozenInstanceError):
        opt.cost = 5  # type: ignore[misc]

    for bad_kwargs in (
        {"stage_id": "", "variation_id": "parcial", "cost": 1},
        {"stage_id": "E01", "variation_id": "", "cost": 1},
        {"stage_id": "E01", "variation_id": "parcial", "cost": -1},
        {"stage_id": "E01", "variation_id": "parcial", "cost": True},
    ):
        with pytest.raises(ValueError):
            WeightedAuditOption(**bad_kwargs)  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        WeightedAuditOption("E01", "parcial", 3, covered_risks="R01")  # type: ignore[arg-type]


def test_weighted_feasibility_checker_and_duplicates() -> None:
    opts = [
        WeightedAuditOption("E01", "parcial", 3, frozenset({"R01", "EXTRA"})),
        WeightedAuditOption("E02", "completa", 5, frozenset({"R02"})),
    ]
    assert WeightedFeasibilityChecker.check({"R01", "R02"}, opts) == (True, frozenset())
    assert WeightedFeasibilityChecker.check({"R01", "R02", "R03"}, opts) == (
        False,
        frozenset({"R03"}),
    )
    assert WeightedFeasibilityChecker.check(set(), opts) == (True, frozenset())

    dup_opts = [
        WeightedAuditOption("E01", "parcial", 3, frozenset({"R01"})),
        WeightedAuditOption("E01", "parcial", 4, frozenset({"R02"})),
    ]
    with pytest.raises(ValueError, match="duplicate audit variation"):
        WeightedFeasibilityChecker.group_by_stage({"R01", "R02"}, dup_opts)


@pytest.mark.parametrize(
    "solver", [WeightedGreedyAuditSolver(), WeightedBruteForceAuditSolver()]
)
def test_weighted_solvers_lsp_edge_cases(solver: WeightedAuditSolver) -> None:
    empty = solver.solve(set(), ())
    assert empty.feasible is True
    assert empty.total_cost == 0
    assert empty.selected_options == ()
    assert empty.nodes_evaluated == 0

    infeasible = solver.solve(
        {"R01", "R02", "R03"},
        [WeightedAuditOption("E01", "completa", 4, frozenset({"R01"}))],
    )
    assert infeasible.feasible is False
    assert infeasible.nodes_evaluated == 0
    assert infeasible.uncovered_risks == ("R02", "R03")

    # E01 tiene muchos riesgos fuera del universo; solo E02 es útil y más barato.
    filtered = solver.solve(
        {"R01", "R02"},
        [
            WeightedAuditOption(
                "E01", "completa", 10, frozenset({"R01", "EXTRA1", "EXTRA2", "EXTRA3"})
            ),
            WeightedAuditOption("E02", "completa", 4, frozenset({"R01", "R02"})),
        ],
    )
    assert filtered.feasible is True
    assert filtered.total_cost == 4
    assert len(filtered.selected_options) == 1
    assert filtered.selected_options[0].stage_id == "E02"
    assert filtered.covered_risks == ("R01", "R02")


def test_weighted_greedy_supports_stage_upgrade_and_trace() -> None:
    # E01 parcial (costo 2, R1+R2 -> razón 1.0) se selecciona primero;
    # luego E01 completa (costo 6, R1+R2+R3 -> delta=4 para R3) es mejor que E02 (costo 10 para R3).
    universe = {"R1", "R2", "R3"}
    options = [
        WeightedAuditOption("E01", "parcial", 2, frozenset({"R1", "R2"})),
        WeightedAuditOption("E01", "completa", 6, frozenset({"R1", "R2", "R3"})),
        WeightedAuditOption("E02", "completa", 10, frozenset({"R3"})),
    ]
    res = weighted_greedy(universe, options, record_trace=True)

    assert res.feasible is True
    assert res.total_cost == 6
    assert res.selected_count == 1
    assert len({opt.stage_id for opt in res.selected_options}) == len(res.selected_options)
    assert res.selected_options[0].label == "E01:completa"
    assert len(res.trace) == 2
    assert res.trace[0].action == "select"
    assert res.trace[1].action == "upgrade"
    assert res.trace[1].marginal_cost == 4
    assert res.trace[1].cumulative_cost == 6
    assert res.trace[1].remaining_count == 0

    exact = weighted_fuerza_bruta(universe, options)
    assert exact.total_cost == 6


def test_weighted_harmonic_bound_across_20_random_instances() -> None:
    rng = random.Random(202603)
    comparator = WeightedAuditComparator(
        WeightedGreedyAuditSolver(), WeightedBruteForceAuditSolver()
    )

    for idx in range(20):
        r = rng.randint(4, 9)
        n = rng.randint(4, 10)
        universe = [f"R{j}" for j in range(r)]
        options: list[WeightedAuditOption] = []

        # Construir variaciones anidadas parcial <= completa por etapa
        stage_complete_sets: list[set[str]] = []
        for i in range(n):
            complete_set = set(rng.sample(universe, rng.randint(1, max(2, r // 2))))
            stage_complete_sets.append(complete_set)

        missing = set(universe).difference(*stage_complete_sets)
        for j, risk in enumerate(sorted(missing)):
            stage_complete_sets[j % n].add(risk)

        for i, complete_set in enumerate(stage_complete_sets):
            complete_cost = rng.randint(4, 15)
            if len(complete_set) >= 2 and rng.random() < 0.6:
                partial_set = set(rng.sample(sorted(complete_set), len(complete_set) // 2))
                partial_cost = rng.randint(1, complete_cost)
                options.append(
                    WeightedAuditOption(
                        f"E{i}", "parcial", partial_cost, frozenset(partial_set)
                    )
                )
            options.append(
                WeightedAuditOption(
                    f"E{i}", "completa", complete_cost, frozenset(complete_set)
                )
            )

        comparison = comparator.compare(
            universe, options, scenario_name=f"w_rand_{idx}"
        )
        assert comparison.exact.feasible is True
        assert comparison.greedy.feasible is True
        assert len({o.stage_id for o in comparison.exact.selected_options}) == len(
            comparison.exact.selected_options
        )
        assert len({o.stage_id for o in comparison.greedy.selected_options}) == len(
            comparison.greedy.selected_options
        )
        assert comparison.exact.total_cost <= comparison.greedy.total_cost
        assert comparison.respects_harmonic_bound is True


def test_official_g3_weighted_audit_regression(
    official_scenario: AccelerationScenario,
) -> None:
    options = [
        WeightedAuditOption(
            stage_id=stage.name,
            variation_id=var.id,
            cost=var.cost,
            covered_risks=var.covered_risks,
        )
        for stage in official_scenario.stages
        for var in stage.audit_variations
    ]
    comparison = WeightedAuditComparator(
        WeightedGreedyAuditSolver(), WeightedBruteForceAuditSolver()
    ).compare(
        official_scenario.risk_universe,
        options,
        scenario_name=official_scenario.source_name,
        record_trace=True,
    )

    assert comparison.candidate_stages == 20
    assert comparison.candidate_options == 35
    assert comparison.exact.total_cost == 24
    assert comparison.greedy.total_cost == 26
    assert comparison.cost_excess == 2
    assert comparison.respects_harmonic_bound is True
    assert len(comparison.greedy.trace) > 0
