# Ruta Óptima y Auditoría — Grupo 3 (ADAG 2026-B)

Implementación modular y reproducible del **Subproyecto 3: Ruta crítica con aceleración bajo presupuesto y cobertura mínima de auditoría**.

El sistema sigue **Clean Architecture** y principios **SOLID** (una clase principal por módulo en `src/`) para resolver las dos capacidades base y las tres variantes obligatorias de la Sección 4.4 sobre un modelo de dominio unificado:

- **Parte 1 — Aceleración óptima bajo presupuesto (`ruta_optima`):** Programación Dinámica exacta (Mochila 0/1) en $O(n \cdot B)$ que maximiza la reducción $\sum d_i$ sujeta a $\sum c_i \leq B$, exponiendo `dp_last_row` ($DP[n][0..B]$) y trazabilidad opcional (`--trace`).
- **Parte 2 — Cobertura mínima de auditoría (`auditoria`):** validación de factibilidad en $O(n \cdot r)$, solver exacto por fuerza bruta con generadores perezosos (`itertools.combinations`) y solver voraz con garantía armónica $H(d) \leq H_r$.
- **Variante 1 — Cobertura ponderada por costo (`Weighted Set Cover`):** selecciona a lo sumo una variación (`parcial` / `completa`) por etapa de `variaciones_auditoria`, comparando búsqueda exacta DFS ponderada con poda frente al voraz por razón costo/riesgos nuevos (`upgrade` incremental preservando $H(d)$).
- **Variante 2 — Presupuesto conjunto (`presupuesto_conjunto_aceleracion_y_auditoria`):** contrasta la asignación exacta ($B_{\text{conj}} - a^*$) frente a la aproximada ($B_{\text{conj}} - a_{\text{voraz}}$) reutilizando `dp_last_row` en $O(1)$ para cuantificar el sobrecosto de auditoría y la pérdida de reducción de tiempo.
- **Variante 3 — Etapas en paralelo en DAG (`flujo`):** cálculo de ruta crítica mediante Kahn + DP en $\Theta(n + m)$, enumeración exacta en $O(2^n(n + m))$, heurística iterativa en $O(n(n + m))$ y contraejemplo constructivo de suboptimalidad en [`data/ejemplo_dag_contraejemplo.json`](data/ejemplo_dag_contraejemplo.json).

---

## Arquitectura del código (`src/` y `scripts/`)

```text
src/
├── main.py                                    # Raíz de composición y CLI no interactiva (+ --interactive)
├── ruta_optima/
│   ├── constants/base.py                      # Rutas por defecto y configuración de logging
│   ├── domain/                                # 14 entidades inmutables (@dataclass(frozen=True))
│   ├── application/
│   │   ├── ports/                             # Protocolos DIP/ISP/LSP
│   │   ├── dag/                               # DagCriticalPathCalculator, Exact, Heuristic, Comparator
│   │   ├── optimize_acceleration.py           # Caso de uso Parte 1 (Mochila 0/1 DP)
│   │   ├── optimize_joint_budget.py           # Caso de uso Variante 2 (Presupuesto conjunto)
│   │   ├── scenario_runner.py                 # Orquestador desacoplado
│   │   └── null_logger.py                     # Logger nulo para benchmarks y pruebas
│   └── infrastructure/
│       ├── json_scenario_reader.py            # Lector unificado (esquema oficial G3 y simplificado)
│       ├── file_result_exporter.py            # Exportador JSON estricto y CSV
│       └── logging/                           # SafeLogger (archivos únicos por ejecución)
└── auditoria/                                 # Sin dependencias hacia ruta_optima (grafo acíclico)
    ├── domain/                                # 7 entidades de Set Cover base y ponderado
    ├── ports/                                 # AuditCoverSolver y WeightedAuditSolver
    ├── services/                              # Factibilidad y comparadores base y ponderado
    └── solvers/                               # Greedy, BruteForce, WeightedGreedy, WeightedBruteForce
scripts/
├── benchmark_runner.py                        # Batería sintética reproducible (--seed 42 --reps 5)
└── plot_benchmarks.py                         # Generación de 6 gráficas PNG a 300 DPI
```

