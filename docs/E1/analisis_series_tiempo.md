# Análisis Estadístico de Series de Tiempo (Entrega E1 — Unidad 3)
**Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)**  
**Asignatura:** Análisis Estadístico para Ciencia de Datos (Unidad 3) — Mtro. Joel  
**Script ejecutable:** [`src/modelos_pronostico_e1.py`](../../src/modelos_pronostico_e1.py) | Notebook: [`laboratorio/pronostico_e1.ipynb`](../../laboratorio/pronostico_e1.ipynb)

## 1. Caracterización, Descomposición y Estacionariedad
- **Serie continua evaluada:** `337` periodos horarios (`313` entrenamiento / `24` prueba fuera de muestra).
- **Elección Aditiva vs. Multiplicativa:** Se eligió descomposición **Aditiva** (`m = 24h`) porque la oscilación pico nocturno (`[-44.10, +66.93] MXN`) mantiene amplitud estable sin crecer proporcionalmente al nivel de la media.
- **Prueba Dickey-Fuller Aumentada (ADF):** Estadístico **`-6.4339`**, $p$-valor = **`1.6710e-08`** ($< 0.05 \implies$ estacionaria en niveles, $d=0$).
- **Correlación Cruzada:** Tarifa dinámica ($r = 0.610$), lluvia horaria ($r = 0.126$) y temperatura ($r = 0.136$).

## 2. Selección ARIMA `(p,d,q)` por Criterios AIC / BIC y Comparativa de 4 Modelos
| Modelo Evaluado (Test 24h No Visto) | MAE | RMSE | MAPE (%) |
|---|---|---|---|
| `Modelo de Holt-Winters (Tendencia + Estacionalidad)` | 62.04 | 87.61 | **36.02%** |
| `Suavizamiento Exponencial Simple (SES)` | 71.55 | 105.25 | **41.24%** |
| `ARIMA(2,0,1)` | 71.59 | 105.25 | **41.27%** |
| `Modelo de Holt (Tendencia)` | 71.53 | 103.62 | **42.75%** |

- **Modelo Ganador por Mínimo Error:** **`Modelo de Holt-Winters (Tendencia + Estacionalidad)`** (`MAPE = 36.02%`).
- **Diagnóstico de Residuos (Ljung-Box):** $p$-valor lag 20 = **`0.9436`** ($> 0.05 \implies$ ruido blanco sin autocorrelación serial).
- **Comunicación al Cliente:** Se pronostica un pico de ganancia neta de $241.89 MXN/hora el día 2026-11-09 a las 20:00 horas (intervalo de confianza al 95%: [$143.81, $339.97] MXN). Recomendamos concentrar turnos en Tercer Anillo y Centro de Colima durante esa franja horaria.

![Panel Estadístico U3](graficas_pronostico_e1.png)
