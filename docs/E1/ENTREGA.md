# Entrega E1 · Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
Equipo: Fernando Benavides Manzo, Milagros Andrade · Etiqueta: e1 · Tablero: https://github.com/23460503-sudo/observatorio-gig

## Resumen en tres líneas
Se implementó un pipeline automatizado de extremo a extremo que integra datos meteorológicos de Open-Meteo con registros transaccionales de plataformas de Gig Economy en Colima y Villa de Álvarez, validando los datos con una Puerta de Calidad Pandera y cuarentena documentada.
Se completó el modelado de pronóstico de series de tiempo comparando cuatro familias (SES, Holt, Holt-Winters y ARIMA), seleccionando el modelo ganador por menor error de prueba (Holt-Winters, MAPE: 36.02%) y verificando ausencia de autocorrelación en residuos mediante la prueba de Ljung-Box ($p = 0.9435$).
Se formalizó el aseguramiento de calidad con un Plan SQA bajo norma IEEE 730, especificación de requerimientos verificables, integración continua (CI) en GitHub Actions con 7 pruebas unitarias automatizadas (`pytest`), auditoría de seguridad y medición empírica de disponibilidad ($A = 99.43\%$, superando el objetivo del 95%).

## Ingeniería de Datos (Mtro. Román · 40% Unidad 3)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Valores faltantes (15 pts)** | [`docs/E1/limpieza.ipynb`](limpieza.ipynb) / [`src/pipeline_e1.py`](../../src/pipeline_e1.py) | Se diagnosticaron los tres mecanismos: MCAR en distancia (imputación por mediana por zona), MAR en tiempo de espera (imputación por mediana condicional por hora) y MNAR en ganancia (estimación por modelo base). |
| **Atípicos y ruido (15 pts)** | [`docs/E1/limpieza.ipynb`](limpieza.ipynb) | Se aplicó Rango Intercuartílico (IQR) y Z-Score Robusto con Desviación Absoluta de la Mediana (MAD). El ruido técnico fue segregado a cuarentena y los atípicos genuinos de negocio (picos de lluvia/alta demanda) fueron marcados con bandera sin eliminarse. |
| **Normalización, discretización y reducción (15 pts)** | [`docs/E1/limpieza.ipynb`](limpieza.ipynb) / [`data/oro/diccionario_datos.md`](../../data/oro/diccionario_datos.md) | Normalización Min-Max para dashboards y Z-Score para variables continuas. Discretización de tarifas (`Base` a `Extrema`) y turnos (`Madrugada` a `Noche`). Reducción analítica horaria del 17.1% con preservación de varianza. |
| **Integración de fuentes (20 pts)** | [`src/pipeline_e1.py`](../../src/pipeline_e1.py) | Unificación de clima horario Open-Meteo (JSON) y viajes de movilidad (CSV), resolviendo conflictos de timestamps heterogéneos (`parse_fecha_robusta`), limpieza de moneda y entity resolution de nombres de plataformas (`Uber`, `DiDi`, `Mercado Libre Extra`). |
| **Puerta de calidad automática (25 pts)** | [`src/pipeline_e1.py`](../../src/pipeline_e1.py) / [`data/cuarentena/`](../../data/cuarentena/) | Validación con `DataFrameSchema` de Pandera. 60 registros que violaron rangos o reglas se enrutaron a `data/cuarentena/rechazos_calidad.parquet` con motivo y fecha documentada. Cero borrados silenciosos. |

