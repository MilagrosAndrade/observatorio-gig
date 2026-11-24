# Reporte Técnico de Optimización Medida del Pipeline (Entrega E3)
**Proyecto:** Observatorio de Rentabilidad para Repartidores y Conductores (Gig Economy Colima)  
**Comparativa Empírica:** Pipeline Baseline (`pipeline_e1.py` + `pipeline_e2_geo.py`) vs. Pipeline Optimizado (`src/pipeline_e3_optimizado.py`)

---

## 1. Resumen Ejecutivo de Mejoras Medidas

| Dimensión Evaluada | Escala Productiva ($N=450$, $M=120$) | Escala Estrés 50x ($N=22,500$, $M=1,200$ POIs) | Mecanismo Técnico Aplicado |
|---|---|---|---|
| **Tiempo de Ejecución** | `1.5324 s` $\rightarrow$ **`0.6190 s`** (**2.48x** más rápido, **-59.61%**) | `59.0257 s` $\rightarrow$ **`11.1679 s`** (**5.29x** más rápido, **-81.08%**) | Flujo Single-Pass en memoria, vectorización NumPy/Pandas y `scipy.spatial.cKDTree` $O(N \log M)$. |
| **Memoria RAM (Capa Oro Deep)** | `276.32 KB` $\rightarrow$ **`144.00 KB`** (**-47.89% RAM**) | `13.51 MB` $\rightarrow$ **`7.05 MB`** (**-47.79% RAM**) | Downcasting `float32`/`int16`/`int8`, codificación `category` y poda de columnas `*_raw`. |
| **Pico de Heap Python (`tracemalloc`)** | `2.32 MB` $\rightarrow$ **`1.61 MB`** | `50.44 MB` $\rightarrow$ **`21.40 MB`** | Eliminación de copias intermedias de DataFrames y serializaciones redundantes a disco. |
| **Tamaño en Disco (Parquet)** | `109.20 KB` $\rightarrow$ **`72.40 KB`** | `1784.23 KB` $\rightarrow$ **`884.36 KB`** | Compresión columnar **ZSTD** en PyArrow + eliminación de columnas crudas redundantes. |
| **Celdas Nulas en Capa Oro** | `19` nulos $\rightarrow$ **`0` nulos** (**100.00% Completitud**) | `950` nulos $\rightarrow$ **`0` nulos** (**100.00% Completitud**) | Eliminación de campos crudos obsoletos y limpieza integral certificada. |
| **Incidencias en Torture Suite** | `41` fallos/fugas $\rightarrow$ **`0` fallos/fugas** (**100% Reducción**) | Verificado con suite reproducible | Validación NaN-safe, chequeo de `ganancia_neta > 0`, deduplicación de IDs y clima. |

![Comparativa Gráfica Benchmark E3](benchmark_comparativo_e3.png)

---

## 2. Cuellos de Botella Detectados y Decisiones de Ingeniería

1. **Eliminación de complejidad cuadrática $O(N \times M)$ en unión espacial:**
   - *Antes:* `pipeline_e2_geo.py` iteraba viaje por viaje en Python calculando la norma euclidiana contra los $M$ establecimientos en cada iteración. En cargas de $22,500 \times 1,200$, esto dispara 27 millones de operaciones por distancia.
   - *Después:* `src/pipeline_e3_optimizado.py` indexa los POIs en UTM Zona 13N mediante `scipy.spatial.cKDTree` ejecutado en C compilado ($O(N \log M)$), reduciendo drásticamente el tiempo espacial y manteniendo exactamente la misma precisión métrica.
2. **Erradicación de `.iterrows()` y `.apply()` en Puerta de Calidad y Linaje SHA-256:**
   - *Antes:* `evaluar_puerta_calidad()` e `inyectar_trazabilidad_linaje()` recorrían el DataFrame mediante `df.iterrows()`, instanciando objetos `pd.Series` por fila.
   - *Después:* La puerta de calidad opera al 100% sobre máscaras booleanas vectorizadas de NumPy y el generador SHA-256 itera sobre tuplas nativas con `zip(...)` preservando la invariante exacta en `ganancia_neta` (`float64`) para mantener compatibilidad criptográfica con `src/verificar_linaje.py`.
3. **Flujo Single-Pass en Memoria vs. Doble I/O de Disco:**
   - *Antes:* E1 persistía 4 archivos a disco que E2 volvía a leer, transformar y sobrescribir.
   - *Después:* Un solo paso lineal transforma Bronce $\rightarrow$ Plata $\rightarrow$ Geoespacial + Linaje $\rightarrow$ Oro + Paquete Publicado.

---

## 3. Detalle Cuantitativo de Reducción de Errores (`calidad/errores_antes_despues_e3.csv`)

| Clase de Error Inyectada / Detectada | Antes (E1+E2) | Después (E3) | Reducción (%) | Comportamiento Verificado |
|---|---|---|---|---|
| **Coordenadas NaN (Crash SchemaError Pandera)** | 3 | **0** | **100.0%** | Baseline colapsa pipeline completo con SchemaError; E3 segrega 3/3 a cuarentena. |
| **Temperatura NaN (Fallo de evaluación lógica)** | 2 | **0** | **100.0%** | E3 evalúa explícitamente .isna() evitando fallos no controlados en Pandera. |
| **Fuga de ganancia_neta <= 0 a Capa Plata** | 3 | **0** | **100.0%** | Baseline deja pasar viajes con pérdida neta; E3 los retiene en cuarentena. |
| **Duplicados de id_registro en Capa Plata/Oro** | 4 | **0** | **100.0%** | E3 valida unicidad estricta de llave primaria antes de consolidar Plata. |
| **Multiplicación cartesiana por clima duplicado** | 10 | **0** | **100.0%** | Baseline duplica filas en el merge; E3 deduplica timestamps climáticos al ingestar. |
| **Celdas nulas residuales en Capa Oro (*_raw)** | 19 | **0** | **100.0%** | Poda de columnas *_raw eleva completitud de Capa Oro al 100.00%. |

---

## 4. Reproducibilidad del Benchmark
Cualquier auditor puede replicar exactamente estas mediciones ejecutando:
```bash
python -m src.benchmark_e3
```
