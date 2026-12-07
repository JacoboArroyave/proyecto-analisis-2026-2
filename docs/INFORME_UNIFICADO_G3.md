<div class="cover-page" align="center" style="padding: 90px 24px 60px 24px; text-align: center;">

<p style="font-size: 13pt; letter-spacing: 1.5px; text-transform: uppercase; color: #334155; margin-bottom: 6px;">
  <strong>Universidad de Caldas</strong>
</p>
<p style="font-size: 11.5pt; color: #475569; margin-top: 0; margin-bottom: 48px;">
  Facultad de Inteligencia Artificial e Ingenierías
</p>

<hr style="width: 60%; border: 0; border-top: 2px solid #1e3a8a; margin: 0 auto 36px auto;" />

<h1 style="font-size: 22pt; color: #0f172a; margin-bottom: 14px; border: none;">
  Informe Técnico y Teórico
</h1>
<p style="font-size: 13pt; color: #1e293b; margin-top: 0; margin-bottom: 18px;">
  <strong>Análisis de Complejidad, Reducción de NP-Dureza, Variantes y Validación Experimental</strong>
</p>
<p style="font-size: 11pt; color: #475569; margin-bottom: 48px;">
  Subproyecto 3 (Grupo 3): Ruta crítica con aceleración bajo presupuesto y cobertura mínima de auditoría
</p>

<hr style="width: 60%; border: 0; border-top: 1px solid #cbd5e1; margin: 0 auto 42px auto;" />

<p style="font-size: 11.5pt; color: #0f172a; margin-bottom: 6px;"><strong>Integrantes</strong></p>
<p style="font-size: 11.5pt; color: #334155; margin-top: 0; margin-bottom: 28px;">
  Jacobo Arroyave Ortiz<br/>
  Camilo Niño Gálvez
</p>

<p style="font-size: 11pt; color: #0f172a; margin-bottom: 4px;"><strong>Asignatura</strong></p>
<p style="font-size: 11pt; color: #334155; margin-top: 0; margin-bottom: 22px;">
  Análisis y Diseño de Algoritmos (ADAG 2026-B)
</p>

<p style="font-size: 11pt; color: #0f172a; margin-bottom: 4px;"><strong>Docente</strong></p>
<p style="font-size: 11pt; color: #334155; margin-top: 0; margin-bottom: 44px;">
  Doc. Luz Enith Guerrero Mendieta
</p>

<p style="font-size: 10.5pt; color: #64748b; margin-top: 32px;">
  Manizales, Caldas — Diciembre 07, 2026
</p>

</div>

<div style="page-break-after: always;"></div>

# Informe Técnico — Análisis de Complejidad, Reducción de NP-Dureza, Variantes y Validación Experimental

**Subproyecto 3 (Grupo 3):** Ruta crítica con aceleración bajo presupuesto y cobertura mínima de auditoría  
**Integrantes:** Jacobo Arroyave Ortiz, Camilo Niño Gálvez  
**Asignatura:** Análisis y Diseño de Algoritmos (ADAG 2026-B) — Doc. Luz Enith Guerrero Mendieta  
**Instancia oficial evaluada:** [`data/entrada_G3_mochila_20_nodos.json`](../data/entrada_G3_mochila_20_nodos.json) ($n = 20,\ B = 72,\ B_{\text{conj}} = 100,\ r = 12,\ T_{\text{base}} = 501$)  
**Instancia contraejemplo DAG:** [`data/ejemplo_dag_contraejemplo.json`](../data/ejemplo_dag_contraejemplo.json) ($n = 4,\ m = 4,\ B = 6$)

---

## Alcance del Documento

Este informe presenta la formalización matemática, el tamaño binario de entrada, las demostraciones de pertenencia a $\mathrm{NP}$ y $\mathrm{NP}$-dureza por reducción polinomial, la deducción explícita de las cotas temporales $T(n)$ y espaciales, el análisis de las tres variantes obligatorias de la Sección 4.4 y la validación empírica reproducible del **Subproyecto 3**:

- **Parte I — Aceleración óptima de la cadena bajo presupuesto:** seleccionar un subconjunto de etapas de una cadena secuencial bajo presupuesto entero $B$, minimizando la duración total mediante programación dinámica exacta (Mochila 0/1) en $O(n \cdot B)$.
- **Parte II — Cobertura mínima de auditoría normativa:** seleccionar el menor número de etapas o interacciones que cubra todo el universo de riesgos $\mathcal{U}$, contrastando búsqueda exacta por fuerza bruta ($O(n \cdot r \cdot 2^n)$) frente al algoritmo aproximado voraz ($O(n \cdot r \cdot \min(n, r))$) con garantía armónica $H(d) \leq H_r$.
- **Parte III — Tres variantes obligatorias (Sección 4.4):**
  1. **Variante 1:** Cobertura ponderada por costo de auditoría usando `variaciones_auditoria` (`WeightedGreedyAuditSolver` vs. `WeightedBruteForceAuditSolver`, cota $H(d)$).
  2. **Variante 2:** Presupuesto conjunto (`presupuesto_conjunto_aceleracion_y_auditoria = 100`) evaluando el sobrecosto de auditoría y la pérdida de reducción de tiempo mediante consulta $O(1)$ sobre `dp_last_row`.
  3. **Variante 3:** Etapas en paralelo sobre un grafo acíclico dirigido (DAG): orden topológico y ruta crítica en $\Theta(n + m)$, enumeración exacta en $O(2^n(n + m))$, heurística iterativa en $O(n(n + m))$ y contraejemplo formal de suboptimalidad heurística.
- **Parte IV — Validación experimental reproducible y análisis asintótico:** experimentos controlados con semilla fija (`--seed 42`, `--reps 5`, `time.perf_counter()`), regresión $y_{\text{hat}} = c \cdot f(n)$ con $R^2$ y cocientes empíricos $T_{\text{medido}}/f(n)$ sobre al menos 5 tamaños crecientes para cada algoritmo.

---

# PARTE I: Aceleración de la Ruta Crítica bajo Presupuesto

En la instancia oficial, el flujo base forma una cadena estrictamente secuencial (`E01` $\to$ `E02` $\to \dots \to$ `E20`); por consiguiente, todas las etapas pertenecen a la única ruta crítica y la duración total del proyecto coincide con la suma de las duraciones individuales.

---

## 1. Formalización del problema: `CHAIN-ACCEL-DEC` y `CHAIN-ACCEL-OPT`

### 1.1 Instancia de entrada

Una instancia de **CHAIN-ACCEL-DEC** está definida por:

- Un entero positivo $n$, número de etapas de la cadena.
- Una secuencia de $n$ etapas (`Stage`), indexadas por $i \in \{1, \ldots, n\}$, cada una caracterizada por:
  - $t_i \in \mathbb{Z}_{\geq 0}$: duración normal (`duration`).
  - $c_i \in \mathbb{Z}_{\geq 0}$: costo entero de aceleración (`cost`).
  - $d_i \in \mathbb{Z}_{\geq 0}$: reducción de tiempo al acelerar la etapa (`reduction`).
- Un presupuesto entero de aceleración $B \in \mathbb{Z}_{\geq 0}$ (`presupuesto_aceleracion_B`).
- *(Versión de decisión)* Un tiempo meta $T_{\text{meta}} \in \mathbb{Z}_{\geq 0}$.

Toda instancia válida satisface la invariante de dominio:

$$
0 \leq d_i \leq t_i \qquad \forall i \in \{1, \ldots, n\}.
$$

La condición $d_i \leq t_i$ garantiza que acelerar una etapa jamás genere duraciones negativas; en código, `Stage.__post_init__` valida explícitamente esta invariante.

Para un subconjunto de etapas aceleradas $A \subseteq \{1, \ldots, n\}$ se definen:

$$
C(A) = \sum_{i \in A} c_i, \qquad
D(A) = \sum_{i \in A} d_i, \qquad
T_{\text{base}} = \sum_{i=1}^{n} t_i, \qquad
T(A) = T_{\text{base}} - D(A) = \sum_{i=1}^{n} t_i - \sum_{i \in A} d_i.
$$

### 1.2 Versiones de decisión y optimización

- **Decisión (`CHAIN-ACCEL-DEC`):** ¿Existe un subconjunto $A \subseteq \{1, \ldots, n\}$ tal que

$$
C(A) \leq B \qquad \text{y} \qquad T(A) \leq T_{\text{meta}}?
$$

- **Optimización (`CHAIN-ACCEL-OPT`):** Hallar $A^* \subseteq \{1, \ldots, n\}$ que maximice la reducción acumulada $D(A)$ (equivalentemente, minimice $T(A) = T_{\text{base}} - D(A)$) sujeto a $C(A) \leq B$. Exigir $T(A) \leq T_{\text{meta}}$ equivale directamente a exigir $D(A) \geq T_{\text{base}} - T_{\text{meta}}$.

### 1.3 Tamaño binario de la entrada

Sean $M_t = \max_i t_i$, $M_c = \max_i c_i$ y $M_d = \max_i d_i$. Midiendo el tamaño de entrada en bits (reservando 1 bit para valores iguales a cero):

$$
|x| = \sum_{i=1}^{n} \lfloor \log_2(t_i + 1) + 1 \rfloor + \sum_{i=1}^{n} \lfloor \log_2(c_i + 1) + 1 \rfloor + \sum_{i=1}^{n} \lfloor \log_2(d_i + 1) + 1 \rfloor + \lfloor \log_2(B + 1) + 1 \rfloor + \lfloor \log_2(T_{\text{meta}} + 1) + 1 \rfloor.
$$

Asintóticamente, la longitud binaria de la instancia es:

$$
N = O\left(n \log(M_t + 1) + n \log(M_c + 1) + n \log(M_d + 1) + \log(B + 1) + \log(T_{\text{meta}} + 1)\right).
$$

La separación entre la magnitud numérica $B$ y su longitud en bits $\Theta(\log B)$ es esencial para interpretar la complejidad pseudo-polinomial del algoritmo exacto.

---

## 2. Pertenencia de `CHAIN-ACCEL-DEC` a $\mathrm{NP}$

Sea $A \subseteq \{1, \ldots, n\}$ un certificado candidato (codificado como vector binario de $n$ bits, de tamaño $O(n) \subseteq O(N)$). Un verificador determinista recorre las $n$ etapas en una única pasada y calcula:

1. $T_{\text{base}} = \sum_{i=1}^{n} t_i$ (`base_duration`).
2. $C(A) = \sum_{i \in A} c_i$ (`total_cost`).
3. $D(A) = \sum_{i \in A} d_i$ (`total_reduction`).
4. $T(A) = T_{\text{base}} - D(A)$ (`total_duration`).

