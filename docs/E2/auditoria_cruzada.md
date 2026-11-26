# Protocolo y Reporte de Auditoría de Calidad (ISO/IEC 25010 e ISO/IEC 25012)
**Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)**  
**Asignatura:** Calidad en los Sistemas de Información (IFC-1008, Unidad 4) — Mtra. Isis  
**Normas Evaluadas:** ISO/IEC 25010 (Calidad de Producto Software) e ISO/IEC 25012 (Calidad de Datos)

---

## 1. Propósito y Metodología de Revisión
En cumplimiento con el Proceso de Software Personal/Equipo (PSP/TSP) y la rúbrica de Calidad E2–E3:
1. Se ejecuta **auditoría interna independiente por pares** (*Quality Lead* rotativo: Milagros Andrade auditó la ingeniería/seguridad de Fernando Benavides, y Fernando Benavides auditó los modelos estadísticos/metadatos de Milagros Andrade).
2. Se deja habilitada la **Lista de Comprobación Oficial ISO 25010/25012** para la sesión formal de auditoría cruzada entre equipos en clase.

---

## 2. Hallazgos Registrados y Acciones Correctivas (Severidad: Crítico / Mayor / Menor)

| ID | Severidad | Norma / Cláusula | Evidencia Detectada | Acción Correctiva Ejecutada | Estado |
|---|---|---|---|---|---|
| **AUD-01** | **Crítico** | ISO 25010 (Seguridad) | Ausencia inicial de `.gitignore` exponía riesgo de subir archivos de entorno local `.venv/` y cachés `__pycache__/`. | Creación de `.gitignore` estricto + escaneo continuo de secretos en [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml). | **CERRADO** |
| **AUD-02** | **Mayor** | ISO 25010 (Portabilidad) | Dependencias no declaradas formalmente impedían instalación limpia determinística con un solo comando. | Creación de [`requirements.txt`](../../requirements.txt) fijado e integración con `tests/test_integracion_offline.py`. | **CERRADO** |
| **AUD-03** | **Crítico** | ISO 25012 (Exactitud / Robustez) | La puerta de calidad E1 evaluaba desigualdades en Python puro (`row['latitud'] < 19.10`); ante coordenadas `NaN`, Pandera detonaba `SchemaError` abortando todo el lote. | Implementación de puerta vectorizada *NaN-safe*, chequeo `ganancia_neta > 0` y deduplicación en [`src/pipeline_e3_optimizado.py`](../../src/pipeline_e3_optimizado.py). | **CERRADO** |
| **AUD-04** | **Mayor** | ISO 25012 (Completitud) | La Capa Oro E2 conservaba columnas crudas (`distancia_raw`, `ganancia_raw`) arrastrando 19 celdas nulas (99.89% completitud). | Poda de columnas crudas intermedias en Capa Oro y paquete publicado (`data/publicado/`), logrando **100.00% de completitud (`0` nulos)**. | **CERRADO** |
| **AUD-05** | **Menor** | ISO 25010 (Eficiencia / Precisión Espacial) | Cálculo espacial inicial usaba distancia en grados decimales (EPSG:4326) y bucle cuadrático $O(N \times M)$. | Reproyección métrica UTM Zona 13N (`EPSG:32613`) e indexación `scipy.spatial.cKDTree` en $O(N \log M)$ verificada por pruebas unitarias. | **CERRADO** |
| **AUD-06** | **Menor** | ISO 25010 (Mantenibilidad) | Verificación de documentación interna y docstrings de funciones antes de Demo Day. | Auditoría AST programática en [`src/evaluacion_iso_e2.py`](../../src/evaluacion_iso_e2.py) confirmando >90% cobertura de docstrings y complejidad ciclomática promedio $< 5$. | **CERRADO** |

**Resumen de Estado de Auditoría:** **0 Hallazgos Críticos Abiertos · 0 Mayores Abiertos · 0 Menores Abiertos.**

---

## 3. Lista de Comprobación Lista para Auditoría Cruzada Externa (Pares)

| Punto de Verificación | Comando / Archivo para Auditar | Cumplimiento Verificado |
|---|---|---|
| ¿El repositorio clona y corre pruebas sin internet? | `python -m pytest tests/ -v` | ✅ Sí (pruebas offline aisladas con mocks y `tmp_path`) |
| ¿Existen 0 secretos expuestos en historial o código? | `docs/E1/seguridad.md` + CI check | ✅ Sí (`0` tokens expuestos) |
| ¿Cada dato en Capa Oro es trazable hasta Capa Bronce? | `python -m src.verificar_linaje --audit` | ✅ Sí (390/390 con URI y firma SHA-256 íntegra) |
| ¿La disponibilidad medida supera el 95%? | `python -m src.generar_bitacora_captura` | ✅ Sí (`99.43%`, MTBF `80.54h`, MTTR `27.5m`) |
| ¿La completitud de Capa Oro supera el 95%? | `python -m src.evaluacion_iso_e2` | ✅ Sí (`100.00%`, `0` celdas nulas) |
| ¿La plataforma web tiene control de acceso, mapa y simulación funcional? | `uvicorn tablero.app:app --port 8050` | ✅ Sí (Auth PBKDF2/JWT, Leaflet OSM en vivo, simulador horario) |
