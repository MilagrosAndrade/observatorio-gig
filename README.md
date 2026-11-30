# Observatorio de Rentabilidad para Repartidores y Conductores (Gig Economy)
### Proyecto Integrador: TRUSTED DATA LAB — Plataforma Comercial **RutaOro Colima**
**Tecnológico Nacional de México — Instituto Tecnológico de Colima**

---

## 📌 Visión General
El **Observatorio de Rentabilidad Gig Economy (*RutaOro Colima*)** es una plataforma integral de inteligencia de datos para conductores y repartidores de plataformas digitales (**Uber, DiDi, Mercado Libre Extra**) en la zona metropolitana de **Colima y Villa de Álvarez**.

Integra:
- **Ingeniería de Datos (Mtro. Román):** Arquitectura Medallion optimizada (*Single-Pass* vectorizado, `cKDTree` UTM Zona 13N, compresión ZSTD, Puerta de Calidad Pandera con Cuarentena, Linaje criptográfico SHA-256, Benchmark 2.48x–5.29x, Dataset abierto CC BY-SA 4.0 / ODbL y Datasheet).
- **Análisis Estadístico (Mtro. Joel):** Pronósticos de series de tiempo (`Holt-Winters` vs ARIMA, Dickey-Fuller, Ljung-Box y estabilidad Levene), Experimento Factorial completo $2^3$ + ANOVA de 2 vías con interacción + Puerta Estadística 3 (`HC3`, `log(y)`, `Kruskal-Wallis`) + Matriz Fraccionada $2^{4-1}$, y Análisis Multivariado (`Mardia`, `Henze-Zirkler`, `Mahalanobis`, `PCA 84.32%` y `MANOVA` Wilks/Pillai/HL/Roy).
- **Calidad en SI (Mtra. Isis):** Plan SQA IEEE 730, SRS IEEE 830 (16 requisitos), evaluación programática ISO/IEC 25010 (`98.8/100`) e ISO/IEC 25012 (`99.8/100` en 15 dimensiones), bitácoras y retrospectiva PSP E0–E4 (`34` sesiones / `54.42 h`, `0.71 -> 0.28` def/h en E3, `Yield 0 -> 100%`), **75.12%** de cobertura AST verificada de pruebas automatizadas (`33/33` Pytest), `0` secretos (`gitleaks`/`pip-audit`) y **Sello TDL 6/6 certificado**.
- **Plataforma Web Comercial (`tablero/`) y Entregables E4:** Aplicación SaaS **RutaOro Colima PRO** con **FastAPI + SQLite + Auth PBKDF2/JWT**, creación de cuentas de usuarios nuevos, mapa OSM con **516 lugares reales + radar y ruta A→B UTM-13N**, simulador fiscal SAT 24/7 + optimizador de meta, **Modo Pitch Interactivo (7:00 + Q&A 5:00)**, **Plan B Offline**, certificado Sello TDL, [Reporte Técnico Final (PDF)](docs/reporte-final.pdf), [Reporte al Cliente 2p (PDF)](docs/E4/reporte_inteligencia.pdf) y [Presentación Demo Day (PPTX)](docs/E4/presentacion_demo_day.pptx).

---

## 🌐 Levantar la Plataforma Web Comercial (Modo Local / Demo Day)

### Opción Rápida en Windows
Haz doble clic en **`INICIAR_PLATAFORMA.bat`** (inicia el servidor y abre el navegador automáticamente).

### Opción por Terminal
```bash
pip install -r requirements.txt
python -m uvicorn tablero.app:app --host 127.0.0.1 --port 8050
```
Abrir en el navegador: **`http://127.0.0.1:8050`**

#### Cuentas Demo Incluidas (también puedes registrar cuentas nuevas en vivo):
- **Repartidor Pro:** `repartidor@colima.gig.mx` / `Colima2026!`
- **Docente / Auditor TDL:** `docente@colima.tecnm.mx` / `TrustedLab2026!`
- **Administrador:** `admin@rutaoro.mx` / `AdminRutaOro2026!`

---

## 🏛️ Estructura del Repositorio

```
observatorio-gig/
├── tablero/                 # Plataforma SaaS FastAPI + SQLite Auth + Mapa OSM + Simulador
│   ├── app.py               # API REST completa, simulador, radar cKDTree y linaje SHA-256
│   ├── auth_db.py           # Gestión de usuarios SQLite, PBKDF2-HMAC-SHA256 y JWT
│   └── static/              # Frontend SPA HTML/CSS/JS + Leaflet + Chart.js locales (offline-ready)
├── data/
│   ├── bronze/              # Crudo inmutable (Open-Meteo 7d, Gig CSV, 516 POIs OSM reales)
│   ├── plata/               # Limpios, integrados, georreferenciados y con linaje (Parquet ZSTD)
│   ├── oro/                 # Certificados, series horarias, pronósticos y PCA
│   ├── publicado/           # Paquete público CC BY-SA 4.0 / ODbL + datapackage.json + SHA256SUMS
│   └── cuarentena/          # 60 registros rechazados por Pandera con motivo documentado
├── docs/                    # E0–E4 (fichas, reporte-final.pdf, reporte_inteligencia.pdf, PPTX, relatorías)
├── extractores/             # Extractores éticos con robots.txt, OpenStreetMap Overpass y Open-Meteo
├── laboratorio/             # Notebooks ejecutados con tablas/gráficas (E1 Pronóstico, E2 2^k, E3 PCA/MANOVA)
├── tests/                   # Suite integral automatizada (33 pruebas Pytest · Cobertura AST 75.12%)
├── calidad/                 # Bitácoras PSP, captura activa, métricas ISO/Benchmark/Multivariado/Cobertura
├── src/                     # Pipelines ETL, benchmark, evaluadores estadísticos/ISO, generadores PDF/PPTX y TDL
└── .github/workflows/       # Captura programada (cron 6h) e Integración Continua (CI/CD DevSecOps)
```

---

## 🚀 Comandos de Reproducibilidad Completa

```bash
# 1. Ejecutar Pipeline Optimizado E3 y Publicación Abierta
python -m src.pipeline_e3_optimizado
python -m src.publicar_dataset_e3

# 2. Captura en vivo OpenStreetMap y Clima Open-Meteo 7 días
python -m extractores.osm_colima_live

# 3. Análisis Estadístico Completo (Mtro. Joel: E1, E2 Factorial y E3 Multivariado)
python -m src.modelos_pronostico_e1
python -m src.experimento_factorial_e2
python -m src.analisis_multivariado_e3

# 4. Calidad SQA (Mtra. Isis: ISO 25010/25012, Linaje SHA-256, PSP y Cobertura)
python -m src.evaluacion_iso_e2
python -m src.verificar_linaje --audit
python -m src.auditoria_sello_tdl_e3
python -m src.medir_cobertura_stdlib

# 5. Ejecutar todas las pruebas automatizadas
python -m pytest tests/ -v
```
