# MANUAL TÉCNICO OFICIAL

## Subproyecto 3 (Grupo 3): Ruta crítica con aceleración bajo presupuesto y cobertura mínima de auditoría

**Alcance actual:** Implementación modular unificada de las dos partes base (**Parte I:** aceleración óptima bajo presupuesto vía DP Mochila 0/1; **Parte II:** cobertura mínima de auditoría exacta y voraz con cota armónica) y de las **tres variantes obligatorias de la Sección 4.4** (**Variante 1:** cobertura ponderada por costo; **Variante 2:** presupuesto conjunto aceleración + auditoría; **Variante 3:** etapas en paralelo sobre DAG), junto con batería de **67 pruebas `pytest`**, **5 CSVs de benchmark** y **6 gráficas PNG**.  
**Versión del proyecto:** `0.1.0` (`ruta-optima-grupo3`)  
**Lenguaje:** Python `>= 3.10`  
**Entrada oficial:** [`data/entrada_G3_mochila_20_nodos.json`](../data/entrada_G3_mochila_20_nodos.json)

---

## 1. Visión general y arquitectura SOLID

### 1.1 Principios arquitectónicos aplicados (una clase principal por archivo)

El código fuente en `src/` sigue **Clean Architecture** y los cinco principios **SOLID** bajo la regla estricta de **una clase principal por módulo**, manteniendo paquetes cohesivos con `__init__.py` limpios:

- **Responsabilidad Única (SRP):** separación estricta entre entidades de dominio inmutables (`domain/`), contratos abstractos (`ports/`), validadores y comparadores (`services/`, `application/dag/comparator.py`), algoritmos puros sin E/S (`solvers/`, `OptimizeAcceleration`, `OptimizeJointBudget`, `DagExactAccelerationSolver`, `DagHeuristicAccelerationSolver`), orquestación de escenarios (`ScenarioRunner`), adaptadores de lectura/persistencia/logging (`infrastructure/`) y composición CLI (`src/main.py`).
- **Abierto/Cerrado (OCP):** las tres variantes obligatorias de la Fase 3 (cobertura ponderada, presupuesto conjunto y DAG paralelo) se integraron añadiendo nuevos protocolos, servicios y solvers sin alterar los algoritmos base (`OptimizeAcceleration`, `GreedyAuditSolver`, `BruteForceAuditSolver`).
- **Sustitución de Liskov (LSP) y Segregación de Interfaces (ISP):** interfaces `Protocol` pequeñas y específicas permiten intercambiar implementaciones exactas, voraces y heurísticas de forma transparente en tiempo de composición.
- **Inversión de Dependencias (DIP):** `ScenarioRunner`, `OptimizeJointBudget`, `AuditComparator`, `WeightedAuditComparator` y `DagAccelerationComparator` dependen exclusivamente de abstracciones (`Protocol`); únicamente `src/main.py` actúa como raíz de composición instanciando adaptadores concretos.

### 1.2 Diagrama de dependencias (estrictamente acíclico)

```mermaid
flowchart TD
    Main["Raíz de composición\nsrc/main.py"] --> Infra["Infraestructura\nJsonScenarioReader / FileResultExporter / SafeLogger"]
    Main --> Runner["Aplicación\nScenarioRunner"]
    Main --> BaseApp["Casos de uso\nOptimizeAcceleration / OptimizeJointBudget"]
    Main --> DagApp["Aplicación DAG\nDagExactAccelerationSolver / DagHeuristicAccelerationSolver / DagAccelerationComparator"]
    Main --> AudSolvers["Solvers Auditoría\nGreedyAuditSolver / BruteForceAuditSolver / WeightedGreedyAuditSolver / WeightedBruteForceAuditSolver"]

    Infra --> Ports["Puertos (ruta_optima.application.ports)\nScenarioReader / ResultExporter / LoggerPort / AccelerationSolver / JointBudgetSolver / DagAccelerationSolver"]
    Runner --> Ports
    BaseApp --> Ports
    BaseApp --> AudPorts["Puertos (auditoria.ports)\nAuditCoverSolver / WeightedAuditSolver"]
    DagApp --> DagCalc["DagCriticalPathCalculator"]
    DagApp --> Ports

    AudSolvers --> AudSvc["Servicios Auditoría\nFeasibilityChecker / WeightedFeasibilityChecker"]
    AudSolvers --> AudPorts
    Runner --> AudComparators["Comparadores Auditoría\nAuditComparator / WeightedAuditComparator"]
    AudComparators --> AudPorts

    Ports --> DomRO["Dominio Inmutable\nruta_optima.domain"]
    DagCalc --> DomRO
    AudPorts --> DomAud["Dominio Inmutable\nauditoria.domain"]
    AudSvc --> DomAud
```

> **Invariante arquitectónica:** el paquete `src/auditoria/` tiene **cero importaciones** de `ruta_optima`, garantizando que no existan dependencias circulares entre ambos módulos. Los puertos de auditoría viven en `auditoria.ports` y son re-exportados desde `ruta_optima.application.ports`.

### 1.3 Arquitectura por capas

La dependencia fluye de izquierda a derecha (de afuera hacia adentro): cada capa conoce solo a las capas a su derecha y el dominio no depende de nada. La infraestructura implementa los puertos que define la aplicación (inversión de dependencias).

```mermaid
flowchart LR
    subgraph L1["CAPA 1<br/>PRESENTACIÓN"]
        CLI["main.py<br/>CLI y raíz de<br/>composición"]
    end
    subgraph L2["CAPA 2 · APLICACIÓN"]
        RUN["ScenarioRunner"]
        UC["OptimizeAcceleration<br/>OptimizeJointBudget"]
        DAGAPP["Solvers y comparador DAG<br/>DagCriticalPathCalculator"]
        PORTS["PUERTOS (Protocol)<br/>ScenarioReader · ResultExporter<br/>LoggerPort · AccelerationSolver<br/>JointBudgetSolver<br/>DagAccelerationSolver"]
    end
    subgraph L3["CAPA 3 · AUDITORÍA<br/>(algoritmos puros)"]
        SVC["Checkers y comparadores"]
        SOLV["Greedy · BruteForce<br/>WeightedGreedy<br/>WeightedBruteForce"]
        APORTS["AuditCoverSolver<br/>WeightedAuditSolver"]
    end
    subgraph L4["CAPA 4 · DOMINIO<br/>(entidades inmutables)"]
        DOM1["ruta_optima.domain<br/>Stage · AccelerationScenario<br/>FlowEdge · Resultados"]
        DOM2["auditoria.domain<br/>WeightedAuditOption<br/>Resultados de cobertura"]
    end
    subgraph L5["CAPA 5 · INFRAESTRUCTURA"]
        INF["JsonScenarioReader<br/>FileResultExporter<br/>SafeLogger"]
    end

    CLI --> RUN
    CLI --> INF
    RUN --> UC
    RUN --> DAGAPP
    RUN --> SVC
    UC --> PORTS
    DAGAPP --> PORTS
    SVC --> SOLV
    SOLV --> APORTS
    PORTS --> DOM1
    APORTS --> DOM2
    INF -. "implementa" .-> PORTS
```