El verificador acepta si y solo si $C(A) \leq B$ y $T(A) \leq T_{\text{meta}}$. Las sumas y comparaciones enteras requieren tiempo polinomial en la longitud binaria de los operandos, y se efectúan $O(n)$ operaciones aritméticas en total. Por tanto:

$$
\text{CHAIN-ACCEL-DEC} \in \mathrm{NP}.
$$

---

## 3. Demostración de $\mathrm{NP}$-Dureza: Reducción desde Mochila 0/1

### 3.1 Problema de origen (`KNAPSACK-DEC`)

Dada una instancia $I_{\text{K}} = \left(\{(w_i, v_i)\}_{i=1}^{n},\ W,\ V\right)$ con pesos $w_i \in \mathbb{Z}_{\geq 0}$, valores $v_i \in \mathbb{Z}_{\geq 0}$, capacidad $W \in \mathbb{Z}_{\geq 0}$ y umbral de valor $V \in \mathbb{Z}_{\geq 0}$, **KNAPSACK-DEC** (Karp, 1972; Garey & Johnson, 1979) pregunta si existe $S \subseteq \{1, \ldots, n\}$ tal que $\sum_{i \in S} w_i \leq W$ y $\sum_{i \in S} v_i \geq V$.

### 3.2 Función de transformación polinomial $f$

A partir de $I_{\text{K}}$ se construye una instancia $f(I_{\text{K}}) = \left(\{(t_i, c_i, d_i)\}_{i=1}^{n},\ B,\ T_{\text{meta}}\right)$ de **CHAIN-ACCEL-DEC** poniendo, para todo $i \in \{1, \ldots, n\}$:

$$
c_i = w_i, \qquad d_i = v_i, \qquad t_i = v_i, \qquad B = W, \qquad T_{\text{meta}} = \sum_{i=1}^{n} v_i - V.
$$

Si $V > \sum_{i=1}^{n} v_i$, la instancia de Mochila es trivialmente negativa y se mapea a una instancia negativa fija ($n = 1, t_1 = 1, c_1 = 1, d_1 = 0, B = 0, T_{\text{meta}} = 0$); en caso contrario, $T_{\text{meta}} \in \mathbb{Z}_{\geq 0}$. La invariante de dominio se satisface porque $0 \leq d_i = v_i = t_i$. Calcular $\sum_{i=1}^{n} v_i - V$ y copiar las $n$ tuplas requiere $O(n)$ operaciones aritméticas, por lo que $f$ es computable en tiempo polinomial respecto al tamaño binario de $I_{\text{K}}$.

### 3.3 Equivalencia bidireccional

- **Dirección $(\Rightarrow)$:** Supóngase que existe $S \subseteq \{1, \ldots, n\}$ con $\sum_{i \in S} w_i \leq W$ y $\sum_{i \in S} v_i \geq V$. Tomando $A = S$:

$$
C(A) = \sum_{i \in A} c_i = \sum_{i \in S} w_i \leq W = B,
$$

$$
T(A) = \sum_{i=1}^{n} t_i - \sum_{i \in A} d_i = \sum_{i=1}^{n} v_i - \sum_{i \in S} v_i \leq \sum_{i=1}^{n} v_i - V = T_{\text{meta}}.
$$

- **Dirección $(\Leftarrow)$:** Supóngase que existe $A \subseteq \{1, \ldots, n\}$ con $C(A) \leq B$ y $T(A) \leq T_{\text{meta}}$. Al sustituir $f$:

$$
\sum_{i \in A} w_i \leq W, \qquad
\sum_{i=1}^{n} v_i - \sum_{i \in A} v_i \leq \sum_{i=1}^{n} v_i - V \implies \sum_{i \in A} v_i \geq V.
$$

Luego $S = A$ es certificado válido de **KNAPSACK-DEC**.

Al existir reducción polinomial $\text{KNAPSACK-DEC} \leq_P \text{CHAIN-ACCEL-DEC}$ y pertenecer el problema destino a $\mathrm{NP}$, se concluye que **CHAIN-ACCEL-DEC es $\mathrm{NP}$-completo** y **CHAIN-ACCEL-OPT es $\mathrm{NP}$-difícil**.

---

## 4. Programación Dinámica Exacta, Complejidad y $\mathrm{NP}$-Dureza Débil

### 4.1 Recurrencia exacta

Sea $DP[i][b]$ la máxima reducción obtenible considerando únicamente las primeras $i$ etapas con presupuesto entero $b \in \{0, \ldots, B\}$:

$$
DP[i][b] =
\begin{cases}
\max\left(DP[i-1][b],\ DP[i-1][b - c_i] + d_i\right), & \text{si } c_i \leq b, \\
DP[i-1][b], & \text{si } c_i > b,
\end{cases}
$$

con caso base $DP[0][b] = 0$ para todo $b \in \{0, \ldots, B\}$. Al no fijar un caso base especial para $b = 0$, las etapas de costo nulo ($c_i = 0$) se incorporan de manera exacta sin tratamiento especial. El óptimo global es $D^* = DP[n][B]$ y $T_{\text{opt}} = \sum_{i=1}^{n} t_i - DP[n][B]$.

En [`src/ruta_optima/application/optimize_acceleration.py`](../src/ruta_optima/application/optimize_acceleration.py), `OptimizeAcceleration` implementa el puerto `AccelerationSolver` copiando `previous = reductions[:]` por etapa (evitando reutilizar una misma etapa varias veces), guardando la matriz booleana `choices[i][b]` únicamente cuando `candidate > previous[b]` (desempate determinista por menor subconjunto ante empates), reconstruyendo los índices en orden inverso en $O(n)$, exponiendo siempre `dp_last_row = tuple(reductions)` ($DP[n][0..B]$) en `AccelerationResult` y haciendo opcional `record_trace` (`DpTraceEntry`) para separar el algoritmo puro de la sobrecarga de trazabilidad.

### 4.2 Deducción formal de $T(n, B)$ y espacio

- **Tiempo:**
  1. Validación inicial y cálculo de `base_duration`: $O(n)$.
  2. Inicialización de `reductions` de longitud $B + 1$: $O(B)$.
  3. Bucle externo de $n$ etapas: copiar `previous = reductions[:]` cuesta $O(B)$, y el bucle interno sobre $b = 0, \ldots, B$ realiza $B + 1$ transiciones de costo $O(1)$ cada una.
  4. Reconstrucción inversa de índices seleccionados y costos: $O(n)$.

Sumando todas las fases:

$$
T_{\text{DP}}(n, B) = O(n) + O(B) + \sum_{i=1}^{n} \Theta(B + 1) + O(n) = O(n \cdot B) \quad \text{(exactamente } \Theta(nB) \text{ para } B \geq 1\text{)}.
$$

- **Espacio:** los arreglos de estado `reductions` y `previous` usan $O(B)$; la matriz booleana de reconstrucción `choices` usa $\Theta(nB)$ bits/referencias; y con `record_trace=True`, `dp_trace` almacena $n(B+1)$ entradas `DpTraceEntry`. Luego $S_{\text{valor}}(B) = O(B)$ y $S_{\text{completo}}(n, B) = \Theta(nB)$.

### 4.3 Por qué $O(n \cdot B)$ es pseudo-polinomial y no contradice la $\mathrm{NP}$-dureza

Un algoritmo es verdaderamente polinomial cuando su tiempo está acotado por un polinomio en el **tamaño en bits de la entrada** $N$. Si $B$ requiere $k = \lceil \log_2(B + 1) \rceil$ bits de codificación, su magnitud numérica satisface $B = \Theta(2^k)$. Sustituyendo en la complejidad obtenida:

$$
T_{\text{DP}}(n, B) = O(n \cdot B) = O(n \cdot 2^k).
$$

El algoritmo crece polinomialmente con $n$ y con el valor numérico $B$, pero **exponencialmente con la longitud binaria $\log_2 B$ de la entrada**. Esto demuestra que `CHAIN-ACCEL-DEC` es **$\mathrm{NP}$-difícil en sentido débil** (Garey & Johnson, 1979): admite solución exacta eficiente cuando $B$ está acotado polinomialmente en $n$, pero es exponencial en codificación binaria general, sin contradecir que $\mathrm{P} \neq \mathrm{NP}$.

---

## 5. Validación de la Parte I sobre la Instancia Oficial G3

Archivo oficial: [`data/entrada_G3_mochila_20_nodos.json`](../data/entrada_G3_mochila_20_nodos.json) ($n = 20$, $B = 72$, $T_{\text{base}} = 501$).

### 5.1 Parámetros por etapa y selección óptima

| Etapa | $t_i$ | $c_i$ | $d_i$ | $t_i - d_i$ | ¿Acelerada? |
|---|---:|---:|---:|---:|:---:|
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

Los resultados persistidos en [`resultados/entrada_G3_aceleracion.json`](../resultados/entrada_G3_aceleracion.json) y [`resultados/comparativa_rendimiento.csv`](../resultados/comparativa_rendimiento.csv) confirman:

- **Duración normal ($T_{\text{base}}$):** `501`
- **Reducción máxima ($D^* = DP[20][72]$):** `55`
- **Duración final óptima ($T_{\text{opt}}$):** `446` (`501 - 55`)
- **Costo total utilizado ($C(A^*)$):** `72` (uso íntegro de $B = 72$)
- **Etapas aceleradas:** `["E02", "E03", "E04", "E06", "E08", "E12"]`
- **Estados DP evaluados con traza:** $20 \times 73 = 1460$ en [`resultados/entrada_G3_aceleracion_traza.json`](../resultados/entrada_G3_aceleracion_traza.json)
- **Tiempo con `--trace` completo (incluyendo 1460 logs `DEBUG`):** `49.095 ms` *(en ejecución pura sin traza ni E/S sobre $n=20$, los benchmarks de Parte IV registran `0.0528 ms` para $B=60$ y `0.1991 ms` para $B=200$)*.

### 5.2 Traza de reconstrucción inversa desde $(20, 72)$ hasta $(0, 0)$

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

Adicionalmente, el vector `dp_last_row` ($DP[20][0..72]$) queda exportado en [`resultados/entrada_G3_aceleracion.json`](../resultados/entrada_G3_aceleracion.json) para inspección o reutilización directa.

---

# PARTE II: Cobertura Mínima de Auditoría Normativa

Esta parte modela la selección del subconjunto mínimo de etapas o interacciones cuya auditoría completa garantice cubrir todas las categorías de riesgo regulatorio.

---

