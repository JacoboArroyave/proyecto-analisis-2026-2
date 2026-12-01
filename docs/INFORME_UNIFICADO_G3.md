# Informe Técnico Unificado — Análisis de Complejidad, Reducción de NP-Dureza y Evidencias Experimentales

**Subproyecto 3 (Grupo 3):** Ruta crítica con aceleración bajo presupuesto y cobertura mínima de auditoría  
**Asignatura:** Análisis y Diseño de Algoritmos (ADAG 2026-B)  
**Instancia oficial evaluada:** `data/entrada_G3_mochila_20_nodos.json`

---

## Alcance e Integración del Documento

Este informe unifica en un solo documento la formalización matemática, el análisis de complejidad asintótica, las demostraciones de pertenencia a $\mathrm{NP}$ y $\mathrm{NP}$-dureza por reducción polinomial, la deducción de cotas teóricas y la evidencia experimental reproducible de las dos partes base del **Subproyecto 3**:

- **Parte I — Aceleración óptima de la cadena bajo presupuesto:** seleccionar un subconjunto de etapas de una cadena en serie para acelerarlas bajo un presupuesto entero $B$, minimizando la duración total mediante programación dinámica exacta (Mochila 0/1).
- **Parte II — Cobertura mínima de auditoría normativa:** seleccionar el menor número posible de etapas o interacciones candidatas que cubra todas las categorías de riesgo del universo $\mathcal{U}$, mediante búsqueda exacta (fuerza bruta) y algoritmo aproximado voraz con garantía armónica $H(d) \leq H_r$.

Ambas partes comparten el esquema unificado de entrada en `data/entrada_G3_mochila_20_nodos.json`, la arquitectura modular SOLID en `src/` y el exportador de evidencias en `resultados/`.

---

# PARTE I: Aceleración de la Ruta Crítica bajo Presupuesto

La cadena base es secuencial (`E01` $\to$ `E02` $\to \dots \to$ `E20`); por tanto, todas sus etapas pertenecen a la ruta crítica y la duración total equivale a la suma de las duraciones individuales.

---

## 1. Formalización del problema: CHAIN-ACCEL-DEC y CHAIN-ACCEL-OPT

### 1.1 Instancia de entrada

Una instancia de **CHAIN-ACCEL-DEC** está compuesta por:

- Un entero positivo $n$, número de etapas de la cadena.
- Un conjunto de entidades `Stage`, indexadas por $i \in \{1,\ldots,n\}$. Cada etapa contiene:
  - $t_i \in \mathbb{Z}_{\geq 0}$: duración normal de la etapa.
  - $c_i \in \mathbb{Z}_{\geq 0}$: costo de acelerar la etapa.
  - $d_i \in \mathbb{Z}_{\geq 0}$: reducción de tiempo al acelerarla.
- Un presupuesto entero $B \in \mathbb{Z}_{\geq 0}$.
- Un tiempo meta $T_{meta} \in \mathbb{Z}_{\geq 0}$ (en la versión de decisión).

Los datos deben satisfacer, para cada etapa $i$,

$$
0 \leq d_i \leq t_i.
$$

La restricción $d_i \leq t_i$ garantiza que acelerar una etapa no produzca una duración negativa. En la implementación, esta invariante se valida durante la construcción de `Stage`.

Si $A \subseteq \{1,\ldots,n\}$ denota el subconjunto de etapas aceleradas, entonces:

- **Costo total de aceleración:**

$$
C(A) = \sum_{i \in A} c_i;
$$

- **Reducción total de tiempo:**

$$
D(A) = \sum_{i \in A} d_i;
$$

- **Duración normal de la cadena:**

$$
T_{base} = \sum_{i=1}^{n} t_i;
$$

- **Duración final de la cadena:**

$$
T(A) = T_{base} - D(A) = \sum_{i=1}^{n} t_i - \sum_{i \in A} d_i.
$$

### 1.2 Pregunta de decisión y versión de optimización

El problema **CHAIN-ACCEL-DEC** pregunta:

> ¿Existe un subconjunto $A \subseteq \{1,\ldots,n\}$ tal que
>
> $$
> C(A) \leq B
> \qquad\text{y}\qquad
> T(A) \leq T_{meta}?
> $$

La respuesta es **SÍ** si existe dicho subconjunto y **NO** en caso contrario.

La versión de optimización implementada (**CHAIN-ACCEL-OPT**) busca maximizar $D(A)$ sujeto a $C(A) \leq B$. Una duración final no mayor que $T_{meta}$ equivale directamente a exigir una reducción mínima $D(A) \geq T_{base} - T_{meta}$.

### 1.3 Tamaño de la entrada

El tamaño de la entrada se mide en bits de memoria. Sea

$$
M_t = \max_i t_i, \qquad
M_c = \max_i c_i, \qquad
M_d = \max_i d_i.
$$

Ignorando factores constantes y la codificación de los identificadores de las etapas, el tamaño es

