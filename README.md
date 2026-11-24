# Observatorio de Rentabilidad para Repartidores y Conductores (Gig Economy)
### Proyecto Integrador: TRUSTED DATA LAB
**Tecnológico Nacional de México — Instituto Tecnológico de Colima**

---

## 📌 Visión General
El **Observatorio de Rentabilidad Gig Economy** analiza en qué horarios, zonas geográficas y condiciones meteorológicas se maximiza la ganancia neta por hora de los conductores y repartidores de plataformas digitales (**Uber, DiDi, Mercado Libre Extra**) en la zona conurbada de **Colima y Villa de Álvarez**.

El sistema integra datos meteorológicos en tiempo real de Open-Meteo, telemetría de movilidad urbana y puntos de interés comercial georreferenciados (OpenStreetMap / DENUE-INEGI), aplicando una **arquitectura Medallion optimizada por capas**, **puertas de calidad vectorizadas con Pandera**, **linaje criptográfico SHA-256**, **modelos estadísticos de pronóstico y análisis multivariado (PCA + MANOVA)** y aseguramiento continuo de software bajo estándares **IEEE 730**, **MoProSoft** y **PSP**.

---

## 👥 Integrantes del Equipo
- **Fernando Benavides Manzo** (Data Engineer / Quality Lead)
- **Milagros Andrade** (Data Statistician / Quality Lead)

### Asignaturas Integradas
1. **Ingeniería de Datos (CMD-2602, Unidades 3 y 4)** — Mtro. Román
2. **Análisis Estadístico para Ciencia de Datos (Unidades 3, 4 y 5)** — Mtro. Joel
3. **Calidad en los Sistemas de Información (IFC-1008, Unidades 3 y 4)** — Mtra. Isis

---

## 🏛️ Estructura del Repositorio

```
observatorio-gig/
├── data/
│   ├── bronze/          # Datos crudos inmutables (Clima Open-Meteo + Gig CSV + Geo POIs JSON)
│   ├── plata/           # Datos limpios, integrados, georreferenciados y con linaje (Parquet ZSTD)
│   ├── oro/             # Datos certificados analíticos, series horarias, pronósticos y PCA
│   ├── publicado/       # Paquete curado público con licencia CC BY-SA 4.0 / ODbL, datapackage.json y SHA256SUMS
│   └── cuarentena/      # Registros rechazados por la Puerta de Calidad con motivo documentado
├── docs/
│   ├── E0/              # Entrega E0: Ficha técnica y Propuesta metodológica
│   ├── E1/              # Entrega E1: Notebooks de limpieza, pronóstico y auditoría de seguridad
│   ├── E2/              # Entrega E2: Ficha técnica y mapa interactivo Folium de Colima
│   ├── E3/              # Entrega E3: Datasheet, reporte de benchmark, gráficas PCA/benchmark y calidad SQA
│   ├── etica-datos.md   # Declaración de Ética y Legalidad (robots.txt, ToS, ODbL, privacidad LFPDPPP)
│   ├── linaje_datos.md  # Arquitectura y trazabilidad criptográfica SHA-256 Capa Oro -> Bronce
│   ├── requerimientos.md# Matriz de requerimientos verificables del observatorio (SRS)
│   ├── plan_SQA.md      # Plan de Aseguramiento de Calidad bajo norma IEEE 730
│   └── relatoria-E3.md  # Relatorías oficiales de etapa (E1, E2 y E3) con estándares PSP
├── extractores/         # Extractores éticos con robots.txt, rate-limit y POIs geoespaciales
├── laboratorio/         # Notebooks reproducibles de series de tiempo (E1) y análisis multivariado (E3)
├── tests/               # Suites de pruebas automatizadas offline (Pytest - 22 pruebas)
├── calidad/             # Bitácoras PSP, captura activa, métricas estadísticas, benchmark E3 y retrospectiva
├── src/                 # Pipelines ETL v1-v3, benchmark, auditoría de linaje, publicador y modelos
└── .github/workflows/   # Captura programada (cron 6h) e Integración Continua (CI/CD)
```