---

## Requisitos e instalación (`.venv`)

- **Python `3.10` o superior** (en el entorno de referencia: Python `3.12`).
- Dependencia de ejecución: `colorama>=0.4.6`.
- Extras opcionales declarados en [`pyproject.toml`](pyproject.toml): `dev` (`pytest>=8.0`, `matplotlib>=3.8`) y `benchmark` (`matplotlib>=3.8`).

```bash
git clone https://github.com/JacoboArroyave/proyecto-analisis-2026-2.git
cd proyecto-analisis-2026-2

# Opción A: entorno estándar venv + pip (recomendado con extras dev para tests y gráficas)
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"

# Opción B (alternativa rápida con uv)
uv venv .venv && uv pip install --python .venv/bin/python -e ".[dev]"
```

*(En Windows PowerShell, activar el entorno con `.venv\Scripts\Activate.ps1`. Si solo se ejecutará la CLI sin correr pruebas ni regenerar gráficas, basta `python -m pip install -e .`.)*

---

## Ejecución de la suite de pruebas (`pytest`)

Con el entorno `.venv` activado:

```bash
pytest -v
```

*(O directamente sin activar el shell: `.venv/bin/pytest -v`.)*

La suite verifica **67 pruebas** unitarias y *end-to-end* distribuidas en los 7 módulos de [`tests/`](tests/): invariantes de dominio y lector JSON, Mochila 0/1 DP, Set Cover base, infraestructura y CLI, y las tres variantes obligatorias incluido el contraejemplo DAG.

---

## Comandos CLI listos para copiar y pegar

La CLI emite **únicamente JSON válido (RFC 8259) por `stdout`** y escribe las trazas de log en `stderr`. Si se omite la ruta del escenario, utiliza [`data/entrada_G3_mochila_20_nodos.json`](data/entrada_G3_mochila_20_nodos.json).

### Base (Parte 1 y Parte 2)

```bash
# Parte 1: Aceleración óptima bajo presupuesto (modo por defecto)
python src/main.py data/entrada_G3_mochila_20_nodos.json

# Parte 2: Cobertura mínima de auditoría (voraz, fuerza bruta o comparativa H(d)/H(r))
python src/main.py --mode auditoria-greedy data/entrada_G3_mochila_20_nodos.json
python src/main.py --mode auditoria-fuerza-bruta data/entrada_G3_mochila_20_nodos.json
python src/main.py --mode auditoria data/entrada_G3_mochila_20_nodos.json

# Todo Base (Parte 1 + Parte 2 comparativa) con traza completa DP y salida en stdout
python src/main.py --mode todo --full-output data/entrada_G3_mochila_20_nodos.json
```

### Variantes obligatorias (Sección 4.4)

```bash
# Variante 1: Cobertura ponderada por costo usando variaciones_auditoria
python src/main.py --mode variante1 data/entrada_G3_mochila_20_nodos.json

# Variante 2: Presupuesto conjunto (B_conj = 100) comparando exacta vs. dp_last_row
python src/main.py --mode variante2 data/entrada_G3_mochila_20_nodos.json

# Variante 3: Etapas en paralelo sobre DAG (cadena oficial G3)
python src/main.py --mode variante3 data/entrada_G3_mochila_20_nodos.json

# Todas las variantes (1, 2 y 3) en una sola corrida
python src/main.py --mode variantes data/entrada_G3_mochila_20_nodos.json

# Contraejemplo DAG donde la heurística (makespan 22) no alcanza el óptimo (makespan 17)
python src/main.py --mode variante3 data/ejemplo_dag_contraejemplo.json
```

### Exportación de evidencias, menú interactivo y logging