## 6. Formalización del problema: `AUDIT-COVER-DEC` y `AUDIT-COVER-OPT`

### 6.1 Parámetros, entradas, objetivo y tamaño de entrada

- **Parámetros:** $n \in \mathbb{Z}_{\geq 1}$ interacciones candidatas y $r = |\mathcal{U}| \in \mathbb{Z}_{\geq 0}$ categorías de riesgo.
- **Entrada:** universo $\mathcal{U} = \{R_1, \ldots, R_r\}$ y colección de subconjuntos $\mathcal{I} = \{S_1, \ldots, S_n\}$ con $S_i \subseteq \mathcal{U}$ *(más un entero umbral $k \in \{0, \ldots, n\}$ en decisión)*.
- **Condición previa de factibilidad:** $\bigcup_{i=1}^{n} S_i = \mathcal{U}$.
- **Objetivo (`AUDIT-COVER-OPT`):**

$$
\min_{C \subseteq \{1, \ldots, n\}} |C| \qquad \text{sujeto a} \qquad \bigcup_{i \in C} S_i = \mathcal{U}.
$$

- **Tamaño binario de la entrada:** con $L = \sum_{i=1}^{n} |S_i| \leq n \cdot r$, el tamaño estructural es $O(n \cdot r)$ y en bits:

$$
N_{\text{bits}} = O\left(r + n + L \log(r + 1) + \log(k + 1)\right).
$$

---

## 7. Pertenencia a $\mathrm{NP}$ y Demostración de $\mathrm{NP}$-Dureza (Reducción desde `VERTEX-COVER`)

### 7.1 Pertenencia a $\mathrm{NP}$

Dado un certificado $C \subseteq \{1, \ldots, n\}$: (1) verificar $|C| \leq k$ toma $O(n)$; (2) construir la unión $K = \bigcup_{i \in C} S_i$ toma $O(n \cdot r)$; (3) comprobar $\mathcal{U} \subseteq K$ toma $O(r)$. El verificador determinista corre en tiempo polinomial $O(n \cdot r)$, luego $\text{AUDIT-COVER-DEC} \in \mathrm{NP}$.

### 7.2 Reducción polinomial: `VERTEX-COVER-DEC` $\leq_P$ `AUDIT-COVER-DEC`

Dada una instancia de **VERTEX-COVER-DEC** (Karp, 1972; Garey & Johnson, 1979, problema GT1) formada por un grafo no dirigido $G = (V, E)$ con $|V| = p$, $|E| = m \geq 1$ y un entero $q \in \mathbb{Z}_{\geq 0}$, se construye:

1. $\mathcal{U} = \{R_e : e \in E\}$, de cardinalidad $r = m$.
2. $n = p$ interacciones donde cada vértice $v_i \in V$ origina $S_i = \{R_e : e \in E,\ v_i \in e\}$ con $|S_i| = \deg(v_i)$.
3. Umbral $k = \min(q, p)$.

La construcción toma $O(|V| + |E|)$ operaciones (porque $\sum_{i=1}^{p} |S_i| = 2m$) y verifica $R_e \in S_i \iff v_i \in e$:

- **$(\Rightarrow)$** Toda cobertura de vértices $D \subseteq V$ con $|D| \leq q$ induce $C = \{i : v_i \in D\}$ con $|C| \leq k$ tal que cada $R_e$ pertenece al menos al conjunto de un extremo en $D$.
- **$(\Leftarrow)$** Toda cobertura $C \subseteq \{1, \ldots, n\}$ de $\mathcal{U}$ con $|C| \leq k$ induce $D = \{v_i : i \in C\}$ con $|D| \leq k \leq q$ incidente a toda arista $e \in E$.

Por tanto, `AUDIT-COVER-DEC` es **$\mathrm{NP}$-completo** y `AUDIT-COVER-OPT` es **$\mathrm{NP}$-difícil**. Como `VERTEX-COVER-DEC` permanece $\mathrm{NP}$-completo incluso en grafos de grado máximo 3 (Garey, Johnson & Stockmeyer, 1976), el problema sigue siendo $\mathrm{NP}$-difícil incluso restringido a instancias donde cada interacción cubre a lo sumo 3 riesgos.

---

## 8. Algoritmo Exacto (`BruteForceAuditSolver`) y Algoritmo Voraz (`GreedyAuditSolver`)

### 8.1 Fuerza bruta con generadores perezosos y deducción de $T_{\text{FB}}(n, r)$

En [`src/auditoria/solvers/brute_force_solver.py`](../src/auditoria/solvers/brute_force_solver.py), `BruteForceAuditSolver`:

1. Normaliza cada $S_i$ intersectándolo con $\mathcal{U}$ y verifica factibilidad previa en $O(n \cdot r)$ mediante `FeasibilityChecker.check` (si falla, retorna de inmediato con `combinations_evaluated = 0`).
2. Maneja el universo vacío ($\mathcal{U} = \emptyset \implies |C| = 0$).
3. Explora cardinalidades crecientes $k = 1, \ldots, n$ con el generador perezoso `itertools.combinations(nombres, k)` (espacio auxiliar $O(k)$ sin materializar las $\binom{n}{k}$ tuplas en RAM) y corta anticipadamente la unión interna en cuanto $|K| = r$.

Para cada una de las $\binom{n}{k}$ combinaciones de tamaño $k$, generar la tupla cuesta $O(k)$ amortizado y unir $k$ subconjuntos de tamaño $\leq r$ cuesta $O(k \cdot r)$. En el peor caso:

$$
T_{\text{FB}}(n, r) = O(n \cdot r) + \sum_{k=1}^{n} \binom{n}{k}\, O(k \cdot r) = O(n \cdot r) + O\left(r \sum_{k=1}^{n} k \binom{n}{k}\right) = O\left(n \cdot r \cdot 2^{n}\right),
$$

usando la identidad $\sum_{k=1}^{n} k \binom{n}{k} = n \cdot 2^{n-1}$.

### 8.2 Algoritmo voraz y deducción de $T_{\text{greedy}}(n, r) = O(n \cdot r^2)$

En [`src/auditoria/solvers/greedy_solver.py`](../src/auditoria/solvers/greedy_solver.py), `GreedyAuditSolver` normaliza y valida en $O(n \cdot r)$, mantiene `restantes: set[str]` y `usadas: set[str]` ($O(1)$ por consulta), y en cada iteración selecciona la interacción no usada que maximiza `len(riesgos & restantes)` (desempate determinista por comparación estricta `>`):

1. Preproceso y factibilidad: $O(n \cdot r)$.
2. Iteraciones del bucle `while restantes`: cada paso cubre al menos 1 riesgo nuevo y consume 1 interacción distinta, luego ejecuta a lo sumo $\min(n, r)$ iteraciones.
3. Costo por iteración: evalúa las $n$ interacciones restantes calculando la intersección con `restantes` en $O(r)$, totalizando $O(n \cdot r)$ por paso.

Por consiguiente:

$$
T_{\text{greedy}}(n, r) = O(n \cdot r) + \min(n, r) \cdot O(n \cdot r) = O\left(n \cdot r \cdot \min(n, r)\right) \subseteq O\left(n \cdot r^2\right).
$$

### 8.3 Garantía de aproximación: Cota armónica $H(d) \leq H_r$

**Teorema (Johnson, 1974; Chvátal, 1979).** *Sea $d = \max_i |S_i|$ el tamaño máximo de conjunto, $\mathrm{OPT} = |C^*|$ la cobertura óptima y $\mathrm{SOL} = |C_{\text{greedy}}|$ la cardinalidad retornada por el algoritmo voraz. Entonces:*

$$
\mathrm{SOL} \leq H(d) \cdot \mathrm{OPT} \leq H_r \cdot \mathrm{OPT}, \qquad H(m) = \sum_{j=1}^{m} \frac{1}{j} \leq \ln(m) + 1.
$$

**Demostración resumida (cobro amortizado de Chvátal, 1979):** Al seleccionar un conjunto en el paso $t$ que cubre $|\Delta_t|$ riesgos nuevos, cada riesgo $R \in \Delta_t$ recibe precio $p(R) = 1 / |\Delta_t|$, de modo que $\sum_{R \in \mathcal{U}} p(R) = \mathrm{SOL}$. Si una cobertura óptima $C^* = \{S_1^*, \ldots, S_{\mathrm{OPT}}^*\}$ cubre todo $\mathcal{U}$, para cada $S_\ell^* \in C^*$ de tamaño $k_\ell = |S_\ell^*| \leq d$ consideremos sus elementos ordenados según cuándo fueron cubiertos por el voraz; justo antes de cubrir el $(k_\ell - j + 1)$-ésimo riesgo restante de $S_\ell^*$, el mismo conjunto $S_\ell^*$ aún podía cubrir al menos $j$ riesgos por costo $1$, por lo que la regla voraz eligió un conjunto con ganancia $\geq j / 1$ y asignó precio $\leq 1/j$. Sumando sobre los $k_\ell$ elementos de $S_\ell^*$, su carga total es a lo sumo $\sum_{j=1}^{k_\ell} 1/j = H(k_\ell) \leq H(d)$. Sumando sobre los $\mathrm{OPT}$ conjuntos de $C^*$ se obtiene $\mathrm{SOL} \leq H(d) \cdot \mathrm{OPT} \leq H_r \cdot \mathrm{OPT}$.

---

## 9. Validación de la Parte II sobre la Instancia Oficial G3

Artefactos persistidos: [`resultados/entrada_G3_auditoria_greedy.json`](../resultados/entrada_G3_auditoria_greedy.json), [`resultados/entrada_G3_auditoria_fuerza_bruta.json`](../resultados/entrada_G3_auditoria_fuerza_bruta.json) y [`resultados/entrada_G3_auditoria_comparativa.json`](../resultados/entrada_G3_auditoria_comparativa.json).

- **Parámetros:** $n = 20$ (`E01..E20`), $r = 12$ (`R01..R12`), $d = \max_i |S_i| = 4$, instancia factible.
- **Solución exacta (`fuerza_bruta`):** `["E01", "E03", "E05", "E10"]`, $\mathrm{OPT} = 4$, `1524` combinaciones evaluadas ($\binom{20}{1} + \binom{20}{2} + \binom{20}{3} = 1350$ combinaciones descartadas de tamaños $1..3$, más `174` de tamaño $4$), tiempo **`0.78868 ms`**.
- **Solución voraz (`greedy`):** `["E01", "E16", "E06", "E03"]`, $\mathrm{SOL} = 4$, tiempo **`0.077927 ms`** ($\approx 10.1\times$ más rápida que fuerza bruta).

