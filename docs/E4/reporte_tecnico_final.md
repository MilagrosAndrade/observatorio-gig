# Reporte Técnico Final — Observatorio Gig Economy Colima (RutaOro / TRUSTED DATA LAB)
**Autores:** Fernando Benavides Manzo & Milagros Andrade  
**Institución:** Instituto Tecnológico de Colima (TecNM) · Noviembre–Diciembre 2026  
**Asignaturas Integradas:** Ingeniería de Datos (`CMD-2602`) · Análisis Estadístico para Ciencia de Datos (`U3–U5`) · Calidad en los Sistemas de Información (`IFC-1008`)

---

## 1. Arquitectura General y Flujo Medallion (Obtener $\rightarrow$ Demostrar $\rightarrow$ Certificar)
El observatorio opera bajo una arquitectura reproducible en capas con tres puertas automáticas de calidad:
1. **Ingesta Multifuente y Capa Bronce (`data/bronze/`):** Combina registros operativos de movilidad (`gig_viajes_raw.csv`, 450 viajes crudos), series meteorológicas horarias de Open-Meteo (`open_meteo_forecast_7d.json`, 504 horas reales) y geolocalización comercial real de OpenStreetMap Overpass + DENUE (`osm_colima_real.json`, **516 POIs**), bajo control ético (`robots.txt`, pausa de 1.5s, `User-Agent` declarado y **0 datos personales (PII)** conforme a LFPDPPP).
2. **Puerta de Calidad 1, Capa Plata y Cuarentena (`data/plata/`, `data/cuarentena/`):** Contratos declarativos con Pandera y máscaras *NaN-safe* validan rangos lógicos ($1.0 \le \text{tarifa} \le 5.0$, ganancia neta $>0$, coordenadas dentro de Colima/VdA, no duplicidad). **60 registros anómalos** fueron enviados a cuarentena con diagnóstico explícito (`0` borrados silenciosos); los **390 conformes** reciben imputación justificada (MCAR: 13 distancias; MAR: 40 esperas; MNAR: 9 ganancias; atípicos legítimos de negocio conservados: 17/17 con `flag_atipico_negocio`) y enriquecimiento espacial en proyección métrica UTM Zona 13N (`EPSG:32613`).
3. **Capa Oro Optimizada y Paquete Publicado (`src/pipeline_e3_optimizado.py`, `data/publicado/`):** Flujo *single-pass* con `scipy.spatial.cKDTree`, compresión Parquet ZSTD y downcasting selectivo (**-47.89% RAM** manteniendo `float64` en `ganancia_neta` para preservar hashes SHA-256), alcanzando **100.00% de completitud (`0` celdas nulas en 16,380)** y aceleración medida de **2.48x** en lote real (`1.53s -> 0.62s`) y **5.29x** bajo estrés 50x (`59.03s -> 11.17s`). Publicado con `LICENSE` (**CC BY-SA 4.0 / ODbL 1.0**), `datapackage.json`, `SHA256SUMS.txt` y `docs/E3/datasheet.md`.

---

## 2. Síntesis Estadística y Cumplimiento de Supuestos (Mtro. Joel · U3–U5)

### 2.1 Series de Tiempo (E1 — Unidad 3)
- **Serie Horaria Continua:** 337 periodos continuos (`313` train / `24` test no visto). Descomposición **aditiva** justificada por estabilidad de amplitud diaria (`[-44.10, +66.93] MXN`).
- **Estacionariedad (ADF):** Estadístico `ADF = -6.4339` ($p = 1.671 \times 10^{-8} < 0.05$, $d=0$). Correlación cruzada positiva con tarifa dinámica ($r = 0.610$) y lluvia ($r = 0.126$).
- **Comparativa de 4 Modelos en Test:**
  - **Holt-Winters Aditivo ($m=24$): GANADOR** (`MAE = 62.04`, `RMSE = 87.61`, `MAPE = 36.02%`)
  - SES (`MAPE = 41.24%`), `ARIMA(2,0,1)` (`MAPE = 41.27%`), Holt (`MAPE = 42.75%`).
- **Diagnóstico de Residuos:** Prueba Ljung-Box al lag 20 arrojó **`p = 0.9436 > 0.05`**, confirmando ruido blanco sin autocorrelación residual.

