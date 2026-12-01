# MANUAL TÉCNICO OFICIAL

## Subproyecto 3 (Grupo 3): Ruta crítica con aceleración bajo presupuesto y cobertura mínima de auditoría

**Alcance actual:** Implementación modular unificada de las dos capacidades base del Subproyecto 3 (**Parte I:** aceleración óptima bajo presupuesto mediante DP Mochila 0/1; **Parte II:** cobertura mínima de auditoría mediante fuerza bruta exacta y algoritmo voraz con cota armónica), junto con un dominio preparado para las tres variantes obligatorias de la Sección 4.4.  
**Versión del proyecto:** `0.1.0`  
**Lenguaje:** Python `>= 3.10`  
**Entrada oficial:** `data/entrada_G3_mochila_20_nodos.json`

---

## 1. Visión general y arquitectura SOLID

### 1.1 Principios arquitectónicos aplicados

El sistema adopta **Clean Architecture** y **principios SOLID** con una regla estricta de **una clase principal por archivo**:

- **Responsabilidad Única (SRP):** separación explícita entre entidades de dominio inmutables (`domain/`), contratos (`ports/`), servicios de validación y comparación (`services/`), algoritmos puros (`solvers/` y `OptimizeAcceleration`), orquestación (`ScenarioRunner`), adaptadores de lectura/exportación (`infrastructure/`) y composición CLI (`src/main.py`).
- **Abierto/Cerrado (OCP):** nuevos algoritmos de aceleración (ej. DAG en paralelo, presupuesto conjunto) o cobertura ponderada pueden incorporarse implementando los protocolos `AccelerationSolver` y `AuditCoverSolver` sin modificar los algoritmos base.
- **Sustitución de Liskov (LSP) y Segregación de Interfaces (ISP):** puertos pequeños en `Protocol` (`LoggerPort`, `ScenarioReader`, `AccelerationSolver`, `AuditCoverSolver`, `ResultExporter`) que hacen intercambiables los solvers exactos y voraces.
- **Inversión de Dependencias (DIP):** `ScenarioRunner` y `AuditComparator` dependen únicamente de abstracciones (`Protocol`); `src/main.py` actúa como raíz de composición inyectando los adaptadores concretos.

### 1.2 Diagrama de dependencias (acíclico)

```mermaid
flowchart LR
    Main["Raíz de composición\nsrc/main.py"] --> Infra["Infraestructura\nJsonScenarioReader / FileResultExporter / SafeLogger"]
    Main --> App["Aplicación\nScenarioRunner / OptimizeAcceleration"]
    Main --> Solvers["Solvers Auditoría\nGreedyAuditSolver / BruteForceAuditSolver"]
    Infra --> Ports["Puertos (Protocol)\nScenarioReader / ResultExporter / LoggerPort"]
    App --> Ports
    App --> AudSvc["Servicios Auditoría\nAuditComparator / FeasibilityChecker"]
    Solvers --> AudPort["Puerto Auditoría\nAuditCoverSolver"]
    AudSvc --> AudPort
    Ports --> Domain["Dominio Inmutable\nruta_optima.domain / auditoria.domain"]
    AudPort --> Domain
```

Nótese que el paquete `auditoria` no tiene ninguna dependencia en tiempo de ejecución ni en tiempo de importación hacia `ruta_optima`, garantizando un grafo de dependencias estrictamente acíclico.

---

## 2. Estructura del proyecto y módulos