```bash
# Exportar evidencias JSON/CSV en resultados/ (limpiar comparativa_rendimiento.csv previo si se regenera desde cero)
python src/main.py --mode todo --trace --save-results resultados data/entrada_G3_mochila_20_nodos.json
python src/main.py --mode variantes --trace --save-results resultados data/entrada_G3_mochila_20_nodos.json
python src/main.py --mode variante3 --save-results resultados data/ejemplo_dag_contraejemplo.json

# Menú interactivo opcional (opciones 0-9)
python src/main.py --interactive data/entrada_G3_mochila_20_nodos.json

# Cambiar el directorio destino de los logs históricos
python src/main.py --log-dir mis_logs data/entrada_G3_mochila_20_nodos.json
```

Cada ejecución crea un archivo histórico único bajo `logs/DD_MM_YYYY/HHhrs/ruta_optima_<YYYYMMDD_HHMMSS_ffffff>.log` y actualiza `logs/last_ruta_optima.log` (el detalle `DEBUG` por celda solo se activa con `--trace` o `--full-output`).

---

## Reproducción de benchmarks y gráficas

Para regenerar los **5 archivos CSV** de escalabilidad y las **6 gráficas PNG** comparativas frente a $T(n)$ teórico con semilla fija (`--seed 42`, `--reps 5`, `perf_counter()`):

```bash
# 1. Ejecutar batería sintética y barridos reproducibles -> resultados/benchmarks/*.csv
python scripts/benchmark_runner.py --seed 42 --reps 5

# 2. Generar las 6 gráficas comparativas a 300 DPI -> resultados/graficas/*.png
python scripts/plot_benchmarks.py
```

---

## Índice de documentación, entradas y evidencias

### Documentación y datos de entrada

| Recurso | Descripción |
|---|---|
| [docs/INFORME_UNIFICADO_G3.md](docs/INFORME_UNIFICADO_G3.md) | Informe técnico definitivo: formalizaciones, demostraciones de NP-dureza, deducciones de $T(n)$, análisis de las 3 variantes, tablas experimentales y las 6 gráficas incrustadas |
| [docs/MANUAL_TECNICO.md](docs/MANUAL_TECNICO.md) | Arquitectura SOLID, diagrama acíclico, contratos `Protocol`, entidades, esquemas JSON, CLI, pruebas y limitaciones |
| [docs/Feedback.md](docs/Feedback.md) | Retroalimentación de la primera entrega |
| [data/entrada_G3_mochila_20_nodos.json](data/entrada_G3_mochila_20_nodos.json) | Instancia oficial de evaluación de Grupo 3 ($n=20, B=72, B_{\text{conj}}=100, r=12$) |
| [data/ejemplo_dag_contraejemplo.json](data/ejemplo_dag_contraejemplo.json) | Instancia diamante ($n=4, m=4, B=6$) que demuestra una brecha de `+5` en la heurística DAG |

### Evidencias oficiales persistidas en `resultados/`