> El paquete `auditoria` (capa 3 y su dominio) no importa nada de `ruta_optima`: ambos dominios son independientes entre sí y el grafo de dependencias es acíclico.

### 1.4 Diagramas de clases por capa

#### 1.4.1 Puertos (capa de aplicación) e infraestructura

```mermaid
classDiagram
    direction LR
    class ScenarioReader {
        <<Protocol>>
        +read(source) AccelerationScenario
    }
    class ResultExporter {
        <<Protocol>>
        +export_acceleration()
        +export_audit()
        +export_weighted_audit_comparison()
        +export_joint_budget()
        +export_dag_comparison()
    }
    class LoggerPort {
        <<Protocol>>
        +info(message)
        +debug(message)
    }
    class JsonScenarioReader
    class FileResultExporter
    class SafeLogger
    class ScenarioRunner {
        +load_scenario(source)
        +run(source, mode)
        +run_scenario(scenario, mode)
    }

    ScenarioReader <|.. JsonScenarioReader : implementa
    ResultExporter <|.. FileResultExporter : implementa
    LoggerPort <|.. SafeLogger : implementa
    ScenarioRunner --> ScenarioReader : usa
    ScenarioRunner --> ResultExporter : usa
    ScenarioRunner --> LoggerPort : usa
```

#### 1.4.2 Casos de uso de aceleración (Parte 1 y Variante 2)

```mermaid
classDiagram
    direction LR
    class AccelerationSolver {
        <<Protocol>>
        +execute(stages, budget, record_trace) AccelerationResult
    }
    class JointBudgetSolver {
        <<Protocol>>
        +execute(scenario, options, joint_budget) JointBudgetResult
    }
    class OptimizeAcceleration {
        DP mochila 0/1 O(n·B)
        +execute(stages, budget, record_trace)
    }
    class OptimizeJointBudget {
        exacta B-a* y aproximada dp_last_row
        +execute(scenario, options, joint_budget)
    }
    class WeightedAuditSolver {
        <<Protocol>>
    }
    class ScenarioRunner

    AccelerationSolver <|.. OptimizeAcceleration : implementa
    JointBudgetSolver <|.. OptimizeJointBudget : implementa
    OptimizeJointBudget --> AccelerationSolver : reutiliza dp_last_row
    OptimizeJointBudget --> WeightedAuditSolver : exacto y voraz
    ScenarioRunner --> AccelerationSolver
    ScenarioRunner --> JointBudgetSolver
```

#### 1.4.3 Aceleración en DAG (Variante 3)

```mermaid
classDiagram
    direction LR
    class DagAccelerationSolver {
        <<Protocol>>
        +name str
        +solve(stages, flow, budget, record_trace)
    }
    class DagExactAccelerationSolver {
        enumeración O(2^n (n+m))
    }
    class DagHeuristicAccelerationSolver {
        iterativa O(n (n+m))
    }
    class DagCriticalPathCalculator {
        Kahn + DP O(n+m)
        +topological_sort(stages, flow)
        +compute(stages, flow, accelerated)
    }
    class DagAccelerationComparator {
        +compare(stages, flow, budget)
    }
    class ScenarioRunner

    DagAccelerationSolver <|.. DagExactAccelerationSolver : implementa
    DagAccelerationSolver <|.. DagHeuristicAccelerationSolver : implementa
    DagExactAccelerationSolver --> DagCriticalPathCalculator
    DagHeuristicAccelerationSolver --> DagCriticalPathCalculator
    DagAccelerationComparator --> DagAccelerationSolver : exacto vs heurística
    ScenarioRunner --> DagAccelerationComparator
```

#### 1.4.4 Módulo de auditoría (Parte 2 y Variante 1)

```mermaid
classDiagram
    direction LR
    class AuditCoverSolver {
        <<Protocol>>
        +solve(universe, interactions, record_trace)
    }
    class WeightedAuditSolver {
        <<Protocol>>
        +solve(universe, options, record_trace)
    }
    class GreedyAuditSolver
    class BruteForceAuditSolver
    class WeightedGreedyAuditSolver
    class WeightedBruteForceAuditSolver
    class FeasibilityChecker {
        +normalize()
        +check()
    }
    class WeightedFeasibilityChecker {
        +group_by_stage()
        +check()
    }
    class AuditComparator {
        +compare()
    }
    class WeightedAuditComparator {
        +compare()
    }

    AuditCoverSolver <|.. GreedyAuditSolver : implementa
    AuditCoverSolver <|.. BruteForceAuditSolver : implementa
    WeightedAuditSolver <|.. WeightedGreedyAuditSolver : implementa
    WeightedAuditSolver <|.. WeightedBruteForceAuditSolver : implementa
    GreedyAuditSolver --> FeasibilityChecker
    BruteForceAuditSolver --> FeasibilityChecker
    WeightedGreedyAuditSolver --> WeightedFeasibilityChecker
    WeightedBruteForceAuditSolver --> WeightedFeasibilityChecker
    AuditComparator --> AuditCoverSolver : voraz vs exacto
    WeightedAuditComparator --> WeightedAuditSolver : voraz vs exacto
```

#### 1.4.5 Dominio (entidades inmutables)

```mermaid
classDiagram
    direction LR
    class AccelerationScenario {
        <<dataclass>>
        stages
        budget
        joint_budget
        flow
        risk_categories
    }
    class Stage {
        <<dataclass>>
        name
        duration
        cost
        reduction
        audit_variations
    }
    class AuditVariation {
        <<dataclass>>
        id
        cost
        covered_risks
    }
    class FlowEdge {
        <<dataclass>>
        source
        target
    }
    class RiskCategory {
        <<dataclass>>
        id
        name
        importance
    }
    class AccelerationResult {
        <<dataclass>>
        total_reduction
        accelerated_stages
        dp_last_row
    }
    class JointBudgetResult {
        <<dataclass>>
        exact
        approximate
        reduction_loss
    }
    class DagAccelerationResult {
        <<dataclass>>
        final_makespan
        accelerated_stages
        critical_path
    }
    class WeightedAuditOption {
        <<dataclass>>
        stage_id
        variation_id
        cost
        covered_risks
    }
    class WeightedAuditResult {
        <<dataclass>>
        selected_options
        total_cost
    }

    AccelerationScenario o-- Stage
    AccelerationScenario o-- FlowEdge
    AccelerationScenario o-- RiskCategory
    Stage o-- AuditVariation
    AuditVariation ..> WeightedAuditOption : se convierte en
    WeightedAuditResult o-- WeightedAuditOption
    JointBudgetResult ..> AccelerationResult : usa dp_last_row
```