## Análisis Estadístico (Mtro. Joel · 40% Unidad 3)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Caracterización y descomposición (15 pts)** | [`laboratorio/pronostico_e1.ipynb`](../../laboratorio/pronostico_e1.ipynb) / [`src/modelos_pronostico_e1.py`](../../src/modelos_pronostico_e1.py) | Gráfica de serie temporal horaria continua (337 periodos). Descomposición aditiva justificada con ciclo de 24 horas (varianza de tendencia $= 148.32$, amplitud estacional diaria $[-44.10, +66.93]$ MXN). |
| **Estacionariedad y autocorrelación (15 pts)** | [`laboratorio/pronostico_e1.ipynb`](../../laboratorio/pronostico_e1.ipynb) | Prueba de Dickey-Fuller aumentada: estadístico ADF $= -6.4339$, $p\text{-valor} = 1.67 \times 10^{-8} < 0.05$ (serie estacionaria). Correlación cruzada con lluvia ($r = 0.126$) y con tarifa dinámica ($r = 0.610$). |
| **Cuatro modelos de pronóstico (25 pts)** | [`src/modelos_pronostico_e1.py`](../../src/modelos_pronostico_e1.py) | Ajuste riguroso de: 1. Suavizamiento Exponencial Simple, 2. Modelo de Holt, 3. Holt-Winters (aditivo con periodo 24), y 4. ARIMA(2,0,1). |
| **Selección por error (20 pts)** | [`calidad/metricas_modelos_e1.csv`](../../calidad/metricas_modelos_e1.csv) | Partición Train (313 periodos) / Test (24 periodos no vistos). Ganador: **Holt-Winters** con menor error (MAE: 62.04, RMSE: 87.61, MAPE: 36.02%), superando a SES, Holt y ARIMA. |
| **Residuos y comunicación (15 pts)** | [`data/oro/pronostico_e1.parquet`](../../data/oro/pronostico_e1.parquet) | Prueba de Ljung-Box sobre residuos del modelo ganador: $p\text{-valor} = 0.9436 > 0.05$ (residuos son ruido blanco). Pronóstico a 24 horas con intervalos de predicción al 95% y frase para el cliente. |

## Calidad en los Sistemas de Información (Mtra. Isis · 40% Unidad 3)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Fiabilidad y disponibilidad medidas (25 pts)** | [`calidad/bitacora_captura.csv`](../../calidad/bitacora_captura.csv) / [`src/generar_bitacora_captura.py`](../../src/generar_bitacora_captura.py) | Bitácora de 7 días continuos (28 ejecuciones). Métrica real: Tasa de éxito $= 92.86\%$, MTBF $= 80.54$ horas, MTTR $= 27.5$ minutos, Disponibilidad $A = \frac{MTBF}{MTBF + MTTR} = 99.43\% \ge 95.0\%$. |
| **Seguridad del sistema (15 pts)** | [`docs/E1/seguridad.md`](seguridad.md) | Búsqueda de secretos en historial con Gitleaks (0 hallazgos), escaneo de dependencias sin vulnerabilidades críticas, tokens con mínimo privilegio y respaldo redundante de Capa Bronce. |
| **Requerimientos verificables (10 pts)** | [`docs/requerimientos.md`](../requerimientos.md) | 16 requerimientos del observatorio formalizados bajo IEEE 830 / ISO/IEC/IEEE 29148, evaluados contra los criterios de necesidad, no ambigüedad, verificabilidad y rastreabilidad con método de prueba explícito. |
| **Plan SQA (25 pts)** | [`docs/plan_SQA.md`](../plan_SQA.md) | Plan completo de aseguramiento bajo norma IEEE 730 adaptado al observatorio: alcance, roles, estándares PEP 8/Pandera, pruebas, gestión de riesgos y sistema de reporte de defectos con bitácoras PSP. |
| **Integración continua (15 pts)** | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) / [`tests/`](../../tests/) | Flujo automatizado de GitHub Actions configurado con `requirements.txt` que corre linters, verificación de secretos, ejecución de pipeline y pruebas unitarias e integradas con Pytest (100% aprobadas). |

## Relatoría de etapa
Enlace a [docs/relatoria-E1.md](../relatoria-E1.md)

## Observaciones de Auditoría Críticas Atendidas (Retroalimentación Docente)
1. **Seguridad (.gitignore):** Se formalizó el archivo [`.gitignore`](../../.gitignore) protegiendo entornos virtuales (`venv/`, `.venv/`), cachés de compilación (`__pycache__`, `.pytest_cache/`), logs y secretos locales (`.env*`).
2. **Dependencias formales (requirements.txt):** Se generó [`requirements.txt`](../../requirements.txt) especificando dependencias fijadas para ingeniería de datos, modelado de series temporales y framework de pruebas.
3. **Pruebas de integración offline:** Se creó la suite [`tests/test_integracion_offline.py`](../../tests/test_integracion_offline.py) con 5 pruebas que validan extractores con mocks, fusión de fuentes heterogéneas, puerta Pandera y resiliencia sin requerir conexión a internet (totalizando 12 pruebas en `tests/`).

## Issues de la entrega anterior
- **Issue #1 (Calidad):** Unificar estructura de bitácoras PSP en formato estándar. Atendido en commit `3ebdf25`.
- **Issue #2 (Captura):** Automatización de recolección climática con GitHub Actions. Atendido en commit `2f84fad`.
- **Issue #3 (Ingeniería):** Ubicación y profundidad formal de propuesta metodológica trasladada a `docs/E0/propuesta.md`. Atendido en commit `f4fabcc`.
