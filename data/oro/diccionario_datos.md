# Diccionario de Datos — Capa Oro y Dataset Publicado (v3.0)
## Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)

Este diccionario documenta los **42 campos curados** del dataset transaccional (`data/oro/gig_observatorio_oro.parquet` y `data/publicado/gig_economy_colima_curado_v3.parquet`) y los **12 campos** de la serie horaria agregada (`gig_observatorio_serie_oro.parquet`).  
En la **Entrega E3**, se podaron las 4 columnas crudas intermedias (`distancia_raw`, `duracion_min_raw`, `ganancia_raw`, `fecha_hora_captura`) eliminando el 100% de celdas nulas residuales y reduciendo el peso en RAM en **47.89%** mediante downcasting controlado.

---

### 1. Dataset Transaccional Curado (`gig_economy_colima_curado_v3.parquet` — 390 filas $\times$ 42 columnas)

| Nombre de Campo | Tipo E3 Optimizado | Origen | Descripción | Rango / Dominio Válido | Regla de Calidad / Optimización |
|---|---|---|---|---|---|
| `id_registro` | `str` | Bronce (Gig) | Identificador único del viaje / entrega | Formato `REG-GIG-XXXX` | Llave primaria única (duplicados a cuarentena) |
| `plataforma` | `category` | Plata (Entity Res.) | Plataforma operativa homologada | `Uber`, `DiDi`, `Mercado Libre Extra` | Catálogo cerrado validado por Pandera |
| `zona` | `category` | Bronce | Subzona metropolitana del viaje | 5 subzonas de Colima y Villa de Álvarez | Codificación categórica para ahorro de RAM |
| `latitud` | `float32` | Bronce | Latitud geográfica WGS84 | $[19.10, 19.40]$ | Chequeo NaN-safe; fuera de área va a cuarentena |
| `longitud` | `float32` | Bronce | Longitud geográfica WGS84 | $[-103.85, -103.60]$ | Chequeo NaN-safe; fuera de área va a cuarentena |
| `municipio` | `category` | Bronce | Municipio metropolitano | `Colima`, `Villa de Alvarez` | Nivel intermedio de jerarquía geográfica |
| `tarifa_dinamica` | `float32` | Bronce | Multiplicador dinámico por demanda | $[1.00, 5.00]$ | Fuera de rango se enruta a cuarentena |
| `gasto_gasolina_estimado` | `float32` | Plata | Costo estimado de combustible (\$2.85/km) | $\ge 0.0$ MXN | Base para calcular rentabilidad real neta |
| `tiempo_espera_min` | `float32` | Plata (MAR) | Minutos de espera en recolección | $\ge 0.0$ min | Imputado por mediana horaria (MAR) |
| `pedidos_entregados` | `int8` | Bronce | Cantidad de entregas en el servicio | $[1, 10]$ | Downcasting entero de 8 bits |
| `fecha_hora` | `datetime64[ns]` | Plata | Marca temporal exacta del viaje | Cronológico local | Parseo vectorizado ISO / DMY |
| `fecha_hora_hora` | `datetime64[ns]` | Plata | Marca temporal truncada a la hora | `YYYY-MM-DD HH:00:00` | Llave de unión deduplicada con clima |
| `ganancia_bruta` | `float32` | Plata (MNAR) | Ingreso bruto antes de gasolina (MXN) | $> \text{gasto\_gasolina}$ | Estimada por modelo tarifario si faltaba (MNAR) |
| `distancia_km` | `float32` | Plata (MCAR) | Distancia recorrida en kilómetros | $> 0.0$ km | Imputación MCAR por mediana de zona |
| `duracion_min` | `float32` | Bronce | Duración total del viaje en minutos | $> 0.0$ min | Rechazo si $\le 0$ |
| `temperatura_c` | `float32` | Bronce (Open-Meteo) | Temperatura ambiente horaria (°C) | $[10.0, 48.0]\,^\circ\text{C}$ | Respaldo climatológico ante micro-lotes |
| `lluvia_mm` | `float32` | Bronce (Open-Meteo) | Precipitación pluvial horaria (mm) | $\ge 0.0$ mm | Factor disparador de tarifa dinámica |
| `codigo_clima` | `int16` | Bronce (Open-Meteo) | Código estándar WMO de clima | Entero WMO | Downcasting entero de 16 bits |
| `hora` | `int8` | Oro | Hora del día extraída | $[0, 23]$ | Base para clasificación por turnos |
| `ganancia_neta` | `float64` | Plata | Ganancia real neta en bolsillo (MXN) | $> 0.0$ MXN | Mantiene `float64` para invariante SHA-256 exacto |
| `z_score_robusto` | `float32` | Plata | Puntaje Z basado en MAD | Decimal | $Z_{rob} = (x - \text{mediana}) / (1.4826 \times MAD)$ |
| `es_atipico_iqr` | `bool` | Plata | Indicador atípico por Rango Intercuartílico | `True` / `False` | Fuera de $[Q_1 - 1.5 IQR, Q_3 + 1.5 IQR]$ |
| `es_atipico_robusto` | `bool` | Plata | Indicador atípico por Z-Score Robusto | `True` / `False` | $|Z_{rob}| > 3.0$ |
| `flag_atipico_negocio` | `int8` | Plata | Bandera de pico genuino de demanda | `0` / `1` | Conserva atípicos por lluvia o tarifa $\ge 1.8$ |
| `densidad_comercios_zona` | `int16` | E2 GeoPandas | Conteo de POIs comerciales en la zona | $> 0$ establecimientos | Fuente OpenStreetMap & DENUE-INEGI |
| `distancia_hub_cercano_km` | `float32` | E3 `cKDTree` | Distancia métrica UTM 13N al hub más próximo | $\ge 0.0$ km | Calculada en `EPSG:32613` en $O(N \log M)$ |
| `hub_comercial_referencia` | `category` | E2 / E3 Geo | Nombre del comercio / hub más cercano | Cadena POI | Referencia operativa para punto de espera |
| `indice_accesibilidad_pedidos` | `float32` | E2 / E3 Geo | Proximidad comercial inversa | Decimal $> 0$ | $1 / (\text{dist\_hub\_km} + 0.1)$ |
| `linaje_fuente_bronce` | `str` | E2 / E3 Linaje | URI de procedencia exacta en Capa Bronce | URI compuesto | Trazabilidad 100% hasta archivo fuente |
| `linaje_fecha_ingesta` | `str` | E2 / E3 Linaje | Timestamp original de captura | ISO-8601 | Auditoría temporal |
| `linaje_pipeline_version` | `category` | E3 Linaje | Versión del pipeline certificador | `ETL_v3.0_E3_Optimizado` | Control de versiones del flujo ETL |
| `linaje_checksum_sha256` | `str` | E2 / E3 Linaje | Firma SHA-256 determinística de la tupla | Hex 64 chars | Comprobable con `src/verificar_linaje.py` |
| `distancia_km_minmax` | `float32` | Oro | Distancia normalizada Min-Max | $[0.0, 1.0]$ | Escalamiento lineal para tableros |
| `duracion_min_minmax` | `float32` | Oro | Duración normalizada Min-Max | $[0.0, 1.0]$ | Escalamiento lineal |
| `tiempo_espera_min_minmax` | `float32` | Oro | Espera normalizada Min-Max | $[0.0, 1.0]$ | Escalamiento lineal |
| `ganancia_neta_zscore` | `float32` | Oro | Ganancia neta estandarizada Z-Score | Media 0, Desv 1 | Entrada para PCA y MANOVA |
| `temperatura_c_zscore` | `float32` | Oro | Temperatura estandarizada Z-Score | Media 0, Desv 1 | Entrada para modelos multivariados |
| `tarifa_dinamica_zscore` | `float32` | Oro | Tarifa dinámica estandarizada Z-Score | Media 0, Desv 1 | Entrada para modelos multivariados |
| `categoria_tarifa` | `category` | Oro | Tramo discretizado de demanda | 4 categorías | `Base`, `Moderada`, `Alta`, `Dinamica Extrema` |
| `turno_horario` | `category` | Oro | Segmento operativo del día | 4 turnos | `Madrugada`, `Mañana`, `Tarde`, `Noche` |
| `estado` | `category` | Oro | Entidad federativa (jerarquía espacial) | `Colima` | Nivel superior de jerarquía geográfica |
| `region_geografica` | `category` | Oro | Etiqueta compuesta Municipio - Zona | Cadena compuesta | Agrupación territorial para análisis |