---

## 2. Estructura completa del proyecto

```text
Proyecto/
├── pyproject.toml                                         # Metadatos, extras [benchmark] y [dev], config pytest
├── README.md                                              # Guía rápida de instalación, comandos e índice
├── data/
│   ├── ejemplo_dag_contraejemplo.json                     # Contraejemplo DAG diamante (n=4, m=4, B=6)
│   └── entrada_G3_mochila_20_nodos.json                   # Instancia oficial de la docente (intacta)
├── docs/
│   ├── Feedback.md                                        # Observaciones de Entrega 1
│   ├── INFORME_UNIFICADO_G3.md                            # Formalización, pruebas NP, deducciones y resultados
│   └── MANUAL_TECNICO.md                                  # Este manual de arquitectura y operación
├── resultados/
│   ├── comparativa_rendimiento.csv                        # Consolidado de las 11 corridas oficiales CLI
│   ├── ejemplo_dag_variante3_dag.json                     # Evidencia del contraejemplo DAG (gap = +5)
│   ├── entrada_G3_aceleracion.json                        # Parte 1: óptimo 501 -> 446 y dp_last_row
│   ├── entrada_G3_aceleracion_traza.json                  # Parte 1: 1460 transiciones DP (20 × 73)
│   ├── entrada_G3_auditoria_comparativa.json              # Parte 2: comparativa Greedy vs. FB y cotas H(d)/H(r)
│   ├── entrada_G3_auditoria_fuerza_bruta.json             # Parte 2: cobertura exacta (OPT=4, 1524 combs.)
│   ├── entrada_G3_auditoria_greedy.json                   # Parte 2: cobertura voraz paso a paso (SOL=4)
│   ├── entrada_G3_variante1_auditoria_ponderada.json      # Variante 1: costo exacto 24 vs. voraz 26
│   ├── entrada_G3_variante2_presupuesto_conjunto.json     # Variante 2: B_conj=100, reducción 58 vs. 56
│   ├── entrada_G3_variante3_dag.json                      # Variante 3 sobre cadena G3 (makespan 446)
│   ├── benchmarks/
│   │   ├── parte1_dp_aceleracion.csv                      # Escalamiento en n, B y (n, B)
│   │   ├── parte2_auditoria_set_cover.csv                 # Voraz en n, r y comparativa vs. Fuerza Bruta
│   │   ├── variante1_auditoria_ponderada.csv              # Voraz ponderado y comparación vs. DFS exacto
│   │   ├── variante2_presupuesto_conjunto.csv             # Barrido B_conj oficial y sintéticos n=8..18
│   │   └── variante3_dag_paralelo.csv                     # Ruta crítica, heurística y exacto exponencial
│   └── graficas/
│       ├── 01_parte1_dp_complejidad.png                   # Parte 1: escalabilidad n, B y ajustes c·nB
│       ├── 02_parte2_auditoria_tiempos_y_cota.png         # Parte 2: tiempos y razón empírica ρ ≤ H(d)
│       ├── 03_variante1_auditoria_ponderada.png           # Variante 1: costo exacto vs. voraz vs. H(d)·a*
│       ├── 04_variante2_presupuesto_conjunto.png          # Variante 2: barrido B_conj y pérdida por sobrecosto
│       ├── 05_variante3_dag_complejidad.png               # Variante 3: CP, heurística y explosión 2^n del exacto
│       └── 06_resumen_cocientes_asintoticos.png           # Síntesis de cocientes T_medido(n) / f(n)
├── scripts/
│   ├── benchmark_runner.py                                # Batería reproducible con perf_counter y --seed 42
│   └── plot_benchmarks.py                                 # Generación de las 6 gráficas PNG a 300 DPI
├── src/
│   ├── main.py                                            # CLI no interactiva + menú --interactive opcional
│   ├── auditoria/
│   │   ├── __init__.py
│   │   ├── domain/
│   │   │   ├── __init__.py
│   │   │   ├── audit_comparison_result.py                 # AuditComparisonResult
│   │   │   ├── audit_cover_result.py                      # AuditCoverResult
│   │   │   ├── audit_trace_step.py                        # AuditTraceStep
│   │   │   ├── weighted_audit_comparison_result.py        # WeightedAuditComparisonResult
│   │   │   ├── weighted_audit_option.py                   # WeightedAuditOption
│   │   │   ├── weighted_audit_result.py                   # WeightedAuditResult
│   │   │   └── weighted_audit_trace_step.py               # WeightedAuditTraceStep
│   │   ├── ports/
│   │   │   ├── __init__.py
│   │   │   ├── audit_cover_solver.py                      # Protocol AuditCoverSolver
│   │   │   └── weighted_audit_solver.py                   # Protocol WeightedAuditSolver
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── audit_comparator.py                        # AuditComparator
│   │   │   ├── feasibility_checker.py                     # FeasibilityChecker
│   │   │   ├── weighted_audit_comparator.py               # WeightedAuditComparator
│   │   │   └── weighted_feasibility_checker.py            # WeightedFeasibilityChecker
│   │   └── solvers/
│   │       ├── __init__.py
│   │       ├── brute_force_solver.py                      # BruteForceAuditSolver + fuerza_bruta()
│   │       ├── greedy_solver.py                           # GreedyAuditSolver + greedy()
│   │       ├── weighted_brute_force_solver.py             # WeightedBruteForceAuditSolver + weighted_fuerza_bruta()
│   │       └── weighted_greedy_solver.py                  # WeightedGreedyAuditSolver + weighted_greedy()
│   └── ruta_optima/
│       ├── __init__.py
│       ├── constants/
│       │   ├── __init__.py
│       │   └── base.py                                    # Constantes de rutas, nivel de log y formato
│       ├── domain/
│       │   ├── __init__.py
│       │   ├── accelerated_stage.py                       # AcceleratedStage
│       │   ├── acceleration_result.py                     # AccelerationResult
│       │   ├── acceleration_scenario.py                   # AccelerationScenario
│       │   ├── audit_variation.py                         # AuditVariation
│       │   ├── dag_acceleration_result.py                 # DagAccelerationResult
│       │   ├── dag_comparison_result.py                   # DagComparisonResult
│       │   ├── dag_critical_path.py                       # DagCriticalPath
│       │   ├── dag_heuristic_step.py                      # DagHeuristicStep
│       │   ├── dp_trace_entry.py                          # DpTraceEntry
│       │   ├── flow_edge.py                               # FlowEdge
│       │   ├── joint_budget_result.py                     # JointBudgetResult
│       │   ├── joint_plan_outcome.py                      # JointPlanOutcome
│       │   ├── risk_category.py                           # RiskCategory
│       │   └── stage.py                                   # Stage
│       ├── application/
│       │   ├── __init__.py
│       │   ├── null_logger.py                             # NullLogger
│       │   ├── optimize_acceleration.py                   # OptimizeAcceleration
│       │   ├── optimize_joint_budget.py                   # OptimizeJointBudget
│       │   ├── scenario_runner.py                         # ScenarioRunner
│       │   ├── dag/
│       │   │   ├── __init__.py
│       │   │   ├── comparator.py                          # DagAccelerationComparator
│       │   │   ├── critical_path_calculator.py            # DagCriticalPathCalculator
│       │   │   ├── exact_solver.py                        # DagExactAccelerationSolver
│       │   │   └── heuristic_solver.py                    # DagHeuristicAccelerationSolver
│       │   └── ports/
│       │       ├── __init__.py
│       │       ├── acceleration_solver.py                 # Protocol AccelerationSolver
│       │       ├── dag_acceleration_solver.py             # Protocol DagAccelerationSolver
│       │       ├── joint_budget_solver.py                 # Protocol JointBudgetSolver
│       │       ├── logger_port.py                         # Protocol LoggerPort
│       │       ├── result_exporter.py                     # Protocol ResultExporter
│       │       └── scenario_reader.py                     # Protocol ScenarioReader
│       └── infrastructure/
│           ├── __init__.py
│           ├── file_result_exporter.py                    # FileResultExporter
│           ├── json_scenario_reader.py                    # JsonScenarioReader
│           └── logging/
│               ├── __init__.py
│               ├── color_formatter.py                     # ColorFormatter
│               ├── factory.py                             # get_logger / configure_logging
│               └── safe_logger.py                         # SafeLogger
└── tests/
    ├── conftest.py                                        # Fixtures compartidas (project_root, official_scenario_path)
    ├── test_auditoria_solvers.py                          # 8 pruebas Parte 2
    ├── test_domain_invariants.py                          # 21 pruebas invariantes de dominio y lector JSON
    ├── test_infrastructure_and_cli.py                     # 9 pruebas exporter, logging y CLI base
    ├── test_optimize_acceleration.py                      # 10 pruebas DP Mochila 0/1
    ├── test_variante1_weighted_audit.py                   # 7 pruebas Variante 1
    ├── test_variante2_joint_budget.py                     # 2 pruebas Variante 2
    └── test_variante3_dag.py                              # 10 pruebas Variante 3 + CLI variantes E2E
```

