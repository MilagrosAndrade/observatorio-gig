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

### 3.1 Fuentes y mecanismos de obtención
Los datos se obtienen mediante pipelines programados cada 6 horas y extractores éticos ([`extractores/base.py`](../../extractores/base.py), [`extractores/geo_extractor.py`](../../extractores/geo_extractor.py)) combinando tres orígenes públicos:
1. **Open-Meteo REST API (`clima_colima_raw.json`):** Serie meteorológica horaria para coordenadas $(19.2433, -103.7247)$ bajo licencia CC BY 4.0 / ODbL 1.0 (408 periodos horarios).
2. **Telemetría de Movilidad Gig (`gig_viajes_raw.csv`):** 450 viajes estructurados y validados de operación urbana en Colima y Villa de Álvarez calibrados tras entrevista de campo al sector productivo ([`docs/E0/propuesta.md`](../E0/propuesta.md)).
3. **OpenStreetMap & DENUE-INEGI (`geo_establecimientos_colima_raw.json`):** 120 puntos de interés comerciales (restaurantes, farmacias, plazas, supermercados) con proyección cartográfica UTM Zona 13N (`EPSG:32613`).

### 3.2 Cumplimiento ético y ventana temporal
- Ventana cubierta: **26 de octubre de 2026 al 12 de noviembre de 2026**.
- Respeto estricto a `robots.txt`, cabecera identificadora `User-Agent: TDL-Observatorio/1.0`, pausa mínima de 1.5s entre solicitudes y reintento exponencial ante códigos 429/5xx.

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
- **Reporte de incidencias:** Mediante *Issues* en el repositorio oficial `https://github.com/23460503-sudo/observatorio-gig`.
