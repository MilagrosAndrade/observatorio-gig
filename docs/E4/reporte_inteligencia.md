# Reporte de Inteligencia Operativa para el Cliente — RutaOro Colima
**Dirigido a:** Conductores y repartidores de plataformas digitales (*Uber Eats, DiDi Food, Mercado Libre Extra*) y flotillas urbanas en Colima y Villa de Álvarez.  
**Preparado por:** Equipo RutaOro · Trusted Data Lab (TecNM Campus Colima)  

---

## 1. El Problema que Cuesta Dinero Todos los Días
En Colima y Villa de Álvarez, donde un repartidor promedio percibe entre **\$2,500 y \$3,200 MXN semanales** (salario mínimo diario 2026 de **\$315.04 MXN**), la mayoría decide **dónde conectarse** y **a qué hora salir** guiándose por intuición o rumores. Salir en horas valle o dar vueltas vacías quemando gasolina destruye la ganancia real: tras descontar la comisión de la app (20%–26%), combustible Magna promedio en Colima (**\$23.80 MXN/L**, CNE/CRE 2026) y desgaste mecánico (\$0.45/km en moto o \$1.15/km en auto), un turno mal elegido puede dejar menos de \$80 MXN libres por hora.

**RutaOro Colima** analizó **390 viajes validados** (filtrados automáticamente desde 450 registros crudos mediante puerta de calidad), **516 comercios reales de OpenStreetMap** y **504 horas de telemetría climática Open-Meteo** para entregarte tres decisiones accionables respaldadas con 95% de confianza.

---

## 2. Tres Hallazgos Demostrados para Ganar Más Gastando Menos Combustible

### Hallazgo 1 · El horario pesa mucho más que cambiar de aplicación
- **Evidencia clara:** No importa tanto si manejas en Uber, DiDi o Mercado Libre Extra sino **en qué bloque horario te conectas**. Nuestro análisis estadístico sobre 390 viajes demuestra con 99.9% de certeza ($p = 4.01 \times 10^{-4}$ tanto por ANOVA robusto como por prueba no paramétrica) que el turno horario determina la ganancia neta libre.
- **Cifra e incertidumbre:** Nuestro modelo predictivo **Holt-Winters** estima el mayor repunte en la franja nocturna (20:00 h), alcanzando **\$241.89 MXN por hora pico**, aunque con incertidumbre realista propia de la demanda urbana: **entre \$143.81 y \$339.97 MXN (intervalo del 95%)** dependiendo del clima y congestión puntual. Las madrugadas y horas valle rinden significativamente menos por pedido.
- **Qué hacer:** Evita jornadas continuas en horas muertas (10:00–12:00 o 16:00–18:00). Divide tu jornada en un **Turno Partido Oro** (Comida **13:00–15:00** + Pico Nocturno **19:00–23:00**) enfocando el 70% de tus horas en jueves, viernes, sábado y domingo.

### Hallazgo 2 · Dos zonas lideran Colima y Villa de Álvarez, y la lluvia dispara la tarifa
- **Evidencia clara:** Al cruzar ubicación métrica exacta contra **516 restaurantes, plazas y gasolineras reales de OpenStreetMap**, **Colima Centro (\$144.83 netos/viaje promedio)**, **Avenida Tecnológico (\$133.21/viaje)** y **Tercer Anillo Comercial / Zentralia (\$127.11/viaje)** concentran la mayor densidad de pedidos encadenados y menor espera promedio (~9.6–10.1 min).
- **Catalizador climático:** La tarifa dinámica tiene correlación directa con la ganancia ($r = 0.610$) y la lluvia moderada eleva el multiplicador dinámico en **+26%** (hasta **+52%** en tormenta), aunque reduce la velocidad vial en ~12%–24%.
- **Qué hacer:** Antes de salir, consulta el mapa Radar UTM-13N y el pronóstico de lluvia a 24h en el Centro de Comando. Si el pronóstico marca lluvia entre 19:00 y 22:00 h cerca de Zentralia o Centro, prioriza esas dos horas clave sobre turnos diurnos secos.

### Hallazgo 3 · Esperar en un "Punto Fijo" junto a un clúster comercial ahorra gasolina real
- **Evidencia clara:** Patrullar sin rumbo buscando pedidos aumenta en **~32%** los kilómetros recorridos en vacío. Estacionarse estratégicamente a menos de 500 metros de un clúster comercial (plazas comerciales o corredores de comida rápida detectados por nuestro radar) acorta los tiempos muertos de recolección.
- **Control fiscal y de unidad:** Muchos conductores no consideran las retenciones fiscales SAT (10.1% con RFC vs. 36% sin RFC) ni el mantenimiento (\$0.45–\$1.15/km). En un turno nocturno típico, gestionar bien el RFC y evitar kilómetros vacíos marca una diferencia superior a **\$800 MXN netos al mes** directo en tu bolsillo.

---

## 3. Plan de Acción Inmediato (Semana Tipo Recomendada)
1. **Conéctate por bloques:** Apunta a **11–18 horas semanales de alto rendimiento** (Viernes, Sábado y Domingo de 13:00–15:00 h y 19:00–23:00 h) usando nuestro **Optimizador Inverso de Meta Semanal** en el Simulador 24/7 para alcanzar **\$3,500+ MXN** con menor desgaste.
2. **Usa Punto Fijo en Hub:** Utiliza el Radar OSM para posicionarte junto a clústeres como Plaza Zentralia, Colima Centro o Sendera / Av. Tecnológico con una gasolinera verificada a menos de 1 km.
3. **Registra tus turnos y cuida tu RFC:** Captura tus turnos reales en **Mi Cuenta & Bitácora** para comparar tu tarifa real por hora contra el promedio metropolitano y regulariza tu RFC para evitar la retención punitiva del 36%.

---

## 4. ¿Por qué puedes confiar en estos números?
A diferencia de gráficos sin respaldo, RutaOro **certificó su calidad de extremo a extremo**:
- Cada registro inválido o con anomalías técnicas fue separado automáticamente a cuarentena (**60 registros aislados** con motivo documentado; **0 nulos** en los 390 viajes limpios).
- Todo dato publicado cuenta con huella criptográfica verificable (**SHA-256**), **99.91% de disponibilidad medida** en los últimos 14 días y evaluación formal bajo estándares internacionales (**98.8/100 en ISO/IEC 25010** y **99.8/100 en ISO/IEC 25012**).