$$
\sum_{i=1}^{n} \lfloor\log_2 t_i\rfloor + \sum_{i=1}^{n} \lfloor\log_2 c_i\rfloor + \sum_{i=1}^{n} \lfloor\log_2 d_i\rfloor + \lfloor\log_2 B\rfloor + \lfloor\log_2 T_{meta}\rfloor,
$$

donde para valores iguales a cero se reserva un bit de representación. Considerando delimitadores y factores constantes de codificación, la cota superior asintótica es:

$$
N = O\left(n\log(M_t) + n\log(M_c) + n\log(M_d) + \log B + \log T_{meta}\right).
$$

Si se omite el tamaño de $T_{meta}$ por considerarse el parámetro de consulta, se obtiene:

$$
N = O\left(n\log(\max_i t_i) + n\log(\max_i c_i) + n\log(\max_i d_i) + \log B\right).
$$

La distinción entre el valor numérico $B$ y su longitud binaria $\Theta(\log B)$ fundamenta el análisis pseudo-polinomial del algoritmo exacto.

---

## 2. Pertenencia de CHAIN-ACCEL-DEC a NP

Para demostrar que $\text{CHAIN-ACCEL-DEC} \in \mathrm{NP}$, se toma como certificado un subconjunto candidato de etapas

$$
A \subseteq \{1,\ldots,n\}.
$$

### 2.1 Verificador polinomial

El verificador determinista recibe la instancia y el certificado $A$, recorre las $n$ etapas una sola vez y calcula:

1. La duración base: $T_{base} = \sum_{i=1}^{n} t_i$ (`base_duration`).
2. El costo de las etapas aceleradas: $C(A) = \sum_{i \in A} c_i$ (`total_cost`).
3. La reducción obtenida: $D(A) = \sum_{i \in A} d_i$ (`total_reduction`).
4. La duración resultante: $T(A) = T_{base} - D(A)$ (`total_duration`).

Acepta si y solo si se cumplen simultáneamente:

$$
C(A) \leq B
\qquad\text{y}\qquad
T(A) \leq T_{meta}.
$$

Cada etapa se consulta una vez y las operaciones aritméticas sobre enteros toman tiempo polinomial en la longitud binaria de los operandos. Por tanto, el verificador toma $O(n)$ operaciones aritméticas (polinomial en $N$) y el certificado ocupa $O(n)$ bits (vector booleano de $n$ posiciones). En consecuencia:

$$
\text{CHAIN-ACCEL-DEC} \in \mathrm{NP}.
$$

---

## 3. Demostración de NP-Dureza mediante reducción desde Mochila 0/1

### 3.1 Problema de origen: KNAPSACK-DEC

Una instancia de **KNAPSACK-DEC** consta de:

- $n$ objetos con pesos $w_i \in \mathbb{Z}_{\geq 0}$ y valores $v_i \in \mathbb{Z}_{\geq 0}$;
- capacidad de la mochila $W \in \mathbb{Z}_{\geq 0}$ y valor meta $V \in \mathbb{Z}_{\geq 0}$.

Se pregunta si existe $S \subseteq \{1,\ldots,n\}$ tal que $\sum_{i \in S} w_i \leq W$ y $\sum_{i \in S} v_i \geq V$.

### 3.2 Transformación polinomial

Dada una instancia $\left(\{(w_i, v_i)\}_{i=1}^{n}, W, V\right)$ de **KNAPSACK-DEC**, se construye una cadena de $n$ etapas definiendo para cada $i \in \{1,\ldots,n\}$:

$$
c_i = w_i, \qquad d_i = v_i, \qquad t_i = v_i,
$$

y se fijan:

$$
B = W, \qquad T_{meta} = \sum_{i=1}^{n} v_i - V.
$$

La invariante del dominio se satisface automáticamente porque $0 \leq d_i = v_i = t_i$. La transformación copia cada par $(w_i, v_i)$ y calcula la suma de $n$ enteros en $O(n)$ operaciones aritméticas, siendo computable en tiempo polinomial respecto al tamaño binario de entrada.

### 3.3 Equivalencia bidireccional

Se demuestra que $\text{KNAPSACK-DEC tiene respuesta SÍ} \iff \text{CHAIN-ACCEL-DEC tiene respuesta SÍ}$:

- **Dirección $(\Rightarrow)$:** Si existe $S \subseteq \{1,\ldots,n\}$ con $\sum_{i \in S} w_i \leq W$ y $\sum_{i \in S} v_i \geq V$, sea $A = S$. Entonces:

$$
C(A) = \sum_{i \in A} c_i = \sum_{i \in S} w_i \leq W = B,
$$

$$
T(A) = \sum_{i=1}^{n} t_i - \sum_{i \in A} d_i = \sum_{i=1}^{n} v_i - \sum_{i \in S} v_i \leq \sum_{i=1}^{n} v_i - V = T_{meta}.
$$

- **Dirección $(\Leftarrow)$:** Si existe $A \subseteq \{1,\ldots,n\}$ con $\sum_{i \in A} c_i \leq B$ y $\sum_{i=1}^{n} t_i - \sum_{i \in A} d_i \leq T_{meta}$, al sustituir la transformación resulta:

$$
\sum_{i \in A} w_i \leq W,
\qquad
\sum_{i=1}^{n} v_i - \sum_{i \in A} v_i \leq \sum_{i=1}^{n} v_i - V \implies \sum_{i \in A} v_i \geq V.
$$

Luego $S = A$ es solución válida de **KNAPSACK-DEC**.

Como **KNAPSACK-DEC** es $\mathrm{NP}$-completo, **CHAIN-ACCEL-DEC** es $\mathrm{NP}$-difícil y, por pertenecer a $\mathrm{NP}$, es $\mathrm{NP}$-completo. Asimismo, la versión de optimización **CHAIN-ACCEL-OPT** es $\mathrm{NP}$-difícil.

---

## 4. Programación Dinámica Exacta, Complejidad y NP-Dureza Débil

### 4.1 Recurrencia exacta

Sea $DP[i][b]$ la máxima reducción alcanzable usando únicamente las primeras $i$ etapas con presupuesto $b \in \{0,\ldots,B\}$. Para la etapa $i$:

$$
DP[i][b] =
\begin{cases}
\max\left(DP[i-1][b],\ DP[i-1][b-c_i] + d_i\right), & \text{si } c_i \leq b, \\
DP[i-1][b], & \text{si } c_i > b,
\end{cases}
$$

con caso base:

$$
DP[0][b] = 0 \quad \forall b \in \{0,\ldots,B\}.
$$

No se introduce un caso base separado para $DP[i][0]$, lo que permite manejar naturalmente etapas con costo nulo ($c_i = 0$). El valor óptimo es $DP[n][B]$ y la duración final óptima es $T_{opt} = \sum_{i=1}^{n} t_i - DP[n][B]$.

### 4.2 Correspondencia con la implementación SOLID

En `src/ruta_optima/`:

- `Stage` (`domain/stage.py`) encapsula `name`, `duration`, `cost`, `reduction`, `complete_audit_risks` y `audit_variations`, validando $0 \leq d_i \leq t_i$ y valores enteros no negativos.
- `AccelerationScenario` (`domain/acceleration_scenario.py`) unifica etapas, presupuesto $B$, presupuesto conjunto, flujo y categorías de riesgo.
- `OptimizeAcceleration` (`application/optimize_acceleration.py`, implementando el puerto `AccelerationSolver`) ejecuta la DP exacta:
  - El vector `reductions` mantiene la fila actual $DP[i][\cdot]$ y copia `previous = reductions[:]` antes de cada etapa para garantizar la restricción 0/1.
  - La matriz booleana `choices[stage_index][available_budget]` registra `True` únicamente si tomar la etapa mejora estrictamente (`candidate > previous[available_budget]`), garantizando desempate determinista.
  - La reconstrucción hacia atrás recorre los índices $i = n-1, \ldots, 0$, recolectando los índices seleccionados y calculando costos/detalles por índice sin búsquedas por nombre.
  - El parámetro `record_trace: bool = False` permite omitir la creación de $n(B+1)$ objetos `DpTraceEntry` y logs `DEBUG` durante benchmarks puros, o activarlos con `--trace` para auditoría completa.
  - Siempre expone `dp_last_row = tuple(reductions)` ($DP[n][0..B]$) en `AccelerationResult`.

### 4.3 Deducción formal de tiempo y espacio

- **Tiempo:** Se procesan $n$ etapas y hasta $B+1$ estados de presupuesto por etapa ($n(B+1)$ celdas), cada una con costo $O(1)$ (consulta, suma condicional, comparación y actualización). La reconstrucción toma $O(n)$. Por tanto:

$$
T(n, B) = O(n \cdot B) \quad (\Theta(nB) \text{ con traza completa}).
$$

- **Espacio:** El vector `reductions` y `previous` ocupan $O(B)$; la matriz de reconstrucción `choices` ocupa $\Theta(nB)$ booleanos; y cuando `record_trace=True`, `dp_trace` almacena $n(B+1)$ objetos `DpTraceEntry`. En conjunto:

$$
S_{\text{valor}}(B) = O(B), \qquad S_{\text{reconstrucción/traza}}(n, B) = \Theta(nB).
$$

### 4.4 Carácter pseudo-polinomial y NP-dureza débil

Si $k = \lceil \log_2(B+1) \rceil$ es el número de bits para codificar $B$, entonces $B < 2^k$ y para familias donde $B = \Theta(2^k)$ se tiene:

$$
T(n, B) = O(n \cdot B) = O(n \cdot 2^k).
$$

El algoritmo es eficiente cuando $B$ es numéricamente moderado, pero exponencial en la longitud binaria de $B$. Esto caracteriza a **CHAIN-ACCEL-DEC** como $\mathrm{NP}$-difícil en **sentido débil**, sin contradecir su $\mathrm{NP}$-completitud. Por inducción sobre $i \in \{0,\ldots,n\}$, la recurrencia explora de forma exhaustiva las dos particiones de soluciones válidas (`skip` vs. `take`), por lo que `OptimizeAcceleration` es exacto.