| Artefacto | Resumen de resultado verificado |
|---|---|
| [resultados/entrada_G3_aceleracion.json](resultados/entrada_G3_aceleracion.json) | Parte 1 DP: `501 -> 446`, reducción `55`, costo `72`, etapas `E02, E03, E04, E06, E08, E12` y `dp_last_row` completo |
| [resultados/entrada_G3_aceleracion_traza.json](resultados/entrada_G3_aceleracion_traza.json) | Traza completa de los `1460` estados `DP[i][b]` (`20 × 73`), tiempo con `--trace`: `49.095 ms` |
| [resultados/entrada_G3_auditoria_greedy.json](resultados/entrada_G3_auditoria_greedy.json) | Parte 2 Voraz: `E01, E16, E06, E03` (`SOL = 4`), traza `4+4+3+1`, `0.077927 ms` |
| [resultados/entrada_G3_auditoria_fuerza_bruta.json](resultados/entrada_G3_auditoria_fuerza_bruta.json) | Parte 2 Exacto: `E01, E03, E05, E10` (`OPT = 4`), `1524` combinaciones evaluadas, `0.78868 ms` |
| [resultados/entrada_G3_auditoria_comparativa.json](resultados/entrada_G3_auditoria_comparativa.json) | Comparativa Parte 2: $\rho = 1.0 \leq H(4) = 2.083333 \leq H_{12} = 3.103211$ |
| [resultados/entrada_G3_variante1_auditoria_ponderada.json](resultados/entrada_G3_variante1_auditoria_ponderada.json) | Variante 1: costo exacto `24` (`55281` nodos, `14.434301 ms`) vs. voraz `26` (`0.125357 ms`), razón `1.083333 <= 2.083333` |
| [resultados/entrada_G3_variante2_presupuesto_conjunto.json](resultados/entrada_G3_variante2_presupuesto_conjunto.json) | Variante 2 ($B_{\text{conj}}=100$): exacta (`a*=24`, reducción `58`, duración `443`) vs. aprox (`a_voraz=26`, `dp_last_row[74]=56`, duración `445`), pérdida `2` |
| [resultados/entrada_G3_variante3_dag.json](resultados/entrada_G3_variante3_dag.json) | Variante 3 (cadena G3): ambos obtienen makespan `446` (`dag_exacto` en `157.047298 ms` / `70195` subconjuntos vs. `dag_heuristica` en `0.20138 ms`) |
| [resultados/ejemplo_dag_variante3_dag.json](resultados/ejemplo_dag_variante3_dag.json) | Variante 3 (contraejemplo): `dag_exacto` = `17` (`0.067628 ms`) vs. `dag_heuristica` = `22` (`0.024316 ms`), `makespan_gap = 5` |
| [resultados/comparativa_rendimiento.csv](resultados/comparativa_rendimiento.csv) | Tabla CSV consolidada de las 11 corridas oficiales |

### CSVs de benchmark (`resultados/benchmarks/`) y gráficas (`resultados/graficas/`)

| Benchmark CSV | Gráfica PNG asociada | Contenido principal |
|---|---|---|
| [parte1_dp_aceleracion.csv](resultados/benchmarks/parte1_dp_aceleracion.csv) | [01_parte1_dp_complejidad.png](resultados/graficas/01_parte1_dp_complejidad.png) | Escalamiento en $n$ ($R^2 = 0.9972$), $B$ ($R^2 = 0.9957$) y $(n, B)$ ($R^2 = 0.9990$) |
| [parte2_auditoria_set_cover.csv](resultados/benchmarks/parte2_auditoria_set_cover.csv) | [02_parte2_auditoria_tiempos_y_cota.png](resultados/graficas/02_parte2_auditoria_tiempos_y_cota.png) | Voraz ($R^2 = 0.9992$, mediana `2.14 ns/op`), Fuerza Bruta y verificación de $\rho \leq H(d)$ |
| [variante1_auditoria_ponderada.csv](resultados/benchmarks/variante1_auditoria_ponderada.csv) | [03_variante1_auditoria_ponderada.png](resultados/graficas/03_variante1_auditoria_ponderada.png) | Voraz ponderado ($R^2 = 0.9996$) vs. exacto DFS y cota armónica $H(d) \cdot a^*$ |
| [variante2_presupuesto_conjunto.csv](resultados/benchmarks/variante2_presupuesto_conjunto.csv) | [04_variante2_presupuesto_conjunto.png](resultados/graficas/04_variante2_presupuesto_conjunto.png) | Barrido de $B_{\text{conj}} \in \{35..150\}$ e impacto en reducción de tiempo |
| [variante3_dag_paralelo.csv](resultados/benchmarks/variante3_dag_paralelo.csv) | [05_variante3_dag_complejidad.png](resultados/graficas/05_variante3_dag_complejidad.png) | Ruta crítica ($R^2 = 0.9969$), heurística ($R^2 = 0.9843$), exacto $2^n$ y brechas |
| *(Consolidado transversal)* | [06_resumen_cocientes_asintoticos.png](resultados/graficas/06_resumen_cocientes_asintoticos.png) | Comparación de los 4 cocientes asintóticos empíricos $T_{\text{medido}}(n) / f(n)$ |