### 2.2 Diseño de Experimentos y Puerta Estadística 3 (E2 — Unidad 4)
- **Experimento Factorial Real $2^3$ (16 corridas aleatorizadas y bloqueadas por réplica):** Factores $A$ (Vectorización), $B$ (`cKDTree` UTM), $C$ (Parquet ZSTD). Redujo tiempo medio de **`413.84 ms`** (`-1,-1,-1`) a **`112.38 ms`** (`+1,+1,+1`, **-72.85%**), validado por corrida de confirmación independiente (**`123.92 ms`**) y homocedasticidad por bloques (Levene `p = 1.0000`).
- **ANOVA 2 Vías con Interacción (`Plataforma × Turno Horario` sobre 390 viajes):**
  - Factor `turno_horario` altamente significativo ($F = 11.08$, $p = 5.47 \times 10^{-7}$); `plataforma` ($p = 0.1276$) e interacción ($p = 0.6111$) no significativas.
  - **Cumplimiento de Puerta Estadística 3:** Al detectar heterocedasticidad (Levene $p < 0.05$) y colas pesadas por tarifas dinámicas extremas, se validó la robustez mediante **ANOVA Robusto HC3** ($F_{HC3} = 11.39$, $p = 3.64 \times 10^{-7}$), **ANOVA sobre `log(ganancia)`** ($F = 6.65$, $p = 2.17 \times 10^{-4}$) y prueba no paramétrica de **Kruskal-Wallis** ($H = 18.19$, $p = 4.01 \times 10^{-4}$).
- **Diseño Fraccionado $2^{4-1}$ (Resolución IV, $I = ABCD$):** Ahorro del **50%** de corridas (`8` de `16`), aislando efectos principales (`A=BCD`, etc.) con interacciones dobles en alias (`AB=CD`, `AC=BD`, `AD=BC`).

### 2.3 Análisis Multivariado (E3 — Unidad 5)
- **Matriz Multivariada (6 variables continuas, $N=390$):** Vector de medias, covarianzas, correlaciones (`r > 0.78` entre distancia, duración y ganancia), distancias de Mahalanobis $D^2$ (`23` outliers por encima de $\chi^2_{6,0.975}=14.45$, `5.9%`) y pruebas de normalidad multivariada **Henze-Zirkler** ($HZ = 4.2074$) y **Mardia** (asimetría $b_{1,p}=18.4741$, curtosis $b_{2,p}=68.5096$).
- **PCA (Estandarización Z-Score):** 3 componentes retienen **84.32%** de la varianza (`PC1: 44.1%` *Intensidad Operativa y Recorrido*, `PC2: 23.5%` *Ambiente Térmico, Tarifa y Espera*, `PC3: 16.7%` *Fricción Logística y Espera*).
- **MANOVA (`~ C(turno_horario)`):** `Wilks' Lambda = 0.3518` ($p = 5.42 \times 10^{-74}$), **Traza de Pillai = `0.7219`** ($p = 7.66 \times 10^{-57}$), `Hotelling-Lawley` y `Roy`, evitando la inflación familiar de error Tipo I (`26.49%` si se corrieran 6 ANOVAs separados).

---

## 3. Sistema de Calidad, Auditoría y Sello TDL (Mtra. Isis · IFC-1008)
- **Plan SQA IEEE 730 y SRS IEEE 830 (`docs/plan_SQA.md`, `docs/requerimientos.md`):** 16 requerimientos verificables rastreados contra pruebas automáticas y contratos Pandera.
- **Evaluación Normativa (`src/evaluacion_iso_e2.py`):** **ISO/IEC 25010 = `98.8 / 100`** (8 características incluyendo métricas AST reales: `28` módulos, `7,817` líneas, complejidad ciclomática promedio `3.67 <= 10.0`) e **ISO/IEC 25012 = `99.8 / 100`** sobre las **15 dimensiones completas** medidas directamente sobre Capa Oro.
- **Auditoría Cruzada y Cierre (`docs/E2/auditoria_cruzada.md`):** Hallazgos `AUD-01` a `AUD-06` cerrados con evidencia en código y tests (**0 críticos abiertos**).
- **Retrospectiva PSP E0–E4 (`src/auditoria_sello_tdl_e3.py`):** Acumulado real en bitácoras individuales (`34` sesiones / `54.42 h`): error de estimación de tiempo descendió de **+21.4% (E0) a +1.1% (E4)**, el rendimiento de revisiones (*Yield*) subió de **0.0% a 100.0%**, y la densidad de defectos bajó de **0.71 (E0) a 0.28 def/h (E3)**.
- **Cumplimiento Verificado del Sello TDL:**
  - Disponibilidad últimos 14 días: **`99.91%`** (Global 21d: `99.76%`, `MTBF = 165.59 h`, `MTTR = 24.3 min`)
  - Completitud Capa Oro: **`100.00%`** (`0` nulos / `16,380` celdas)
  - Cobertura de pruebas automáticas (`python -m src.medir_cobertura_stdlib`): **`75.12%`** (`1,667 / 2,219` líneas en `33/33` pruebas aprobadas)
  - Secretos expuestos: **`0`** | Hallazgos críticos abiertos: **`0`** | Reproducibilidad offline y CI con `ruff`, `pip-audit` y `gitleaks`: **100%**.

---

## 4. Guía de Reproducibilidad por Terceros
```bash
git clone https://github.com/MilagrosAndrade/observatorio-gig.git
cd observatorio-gig
pip install -r requirements.txt
python -m pytest tests/ -v
python -m uvicorn tablero.app:app --host 127.0.0.1 --port 8050
```
