# Análisis Estadístico Multivariado (Entrega E3 — Unidad 5)
**Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)**  
**Asignatura:** Análisis Estadístico para Ciencia de Datos (Unidad 5) — Mtro. Joel  
**Script ejecutable:** [`src/analisis_multivariado_e3.py`](../../src/analisis_multivariado_e3.py) | Notebook: [`laboratorio/multivariado_e3.ipynb`](../../laboratorio/multivariado_e3.ipynb)

---

## 1. Matriz Multivariada ($N = 390$ viajes, $p = 6$ variables continuas)
Las unidades de análisis corresponden a las entregas validadas en Capa Oro sobre las que se miden simultáneamente seis variables operativas continuas no colineales:
1. `ganancia_neta` (MXN reales tras combustible)
2. `tarifa_dinamica` (multiplicador $1.0\times - 5.0\times$)
3. `distancia_km` (kilómetros recorridos)
4. `duracion_min` (duración en minutos)
5. `tiempo_espera_min` (tiempo muerto de recolección)
6. `temperatura_c` (temperatura ambiente horaria en Colima, °C)

*(Las matrices completas de covarianzas y correlaciones de Pearson se visualizan en el mapa de calor del notebook [`laboratorio/multivariado_e3.ipynb`](../../laboratorio/multivariado_e3.ipynb). Destaca la fuerte correlación positiva entre `distancia_km`, `duracion_min` y `ganancia_neta` [$r > 0.78$], así como entre `tarifa_dinamica` y `ganancia_neta`.)*

---

## 2. Normalidad Multivariada y Distancias de Mahalanobis ($D^2$)
- **Prueba de Henze-Zirkler:** **$HZ = 4.2074$**, $p < 10^{-10}$ (ver [`calidad/metricas_multivariado_e3.csv`](../../calidad/metricas_multivariado_e3.csv)).
- **Diagnóstico Q-Q de Mahalanobis ([`diagnostico_multivariado_e3.png`](diagnostico_multivariado_e3.png)):** La mayoría de las observaciones centrales se ajustan a la recta teórica $\\chi^2_6$, mientras que la cola superior derecha se despega debido a viajes atípicos legítimos de alta tarifa dinámica ($\ge 2.2\times$) en fines de semana nocturnos.
- **Implicación Metodológica (Puerta Estadística 3):** Al detectar desviación significativa de normalidad multivariada en las colas, en MANOVA se reporta primordialmente la **Traza de Pillai**, reconocida estadísticamente como el criterio más robusto ante heterogeneidad y no normalidad multivariada.

---

## 3. Análisis de Componentes Principales (PCA)
Aplicado sobre la matriz estandarizada ($Z\text{-Score}$):

- **Varianza Explicada Acumulada:** Los **3 primeros componentes explican el 84.32%** de la variabilidad total del sistema (`PC1 + PC2 = 67.63%`):
  1. **`PC1` (44.1% varianza) — "Índice de Intensidad Operativa y Recorrido":** Agrupa cargas altas y positivas en `distancia_km`, `duracion_min` y `ganancia_neta`. Separa viajes largos de alta facturación frente a entregas cortas locales.
  2. **`PC2` (23.5% varianza) — "Índice de Ambiente Térmico, Tarifa Dinámica y Espera":** Captura la dinámica horaria de `tarifa_dinamica`, `temperatura_c` y `tiempo_espera_min`.
  3. **`PC3` (16.7% varianza) — "Índice de Presión Tarifaria Pura":** Aísla variaciones puras de demanda sin incremento de distancia.

![Mapa Multivariado PCA Biplot](mapa_multivariado_pca.png)

---

## 4. MANOVA: Comparación Multivariada de Turnos Horarios (`~ C(turno_horario)`)
Comparamos simultáneamente los perfiles de los 4 turnos (`Madrugada`, `Mañana`, `Tarde`, `Noche`) sobre el vector de las 6 variables respuesta:

| Estadístico Multivariado | Valor Observado | Significancia ($p$-valor) | Interpretación de Negocio |
|---|---|---|---|
| **Lambda de Wilks ($\Lambda$)** | **`0.3518`** | **$5.4183 \times 10^{-74}$** | Rechaza contundentemente $H_0$; las medias multivariadas difieren fuertemente entre turnos. |
| **Traza de Pillai ($V$)** | **`0.7219`** | **$7.6615 \times 10^{-57}$** | Confirma con máxima robustez que el turno determina el perfil integral de tarifa, espera, clima y ganancia. |

### ¿Por qué MANOVA y no correr 6 pruebas ANOVA separadas?
1. Ejecutar 6 ANOVAs independientes con $\alpha = 0.05$ inflaría la probabilidad global de falso positivo (Error Tipo I familiar) hasta $1 - (1 - 0.05)^6 = \mathbf{26.49\%}$.
2. Los ANOVAs univariados ignoran las covarianzas entre variables (por ejemplo, que una mayor ganancia en el turno Noche ocurra junto a menor tiempo muerto o mayor tarifa dinámica sin alargar la distancia), perdiendo poder discriminante para identificar perfiles estratégicos completos en el observatorio.