```text
Proyecto/
├── data/
│   └── entrada_G3_mochila_20_nodos.json              # Caso oficial intacto
├── docs/
│   ├── Feedback.md
│   ├── INFORME_UNIFICADO_G3.md                       # Informe único de formalización y evidencias
│   └── MANUAL_TECNICO.md
├── resultados/                                       # Evidencias reproducibles generadas por CLI
│   ├── comparativa_rendimiento.csv
│   ├── entrada_G3_aceleracion.json
│   ├── entrada_G3_aceleracion_traza.json
│   ├── entrada_G3_auditoria_comparativa.json
│   ├── entrada_G3_auditoria_fuerza_bruta.json
│   └── entrada_G3_auditoria_greedy.json
└── src/
    ├── main.py                                       # CLI no interactiva + menú opcional
    ├── ruta_optima/
    │   ├── __init__.py
    │   ├── constants/
    │   │   ├── __init__.py
    │   │   └── base.py
    │   ├── domain/
    │   │   ├── __init__.py
    │   │   ├── accelerated_stage.py                  # AcceleratedStage
    │   │   ├── acceleration_result.py                # AccelerationResult (expone dp_last_row)
    │   │   ├── acceleration_scenario.py              # AccelerationScenario unificado
    │   │   ├── audit_variation.py                    # AuditVariation
    │   │   ├── dp_trace_entry.py                     # DpTraceEntry
    │   │   ├── flow_edge.py                          # FlowEdge
    │   │   ├── risk_category.py                      # RiskCategory
    │   │   └── stage.py                              # Stage
    │   ├── application/
    │   │   ├── __init__.py
    │   │   ├── null_logger.py                        # NullLogger
    │   │   ├── optimize_acceleration.py              # OptimizeAcceleration
    │   │   ├── scenario_runner.py                    # ScenarioRunner
    │   │   └── ports/
    │   │       ├── __init__.py
    │   │       ├── acceleration_solver.py            # AccelerationSolver
    │   │       ├── logger_port.py                    # LoggerPort
    │   │       ├── result_exporter.py                # ResultExporter
    │   │       └── scenario_reader.py                # ScenarioReader
    │   └── infrastructure/
    │       ├── __init__.py
    │       ├── file_result_exporter.py               # FileResultExporter
    │       ├── json_scenario_reader.py               # JsonScenarioReader
    │       └── logging/
    │           ├── __init__.py
    │           ├── color_formatter.py                # ColorFormatter
    │           ├── factory.py                        # get_logger / configure_logging
    │           └── safe_logger.py                    # SafeLogger
    └── auditoria/
        ├── __init__.py
        ├── domain/
        │   ├── __init__.py
        │   ├── audit_comparison_result.py            # AuditComparisonResult
        │   ├── audit_cover_result.py                 # AuditCoverResult
        │   └── audit_trace_step.py                   # AuditTraceStep
        ├── ports/
        │   ├── __init__.py
        │   └── audit_cover_solver.py                 # AuditCoverSolver
        ├── services/
        │   ├── __init__.py
        │   ├── audit_comparator.py                   # AuditComparator
        │   └── feasibility_checker.py                # FeasibilityChecker
        └── solvers/
            ├── __init__.py
            ├── brute_force_solver.py                 # BruteForceAuditSolver + fuerza_bruta()
            └── greedy_solver.py                      # GreedyAuditSolver + greedy()
```

---

## 3. Especificación de dominio y puertos

### 3.1 Dominio de `ruta_optima` (`@dataclass(frozen=True)`)

- **`Stage`:** `name`, `duration` ($t_i$), `cost` ($c_i$), `reduction` ($d_i$), `complete_audit_risks: frozenset[str]`, `audit_variations: tuple[AuditVariation, ...]`. Valida enteros no negativos (rechaza `bool`), `name` no vacío y $0 \leq d_i \leq t_i$.
- **`RiskCategory`:** `id`, `name`, `importance`. Valida identificador y nombre no vacíos e importancia entera no negativa.
- **`AuditVariation`:** `id`, `cost`, `covered_risks: frozenset[str]`. Representa variaciones como `parcial` o `completa`.
- **`FlowEdge`:** `source`, `target`. Valida nodos no vacíos y ausencia de auto-bucles (`source != target`).
- **`AccelerationScenario`:** `stages`, `budget`, `joint_budget`, `flow`, `risk_categories`, `source_name`. Valida unicidad de nombres de etapa e identificadores de riesgo, y que las aristas de `flow` referencien etapas válidas. Expone las propiedades `risk_universe` y `audit_interactions`.
- **`AccelerationResult`:** `base_duration`, `total_duration`, `total_cost`, `total_reduction`, `accelerated_stages`, `accelerated_stage_details`, `dp_trace` (opcional) y `dp_last_row` ($DP[n][0..B]$).

### 3.2 Dominio de `auditoria` (`@dataclass(frozen=True)`)

- **`AuditTraceStep`:** `step`, `selected`, `newly_covered`, `total_covered_count`, `remaining_count`.
- **`AuditCoverResult`:** `algorithm`, `feasible`, `selected_stages`, `stage_count`, `universe_size`, `covered_risks`, `uncovered_risks`, `execution_time_ms`, `combinations_evaluated`, `trace`.
- **`AuditComparisonResult`:** `scenario`, `universe_size`, `candidate_stages`, `max_coverage_per_stage_d`, `harmonic_bound_H_d`, `harmonic_bound_H_r`, `empirical_ratio`, `respects_harmonic_bound`, `greedy`, `exact`.

