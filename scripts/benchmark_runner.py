#!/usr/bin/env python3
"""Módulo de benchmarks reproducibles con semillas fijas para ADAG 2026-B (Grupo 3).

Genera instancias sintéticas con al menos 5 tamaños crecientes para:
- Parte 1: DP de aceleración O(n * B) (variando n, variando B y escalado conjunto).
- Parte 2: Cobertura mínima de auditoría voraz O(n * r * min(n, r)) vs. fuerza bruta.
- Variante 1: Cobertura ponderada por costo (WeightedGreedy vs. WeightedExact + H(d)).
- Variante 2: Presupuesto conjunto (barrido oficial y sintético, sobrecosto y pérdida).
- Variante 3: Etapas en paralelo DAG (ruta crítica O(n+m), heurística O(n(n+m)), exacto O(2^n(n+m))).
"""

from __future__ import annotations

import argparse
import csv
import random
import statistics
import sys
from collections.abc import Callable
from pathlib import Path
from time import perf_counter
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from auditoria import (
    AuditComparator,
    BruteForceAuditSolver,
    GreedyAuditSolver,
    WeightedAuditComparator,
    WeightedAuditOption,
    WeightedBruteForceAuditSolver,
    WeightedGreedyAuditSolver,
)
from ruta_optima import (
    AccelerationScenario,
    FlowEdge,
    OptimizeAcceleration,
    OptimizeJointBudget,
    RiskCategory,
    Stage,
)
from ruta_optima.application import NullLogger
from ruta_optima.application.dag import (
    DagAccelerationComparator,
    DagCriticalPathCalculator,
    DagExactAccelerationSolver,
    DagHeuristicAccelerationSolver,
)
from ruta_optima.infrastructure.json_scenario_reader import JsonScenarioReader

OFFICIAL_SCENARIO_PATH = PROJECT_ROOT / "data" / "entrada_G3_mochila_20_nodos.json"
DEFAULT_BENCHMARK_DIR = PROJECT_ROOT / "resultados" / "benchmarks"


