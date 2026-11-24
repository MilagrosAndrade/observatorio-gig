# Relatoría E3 · Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
**Equipo:** Fernando Benavides Manzo, Milagros Andrade · **Periodo:** 23 de noviembre de 2026 al 24 de noviembre de 2026

---

## 1. Qué nos propusimos
Optimizar formalmente el pipeline de extremo a extremo reduciendo latencia, consumo de memoria RAM y vulnerabilidades ante datos anómalos de borde, comprobando las mejoras con un benchmark cuantitativo reproducible (`antes vs. después`); publicar el dataset curado al 100% de completitud (`0` celdas nulas) bajo licencia abierta (**CC BY-SA 4.0 / ODbL 1.0**) con su ficha estandarizada (*Datasheet for Datasets*); completar el análisis estadístico multivariado (`PCA`, normalidad multivariada y `MANOVA`); y consolidar la retrospectiva PSP E0–E3 junto a la evidencia de cumplimiento del **Sello TDL**.

---

## 2. Qué hicimos (cronología con fechas, responsable y horas)
Con base en las bitácoras individuales del Personal Software Process ([`calidad/tiempo-fernando.csv`](../calidad/tiempo-fernando.csv) y [`calidad/tiempo-milagros.csv`](../calidad/tiempo-milagros.csv)):

- **2026-11-23 (09:30 - 11:00 | 90 min netos — Fernando Benavides):** Perfilado de cuellos de botella en `pipeline_e1.py` y `pipeline_e2_geo.py` y diseño de la arquitectura *single-pass* con indexación espacial `scipy.spatial.cKDTree`.
- **2026-11-23 (10:00 - 11:45 | 95 min netos — Milagros Andrade):** Definición de la matriz multivariada no singular de 6 variables, estructura del *Datasheet for Datasets* y selección de licencia dual CC BY-SA 4.0 / ODbL 1.0.
- **2026-11-23 (11:15 - 13:30 | 120 min netos — Fernando Benavides):** Implementación de `src/pipeline_e3_optimizado.py` con parseo vectorizado, puerta de calidad *NaN-safe*, compresión ZSTD, codificación `category` y downcasting numérico.
- **2026-11-23 (12:00 - 14:00 | 120 min netos — Milagros Andrade):** Programación de `src/analisis_multivariado_e3.py` (prueba Henze-Zirkler, Q-Q Mahalanobis, PCA con Scree/Biplot y MANOVA) y compilación de `laboratorio/multivariado_e3.ipynb`.
- **2026-11-23 (15:30 - 17:30 | 110 min netos — Fernando Benavides):** Desarrollo y ejecución de `src/benchmark_e3.py` (escala real, estrés 50x de 22,500 filas y suite de 6 clases de errores) más la suite `tests/test_e3_optimizacion_dataset.py`.
- **2026-11-24 (09:30 - 12:00 | 135 min netos — Milagros Andrade):** Redacción de `docs/E3/datasheet.md`, generación programática de la retrospectiva PSP en `src/auditoria_sello_tdl_e3.py` y redacción de `docs/E3/calidad_sello_tdl.md` y `docs/E3/ENTREGA.md`.
- **2026-11-24 (10:00 - 11:30 | 90 min netos — Fernando Benavides):** Implementación del empaquetador abierto `src/publicar_dataset_e3.py` generando `LICENSE`, `datapackage.json` y `SHA256SUMS.txt`, verificados con `pytest`.
- **2026-11-24 (12:15 - 14:00 | 105 min netos — Milagros Andrade):** Redacción de esta relatoría formal `docs/relatoria-E3.md`, actualización del diccionario de datos y validación final del flujo CI en GitHub Actions.

**Esfuerzo neto de la etapa E3:** **865 minutos (14.42 horas)** en 8 sesiones registradas (elevando el acumulado E0–E3 a **47.08 horas**).

---

