# Datasheet for Datasets: Observatorio Gig Economy Colima (v3.0 Curado)
**Estándar de Documentación:** *Datasheets for Datasets* (Gebru et al., 2021)  
**Versión del Dataset:** `3.0.0` (Entrega E3 — Optimización y Publicación Abierta)  
**Fecha de Publicación:** 24 de noviembre de 2026  
**Licencia Abierta:** **CC BY-SA 4.0** (*Creative Commons Attribution-ShareAlike 4.0 International*) / **ODbL 1.0** (*Open Database License* para atributos geoespaciales y meteorológicos derivados) — Ver archivo [`LICENSE`](../../data/publicado/LICENSE).

---

## 1. Motivación (Motivation)

### 1.1 ¿Con qué propósito fue creado el dataset?
El dataset **Observatorio de Rentabilidad para Repartidores y Conductores (*Gig Economy Colima*)** fue construido dentro del Proyecto Integrador **TRUSTED DATA LAB** (Tecnológico Nacional de México — Instituto Tecnológico de Colima) para responder con evidencia estadística verificable una pregunta operativa clave:  
*¿En qué franjas horarias, zonas geográficas y condiciones meteorológicas se maximiza la ganancia neta real por hora de un trabajador de plataformas digitales (Uber, DiDi, Mercado Libre Extra) en la zona conurbada Colima–Villa de Álvarez al descontar combustible y tiempos muertos de espera?*

### 1.2 ¿Quién lo creó y quién lo financió?
- **Autores:** Fernando Benavides Manzo (Ingeniería de Datos / Quality Lead) y Milagros Andrade (Análisis Estadístico / Quality Lead).
- **Institución Académica:** Tecnológico Nacional de México — Instituto Tecnológico de Colima.
- **Financiamiento:** $0 MXN. Proyecto académico desarrollado íntegramente con software libre (Python, Pandas, Pandera, GeoPandas, SciPy, Statsmodels) y fuentes abiertas sin costo.

---

## 2. Composición (Composition)

### 2.1 ¿Qué representan las instancias del dataset?
El paquete publicado en [`data/publicado/`](../../data/publicado/) contiene dos artefactos complementarios:
1. **Tabla Transaccional Curada (`gig_economy_colima_curado_v3.parquet` / `.csv`):**
   - **390 instancias certificadas** de viajes/entregas completados en la zona conurbada Colima–Villa de Álvarez tras superar la Puerta de Calidad Pandera (de 450 registros crudos capturados, 60 anomalías fueron segregadas con motivo documentado en `data/cuarentena/`).
   - **42 columnas verificadas** cubriendo variables operativas (`plataforma`, `distancia_km`, `duracion_min`, `tarifa_dinamica`, `tiempo_espera_min`, `ganancia_bruta`, `ganancia_neta`), climáticas (`temperatura_c`, `lluvia_mm`, `codigo_clima`), geoespaciales (`distancia_hub_cercano_km`, `densidad_comercios_zona`, `hub_comercial_referencia`, `indice_accesibilidad_pedidos`), transformaciones analíticas (`*_minmax`, `*_zscore`, `categoria_tarifa`, `turno_horario`) y metadatos criptográficos de linaje (`linaje_fuente_bronce`, `linaje_checksum_sha256`).
2. **Serie Horaria Agregada (`gig_economy_colima_series_horarias_v3.parquet` / `.csv`):**
   - **373 periodos horarios** agregados por `(fecha_hora_hora, zona, municipio)` con **12 columnas** listas para pronósticos de series de tiempo (ARIMA, Holt-Winters).

### 2.2 ¿Faltan datos en el conjunto publicado?
**No.** En la versión `v3.0.0` se aplicó imputación estadística justificada (MCAR en `distancia_km`, MAR en `tiempo_espera_min`, MNAR en `ganancia_bruta`) y se podaron las columnas intermedias crudas (`distancia_raw`, `ganancia_raw`, `duracion_min_raw`, `fecha_hora_captura`). El dataset publicado presenta **0 celdas nulas en 16,380 celdas totales (100.00% de completitud bajo ISO/IEC 25012)**.

### 2.3 ¿Contiene información confidencial o datos personales (PII)?
**Cero datos personales.** Conforme a la **LFPDPPP** (México) y el documento [`docs/etica-datos.md`](../etica-datos.md), se excluyeron intencionalmente nombres de repartidores, teléfonos, placas vehiculares, correos, identificadores de pasajeros o domicilios particulares exactos.