def _measure_ms(fn: Callable[[], Any], reps: int) -> tuple[float, float, Any]:
    """Ejecuta un warm-up y mide reps corridas con perf_counter() en milisegundos."""
    result = fn()
    samples: list[float] = []
    for _ in range(reps):
        t0 = perf_counter()
        result = fn()
        samples.append((perf_counter() - t0) * 1000.0)
    mean_ms = statistics.mean(samples)
    std_ms = statistics.stdev(samples) if len(samples) > 1 else 0.0
    return round(mean_ms, 6), round(std_ms, 6), result


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open(mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _generate_stages(rng: random.Random, n: int) -> list[Stage]:
    stages: list[Stage] = []
    for idx in range(n):
        duration = rng.randint(12, 40)
        reduction = rng.randint(2, max(2, duration // 2))
        cost = rng.randint(3, 20)
        stages.append(Stage(f"E{idx:03d}", duration=duration, cost=cost, reduction=reduction))
    return stages


def _generate_set_cover_instance(
    rng: random.Random,
    n: int,
    r: int,
    *,
    min_cov: int = 2,
    max_cov: int = 5,
) -> tuple[list[str], dict[str, frozenset[str]]]:
    universe = [f"R{j:03d}" for j in range(r)]
    upper = min(r, max(min_cov, max_cov))
    lower = min(min_cov, upper)
    raw_sets: list[set[str]] = [
        set(rng.sample(universe, rng.randint(lower, upper))) for _ in range(n)
    ]
    missing = set(universe).difference(*raw_sets)
    for idx, risk in enumerate(sorted(missing)):
        raw_sets[idx % n].add(risk)
    interactions = {f"E{i:03d}": frozenset(s) for i, s in enumerate(raw_sets)}
    return universe, interactions


def _generate_weighted_options(
    rng: random.Random,
    n: int,
    r: int,
    *,
    min_cov: int = 2,
    max_cov: int = 5,
) -> tuple[list[str], list[WeightedAuditOption]]:
    universe, interactions = _generate_set_cover_instance(
        rng, n, r, min_cov=min_cov, max_cov=max_cov
    )
    options: list[WeightedAuditOption] = []
    for stage_id, complete_risks in interactions.items():
        complete_cost = rng.randint(4, 14)
        if len(complete_risks) >= 2:
            partial_count = max(1, len(complete_risks) // 2)
            partial_risks = frozenset(rng.sample(sorted(complete_risks), partial_count))
            partial_cost = rng.randint(1, complete_cost)
            options.append(
                WeightedAuditOption(stage_id, "parcial", partial_cost, partial_risks)
            )
        options.append(
            WeightedAuditOption(stage_id, "completa", complete_cost, complete_risks)
        )
    return universe, options


def _generate_dag_instance(
    rng: random.Random,
    n: int,
    target_edges: int,
) -> tuple[list[Stage], list[FlowEdge], int]:
    stages = _generate_stages(rng, n)
    possible_edges = [(i, j) for i in range(n) for j in range(i + 1, n)]
    # Garantizar al menos una cadena base para conectividad parcial
    chosen_pairs: set[tuple[int, int]] = set()
    for i in range(n - 1):
        if rng.random() < 0.7:
            chosen_pairs.add((i, i + 1))

    remaining_pool = [pair for pair in possible_edges if pair not in chosen_pairs]
    needed = max(0, min(len(remaining_pool), target_edges - len(chosen_pairs)))
    if needed > 0:
        chosen_pairs.update(rng.sample(remaining_pool, needed))

    edges = [
        FlowEdge(stages[i].name, stages[j].name)
        for i, j in sorted(chosen_pairs)
    ]
    budget = max(1, sum(stage.cost for stage in stages) // 2)
    return stages, edges, budget


def benchmark_parte1_dp(seed: int, reps: int, output_dir: Path) -> Path:
    rng = random.Random(seed)
    solver = OptimizeAcceleration(NullLogger())
    rows: list[dict[str, Any]] = []

    experiments = [
        ("varia_n", [(n, 200) for n in (20, 50, 100, 200, 400, 800)]),
        ("varia_B", [(100, b) for b in (50, 100, 250, 500, 1000, 2000)]),
        ("conjunto_nB", [(n, 3 * n) for n in (20, 40, 80, 160, 320)]),
    ]

    for exp_name, pairs in experiments:
        for n, budget in pairs:
            stages = _generate_stages(rng, n)
            mean_ms, std_ms, res = _measure_ms(
                lambda s=stages, b=budget: solver.execute(s, b, record_trace=False),
                reps,
            )
            teorico = n * budget
            rows.append(
                {
                    "experimento": exp_name,
                    "n": n,
                    "B": budget,
                    "teorico_nB": teorico,
                    "tiempo_ms_media": mean_ms,
                    "tiempo_ms_std": std_ms,
                    "ratio_t_sobre_nB": round(mean_ms / teorico, 8),
                    "reduccion_optima": res.total_reduction,
                }
            )

    out_path = output_dir / "parte1_dp_aceleracion.csv"
    _write_csv(
        out_path,
        [
            "experimento",
            "n",
            "B",
            "teorico_nB",
            "tiempo_ms_media",
            "tiempo_ms_std",
            "ratio_t_sobre_nB",
            "reduccion_optima",
        ],
        rows,
    )
    return out_path


def benchmark_parte2_auditoria(seed: int, reps: int, output_dir: Path) -> Path:
    rng = random.Random(seed + 1)
    greedy_solver = GreedyAuditSolver()
    fb_solver = BruteForceAuditSolver()
    comparator = AuditComparator(greedy_solver, fb_solver)
    rows: list[dict[str, Any]] = []

    for n in (20, 50, 100, 200, 400, 800):
        r = 25
        universe, interactions = _generate_set_cover_instance(rng, n, r, min_cov=2, max_cov=5)
        d_max = max(len(v) for v in interactions.values())
        teorico = n * r * min(n, r)
        mean_g, std_g, res_g = _measure_ms(
            lambda u=universe, it=interactions: greedy_solver.solve(u, it),
            reps,
        )
        rows.append(
            {
                "experimento": "voraz_varia_n",
                "n": n,
                "r": r,
                "d_max": d_max,
                "tiempo_greedy_ms": mean_g,
                "tiempo_greedy_std": std_g,
                "teorico_greedy": teorico,
                "ratio_greedy": round(mean_g / teorico, 8),
                "tiempo_fb_ms": "",
                "tiempo_fb_std": "",
                "combinaciones_fb": "",
                "opt_fb": "",
                "sol_greedy": res_g.stage_count,
                "razon_empirica": "",
                "cota_H_d": round(sum(1.0 / i for i in range(1, d_max + 1)), 6),
                "cota_H_r": round(sum(1.0 / i for i in range(1, r + 1)), 6),
                "respeta_cota": "",
            }
        )

    for r in (10, 20, 40, 80, 120):
        n = 100
        universe, interactions = _generate_set_cover_instance(
            rng, n, r, min_cov=2, max_cov=max(4, r // 4)
        )
        d_max = max(len(v) for v in interactions.values())
        teorico = n * r * min(n, r)
        mean_g, std_g, res_g = _measure_ms(
            lambda u=universe, it=interactions: greedy_solver.solve(u, it),
            reps,
        )
        rows.append(
            {
                "experimento": "voraz_varia_r",
                "n": n,
                "r": r,
                "d_max": d_max,
                "tiempo_greedy_ms": mean_g,
                "tiempo_greedy_std": std_g,
                "teorico_greedy": teorico,
                "ratio_greedy": round(mean_g / teorico, 8),
                "tiempo_fb_ms": "",
                "tiempo_fb_std": "",
                "combinaciones_fb": "",
                "opt_fb": "",
                "sol_greedy": res_g.stage_count,
                "razon_empirica": "",
                "cota_H_d": round(sum(1.0 / i for i in range(1, d_max + 1)), 6),
                "cota_H_r": round(sum(1.0 / i for i in range(1, r + 1)), 6),
                "respeta_cota": "",
            }
        )

    for n in (8, 10, 12, 14, 16, 18):
        r = 12
        universe, interactions = _generate_set_cover_instance(rng, n, r, min_cov=3, max_cov=4)
        d_max = max(len(v) for v in interactions.values())
        teorico = n * r * min(n, r)
        mean_g, std_g, _ = _measure_ms(
            lambda u=universe, it=interactions: greedy_solver.solve(u, it),
            reps,
        )
        mean_fb, std_fb, _ = _measure_ms(
            lambda u=universe, it=interactions: fb_solver.solve(u, it),
            reps,
        )
        comp = comparator.compare(universe, interactions, scenario_name=f"sc_{n}")
        rows.append(
            {
                "experimento": "exacto_vs_voraz",
                "n": n,
                "r": r,
                "d_max": d_max,
                "tiempo_greedy_ms": mean_g,
                "tiempo_greedy_std": std_g,
                "teorico_greedy": teorico,
                "ratio_greedy": round(mean_g / teorico, 8),
                "tiempo_fb_ms": mean_fb,
                "tiempo_fb_std": std_fb,
                "combinaciones_fb": comp.exact.combinations_evaluated,
                "opt_fb": comp.exact.stage_count,
                "sol_greedy": comp.greedy.stage_count,
                "razon_empirica": comp.empirical_ratio,
                "cota_H_d": comp.harmonic_bound_H_d,
                "cota_H_r": comp.harmonic_bound_H_r,
                "respeta_cota": comp.respects_harmonic_bound,
            }
        )

    out_path = output_dir / "parte2_auditoria_set_cover.csv"
    _write_csv(
        out_path,
        [
            "experimento",
            "n",
            "r",
            "d_max",
            "tiempo_greedy_ms",
            "tiempo_greedy_std",
            "teorico_greedy",
            "ratio_greedy",
            "tiempo_fb_ms",
            "tiempo_fb_std",
            "combinaciones_fb",
            "opt_fb",
            "sol_greedy",
            "razon_empirica",
            "cota_H_d",
            "cota_H_r",
            "respeta_cota",
        ],
        rows,
    )
    return out_path


def benchmark_variante1_ponderada(seed: int, reps: int, output_dir: Path) -> Path:
    rng = random.Random(seed + 2)
    wgreedy = WeightedGreedyAuditSolver()
    wexact = WeightedBruteForceAuditSolver()
    comparator = WeightedAuditComparator(wgreedy, wexact)
    rows: list[dict[str, Any]] = []

    for n in (20, 50, 100, 200, 400, 800):
        r = 20
        universe, options = _generate_weighted_options(rng, n, r, min_cov=2, max_cov=5)
        d_max = max(len(o.covered_risks) for o in options)
        teorico = len(options) * r * min(n, r)
        mean_g, std_g, res_g = _measure_ms(
            lambda u=universe, opts=options: wgreedy.solve(u, opts),
            reps,
        )
        rows.append(
            {
                "experimento": "wgreedy_varia_n",
                "n": n,
                "r": r,
                "opciones": len(options),
                "d_max": d_max,
                "tiempo_greedy_ms": mean_g,
                "tiempo_greedy_std": std_g,
                "teorico_greedy": teorico,
                "ratio_greedy": round(mean_g / teorico, 8),
                "tiempo_exacto_ms": "",
                "tiempo_exacto_std": "",
                "nodos_exacto": "",
                "costo_exacto": "",
                "costo_greedy": res_g.total_cost,
                "sobrecosto": "",
                "razon_costo": "",
                "cota_H_d": round(sum(1.0 / i for i in range(1, d_max + 1)), 6),
                "respeta_cota": "",
            }
        )

    for n in (8, 10, 12, 14, 16, 18):
        r = 10
        universe, options = _generate_weighted_options(rng, n, r, min_cov=2, max_cov=4)
        d_max = max(len(o.covered_risks) for o in options)
        teorico = len(options) * r * min(n, r)
        mean_g, std_g, _ = _measure_ms(
            lambda u=universe, opts=options: wgreedy.solve(u, opts),
            reps,
        )
        mean_ex, std_ex, _ = _measure_ms(
            lambda u=universe, opts=options: wexact.solve(u, opts),
            reps,
        )
        comp = comparator.compare(universe, options, scenario_name=f"w_{n}")
        rows.append(
            {
                "experimento": "wexacto_vs_wgreedy",
                "n": n,
                "r": r,
                "opciones": len(options),
                "d_max": d_max,
                "tiempo_greedy_ms": mean_g,
                "tiempo_greedy_std": std_g,
                "teorico_greedy": teorico,
                "ratio_greedy": round(mean_g / teorico, 8),
                "tiempo_exacto_ms": mean_ex,
                "tiempo_exacto_std": std_ex,
                "nodos_exacto": comp.exact.nodes_evaluated,
                "costo_exacto": comp.exact.total_cost,
                "costo_greedy": comp.greedy.total_cost,
                "sobrecosto": comp.cost_excess,
                "razon_costo": comp.cost_ratio,
                "cota_H_d": comp.harmonic_bound_H_d,
                "respeta_cota": comp.respects_harmonic_bound,
            }
        )

    out_path = output_dir / "variante1_auditoria_ponderada.csv"
    _write_csv(
        out_path,
        [
            "experimento",
            "n",
            "r",
            "opciones",
            "d_max",
            "tiempo_greedy_ms",
            "tiempo_greedy_std",
            "teorico_greedy",
            "ratio_greedy",
            "tiempo_exacto_ms",
            "tiempo_exacto_std",
            "nodos_exacto",
            "costo_exacto",
            "costo_greedy",
            "sobrecosto",
            "razon_costo",
            "cota_H_d",
            "respeta_cota",
        ],
        rows,
    )
    return out_path


def benchmark_variante2_presupuesto_conjunto(
    seed: int,
    reps: int,
    output_dir: Path,
) -> Path:
    rng = random.Random(seed + 3)
    official = JsonScenarioReader().read(OFFICIAL_SCENARIO_PATH)
    official_options = [
        WeightedAuditOption(s.name, v.id, v.cost, v.covered_risks)
        for s in official.stages
        for v in s.audit_variations
    ]
    joint_solver = OptimizeJointBudget(
        acceleration_solver=OptimizeAcceleration(NullLogger()),
        exact_audit_solver=WeightedBruteForceAuditSolver(),
        greedy_audit_solver=WeightedGreedyAuditSolver(),
    )
    rows: list[dict[str, Any]] = []

    for b_total in (35, 50, 75, 100, 125, 150):
        mean_ms, std_ms, res = _measure_ms(
            lambda b=b_total: joint_solver.execute(official, official_options, joint_budget=b),
            reps,
        )
        rows.append(
            {
                "experimento": "barrido_B_oficial",
                "n": len(official.stages),
                "r": len(official.risk_categories),
                "B_conjunto": b_total,
                "tiempo_ms_media": mean_ms,
                "tiempo_ms_std": std_ms,
                "costo_aud_exacto": res.exact.audit_cost,
                "costo_aud_voraz": res.approximate.audit_cost,
                "sobrecosto_auditoria": res.audit_cost_excess,
                "reduccion_exacta": res.exact.acceleration_reduction,
                "reduccion_aprox": res.approximate.acceleration_reduction,
                "perdida_reduccion": res.reduction_loss,
                "penalizacion_duracion": res.duration_penalty,
                "cota_H_d": res.harmonic_bound_H_d,
            }
        )

    for n in (8, 10, 12, 14, 16, 18):
        r = 10
        stages = _generate_stages(rng, n)
        universe, options = _generate_weighted_options(rng, n, r, min_cov=2, max_cov=4)
        risk_cats = tuple(RiskCategory(rid, f"risk_{rid}", 1) for rid in universe)
        scenario = AccelerationScenario(
            stages=tuple(stages),
            budget=50,
            joint_budget=80,
            risk_categories=risk_cats,
            source_name=f"joint_{n}.json",
        )
        b_total = 40 + 4 * n
        mean_ms, std_ms, res = _measure_ms(
            lambda sc=scenario, opts=options, b=b_total: joint_solver.execute(
                sc, opts, joint_budget=b
            ),
            reps,
        )
        rows.append(
            {
                "experimento": "sintetico_varia_n",
                "n": n,
                "r": r,
                "B_conjunto": b_total,
                "tiempo_ms_media": mean_ms,
                "tiempo_ms_std": std_ms,
                "costo_aud_exacto": res.exact.audit_cost,
                "costo_aud_voraz": res.approximate.audit_cost,
                "sobrecosto_auditoria": res.audit_cost_excess,
                "reduccion_exacta": res.exact.acceleration_reduction,
                "reduccion_aprox": res.approximate.acceleration_reduction,
                "perdida_reduccion": res.reduction_loss,
                "penalizacion_duracion": res.duration_penalty,
                "cota_H_d": res.harmonic_bound_H_d,
            }
        )

    out_path = output_dir / "variante2_presupuesto_conjunto.csv"
    _write_csv(
        out_path,
        [
            "experimento",
            "n",
            "r",
            "B_conjunto",
            "tiempo_ms_media",
            "tiempo_ms_std",
            "costo_aud_exacto",
            "costo_aud_voraz",
            "sobrecosto_auditoria",
            "reduccion_exacta",
            "reduccion_aprox",
            "perdida_reduccion",
            "penalizacion_duracion",
            "cota_H_d",
        ],
        rows,
    )
    return out_path


def benchmark_variante3_dag(seed: int, reps: int, output_dir: Path) -> Path:
    rng = random.Random(seed + 4)
    exact_solver = DagExactAccelerationSolver()
    heur_solver = DagHeuristicAccelerationSolver()
    comparator = DagAccelerationComparator(exact_solver, heur_solver)
    rows: list[dict[str, Any]] = []

    for n in (10, 25, 50, 100, 200, 400):
        stages, edges, budget = _generate_dag_instance(rng, n, target_edges=2 * n)
        m = len(edges)
        teorico_cp = n + m
        teorico_heur = n * (n + m)
        mean_cp, std_cp, _ = _measure_ms(
            lambda s=stages, e=edges: DagCriticalPathCalculator.compute(s, e),
            reps,
        )
        mean_h, std_h, res_h = _measure_ms(
            lambda s=stages, e=edges, b=budget: heur_solver.solve(s, e, b),
            reps,
        )
        rows.append(
            {
                "experimento": "escalabilidad_cp_heur",
                "n": n,
                "m": m,
                "B": budget,
                "tiempo_cp_ms": mean_cp,
                "tiempo_cp_std": std_cp,
                "teorico_cp": teorico_cp,
                "ratio_cp": round(mean_cp / teorico_cp, 8),
                "tiempo_heur_ms": mean_h,
                "tiempo_heur_std": std_h,
                "teorico_heur": teorico_heur,
                "ratio_heur": round(mean_h / teorico_heur, 8),
                "tiempo_exacto_ms": "",
                "tiempo_exacto_std": "",
                "subconjuntos_exacto": "",
                "makespan_base": res_h.base_makespan,
                "makespan_exacto": "",
                "makespan_heur": res_h.final_makespan,
                "brecha_makespan": "",
                "heur_es_optima": "",
            }
        )

    for n in (6, 8, 10, 12, 14, 16):
        stages, edges, budget = _generate_dag_instance(rng, n, target_edges=2 * n)
        m = len(edges)
        teorico_cp = n + m
        teorico_heur = n * (n + m)
        mean_cp, std_cp, _ = _measure_ms(
            lambda s=stages, e=edges: DagCriticalPathCalculator.compute(s, e),
            reps,
        )
        mean_h, std_h, _ = _measure_ms(
            lambda s=stages, e=edges, b=budget: heur_solver.solve(s, e, b),
            reps,
        )
        mean_ex, std_ex, _ = _measure_ms(
            lambda s=stages, e=edges, b=budget: exact_solver.solve(s, e, b),
            reps,
        )
        comp = comparator.compare(stages, edges, budget, scenario_name=f"dag_{n}")
        rows.append(
            {
                "experimento": "exacto_vs_heur",
                "n": n,
                "m": m,
                "B": budget,
                "tiempo_cp_ms": mean_cp,
                "tiempo_cp_std": std_cp,
                "teorico_cp": teorico_cp,
                "ratio_cp": round(mean_cp / teorico_cp, 8),
                "tiempo_heur_ms": mean_h,
                "tiempo_heur_std": std_h,
                "teorico_heur": teorico_heur,
                "ratio_heur": round(mean_h / teorico_heur, 8),
                "tiempo_exacto_ms": mean_ex,
                "tiempo_exacto_std": std_ex,
                "subconjuntos_exacto": comp.exact.subsets_evaluated,
                "makespan_base": comp.exact.base_makespan,
                "makespan_exacto": comp.exact.final_makespan,
                "makespan_heur": comp.heuristic.final_makespan,
                "brecha_makespan": comp.makespan_gap,
                "heur_es_optima": comp.heuristic_is_optimal,
            }
        )

    out_path = output_dir / "variante3_dag_paralelo.csv"
    _write_csv(
        out_path,
        [
            "experimento",
            "n",
            "m",
            "B",
            "tiempo_cp_ms",
            "tiempo_cp_std",
            "teorico_cp",
            "ratio_cp",
            "tiempo_heur_ms",
            "tiempo_heur_std",
            "teorico_heur",
            "ratio_heur",
            "tiempo_exacto_ms",
            "tiempo_exacto_std",
            "subconjuntos_exacto",
            "makespan_base",
            "makespan_exacto",
            "makespan_heur",
            "brecha_makespan",
            "heur_es_optima",
        ],
        rows,
    )
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ejecuta la batería completa de benchmarks reproducibles (Grupo 3)."
    )
    parser.add_argument("--seed", type=int, default=42, help="Semilla aleatoria fija")
    parser.add_argument(
        "--reps",
        type=int,
        default=5,
        help="Número de repeticiones por punto experimental",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_BENCHMARK_DIR,
        help="Directorio destino para los CSVs de benchmark",
    )
    args = parser.parse_args()

    outputs = [
        benchmark_parte1_dp(args.seed, args.reps, args.output_dir),
        benchmark_parte2_auditoria(args.seed, args.reps, args.output_dir),
        benchmark_variante1_ponderada(args.seed, args.reps, args.output_dir),
        benchmark_variante2_presupuesto_conjunto(args.seed, args.reps, args.output_dir),
        benchmark_variante3_dag(args.seed, args.reps, args.output_dir),
    ]
    for path in outputs:
        resolved = path.resolve()
        display = resolved.relative_to(PROJECT_ROOT) if resolved.is_relative_to(PROJECT_ROOT) else path
        print(f"Generado: {display}")


if __name__ == "__main__":
    main()
