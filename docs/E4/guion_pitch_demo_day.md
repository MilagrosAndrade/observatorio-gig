# Guion del Pitch Demo Day (7 Minutos + 5 Min Preguntas Cruzadas)
**Observatorio RutaOro Colima · TRUSTED DATA LAB**  
**Presentan:** Fernando Benavides Manzo & Milagros Andrade

---

## Estructura Cronometrada (7:00 min exactos)

### Minuto 0:00 – 0:50 · El Gancho y la Pregunta de Negocio (Milagros / Fernando)
- **Problema:** En Colima y Villa de Álvarez miles de repartidores pierden dinero saliendo a horas muertas y dando vueltas sin pedidos. Un error de 30% en gasolina y no cuidar el régimen fiscal SAT cuesta más de \$2,000 MXN al mes.
- **Solución:** **RutaOro Colima**, plataforma comercial certificada que responde tres preguntas con datos medidos.

### Minuto 0:50 – 2:30 · Pregunta 1 del Cliente: *"¿De dónde sacaste esos datos?"* (Ingeniería — Fernando)
- Mostrar en la vista **Ing. de Datos · Román**:
  1. Ingesta ética (`robots.txt`, pausa `1.5s`, **0 PII**) desde **Open-Meteo (504h)**, registros operativos (**450 viajes Bronce**) y **516 comercios reales de OpenStreetMap** con proyección UTM Zona 13N (`EPSG:32613`).
  2. En vivo en el **Trazador Registro por Registro**: mostrar cómo `REG-GIG-0001` pasa la Puerta Pandera e imputación MCAR/MAR/MNAR hacia Capa Oro con firma **SHA-256**, mientras `REG-GIG-0003` es enviado con motivo documentado a Cuarentena (`60` rechazos, `0` borrados silenciosos).
  3. Optimización E3: **5.29x** más rápido con `cKDTree`, **-47.89% RAM** y **100.0% completitud**.

### Minuto 2:30 – 4:15 · Pregunta 2 del Cliente: *"¿Cómo sabes que es cierto?"* (Estadística — Milagros)
- Mostrar en la vista **Estadística · Joel**:
  1. **U3 (Series):** Estacionariedad confirmada (`ADF p = 1.67e-8`), comparación objetiva en 24h no vistas donde **Holt-Winters** gana con menor MAPE (`36.02%`) y **Ljung-Box `p = 0.9436 > 0.05`** validando ruido blanco.
  2. **U4 (Experimentos & Puerta 3):** Experimento $2^3$ real (`413.84 ms -> 112.38 ms`, confirmación `123.92 ms`) + ANOVA 2 vías mostrando que el **turno horario** manda ($F=11.08$, $p=5.47\times 10^{-7}$), ratificado pese a heterocedasticidad por **ANOVA Robusto HC3** y **Kruskal-Wallis ($p = 4.01\times 10^{-4}$)**.
  3. **U5 (PCA & MANOVA):** `84.32%` de varianza explicada en 3 componentes nombrados, vectores de cargas en vivo, asimetría de Mardia y **Traza de Pillai `0.7219` ($p = 7.66\times 10^{-57}$)** filtrando en vivo el Biplot.

### Minuto 4:15 – 5:45 · Pregunta 3 del Cliente: *"¿Por qué debería confiar en tu sistema?"* (Calidad & Sello TDL — ambos)
- Mostrar en la vista **Calidad TDL · Isis**:
  1. **Demo en Vivo Pandera:** Pulsar *"Capturar Dato Real → Oro"* (ingesta en vivo Open-Meteo Colima validada con SHA-256) y *"Simular Lote con Anomalía → Cuarentena"*.
  2. Evaluación formal **ISO/IEC 25010 (`98.8/100`, Radar 8 ejes)** e **ISO/IEC 25012 (`99.8/100` en 15 dimensiones)** y auditoría AST automática.
  3. **6/6 criterios del Sello TDL cumplidos**: **`99.91%`** disponibilidad últimos 14 días (`84` corridas / 21 días), **`100%`** completitud Oro, **`75.12%`** cobertura de pruebas reales, **`0`** secretos y **`0`** hallazgos críticos abiertos (`AUD-01..06`), más descenso PSP de `0.71` a `0.28 def/h` y aumento de *Yield* de revisión al `100%`.

### Minuto 5:45 – 7:00 · Demo Comercial en Vivo y Modelo de Negocio (Fernando & Milagros)
- Abrir **Mapa OSM + Ruta A→B** + **Simulador Fiscal 24/7 + Optimizador de Meta Semanal**:
  - Trazar un clic en Radar (`Tercer Anillo`, gasolinera `Pemex a 0.486 km`) y correr el Optimizador Inverso para **\$3,500 MXN** (`11 h` estratégicas en `Vie–Dom`, retorno proyectado `$3,671.53 MXN` con `$91.77` de gasolina Magna a `$23.80/L` y régimen `Con RFC`, operando a `$253.46/h`).
- Cerrar con precios reales para Colima: **Repartidor Pro \$49/mes** (`$15/semana`, menos de 2 litros de Magna; **Flotilla \$149/mes**; **DaaS local desde \$590**), **break-even en 5 usuarios Pro (`$245/mes`)** y ROI estimado de ~43x.

---

## Preparación para Preguntas Cruzadas (5 Minutos)
1. **¿Por qué Holt-Winters venció a ARIMA(2,0,1)?** Porque nuestra serie horaria tiene estacionalidad cíclica estricta cada $m=24$ horas que Holt-Winters modela explícitamente sin requerir términos estacionales SARIMA pesados sobre 337 periodos.
2. **¿Qué hicieron cuando Levene rechazó varianzas iguales en ANOVA 2 vías?** Aplicamos la Puerta Estadística 3: en vez de ocultar el fallo, verificamos que la conclusión sobre `turno_horario` sobrevive bajo errores estándar robustos `HC3` ($p = 3.64\times 10^{-7}$), transformación logarítmica y la prueba no paramétrica `Kruskal-Wallis` ($p = 4.01\times 10^{-4}$).
3. **¿Cómo garantizan que `float32` no alteró los hashes SHA-256?** Aplicando downcasting selectivo en `pipeline_e3_optimizado.py`: comprimimos columnas auxiliares a `float32/category` (-47.89% RAM) preservando `float64` exacto en `ganancia_neta`.
4. **Plan B ante falla de red en vivo:** La plataforma web corre 100% sobre caché local verificada (`osm_colima_real.json`, `open_meteo_forecast_7d.json`, `gig_economy_colima_curado_v3.parquet`) y SQLite local (`INICIAR_PLATAFORMA.bat`), sin caerse ante desconexión.