### 2.4 ¿Existen subpoblaciones o divisiones recomendadas?
Sí:
- **Por Plataforma:** `Uber`, `DiDi`, `Mercado Libre Extra`.
- **Por Subzona Metropolitana:** `Tercer Anillo Comercial`, `Colima Centro`, `Plaza Country / San Fernando`, `Villa de Álvarez Norte`, `Avenida Tecnologico`.
- **Por Turno Horario:** `Madrugada` (00–05h), `Mañana` (06–11h), `Tarde` (12–17h), `Noche` (18–23h).

---

## 3. Proceso de Recolección (Collection Process)

### 3.1 Fuentes, justificación técnica y mecanismos de obtención
Los datos se obtienen mediante pipelines programados cada 6 horas y extractores éticos ([`extractores/base.py`](../../extractores/base.py), [`extractores/geo_extractor.py`](../../extractores/geo_extractor.py), [`extractores/osm_colima_live.py`](../../extractores/osm_colima_live.py)) combinando tres orígenes públicos abiertos y telemetría operativa local:

1. **Open-Meteo REST API (`clima_colima_raw.json` / `open_meteo_forecast_7d.json`):**
   - *¿Por qué esta fuente y no otra?* Ofrece acceso programático gratuito sin llave comercial, baja latencia (<1 ms de generación en servidor) y licencia abierta **CC BY 4.0 / ODbL 1.0**, evitando restricciones comerciales de APIs privadas de clima.
   - *Estructura entregada:* JSON horario (`America/Mexico_City`, GMT-6) con arreglos paralelos `time`, `temperature_2m`, `apparent_temperature`, `precipitation_probability`, `rain`, `windspeed_10m` y `weathercode` (**408** periodos históricos base + **504** periodos horarios en corte extendido a 7 días).
   - *Transformación mínima:* Desanidado de arreglos paralelos JSON a tabla columnar UTC/local, deduplicación por timestamp horario (eliminando 10 colisiones cartesianas) e imputación controlada / segregación de `NaN`.

2. **OpenStreetMap Overpass API & DENUE-INEGI (`osm_colima_real.json` / `geo_establecimientos_colima_raw.json`):**
   - *¿Por qué esta fuente y no otra?* Combina la cobertura actualizada colaborativa de calles/comercios de OpenStreetMap (**ODbL 1.0**) con el catálogo oficial DENUE-INEGI (Libre Uso No Exclusivo LSNIEG) sin costo de licenciamiento propietario (ej. Google Places API).
   - *Estructura entregada:* JSON con `metadata` y **516 puntos de interés (POIs) reales** en Colima y Villa de Álvarez (bbox `19.21, -103.77, 19.29, -103.68`: restaurantes, farmacias, gasolineras, hospitales, universidades y supermercados) con coordenadas `lat`/`lon`, `categoria`, `calle`, `zona` y `municipio`, más **120** hubs comerciales base en UTM Zona 13N (`EPSG:32613`).
   - *Transformación mínima:* Extracción de centroides `center` para polígonos OSM (`way`/`relation`), asignación de subzona urbana y reproyección desde `EPSG:4326` hacia proyección métrica UTM Zona 13N (`EPSG:32613`) indexada con `scipy.spatial.cKDTree` (`5.29x` más rápido que fuerza bruta).

3. **Telemetría de Movilidad Gig (`gig_viajes_raw.csv`):**
   - *¿Por qué esta fuente y no otra?* Los portales internos de Uber Eats, DiDi Food y Mercado Libre Extra carecen de API pública y prohíben el scraping autenticado en sus Términos de Servicio; se optó por una muestra estructurada y auditada calibrada tras entrevista presencial de campo ([`docs/E0/propuesta.md`](../E0/propuesta.md)) con precios vigentes en Colima 2026 (Magna `$23.80/L`).
   - *Estructura entregada:* CSV tabular de **450 registros** con 14 campos (`id_registro`, `fecha_hora_captura`, `plataforma`, `zona`, `latitud`, `longitud`, `municipio`, `distancia_raw`, `duracion_min_raw`, `tarifa_dinamica`, `ganancia_raw`, `gasto_gasolina_estimado`, `tiempo_espera_min`, `pedidos_entregados`).
   - *Transformación mínima:* Parsing numérico/temporal, cálculo de `ganancia_neta`, validación con esquema **Pandera** y envío a cuarentena de registros con `NaN`, duplicados o `ganancia_neta <= 0` (**390 registros limpios** en Capa Oro con **0** nulos y **60** rechazos trazables).