| Paso voraz | Etapa elegida | Riesgos nuevos cubiertos | Aporte marginal | Total cubiertos | Restantes |
|---:|---|---|---:|---:|---:|
| 1 | `E01` | `R01, R02, R03, R10` | 4 | 4 | 8 |
| 2 | `E16` | `R04, R05, R09, R12` | 4 | 8 | 4 |
| 3 | `E06` | `R07, R08, R11` | 3 | 11 | 1 |
| 4 | `E03` | `R06` | 1 | 12 | 0 |

- **Verificación de cotas:** $H(4) = 1 + \frac{1}{2} + \frac{1}{3} + \frac{1}{4} = 2.083333$, $H_{12} = 3.103211$, razón empírica $\rho = 4/4 = 1.0 \leq H(4) \leq H_{12}$.

---

# PARTE III: Variantes Obligatorias de la Sección 4.4

---

## 10. Variante 1 — Cobertura Ponderada por Costo de Auditoría (`Weighted Set Cover`)

### 10.1 Formalización y modelado de `variaciones_auditoria`

En el esquema oficial [`data/entrada_G3_mochila_20_nodos.json`](../data/entrada_G3_mochila_20_nodos.json), cada etapa $i \in \{1, \ldots, n\}$ posee un conjunto de variaciones auditables $V_i \subseteq \{\text{parcial}, \text{completa}\}$ (`variaciones_auditoria`), dando lugar en la instancia G3 a $|\mathcal{O}| = \sum_{i=1}^{20} |V_i| = 35$ opciones `WeightedAuditOption(stage_id, variation_id, cost, covered_risks)`. Cada opción $(i, v) \in \mathcal{O}$ tiene un costo entero $a_{i,v} \in \mathbb{Z}_{\geq 0}$ y cubre un subconjunto $S_{i,v} \subseteq \mathcal{U}$.

- **Restricción estructural por etapa:** para mantener coherencia física del dominio, cada etapa se audita en **a lo sumo una modalidad**:

$$
\sum_{v \in V_i} y_{i,v} \leq 1 \qquad \forall i \in \{1, \ldots, n\}, \qquad y_{i,v} \in \{0, 1\}.
$$

- **Objetivo (`WEIGHTED-AUDIT-OPT`):**

$$
\min \sum_{i=1}^{n} \sum_{v \in V_i} a_{i,v}\, y_{i,v}
\qquad \text{sujeto a} \qquad
\bigcup_{(i,v):\, y_{i,v} = 1} S_{i,v} = \mathcal{U}.
$$

- **Tamaño de entrada:** $N_{\text{bits}} = O\left(|\mathcal{O}| \cdot r \log(r + 1) + \sum_{(i,v) \in \mathcal{O}} \log(a_{i,v} + 1)\right)$.
- **NP-dureza:** `WEIGHTED-AUDIT-OPT` generaliza estrictamente a `AUDIT-COVER-OPT` (basta fijar $|V_i| = 1$ y $a_{i,v} = 1$ para toda etapa), por lo que es inmediatamente $\mathrm{NP}$-difícil y su versión de decisión es $\mathrm{NP}$-completo.

### 10.2 Actualización incremental (`upgrade`) y conservación de la cota de Chvátal $H(d)$

Cuando una etapa dispone de variaciones anidadas $S_{i,\text{parcial}} \subseteq S_{i,\text{completa}}$ con $a_{i,\text{completa}} \geq a_{i,\text{parcial}}$, tomar primero `parcial` y luego necesitar los riesgos extra de `completa` exige actualizar la modalidad sin sumar dos veces el costo base de `parcial`. En [`src/auditoria/solvers/weighted_greedy_solver.py`](../src/auditoria/solvers/weighted_greedy_solver.py), `WeightedGreedyAuditSolver`:

1. Si la etapa `stage_id` aún no ha sido elegida (`action = "select"`), evalúa cada variación con costo marginal $\Delta a = a_{i,v}$ y ganancia $\Delta r = |S_{i,v} \cap R_{\text{rest}}|$.
2. Si la etapa ya tenía elegida `prev_opt` y existe una variación que la contiene (`prev_opt.covered_risks.issubset(option.covered_risks)`), permite reemplazarla (`action = "upgrade"`) pagando únicamente el costo incremental $\Delta a = \max(0,\ a_{i,\text{completa}} - a_{i,\text{parcial}})$ por los riesgos adicionales $\Delta r = |S_{i,\text{completa}} \cap R_{\text{rest}}|$.
3. Selecciona en cada iteración la transición factible que minimiza la razón marginal $\Delta a / \Delta r$ (desempate por mayor $\Delta r$ y menor $\Delta a$).

Esta formulación equivale algebraicamente a una familia de conjuntos independientes con costo incremental no negativo donde cualquier cobertura factible de a lo sumo una variación por etapa tiene disponible su transición desde `parcial` o desde $\emptyset$; en consecuencia, el argumento de precios $p(R) = \Delta a / \Delta r$ de Chvátal (1979) permanece intacto y se mantiene la garantía:

$$
a_{\text{voraz}} \leq H(d) \cdot a^* \leq H_r \cdot a^*,
\qquad d = \max_{(i,v) \in \mathcal{O}} |S_{i,v}|.
$$

### 10.3 Deducción de complejidad de los solvers ponderados

- **`WeightedGreedyAuditSolver`:**
  - Agrupación y chequeo de factibilidad $O(|\mathcal{O}| \cdot r)$ mediante `WeightedFeasibilityChecker`.
  - Cada iteración cubre $\Delta r \geq 1$ nuevos riesgos de $R_{\text{rest}}$, luego hay a lo sumo $\min(|\mathcal{O}|, r)$ pasos (y al haber a lo sumo 2 variaciones anidadas por etapa, a lo sumo $r$ pasos).
  - Cada paso evalúa hasta $|\mathcal{O}|$ opciones realizando intersecciones de costo $O(r)$, es decir $O(|\mathcal{O}| \cdot r)$.
  - Complejidad total:

$$
T_{\text{w-greedy}}(|\mathcal{O}|, r) = O\left(|\mathcal{O}| \cdot r \cdot \min(|\mathcal{O}|, r)\right) \subseteq O\left(|\mathcal{O}| \cdot r^2\right).
$$

- **`WeightedBruteForceAuditSolver` ([`src/auditoria/solvers/weighted_brute_force_solver.py`](../src/auditoria/solvers/weighted_brute_force_solver.py)):**
  - Codifica los riesgos en máscaras de bits (`int` de $r$ bits), ordena las variaciones útiles de cada etapa por `(cost, -bit_count)` y precalcula `suffix_masks` con la cobertura potencial restante desde la etapa `idx`.
  - Ejecuta DFS etapa por etapa ramificando sobre $|V_i| + 1$ alternativas (elegir a lo sumo una variación útil o saltar la etapa), aplicando doble poda exacta: poda por cota superior (`current_cost > best_cost`, y corte del bucle al ordenarse por costo) y poda por infactibilidad sufijo (`(covered_mask | suffix_masks[idx]) != full_mask`).
  - Complejidad en peor caso:

$$
T_{\text{w-exact}} = O\left(r \cdot \prod_{i=1}^{n} (|V_i| + 1)\right) \subseteq O\left(r \cdot 3^n\right) \quad \text{cuando } |V_i| \leq 2.
$$

### 10.4 Resultados oficiales de la Variante 1

Fuente persistida: [`resultados/entrada_G3_variante1_auditoria_ponderada.json`](../resultados/entrada_G3_variante1_auditoria_ponderada.json) ($n = 20$ etapas, $|\mathcal{O}| = 35$ opciones, $r = 12$, $d = 4$).

- **Óptimo exacto (`weighted_fuerza_bruta`):** costo mínimo **$a^* = 24$** usando 4 variaciones (`E01:parcial` [3], `E18:completa` [6], `E19:completa` [7], `E20:completa` [8]), `55281` nodos DFS evaluados con poda, tiempo **`14.434301 ms`**.
- **Voraz ponderado (`weighted_greedy`):** costo **$a_{\text{voraz}} = 26$** (`E01:completa`, `E16:completa`, `E06:completa`, `E03:parcial`), tiempo **`0.125357 ms`** ($\approx 115\times$ más rápido que el exacto).
- **Sobrecosto y cota armónica:** sobrecosto `2`, razón empírica $26 / 24 = 1.083333 \leq H(4) = 2.083333 \leq H_{12} = 3.103211$.

Traza paso a paso del algoritmo voraz ponderado:

| Paso | Acción | Opción elegida | Costo marginal $\Delta a$ | Riesgos nuevos cubiertos | Costo por riesgo ($\Delta a / \Delta r$) | Costo acumulado | Restantes |
|---:|---|---|---:|---|---:|---:|---:|
| 1 | `select` | `E01:completa` | 6 | `R01, R02, R03, R10` | `1.500000` | 6 | 8 |
| 2 | `select` | `E16:completa` | 7 | `R04, R05, R09, R12` | `1.750000` | 13 | 4 |
| 3 | `select` | `E06:completa` | 8 | `R07, R08, R11` | `2.666667` | 21 | 1 |
| 4 | `select` | `E03:parcial` | 5 | `R06` | `5.000000` | 26 | 0 |

---

## 11. Variante 2 — Presupuesto Conjunto de Aceleración y Auditoría (`OptimizeJointBudget`)

### 11.1 Formalización del problema acoplado

Sea $B_{\text{conj}} \in \mathbb{Z}_{\geq 0}$ el presupuesto total compartido (`presupuesto_conjunto_aceleracion_y_auditoria = 100` en la instancia oficial). Se busca elegir simultáneamente un subconjunto de etapas aceleradas $A \subseteq \{1, \ldots, n\}$ y un plan de auditoría factible $M \subseteq \mathcal{O}$ (con a lo sumo una variación por etapa) que maximice la reducción de duración:

$$
\max_{A,\, M} \sum_{i \in A} d_i
\qquad \text{sujeto a} \qquad
\sum_{(i,v) \in M} a_{i,v} + \sum_{i \in A} c_i \leq B_{\text{conj}},
\qquad
\bigcup_{(i,v) \in M} S_{i,v} = \mathcal{U}.
$$

### 11.2 Propiedad de desacoplamiento exacto y reutilización de `dp_last_row` en $O(1)$

Dado que los costos de aceleración $c_i$ y reducción $d_i$ no dependen de qué variaciones se seleccionen en auditoría, y puesto que la función valor de Mochila 0/1 $DP[n][b]$ es **monótona no decreciente** respecto al presupuesto disponible $b$:

1. **Desacoplamiento exacto:** Cualquier solución óptima conjunta minimiza primero el costo de auditoría $a^*$ (`weighted_fuerza_bruta`) para maximizar el presupuesto residual de aceleración $B_{\text{acel}}^* = B_{\text{conj}} - a^*$, y resuelve la DP exacta de la Parte I con presupuesto $B_{\text{acel}}^*$. Si el universo de riesgos es inalcanzable o si $a^* > B_{\text{conj}}$, la instancia conjunta es **infactible** (`feasible = false`, reportando `infeasibility_reason`).
2. **Evaluación aproximada mediante `dp_last_row`:** Como $a_{\text{voraz}} \geq a^*$, el presupuesto residual del plan voraz satisface:

$$
0 \leq B_{\text{acel}}^{\text{voraz}} = B_{\text{conj}} - a_{\text{voraz}} \leq B_{\text{acel}}^* = B_{\text{conj}} - a^*.
$$

En [`src/ruta_optima/application/optimize_joint_budget.py`](../src/ruta_optima/application/optimize_joint_budget.py), `OptimizeJointBudget` ejecuta la DP **una sola vez** con presupuesto $B_{\text{acel}}^*$ y obtiene la reducción de tiempo del plan aproximado mediante acceso directo en **$O(1)$** a la última fila de la tabla DP (`dp_exact.dp_last_row[B_conj - a_voraz]`, marcado con `used_dp_last_row_lookup = true`). Únicamente cuando la rama exacta resulta infactible (y la aproximada es factible, lo cual nunca ocurre si $a^* \leq a_{\text{voraz}}$) existiría fallback de ejecución independiente.

La cota armónica acota automáticamente el sobrecosto de auditoría:

$$
0 \leq \Delta a = a_{\text{voraz}} - a^* \leq \left(H(d) - 1\right) a^*, \qquad
\Delta D = DP[n][B_{\text{conj}} - a^*] - DP[n][B_{\text{conj}} - a_{\text{voraz}}] \geq 0.
$$

### 11.3 Complejidad temporal y espacial

- **Estrategia exacta:** $T_{\text{conj-exact}} = T_{\text{w-exact}} + O(n \cdot (B_{\text{conj}} - a^*))$.
- **Estrategia aproximada:** $T_{\text{conj-aprox}} = O(|\mathcal{O}| \cdot r \cdot \min(|\mathcal{O}|, r) + n \cdot (B_{\text{conj}} - a_{\text{voraz}}))$ de forma autónoma; en comparación conjunta junto a la DP de $B_{\text{acel}}^*$, la evaluación aproximada solo añade el costo del voraz ponderado más $O(1)$ de indexación en `dp_last_row`.

### 11.4 Resultados oficiales de la Variante 2 ($B_{\text{conj}} = 100$)

Fuente persistida: [`resultados/entrada_G3_variante2_presupuesto_conjunto.json`](../resultados/entrada_G3_variante2_presupuesto_conjunto.json).

| Estrategia | Factible | Costo auditoría | Presupuesto aceleración | Plan de auditoría | Reducción obtenida | Duración final | Lectura directa `dp_last_row` |
|---|:---:|---:|---:|---|---:|---:|:---:|
| `exacta` | Sí | `24` ($a^*$) | `76` ($100 - 24$) | `E01:parcial, E18:completa, E19:completa, E20:completa` | **`58`** (`E03, E04, E06, E08, E12, E16`) | **`443`** | `false` (ejecuta DP hasta 76) |
| `aproximada` | Sí | `26` ($a_{\text{voraz}}$) | `74` ($100 - 26$) | `E01:completa, E16:completa, E06:completa, E03:parcial` | **`56`** (`dp_last_row[74]`) | **`445`** | `true` ($O(1)$) |

- **Sobrecosto de auditoría ($\Delta a$):** `2` unidades (`26 - 24`).
- **Pérdida de reducción / penalización en duración ($\Delta D$):** `2` unidades (`58 - 56`, pasando de duración final `443` a `445`).
- **Cota teórica superior de costo de auditoría:** $H(4) \cdot a^* = 2.083333 \times 24 = 50.0$ (muy por encima de `26`).
- **Tiempo total comparativo en CLI con `--trace`:** `47.273447 ms` *(y `14.63467 ms` en el benchmark puro sin traza DP de Parte IV)*.

---

## 12. Variante 3 — Etapas en Paralelo sobre Grafo Acíclico Dirigido (`DAG-ACCEL-OPT`)

### 12.1 Formalización sobre un DAG general

Cuando el flujo (`flujo`) modela dependencias de precedencia generales con bifurcaciones y convergencias paralelas, se define un grafo acíclico dirigido $G = (V, E)$ con $|V| = n$ etapas y $|E| = m$ aristas dirigidas de precedencia $(u, v) \in E$. Para un subconjunto acelerado $A \subseteq V$, la duración efectiva de cada nodo es $\tilde{t}_u(A) = t_u - d_u \cdot \mathbb{1}_{u \in A}$ (garantizando $\tilde{t}_u(A) \geq 0$ por $0 \leq d_u \leq t_u$). El tiempo de finalización más temprano (*Earliest Finish*, $EF$) se define recursivamente por orden topológico:

$$
EF(u) = \tilde{t}_u(A) + \max_{(p, u) \in E} EF(p), \qquad \text{con } \max \emptyset = 0.
$$

- **Makespan del proyecto:** $M(A) = \max_{u \in V} EF(u)$.
- **Objetivo (`DAG-ACCEL-OPT`):**

$$
\min_{A \subseteq V} M(A) \qquad \text{sujeto a} \qquad \sum_{u \in A} c_u \leq B.
$$

- **Tamaño de entrada:** $N_{\text{bits}} = O\left(n \log(M_t + 1) + n \log(M_c + 1) + n \log(M_d + 1) + m \log(n + 1) + \log(B + 1)\right)$.

### 12.2 Cambio estructural respecto a la cadena secuencial ($\mathrm{NP}$-dureza fuerte)

A diferencia de la cadena en serie, donde $M(A) = T_{\text{base}} - \sum_{i \in A} d_i$ es separable y aditiva (permitiendo DP pseudo-polinomial en $O(n \cdot B)$), en un DAG con ramas paralelas el makespan es el **máximo** sobre múltiples caminos dirigidos: acelerar una etapa $u$ solo reduce el makespan si $u$ pertenece simultáneamente a todas las rutas críticas, o si todas las rutas críticas alternativas son acortadas en conjunto. Como demostraron **De, Dunne, Ghosh & Wells (1997)** para el *Discrete Time-Cost Tradeoff Problem* (DTCTP) en redes de proyectos generales, el problema deja de ser aditivo y se vuelve **fuertemente $\mathrm{NP}$-difícil** (no admite algoritmo pseudo-polinomial en $B$ salvo que $\mathrm{P} = \mathrm{NP}$).

### 12.3 Deducción paso a paso de los algoritmos implementados

1. **Orden topológico y ruta crítica en $\Theta(n + m)$ (`DagCriticalPathCalculator`):**  
   En [`src/ruta_optima/application/dag/critical_path_calculator.py`](../src/ruta_optima/application/dag/critical_path_calculator.py), `build_adjacency` construye listas de sucesores, predecesores y grados de entrada deduplicando aristas paralelas en $O(n + m)$. Luego ejecuta el **algoritmo de Kahn** con cola `deque` (rechazando explícitamente grafos con ciclos cuando `len(order) != len(stage_map)`), calcula `ef[u]` recorriendo cada nodo $u$ y sus predecesores en una pasada sobre el orden topológico ($O(n + m)$ porque $\sum_u |\text{pred}(u)| = m$), y ejecuta un DP hacia atrás (`dist_from`) en orden topológico reverso para reconstruir siempre la **ruta crítica lexicográficamente menor** en $O(n + m)$ cuando existen empates de duración:

$$
T_{\text{CP}}(n, m) = \Theta(n + m), \qquad S_{\text{CP}}(n, m) = \Theta(n + m).
$$

2. **Enumeración exacta por subconjuntos factibles en $O(2^n(n + m))$ (`DagExactAccelerationSolver`):**  
   En [`src/ruta_optima/application/dag/exact_solver.py`](../src/ruta_optima/application/dag/exact_solver.py), se calcula el orden topológico y los predecesores indexados **una sola vez** en $O(n + m)$. Luego un DFS recorre los subconjuntos $A \subseteq V$ podando ramas que excedan el presupuesto (`current_cost + stage_cost > budget`). En cada hoja factible evalúa directamente el arreglo lineal `ef[0..n-1]` sobre el orden topológico precalculado en $O(n + m)$ (con desempate por menor costo y menor número de etapas aceleradas). En el peor caso (presupuesto holgado donde los $2^n$ subconjuntos son factibles):

$$
T_{\text{DAG-exact}}(n, m) = O(n + m) + 2^n \cdot O(n + m) = O\left(2^n (n + m)\right).
$$

3. **Heurística iterativa de ruta crítica en $O(n(n + m))$ (`DagHeuristicAccelerationSolver`):**  
   En [`src/ruta_optima/application/dag/heuristic_solver.py`](../src/ruta_optima/application/dag/heuristic_solver.py), parte calculando `base_cp` en $O(n + m)$. En cada paso inspecciona las etapas no aceleradas pertenecientes a `current_cp.critical_path` con $c_i \leq B_{\text{rest}}$ y $d_i > 0$, elige la de mayor razón beneficio/costo $d_i / c_i$ mediante aritmética exacta (`Fraction`, dando prioridad absoluta a $c_i = 0$ si $d_i > 0$, y desempatando por mayor $d_i$ y luego menor índice en la lista de etapas), la marca acelerada, descuenta $c_i$ del presupuesto y recalcula la ruta crítica completa en $O(n + m)$. Como cada etapa se acelera a lo sumo una vez, el ciclo ejecuta a lo sumo $n$ iteraciones:

$$
T_{\text{DAG-heur}}(n, m) = O(n + m) + \sum_{k=1}^{n} O(n + m) = O\left(n(n + m)\right).
$$

### 12.4 Validación en la cadena secuencial G3 y análisis del contraejemplo

