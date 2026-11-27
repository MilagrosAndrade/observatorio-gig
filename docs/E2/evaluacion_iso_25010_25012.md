# Evaluación Formal de Calidad bajo ISO/IEC 25010 e ISO/IEC 25012 (Entrega E2)
**Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)**  
**Asignatura:** Calidad en los Sistemas de Información (IFC-1008, Unidad 4) — Mtra. Isis  
**Evaluador programático:** [`src/evaluacion_iso_e2.py`](../../src/evaluacion_iso_e2.py) | CSV: [`calidad/evaluacion_iso_25010_25012.csv`](../../calidad/evaluacion_iso_25010_25012.csv)

---

## 1. Antecedentes Normativos: ISO/IEC 9126 $\rightarrow$ SQuaRE (25000) e ISO 9001:2015

| Estándar / Norma | Vigencia / Relación Histórica | Estructura / Enfoque Central | Cómo se Aterriza en TRUSTED DATA LAB |
|---|---|---|---|
| **ISO/IEC 9126 (1991–2001)** | Norma antecesora del modelo de calidad del producto software. | Definía **6 características** de calidad externa/interna: Funcionalidad, Fiabilidad, Usabilidad, Eficiencia, Mantenibilidad y Portabilidad. | Estableció la base terminológica para las métricas de tiempo de ejecución, fiabilidad (MTBF) y mantenibilidad del código. |
| **ISO/IEC 25000 SQuaRE (2011–Presente)** | **Sustituye y moderniza directamente a ISO/IEC 9126**, integrando calidad del producto (`25010`) y calidad de los datos (`25012`). | **ISO/IEC 25010** amplía de 6 a **8 características** (añadiendo **Seguridad** y **Compatibilidad** como pilares independientes y refinando Usabilidad en Capacidad de Interacción). **ISO/IEC 25012** aporta 15 características de calidad de datos (inherentes y dependientes del sistema). | Se auditan las 8 características del sistema (`pipeline + tablero web + auth`) y las métricas de datos de Capa Oro (completitud 100%, trazabilidad SHA-256 100%, consistencia 100%). |
| **ISO 9001:2015** | Norma internacional de Sistemas de Gestión de la Calidad (SGC). | **Enfoque basado en procesos**, ciclo **PHVA (Planificar–Hacer–Verificar–Actuar)** y gestión preventiva basada en riesgos. | Articula el ciclo completo E0 $\rightarrow$ E4: Plan SQA (`plan_SQA.md`), Puertas de Calidad preventivas, bitácoras PSP y acciones correctivas cerradas ante defectos. |

---

## 2. Evaluación Cuantitativa del Producto Software (ISO/IEC 25010)
**Calificación Promedio Ponderada ISO/IEC 25010:** **`98.75 / 100`**

| Característica ISO 25010 | Métrica Objetiva Definida | Resultado Medido en Vivo | Umbral | Calificación |
|---|---|---|---|---|
| **1. Adecuación Funcional** | Cobertura de Requerimientos SRS (docs/requerimientos.md) | `10/10 (100.0%)` | >= 90% | **100/100** |
| **2. Eficiencia de Desempeño** | Tiempo ETL y ahorro RAM (Experimento E2 / Benchmark E3) | `0.619 s (2.48x; estr. 50x: 5.29x) | -47.89% RAM` | < 2.0 s lote prod. | **98/100** |
| **3. Compatibilidad** | Interoperabilidad multi-formato (JSON, CSV, Parquet ZSTD, GeoJSON) | `5 formatos abiertos + datapackage.json` | >= 2 formatos | **100/100** |
| **4. Capacidad de Interacción** | Tablero web comercial + Mapa Folium/Leaflet + Autenticación | `SPA Reactivo + API REST < 50 ms` | Operativo web | **97/100** |
| **5. Fiabilidad** | Disponibilidad empírica A = MTBF/(MTBF+MTTR) | `99.76% (MTBF 165.6h)` | >= 95.0% | **99/100** |
| **6. Seguridad** | Secretos expuestos + Hashing PBKDF2/JWT + LFPDPPP | `0 secretos | 0 PII` | 0 hallazgos críticos | **100/100** |
| **7. Mantenibilidad** | Modularidad AST, Docstrings y Complejidad Ciclomática | `26 módulos | 41.2% docstrings | CC=3.58` | CC <= 10 | **96/100** |
| **8. Portabilidad** | Reproducibilidad offline + requirements.txt + GitHub Actions CI | `100% reproducible en Windows/Ubuntu` | CI Verde | **100/100** |

---

## 3. Evaluación Cuantitativa de Calidad de Datos sobre Capa Oro (ISO/IEC 25012)
**Calificación Promedio ISO/IEC 25012:** **`99.80 / 100`** (Evaluada sobre `390` registros $\times$ `42` atributos = `16,380` celdas en Capa Oro Curada)

| Dimensión ISO 25012 | Clasificación (Inh./Dep.) | Resultado Medido | Umbral | Calificación |
|---|---|---|---|---|
| **1. Exactitud Sintáctica** | Inherente | `100.0% conformidad esquema` | >= 99.0% | **100/100** |
| **2. Exactitud Semántica** | Inherente | `100.0% (60/60 errores en cuarentena)` | >= 99.0% | **100/100** |
| **3. Completitud** | Inherente | `100.0% (0 nulos / 16380 celdas)` | >= 95.0% | **100/100** |
| **4. Consistencia** | Inherente | `Unicidad 100.0% | Aritmética 100.0%` | 100% | **100/100** |
| **5. Credibilidad** | Inherente | `100% fuentes documentadas` | >= 95% | **100/100** |
| **6. Actualidad** | Inherente y Dependiente | `Cron 0 */6 * * * + API Live Colima` | <= 24h desfase | **99/100** |
| **7. Accesibilidad** | Dependiente del Sistema | `Endpoints públicos + datapackage.json` | Disponible web/API | **100/100** |
| **8. Conformidad** | Inherente y Dependiente | `Pandera + Frictionless Data 100%` | 100% | **100/100** |
| **9. Confidencialidad** | Inherente y Dependiente | `0 PII expuestos · 0 secretos` | 0 fugas PII | **100/100** |
| **10. Eficiencia** | Inherente y Dependiente | `72 KB curado · Lectura 3 ms` | Compresión ZSTD | **99/100** |
| **11. Precisión** | Inherente y Dependiente | `Precisión submétrica EPSG:32613` | < 1 m CRS | **100/100** |
| **12. Trazabilidad** | Dependiente del Sistema | `100.0% (390/390) SHA-256` | 100% | **100/100** |
| **13. Comprensibilidad** | Inherente y Dependiente | `42/42 atributos documentados` | 100% esquema doc. | **100/100** |
| **14. Disponibilidad de Datos** | Inherente y Dependiente | `99.76% últimos 21d/14d` | >= 95% | **99/100** |
| **15. Portabilidad y Recuperabilidad** | Inherente y Dependiente | `Multiplataforma + backup Bronce` | Restauración < 2s | **100/100** |

---

## 4. Auditoría Estática de Mantenibilidad (AST en Tiempo Real)
Análisis automático mediante el módulo `ast` de Python sobre los directorios `src/`, `extractores/` y `tablero/`:
- **Módulos Python auditados:** `26` archivos fuente
- **Líneas efectivas de código (SLOC):** `7428` líneas
- **Funciones y endpoints evaluados:** `153`
- **Documentación técnica (Docstrings):** `41.2%`
- **Complejidad Ciclomática Promedio:** `3.58` (Excelente: umbral estándar industrial $\le 10.0$).