---

## 5. Validación Experimental de la Parte I (Instancia Oficial G3)

### 5.1 Parámetros e instancia de entrada

Archivo oficial: `data/entrada_G3_mochila_20_nodos.json`.

- Número de etapas: $n = 20$ (`E01` a `E20`).
- Presupuesto de aceleración: $B = 72$.
- Duración base acumulada: $T_{base} = \sum_{i=1}^{20} t_i = 501$.

| Etapa | $t_i$ | $c_i$ | $d_i$ | $t_i - d_i$ | ¿Acelerada? |
|---:|---:|---:|---:|---:|:---:|
| `E01` | 18 | 7 | 5 | 13 | No |
| `E02` | 24 | 12 | 9 | 15 | **Sí** |
| `E03` | 16 | 5 | 4 | 12 | **Sí** |
| `E04` | 30 | 16 | 12 | 18 | **Sí** |
| `E05` | 22 | 9 | 6 | 16 | No |
| `E06` | 27 | 13 | 10 | 17 | **Sí** |
| `E07` | 20 | 10 | 7 | 13 | No |
| `E08` | 35 | 17 | 13 | 22 | **Sí** |
| `E09` | 19 | 7 | 5 | 14 | No |
| `E10` | 25 | 12 | 9 | 16 | No |
| `E11` | 31 | 15 | 11 | 20 | No |
| `E12` | 23 | 9 | 7 | 16 | **Sí** |
| `E13` | 29 | 14 | 10 | 19 | No |
| `E14` | 17 | 6 | 4 | 13 | No |
| `E15` | 28 | 11 | 8 | 20 | No |
| `E16` | 34 | 16 | 12 | 22 | No |
| `E17` | 21 | 8 | 6 | 15 | No |
| `E18` | 26 | 12 | 9 | 17 | No |
| `E19` | 32 | 15 | 11 | 21 | No |
| `E20` | 24 | 10 | 7 | 17 | No |

### 5.2 Solución óptima, costos y tiempo de ejecución

Los resultados persistidos en `resultados/entrada_G3_aceleracion.json` y `resultados/comparativa_rendimiento.csv` reportan:

- **Duración base ($T_{base}$):** `501`
- **Reducción máxima ($D^* = DP[20][72]$):** `55`
- **Duración final óptima ($T_{opt}$):** `446` (`501 - 55`)
- **Costo total utilizado ($C(A^*)$):** `72` (uso exacto del presupuesto $B = 72$)
- **Etapas aceleradas ($A^*$):** `["E02", "E03", "E04", "E06", "E08", "E12"]`
- **Estados evaluados en traza DP:** $20 \times (72 + 1) = 1460$ estados (`resultados/entrada_G3_aceleracion_traza.json`)
- **Tiempo de ejecución registrado (con exportación y traza completa de 1460 estados y logging DEBUG):** `57.36 ms` (`0.05736 s`)

Detalle de las etapas seleccionadas:

| Etapa | Costo $c_i$ | Reducción $d_i$ | Duración resultante $t_i - d_i$ |
|---|---:|---:|---:|
| `E02` | 12 | 9 | 15 |
| `E03` | 5 | 4 | 12 |
| `E04` | 16 | 12 | 18 |
| `E06` | 13 | 10 | 17 |
| `E08` | 17 | 13 | 22 |
| `E12` | 9 | 7 | 16 |
| **Total** | **72** | **55** | **100** *(vs. 155 sin acelerar)* |

### 5.3 Traza de reconstrucción DP desde $(20, 72)$ hasta $(0, 0)$

A partir de la tabla registrada en `resultados/entrada_G3_aceleracion_traza.json`, el recorrido inverso de reconstrucción evalúa las 20 etapas desde el estado final $(i = 20, b = 72)$:

| Paso inverso ($i$) | Etapa | Presupuesto $b$ | $DP[i][b]$ | Alternativa `skip` ($DP[i-1][b]$) | Alternativa `take` ($DP[i-1][b-c_i] + d_i$) | Decisión | Presupuesto restante |
|---:|---|---:|---:|---:|---:|:---:|---:|
| 20 | `E20` | 72 | 55 | 55 | $48 + 7 = 55$ | `skip` | 72 |
| 19 | `E19` | 72 | 55 | 55 | $43 + 11 = 54$ | `skip` | 72 |
| 18 | `E18` | 72 | 55 | 55 | $46 + 9 = 55$ | `skip` | 72 |
| 17 | `E17` | 72 | 55 | 55 | $49 + 6 = 55$ | `skip` | 72 |
| 16 | `E16` | 72 | 55 | 55 | $43 + 12 = 55$ | `skip` | 72 |
| 15 | `E15` | 72 | 55 | 55 | $46 + 8 = 54$ | `skip` | 72 |
| 14 | `E14` | 72 | 55 | 55 | $50 + 4 = 54$ | `skip` | 72 |
| 13 | `E13` | 72 | 55 | 55 | $45 + 10 = 55$ | `skip` | 72 |
| **12** | **`E12`** | **72** | **55** | 54 | **$48 + 7 = 55$** | **`take`** | **63** |
| 11 | `E11` | 63 | 48 | 48 | $36 + 11 = 47$ | `skip` | 63 |
| 10 | `E10` | 63 | 48 | 48 | $39 + 9 = 48$ | `skip` | 63 |
| 9 | `E09` | 63 | 48 | 48 | $43 + 5 = 48$ | `skip` | 63 |
| **8** | **`E08`** | **63** | **48** | 47 | **$35 + 13 = 48$** | **`take`** | **46** |
| 7 | `E07` | 46 | 35 | 35 | $27 + 7 = 34$ | `skip` | 46 |
| **6** | **`E06`** | **46** | **35** | 32 | **$25 + 10 = 35$** | **`take`** | **33** |
| 5 | `E05` | 33 | 25 | 25 | $18 + 6 = 24$ | `skip` | 33 |
| **4** | **`E04`** | **33** | **25** | 18 | **$13 + 12 = 25$** | **`take`** | **17** |
| **3** | **`E03`** | **17** | **13** | 9 | **$9 + 4 = 13$** | **`take`** | **12** |
| **2** | **`E02`** | **12** | **9** | 5 | **$0 + 9 = 9$** | **`take`** | **0** |
| 1 | `E01` | 0 | 0 | 0 | $c_1 = 7 > 0$ | `skip` | 0 |

Nótese que `DP[n][0..72]` completo queda guardado en `dp_last_row` dentro de `resultados/entrada_G3_aceleracion.json` y las 1460 transiciones $(i, b)$ en `resultados/entrada_G3_aceleracion_traza.json`.

---

# PARTE II: Cobertura Mínima de Auditoría Normativa

Esta parte formaliza la selección del número mínimo de etapas o interacciones de un flujo de trabajo para cubrir todas las categorías de riesgo normativo al menos una vez.

---

## 6. Formalización del problema: AUDIT-COVER-DEC y AUDIT-COVER-OPT

### 6.1 Parámetros y tamaño de la entrada

- $n \in \mathbb{Z}_{\geq 1}$: número de interacciones o etapas candidatas a auditar.
- $r \in \mathbb{Z}_{\geq 1}$: número de categorías de riesgo normativo distintas.

### 6.2 Entradas, salidas y restricciones

Una instancia está definida por $(\mathcal{U}, \mathcal{I})$:

1. **Universo de riesgos:** $\mathcal{U} = \{R_1, \ldots, R_r\}$ con $|\mathcal{U}| = r$.
2. **Colección de interacciones candidatas:** $\mathcal{I} = \{S_1, \ldots, S_n\}$ con $S_i \subseteq \mathcal{U}$.
3. *(En `AUDIT-COVER-DEC`)* Un entero umbral $k \in \mathbb{Z}_{\geq 0}$ ($0 \leq k \leq n$).

- **Objetivo de optimización (`AUDIT-COVER-OPT`):**

$$
\min_{C \subseteq \{1,\ldots,n\}} |C| = \min_{x \in \{0,1\}^n} \sum_{i=1}^{n} x_i
\qquad\text{sujeto a}\qquad
\bigcup_{i \in C} S_i = \mathcal{U}.
$$

- **Condición previa de factibilidad global:**

$$
\bigcup_{i=1}^{n} S_i = \mathcal{U}.
$$

Si esta condición no se cumple, la instancia es infactible (`feasible = false`). Aquí se minimiza cardinalidad ($|C|$); el caso ponderado por costo de auditoría corresponde a una extensión posterior.

### 6.3 Tamaño formal de la entrada

Con $L = \sum_{i=1}^{n} |S_i| \leq n \cdot r$, la representación en memoria tiene tamaño estructural $N_{\text{elem}} = |\mathcal{U}| + n + L = O(n \cdot r)$ y longitud binaria:

$$
N_{\text{bits}} = O\left(r + n + L\log(r+1) + \log(k+1)\right).
$$

Como $k \leq n$, no hay parámetros numéricos exponenciales en su longitud de bits.

---

## 7. Pertenencia a NP y Demostración de NP-Dureza (Reducción desde Vertex Cover)

### 7.1 Pertenencia de AUDIT-COVER-DEC a NP

Dado un certificado $C \subseteq \{1,\ldots,n\}$:

1. Se verifica $|C| \leq k$ en $O(n)$.
2. Se construye $K = \bigcup_{i \in C} S_i$ en a lo sumo $O(n \cdot r)$.
3. Se comprueba $\mathcal{U} \subseteq K$ en $O(r)$.

El verificador determinista corre en $T_{\text{verif}}(n, r) = O(n \cdot r)$, tiempo polinomial en la entrada, por lo que $\text{AUDIT-COVER-DEC} \in \mathrm{NP}$.

### 7.2 Reducción polinomial: VERTEX-COVER-DEC $\leq_P$ AUDIT-COVER-DEC