---

## 🚀 Instrucciones de Ejecución y Reproducibilidad

### 1. Clonar el repositorio e instalar dependencias
```bash
git clone https://github.com/23460503-sudo/observatorio-gig.git
cd observatorio-gig
pip install -r requirements.txt
```

### 2. Ejecutar el Pipeline Optimizado E3 (Bronce -> Plata -> Oro -> Publicado)
```bash
python -m src.pipeline_e3_optimizado
python -m src.publicar_dataset_e3
```
- Ejecuta el flujo unificado *single-pass* vectorizado con indexación espacial `scipy.spatial.cKDTree` en UTM Zona 13N (`EPSG:32613`).
- Blinda la puerta de calidad Pandera ante valores `NaN`, duplicados y ganancia neta $\le 0$.
- Poda campos crudos residuales logrando **100.00% de completitud (`0` nulos)** y comprime Parquet con **ZSTD** reduciendo **47.89%** de RAM.
- Publica el paquete abierto en `data/publicado/` con `LICENSE` (**CC BY-SA 4.0 / ODbL 1.0**), `datapackage.json` y `SHA256SUMS.txt`.

### 3. Reproducir Benchmark Comparativo (Antes vs. Después - E3)
```bash
python -m src.benchmark_e3
```
- Mide empíricamente **2.48x** de aceleración en escala productiva (`1.53s -> 0.62s`), **5.29x** bajo estrés de 22,500 registros $\times$ 1,200 POIs (`59.03s -> 11.17s`), **-47.89% RAM** y **100% de reducción** en 6 clases de errores límite.

### 4. Ejecutar Modelos Estadísticos (Series de Tiempo E1 y Multivariado E3)
```bash
python -m src.modelos_pronostico_e1
python -m src.analisis_multivariado_e3
```
- Pronóstico ganador de series de tiempo (**Holt-Winters**, Ljung-Box $p = 0.9435$).
- Análisis multivariado (6 variables): prueba **Henze-Zirkler**, Q-Q de Mahalanobis, **PCA** (**84.32%** varianza explicada en 3 componentes) y **MANOVA** (`Wilks' Lambda = 0.3518`, `Pillai's Trace = 0.7219`, $p = 7.66 \times 10^{-57}$).

### 5. Auditoría de Linaje Criptográfico y Retrospectiva PSP
```bash
python -m src.verificar_linaje --audit
python -m src.generar_bitacora_captura
python -m src.auditoria_sello_tdl_e3
```
- Certifica **100%** (390/390) de trazabilidad inversa e integridad SHA-256 hasta la Capa Bronce.
- Calcula disponibilidad empírica ($A = 99.43\%$) y la evolución de defectos PSP E0–E3 (`0.71 -> 0.28` defectos/hora).

### 6. Ejecutar Suite Completa de Pruebas Automatizadas (22 Pruebas)
```bash
python -m pytest tests/ -v
```

---

## 🏷️ Entregables y Etiquetas Git
- **`e0`:** Arranque del observatorio, propuesta metodológica formal, primer extractor ético y bitácoras PSP.
- **`e1`:** Pipeline Medallion completo, Puerta de Calidad Pandera con cuarentena, modelos de series de tiempo evaluados, Plan SQA IEEE 730, integración continua (CI) y relatoría E1.
- **`e2`:** Integración de fuente geoespacial avanzada (GeoPandas + Folium), trazabilidad y linaje criptográfico SHA-256 (Oro -> Bronce), declaración de ética y legalidad y relatoría E2.
- **`e3`:** Optimización medida del pipeline (**2.48x–5.29x** velocidad, **-47.89%** RAM, **0** nulos), publicación de dataset curado con licencia abierta (**CC BY-SA 4.0 / ODbL**) y *Datasheet*, análisis multivariado (PCA + MANOVA), retrospectiva PSP y evidencia para el **Sello TDL**.
