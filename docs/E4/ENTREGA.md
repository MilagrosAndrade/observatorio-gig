# Entrega E4 · Demo Day y Reporte Final — RutaOro Colima (Observatorio Gig Economy)
**Equipo:** Fernando Benavides Manzo, Milagros Andrade · **Etiqueta:** `e4` · **Tablero Web:** `http://127.0.0.1:8050` (FastAPI + SQLite + Leaflet)  
**Repositorio:** `https://github.com/MilagrosAndrade/observatorio-gig` (espejo local sincronizado)

---

## Resumen en tres líneas
**RutaOro Colima** responde con rigor estadístico y calidad certificada cuándo, dónde y bajo qué régimen fiscal conviene operar en Uber Eats, DiDi Food y Mercado Libre Extra en Colima y Villa de Álvarez, proyectando hasta **\$253.46 MXN/hora** operativa (**\$358.36/h** en hora pico sábado 13:00 h) y **100% de trazabilidad criptográfica SHA-256** desde Open-Meteo en vivo y **516 puntos comerciales reales de OpenStreetMap**.
En la defensa estadística demostramos con **Holt-Winters (Ljung-Box $p=0.9436$, pico \$241.89/h)**, **ANOVA 2 Vías + Puerta 3 Robusta HC3/Kruskal-Wallis ($p=4.01\times 10^{-4}$)**, **Experimento $2^3$ (`413.84 ms -> 112.38 ms`, confirmación `123.92 ms`)** y **PCA/MANOVA (84.32% varianza, Traza de Pillai $0.7219$, asimetría/curtosis de Mardia)** que el **turno horario**, la **estrategia de espera en hub (`cKDTree`)** y los **catalizadores climáticos** explican significativamente la rentabilidad libre.
El sistema opera bajo **Plan SQA IEEE 730**, evalúa **98.8/100 en ISO/IEC 25010** y **99.8/100 en las 15 dimensiones ISO/IEC 25012**, aprueba los 6 criterios del **Sello TDL** (**99.91% disponibilidad últimos 14 días**, **100.0% completitud Capa Oro**, **`75.12%` cobertura de pruebas** en `33/33` suites Pytest y **0 hallazgos críticos abiertos**) y se presenta como una plataforma SaaS lista para suscripción.

---

## Matriz Final Integrada (Rúbrica E4 · 100 pts compartidos en U4/U5)

| Criterio de la Rúbrica E4 | Puntos | Evidencia Directa en el Repositorio | Estado |
|---|---|---|---|
| **Pitch de 7 min + Presentación Demo Day** | 30 pts | [`docs/E4/presentacion_demo_day.pptx`](presentacion_demo_day.pptx) / [`docs/E4/guion_pitch_demo_day.md`](guion_pitch_demo_day.md) | Listo (10 láminas cronometradas por 3 preguntas del cliente + entrenador Q&A 5:00 in-app) |
| **Demo en vivo del observatorio** | 20 pts | [`tablero/app.py`](../../tablero/app.py) / `POST /api/demo/ingestar-en-vivo` | Operativo (`http://127.0.0.1:8050`, Open-Meteo Live, Pandera live + Plan B Offline, Mapa 516 POIs) |
| **Reporte de inteligencia (2 págs. cliente)** | 20 pts | [`docs/E4/reporte_inteligencia.pdf`](reporte_inteligencia.pdf) / [`docs/E4/reporte_inteligencia.md`](reporte_inteligencia.md) | Listo (exactamente 2 páginas ejecutivas: 3 hallazgos demostrados, incertidumbre IC 95% y plan semanal) |
| **Reporte técnico ejecutivo PDF + Relatoría final** | 20 pts | [`docs/reporte-final.pdf`](../reporte-final.pdf) / [`docs/E4/reporte_tecnico_final.md`](reporte_tecnico_final.md) / [`docs/relatoria-final.md`](../relatoria-final.md) | Listos (guía reproducible de terceros + relatoría + modelo negocio) |
| **Modelo de negocio** | 10 pts | [`docs/E4/modelo_negocio.md`](modelo_negocio.md) | Listo (segmentos Base/Pro/Flotilla/DaaS, precios y costos operativos) |
| **Bono Sello TDL obtenido** | +5 pts | [`calidad/sello_tdl_resumen.json`](../../calidad/sello_tdl_resumen.json) / [`docs/E3/calidad_sello_tdl.md`](../E3/calidad_sello_tdl.md) | **CUMPLE** (6/6 criterios certificados) |

---

## Enlaces por Materia (Resumen de Portafolio Consolidado)
- **Ingeniería de Datos (Mtro. Román):** [`docs/E0/ENTREGA.md`](../E0/ENTREGA.md), [`docs/E1/ENTREGA.md`](../E1/ENTREGA.md), [`docs/E2/ENTREGA.md`](../E2/ENTREGA.md), [`docs/E3/ENTREGA.md`](../E3/ENTREGA.md), [`data/publicado/`](../../data/publicado/).
- **Análisis Estadístico (Mtro. Joel):** [`docs/E1/analisis_series_tiempo.md`](../E1/analisis_series_tiempo.md), [`docs/E2/experimento_factorial.md`](../E2/experimento_factorial.md), [`docs/E3/analisis_multivariado.md`](../E3/analisis_multivariado.md) y pestaña web **Estadística · Joel**.
- **Calidad en SI (Mtra. Isis):** [`docs/plan_SQA.md`](../plan_SQA.md), [`docs/requerimientos.md`](../requerimientos.md), [`docs/E2/evaluacion_iso_25010_25012.md`](../E2/evaluacion_iso_25010_25012.md), [`docs/E2/auditoria_cruzada.md`](../E2/auditoria_cruzada.md), [`docs/E3/calidad_sello_tdl.md`](../E3/calidad_sello_tdl.md) y pestaña web **Calidad TDL · Isis**.