---

## 3. Catálogo de dominio inmutable y contratos `Protocol`

### 3.1 Entidades de `ruta_optima.domain` (`@dataclass(frozen=True)`)

| Clase | Campos principales e invariantes |
|---|---|
| `Stage` | `name`, `duration` ($t_i$), `cost` ($c_i$), `reduction` ($d_i$), `complete_audit_risks: frozenset[str]`, `audit_variations: tuple[AuditVariation, ...]`. Valida enteros no negativos (rechaza `bool`), `name` no vacío y $0 \leq d_i \leq t_i$. |
| `RiskCategory` | `id`, `name`, `importance`. Valida `id`/`name` no vacíos e importancia entera no negativa. |
| `AuditVariation` | `id`, `cost`, `covered_risks: frozenset[str]`. Modela modalidades como `parcial` y `completa`. |
| `FlowEdge` | `source`, `target`. Valida nodos no vacíos y prohíbe auto-bucles (`source != target`). |
| `AccelerationScenario` | `stages`, `budget`, `joint_budget`, `flow`, `risk_categories`, `source_name`. Valida unicidad de etapas y riesgos y que todas las aristas referencien etapas existentes. Expone propiedades `risk_universe` y `audit_interactions`. |
| `AcceleratedStage` | `name`, `cost`, `reduction`. Detalle por etapa acelerada. |
| `DpTraceEntry` | `stage_index`, `stage_name`, `available_budget`, `previous_value`, `candidate_value`, `chosen_value`, `took_stage`. |
| `AccelerationResult` | `base_duration`, `total_duration`, `total_cost`, `total_reduction`, `accelerated_stages`, `accelerated_stage_details`, `dp_trace`, `dp_last_row` ($DP[n][0..B]$). |
| `JointPlanOutcome` | `strategy`, `feasible`, `joint_budget`, `audit_cost`, `remaining_acceleration_budget`, `audit_selected_options`, `acceleration_reduction`, `acceleration_cost`, `accelerated_stages`, `base_duration`, `final_duration`, `total_cost_used`, `used_dp_last_row_lookup`, `infeasibility_reason`. |
| `JointBudgetResult` | `scenario`, `joint_budget`, `exact: JointPlanOutcome`, `approximate: JointPlanOutcome`, `audit_cost_excess`, `reduction_loss`, `duration_penalty`, `harmonic_bound_H_d`, `max_audit_cost_upper_bound`, `dp_table_budget_computed`, `execution_time_ms`. |
| `DagCriticalPath` | `makespan`, `critical_path`, `topological_order`, `earliest_finish`. |
| `DagHeuristicStep` | `step`, `selected_stage`, `cost`, `reduction`, `ratio_d_over_c`, `remaining_budget`, `makespan_before`, `makespan_after`, `critical_path_before`. |
| `DagAccelerationResult` | `algorithm`, `base_makespan`, `final_makespan`, `makespan_reduction`, `budget`, `total_cost`, `accelerated_stages`, `base_critical_path`, `final_critical_path`, `execution_time_ms`, `subsets_evaluated`, `trace`. |
| `DagComparisonResult` | `scenario`, `stage_count`, `edge_count`, `budget`, `exact: DagAccelerationResult`, `heuristic: DagAccelerationResult`, `makespan_gap`, `reduction_gap`, `heuristic_is_optimal`. |

### 3.2 Entidades de `auditoria.domain` (`@dataclass(frozen=True)`)

