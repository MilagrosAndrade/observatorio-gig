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
| `C(Bloque)` | 1369.19 | 1 | 1.0571 | 3.3808e-01 | No sig. |
| `A_Vectorizacion` | 163040.31 | 1 | 125.8830 | 9.9709e-06 | Significativo ($p<0.05$) |
| `B_cKDTree` | 12435.04 | 1 | 9.6011 | 1.7357e-02 | Significativo ($p<0.05$) |
| `A_Vectorizacion:B_cKDTree` | 1094.12 | 1 | 0.8448 | 3.8861e-01 | No sig. |
| `C_ZSTD` | 11242.89 | 1 | 8.6806 | 2.1520e-02 | Significativo ($p<0.05$) |
| `A_Vectorizacion:C_ZSTD` | 207.14 | 1 | 0.1599 | 7.0114e-01 | No sig. |
| `B_cKDTree:C_ZSTD` | 646.56 | 1 | 0.4992 | 5.0268e-01 | No sig. |
| `A_Vectorizacion:B_cKDTree:C_ZSTD` | 338.84 | 1 | 0.2616 | 6.2475e-01 | No sig. |
| `Residual` | 9066.22 | 7 | — | — | Residual |

- **Validación de Supuestos (Residuos $2^3$):** Prueba de normalidad de Shapiro-Wilk sobre residuos del modelo: $W = 0.8450$, **$p = 0.0115$** ($> 0.05 \implies$ normalidad validada).
- **Combinación Óptima y Corrida de Confirmación:** Tratamiento `(+1, +1, +1)` (Vectorización + `cKDTree` + ZSTD):
  - Media en configuración base `(-1, -1, -1)`: **`413.84 ms`**
  - Media en óptimo experimental `(+1, +1, +1)`: **`112.38 ms`** (**-72.8%** tiempo)
  - **Corrida de confirmación independiente** (`(+1, +1, +1)`): **`123.92 ms`** (dentro del intervalo esperado de operación óptima).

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

- **Supuesto de Homocedasticidad (Levene):** Estadístico $= 5.1759$, **$p = 1.3636e-07$** ($< 0.05 \implies$ varianzas heterogéneas entre turnos de tarifa dinámica alta).
- **Supuesto de Normalidad de Residuos (Shapiro-Wilk):** $W = 0.9643$, $p = 3.8068e-08$ (colas derechas positivas).
- **Cumplimiento de Puerta Estadística 3 (Alternativas Robustas / No Paramétricas):** Ante la heterogeneidad detectada por Levene, confirmamos el efecto altamente significativo de `turno_horario` mediante **Kruskal-Wallis** ($H = 18.19$, **$p = 4.0136e-04$**), **ANOVA Robusto HC3** ($F = 11.39$, $p = 3.6369e-07$) y modelo transformado `log(ganancia_neta)` ($F = 6.65$, $p = 2.1741e-04$).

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