### 3.3 Puertos (`Protocol`)

- `ScenarioReader.read(source: Path) -> AccelerationScenario`
- `AccelerationSolver.execute(stages, budget, *, record_trace=False) -> AccelerationResult`
- `AuditCoverSolver.solve(universe, interactions, *, record_trace=False) -> AuditCoverResult` y propiedad `name`
- `ResultExporter.export_acceleration(...)`, `export_audit(...)`, `export_audit_comparison(...)`
- `LoggerPort.info(...)` y `LoggerPort.debug(...)`

---

## 4. Formatos de entrada y salida

### 4.1 Entrada JSON unificada (`JsonScenarioReader`)

`JsonScenarioReader` lee tanto el esquema oficial completo (`parametros`, `flujo`, `categorias_riesgo`, `etapas` con `variaciones_auditoria`) como el esquema simplificado (`stages`, `budget`), validando consistencia de `numero_etapas` y `numero_categorias_riesgo` cuando están presentes.

### 4.2 Salida JSON en `stdout` y evidencias en `resultados/`

En modo no interactivo, `src/main.py` emite exclusivamente JSON válido por `stdout` (los logs van a `stderr`). Cuando se pasa `--save-results resultados`, `FileResultExporter` genera:

- `resultados/<prefijo>_aceleracion.json`: métricas de Parte 1, detalles por etapa acelerada y `dp_last_row`.
- `resultados/<prefijo>_aceleracion_traza.json` *(cuando se activa `--trace` o `--full-output`)*: las $n \times (B+1)$ entradas `DpTraceEntry`.
- `resultados/<prefijo>_auditoria_greedy.json`: resultado de Parte 2 voraz con tiempo y `trace` paso a paso completa.
- `resultados/<prefijo>_auditoria_fuerza_bruta.json`: resultado exacto de Parte 2 con `combinations_evaluated`.
- `resultados/<prefijo>_auditoria_comparativa.json`: consolidado de `AuditComparisonResult` con $d$, $H(d)$, $H(r)$, `empirical_ratio` y verificación de cota.
- `resultados/comparativa_rendimiento.csv`: tabla consolidada con columnas `instancia,parte,algoritmo,tiempo_ms,valor_obtenido,metrica`.

---

## 5. Diseño algorítmico de ambas partes

### 5.1 Parte I — Programación Dinámica exacta (`OptimizeAcceleration`)

Implementa la recurrencia de Mochila 0/1:

$$
DP[i][b] =
\begin{cases}
\max\left(DP[i-1][b],\ DP[i-1][b-c_i] + d_i\right), & c_i \leq b,\\
DP[i-1][b], & c_i > b.
\end{cases}
$$

- Maneja lista de etapas vacía sin error (retorna duración `0` y `dp_last_row` de ceros de longitud $B+1$).
- Usa `previous = reductions[:]` y `choices[stage_index][b]` para preservar la restricción 0/1 y reconstruir las etapas seleccionadas por índice (`selected_indices`) en $O(n)$.
- `record_trace=False` evita construir objetos `DpTraceEntry` ni emitir logs `DEBUG` por celda en mediciones puras de tiempo; con `record_trace=True` (`--trace`) genera todas las transiciones.
- **Complejidad:** Tiempo $O(n \cdot B)$ (pseudo-polinomial en el valor numérico de $B$, exponencial en $\lceil \log_2(B+1) \rceil$ bits); espacio $O(n \cdot B)$ por la matriz de reconstrucción `choices`.

### 5.2 Parte II — Auditoría (`FeasibilityChecker`, `BruteForceAuditSolver`, `GreedyAuditSolver`)