| Clase | Campos principales e invariantes |
|---|---|
| `AuditTraceStep` | `step`, `selected`, `newly_covered`, `total_covered_count`, `remaining_count`. |
| `AuditCoverResult` | `algorithm`, `feasible`, `selected_stages`, `stage_count`, `universe_size`, `covered_risks`, `uncovered_risks`, `execution_time_ms`, `combinations_evaluated`, `trace`. |
| `AuditComparisonResult` | `scenario`, `universe_size`, `candidate_stages`, `max_coverage_per_stage_d`, `harmonic_bound_H_d`, `harmonic_bound_H_r`, `empirical_ratio`, `respects_harmonic_bound`, `greedy`, `exact`. |
| `WeightedAuditOption` | `stage_id`, `variation_id`, `cost`, `covered_risks: frozenset[str]`. Valida enteros no negativos (rechaza `bool`), identificadores no vacíos y expone `label` (`"stage_id:variation_id"`). |
| `WeightedAuditTraceStep` | `step`, `action` (`"select"` \| `"upgrade"`), `stage_id`, `variation_id`, `marginal_cost`, `newly_covered`, `cost_per_new_risk`, `cumulative_cost`, `remaining_count`. |
| `WeightedAuditResult` | `algorithm`, `feasible`, `selected_options`, `total_cost`, `selected_count`, `universe_size`, `covered_risks`, `uncovered_risks`, `execution_time_ms`, `nodes_evaluated`, `trace`. |
| `WeightedAuditComparisonResult` | `scenario`, `universe_size`, `candidate_stages`, `candidate_options`, `max_coverage_per_option_d`, `harmonic_bound_H_d`, `harmonic_bound_H_r`, `cost_ratio`, `cost_excess`, `respects_harmonic_bound`, `greedy`, `exact`. |

### 3.3 Los 8 contratos `Protocol` del sistema

| Protocolo | Módulo fuente | Firma principal |
|---|---|---|
| `ScenarioReader` | `ruta_optima.application.ports.scenario_reader` | `read(self, source: Path) -> AccelerationScenario` |
| `AccelerationSolver` | `ruta_optima.application.ports.acceleration_solver` | `execute(self, stages: Sequence[Stage], budget: int, *, record_trace: bool = False) -> AccelerationResult` |
| `AuditCoverSolver` | `auditoria.ports.audit_cover_solver` | `@property name(self) -> str`; `solve(self, universe: Iterable[str], interactions: Mapping[str, Iterable[str]], *, record_trace: bool = False) -> AuditCoverResult` |
| `WeightedAuditSolver` | `auditoria.ports.weighted_audit_solver` | `@property name(self) -> str`; `solve(self, universe: Iterable[str], options: Sequence[WeightedAuditOption], *, record_trace: bool = False) -> WeightedAuditResult` |
| `JointBudgetSolver` | `ruta_optima.application.ports.joint_budget_solver` | `execute(self, scenario: AccelerationScenario, options: Sequence[WeightedAuditOption], *, joint_budget: int \| None = None, record_trace: bool = False) -> JointBudgetResult` |
| `DagAccelerationSolver` | `ruta_optima.application.ports.dag_acceleration_solver` | `@property name(self) -> str`; `solve(self, stages: Sequence[Stage], flow: Sequence[FlowEdge], budget: int, *, record_trace: bool = False) -> DagAccelerationResult` |
| `ResultExporter` | `ruta_optima.application.ports.result_exporter` | Métodos `export_acceleration(...)`, `export_audit(...)`, `export_audit_comparison(...)`, `export_weighted_audit_comparison(...)`, `export_joint_budget(...)`, `export_dag_comparison(...)` retornando `tuple[Path, ...]` |
| `LoggerPort` | `ruta_optima.application.ports.logger_port` | `info(self, message: str, *args: object) -> None`; `debug(self, message: str, *args: object) -> None` |

---

## 4. Esquemas JSON de entrada y exportación

### 4.1 Entrada JSON unificada (`JsonScenarioReader`)

[`src/ruta_optima/infrastructure/json_scenario_reader.py`](../src/ruta_optima/infrastructure/json_scenario_reader.py) soporta dos formatos sin duplicar entidades:

1. **Esquema oficial ADAG G3 (`parametros`, `flujo`, `categorias_riesgo`, `etapas`):**
   - `parametros`: lee `presupuesto_aceleracion_B`, `presupuesto_conjunto_aceleracion_y_auditoria` y valida `numero_etapas` / `numero_categorias_riesgo` cuando están presentes.
   - `flujo`: lista de `{ "origen": "...", "destino": "..." }` convertida en `tuple[FlowEdge, ...]`.
   - `categorias_riesgo`: lista de `{ "id": "...", "categoria": "...", "importancia": ... }` convertida en `tuple[RiskCategory, ...]`.
   - `etapas`: lista con `id`, `duracion_normal`, `costo_aceleracion`, `reduccion_tiempo_si_acelera`, `riesgos_cubiertos_auditoria_completa` y `variaciones_auditoria` (`id`, `costo`, `riesgos_cubiertos`).
2. **Esquema simplificado:** `stages` (con `name`, `duration`, `cost`, `reduction`) y `budget` (usado en instancias sintéticas mínimas de Mochila 0/1).

### 4.2 Salida JSON en `stdout` y evidencias en `resultados/`

En modo no interactivo, `src/main.py` emite exclusivamente **JSON estricto RFC 8259** (`allow_nan=False`) por `stdout`, dirigiendo todos los logs hacia `stderr`. Cuando se especifica `--save-results <dir>`, `FileResultExporter` sanitiza valores no finitos (`inf` -> `"inf"`, `nan` -> `null`) y genera prefijos `<prefijo>` tomando los dos primeros tokens separados por `_` del archivo fuente (por ejemplo, `entrada_G3` para `entrada_G3_mochila_20_nodos.json`, o `ejemplo_dag` para `ejemplo_dag_contraejemplo.json`):

- `<prefijo>_aceleracion.json` y *(si `--trace` o `--full-output`)* `<prefijo>_aceleracion_traza.json`
- `<prefijo>_auditoria_greedy.json`, `<prefijo>_auditoria_fuerza_bruta.json` y `<prefijo>_auditoria_comparativa.json`
- `<prefijo>_variante1_auditoria_ponderada.json`
- `<prefijo>_variante2_presupuesto_conjunto.json`
- `<prefijo>_variante3_dag.json`
- `comparativa_rendimiento.csv` (columnas: `instancia,parte,algoritmo,tiempo_ms,valor_obtenido,metrica`)