## 3. Qué decidimos y por qué (alternativas descartadas)
1. **Unificación Single-Pass + `scipy.spatial.cKDTree` en Python/Pandas vs. migración total a Polars:**
   - *Decisión:* Vectorizar sobre el stack existente (NumPy, Pandas 3, PyArrow ZSTD y `scipy.spatial.cKDTree` sobre UTM 13N `EPSG:32613`), obteniendo **5.29x** de aceleración bajo estrés 50x y **-47.89%** de RAM sin romper las interfaces de Pandera ni GeoPandas construidas en E1/E2.
   - *Alternativa descartada:* Reescribir todo en Polars desde cero, lo cual habría requerido re-implementar las pruebas de contrato y la compatibilidad directa con `statsmodels` y `pandera` asumiendo mayor riesgo de regresión en una etapa de 48 horas.
2. **Poda de columnas crudas `*_raw` en Capa Oro vs. retención por compatibilidad:**
   - *Decisión:* Eliminar `distancia_raw`, `duracion_min_raw`, `ganancia_raw` y `fecha_hora_captura` al promover a Capa Oro y al paquete publicado en `data/publicado/`. Esto erradicó las 19 celdas nulas residuales elevando la completitud ISO/IEC 25012 al **100.00%** (las versiones crudas permanecen inmutables en Capa Bronce).
   - *Alternativa descartada:* Conservar los textos crudos en Capa Oro, lo que perpetuaba valores `None` heredados e incrementaba el consumo de memoria y disco.
3. **Licencia Abierta CC BY-SA 4.0 + atribución ODbL 1.0 y exclusión de `distancia_hub_cercano_km` en MANOVA:**
   - *Decisión:* Adoptar CC BY-SA 4.0 con atribución explícita de OpenStreetMap (ODbL), Open-Meteo e INEGI DENUE; y seleccionar `temperatura_c` dentro de las 6 variables continuas del MANOVA agrupado por `turno_horario` tras detectar colinealidad intrazona.

---

## 4. Qué salió mal y cómo lo corregimos (con número de defecto)
- **Defecto Fernando #9 (Tipo: Interfaz | 15 min corrección):**  
  *Problema:* Al convertir `ganancia_neta` a `float32` para maximizar ahorro de memoria, la representación decimal en string (`56.880001...` en lugar de `56.88`) alteraba el hash en `inyectar_trazabilidad_linaje_v3()` haciendo fallar `src/verificar_linaje.py`.  
  *Solución:* Se aplicó downcasting selectivo conservando `float64` exclusivamente en `ganancia_neta` y `float32`/`int16`/`category` en los demás campos, manteniendo **47.89%** de ahorro en RAM con **100% de integridad SHA-256** (`390/390`).
- **Defecto Fernando #10 (Tipo: Datos | 10 min corrección):**  
  *Problema:* En la suite de casos borde de `benchmark_e3.py`, valores `NaN` en `latitud` y lotes pequeños fuera del rango horario de clima causaban que `pipeline_e1.py` evadiera el filtro `if` y colapsara en Pandera con `SchemaError`.  
  *Solución:* Se blindó `evaluar_puerta_calidad_v3()` con chequeos `.isna()` explícitos y `integrar_fuentes_v3()` con respaldo mediano climatológico, reduciendo a `0` las caídas no controladas.
- **Defecto Milagros #8 (Tipo: Datos | 10 min corrección):**  
  *Problema:* Las columnas crudas `distancia_raw` y `ganancia_raw` introducían 19 celdas vacías dentro de la Capa Oro de E2.  
  *Solución:* Podadas en `transformar_a_capa_oro_v3()` y actualizado [`data/oro/diccionario_datos.md`](../data/oro/diccionario_datos.md).
- **Defecto Milagros #9 (Tipo: Verificación | 15 min corrección):**  
  *Problema:* Al correr MANOVA inicial por `zona` incluyendo `distancia_hub_cercano_km`, esa columna tenía varianza intrazona nula (por usar centroides de zona) colapsando `Wilks' Lambda` a `0.0000`, y `Henze-Zirkler` ($HZ=4.2074$) mostró colas pesadas por picos tarifarios.  
  *Solución:* Se sustituyó en la matriz de MANOVA por `temperatura_c` evaluando diferencias multivariadas entre `turno_horario` (`Wilks = 0.3518`, $p = 5.42 \times 10^{-74}$) y se reportó la **Traza de Pillai** ($0.7219$, $p = 7.66 \times 10^{-57}$) por su robustez ante no normalidad.

---

