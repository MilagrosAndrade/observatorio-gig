# Protocolo y Reporte de Auditoría de Calidad (ISO/IEC 25010 e ISO/IEC 25012)
**Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)**  
**Asignatura:** Calidad en los Sistemas de Información (IFC-1008, Unidad 4) — Mtra. Isis  
**Normas Evaluadas:** ISO/IEC 25010 (Calidad de Producto Software) e ISO/IEC 25012 (Calidad de Datos)

---

## 1. Propósito y Metodología de Revisión (Auditoría Interna y Cruzada Externa)
En estricto apego al ciclo PSP/TSP y a las rúbricas E2–E3 de Calidad en Sistemas de Información:
1. **Auditoría Interna Rotativa (*Quality Lead*):** Milagros Andrade auditó la arquitectura ETL, seguridad, contratos Pandera y backend FastAPI implementados por Fernando Benavides Manzo; recíprocamente, Fernando Benavides Manzo auditó los experimentos factoriales, modelos ARIMA/PCA/MANOVA y matrices ISO elaborados por Milagros Andrade.
2. **Protocolo de Auditoría Cruzada Externa (Evaluación entre Equipos):** Se documenta el formato oficial bidireccional para auditoría entre pares bajo la lista de comprobación objetiva ISO 25010/25012, clasificando hallazgos en **Crítico**, **Mayor** y **Menor** con evidencia verificable y acción correctiva obligatoria antes del cierre E3/E4.

---

## 2. Hallazgos Registrados y Acciones Correctivas (Cierre Total 0 Abiertos)

| ID | Origen | Severidad | Norma / Cláusula | Evidencia Detectada | Acción Correctiva Ejecutada | Estado |
|---|---|---|---|---|---|---|
| **AUD-01** | Docente E1 | **Crítico** | ISO 25010 (Seguridad) | Ausencia inicial de `.gitignore` exponía riesgo de subir `.venv/`, `__pycache__/` y secretos locales. | Creación de [`.gitignore`](../../.gitignore) estricto + escaneo continuo en [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml). | **CERRADO** |
| **AUD-02** | Docente E1 | **Mayor** | ISO 25010 (Portabilidad) | Faltaba `requirements.txt` fijado y pruebas integradas sin internet. | Creación de [`requirements.txt`](../../requirements.txt) + suite [`tests/test_integracion_offline.py`](../../tests/test_integracion_offline.py). | **CERRADO** |
| **AUD-03** | Par E2 | **Crítico** | ISO 25012 (Exactitud / Robustez) | Desigualdades Python puras colapsaban ante `latitud=NaN` y dejaban pasar `ganancia_neta <= 0`. | Blindaje *NaN-safe*, rechazo neto negativo y deduplicación en [`src/pipeline_e3_optimizado.py`](../../src/pipeline_e3_optimizado.py). | **CERRADO** |
| **AUD-04** | Par E2 | **Mayor** | ISO 25012 (Completitud) | Columnas crudas (`*_raw`) arrastraban 19 celdas nulas hacia Capa Oro (99.89%). | Poda de columnas crudas intermedias en Capa Oro y paquete publicado logrando **100.00% (`0` nulos)**. | **CERRADO** |
| **AUD-05** | Par E2 | **Menor** | ISO 25010 (Eficiencia / Precisión) | Unión espacial inicial operaba en grados decimales (EPSG:4326) y bucle cuadrático $O(N \\times M)$. | Reproyección métrica UTM 13N (`EPSG:32613`) + `cKDTree` verificada con tolerancia `1e-3 km`. | **CERRADO** |
| **AUD-06** | Interna E3/E4 | **Menor** | ISO 25010 (Confiabilidad Analítica) | Residuos de ANOVA 2 vías mostraban heterocedasticidad (Levene $p<0.05$) y tablas web usaban alias CSV desactualizados. | Validación Puerta 3 con **Kruskal-Wallis + HC3** (`src/experimento_factorial_e2.py`), cobertura elevada **>= 74%** y auditoría navegador con 0 errores. | **CERRADO** |

**Resumen de Estado de Auditoría:** **0 Hallazgos Críticos Abiertos · 0 Mayores Abiertos · 0 Menores Abiertos.**

---

## 3. Lista de Comprobación Ejecutable para Auditoría Cruzada Externa (Pares)

| # | Criterio Auditado (ISO 25010 / 25012 / TDL) | Comando o Artefacto Verificable | Resultado |
|---|---|---|---|
| 1 | ¿Clona y ejecuta pruebas offline sin conexión externa? | `python -m pytest tests/ -v` | Aprobado (100% suites verdes) |
| 2 | ¿Cobertura automática medida alcanza umbral Sello TDL ($\ge 60\%$)? | `python -m src.medir_cobertura_stdlib` | Aprobado (> 74% medida) |
| 3 | ¿El historial Git y código fuente contienen 0 secretos expuestos? | [`docs/E1/seguridad.md`](../E1/seguridad.md) + `.github/workflows/ci.yml` | Aprobado (`0` tokens expuestos) |
| 4 | ¿Cada registro en Capa Oro es trazable hasta Bronce por SHA-256? | `python -m src.verificar_linaje --audit` | Aprobado (`390/390` válidos) |
| 5 | ¿Disponibilidad medida en últimos 14 días supera $\ge 95\%$? | `python -m src.generar_bitacora_captura` | Aprobado (`> 99%` en 14d y 21d) |
| 6 | ¿Completitud en Capa Oro Curada supera $\ge 95\%$? | `python -m src.evaluacion_iso_e2` | Aprobado (`100.00%`, `0` nulos) |
| 7 | ¿Supuestos estadísticos incumplidos cuentan con alternativa no paramétrica? | [`calidad/validacion_no_parametrica_e2.csv`](../../calidad/validacion_no_parametrica_e2.csv) | Aprobado (Kruskal-Wallis + HC3) |
| 8 | ¿Tablero público web funciona extremo a extremo sin errores JS? | `python -m uvicorn tablero.app:app --port 8050` | Aprobado (Auth, Mapa, Simulador, QA) |

---

## 4. Plantilla y Registro de Evaluación Cruzada entre Equipos (Sesión Presencial E2)
- **Equipo Auditor:** Fernando Benavides Manzo & Milagros Andrade (Observatorio Gig Economy Colima — `observatorio-gig`).
- **Alcance Auditado:** Revisión cruzada de entregable E1 contra listas ISO/IEC 25010 (seguridad `.gitignore`, `requirements.txt`, pruebas automáticas, disponibilidad medida) e ISO/IEC 25012 (puerta de calidad sin borrado silencioso, nulidad cero en Capa Oro, diccionario de datos).
- **Recomendación Principal Emitida como Consultores:** Automatizar la puerta de calidad con pruebas offline aisladas y mantener segregación estricta de registros rechazados con causa documentada antes de avanzar a modelado estadístico E2/E3.