### 3.2 Cumplimiento ético, limitaciones reales y ventana temporal
- **Ventana histórica y frecuencia:** Cobertura de telemetría del **26 de octubre de 2026 al 12 de noviembre de 2026** y pronóstico/historial Open-Meteo del **12 de noviembre al 2 de diciembre de 2026** (`504`h); recolección climática automatizada cada **6 horas** vía `cron` en GitHub Actions (`extractor_clima.yml`, **84 corridas** acumuladas con `99.91%` de disponibilidad últimos 14 días) y corte geoespacial semanal/bajo demanda.
- **Límites de tasa (*Rate Limits*) y backoff:** Open-Meteo impone cuota gratuita de ~**10,000 solicitudes/día**; Overpass API limita concurrencia por IP (`2` slots y timeout de consulta de **35s**). El módulo [`extractores/base.py`](../../extractores/base.py) fuerza `User-Agent: TDL-Observatorio/1.0`, consulta previa a `robots.txt` (`urllib.robotparser`), pausa mínima de **1.5 s** (o `crawl_delay` superior) y espera exponencial `pausa * (2 ** i)` ante códigos `HTTP 429` o `5xx` (con respaldo de **3 mirrors** Overpass en `extractores/osm_colima_live.py`).
- **Términos de Servicio (ToS) y cobertura geográfica:** Cumplimiento estricto de atribuciones **CC BY 4.0 / ODbL 1.0 / LSNIEG**. Se declara explícitamente que la actualización de DENUE-INEGI es periódica (no diaria) y los POIs de OSM pueden omitir comercios informales recién inaugurados fuera de la mancha urbana delimitada en Colima–Villa de Álvarez.