Partiendo de **VERTEX-COVER-DEC** (Karp, 1972; Garey & Johnson, 1979, problema GT1), dada una instancia $I_{\text{VC}} = (G, q)$ con grafo $G = (V, E)$, $|V| = p$, $|E| = m \geq 1$ y $q \in \mathbb{Z}_{\geq 0}$:

1. **Riesgos (aristas $\to$ universo):** $\mathcal{U} = \{R_e : e \in E\}$, con $r = m$.
2. **Interacciones (vértices $\to$ subconjuntos):** $n = p$ interacciones indexadas, donde cada vértice $v_i \in V$ genera $S_i = \{R_e : e \in E,\ v_i \in e\}$ con $|S_i| = \deg(v_i)$.
3. **Umbral:** $k = \min(q, p)$.

Por construcción se cumple la propiedad clave:

$$
R_e \in S_i \iff v_i \in e \iff v_i \text{ es extremo de } e. \tag{$\ast$}
$$

- **Tiempo de construcción:** crear $\mathcal{U}$ toma $O(m)$, crear las $p$ interacciones vacías toma $O(p)$, recorrer cada arista insertando en los dos extremos toma $O(m)$ (con $\sum_i |S_i| = 2m$), y fijar $k$ toma $O(\log(q+1))$. Total: $T_f(p, m) = O(|V| + |E|)$ (o $O(|V|\cdot |E|)$ con matriz de incidencia), tiempo polinomial.
- **Equivalencia $(\Rightarrow)$:** si $D \subseteq V$ es cobertura de vértices con $|D| \leq q$, entonces $C = \{i : v_i \in D\}$ cumple $|C| = |D| \leq \min(q, p) = k$ y por $(\ast)$ cubre toda categoría $R_e \in \mathcal{U}$.
- **Equivalencia $(\Leftarrow)$:** si $C \subseteq \{1,\ldots,n\}$ con $|C| \leq k$ cubre todo $\mathcal{U}$, entonces $D = \{v_i : i \in C\}$ cumple $|D| = |C| \leq k \leq q$ y por $(\ast)$ incide en toda arista $e \in E$.

En consecuencia, `AUDIT-COVER-DEC` es $\mathrm{NP}$-completo y `AUDIT-COVER-OPT` es $\mathrm{NP}$-difícil. Como `VERTEX-COVER-DEC` sigue siendo $\mathrm{NP}$-completo en grafos de grado máximo $3$ (Garey, Johnson & Stockmeyer, 1976), el problema sigue siendo $\mathrm{NP}$-difícil incluso restringido a *3-Set Cover*.

---

## 8. Algoritmo Exacto (Fuerza Bruta) y Eficiencia

### 8.1 Implementación pura con generadores perezosos

En `src/auditoria/solvers/brute_force_solver.py`, la clase `BruteForceAuditSolver` (que implementa el puerto `AuditCoverSolver`) ejecuta:

1. Normalización al universo y validación previa de factibilidad en $O(n \cdot r)$ mediante `FeasibilityChecker.check` (detiene inmediatamente instancias infactibles con `combinations_evaluated = 0`).
2. Manejo explícito de universo vacío ($r = 0 \implies |C| = 0$).
3. Iteración creciente por cardinalidad $k = 1, 2, \ldots, n$ usando `itertools.combinations(nombres, k)` (generador perezoso con espacio auxiliar $O(k)$ en lugar de materializar las $\binom{n}{k}$ tuplas en RAM).
4. Para cada combinación, une los riesgos cubiertos hasta completar $|K| = r$ (corte temprano interno al alcanzar el tamaño del universo). La primera combinación hallada certifica cardinalidad mínima $\mathrm{OPT} = k$.

### 8.2 Deducción formal de $T_{\text{FB}}(n, r)$

En el peor caso (cobertura única de tamaño $n$), se recorren todos los tamaños $k = 1, \ldots, n$. Para cada una de las $\binom{n}{k}$ combinaciones de tamaño $k$:

- El generador entrega la tupla en tiempo amortizado $O(k)$.
- Unir $k$ conjuntos de tamaño a lo sumo $r$ cuesta $O(k \cdot r)$.
- Verificar `len(cubiertas) == total_riesgos` toma $O(1)$.

Sumando sobre todos los tamaños posibles:

$$
T_{\text{FB}}(n, r) = O(n \cdot r) + \sum_{k=1}^{n} \binom{n}{k}\, O(k \cdot r) = O(n \cdot r) + O\left(r \sum_{k=1}^{n} k \binom{n}{k}\right).
$$

Por la identidad $\sum_{k=1}^{n} k \binom{n}{k} = n \cdot 2^{n-1}$:

$$
T_{\text{FB}}(n, r) = O\left(n \cdot r \cdot 2^{n}\right).
$$

Si la instancia tiene óptimo $\mathrm{OPT}$, el algoritmo descarta exactamente $\sum_{k=1}^{\mathrm{OPT}-1} \binom{n}{k}$ combinaciones antes de detenerse durante el nivel $k = \mathrm{OPT}$.