- **Sobre la instancia oficial [`data/entrada_G3_mochila_20_nodos.json`](../data/entrada_G3_mochila_20_nodos.json) (`n=20, m=19, B=72`):**  
  Según [`resultados/entrada_G3_variante3_dag.json`](../resultados/entrada_G3_variante3_dag.json), al tratarse de una cadena lineal sin bifurcaciones, tanto `dag_exacto` como `dag_heuristica` logran exactamente el mismo makespan óptimo **`446`** (`makespan_reduction = 55`, coincidiendo con el DP de la Parte I):
  - `dag_exacto`: evalúa `70195` subconjuntos factibles en `157.047298 ms` y selecciona `["E03", "E06", "E08", "E12", "E16", "E18"]` (otro óptimo empatado de costo `72` y reducción `55`).
  - `dag_heuristica`: selecciona `["E03", "E12", "E06", "E08", "E04", "E02"]` en `0.20138 ms` ($\approx 780\times$ más rápida, con `heuristic_is_optimal = true`, `makespan_gap = 0`).

- **Contraejemplo donde la heurística no alcanza el óptimo ([`data/ejemplo_dag_contraejemplo.json`](../data/ejemplo_dag_contraejemplo.json)):**

```mermaid
flowchart LR
    S["S (t=10, c=6, d=5)"] --> A["A (t=10, c=4, d=4)"]
    S --> B["B (t=10, c=4, d=4)"]
    A --> T["T (t=2, c=100, d=0)"]
    B --> T
```

Con presupuesto $B = 6$, la instancia tiene dos caminos simétricos `S -> A -> T` y `S -> B -> T` con makespan base `10 + 10 + 2 = 22`. En [`resultados/ejemplo_dag_variante3_dag.json`](../resultados/ejemplo_dag_variante3_dag.json) se registra:

1. **Comportamiento miope de `dag_heuristica` (`0.024316 ms`):** En la ruta crítica inicial `["S", "A", "T"]`, compara razones $d_A / c_A = 4/4 = 1.0$ frente a $d_S / c_S = 5/6 \approx 0.8333$. Al elegir `A`, gasta `4` de presupuesto (queda `remaining_budget = 2`) y acorta `S -> A -> T` a `18`; sin embargo, la rama paralela `S -> B -> T` permanece en **`22`** y con presupuesto restante `2` ya no puede acelerarse ni `B` ($c_B = 4$) ni `S` ($c_S = 6$). Resultado heurístico: `final_makespan = 22` (**`makespan_reduction = 0`**).
2. **Solución óptima de `dag_exacto` (`0.067628 ms`, `4` subconjuntos):** Acelera el cuello de botella compartido **`S`** (costo `6`), reduciendo simultáneamente ambas ramas paralelas de `22` a **`17`** (`makespan_reduction = 5`).
3. **Brecha demostrada:** `makespan_gap = 5`, `reduction_gap = 5`, `heuristic_is_optimal = false`. Esto ilustra de manera constructiva por qué una heurística local guiada por razones $d_i / c_i$ sobre una sola ruta crítica no posee garantía de optimalidad en DAGs paralelos.

---

# PARTE IV: Validación Experimental Reproducible y Análisis Asintótico

---

## 13. Metodología experimental y consolidación oficial

Todas las pruebas empíricas de escalabilidad fueron generadas mediante [`scripts/benchmark_runner.py`](../scripts/benchmark_runner.py) y graficadas con [`scripts/plot_benchmarks.py`](../scripts/plot_benchmarks.py) bajo condiciones controladas:

- **Semilla fija:** `--seed 42` y `--reps 5` repeticiones medidas por punto experimental (con corrida de calentamiento *warm-up* previa).
- **Alta resolución sin sobrecarga de E/S:** cronometraje directo sobre funciones/solvers puros mediante `time.perf_counter()` en milisegundos, desactivando trazas por celda (`record_trace=False`) y utilizando `NullLogger`.
- **Contraste matemático contra $T(n)$ teórico:** para cada algoritmo polinomial se ajusta por mínimos cuadrados el modelo $y_{\text{hat}} = c \cdot f(n)$ calculando la constante empírica $c$, el coeficiente de determinación $R^2 = 1 - \frac{\sum (y_i - \hat{y}_i)^2}{\sum (y_i - \bar{y})^2}$ y los cocientes asintóticos puntuales $T_{\text{medido}} / f(n)$.

### 13.1 Consolidado oficial de evidencias CLI (`resultados/comparativa_rendimiento.csv`)

Las 11 filas reproducibles almacenadas en [`resultados/comparativa_rendimiento.csv`](../resultados/comparativa_rendimiento.csv) resumen las corridas oficiales con `--trace --save-results resultados`:

| Instancia | Parte | Algoritmo | Tiempo (ms) | Valor obtenido | Métrica | Archivo de evidencia |
|---|---|---|---:|---:|---|---|
| `entrada_G3` | `parte_1_aceleracion` | `dp_mochila_01` | `49.095` | `55` | `reduccion_maxima` | [`entrada_G3_aceleracion.json`](../resultados/entrada_G3_aceleracion.json) / [`_traza.json`](../resultados/entrada_G3_aceleracion_traza.json) |
| `entrada_G3` | `parte_2_auditoria` | `greedy` | `0.077927` | `4` | `etapas_auditadas` | [`entrada_G3_auditoria_greedy.json`](../resultados/entrada_G3_auditoria_greedy.json) |
| `entrada_G3` | `parte_2_auditoria` | `fuerza_bruta` | `0.78868` | `4` | `etapas_auditadas` | [`entrada_G3_auditoria_fuerza_bruta.json`](../resultados/entrada_G3_auditoria_fuerza_bruta.json) |
| `entrada_G3` | `variante_1_auditoria_ponderada` | `weighted_greedy` | `0.125357` | `26` | `costo_auditoria` | [`entrada_G3_variante1_auditoria_ponderada.json`](../resultados/entrada_G3_variante1_auditoria_ponderada.json) |
| `entrada_G3` | `variante_1_auditoria_ponderada` | `weighted_fuerza_bruta` | `14.434301` | `24` | `costo_auditoria` | [`entrada_G3_variante1_auditoria_ponderada.json`](../resultados/entrada_G3_variante1_auditoria_ponderada.json) |
| `entrada_G3` | `variante_2_presupuesto_conjunto` | `conjunto_exacto` | `47.273447` | `58` | `reduccion_tiempo` | [`entrada_G3_variante2_presupuesto_conjunto.json`](../resultados/entrada_G3_variante2_presupuesto_conjunto.json) |
| `entrada_G3` | `variante_2_presupuesto_conjunto` | `conjunto_aproximado` | `47.273447` | `56` | `reduccion_tiempo` | [`entrada_G3_variante2_presupuesto_conjunto.json`](../resultados/entrada_G3_variante2_presupuesto_conjunto.json) |
| `entrada_G3` | `variante_3_dag` | `dag_exacto` | `157.047298` | `446` | `makespan_final` | [`entrada_G3_variante3_dag.json`](../resultados/entrada_G3_variante3_dag.json) |
| `entrada_G3` | `variante_3_dag` | `dag_heuristica` | `0.20138` | `446` | `makespan_final` | [`entrada_G3_variante3_dag.json`](../resultados/entrada_G3_variante3_dag.json) |
| `ejemplo_dag` | `variante_3_dag` | `dag_exacto` | `0.067628` | `17` | `makespan_final` | [`ejemplo_dag_variante3_dag.json`](../resultados/ejemplo_dag_variante3_dag.json) |
| `ejemplo_dag` | `variante_3_dag` | `dag_heuristica` | `0.024316` | `22` | `makespan_final` | [`ejemplo_dag_variante3_dag.json`](../resultados/ejemplo_dag_variante3_dag.json) |

*(Nota: el tiempo conjunto en `variante_2_presupuesto_conjunto` corresponde al método comparativo completo `OptimizeJointBudget.execute` con `record_trace=True` en CLI; en el benchmark puro sin traza DP toma `14.63467 ms` para $B_{\text{conj}} = 100$.)*

---

## 14. Parte I: Escalabilidad y Comportamiento Pseudo-polinomial del DP

CSV fuente: [`resultados/benchmarks/parte1_dp_aceleracion.csv`](../resultados/benchmarks/parte1_dp_aceleracion.csv).

![Parte 1: Programación Dinámica Mochila 0/1 O(n·B)](../resultados/graficas/01_parte1_dp_complejidad.png)

| Experimento | $n$ | $B$ | Producto $n \cdot B$ | Media (ms) | Desv. Est. (ms) | Cociente $T / (n \cdot B)$ (ms/celda) | Reducción óptima |
|---|---:|---:|---:|---:|---:|---:|---:|
| `varia_n` | 20 | 200 | 4000 | `0.199064` | `0.005500` | `4.977e-05` | 130 |
| `varia_n` | 50 | 200 | 10000 | `0.427724` | `0.005595` | `4.277e-05` | 246 |
| `varia_n` | 100 | 200 | 20000 | `0.848205` | `0.046815` | `4.241e-05` | 273 |
| `varia_n` | 200 | 200 | 40000 | `1.644717` | `0.032496` | `4.112e-05` | 397 |
| `varia_n` | 400 | 200 | 80000 | `3.259795` | `0.020874` | `4.075e-05` | 491 |
| `varia_n` | 800 | 200 | 160000 | `7.163140` | `0.095146` | `4.477e-05` | 619 |
| `varia_B` | 100 | 50 | 5000 | `0.176712` | `0.003079` | `3.534e-05` | 130 |
| `varia_B` | 100 | 100 | 10000 | `0.409724` | `0.022980` | `4.097e-05` | 228 |
| `varia_B` | 100 | 250 | 25000 | `1.258978` | `0.363615` | `5.036e-05` | 382 |
| `varia_B` | 100 | 500 | 50000 | `2.714838` | `0.338435` | `5.430e-05` | 504 |
| `varia_B` | 100 | 1000 | 100000 | `6.077495` | `0.028306` | `6.077e-05` | 683 |
| `varia_B` | 100 | 2000 | 200000 | `12.940710` | `0.124601` | `6.470e-05` | 703 |
| `conjunto_nB` | 20 | 60 | 1200 | `0.052818` | `0.002573` | `4.401e-05` | 64 |
| `conjunto_nB` | 40 | 120 | 4800 | `0.205292` | `0.001934` | `4.277e-05` | 175 |
| `conjunto_nB` | 80 | 240 | 19200 | `0.842287` | `0.010322` | `4.387e-05` | 321 |
| `conjunto_nB` | 160 | 480 | 76800 | `4.099656` | `0.027449` | `5.338e-05` | 692 |
| `conjunto_nB` | 320 | 960 | 307200 | `18.019465` | `0.173724` | `5.866e-05` | 1333 |