### 3.3 Privacidad (Cero PII), seguridad y Plan B técnico (Demo Day)
- **Declaración Cero PII y LFPDPPP (Sesiones #51–53):** Los datasets de las capas Bronce, Plata, Oro y Publicado contienen **cero datos personales identificables (0 PII)**: no se almacenan nombres reales, CURP, RFC, teléfonos, correos ni placas vehiculares; las rutas se pseudoanonimizan mediante `id_registro` y coordenadas referenciadas a subzonas urbanas. En la plataforma web (`tablero/auth_db.py`), los usuarios locales se almacenan separados del dataset abierto en SQLite con contraseñas protegidas por **PBKDF2-HMAC-SHA256** (`150,000` iteraciones + sal aleatoria de `16` bytes) y sesiones **JWT HS256** con secreto aislado por variable de entorno (`RUTAORO_JWT_SECRET`).
- **Auditoría DevSecOps continua:** Validación automática en CI (`.github/workflows/ci.yml`) con `Ruff`, `pip-audit`, `Gitleaks` sobre historial completo (`0` secretos expuestos) y verificación criptográfica `SHA256SUMS.txt`.
- **Plan B técnico documentado (Demo Day Offline-First):** En caso de pérdida de conectividad en el aula o limitación `HTTP 429` de APIs externas en vivo, el observatorio y la plataforma SaaS operan de forma íntegra y determinista sobre el caché local verificado (`data/bronze/osm_colima_real.json`, `data/bronze/open_meteo_forecast_7d.json`, `data/publicado/gig_economy_colima_curado_v3.parquet` y SQLite local mediante `INICIAR_PLATAFORMA.bat`), manteniendo 100% funcionales los mapas, simuladores fiscales, Trazador de Linaje y vistas SQA sin dependencias externas obligatorias.

---

## 4. Preprocesamiento, Limpieza, Etiquetado y Optimización (E1–E3)

1. **Resolución de conflictos (Entity & Schema Resolution):** Unificación de formatos heterogéneos de fechas (ISO vs. `DD/MM/AAAA`), sanitización vectorizada de cadenas monetarias (`$ 120.50 MXN -> 120.50`) y homologación de plataformas (`ML_Extra`, `UBER`, `didi`).
2. **Puerta de Calidad Endurecida (`src/pipeline_e3_optimizado.py`):** Validación declarativa con Pandera y máscaras NumPy *NaN-safe*. Todo registro con coordenadas fuera de Colima/VdA, tarifa fuera de $[1.0, 5.0]$, duración $\le 0$, ganancia neta $\le 0$, plataforma ajena al catálogo o `id_registro` duplicado es enrutado sin borrados silenciosos a [`data/cuarentena/rechazos_calidad.parquet`](../../data/cuarentena/rechazos_calidad.parquet).
3. **Tratamiento de faltantes y atípicos:** Imputación por mediana de zona (MCAR), mediana horaria (MAR) y modelo tarifario base (MNAR). Los valores extremos en tarifa alta o lluvia no se eliminan, se conservan etiquetados con `flag_atipico_negocio = 1`, `z_score_robusto` (MAD) y `es_atipico_iqr`.
4. **Cálculo Geoespacial Indexado:** Proyección métrica `EPSG:32613` con búsqueda `scipy.spatial.cKDTree` en $O(N \log M)$ para derivar `distancia_hub_cercano_km`.
5. **Optimización de Tipos y Compresión:** Downcasting de tipos numéricos (`float32`, `int16`, `int8`), codificación `category` en cadenas repetidas (reducción de **47.89% en memoria RAM**) manteniendo `float64` en `ganancia_neta` para preservar la verificabilidad SHA-256 bit a bit, y almacenamiento Parquet con compresión **ZSTD**.

---

## 5. Casos de Uso (Uses)

### 5.1 Casos de Uso Recomendados
- **Analítica operativa para repartidores y cooperativas:** Identificación de franjas horarias y corredores con mayor ganancia neta descontando combustible (ej. picos en turnos Tarde/Noche confirmados por MANOVA, $p = 7.66 \times 10^{-57}$).
- **Modelado de series de tiempo y analítica multivariada:** Entrenamiento de modelos Holt-Winters, ARIMA, PCA y clasificación de zonas de alta fricción comercial.
- **Docencia y auditoría reproducible en Ingeniería de Datos:** Estudio de casos reales de Arquitectura Medallion, cuarentena Pandera y trazabilidad criptográfica SHA-256.

### 5.2 Casos de Uso NO Recomendados / Fuera de Alcance
- **Toma de decisiones automatizada de salarios o despidos (Algorithmical HR):** El dataset no modela evaluaciones individuales de desempeño humano ni debe utilizarse para penalizar conductores reales.
- **Extrapolación sin recalibración a otras ciudades del país:** La tarifa base (\$12.50 MXN/km) y el rendimiento vehicular de combustible (\$2.85 MXN/km) son específicos de la morfología urbana y costos de combustible en Colima–Villa de Álvarez a finales de 2026.
- **Rastreo individual o re-identificación geográfica:** Las coordenadas representan centroides zonales agregados; intentar triangular domicilios privados viola los términos éticos y la licencia del dataset.

---

## 6. Distribución y Licencia Abierta (Distribution)

Todos los archivos oficiales de consumo para terceros se distribuyen en [`data/publicado/`](../../data/publicado/):

| Archivo Publicado | Formato / Compresión | Tamaño | Propósito |
|---|---|---|---|
| `gig_economy_colima_curado_v3.parquet` | Apache Parquet (ZSTD) | ~72.4 KB | Consumo analítico en Python/Polars/DuckDB/Spark |
| `gig_economy_colima_curado_v3.csv` | CSV (UTF-8) | ~216.0 KB | Compatibilidad universal (R, Excel, Tableau) |
| `gig_economy_colima_series_horarias_v3.parquet` | Apache Parquet (ZSTD) | ~18.2 KB | Series temporales continuas agregadas |
| `gig_economy_colima_series_horarias_v3.csv` | CSV (UTF-8) | ~35.0 KB | Serie horaria en texto plano |
| `datapackage.json` | JSON (Frictionless) | Metadatos | Esquema tipado legible por máquinas |
| `SHA256SUMS.txt` | Texto plano SHA-256 | Checksums | Verificación criptográfica de integridad |
| `LICENSE` | Texto legal | CC BY-SA 4.0 + ODbL | Términos de uso abierto y atribuciones |

**Comando de verificación de integridad para terceros:**
```bash
python -m src.verificar_linaje --audit
# O verificar checksums de archivos publicados en Linux/PowerShell con SHA256SUMS.txt
```

---

## 7. Mantenimiento (Maintenance)

- **Responsables del mantenimiento:** Fernando Benavides Manzo (`23460507@colima.tecnm.mx`) y Milagros Andrade (TecNM Campus Colima).
- **Versionado Semántico:** Cambios que rompan compatibilidad de columnas incrementan versión mayor (`v3.0.0 -> v4.0.0`).
- **Ciclo de actualización:** Regeneración determinística reproducible ejecutando:
  ```bash
  python -m src.pipeline_e3_optimizado && python -m src.publicar_dataset_e3
  ```
- **Reporte de incidencias:** Mediante *Issues* en el repositorio oficial `https://github.com/MilagrosAndrade/observatorio-gig` y paquete publicado bajo licencia abierta dual **CC BY-SA 4.0 / ODbL 1.0** (`data/publicado/LICENSE`).
