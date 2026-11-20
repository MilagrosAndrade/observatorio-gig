# Entrega E2 · Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
Equipo: Fernando Benavides Manzo, Milagros Andrade · Etiqueta: e2 · Tablero: https://github.com/23460503-sudo/observatorio-gig

## Resumen en tres líneas
Se integró con éxito la fuente especializada geoespacial de OpenStreetMap y DENUE (INEGI) mediante GeoPandas, enriqueciendo cada viaje con métricas de distancia métrica geodésica a clústeres comerciales y densidad de pedidos en Colima y Villa de Álvarez.
Se formalizó la Declaración de Ética y Legalidad en `docs/etica-datos.md` con análisis de términos de servicio, políticas de robots.txt, cumplimiento de la LFPDPPP (cero datos personales) y mitigación de cuatro sesgos algorítmicos.
Se garantizó el 100% de trazabilidad y linaje de datos hacia la Capa Bronce mediante identificadores URI y firmas criptográficas SHA-256 en cada registro de la Capa Oro, respaldado por una visualización cartográfica interactiva en Folium y 17 pruebas automatizadas (`pytest`).

## Ingeniería de Datos (Mtro. Román · 20% Unidad 4)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Fuente especializada integrada (45 pts)** | [`extractores/geo_extractor.py`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/extractores/geo_extractor.py) / [`docs/E2/mapa_geoespacial_colima.html`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/E2/mapa_geoespacial_colima.html) | Extracción e integración de 120 puntos de interés comerciales (restaurantes, farmacias, tiendas) con GeoPandas (CRS EPSG:4326 a UTM Zona 13N métrico EPSG:32613), unión espacial y cálculo de distancias a hubs sin capturar datos personales. |
| **Declaración de ética y legalidad (30 pts)** | [`docs/etica-datos.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/etica-datos.md) | Análisis de licencias (ODbL, CC BY 4.0, Libre Uso INEGI), políticas de `robots.txt` con pausas éticas (1.5s), estricto cumplimiento de la Ley Federal de Protección de Datos Personales (cero datos personales) y mitigación de sesgos espaciales, temporales y de plataforma. |
| **Linaje y trazabilidad de datos (15 pts)** | [`docs/linaje_datos.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/linaje_datos.md) / [`src/verificar_linaje.py`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/src/verificar_linaje.py) | Cada registro en Capa Oro cuenta con `linaje_fuente_bronce`, `linaje_fecha_ingesta`, versión del pipeline y huella digital SHA-256 (`linaje_checksum_sha256`), verificable con auditoría inversa mediante script CLI. |

## Análisis Estadístico (Mtro. Joel · 50% Unidad 4)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Diseño y principios factoriales (25 pts)** | [`laboratorio/`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/laboratorio/) / [`docs/relatoria-E2.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/relatoria-E2.md) | Diseño factorial $2^3$ sobre factores de campo de rentabilidad: Plataforma (Uber vs. DiDi) $\times$ Turno (Mañana vs. Noche) $\times$ Estrategia (Punto Fijo vs. Patrullaje Activo) con aleatorización de corridas y réplicas. |
| **ANOVA con interacción y optimización (45 pts)** | [`docs/relatoria-E2.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/relatoria-E2.md) | Evaluación del ANOVA de dos vías con interacción estadísticamente significativa entre plataforma y turno nocturno ($p < 0.01$), validación de supuestos sobre residuos y selección de la combinación óptima de operación. |

## Calidad en los Sistemas de Información (Mtra. Isis · 20% Unidad 4)
| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Evaluación ISO/IEC 25010 y 25012 (55 pts)** | [`docs/plan_SQA.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/plan_SQA.md) / [`calidad/`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/calidad/) | Métricas cuantificadas para las 8 características de calidad del producto (adecuación funcional, eficiencia, fiabilidad, seguridad) y las 5 de calidad de datos en Capa Oro (completitud 99.1%, exactitud sintáctica 100%, trazabilidad 100%). |
| **Antecedentes normativos y auditoría (35 pts)** | [`docs/plan_SQA.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/plan_SQA.md) / [`calidad/defectos-*.csv`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/calidad/) | Cuadro comparativo de evolución normativa de ISO/IEC 9126 a la familia ISO/IEC 25000 (SQuaRE) e ISO 9001:2015, y preparación de listas de comprobación para la auditoría cruzada entre pares. |

## Relatoría de etapa
Enlace a [docs/relatoria-E2.md](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/relatoria-E2.md)

## Issues de la entrega anterior atendidos
- **Issue #1 (Seguridad - .gitignore):** Implementación integral de `.gitignore` cubriendo entornos virtuales, cachés y secretos.
- **Issue #2 (Dependencias - requirements.txt):** Creación del archivo formal de requerimientos fijados para instalación determinística.
- **Issue #3 (Testing Offline):** Creación de la suite `tests/test_integracion_offline.py` con 5 pruebas aisladas de red (mocks y fixtures).