- **`FeasibilityChecker`:** proyecta cada interacción al universo (`universe_set.intersection(risks)`) y verifica cobertura total $\bigcup_i S_i = \mathcal{U}$ en $O(n \cdot r)$ antes de ejecutar cualquier búsqueda.
- **`BruteForceAuditSolver`:** maneja universo vacío ($|C| = 0$), detiene inmediatamente instancias infactibles (`combinations_evaluated = 0`), recorre $k = 1 \ldots n$ usando generadores perezosos `itertools.combinations(nombres, k)` en $O(k)$ de memoria auxiliar y corta al alcanzar `len(cubiertas) == total_riesgos`. Complejidad temporal de peor caso: $O(n \cdot r \cdot 2^n)$.
- **`GreedyAuditSolver`:** mantiene `restantes: set[str]`, `usadas: set[str]` ($O(1)$ por consulta) y `seleccionadas: list[str]`. Elige en cada iteración la etapa no usada que maximiza `len(riesgos & restantes)` con desempate determinista por primera aparición (`cantidad > mejor_cantidad`). Complejidad temporal: $O(n \cdot r \cdot \min(n, r)) \subseteq O(n \cdot r^2)$ con garantía armónica $H(d) \leq H_r$.
- **Pureza y medición:** los solvers no realizan `print()` internos ni escriben archivos; miden el tiempo con `time.perf_counter()` en milisegundos.

---

## 6. Guía de instalación y ejecución CLI

### 6.1 Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

### 6.2 Ejecución no interactiva y flags disponibles

```bash
# Parte 1 (por defecto)
python src/main.py data/entrada_G3_mochila_20_nodos.json

# Parte 2 (Greedy, Fuerza Bruta o Comparativa con cotas H(d) y H(r))
python src/main.py --mode auditoria-greedy data/entrada_G3_mochila_20_nodos.json
python src/main.py --mode auditoria-fuerza-bruta data/entrada_G3_mochila_20_nodos.json
python src/main.py --mode auditoria data/entrada_G3_mochila_20_nodos.json

# Parte 1 + Parte 2 con traza completa y exportación en resultados/
python src/main.py --mode todo --trace --save-results resultados data/entrada_G3_mochila_20_nodos.json

# Imprimir la traza completa y dp_last_row también en stdout
python src/main.py --mode todo --full-output data/entrada_G3_mochila_20_nodos.json

# Menú interactivo opcional
python src/main.py --interactive data/entrada_G3_mochila_20_nodos.json
```

### 6.3 Sistema de logging (`SafeLogger`)

- Cada ejecución crea un archivo histórico único bajo `logs/DD_MM_YYYY/HHhrs/ruta_optima_<YYYYMMDD_HHMMSS_ffffff>.log` (no sobrescribe corridas previas) y actualiza el puntero `logs/last_ruta_optima.log`.
- Por defecto escribe nivel `INFO`; el nivel `DEBUG` por celda solo se activa con `--trace` o `--full-output`.
- La consola escribe únicamente en `stderr` para garantizar que `stdout` emita JSON válido apto para redirección.

---

## 7. Limitaciones conocidas y hoja de ruta de variantes

### 7.1 Limitaciones de la versión base

1. **Flujo secuencial en Parte 1:** `OptimizeAcceleration` asume cadena en serie donde todas las etapas pertenecen a la ruta crítica; el uso completo de `flow` sobre grafos acíclicos dirigidos generales (DAG) corresponde a la Variante 3.
2. **Presupuesto entero y pseudo-polinomialidad:** `budget` debe ser entero no negativo; valores extremadamente altos ($B \gg 10^6$) escalan linealmente con $O(n \cdot B)$ en tiempo y espacio.
3. **Explosión combinatoria de Fuerza Bruta:** debido al crecimiento $O(n \cdot r \cdot 2^n)$, `BruteForceAuditSolver` solo es práctico en instancias pequeñas; para instancias grandes debe emplearse `GreedyAuditSolver`.
4. **Cobertura no ponderada en la base:** la base usa `complete_audit_risks` con costo unitario por etapa.

### 7.2 Variantes obligatorias preparadas (Sección 4.4)

El modelo de dominio ya carga los insumos del JSON oficial requeridos por las tres variantes:

1. **Variante 1 — Cobertura ponderada por costo de auditoría:** aprovechará `Stage.audit_variations` y/o costos por interacción para minimizar costo total mediante voraz por razón costo/riesgos nuevos (conservando $H(d)$).
2. **Variante 2 — Presupuesto conjunto (`Scenario.joint_budget`):** combinará la auditoría ponderada con `AccelerationResult.dp_last_row` ($DP[n][0..B]$) para evaluar la pérdida de reducción de tiempo ante el exceso de costo voraz frente al óptimo.
3. **Variante 3 — Etapas en paralelo (`Scenario.flow` DAG):** calculará la ruta más larga en $O(n + m)$ por orden topológico, enumeración exacta $O(2^n(n+m))$ y heurística iterativa $O(n(n+m))$.
