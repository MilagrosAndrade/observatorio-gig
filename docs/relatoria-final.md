# Relatoría Final Consolidada del Proyecto (E0 $\rightarrow$ E4)
**Observatorio:** RutaOro Colima — Inteligencia Operativa para Movilidad y Reparto (`TRUSTED DATA LAB`)  
**Integrantes:** Fernando Benavides Manzo & Milagros Andrade  
**Periodo:** 2 de noviembre de 2026 al 4 de diciembre de 2026

---

## 1. La Historia Completa del Observatorio (E0 $\rightarrow$ E4)
En cinco entregas sucesivas transformamos una pregunta práctica de la calle —*¿qué zona, horario y estrategia maximiza el ingreso neto libre de un repartidor en Colima?*— en un observatorio de datos certificado y comercializable:
- **E0 (Arranque):** Definimos la vertical económica, entrevistamos actores locales del sector, levantamos la captura automática Open-Meteo cada 6h en GitHub Actions y abrimos las bitácoras individuales PSP y de disponibilidad (`docs/E0/`).
- **E1 (Datos de Confianza y Pronóstico):** Implementamos limpieza estadística (`MCAR/MAR/MNAR`, IQR/MAD, Min-Max/Z-Score), Puerta de Calidad Pandera con 60 rechazos documentados en Cuarentena, Plan SQA IEEE 730, requisitos IEEE 830, CI en GitHub Actions y comparación de 4 modelos horarios ganando **Holt-Winters** con ruido blanco **Ljung-Box ($p = 0.9436$)** (`docs/relatoria-E1.md`).
- **E2 (Experimento, Geodatos y Normas ISO):** Integramos **516 puntos comerciales reales de OpenStreetMap** con GeoPandas proyectados en **UTM Zona 13N**, linaje criptográfico **SHA-256** al 100%, declaración ética LFPDPPP, experimento factorial **$2^3$** (`413.84 ms -> 112.38 ms`, confirmación `123.92 ms`), ANOVA 2 vías + alternativa robusta HC3/Kruskal-Wallis, diseño fraccionado $2^{4-1}$, evaluación **ISO/IEC 25010 (98.8)** e **ISO/IEC 25012 (99.8 en 15 dimensiones)** y auditoría cruzada (`docs/relatoria-E2.md`).
- **E3 (Mapa Multivariado, Optimización y Sello TDL):** Vectorizamos el pipeline (`cKDTree`, ZSTD, `-47.89% RAM`, **5.29x** más rápido), publicamos el dataset curado (**CC BY-SA 4.0 / ODbL**) con *Datasheet*, demostramos perfiles horarios con **PCA (84.32%)**, **Mardia**, outliers Mahalanobis y **MANOVA (Pillai `0.7219`)** y cerramos los 6 criterios del **Sello TDL** (`docs/relatoria-E3.md`).
- **E4 (Plataforma Comercial y Demo Day):** Construimos la plataforma web completa FastAPI + SQLite + Leaflet + Chart.js (`http://127.0.0.1:8050`) con autenticación PBKDF2/JWT, telemetría en vivo Open-Meteo, ingesta Demo Day en tiempo real validada por Pandera, cálculo de rutas UTM A→B, simulador fiscal SAT/desgaste + optimizador de meta semanal, presentación ejecutiva (`docs/E4/presentacion_demo_day.pptx`) y reporte técnico ejecutivo oficial ([`docs/reporte-final.pdf`](reporte-final.pdf)).

---

## 2. Balance Cuantitativo de Esfuerzo y Calidad (PSP Individual E0–E4)
Según [`calidad/retrospectiva_psp_e3.csv`](../calidad/retrospectiva_psp_e3.csv) y [`calidad/psp_por_integrante.csv`](../calidad/psp_por_integrante.csv):
- **Fernando Benavides Manzo:** `17` sesiones · **`27.08 horas netas`** · `12` defectos registrados/corregidos (`0.44 def/hora`).
- **Milagros Andrade:** `17` sesiones · **`27.33 horas netas`** · `10` defectos registrados/corregidos (`0.37 def/hora`).
- **Total Acumulado del Equipo:** **34 sesiones · 54.42 horas netas · 22 defectos detectados y cerrados al 100%** (error de estimación bajando de `+21.4%` a `+1.1%`, rendimiento de revisiones subiendo de `0%` a `100%` y descenso de densidad de `0.71` a `0.28 def/h` en E3).

---

## 3. Reflexiones Individuales sobre las Tres Materias

### Fernando Benavides Manzo (Data Engineer Lead / Co-Quality Lead)
- **Ingeniería de Datos:** Aprendí que un pipeline profesional no termina cuando "corre en mi máquina": sin *entity resolution*, contratos *NaN-safe*, cuarentena documentada y preservación numérica (`float64` en llaves SHA-256), las gráficas posteriores engañan al cliente. Reemplazar fuerza bruta en grados por `cKDTree` métrico en UTM 13N redujo tiempos **5.29x** bajo estrés real.
- **Análisis Estadístico:** Comprendí que el tamaño del efecto en ingeniería ($2^3$ con bloqueo y réplicas) y la validación de supuestos (**Puerta 3**) protegen al ingeniero de afirmar mejoras por simple ruido del sistema operativo o colas atípicas.
- **Calidad en SI:** El registro individual de defectos y tiempo me hizo consciente de cuántos errores evitables provienen de fechas/tipos inconsistentes; elevar nuestra cobertura real a **`75.12%`** y auditar con AST dio seguridad real antes de cada cambio.

### Milagros Andrade (Data Statistician Lead / Co-Quality Lead)
- **Ingeniería de Datos:** Validar términos legales (`robots.txt`, ODbL, CC BY-SA 4.0) y garantizar cero datos personales desde Capa Bronce demostró que ética y trazabilidad técnica (URI + SHA-256 + `datapackage.json`) son inseparables de un dataset vendible.
- **Análisis Estadístico:** Descubrir en vivo que nuestros residuos de ANOVA de 2 vías rechazaban homocedasticidad nos obligó a ir más allá del manual clásico, aplicando **HC3 y Kruskal-Wallis** para comprobar con rigor que el turno horario sigue siendo determinante ($p = 4.01\times 10^{-4}$), igual que usar **Traza de Pillai** en MANOVA ante desviación de Henze-Zirkler.
- **Calidad en SI:** Convertir ISO/IEC 25010, ISO/IEC 25012 y el Sello TDL en código verificable (`evaluacion_iso_e2.py` y `auditoria_sello_tdl_e3.py`) transformó normas teóricas en métricas vivas del tablero.

---

## 4. Declaración Transparente de Uso de IA Generativa
Durante el proyecto E0–E4 utilizamos **Antigravity (Google DeepMind)** como asistente de ingeniería y pares para estructurar vectorización NumPy/Pandera, generación automatizada de reportes Markdown/HTML/JS, construcción de pruebas aisladas con `tmp_path`/mocks y auditoría visual en navegador. Todo cálculo estadístico, prueba unitaria, esquema de datos, criterio normativo y conclusión presentada fue ejecutado localmente, auditado de manera independiente y defendido con dominio por ambos integrantes del equipo.
