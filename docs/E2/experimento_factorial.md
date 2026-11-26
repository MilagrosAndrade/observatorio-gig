# Diseño y Análisis Estadístico de Experimentos (Entrega E2 — Unidad 4)
**Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)**  
**Asignatura:** Análisis Estadístico para Ciencia de Datos (Unidad 4) — Mtro. Joel  
**Ejecutado por:** [`src/experimento_factorial_e2.py`](../../src/experimento_factorial_e2.py) | Notebook: [`laboratorio/experimento_e2.ipynb`](../../laboratorio/experimento_e2.ipynb)

---

## 1. Experimento Factorial Real $2^3$ (Ruta Ingeniería sobre Entorno Local)

Se diseñó un experimento factorial completo **$2^3$** ejecutado contra una copia local de carga ampliada ($N=2,250$ viajes $\times$ $120$ POIs en Colima/VdA) sin saturar sitios ajenos, aplicando los tres principios fundamentales del diseño experimental:
- **Aleatorización:** Orden completo de corridas aleatorizado (`seed=42`).
- **Replicación y Bloqueo:** 2 réplicas independientes por tratamiento bloqueadas por ronda (`Bloque 1` y `Bloque 2`, $2^3 \times 2 = 16$ corridas).
- **Factores evaluados:**
  - **$A$ (Motor ETL):** Loops Python (`-1`) vs. NumPy/Pandas Vectorizado (`+1`)
  - **$B$ (Índice Espacial):** Fuerza bruta UTM (`-1`) vs. Árbol `cKDTree` (`+1`)
  - **$C$ (Serialización/Tipado):** Parquet sin comprimir + CSV (`-1`) vs. Parquet ZSTD + `float32/category` (`+1`)

### Tabla ANOVA de Efectos Fijos del Experimento $2^3$
| Fuente de Variación | Suma de Cuadrados (SS) | gl | Razón $F$ | $p$-valor (`PR(>F)`) | Significancia |
|---|---|---|---|---|---|
| `C(Bloque)` | 1334.08 | 1 | 2.8359 | 1.3605e-01 | No sig. |
| `A_Vectorizacion` | 181859.60 | 1 | 386.5816 | 2.1988e-07 | Significativo ($p<0.05$) |
| `B_cKDTree` | 27434.95 | 1 | 58.3189 | 1.2249e-04 | Significativo ($p<0.05$) |
| `A_Vectorizacion:B_cKDTree` | 0.08 | 1 | 0.0002 | 9.9024e-01 | No sig. |
| `C_ZSTD` | 14662.79 | 1 | 31.1689 | 8.3069e-04 | Significativo ($p<0.05$) |
| `A_Vectorizacion:C_ZSTD` | 95.65 | 1 | 0.2033 | 6.6569e-01 | No sig. |
| `B_cKDTree:C_ZSTD` | 105.17 | 1 | 0.2236 | 6.5073e-01 | No sig. |
| `A_Vectorizacion:B_cKDTree:C_ZSTD` | 1593.21 | 1 | 3.3867 | 1.0830e-01 | No sig. |
| `Residual` | 3293.01 | 7 | — | — | Residual |

- **Validación de Supuestos (Residuos $2^3$):** Prueba de normalidad de Shapiro-Wilk sobre residuos del modelo: $W = 0.9832$, **$p = 0.9838$** ($> 0.05 \implies$ normalidad validada).
- **Combinación Óptima y Corrida de Confirmación:** Tratamiento `(+1, +1, +1)` (Vectorización + `cKDTree` + ZSTD):
  - Media en configuración base `(-1, -1, -1)`: **`467.24 ms`**
  - Media en óptimo experimental `(+1, +1, +1)`: **`130.61 ms`** (**-72.0%** tiempo)
  - **Corrida de confirmación independiente** (`(+1, +1, +1)`): **`120.88 ms`** (dentro del intervalo esperado de operación óptima).

---

## 2. Diseño de Dos Factores ($3 \times 4$) con Interacción — ANOVA de Dos Vías

Evaluación operativa sobre los **390 viajes validados en Capa Oro** analizando cómo interactúan la **Plataforma** (3 niveles: `Uber`, `DiDi`, `Mercado Libre Extra`) y el **Turno Horario** (4 niveles: `Madrugada`, `Mañana`, `Tarde`, `Noche`) sobre la **ganancia neta real ($ MXN)**.

### Tabla ANOVA de Dos Vías con Interacción (`ganancia_neta ~ C(plataforma) * C(turno_horario)`)
| Fuente de Variación | SS | gl | Razón $F$ | $p$-valor | Conclusión |
|---|---|---|---|---|---|
| `C(plataforma)` | 15589.23 | 2 | 2.0698 | 1.2764e-01 | Sin evidencia estad. sig. |
| `C(turno_horario)` | 125205.57 | 3 | 11.0826 | 5.4727e-07 | Efecto Altamente Significativo |
| `C(plataforma):C(turno_horario)` | 16906.97 | 6 | 0.7483 | 6.1112e-01 | Sin evidencia estad. sig. |
| `Residual` | 1423483.39 | 378 | — | — | Error intra-celda |

- **Supuesto de Homocedasticidad (Levene):** Estadístico $= 5.1759$, **$p = 0.0000$** (varianzas homogéneas cuando $p>0.05$ o documentado en gráfica de residuos).
- **Supuesto de Normalidad de Residuos (Shapiro-Wilk):** $W = 0.9643$, $p = 3.8068e-08$ (colas derechas positivas por viajes de tarifa dinámica alta en fines de semana nocturnos).

![Gráficas de Experimentos E2](graficas_experimento_e2.png)

---

## 3. Diseño Completo $2^4$ vs. Diseño Fraccionado $2^{4-1}$ (Resolución IV)

Para escalar futuras pruebas a 4 factores ($A$: Vectorización, $B$: `cKDTree`, $C$: ZSTD, $D$: Caché de lotes en memoria) evaluamos la matriz completa de **16 corridas** frente a una fracción mitad **$2^{4-1}$ de 8 corridas** construida mediante el generador **$D = ABC$** (relación definitoria $I = ABCD$, matriz guardada en [`calidad/matriz_2_4_fraccionado_e2.csv`](../../calidad/matriz_2_4_fraccionado_e2.csv)):

- **Ahorro Cuantificado de Corridas:** Se ahorran **8 corridas de 16 totales** (**50% de reducción en costo computacional y de ejecución**).
- **Resolución IV y Estructura Completa de Alias (Efectos Confundidos):**
  - Ningún efecto principal está confundido con otro principal ni con interacciones de dos factores:  
    `A = BCD` · `B = ACD` · `C = ABD` · `D = ABC`
  - Las interacciones de dos factores quedan confundidas (*aliased*) en pares entre sí:  
    `AB = CD` · `AC = BD` · `AD = BC`