---

## 9. Algoritmo Aproximado Voraz (Greedy) y Cota Armónica

### 9.1 Implementación pura

En `src/auditoria/solvers/greedy_solver.py`, `GreedyAuditSolver` (intercambiable bajo `AuditCoverSolver`):

1. Proyecta las interacciones sobre el universo con `FeasibilityChecker.normalize` y valida factibilidad con `FeasibilityChecker.check` en $O(n \cdot r)$.
2. Mantiene `restantes = set(universe_set)`, el conjunto auxiliar `usadas: set[str]` para consulta $O(1)$ de etapas ya elegidas y la lista `seleccionadas: list[str]` para preservar el orden cronológico de selección.
3. En cada iteración mientras `restantes` no esté vacío, selecciona la interacción no usada que maximiza `len(riesgos & restantes)` (desempate determinista por primera aparición con comparación estricta `>`), actualiza `restantes` y registra opcionalmente un `AuditTraceStep`.

### 9.2 Deducción formal de $T_{\text{greedy}}(n, r) = O(n \cdot r^2)$

1. **Preproceso y factibilidad:** filtrar las $n$ interacciones al universo y comprobar $\bigcup_i S_i = \mathcal{U}$ toma $O(n \cdot r)$.
2. **Número de iteraciones:** cada paso cubre al menos $1$ riesgo nuevo y elige $1$ interacción nueva, por lo que hay a lo sumo $\min(n, r)$ iteraciones.
3. **Costo por iteración:** recorre las $n$ interacciones; si `nombre in usadas` toma $O(1)$ en conjunto hash y calcular `riesgos & restantes` toma $O(|S_i|) \subseteq O(r)$. Así, cada elección cuesta $O(n \cdot r)$.

Sumando todas las iteraciones:

$$
T_{\text{greedy}}(n, r) = O(n \cdot r) + O\left(n \cdot r \cdot \min(n, r)\right) = O\left(n \cdot r \cdot \min(n, r)\right) \subseteq O\left(n \cdot r^2\right).
$$

### 9.3 Garantía de aproximación: Cota armónica $H(d) \leq H_r$

**Teorema (Johnson, 1974; Chvátal, 1979).** *Sea $d = \max_i |S_i|$ el máximo número de categorías cubiertas por una sola interacción, $\mathrm{OPT} = |C^*|$ el óptimo exacto y $\mathrm{SOL} = |C_{\text{greedy}}|$ la solución voraz. Entonces:*

$$
\mathrm{SOL} \leq H(d) \cdot \mathrm{OPT} \leq H_r \cdot \mathrm{OPT},
$$

*donde $H(m) = \sum_{j=1}^{m} \frac{1}{j} \leq \ln(m) + 1$.*

**Demostración por distribución de precios (Chvátal, 1979):** En cada iteración $t$ en que el voraz cubre $|\Delta_t|$ categorías nuevas, se asigna el precio $p(R) = 1 / |\Delta_t|$ a cada categoría $R \in \Delta_t$. Así, $\mathrm{SOL} = \sum_{j=1}^{r} p(R_{\pi(j)})$ siguiendo el orden de cobertura $\pi$. Al inicio de la iteración que cubre a $R_{\pi(j)}$, quedan $u_j \geq r - j + 1$ categorías descubiertas. Como $C^*$ cubre esas $u_j$ categorías con a lo sumo $\mathrm{OPT}$ conjuntos, por promedio al menos un conjunto de $C^*$ cubre $\geq u_j / \mathrm{OPT}$ nuevas categorías, y el voraz elige un conjunto con $|\Delta_t| \geq u_j / \mathrm{OPT} \geq (r - j + 1) / \mathrm{OPT}$. Luego $p(R_{\pi(j)}) \leq \mathrm{OPT} / (r - j + 1)$, y al sumar sobre $j=1,\ldots,r$ resulta $\mathrm{SOL} \leq H_r \cdot \mathrm{OPT}$. Refinando el argumento sobre el primer elemento cubierto de cada conjunto óptimo $S^* \in C^*$ de tamaño $|S^*| \leq d$, el costo total cargado a cada $S^*$ queda acotado por $H(|S^*|) \leq H(d)$.

---

## 10. Validación Experimental de la Parte II (Instancia Oficial G3)

Los artefactos reproducibles se encuentran en `resultados/entrada_G3_auditoria_greedy.json`, `resultados/entrada_G3_auditoria_fuerza_bruta.json` y `resultados/entrada_G3_auditoria_comparativa.json`.

### 10.1 Parámetros de la instancia

| Parámetro | Valor |
|---|---|
| Interacciones candidatas $n$ | $20$ (`E01` a `E20`) |
| Categorías de riesgo $r = |\mathcal{U}|$ | $12$ (`R01` a `R12`) |
| Cobertura máxima individual $d = \max_i |S_i|$ | $4$ |
| Factibilidad $\bigcup_i S_i = \mathcal{U}$ | Sí (`feasible = true`) |

### 10.2 Solución exacta (Fuerza Bruta)