---

## 5. Resumen del diseño algorítmico (Base y Variantes)

*(Las formalizaciones matemáticas, reducciones de $\mathrm{NP}$-dureza y deducciones completas de $T(n)$ se detallan en [`docs/INFORME_UNIFICADO_G3.md`](INFORME_UNIFICADO_G3.md).)*

- **Parte I (`OptimizeAcceleration`):** DP Mochila 0/1 en $O(n \cdot B)$. Mantiene `previous = reductions[:]` y matriz `choices[i][b]` para reconstruir por índice en $O(n)$; `record_trace=False` evita la sobrecarga de objetos/logging en benchmarks y siempre expone `dp_last_row` ($DP[n][0..B]$).
- **Parte II (`FeasibilityChecker`, `BruteForceAuditSolver`, `GreedyAuditSolver`):** chequeo previo de factibilidad en $O(n \cdot r)$; fuerza bruta por cardinalidades crecientes con generador perezoso `itertools.combinations` en $O(n \cdot r \cdot 2^n)$; voraz en $O(n \cdot r \cdot \min(n, r))$ con desempate determinista y cota $H(d) \leq H_r$.
- **Variante 1 (`WeightedFeasibilityChecker`, `WeightedGreedyAuditSolver`, `WeightedBruteForceAuditSolver`, `WeightedAuditComparator`):** modela a lo sumo una variación por etapa sobre `variaciones_auditoria`; el voraz soporta transición incremental `upgrade` (`parcial -> completa`) pagando $\Delta a = \max(0, a_{\text{completa}} - a_{\text{parcial}})$ para conservar el teorema de Chvátal ($H(d)$); el exacto usa DFS por etapa con máscaras de bits y doble poda por costo y sufijo cubrible. Si una etapa no declara `variaciones_auditoria`, `ScenarioRunner` construye una opción de respaldo unitaria con `complete_audit_risks` (solo cuando dicho conjunto es no vacío) para preservar interoperabilidad.
- **Variante 2 (`OptimizeJointBudget`):** exige `joint_budget` entero no negativo, resuelve cobertura ponderada óptima ($a^*$) y voraz ($a_{\text{voraz}}$), valida factibilidad si $a^* \leq B_{\text{conj}}$, ejecuta la DP exacta **una única vez** con $B_{\text{conj}} - a^*$ y consulta el desempeño aproximado directamente en `dp_last_row[B_conj - a_voraz]` en $O(1)$ (`used_dp_last_row_lookup = true`).
- **Variante 3 (`src/ruta_optima/application/dag/`):**
  - `DagCriticalPathCalculator`: algoritmo de Kahn + DP topológica en $\Theta(n + m)$ (falla explícitamente si detecta ciclos).
  - `DagExactAccelerationSolver`: enumera subconjuntos factibles por DFS con poda presupuestal sobre orden topológico precalculado en $O(2^n(n + m))$.
  - `DagHeuristicAccelerationSolver`: recalcula la ruta crítica en cada paso acelerando la etapa crítica factible con mejor razón $d_i / c_i$ en $O(n(n + m))$.

### 5.1 Flujo general de una ejecución (CLI)

```mermaid
sequenceDiagram
    actor U as Usuario
    participant M as main.py (composición)
    participant R as ScenarioRunner
    participant L as JsonScenarioReader
    participant S as Solver / Comparador
    participant E as FileResultExporter
    U->>M: python src/main.py --mode X escenario.json
    M->>M: build_runner() inyecta adaptadores y solvers
    M->>R: load_scenario(ruta)
    R->>L: read(ruta)
    L-->>R: AccelerationScenario (inmutable, validado)
    M->>R: run_scenario(scenario, mode)
    R->>S: ejecuta el algoritmo del modo (perf_counter)
    S-->>R: resultado inmutable (+ traza opcional)
    opt --save-results
        R->>E: export_*(scenario, resultado)
        E-->>R: JSON / CSV en resultados/
    end
    R-->>M: dict serializable
    M-->>U: JSON estricto en stdout (logs en stderr)
```

### 5.2 Flujo de la Parte 1 — DP de Mochila 0/1

```mermaid
flowchart TD
    A["Entrada: etapas (t, c, d) y presupuesto B"] --> B{"¿lista vacía?"}
    B -- "sí" --> Z["Resultado vacío: dp_last_row = ceros"]
    B -- "no" --> C["reductions = [0] * (B+1)<br/>choices = matriz n x (B+1) en False"]
    C --> D["Para cada etapa i = 1..n"]
    D --> E["previous = copia de reductions"]
    E --> F["Para cada presupuesto b = 0..B"]
    F --> G{"¿c_i ≤ b y<br/>previous[b-c_i] + d_i > previous[b]?"}
    G -- "sí (take)" --> H["reductions[b] = previous[b-c_i] + d_i<br/>choices[i][b] = True"]
    G -- "no (skip)" --> I["se conserva previous[b]"]
    H --> J{"¿más b?"}
    I --> J
    J -- "sí" --> F
    J -- "no" --> K{"¿más etapas?"}
    K -- "sí" --> D
    K -- "no" --> L["Backtracking desde (n, B):<br/>si choices[i][b] → tomar etapa y b -= c_i"]
    L --> M["AccelerationResult:<br/>reducción, etapas, dp_last_row"]
```

### 5.3 Flujo de la Parte 2 — Cobertura de auditoría (voraz y fuerza bruta)

```mermaid
flowchart TD
    A["Entrada: universo U e interacciones S_j"] --> B["FeasibilityChecker.normalize<br/>S_j ∩ U"]
    B --> C{"¿∪ S_j = U?<br/>chequeo O(n·r)"}
    C -- "no" --> X["Resultado infactible<br/>combinations_evaluated = 0"]
    C -- "sí" --> D{"¿algoritmo?"}

    D -- "Voraz" --> V1["restantes = U"]
    V1 --> V2{"¿restantes vacío?"}
    V2 -- "no" --> V3["Elegir la etapa no usada con<br/>mayor |S_j ∩ restantes|"]
    V3 --> V4["Registrar paso en la traza<br/>restantes -= S_j"]
    V4 --> V2
    V2 -- "sí" --> R["AuditCoverResult"]

    D -- "Fuerza bruta" --> F1["k = 1"]
    F1 --> F2["Generar combinaciones de tamaño k<br/>(itertools.combinations)"]
    F2 --> F3{"¿alguna cubre U?"}
    F3 -- "sí" --> R
    F3 -- "no" --> F4["k = k + 1"]
    F4 --> F2

    R --> CMP["AuditComparator: razón ρ = SOL/OPT<br/>verifica ρ ≤ H(d) ≤ H_r"]
```

