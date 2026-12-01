# Ruta Óptima y Auditoría — Grupo 3 (ADAG 2026-B)

Implementación modular del **Subproyecto 3: Ruta crítica con aceleración bajo presupuesto y cobertura mínima de auditoría**.

El sistema resuelve las dos capacidades base sobre un modelo unificado y bajo arquitectura limpia con principios **SOLID** (una clase principal por módulo):

- **Parte 1 — Aceleración óptima de la cadena bajo presupuesto (`ruta_optima`):** programación dinámica exacta (Mochila 0/1) en $O(n \cdot B)$ para maximizar la reducción de tiempo $\sum d_i$ sujeta a $\sum c_i \leq B$, exponiendo la última fila `DP[n][0..B]` y trazabilidad opcional.
- **Parte 2 — Cobertura mínima de auditoría (`auditoria`):** validación de factibilidad en $O(n \cdot r)$, solver exacto por fuerza bruta con generadores perezosos (`itertools.combinations`) y solver aproximado voraz con verificación de cotas armónicas $H(d)$ y $H_r$.

---

## Arquitectura del código (`src/`)

```text
src/
├── main.py                              # Raíz de composición y CLI no interactiva (+ --interactive)
├── ruta_optima/
│   ├── constants/base.py                # Constantes globales
│   ├── domain/                          # Entidades inmutables (Stage, AccelerationScenario, FlowEdge, RiskCategory, AuditVariation, etc.)
│   ├── application/
│   │   ├── ports/                       # Protocolos (ScenarioReader, AccelerationSolver, ResultExporter, LoggerPort)
│   │   ├── optimize_acceleration.py     # Caso de uso DP Mochila 0/1
│   │   ├── scenario_runner.py           # Orquestador desacoplado (DIP)
│   │   └── null_logger.py               # Implementación nula de LoggerPort
│   └── infrastructure/
│       ├── json_scenario_reader.py      # Adaptador JSON unificado (esquema oficial G3 y simplificado)
│       ├── file_result_exporter.py      # Exportador de evidencias JSON y CSV
│       └── logging/                     # SafeLogger (logs históricos únicos por corrida), ColorFormatter, factory
└── auditoria/
    ├── domain/                          # AuditCoverResult, AuditTraceStep, AuditComparisonResult
    ├── ports/audit_cover_solver.py      # Protocolo AuditCoverSolver (LSP)
    ├── services/                        # FeasibilityChecker y AuditComparator
    └── solvers/                         # GreedyAuditSolver y BruteForceAuditSolver (funciones puras)
```

---

## Requisitos e instalación

- Python `3.10` o superior (`colorama>=0.4.6` opcional para colores en consola).

```bash
git clone https://github.com/JacoboArroyave/proyecto-analisis-2026-2.git
cd proyecto-analisis-2026-2
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

En Windows PowerShell, activar el entorno con `.venv\Scripts\Activate.ps1`.

---

## Ejecución CLI (reproducible y no interactiva)

La CLI emite **únicamente JSON válido por `stdout`** y escribe los eventos de log en `stderr`. Si no se pasa ruta de escenario, usa por defecto `data/entrada_G3_mochila_20_nodos.json`.

```bash
# Parte 1: Aceleración óptima bajo presupuesto (modo por defecto)
python src/main.py data/entrada_G3_mochila_20_nodos.json

# Parte 2: Cobertura mínima de auditoría (greedy, fuerza bruta o comparativa H(d)/H(r))
python src/main.py --mode auditoria-greedy data/entrada_G3_mochila_20_nodos.json
python src/main.py --mode auditoria-fuerza-bruta data/entrada_G3_mochila_20_nodos.json
python src/main.py --mode auditoria data/entrada_G3_mochila_20_nodos.json

# Ejecutar Parte 1 + Parte 2, activar traza completa y exportar evidencias a resultados/
python src/main.py --mode todo --trace --save-results resultados data/entrada_G3_mochila_20_nodos.json

# Incluir también la traza completa y dp_last_row dentro del JSON en stdout
python src/main.py --mode todo --full-output data/entrada_G3_mochila_20_nodos.json

# Menú interactivo opcional
python src/main.py --interactive data/entrada_G3_mochila_20_nodos.json
```

---

## Logging

Cada ejecución genera un archivo histórico único con marca de tiempo (`logs/DD_MM_YYYY/HHhrs/ruta_optima_<YYYYMMDD_HHMMSS_ffffff>.log`) sin sobrescribir corridas previas, y actualiza `logs/last_ruta_optima.log`. El nivel por defecto es `INFO`; para registrar estados `DEBUG` por celda DP en los archivos, usar `--trace` o `--full-output`. Para cambiar el directorio de logs:

```bash
python src/main.py --log-dir mis_logs data/entrada_G3_mochila_20_nodos.json
```

---

## Documentación técnica y evidencias oficiales (`resultados/`)

- **Informe técnico unificado:** [docs/INFORME_UNIFICADO_G3.md](docs/INFORME_UNIFICADO_G3.md) (formalización matemática de ambas partes, pruebas de pertenencia a NP y NP-dureza desde Mochila 0/1 y Vertex Cover, deducción de complejidad, cota $H(d) \leq H_r$ y validación experimental completa).
- **Manual técnico:** [docs/MANUAL_TECNICO.md](docs/MANUAL_TECNICO.md).
- **Evaluación de primera entrega:** [docs/Feedback.md](docs/Feedback.md).

Evidencias persistidas sobre `data/entrada_G3_mochila_20_nodos.json` en `resultados/`:

| Artefacto | Contenido |
|---|---|
| `resultados/entrada_G3_aceleracion.json` | Resumen Parte 1 (`501 -> 446`, reducción `55`, costo `72`, etapas `E02, E03, E04, E06, E08, E12`), tiempo y `dp_last_row` |
| `resultados/entrada_G3_aceleracion_traza.json` | Traza completa de los `1460` estados `DP[i][b]` (`20 × 73`) |
| `resultados/entrada_G3_auditoria_greedy.json` | Cobertura voraz (`E01, E16, E06, E03`), tiempo y traza paso a paso (`4+4+3+1`) |
| `resultados/entrada_G3_auditoria_fuerza_bruta.json` | Cobertura óptima exacta (`E01, E03, E05, E10`), tiempo y `1524` combinaciones evaluadas |
| `resultados/entrada_G3_auditoria_comparativa.json` | Comparativa Greedy vs. Exacto y verificación de cotas `H(4)=2.083333` y `H(12)=3.103211` |
| `resultados/comparativa_rendimiento.csv` | Tabla consolidada de tiempos y valores obtenidos para Parte 1 y Parte 2 |