---

### 2. Dataset Agregado de Series Temporales (`gig_economy_colima_series_horarias_v3.parquet` — 373 filas $\times$ 12 columnas)

| Campo | Tipo E3 | Descripción |
|---|---|---|
| `fecha_hora_hora` | `datetime64[ns]` | Marca temporal horaria continua |
| `zona` | `category` | Subzona metropolitana |
| `municipio` | `category` | Municipio (`Colima` o `Villa de Alvarez`) |
| `total_viajes` | `int16` | Total de viajes completados en la hora |
| `ganancia_neta_promedio` | `float64` | Promedio de ganancia neta horaria (\$ MXN) |
| `ganancia_neta_mediana` | `float64` | Mediana robusta de ganancia neta horaria (\$ MXN) |
| `tarifa_dinamica_promedio` | `float32` | Promedio del multiplicador dinámico |
| `duracion_promedio_min` | `float32` | Tiempo medio de entrega en minutos |
| `distancia_promedio_km` | `float32` | Distancia media por viaje en kilómetros |
| `temperatura_promedio_c` | `float32` | Temperatura ambiente promedio (°C) |
| `lluvia_acumulada_mm` | `float32` | Lluvia acumulada en la hora (mm) |
| `viajes_alta_demanda` | `int16` | Conteo de viajes con pico legítimo (`flag_atipico_negocio = 1`) |