### 5.4 Flujo de la Variante 1 — Cobertura ponderada

```mermaid
flowchart TD
    A["Entrada: variaciones_auditoria de cada etapa<br/>→ WeightedAuditOption (etapa, variación, costo, riesgos)"] --> B["WeightedFeasibilityChecker.group_by_stage<br/>a lo sumo una variación por etapa"]
    B --> C{"¿factible?"}
    C -- "no" --> X["Resultado infactible"]
    C -- "sí" --> D{"¿algoritmo?"}

    D -- "Voraz ponderado" --> G1["restantes = U"]
    G1 --> G2{"¿restantes vacío?"}
    G2 -- "no" --> G3["Para cada opción con ganancia > 0:<br/>select (costo) o upgrade parcial→completa (Δcosto)"]
    G3 --> G4["Elegir mínima razón Δcosto / nuevos_riesgos"]
    G4 --> G5["Registrar paso: acción, costo marginal, acumulado"]
    G5 --> G2
    G2 -- "sí" --> R["WeightedAuditResult"]

    D -- "Exacto (DFS con poda)" --> E1["Máscaras de bits por opción<br/>y cobertura sufijo"]
    E1 --> E2["DFS por etapa: elegir una variación o saltar"]
    E2 --> E3{"¿costo actual > mejor<br/>o sufijo no cubre U?"}
    E3 -- "sí" --> E4["Podar rama"]
    E3 -- "no" --> E5["Continuar / actualizar mejor solución"]
    E4 --> E2
    E5 --> R

    R --> CMP["WeightedAuditComparator: sobrecosto y<br/>razón costo_voraz / costo_exacto ≤ H(d)"]
```

### 5.5 Flujo de la Variante 2 — Presupuesto conjunto

```mermaid
flowchart TD
    A["Entrada: escenario con B_conj y opciones de auditoría"] --> B["Auditoría exacta ponderada → a*"]
    A --> C["Auditoría voraz ponderada → a_voraz"]
    B --> D{"¿a* ≤ B_conj?"}
    D -- "no" --> X["Plan exacto infactible<br/>(infeasibility_reason)"]
    D -- "sí" --> E["Presupuesto de aceleración exacto:<br/>B_conj − a*"]
    E --> F["Ejecutar OptimizeAcceleration UNA vez<br/>con presupuesto B_conj − a*"]
    F --> G["Reducción exacta = DP[n][B_conj − a*]<br/>y se guarda dp_last_row"]
    C --> H["Presupuesto aproximado: B_conj − a_voraz"]
    G --> I["Consulta O(1): dp_last_row[B_conj − a_voraz]<br/>(used_dp_last_row_lookup = true)"]
    H --> I
    I --> J["Sobrecosto Δa = a_voraz − a*<br/>Pérdida ΔD = DP[B_conj−a*] − DP[B_conj−a_voraz]"]
    J --> K["JointBudgetResult"]
```

### 5.6 Flujo de la Variante 3 — DAG en paralelo

```mermaid
flowchart TD
    A["Entrada: etapas, aristas del flujo y presupuesto B"] --> B["build_adjacency + algoritmo de Kahn"]
    B --> C{"¿hay ciclo?"}
    C -- "sí" --> X["ValueError: no es un DAG"]
    C -- "no" --> D["DP sobre orden topológico:<br/>EF(u) = t_u + max EF(predecesores)"]
    D --> E["Makespan base y ruta crítica  O(n + m)"]
    E --> F{"¿solver?"}

    F -- "Exacto" --> X1["DFS sobre subconjuntos con costo ≤ B"]
    X1 --> X2["Para cada subconjunto:<br/>recalcular EF  O(n + m)"]
    X2 --> X3["Quedarse con el menor makespan  O(2^n (n + m))"]

    F -- "Heurística" --> H1["Ruta crítica vigente"]
    H1 --> H2["Elegir etapa crítica factible<br/>con mayor razón d/c"]
    H2 --> H3["Acelerarla, descontar costo y<br/>recalcular ruta crítica  O(n + m)"]
    H3 --> H4{"¿queda etapa crítica factible?"}
    H4 -- "sí" --> H1
    H4 -- "no" --> H5["Fin  O(n (n + m))"]

    X3 --> G["DagAccelerationComparator:<br/>makespan_gap = heurística − exacto"]
    H5 --> G
    G --> R["DagComparisonResult<br/>(contraejemplo: gap = 5)"]
```

---

## 6. Referencia completa de la CLI (`src/main.py`) y Logging

### 6.1 Modos disponibles (`-m` / `--mode`)

| Modo | Alcance ejecutado | Exportación `--save-results` |
|---|---|---|
| `aceleracion` *(defecto)* | Parte 1 (DP Mochila 0/1) | `<prefijo>_aceleracion.json` (+ `_traza.json` si `--trace`/`--full-output`) + fila CSV |
| `auditoria-greedy` | Parte 2 (Voraz) | `<prefijo>_auditoria_greedy.json` + fila CSV |
| `auditoria-fuerza-bruta` | Parte 2 (Fuerza Bruta) | `<prefijo>_auditoria_fuerza_bruta.json` + fila CSV |
| `auditoria` | Parte 2 comparativa (Greedy + FB + cotas $H(d), H_r$) | Ambos JSON individuales + `_auditoria_comparativa.json` + filas CSV |
| `todo` | Parte 1 + Parte 2 comparativa | Todos los artefactos base anteriores |
| `variante1` | Variante 1 (Cobertura ponderada exacta vs. voraz) | `<prefijo>_variante1_auditoria_ponderada.json` + 2 filas CSV |
| `variante2` | Variante 2 (Presupuesto conjunto exacto vs. aproximado) | `<prefijo>_variante2_presupuesto_conjunto.json` + 2 filas CSV |
| `variante3` | Variante 3 (DAG exacto vs. heurística) | `<prefijo>_variante3_dag.json` + 2 filas CSV |
| `variantes` | Ejecuta secuencialmente `variante1`, `variante2` y `variante3` | Todos los artefactos de las 3 variantes |

### 6.2 Flags de la CLI

