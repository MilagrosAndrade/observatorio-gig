# Evaluación de Procesos, Retrospectiva PSP y Solicitud del Sello TDL (Entregas E3–E4)
**Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)**  
**Asignatura:** Calidad en los Sistemas de Información (IFC-1008, Unidad 4) — Mtra. Isis  
**Fecha:** Noviembre de 2026

---

## 1. Cierre de Observaciones y Acciones Correctivas (SQA E1–E4)

| Hallazgo / Incidencia | Severidad | Acción Correctiva Aplicada | Evidencia / Artefacto | Estado |
|---|---|---|---|---|
| **AUD-01 · Ausencia de `.gitignore` protegiendo cachés y secretos** | Crítico (Seguridad) | `.gitignore` bloqueando `.venv/`, `__pycache__/`, `.jwt_secret`, `observatorio.db` y `.env*`. | [`.gitignore`](../../.gitignore) | **Cerrado** |
| **AUD-02 · Falta de dependencias fijadas (`requirements.txt`)** | Mayor (Portabilidad) | Fijación en `requirements.txt` y verificación en GitHub Actions CI + linter `ruff`. | [`requirements.txt`](../../requirements.txt) | **Cerrado** |
| **AUD-03 · Puerta Pandera sin tolerancia a `NaN` en coordenadas y fuga `ganancia_neta<=0`** | Crítico (Confiabilidad) | Máscaras vectorizadas *NaN-safe*, rechazo explícito de neta <= 0 y deduplicación. | [`src/pipeline_e3_optimizado.py`](../../src/pipeline_e3_optimizado.py) | **Cerrado** |
| **AUD-04 · 19 celdas nulas residuales (`*_raw`) en Capa Oro** | Mayor (ISO 25012) | Poda de columnas crudas intermedias al promover a Capa Oro logrando **100.0% completitud**. | [`src/pipeline_e3_optimizado.py`](../../src/pipeline_e3_optimizado.py) | **Cerrado** |
| **AUD-05 · Distancia en grados EPSG:4326 y bucle cuadrático $O(N \times M)$** | Menor (Desempeño) | Reproyección métrica UTM Zona 13N (`EPSG:32613`) + `cKDTree` (`5.29x` más rápido). | [`src/benchmark_e3.py`](../../src/benchmark_e3.py) | **Cerrado** |
| **AUD-06 · Riesgo de regresión estadística / falta de alternativa no paramétrica** | Menor (Rigor) | Validación HC3 + Kruskal-Wallis documentada (Puerta Estadística 3) + cobertura 75.12%. | [`calidad/validacion_no_parametrica_e2.csv`](../../calidad/validacion_no_parametrica_e2.csv) | **Cerrado** |

---

## 2. Retrospectiva Cuantitativa PSP (Personal Software Process: E0 $\rightarrow$ E4)

Calculada programáticamente mediante [`src/auditoria_sello_tdl_e3.py`](../../src/auditoria_sello_tdl_e3.py) sobre [`calidad/defectos-*.csv`](../../calidad/defectos-fernando.csv) y [`calidad/tiempo-*.csv`](../../calidad/tiempo-fernando.csv):

| Etapa | Sesiones | Est. (h) | Real (h / Desv.) | Defectos | Rem. Revisión (Yield) | Densidad (Def/h) | % Retrabajo |
|---|---|---|---|---|---|---|---|
| **E0** | 3 | 2.33 h | 2.83 h (+21.4%) | 2 | 0 (0.0%) | **0.71 def/h** | 14.71% |
| **E1** | 12 | 18.58 h | 19.17 h (+3.1%) | 9 | 2 (22.2%) | **0.47 def/h** | 12.61% |
| **E2** | 7 | 10.42 h | 10.67 h (+2.4%) | 4 | 3 (75.0%) | **0.38 def/h** | 7.81% |
| **E3** | 8 | 14.25 h | 14.42 h (+1.2%) | 4 | 3 (75.0%) | **0.28 def/h** | 5.78% |
| **E4** | 4 | 7.25 h | 7.33 h (+1.1%) | 3 | 3 (100.0%) | **0.41 def/h** | 11.36% |
| **TOTAL E0–E4** | **34** | **52.83 h** | **54.42 h (+3.0%)** | **22** | **11 (50.0%)** | **0.40 def/h** | **9.80%** |

### Desglose Individual por Integrante (PSP Personal)
| Integrante | Sesiones | Est. / Real (Desv.) | Defectos | Yield Revisión | Densidad Promedio |
|---|---|---|---|---|---|
| **Fernando Benavides Manzo** | 17 | 26.33 h / 27.08 h (+2.8%) | 12 | 41.7% | 0.44 def/h |
| **Milagros Andrade** | 17 | 26.5 h / 27.33 h (+3.1%) | 10 | 60.0% | 0.37 def/h |

---

## 3. Autoevaluación frente a Modelos de Proceso (MoProSoft y CMMI)

- **MoProSoft (NMX-I-059-NYCE) — Operación (APE y DMS):** Nivel de Capacidad **2 (Administrado)** consolidado en bitácoras de tiempo, roles rotativos de Quality Lead, contrato Pandera y especificación IEEE 830 (`docs/requerimientos.md`). **Brecha:** falta implementar alertas push externas ante fallos prolongados del cron en la nube.
- **CMMI-DEV (Áreas Aplicables):** Nivel **2 (Gestionado)** cubierto en `REQM` (`requerimientos.md`), `PP` (cronogramas), `MA` (MTBF/MTTR, PSP, benchmark), `PPQA` (listas de auditoría cruzada) y `CM` (Git tags `e0`..`e4`). Nivel **3 (Parcial)** en `VER`/`VAL` con suites `pytest` automatizadas.

