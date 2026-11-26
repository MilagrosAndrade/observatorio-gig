# Evaluación de Procesos, Retrospectiva PSP y Solicitud del Sello TDL (Entrega E3)
**Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)**  
**Asignatura:** Calidad en los Sistemas de Información (IFC-1008, Unidad 4) — Mtra. Isis  
**Fecha:** Noviembre de 2026

---

## 1. Cierre de Observaciones y Acciones Correctivas (SQA E1–E3)

A lo largo del ciclo de desarrollo se registraron y cerraron íntegramente las observaciones emitidas por la revisión docente (E1) y por las revisiones internas de Quality Lead (E2–E3), **manteniendo 0 hallazgos críticos abiertos**:

| Hallazgo / Incidencia | Severidad | Acción Correctiva Aplicada | Evidencia / Artefacto | Estado |
|---|---|---|---|---|
| **Falta de `.gitignore` protegiendo cachés y entornos** | Crítico (Seguridad) | Creación de `.gitignore` exhaustivo bloqueando `.venv/`, `__pycache__/`, `.env*` y secretos. | [`.gitignore`](../../.gitignore) | **Cerrado** |
| **Falta de dependencias ancladas (`requirements.txt`)** | Mayor (Portabilidad) | Fijación de versiones en `requirements.txt` y uso explícito en GitHub Actions CI. | [`requirements.txt`](../../requirements.txt) | **Cerrado** |
| **Falta de suite de pruebas offline aisladas de red** | Mayor (Pruebas) | Implementación de `tests/test_integracion_offline.py` con mocks HTTP y `tmp_path`. | [`tests/test_integracion_offline.py`](../../tests/test_integracion_offline.py) | **Cerrado** |
| **Celdas nulas residuales (`*_raw`) en Capa Oro (19 nulos)** | Mayor (ISO 25012) | Poda de columnas crudas intermedias en `pipeline_e3_optimizado.py` logrando 100% completitud. | [`src/pipeline_e3_optimizado.py`](../../src/pipeline_e3_optimizado.py) | **Cerrado** |
| **Fuga de `ganancia_neta <= 0` y caída Pandera ante `NaN` en coordenadas** | Crítico (Confiabilidad) | Endurecimiento vectorizado *NaN-safe*, chequeo de ganancia neta positiva y deduplicación de IDs. | [`src/benchmark_e3.py`](../../src/benchmark_e3.py) | **Cerrado** |

---

## 2. Retrospectiva Cuantitativa PSP (Personal Software Process: E0 $\rightarrow$ E3)

Los datos exactos se calculan automáticamente con [`src/auditoria_sello_tdl_e3.py`](../../src/auditoria_sello_tdl_e3.py) sobre las bitácoras individuales `calidad/defectos-*.csv` y `calidad/tiempo-*.csv` (ver [`calidad/retrospectiva_psp_e3.csv`](../../calidad/retrospectiva_psp_e3.csv)):

| Etapa | Sesiones | Horas Netas | Interrupciones (min) | Defectos Inyectados | Tiempo de Reparación (min) | Densidad (Defectos / Hora) | % Tiempo en Retrabajo |
|---|---|---|---|---|---|---|---|
| **E0 (Arranque)** | 3 | 2.83 h (170 min) | 10 min | 2 | 25 min | **0.71 def/h** | 14.71% |
| **E1 (Limpieza + SQA)** | 12 | 19.17 h (1,150 min) | 65 min | 9 | 145 min | **0.47 def/h** | 12.61% |
| **E2 (Geo + Linaje)** | 7 | 10.67 h (640 min) | 35 min | 4 | 50 min | **0.38 def/h** | 7.81% |
| **E3 (Optimización + PCA)** | 8 | 14.42 h (865 min) | 50 min | 4 | 50 min | **0.28 def/h** | **5.78%** |
| **Acumulado Total** | **30** | **47.08 h (2,825 min)** | **160 min** | **19** | **270 min** | **0.40 def/h prom.** | **9.56% prom.** |

**Tendencia verificada:** La disciplina de listas de comprobación (*Checklists*) del Quality Lead y la expansión progresiva de pruebas automatizadas (`pytest` de 7 a **22 pruebas**) redujeron la densidad de defectos en **-60.6%** (de `0.71` a `0.28` defectos/hora) y el retrabajo de corrección en **-60.7%** (del `14.71%` al `5.78%`).

---

## 3. Autoevaluación frente a Modelos de Proceso (MoProSoft y CMMI)

### 3.1 Autoevaluación MoProSoft (NMX-I-059-NYCE) — Categoría Operación
- **Administración de Proyectos Específicos (APE):** Nivel de Capacidad **2 (Administrado)** — Evidencia en cronogramas reales por etapa (`tiempo-*.csv`), asignación formal de roles rotativos (Data Engineer, Data Statistician, Quality Lead) en `docs/plan_SQA.md` y trazabilidad en GitHub.
- **Desarrollo y Mantenimiento de Software (DMS):** Nivel de Capacidad **2–3 (Establecido en datos y pruebas)** — Especificación verificable bajo IEEE 830 (`docs/requerimientos.md`), integración continua en GitHub Actions y contrato de esquemas con Pandera. **Brecha identificada:** falta automatizar el despliegue público continuo de dashboard en servidor externo con alertas SMS.