- **Selección óptima:** `["E01", "E03", "E05", "E10"]` ($\mathrm{OPT} = 4$).
- **Combinaciones evaluadas:** `1524` ($\binom{20}{1} + \binom{20}{2} + \binom{20}{3} = 1350$ combinaciones descartadas de tamaño $1, 2, 3$, más `174` combinaciones de tamaño $4$ hasta hallar la primera cobertura completa).
- **Tiempo medido (`perf_counter`):** `1.062919 ms` (`0.001063 s`).

| Interacción | Categorías cubiertas ($S_i$) |
|---|---|
| `E01` | `R01`, `R02`, `R03`, `R10` |
| `E03` | `R01`, `R06`, `R07`, `R12` |
| `E05` | `R04`, `R10`, `R11` |
| `E10` | `R02`, `R05`, `R08`, `R09` |

### 10.3 Solución voraz y traza paso a paso

- **Selección voraz:** `["E01", "E16", "E06", "E03"]` ($\mathrm{SOL} = 4$).
- **Tiempo medido (`perf_counter`):** `0.088427 ms` (`0.000088 s`).

| Paso | Etapa elegida | Riesgos nuevos cubiertos | Aporte marginal | Total cubiertos | Restantes |
|---:|---|---|---:|---:|---:|
| 1 | `E01` | `R01, R02, R03, R10` | 4 | 4 | 8 |
| 2 | `E16` | `R04, R05, R09, R12` | 4 | 8 | 4 |
| 3 | `E06` | `R07, R08, R11` | 3 | 11 | 1 |
| 4 | `E03` | `R06` | 1 | 12 | 0 |

Esta traza completa está persistida en `resultados/entrada_G3_auditoria_greedy.json` y `resultados/entrada_G3_auditoria_comparativa.json`.

### 10.4 Verificación de cotas armónicas y razón empírica

- **Cota estricta por tamaño máximo de conjunto ($d = 4$):** $H(4) = 1 + \frac{1}{2} + \frac{1}{3} + \frac{1}{4} = 2.083333$.
- **Cota general por tamaño del universo ($r = 12$):** $H_{12} = \sum_{j=1}^{12} \frac{1}{j} = 3.103211$.
- **Razón empírica:** $\rho = \mathrm{SOL} / \mathrm{OPT} = 4 / 4 = 1.0 \leq H(4) = 2.083333 \leq H_{12} = 3.103211$.

El voraz alcanza en esta instancia el mismo tamaño óptimo que la búsqueda exhaustiva ($\rho = 1.0$), siendo aproximadamente $12\times$ más rápido en la corrida medida (`0.0884 ms` frente a `1.0629 ms`).

---

# CONSOLIDACIÓN DE EVIDENCIAS Y TIEMPOS

Todas las métricas consolidadas en `resultados/comparativa_rendimiento.csv` provienen de una única ejecución reproducible con:

```bash
python src/main.py --mode todo --trace --save-results resultados data/entrada_G3_mochila_20_nodos.json
```

| Parte | Algoritmo | Tiempo (ms) | Valor obtenido | Métrica | Artefacto de evidencia |
|---|---|---:|---:|---|---|
| Parte 1 (Aceleración) | `dp_mochila_01` | `57.36` | `55` | `reduccion_maxima` | `resultados/entrada_G3_aceleracion.json`, `resultados/entrada_G3_aceleracion_traza.json` |
| Parte 2 (Auditoría) | `greedy` | `0.088427` | `4` | `etapas_auditadas` | `resultados/entrada_G3_auditoria_greedy.json` |
| Parte 2 (Auditoría) | `fuerza_bruta` | `1.062919` | `4` | `etapas_auditadas` | `resultados/entrada_G3_auditoria_fuerza_bruta.json` |

*(Nota: el tiempo de Parte 1 incluye la construcción de las `1460` entradas `DpTraceEntry` y `1460` escrituras de log `DEBUG`; en ejecución pura sin `--trace`, la tabla DP sin E/S toma $< 1\text{ ms}$.)*

---

## Referencias Bibliográficas

1. **Chvátal, V.** (1979). *A greedy heuristic for the set-covering problem*. Mathematics of Operations Research, 4(3), 233–235.
2. **Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C.** (2022). *Introduction to Algorithms* (4th ed., Cap. 34–35). MIT Press.
3. **Garey, M. R., & Johnson, D. S.** (1979). *Computers and Intractability: A Guide to the Theory of NP-Completeness*. W. H. Freeman.
4. **Garey, M. R., Johnson, D. S., & Stockmeyer, L.** (1976). *Some simplified NP-complete graph problems*. Theoretical Computer Science, 1(3), 237–267.
5. **Johnson, D. S.** (1974). *Approximation algorithms for combinatorial problems*. Journal of Computer and System Sciences, 9(3), 256–278.
6. **Karp, R. M.** (1972). *Reducibility among combinatorial problems*. En R. E. Miller & J. W. Thatcher (Eds.), Complexity of Computer Computations (pp. 85–103). Plenum Press.