**Análisis:**
- Al variar $n \in [20, 800]$ con $B = 200$ fijo, el ajuste lineal arroja $c = 4.3813 \times 10^{-5}\text{ ms/celda}$ con **$R^2 = 0.9972$** y mediana de `42.59 ns/celda` ($T/(nB) \in [4.075, 4.977] \times 10^{-5}$).
- Al variar $B \in [50, 2000]$ con $n = 100$ fijo, el ajuste arroja $c = 6.3250 \times 10^{-5}\text{ ms/celda}$ con **$R^2 = 0.9957$** y mediana de `52.33 ns/celda`; el leve incremento del cociente de `35.34` a `64.70 ns/celda` refleja efectos de localidad de caché y asignación de listas al crecer $B + 1$ y la matriz `choices` de $100 \times 2001$.
- Al escalar simultáneamente $n$ y $B = 3n$, $R^2 = 0.9990$ ($c = 5.8290 \times 10^{-5}$) confirma exactamente la ley bilineal $\Theta(n \cdot B)$ y el crecimiento cuadrático $3n^2$ cuando $B = \Theta(n)$.

---

## 15. Parte II: Cobertura de Auditoría Voraz vs. Fuerza Bruta y Cota $H(d)$

CSV fuente: [`resultados/benchmarks/parte2_auditoria_set_cover.csv`](../resultados/benchmarks/parte2_auditoria_set_cover.csv).

![Parte 2: Cobertura Mínima de Auditoría Voraz vs. Fuerza Bruta y Cota H(d)](../resultados/graficas/02_parte2_auditoria_tiempos_y_cota.png)

### 15.1 Escalabilidad polinomial del algoritmo voraz

| Experimento | $n$ | $r$ | $d_{\max}$ | Teórico $n \cdot r \cdot \min(n,r)$ | Greedy (ms) | Std (ms) | Cociente $T / \text{teórico}$ (ms) | `SOL` voraz |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `voraz_varia_n` | 20 | 25 | 5 | 10000 | `0.034445` | `0.006094` | `3.44e-06` | 9 |
| `voraz_varia_n` | 50 | 25 | 5 | 31250 | `0.069289` | `0.004550` | `2.22e-06` | 8 |
| `voraz_varia_n` | 100 | 25 | 5 | 62500 | `0.133580` | `0.004109` | `2.14e-06` | 7 |
| `voraz_varia_n` | 200 | 25 | 5 | 125000 | `0.267708` | `0.007944` | `2.14e-06` | 7 |
| `voraz_varia_n` | 400 | 25 | 5 | 250000 | `0.507846` | `0.011426` | `2.03e-06` | 6 |
| `voraz_varia_n` | 800 | 25 | 5 | 500000 | `1.057745` | `0.010530` | `2.12e-06` | 6 |
| `voraz_varia_r` | 100 | 10 | 4 | 10000 | `0.062987` | `0.003424` | `6.30e-06` | 3 |
| `voraz_varia_r` | 100 | 20 | 5 | 40000 | `0.097436` | `0.005271` | `2.44e-06` | 5 |
| `voraz_varia_r` | 100 | 40 | 10 | 160000 | `0.180397` | `0.007343` | `1.13e-06` | 8 |
| `voraz_varia_r` | 100 | 80 | 20 | 640000 | `0.308035` | `0.008107` | `4.80e-07` | 9 |
| `voraz_varia_r` | 100 | 120 | 30 | 1200000 | `0.538842` | `0.014076` | `4.50e-07` | 11 |

### 15.2 Fuerza bruta vs. voraz y verificación empírica de $\rho \leq H(d) \leq H_r$ ($r = 12$)

| $n$ | Greedy (ms) | FB (ms) | Combinaciones FB | `OPT` | `SOL` | Razón $\rho$ | Cota $H(d)$ | Cota $H_r$ | ¿Respeta cota? |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 8 | `0.010117` | `0.068429` | 167 | 5 | 5 | `1.00` | `2.083333` | `3.103211` | `True` |
| 10 | `0.011586` | `0.165028` | 422 | 5 | 5 | `1.00` | `2.083333` | `3.103211` | `True` |
| 12 | `0.012945` | `0.475987` | 1116 | 5 | 5 | `1.00` | `2.083333` | `3.103211` | `True` |
| 14 | `0.013413` | `0.205326` | 567 | 4 | 4 | `1.00` | `2.083333` | `3.103211` | `True` |
| 16 | `0.013987` | `0.418687` | 1129 | 4 | 4 | `1.00` | `2.083333` | `3.103211` | `True` |
| 18 | `0.017686` | `0.349492` | 991 | 4 | 5 | **`1.25`** | `2.083333` | `3.103211` | `True` |

**Análisis:**
- En `voraz_varia_n` ($r = 25$), el ajuste lineal sobre $n \cdot r \cdot \min(n,r)$ obtiene $c = 2.1019 \times 10^{-6}\text{ ms}$ con **$R^2 = 0.9992$** y mediana estable en **`2.14 ns/op`**; nótese cómo desde $n=50$ hasta $n=800$ el cociente permanece prácticamente plano en el intervalo $[2.03, 2.22]\text{ ns/op}$.
- En `exacto_vs_voraz`, el tiempo de fuerza bruta oscila acorde al primer nivel $k = \mathrm{OPT}$ donde halla cobertura (1116 combinaciones para $\mathrm{OPT}=5$ en $n=12$ frente a 567 para $\mathrm{OPT}=4$ en $n=14$), mientras que `greedy` se mantiene por debajo de `0.018 ms` en todo el rango y cumple la cota $H(4) = 2.083333$ en el 100% de las instancias (alcanzando $\rho = 1.25$ en $n = 18$).

---

## 16. Variante 1: Escalabilidad y Cota de Costo en Auditoría Ponderada

CSV fuente: [`resultados/benchmarks/variante1_auditoria_ponderada.csv`](../resultados/benchmarks/variante1_auditoria_ponderada.csv).

![Variante 1: Cobertura Ponderada por Costo de Auditoría](../resultados/graficas/03_variante1_auditoria_ponderada.png)

| Experimento | $n$ | $r$ | Opciones $|\mathcal{O}|$ | $d_{\max}$ | Greedy (ms) | Exacto (ms) | Nodos exacto | Costo exacto $a^*$ | Costo voraz | Sobrecosto | Razón | Cota $H(d)$ | ¿Respeta? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| `wgreedy_varia_n` | 20 | 20 | 40 | 5 | `0.125908` | — | — | — | 51 | — | — | `2.283333` | — |
| `wgreedy_varia_n` | 50 | 20 | 100 | 5 | `0.325487` | — | — | — | 34 | — | — | `2.283333` | — |
| `wgreedy_varia_n` | 100 | 20 | 200 | 5 | `0.755239` | — | — | — | 21 | — | — | `2.283333` | — |
| `wgreedy_varia_n` | 200 | 20 | 400 | 5 | `1.518519` | — | — | — | 13 | — | — | `2.283333` | — |
| `wgreedy_varia_n` | 400 | 20 | 800 | 5 | `2.877068` | — | — | — | 13 | — | — | `2.283333` | — |
| `wgreedy_varia_n` | 800 | 20 | 1600 | 5 | `5.903404` | — | — | — | 11 | — | — | `2.283333` | — |
| `wexacto_vs_wgreedy` | 8 | 10 | 16 | 5 | `0.039909` | `0.046123` | 53 | 28 | 28 | 0 | `1.000000` | `2.283333` | `True` |
| `wexacto_vs_wgreedy` | 10 | 10 | 20 | 4 | `0.051558` | `0.282482` | 832 | 29 | 32 | 3 | `1.103448` | `2.083333` | `True` |
| `wexacto_vs_wgreedy` | 12 | 10 | 24 | 4 | `0.059503` | `0.759435` | 2676 | 47 | 47 | 0 | `1.000000` | `2.083333` | `True` |
| `wexacto_vs_wgreedy` | 14 | 10 | 28 | 4 | `0.067796` | `0.737343` | 2406 | 17 | 17 | 0 | `1.000000` | `2.083333` | `True` |
| `wexacto_vs_wgreedy` | 16 | 10 | 32 | 4 | `0.077004` | `1.121234` | 3922 | 18 | 23 | 5 | **`1.277778`** | `2.083333` | `True` |
| `wexacto_vs_wgreedy` | 18 | 10 | 36 | 4 | `0.080622` | `0.672306` | 2227 | 16 | 16 | 0 | `1.000000` | `2.083333` | `True` |

**Análisis:**
- El voraz ponderado exhibe un ajuste casi perfecto contra $|\mathcal{O}| \cdot r \cdot \min(n, r)$ con $c = 9.1915 \times 10^{-6}\text{ ms}$, **$R^2 = 0.9996$** y mediana de `9.11 ns/op`.
- En el comparativo `wexacto_vs_wgreedy`, todas las instancias cumplen la cota de Chvátal ($H(d)$), registrando su mayor razón empírica en $n=16$ (`23 / 18 = 1.277778 <= 2.083333`), mientras que el costo computacional del solver exacto crece en función de los nodos no podados hasta `3922` nodos (`1.1212 ms`).

---

## 17. Variante 2: Barrido de Presupuesto Conjunto y Pérdida de Reducción

CSV fuente: [`resultados/benchmarks/variante2_presupuesto_conjunto.csv`](../resultados/benchmarks/variante2_presupuesto_conjunto.csv).

![Variante 2: Presupuesto Conjunto de Aceleración y Auditoría](../resultados/graficas/04_variante2_presupuesto_conjunto.png)

| Experimento | $n$ | $r$ | $B_{\text{conj}}$ | Tiempo medio (ms) | $a^*$ | $a_{\text{voraz}}$ | Sobrecosto | Reducción exacta | Reducción aprox. (`dp_last_row`) | Pérdida reducción | Penalización duración | Cota $H(d)$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `barrido_B_oficial` | 20 | 12 | 35 | `14.567299` | 24 | 26 | 2 | 8 | 7 | **1** | 1 | `2.083333` |
| `barrido_B_oficial` | 20 | 12 | 50 | `14.578658` | 24 | 26 | 2 | 20 | 18 | **2** | 2 | `2.083333` |
| `barrido_B_oficial` | 20 | 12 | 75 | `14.607994` | 24 | 26 | 2 | 39 | 37 | **2** | 2 | `2.083333` |
| `barrido_B_oficial` | 20 | 12 | 100 | `14.634670` | 24 | 26 | 2 | 58 | 56 | **2** | 2 | `2.083333` |
| `barrido_B_oficial` | 20 | 12 | 125 | `14.702496` | 24 | 26 | 2 | 76 | 75 | **1** | 1 | `2.083333` |
| `barrido_B_oficial` | 20 | 12 | 150 | `14.795039` | 24 | 26 | 2 | 95 | 93 | **2** | 2 | `2.083333` |
| `sintetico_varia_n` | 8 | 10 | 72 | `0.259612` | 32 | 33 | 1 | 25 | 23 | 2 | 2 | `2.083333` |
| `sintetico_varia_n` | 10 | 10 | 80 | `0.213178` | 24 | 27 | 3 | 32 | 30 | 2 | 2 | `2.083333` |
| `sintetico_varia_n` | 12 | 10 | 88 | `0.621298` | 29 | 31 | 2 | 84 | 84 | **0** | 0 | `2.083333` |
| `sintetico_varia_n` | 14 | 10 | 96 | `0.333791` | 26 | 26 | 0 | 80 | 80 | 0 | 0 | `2.083333` |
| `sintetico_varia_n` | 16 | 10 | 104 | `1.423399` | 16 | 18 | 2 | 118 | 118 | **0** | 0 | `2.083333` |
| `sintetico_varia_n` | 18 | 10 | 112 | `2.131123` | 15 | 15 | 0 | 83 | 83 | 0 | 0 | `2.083333` |