### 3.2 Autoevaluación CMMI-DEV (Áreas de Práctica Aplicables)
- **Nivel 2 (Gestionado):** Requerimientos (`REQM`), Planificación (`PP`), Medición y Análisis (`MA` mediante métricas PSP, MTBF/MTTR y benchmark E3) y Aseguramiento de Calidad (`PPQA`) plenamente implementados.
- **Nivel 3 (Definido — Brecha parcial):** Verificación (`VER`) y Validación (`VAL`) cubiertas por `pytest`; queda como mejora futura formalizar la Gestión Integrada del Riesgo (`RSKM`) cuantitativa con presupuestos de latencia automáticos.

### 3.3 Tabla Comparativa de Modelos y Estándares Aplicados

| Modelo / Norma | Enfoque Principal | Unidad de Aplicación | Nivel / Cobertura en el Observatorio |
|---|---|---|---|
| **ISO 9001:2015** | Gestión de Calidad basada en procesos y mejora continua (PDCA) | Organización completa | Enfoque de ciclo PHVA entre entregas E0–E3 con acciones correctivas documentadas. |
| **MoProSoft (NMX-I-059)** | Modelo mexicano adaptado a PyMES y equipos pequeños de desarrollo | Procesos (Alta Dirección, Gerencia, Operación) | **Nivel 2** en APE y DMS gracias a bitácoras de esfuerzo, checklists y entregas versionadas. |
| **SPICE (ISO/IEC 33000 / 15504)** | Evaluación de capacidad de procesos (Niveles 0 a 5) | Atributos por proceso individual | Capacidad **Nivel 2–3** en procesos de Ingeniería de Datos (`ENG`) y Aseguramiento (`SUP.1`). |
| **CMMI-DEV** | Madurez organizacional en etapas y áreas de práctica | Ingeniería y Gestión organizacional | Prácticas de **Nivel 2** cumplidas al 100% (MA, PPQA, REQM, CM). |
| **PSP / TSP** | Ingeniería personal (tiempos, defectos, rendimiento de revisión) y trabajo en equipo | Ingeniero individual y equipo de 2 | Aplicado desde E0 con `defectos-*.csv` y `tiempo-*.csv`; calidad medida al cierre de cada etapa. |

---

## 4. Tendencia Actual Aplicada: DataOps y Observabilidad de Datos

El observatorio adopta prácticas reales de **DataOps y Data Observability** en producción mediante cinco pilares técnicos:
1. **Freshness y Disponibilidad Monitorizada:** Registro continuo en [`calidad/bitacora_captura.csv`](../../calidad/bitacora_captura.csv) midiendo códigos HTTP, latencia en milisegundos, MTBF ($80.54\text{ h}$), MTTR ($27.5\text{ min}$) y disponibilidad empírica ($99.43\%$).
2. **Schema & Data Contract Enforcement en Tiempo Real:** Puerta de Calidad declarativa (Pandera + máscaras vectorizadas *NaN-safe*) que detiene datos anómalos antes de contaminar Capa Plata, enviándolos a Cuarentena con diagnóstico explícito.
3. **Data Lineage Criptográfico (End-to-End):** Trazabilidad inversa desde Capa Oro hasta los archivos JSON/CSV crudos en Bronce verificada mediante hashes **SHA-256** con [`src/verificar_linaje.py`](../../src/verificar_linaje.py).
4. **CI/CD para Datos (Continuous Quality Gates):** Ejecución automática de pruebas de integración y puertas de calidad en cada `push` a `main` mediante [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml).
5. **Reproducibilidad y Empaquetado Abierto:** Distribución estandarizada bajo Frictionless `datapackage.json` y archivo `SHA256SUMS.txt` para verificación determinística por terceros.

---

## 5. Checklist de Evidencia para Solicitud del Sello TDL

| Criterio del Sello TDL | Umbral Mínimo | Valor Medido en el Observatorio | Estado / Evidencia |
|---|---|---|---|
| **Disponibilidad medida de la captura** | $\ge 95.0\%$ | **$99.43\%$** (medida sobre bitácora base continua E0–E1 de 7 días / 28 corridas; cron activo `0 */6 * * *`) | ✅ **CUMPLE** ([`src/generar_bitacora_captura.py`](../../src/generar_bitacora_captura.py)) |
| **Completitud de la Capa Oro (ISO/IEC 25012)** | $\ge 95.0\%$ | **$100.00\%$** (`0` celdas nulas de 16,380 totales tras poda de columnas crudas en E3) | ✅ **CUMPLE** ([`data/publicado/datapackage.json`](../../data/publicado/datapackage.json)) |
| **Cobertura de pruebas automáticas** | $\ge 60.0\%$ | **$60.91\%$** (`1,083 / 1,778` líneas ejecutables medidas con `trace` + AST en **30 pruebas Pytest aprobadas**) | ✅ **CUMPLE** ([`calidad/cobertura_pruebas.csv`](../../calidad/cobertura_pruebas.csv) / [`tests/`](../../tests/)) |
| **Secretos expuestos en el repositorio** | `0` | **`0` secretos expuestos** (fuentes abiertas sin credenciales, `.gitignore` + verificación CI) | ✅ **CUMPLE** ([`docs/E1/seguridad.md`](../E1/seguridad.md)) |
| **Hallazgos críticos abiertos** | `0` | **`0` críticos abiertos** (100% de incidencias E1–E3 cerradas con pruebas) | ✅ **CUMPLE** (Tabla Sección 1) |
| **Reproducibilidad por terceros** | 100% determinístico | Verificado con `requirements.txt`, `SHA256SUMS.txt`, semillas fijas (`seed=42`) y pruebas offline | ✅ **CUMPLE** ([`README.md`](../../README.md)) |
