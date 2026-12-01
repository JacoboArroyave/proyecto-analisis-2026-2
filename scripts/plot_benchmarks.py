#!/usr/bin/env python3
"""Generación de gráficas PNG de alta resolución a partir de resultados/benchmarks/."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BENCHMARK_DIR = PROJECT_ROOT / "resultados" / "benchmarks"
DEFAULT_PLOTS_DIR = PROJECT_ROOT / "resultados" / "graficas"

PALETTE = {
    "blue": "#1f5a8a",
    "teal": "#1b8a6b",
    "orange": "#d95f02",
    "red": "#b22222",
    "purple": "#6a3d9a",
    "gray": "#4d4d4d",
}


def _configure_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "#fbfcfd",
            "axes.edgecolor": "#cccccc",
            "axes.grid": True,
            "grid.color": "#e2e6ea",
            "grid.linestyle": "--",
            "grid.linewidth": 0.7,
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "legend.fontsize": 8.5,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
        }
    )


def _read_csv_groups(path: Path) -> dict[str, list[dict[str, str]]]:
    groups: dict[str, list[dict[str, str]]] = {}
    with path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            groups.setdefault(row["experimento"], []).append(row)
    return groups


def _fit_linear_scale(theoretical: np.ndarray, measured: np.ndarray) -> tuple[float, np.ndarray, float]:
    """Ajusta y_hat = c * theoretical por mínimos cuadrados y calcula R^2."""
    denom = float(np.dot(theoretical, theoretical))
    c = float(np.dot(theoretical, measured) / denom) if denom > 0 else 0.0
    fitted = c * theoretical
    ss_res = float(np.sum((measured - fitted) ** 2))
    ss_tot = float(np.sum((measured - np.mean(measured)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    return c, fitted, r2


def plot_parte1_dp(benchmark_dir: Path, plots_dir: Path) -> Path:
    groups = _read_csv_groups(benchmark_dir / "parte1_dp_aceleracion.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    rows_n = groups["varia_n"]
    x_n = np.array([float(r["n"]) for r in rows_n])
    t_n = np.array([float(r["tiempo_ms_media"]) for r in rows_n])
    s_n = np.array([float(r["tiempo_ms_std"]) for r in rows_n])
    th_n = np.array([float(r["teorico_nB"]) for r in rows_n])
    c_n, fit_n, r2_n = _fit_linear_scale(th_n, t_n)

    ax1.errorbar(
        x_n, t_n, yerr=s_n, fmt="o-", capsize=4, lw=2, color=PALETTE["blue"], label="Medido (media ± std)"
    )
    ax1.plot(
        x_n, fit_n, "--", lw=1.8, color=PALETTE["orange"],
        label=f"Teórico c·nB (c={c_n:.2e}, R²={r2_n:.4f})"
    )
    ax1.set_title("Escalabilidad DP en n (B = 200)")
    ax1.set_xlabel("Número de etapas (n)")
    ax1.set_ylabel("Tiempo de ejecución (ms)")
    ax1.legend(loc="upper left")

    rows_b = groups["varia_B"]
    x_b = np.array([float(r["B"]) for r in rows_b])
    t_b = np.array([float(r["tiempo_ms_media"]) for r in rows_b])
    s_b = np.array([float(r["tiempo_ms_std"]) for r in rows_b])
    th_b = np.array([float(r["teorico_nB"]) for r in rows_b])
    c_b, fit_b, r2_b = _fit_linear_scale(th_b, t_b)

    ax2.errorbar(
        x_b, t_b, yerr=s_b, fmt="s-", capsize=4, lw=2, color=PALETTE["teal"], label="Medido (media ± std)"
    )
    ax2.plot(
        x_b, fit_b, "--", lw=1.8, color=PALETTE["red"],
        label=f"Teórico c·nB (c={c_b:.2e}, R²={r2_b:.4f})"
    )
    ax2.set_title("Comportamiento Pseudo-polinomial en B (n = 100)")
    ax2.set_xlabel("Presupuesto entero (B)")
    ax2.set_ylabel("Tiempo de ejecución (ms)")
    ax2.legend(loc="upper left")

    fig.suptitle("Parte 1: Programación Dinámica Mochila 0/1 — O(n·B)", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    out_path = plots_dir / "01_parte1_dp_complejidad.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_parte2_auditoria(benchmark_dir: Path, plots_dir: Path) -> Path:
    groups = _read_csv_groups(benchmark_dir / "parte2_auditoria_set_cover.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    rows_n = groups["voraz_varia_n"]
    x_n = np.array([float(r["n"]) for r in rows_n])
    t_g = np.array([float(r["tiempo_greedy_ms"]) for r in rows_n])
    s_g = np.array([float(r["tiempo_greedy_std"]) for r in rows_n])
    th_g = np.array([float(r["teorico_greedy"]) for r in rows_n])
    c_g, fit_g, r2_g = _fit_linear_scale(th_g, t_g)

    ax1.errorbar(
        x_n, t_g, yerr=s_g, fmt="o-", capsize=4, lw=2, color=PALETTE["blue"], label="Voraz medido (media ± std)"
    )
    ax1.plot(
        x_n, fit_g, "--", lw=1.8, color=PALETTE["orange"],
        label=f"Cota c·n·r·min(n,r) (c={c_g:.2e}, R²={r2_g:.4f})"
    )
    ax1.set_title("Escalabilidad Auditoría Voraz (r = 25)")
    ax1.set_xlabel("Interacciones candidatas (n)")
    ax1.set_ylabel("Tiempo de ejecución (ms)")
    ax1.legend(loc="upper left")

    rows_cmp = groups["exacto_vs_voraz"]
    x_c = np.array([float(r["n"]) for r in rows_cmp])
    t_gc = np.array([float(r["tiempo_greedy_ms"]) for r in rows_cmp])
    t_fb = np.array([float(r["tiempo_fb_ms"]) for r in rows_cmp])
    ratios = [float(r["razon_empirica"]) for r in rows_cmp]
    bounds = [float(r["cota_H_d"]) for r in rows_cmp]

    ax2.semilogy(x_c, t_fb, "D-", lw=2, color=PALETTE["red"], label="Fuerza Bruta O(n·r·2ⁿ)")
    ax2.semilogy(x_c, t_gc, "o-", lw=2, color=PALETTE["teal"], label="Voraz O(n·r·min(n,r))")
    for xi, yi, rho, hd in zip(x_c, t_fb, ratios, bounds):
        ax2.annotate(
            f"ρ={rho:.2f}≤{hd:.2f}",
            (xi, yi),
            textcoords="offset points",
            xytext=(4, 12),
            ha="center",
            fontsize=7.5,
            color=PALETTE["gray"],
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.85),
        )
    ax2.set_title("Fuerza Bruta vs. Voraz (r = 12) y Razón ρ ≤ H(d)")
    ax2.set_xlabel("Interacciones candidatas (n)")
    ax2.set_ylabel("Tiempo de ejecución (ms, escala log)")
    ax2.set_xlim(7.1, 18.9)
    ax2.set_ylim(top=max(t_fb) * 3.0)
    ax2.legend(loc="lower right")

    fig.suptitle("Parte 2: Cobertura Mínima de Auditoría (Set Cover)", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    out_path = plots_dir / "02_parte2_auditoria_tiempos_y_cota.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_variante1_ponderada(benchmark_dir: Path, plots_dir: Path) -> Path:
    groups = _read_csv_groups(benchmark_dir / "variante1_auditoria_ponderada.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    rows_n = groups["wgreedy_varia_n"]
    x_n = np.array([float(r["n"]) for r in rows_n])
    t_g = np.array([float(r["tiempo_greedy_ms"]) for r in rows_n])
    s_g = np.array([float(r["tiempo_greedy_std"]) for r in rows_n])
    th_g = np.array([float(r["teorico_greedy"]) for r in rows_n])
    c_g, fit_g, r2_g = _fit_linear_scale(th_g, t_g)

    ax1.errorbar(
        x_n, t_g, yerr=s_g, fmt="o-", capsize=4, lw=2, color=PALETTE["blue"], label="Voraz ponderado (media ± std)"
    )
    ax1.plot(
        x_n, fit_g, "--", lw=1.8, color=PALETTE["orange"],
        label=f"Teórico c·|O|·r·min(n,r) (c={c_g:.2e}, R²={r2_g:.4f})"
    )
    ax1.set_title("Escalabilidad Voraz Ponderado (r = 20)")
    ax1.set_xlabel("Número de etapas (n)")
    ax1.set_ylabel("Tiempo de ejecución (ms)")
    ax1.legend(loc="upper left")

    rows_cmp = groups["wexacto_vs_wgreedy"]
    x_c = np.arange(len(rows_cmp))
    labels = [f"n={r['n']}" for r in rows_cmp]
    c_ex = np.array([float(r["costo_exacto"]) for r in rows_cmp])
    c_gr = np.array([float(r["costo_greedy"]) for r in rows_cmp])
    h_bound = np.array([float(r["costo_exacto"]) * float(r["cota_H_d"]) for r in rows_cmp])

    width = 0.34
    ax2.bar(x_c - width / 2, c_ex, width, color=PALETTE["teal"], label="Costo exacto a*")
    ax2.bar(x_c + width / 2, c_gr, width, color=PALETTE["blue"], label="Costo voraz a_voraz")
    ax2.plot(x_c, h_bound, "D--", lw=1.8, color=PALETTE["red"], label="Cota teórica H(d)·a*")
    ax2.set_xticks(x_c, labels)
    ax2.set_title("Costo Obtenido vs. Cota Armónica H(d)·a* (r = 10)")
    ax2.set_xlabel("Tamaño de instancia")
    ax2.set_ylabel("Costo total de auditoría")
    ax2.legend(loc="upper right")

    fig.suptitle("Variante 1: Cobertura Ponderada por Costo de Auditoría", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    out_path = plots_dir / "03_variante1_auditoria_ponderada.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_variante2_conjunto(benchmark_dir: Path, plots_dir: Path) -> Path:
    groups = _read_csv_groups(benchmark_dir / "variante2_presupuesto_conjunto.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    rows_off = groups["barrido_B_oficial"]
    b_vals = np.array([float(r["B_conjunto"]) for r in rows_off])
    red_ex = np.array([float(r["reduccion_exacta"]) for r in rows_off])
    red_ap = np.array([float(r["reduccion_aprox"]) for r in rows_off])

    ax1.plot(b_vals, red_ex, "o-", lw=2.2, color=PALETTE["teal"], label="Exacta (B - a*, a*=24)")
    ax1.plot(b_vals, red_ap, "s--", lw=2.0, color=PALETTE["orange"], label="Aproximada vía DP[n][B - a_voraz] (a_voraz=26)")
    ax1.fill_between(b_vals, red_ap, red_ex, color=PALETTE["orange"], alpha=0.15, label="Pérdida por sobrecosto (+2)")
    ax1.set_title("Barrido de Presupuesto Conjunto (Instancia Oficial G3)")
    ax1.set_xlabel("Presupuesto conjunto B")
    ax1.set_ylabel("Reducción de duración lograda")
    ax1.legend(loc="upper left")

    rows_syn = groups["sintetico_varia_n"]
    x_s = np.arange(len(rows_syn))
    labels = [f"n={r['n']}" for r in rows_syn]
    excess = np.array([float(r["sobrecosto_auditoria"]) for r in rows_syn])
    loss = np.array([float(r["perdida_reduccion"]) for r in rows_syn])

    width = 0.35
    ax2.bar(x_s - width / 2, excess, width, color=PALETTE["blue"], label="Sobrecosto auditoría (a_voraz - a*)")
    ax2.bar(x_s + width / 2, loss, width, color=PALETTE["red"], label="Pérdida de reducción de tiempo")
    ax2.set_xticks(x_s, labels)
    ax2.set_title("Impacto del Sobrecosto en Instancias Sintéticas (r = 10)")
    ax2.set_xlabel("Tamaño de instancia")
    ax2.set_ylabel("Unidades de costo / tiempo")
    ax2.legend(loc="upper right")

    fig.suptitle("Variante 2: Presupuesto Conjunto de Aceleración y Auditoría", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    out_path = plots_dir / "04_variante2_presupuesto_conjunto.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_variante3_dag(benchmark_dir: Path, plots_dir: Path) -> Path:
    groups = _read_csv_groups(benchmark_dir / "variante3_dag_paralelo.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    rows_sc = groups["escalabilidad_cp_heur"]
    x_n = np.array([float(r["n"]) for r in rows_sc])
    t_cp = np.array([float(r["tiempo_cp_ms"]) for r in rows_sc])
    s_cp = np.array([float(r["tiempo_cp_std"]) for r in rows_sc])
    th_cp = np.array([float(r["teorico_cp"]) for r in rows_sc])
    c_cp, fit_cp, r2_cp = _fit_linear_scale(th_cp, t_cp)

    t_h = np.array([float(r["tiempo_heur_ms"]) for r in rows_sc])
    s_h = np.array([float(r["tiempo_heur_std"]) for r in rows_sc])
    th_h = np.array([float(r["teorico_heur"]) for r in rows_sc])
    c_h, fit_h, r2_h = _fit_linear_scale(th_h, t_h)

    ax1.errorbar(x_n, t_h, yerr=s_h, fmt="o-", capsize=4, lw=2, color=PALETTE["blue"], label="Heurística DAG (media ± std)")
    ax1.plot(x_n, fit_h, "--", lw=1.7, color=PALETTE["orange"], label=f"Cota c·n(n+m) (R²={r2_h:.3f})")
    ax1_r = ax1.twinx()
    ax1_r.errorbar(x_n, t_cp, yerr=s_cp, fmt="s-", capsize=3, lw=1.7, color=PALETTE["teal"], label="Ruta crítica O(n+m)")
    ax1_r.plot(x_n, fit_cp, ":", lw=1.7, color=PALETTE["purple"], label=f"Ajuste c·(n+m) (R²={r2_cp:.3f})")
    ax1.set_title("Escalabilidad Polinomial en DAG (m ≈ 2n)")
    ax1.set_xlabel("Número de etapas (n)")
    ax1.set_ylabel("Tiempo Heurística (ms)", color=PALETTE["blue"])
    ax1_r.set_ylabel("Tiempo Ruta Crítica (ms)", color=PALETTE["teal"])
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.8)

    rows_cmp = groups["exacto_vs_heur"]
    x_c = np.array([float(r["n"]) for r in rows_cmp])
    t_hc = np.array([float(r["tiempo_heur_ms"]) for r in rows_cmp])
    t_ex = np.array([float(r["tiempo_exacto_ms"]) for r in rows_cmp])
    gaps = [int(r["brecha_makespan"]) for r in rows_cmp]

    ax2.semilogy(x_c, t_ex, "D-", lw=2, color=PALETTE["red"], label="Exacto DAG O(2ⁿ(n+m))")
    ax2.semilogy(x_c, t_hc, "o-", lw=2, color=PALETTE["teal"], label="Heurística DAG O(n(n+m))")
    for xi, yi, gap in zip(x_c, t_ex, gaps):
        if gap > 0:
            ax2.annotate(
                f"brecha=+{gap}",
                (xi, yi),
                textcoords="offset points",
                xytext=(-18, 12),
                ha="center",
                fontsize=7.8,
                color=PALETTE["red"],
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#dddddd", alpha=0.9),
                arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8),
            )
    ax2.set_title("Exacto Exponencial vs. Heurística DAG (n = 6..16)")
    ax2.set_xlabel("Número de etapas (n)")
    ax2.set_ylabel("Tiempo de ejecución (ms, escala log)")
    ax2.set_ylim(top=max(t_ex) * 2.8)
    ax2.legend(loc="upper left")

    fig.suptitle("Variante 3: Etapas en Paralelo sobre Grafo Acíclico Dirigido (DAG)", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    out_path = plots_dir / "05_variante3_dag_complejidad.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_resumen_cocientes(benchmark_dir: Path, plots_dir: Path) -> Path:
    dp_groups = _read_csv_groups(benchmark_dir / "parte1_dp_aceleracion.csv")
    sc_groups = _read_csv_groups(benchmark_dir / "parte2_auditoria_set_cover.csv")
    dag_groups = _read_csv_groups(benchmark_dir / "variante3_dag_paralelo.csv")

    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.2))

    # 1. DP: T / (n * B)
    ax = axes[0, 0]
    for label, key, color, marker in (
        ("Varía n (B=200)", "varia_n", PALETTE["blue"], "o"),
        ("Varía B (n=100)", "varia_B", PALETTE["orange"], "s"),
    ):
        rows = dp_groups[key]
        x = np.arange(len(rows))
        y = np.array([float(r["ratio_t_sobre_nB"]) * 1e6 for r in rows])
        ax.plot(x, y, marker=marker, lw=2, color=color, label=label)
    ax.set_title("Parte 1 DP: T(n, B) / (n · B)")
    ax.set_xlabel("Índice de tamaño creciente")
    ax.set_ylabel("Cociente (ns por celda)")
    ax.legend()

    # 2. Auditoría Voraz: T / (n * r * min(n, r))
    ax = axes[0, 1]
    rows = sc_groups["voraz_varia_n"]
    x = np.array([float(r["n"]) for r in rows])
    y = np.array([float(r["ratio_greedy"]) * 1e6 for r in rows])
    ax.plot(x, y, "o-", lw=2, color=PALETTE["teal"], label="Voraz varía n (r=25)")
    ax.axhline(float(np.median(y)), ls="--", lw=1.4, color=PALETTE["gray"], label=f"Mediana = {np.median(y):.2f} ns")
    ax.set_title("Parte 2 Voraz: T(n, r) / (n · r · min(n, r))")
    ax.set_xlabel("Interacciones candidatas (n)")
    ax.set_ylabel("Cociente (ns por operación)")
    ax.legend()

    # 3. DAG Ruta Crítica: T / (n + m)
    ax = axes[1, 0]
    rows_dag = dag_groups["escalabilidad_cp_heur"]
    x = np.array([float(r["n"]) for r in rows_dag])
    y_cp = np.array([float(r["ratio_cp"]) * 1e3 for r in rows_dag])
    ax.plot(x, y_cp, "s-", lw=2, color=PALETTE["purple"], label="Ruta crítica O(n+m)")
    ax.axhline(float(np.median(y_cp)), ls="--", lw=1.4, color=PALETTE["gray"], label=f"Mediana = {np.median(y_cp):.3f} µs")
    ax.set_title("Variante 3 Ruta Crítica: T(n, m) / (n + m)")
    ax.set_xlabel("Número de etapas (n)")
    ax.set_ylabel("Cociente (µs por nodo+arista)")
    ax.legend()

    # 4. DAG Heurística: T / (n * (n + m))
    ax = axes[1, 1]
    y_h = np.array([float(r["ratio_heur"]) * 1e3 for r in rows_dag])
    ax.plot(x, y_h, "D-", lw=2, color=PALETTE["red"], label="Heurística DAG O(n(n+m))")
    ax.set_title("Variante 3 Heurística: T(n, m) / (n · (n + m))")
    ax.set_xlabel("Número de etapas (n)")
    ax.set_ylabel("Cociente (µs; decae si |CP| < n)")
    ax.legend()

    fig.suptitle("Resumen de Cocientes Asintóticos Empíricos T_medido(n) / f(n)", fontsize=13.5, fontweight="bold", y=1.01)
    fig.tight_layout()
    out_path = plots_dir / "06_resumen_cocientes_asintoticos.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera las gráficas PNG comparativas a partir de resultados/benchmarks/."
    )
    parser.add_argument("--benchmark-dir", type=Path, default=DEFAULT_BENCHMARK_DIR)
    parser.add_argument("--plots-dir", type=Path, default=DEFAULT_PLOTS_DIR)
    args = parser.parse_args()

    _configure_style()
    args.plots_dir.mkdir(parents=True, exist_ok=True)

    outputs = [
        plot_parte1_dp(args.benchmark_dir, args.plots_dir),
        plot_parte2_auditoria(args.benchmark_dir, args.plots_dir),
        plot_variante1_ponderada(args.benchmark_dir, args.plots_dir),
        plot_variante2_conjunto(args.benchmark_dir, args.plots_dir),
        plot_variante3_dag(args.benchmark_dir, args.plots_dir),
        plot_resumen_cocientes(args.benchmark_dir, args.plots_dir),
    ]
    for path in outputs:
        resolved = path.resolve()
        display = resolved.relative_to(PROJECT_ROOT) if resolved.is_relative_to(PROJECT_ROOT) else path
        print(f"Gráfica generada: {display}")


if __name__ == "__main__":
    main()
