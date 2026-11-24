# Entrega E3 · Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
Equipo: Fernando Benavides Manzo, Milagros Andrade · Etiqueta: `e3` · Repositorio: https://github.com/23460503-sudo/observatorio-gig

## Resumen en tres líneas
Se optimizó formalmente el pipeline ETL unificando las capas en un flujo *single-pass* vectorizado con indexación espacial `scipy.spatial.cKDTree` en UTM Zona 13N (`EPSG:32613`), compresión columnar ZSTD y tipado eficiente (`float32`/`category`), logrando una aceleración medida de **2.48x** en escala productiva (`1.53s -> 0.62s`), **5.29x** bajo carga de estrés 50x (`59.03s -> 11.17s`), **-47.89%** de consumo RAM y **100% de reducción de errores/nulidad** en 6 clases de fallos borde (`41 -> 0` incidencias; `0` celdas nulas en Capa Oro).
Se publicó el dataset curado bajo licencia abierta **CC BY-SA 4.0 / ODbL 1.0** en `data/publicado/` (Parquet + CSV, descriptor Frictionless `datapackage.json` y verificación criptográfica `SHA256SUMS.txt`), acompañado del Datasheet estandarizado (`docs/E3/datasheet.md`).
Se ejecutó el análisis multivariado sobre 6 variables operativas (`PCA` acumulando **84.32%** en 3 componentes, normalidad multivariada `Henze-Zirkler` y `MANOVA` con `Wilks' Lambda = 0.3518` y `Pillai's Trace = 0.7219`, $p = 7.66 \times 10^{-57}$), junto con la retrospectiva PSP E0–E3 (`0.71 -> 0.28` defectos/hora), evaluación MoProSoft/CMMI y checklist verificado para el **Sello TDL**.

---

## Ingeniería de Datos (Mtro. Román · 15% Unidad 4)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Optimización medida (50 pts)** | [`src/pipeline_e3_optimizado.py`](../../src/pipeline_e3_optimizado.py) / [`src/benchmark_e3.py`](../../src/benchmark_e3.py) / [`docs/E3/optimizacion_e3.md`](optimizacion_e3.md) | Comparativa reproducible antes vs. después en [`calidad/benchmark_e3.csv`](../../calidad/benchmark_e3.csv): speedup **2.48x** (`1.5324s -> 0.6190s`) en lote productivo y **5.29x** (`59.0257s -> 11.1679s`) en estrés de 22,500 registros x 1,200 POIs; ahorro de RAM del **47.89%**; reducción del **100%** en 6 clases de errores ([`calidad/errores_antes_despues_e3.csv`](../../calidad/errores_antes_despues_e3.csv)) preservando integridad SHA-256 bit a bit. |
| **Dataset publicado y Datasheet (40 pts)** | [`data/publicado/`](../../data/publicado/) / [`docs/E3/datasheet.md`](datasheet.md) / [`data/oro/diccionario_datos.md`](../../data/oro/diccionario_datos.md) | Paquete público en Parquet (ZSTD) y CSV (390 registros $\times$ 42 columnas, **0 nulos**), archivo [`LICENSE`](../../data/publicado/LICENSE) (**CC BY-SA 4.0 / ODbL 1.0**), descriptor [`datapackage.json`](../../data/publicado/datapackage.json) y hashes [`SHA256SUMS.txt`](../../data/publicado/SHA256SUMS.txt). Ficha completa con motivación, composición, recolección, preprocesamiento y usos recomendados/prohibidos. |

---