| Modelo / Norma | Enfoque Principal | Aplicación y Evidencia en el Observatorio | Nivel Alcanzado |
|---|---|---|---|
| **ISO 9001:2015** | Gestión de Calidad por procesos (PHVA) | Ciclo de mejora E0–E4 y acciones correctivas verificadas en auditoría | Aplicado |
| **MoProSoft (NMX-I-059)** | Modelo mexicano adaptado a equipos pequeños | Bitácoras individuales PSP, plan SQA IEEE 730 y control documental | **Nivel 2** |
| **SPICE (ISO/IEC 33000 / 15504)** | Capacidad por proceso individual | Procesos `ENG` (ETL Medallion) y `SUP.1` (Aseguramiento SQA) | **Nivel 2–3** |
| **CMMI-DEV** | Madurez organizacional y áreas de práctica | `REQM`, `PP`, `MA`, `PPQA`, `CM`, `VER` y `VAL` automatizados | **Nivel 2** |
| **PSP / TSP** | Disciplina personal y revisión entre pares | Logs `tiempo-*.csv` y `defectos-*.csv` + roles Data Eng / Stat / QL | **Activo E0–E4** |
| **ISO/IEC 42001** | Gobierno y transparencia de Sistemas de IA | Declaración generativa en relatorías, 0 alucinaciones y validación local | **Aplicado E4** |

---

## 4. Tendencia Actual Aplicada: DataOps, Observabilidad de Datos, DevSecOps y Gobierno de IA (ISO/IEC 42001) en RutaOro Colima

La operación moderna de productos analíticos exige ir más allá de "correr scripts locales"; exige tratar **datos + código + esquemas + asistencia IA** como un producto vivo observable de extremo a extremo. En el Observatorio Gig Economy Colima materializamos **DataOps, Observabilidad de Datos y Gobierno de IA (ISO/IEC 42001)** sobre seis pilares medibles en producción:

1. **Monitoreo Continuo de Frescura y Confiabilidad (SLA de Ingesta):** Toda ejecución automática del extractor cada 6 horas (`0 */6 * * *`) registra latencia en milisegundos, código HTTP y conteo de registros en [`calidad/bitacora_captura.csv`](../../calidad/bitacora_captura.csv). Durante el monitoreo de **21 días (84 corridas)** obtuvimos un MTBF de **165.59 horas**, MTTR de **24.3 minutos** y disponibilidad en los últimos 14 días de **99.91%** ($\ge 95\%$ exigido por SLA).
2. **Contratos de Datos y Aislamiento Determinístico (Data Contracts):** Antes de promover cualquier lote a Capa Plata, Pandera aplica reglas vectorizadas *NaN-safe* (tarifa en $[1.0, 5.0]$, coordenadas válidas de Colima/VdA, no duplicidad y ganancia positiva). El sistema **nunca borra anomalías en silencio**: los 60 registros rechazados pasan a Cuarentena (`rechazos_calidad.parquet`) con columna infractora y causa exacta.
3. **Linaje Criptográfico y Detección de Deriva (End-to-End Lineage):** Cada fila publicada en Capa Oro lleva URI de origen Bronce, timestamp de ingesta y firma **SHA-256** verificable en CLI (`verificar_linaje.py`) y en vivo desde la plataforma web (`GET /api/linaje/{id}`), evitando silenciosamente regresiones numéricas (como la deriva `float32` descubierta en el Defecto #9).
4. **DevSecOps y Calidad Continua de Código y Datos (CI/CD Gates):** Cada `push` dispara en [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml): escaneo de secretos, linter estático `ruff`, reconstrucción determinística del paquete abierto, verificación SHA-256 y la suite completa `pytest` (**75.12% de cobertura AST medida**).
5. **Distribución Abierta Auditada (Data-as-a-Product):** Publicación bajo estándar Frictionless (`datapackage.json`), manifiesto criptográfico `SHA256SUMS.txt` y *Datasheet for Datasets*, habilitando auditoría y reutilización reproducible por cualquier tercero sin intervención humana.
6. **Gobierno de IA y Mitigación de Sesgos (ISO/IEC 42001):** Todo uso de herramientas generativas se documenta transparentemente por etapa (relatorías E1–E4), los cálculos numéricos provienen exclusivamente de scripts determinísticos auditables y las variables espaciales/demográficas mitigan sesgos territoriales conforme a [`docs/etica-datos.md`](../etica-datos.md).

---

## 5. Checklist Certificado para el Sello TDL

| Criterio del Sello TDL | Umbral Mínimo | Valor Medido en Tiempo Real | Estado |
|---|---|---|---|
| **Disponibilidad medida (últimos 14 días)** | >= 95.0% | **99.91% (Global 21d: 99.76%)** | CUMPLE |
| **Completitud Capa Oro (ISO/IEC 25012)** | >= 95.0% | **100.0% (0 nulos / 16,380 celdas)** | CUMPLE |
| **Cobertura de pruebas automáticas** | >= 60.0% | **75.12% (1,667 / 2,219 líneas AST)** | CUMPLE |
| **Secretos expuestos en repositorio** | 0 | **0 secretos expuestos (histórico + CI)** | CUMPLE |
| **Hallazgos críticos de auditoría abiertos** | 0 | **0 abiertos (AUD-01..06 cerrados)** | CUMPLE |
| **Reproducibilidad determinística** | 100% | **100% (requirements.txt + SHA256SUMS + seed=42)** | CUMPLE |