## 5. Qué aprendimos de cada materia
### Ingeniería de Datos
Comprobamos en cifras reales cómo decisiones algorítmicas simples —como sustituir `.iterrows()` y bucles espaciales $O(N \times M)$ por máscaras NumPy e índices `cKDTree`, comprimir con ZSTD y podar columnas crudas— escalan el throughput **5.29x** bajo carga 50x mientras reducen a cero la nulidad y la pérdida silenciosa de datos. Publicar con *Datasheet* y checksums SHA-256 convierte un archivo interno en un activo reutilizable por terceros.

### Análisis Estadístico para Ciencia de Datos
Confirmamos por qué MANOVA es indispensable frente a varios ANOVA aislados: los turnos horarios (`Madrugada`, `Mañana`, `Tarde`, `Noche`) no difieren en una sola métrica, sino en un perfil conjunto de temperatura, espera, tarifa dinámica y ganancia neta ($84.32\%$ de varianza capturada por 3 componentes principales), donde las noches combinan tarifa dinámica elevada con mayor rendimiento sin requerir recorridos más largos.

### Calidad en los Sistemas de Información
La retrospectiva cuantitativa PSP demostró que sostener bitácoras individuales y ampliar las pruebas automatizadas (`7 -> 12 -> 17 -> 22` pruebas) redujo progresivamente nuestra densidad de defectos de **0.71** (E0) a **0.28 defectos/hora** (E3) y nuestro retrabajo del **14.71%** al **5.78%**, cumpliendo los umbrales objetivos solicitados por el Sello TDL.

---

## 6. Evidencias
- **Pipeline E3 Optimizado:** [`src/pipeline_e3_optimizado.py`](../src/pipeline_e3_optimizado.py)
- **Benchmark Comparativo Antes vs. Después:** [`src/benchmark_e3.py`](../src/benchmark_e3.py), [`docs/E3/optimizacion_e3.md`](E3/optimizacion_e3.md) y [`docs/E3/benchmark_comparativo_e3.png`](E3/benchmark_comparativo_e3.png)
- **Dataset Publicado con Licencia Abierta:** [`data/publicado/`](../data/publicado/) (`LICENSE`, `datapackage.json`, `SHA256SUMS.txt`)
- **Datasheet Estandarizado:** [`docs/E3/datasheet.md`](E3/datasheet.md)
- **Laboratorio Multivariado (PCA + MANOVA):** [`src/analisis_multivariado_e3.py`](../src/analisis_multivariado_e3.py), [`laboratorio/multivariado_e3.ipynb`](../laboratorio/multivariado_e3.ipynb) y [`docs/E3/mapa_multivariado_pca.png`](E3/mapa_multivariado_pca.png)
- **SQA, Retrospectiva PSP y Sello TDL:** [`docs/E3/calidad_sello_tdl.md`](E3/calidad_sello_tdl.md) y [`calidad/retrospectiva_psp_e3.csv`](../calidad/retrospectiva_psp_e3.csv)
- **Pruebas Pytest E3 (22/22 aprobadas):** [`tests/test_e3_optimizacion_dataset.py`](../tests/test_e3_optimizacion_dataset.py)
- **Ficha Técnica de Entrega:** [`docs/E3/ENTREGA.md`](E3/ENTREGA.md)

---

## Uso de IA generativa (herramienta y para qué)
Se utilizó el asistente de inteligencia artificial **Antigravity (Google DeepMind)** como herramienta de pair-programming para:
1. Diseñar la vectorización del pipeline `pipeline_e3_optimizado.py`, la indexación espacial `scipy.spatial.cKDTree` y el esquema de downcasting seguro que preserva los hashes SHA-256 de linaje.
2. Construir el banco de pruebas `benchmark_e3.py` (incluyendo medición de memoria con `tracemalloc` y suite de errores inyectados) y las pruebas de verificación `test_e3_optimizacion_dataset.py`.
3. Estructurar el análisis multivariado (implementación de Henze-Zirkler, gráficos PCA/Q-Q y MANOVA) y las plantillas de *Datasheet for Datasets* y descriptor Frictionless `datapackage.json`.  
Todo código, benchmark, análisis estadístico, licencia y documento fue ejecutado y verificado localmente por Fernando Benavides Manzo y Milagros Andrade.