## Análisis Estadístico (Mtro. Joel · 35% Unidad 5)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Matriz y normalidad multivariada (15 pts)** | [`src/analisis_multivariado_e3.py`](../../src/analisis_multivariado_e3.py) / [`docs/E3/diagnostico_multivariado_e3.png`](diagnostico_multivariado_e3.png) | Matriz multivariada de 6 variables continuas no singulares (`ganancia_neta`, `tarifa_dinamica`, `distancia_km`, `duracion_min`, `tiempo_espera_min`, `temperatura_c`), distancias cuadradas de Mahalanobis $D^2$, Q-Q plot vs $\chi^2_6$ y prueba de Henze-Zirkler ($HZ = 4.2074$, colas pesadas por tarifas dinámicas). |
| **Componentes principales y mapa (50 pts)** | [`laboratorio/multivariado_e3.ipynb`](../../laboratorio/multivariado_e3.ipynb) / [`docs/E3/mapa_multivariado_pca.png`](mapa_multivariado_pca.png) | Estandarización Z-Score, gráfica de sedimentación (Scree Plot), **84.32%** de varianza acumulada en 3 componentes (`PC1: 44.1%` Intensidad Operativa, `PC2: 23.5%` Ambiente Térmico/Tarifa/Espera, `PC3: 16.7%` Presión de Tarifa) y Biplot interpretado para repartidores en [`data/oro/pca_componentes_e3.parquet`](../../data/oro/pca_componentes_e3.parquet). |
| **MANOVA (25 pts)** | [`calidad/metricas_multivariado_e3.csv`](../../calidad/metricas_multivariado_e3.csv) / [`laboratorio/multivariado_e3.ipynb`](../../laboratorio/multivariado_e3.ipynb) | Comparación multivariada entre los 4 turnos operativos (`~ C(turno_horario)`): **Lambda de Wilks = 0.3518** ($p = 5.42 \times 10^{-74}$) y **Traza de Pillai = 0.7219** ($p = 7.66 \times 10^{-57}$), justificando control de error Tipo I familiar frente a múltiples ANOVAs. |

---

## Calidad en los Sistemas de Información (Mtra. Isis · 15% Unidad 4)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Cierre, MoProSoft/CMMI, Tendencias y Sello TDL (65 pts)** | [`docs/E3/calidad_sello_tdl.md`](calidad_sello_tdl.md) / [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) / [`tests/test_e3_optimizacion_dataset.py`](../../tests/test_e3_optimizacion_dataset.py) | Cierre total de incidencias SQA (`0` hallazgos críticos abiertos), autoevaluación de madurez MoProSoft (Nivel 2) y CMMI (Nivel 2) con tabla comparativa ISO 9001/SPICE/PSP, ensayo aplicado sobre DataOps/Observabilidad y verificación de cumplimiento del **Sello TDL** (Disponibilidad **99.43%**, Completitud **100.0%**, **22/22** pruebas Pytest). |
| **Retrospectiva PSP (25 pts)** | [`calidad/retrospectiva_psp_e3.csv`](../../calidad/retrospectiva_psp_e3.csv) / [`src/auditoria_sello_tdl_e3.py`](../../src/auditoria_sello_tdl_e3.py) | Métricas programáticas sobre las bitácoras de Fernando y Milagros (`47.08` horas netas acumuladas E0–E3): descenso sostenido de densidad de defectos de **0.71** (E0) a **0.28 def/hora** (E3) y reducción del retrabajo del **14.71%** al **5.78%**. |

---

## Relatoría de etapa
Enlace a [`docs/relatoria-E3.md`](../relatoria-E3.md)

## Issues / Observaciones cerradas de la etapa
- **Observación Interna E2/E3 #1 (Completitud Capa Oro):** Columnas crudas (`distancia_raw`, `ganancia_raw`) arrastraban 19 nulos a Capa Oro. Resuelto podando campos `*_raw` en `src/pipeline_e3_optimizado.py` (100% completitud).
- **Observación Interna E2/E3 #2 (Robustez Puerta de Calidad):** Coordenadas `NaN`, registros con `ganancia_neta <= 0` y duplicados provocaban fallos o fugas silenciosas. Resuelto con máscaras *NaN-safe*, chequeo neto y deduplicación verificados en `calidad/errores_antes_despues_e3.csv`.
- **Observación Interna E2/E3 #3 (Desempeño Espacial):** Bucle cuadrático $O(N \times M)$ en unión espacial E2 reemplazado por `scipy.spatial.cKDTree` en UTM Zona 13N (`benchmark_e3.py` confirma **5.29x** aceleración en carga 50x).