- `scenario`: ruta posicional opcional al JSON de entrada (por defecto [`data/entrada_G3_mochila_20_nodos.json`](../data/entrada_G3_mochila_20_nodos.json)).
- `-m, --mode`: selecciona cualquiera de los 9 modos de la tabla anterior.
- `--log-dir <ruta>`: cambia el directorio raíz de archivos de log (por defecto `logs`).
- `--trace`: activa nivel `DEBUG` en archivos de log y recolecta trazas DP paso a paso (`DpTraceEntry`).
- `--full-output`: además de habilitar la traza DP, imprime `dp_last_row` y las listas completas de `trace` en el JSON de `stdout`.
- `--save-results <dir>`: persiste los archivos JSON de evidencia y las filas correspondientes en `comparativa_rendimiento.csv`.
- `--interactive`: abre el menú interactivo en consola (`0`–`9`) reutilizando el escenario cargado.

### 6.3 Sistema de logging (`SafeLogger`)

- Implementado en [`src/ruta_optima/infrastructure/logging/`](../src/ruta_optima/infrastructure/logging/safe_logger.py).
- Cada corrida genera un archivo histórico único sin sobrescribir ejecuciones previas en `logs/DD_MM_YYYY/HHhrs/ruta_optima_<YYYYMMDD_HHMMSS_ffffff>.log` y actualiza `logs/last_ruta_optima.log`.
- El handler de consola escribe siempre a `sys.stderr` y el nivel por defecto es `INFO`; el registro celda a celda `DEBUG` solo se activa con `--trace` o `--full-output`.

---

## 7. Suite de pruebas (`tests/`), Benchmarks y Gráficas

### 7.1 Suite unitaria y E2E (`pytest`)

Configurada en [`pyproject.toml`](../pyproject.toml) con `pythonpath = ["src"]`. Contiene **67 pruebas** distribuidas en 7 archivos:

- [`tests/test_domain_invariants.py`](../tests/test_domain_invariants.py) (21 tests): invariantes $0 \leq d_i \leq t_i$, rechazo de booleanos/negativos, auto-bucles en `FlowEdge`, lectura oficial y simplificada en `JsonScenarioReader`.
- [`tests/test_optimize_acceleration.py`](../tests/test_optimize_acceleration.py) (10 tests): listas vacías, presupuesto cero, costos cero, desempates deterministas, consistencia de `dp_last_row`, traza DP y resultado oficial `501 -> 446`.
- [`tests/test_auditoria_solvers.py`](../tests/test_auditoria_solvers.py) (8 tests): universo vacío, infactibilidad, intersección con el universo, cota armónica $H(d)$ en instancias aleatorias, LSP de `AuditCoverSolver` y comparación oficial.
- [`tests/test_infrastructure_and_cli.py`](../tests/test_infrastructure_and_cli.py) (9 tests): `SafeLogger`, `FileResultExporter`, salida JSON estricta y subcomandos CLI base.
- [`tests/test_variante1_weighted_audit.py`](../tests/test_variante1_weighted_audit.py) (7 tests): restricción de a lo sumo una variación por etapa, actualización `parcial -> completa`, poda exacta, verificación de $H(d)$ y solución oficial (`24` vs. `26`).
- [`tests/test_variante2_joint_budget.py`](../tests/test_variante2_joint_budget.py) (2 tests): infactibilidad cuando $a^* > B_{\text{conj}}$ o universo inalcanzable, y consulta directa `dp_last_row` sobre la instancia oficial ($B_{\text{conj}} = 100$).
- [`tests/test_variante3_dag.py`](../tests/test_variante3_dag.py) (10 tests): detección de ciclos en Kahn, casos borde LSP, equivalencia en la cadena oficial (`446`), contraejemplo diamante (`makespan_gap = 5`), dominancia del exacto en DAGs aleatorios y ejecución CLI E2E de las 3 variantes.

### 7.2 Scripts reproducibles de benchmarks y gráficas

- [`scripts/benchmark_runner.py`](../scripts/benchmark_runner.py): genera los 5 CSVs en `resultados/benchmarks/` midiendo funciones puras con `perf_counter()`, calentamiento previo y semilla aleatoria fija. Flags:
  - `--seed <int>` *(por defecto `42`)*
  - `--reps <int>` *(por defecto `5`)*
  - `--output-dir <ruta>` *(por defecto `resultados/benchmarks`)*
- [`scripts/plot_benchmarks.py`](../scripts/plot_benchmarks.py): lee los 5 CSVs, ajusta mínimos cuadrados $y_{\text{hat}} = c \cdot f(n)$ con $R^2$ y exporta las 6 figuras PNG a 300 DPI. Flags:
  - `--benchmark-dir <ruta>` *(por defecto `resultados/benchmarks`)*
  - `--plots-dir <ruta>` *(por defecto `resultados/graficas`)*

---

## 8. Limitaciones técnicas conocidas

1. **Presupuesto entero y escala pseudo-polinomial ($O(n \cdot B)$):** `OptimizeAcceleration` y `OptimizeJointBudget` requieren presupuestos enteros no negativos; si $B$ es muy grande ($B \gg 10^6$), el consumo de memoria de la matriz booleana `choices` ($\Theta(nB)$) y el vector `dp_last_row` ($O(B)$) crecen proporcionalmente.
2. **Crecimiento exponencial en solvers exactos de NP-difíciles:** `BruteForceAuditSolver` ($O(n \cdot r \cdot 2^n)$), `WeightedBruteForceAuditSolver` ($O(r \cdot 3^n)$ típico) y `DagExactAccelerationSolver` ($O(2^n(n + m))$) están acotados a instancias pequeñas/medianas (típicamente $n \leq 20..25$). Para instancias mayores deben usarse `GreedyAuditSolver`, `WeightedGreedyAuditSolver` y `DagHeuristicAccelerationSolver`.
3. **Ausencia de garantía de optimalidad de la heurística DAG:** como demuestra formalmente [`data/ejemplo_dag_contraejemplo.json`](../data/ejemplo_dag_contraejemplo.json), elegir etapas según la razón local $d_i / c_i$ sobre una única ruta crítica puede quedar atrapado en un óptimo local cuando existen ramas paralelas de igual duración (`makespan_gap = 5`).
4. **Modo de escritura incremental en `comparativa_rendimiento.csv`:** `FileResultExporter._append_csv_metric` agrega filas al CSV cada vez que se invoca `--save-results`. Si se desea regenerar una tabla consolidada limpia sin duplicar corridas previas, debe eliminarse primero `resultados/comparativa_rendimiento.csv` antes de relanzar los comandos de exportación.
5. **Dependencia opcional de gráficas:** `matplotlib` está declarado como dependencia opcional en los extras `benchmark` y `dev` de [`pyproject.toml`](../pyproject.toml); la CLI central funciona únicamente con Python `>= 3.10` y `colorama`.
