# Especificación de Requerimientos del Sistema y Datos (SRS v2.0)
## Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
### Proyecto Integrador: TRUSTED DATA LAB
**Norma de Referencia:** IEEE Std 830 / ISO/IEC/IEEE 29148  
**Versión:** 2.0 (Consolidada E1–E4) | **Fecha:** Noviembre de 2026

---

## 1. Criterios de Calidad de los Requerimientos
Cada requerimiento cumple las cuatro propiedades exigidas por el Plan SQA:
- **Necesario:** Responde a una regla de negocio, restricción estadística, ética o legal concreta.
- **No Ambiguo:** Redacción verificable con umbrales cuantitativos exactos.
- **Verificable:** Comprobado por prueba automatizada (`pytest`), auditoría AST o contrato Pandera.
- **Rastreable:** Identificador único vinculado a código fuente y suite de verificación.

---

## 2. Matriz Completa de Requerimientos Verificables (E1–E4)

| ID | Área | Descripción del Requerimiento | Método de Comprobación | Estado |
|---|---|---|---|---|
| **REQ-ING-01** | Datos (Bronce) | Ingestión automática Open-Meteo y registros Gig con al menos 36 periodos cronológicos en Capa Bronce. | `tests/test_calidad_datos.py::test_suficiencia_serie_historica_capa_oro` | Verificado |
| **REQ-ING-02** | Datos (Pandera) | Validación estricta antes de Capa Plata: tarifa $[1.0, 5.0]$, ganancia neta $> 0$, coordenadas válidas y catálogo cerrado. | `tests/test_e3_optimizacion_dataset.py::test_puerta_calidad_v3_endurecida_offline` | Verificado |
| **REQ-ING-03** | Datos (Cuarentena) | Prohibido borrar silenciosamente; todo rechazo registra ID, fecha, columna y motivo en Parquet/CSV. | `tests/test_calidad_datos.py::test_puerta_calidad_segregacion_cuarentena` | Verificado |
| **REQ-ING-04** | Datos (Faltantes) | Diagnóstico MCAR/MAR/MNAR con imputación diferenciada asegurando 0 celdas nulas en Capa Oro (ISO 25012). | `tests/test_e3_optimizacion_dataset.py::test_capa_oro_y_dataset_publicado_cero_nulos` | Verificado |
| **REQ-ING-05** | Datos (Geo & Linaje) | Reproyección métrica UTM 13N (`EPSG:32613`), `cKDTree` sobre 516 POIs OSM reales y hash SHA-256 verificable por fila. | `tests/test_e2_geo_linaje.py::test_verificacion_criptografica_sha256` | Verificado |
| **REQ-EST-01** | Estadística (E1) | Comparativa de 4 modelos (SES, Holt, Holt-Winters, ARIMA) eligiendo por mínimo error (MAE/RMSE/MAPE) en test no visto. | `src/modelos_pronostico_e1.py` + `calidad/metricas_modelos_e1.csv` | Verificado |
| **REQ-EST-02** | Estadística (E1) | Verificación de estacionariedad (ADF $p<0.05$) y ruido blanco en residuos ganadores (Ljung-Box $p>0.05$). | `calidad/estadistica_e1_detalle.json` + `tests/test_calidad_datos.py` | Verificado |
| **REQ-EST-03** | Estadística (E2) | Experimento factorial $2^3$ aleatorizado/bloqueado con corrida de confirmación, ANOVA 2 vías + alternativa robusta (Puerta 3) y matriz $2^{4-1}$. | `src/experimento_factorial_e2.py` + `tests/test_joel_isis_y_plataforma.py` | Verificado |
| **REQ-EST-04** | Estadística (E3) | Matriz $\\ge 5$ variables, normalidad Henze-Zirkler + Q-Q Mahalanobis, PCA con componentes nombrados ($\ge 80\\%$ var.) y MANOVA (Wilks/Pillai). | `src/analisis_multivariado_e3.py` + `calidad/metricas_multivariado_e3.csv` | Verificado |
| **REQ-CAL-01** | Calidad (SLA) | Registro continuo en `calidad/bitacora_captura.csv` manteniendo disponibilidad global y últimos 14 días $\\ge 95.0\\%$. | `src/generar_bitacora_captura.py` + `tests/test_calidad_datos.py` | Verificado |
| **REQ-CAL-02** | Calidad (Seguridad) | 0 secretos/tokens expuestos en repositorio y dependencias auditadas sin exposición de PII (LFPDPPP). | `docs/E1/seguridad.md` + `.github/workflows/ci.yml` | Verificado |
| **REQ-CAL-03** | Calidad (PSP) | Registro individual por integrante (`tiempo-*.csv` y `defectos-*.csv`) consolidado por entrega E0–E4. | `src/auditoria_sello_tdl_e3.py` + `tests/test_joel_isis_y_plataforma.py` | Verificado |
| **REQ-CAL-04** | Calidad (ISO) | Evaluación cuantificada de las 8 características ISO/IEC 25010 y dimensiones ISO/IEC 25012 + métricas AST. | `src/evaluacion_iso_e2.py` + `calidad/evaluacion_iso_25010_25012.csv` | Verificado |
| **REQ-CAL-05** | Calidad (Sello TDL) | Cobertura de pruebas automáticas $\\ge 60.0\\%$, 0 hallazgos críticos abiertos y paquete verificable por SHA256SUMS. | `src/medir_cobertura_stdlib.py` + `tests/test_e3_optimizacion_dataset.py` | Verificado |
| **REQ-WEB-01** | Plataforma (Auth) | Registro, login y persistencia de bitácora personal en SQLite con hashing PBKDF2-HMAC-SHA256 y tokens JWT HS256. | `tablero/auth_db.py` + `tests/test_joel_isis_y_plataforma.py` | Verificado |
| **REQ-WEB-02** | Plataforma (Valor) | Observatorio web en vivo con Mapa OSM + Ruta A-B UTM-13N, Simulador 24/7 con cálculo SAT/desgaste y auditoría SHA-256. | `tablero/app.py` + auditoría navegador E2E (0 errores consola) | Verificado |