**Análisis:**
- Al barrer $B_{\text{conj}} \in \{35, 50, 75, 100, 125, 150\}$ sobre la instancia oficial, el tiempo total permanece estable alrededor de `14.6–14.8 ms` porque está dominado por el solver exacto de auditoría ponderada (`~14.4 ms`), mientras la DP crece suavemente con $B_{\text{conj}} - 24$ y consulta la solución aproximada en $O(1)$ desde `dp_last_row`.
- Un fenómeno ilustrativo visible en las instancias sintéticas ($n = 12$ y $n = 16$) es que un sobrecosto de auditoría positivo (`sobrecosto = 2`) puede traducirse en **pérdida de reducción igual a `0`** cuando el presupuesto residual cae dentro de una meseta de la función escalonada $DP[n][\cdot]$. En la instancia oficial ($B_{\text{conj}} \in [35, 150]$), el sobrecosto de `+2` produce una pérdida constante de solo `1` a `2` unidades de tiempo.

---

## 18. Variante 3: Escalabilidad en DAG y Explosión Exponencial del Exacto

CSV fuente: [`resultados/benchmarks/variante3_dag_paralelo.csv`](../resultados/benchmarks/variante3_dag_paralelo.csv).

![Variante 3: Etapas en Paralelo sobre Grafo Acíclico Dirigido (DAG)](../resultados/graficas/05_variante3_dag_complejidad.png)

### 18.1 Escalabilidad polinomial: Ruta Crítica $\Theta(n+m)$ y Heurística $O(n(n+m))$

| $n$ | $m$ | $B$ | Ruta crítica (ms) | Cociente CP $T/(n+m)$ (ms) | Heurística (ms) | Cociente Heur $T/(n(n+m))$ (ms) | Makespan base | Makespan heur. |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 20 | 54 | `0.014359` | `4.786e-04` | `0.102021` | `3.401e-04` | 260 | 205 |
| 25 | 50 | 124 | `0.027023` | `3.603e-04` | `0.370676` | `1.977e-04` | 253 | 182 |
| 50 | 100 | 274 | `0.051916` | `3.461e-04` | `1.133205` | `1.511e-04` | 416 | 311 |
| 100 | 200 | 571 | `0.103730` | `3.458e-04` | `4.415486` | `1.472e-04` | 899 | 654 |
| 200 | 400 | 1152 | `0.212477` | `3.541e-04` | `11.340685` | `9.451e-05` | 1005 | 738 |
| 400 | 800 | 2295 | `0.464878` | `3.874e-04` | `33.785092` | `7.039e-05` | 1486 | 1077 |

### 18.2 Comparación Exacto $O(2^n(n+m))$ vs. Heurística $O(n(n+m))$ en DAGs ($n = 6..16$)

| $n$ | $m$ | $B$ | CP (ms) | Heurística (ms) | Exacto (ms) | Subconjuntos evaluados | Makespan base | Exacto | Heurística | Brecha (`heur - exact`) | ¿Óptima? |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 6 | 12 | 33 | `0.009017` | `0.040727` | `0.063544` | 32 | 188 | 161 | 161 | 0 | `True` |
| 8 | 16 | 46 | `0.010614` | `0.070722` | `0.197563` | 131 | 213 | 172 | 173 | **+1** | `False` |
| 10 | 20 | 46 | `0.012552` | `0.085459` | `0.831601` | 525 | 230 | 178 | 178 | 0 | `True` |
| 12 | 24 | 71 | `0.015305` | `0.112110` | `3.579380` | 2082 | 280 | 231 | 238 | **+7** | `False` |
| 14 | 28 | 99 | `0.016176` | `0.147747` | `15.484454` | 8192 | 256 | 179 | 179 | 0 | `True` |
| 16 | 32 | 107 | `0.018387` | `0.178289` | `69.344102` | 32768 | 230 | 174 | 174 | 0 | `True` |

**Análisis:**
- `DagCriticalPathCalculator` confirma una linealidad estricta en $(n + m)$: $c = 3.7868 \times 10^{-4}\text{ ms/(nodo+arista)}$ con **$R^2 = 0.9969$** y mediana de `0.357 µs/(n+m)`.
- `DagHeuristicAccelerationSolver` alcanza $c = 7.2101 \times 10^{-5}\text{ ms}$ (**$R^2 = 0.9843$**). Su cociente $T / (n(n+m))$ decrece gradualmente de `0.340 µs` ($n=10$) a `0.070 µs` ($n=400$) precisamente porque la heurística realiza únicamente una iteración por etapa crítica efectivamente acelerada ($|A| \ll n$ en DAGs paralelos donde las rutas críticas tienen longitud sublineal respecto a $n$), confirmando que $O(n(n+m))$ es una cota superior holgada.
- En el comparativo `exacto_vs_heur` ($n = 6..16$), mientras el algoritmo exacto multiplica sus subconjuntos de `32` a `32768` y su tiempo de `0.0635 ms` a `69.3441 ms` ($\times 4$ cada 2 nodos agregados), la heurística solo pasa de `0.0407 ms` a `0.1783 ms`. Además, en las instancias aleatorias con semilla `42` vuelven a emerger casos reales de suboptimalidad heurística (**brecha `+1` en $n=8$** y **brecha `+7` en $n=12$**).

---

## 19. Síntesis Comparativa de Cocientes Asintóticos $T_{\text{medido}}(n) / f(n)$

![Resumen de Cocientes Asintóticos Empíricos T_medido(n) / f(n)](../resultados/graficas/06_resumen_cocientes_asintoticos.png)

La figura consolidada de cocientes empíricos resume la convergencia experimental frente a las cotas teóricas deducidas:

1. **Parte I — DP Mochila 0/1 ($T / (n \cdot B)$):** se mantiene acotado en una banda estrecha (~`40–65 ns/celda`), validando $\Theta(n \cdot B)$ tanto al escalar $n$ como al escalar $B$ (carácter pseudo-polinomial).
2. **Parte II — Auditoría Voraz ($T / (n \cdot r \cdot \min(n,r))$):** converge rápidamente hacia su mediana de **`2.14 ns/op`** ($R^2 = 0.9992$), confirmando la cota ajustada $O(n \cdot r \cdot \min(n,r))$.
3. **Variante 3 — Ruta Crítica DAG ($T / (n + m)$):** permanece estable en torno a **`0.357 µs/(n+m)`** ($R^2 = 0.9969$), verificando complejidad lineal $\Theta(n + m)$ mediante Kahn + DP topológica.
4. **Variante 3 — Heurística DAG ($T / (n(n+m))$):** desciende monótonamente por debajo de `0.10 µs` al crecer $n$, demostrando empíricamente que la cota teórica de peor caso $O(n(n+m))$ domina holgadamente los casos con paralelismo real.

---

## 20. Conclusiones

1. El análisis conjunto de la Mochila 0/1 exacta ($O(n \cdot B)$), la cobertura de auditoría ($O(n \cdot r \cdot 2^n)$ vs. $O(n \cdot r \cdot \min(n, r))$) y las tres variantes de la Sección 4.4 muestra de forma tangible la frontera entre **$\mathrm{NP}$-dureza débil** (resuelta en tiempo pseudo-polinomial en cadenas lineales) y **$\mathrm{NP}$-dureza fuerte / estructural** (Set Cover y DTCTP en DAGs paralelos), donde la enumeración exacta escala exponencialmente y exige algoritmos voraces o heurísticos con análisis formal de garantías.
2. En la instancia oficial `entrada_G3_mochila_20_nodos.json`, las extensiones introducen resultados cuantitativos consistentes: la Variante 1 reduce el costo mínimo de auditoría ponderada a `24` (voraz `26`, razón `1.0833 <= H(4)`), la Variante 2 demuestra que ese sobrecosto de `+2` cuesta exactamente `2` unidades de reducción en `dp_last_row[74] = 56` frente a `dp_last_row[76] = 58`, y la Variante 3 reproduce el makespan óptimo `446` en la cadena lineal mientras revela una brecha constructiva de `makespan_gap = 5` en el contraejemplo diamante [`data/ejemplo_dag_contraejemplo.json`](../data/ejemplo_dag_contraejemplo.json).
3. Todos los ajustes experimentales con semilla fija exhiben $R^2 \geq 0.984$ (y $R^2 \geq 0.995$ en DP, Voraz, Voraz Ponderado y Ruta Crítica), validando experimentalmente cada cota deducida de forma analítica.

---

## Referencias Bibliográficas

1. **Chvátal, V.** (1979). *A greedy heuristic for the set-covering problem*. Mathematics of Operations Research, 4(3), 233–235.
2. **Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C.** (2022). *Introduction to Algorithms* (4th ed., Cap. 14, 20, 34–35). MIT Press.
3. **De, P., Dunne, E. J., Ghosh, J. B., & Wells, C. E.** (1997). *Complexity of the discrete time-cost tradeoff problem for project networks*. Operations Research, 45(2), 302–306.
4. **Garey, M. R., & Johnson, D. S.** (1979). *Computers and Intractability: A Guide to the Theory of NP-Completeness*. W. H. Freeman.
5. **Garey, M. R., Johnson, D. S., & Stockmeyer, L.** (1976). *Some simplified NP-complete graph problems*. Theoretical Computer Science, 1(3), 237–267.
6. **Johnson, D. S.** (1974). *Approximation algorithms for combinatorial problems*. Journal of Computer and System Sciences, 9(3), 256–278.
7. **Karp, R. M.** (1972). *Reducibility among combinatorial problems*. En R. E. Miller & J. W. Thatcher (Eds.), Complexity of Computer Computations (pp. 85–103). Plenum Press.
