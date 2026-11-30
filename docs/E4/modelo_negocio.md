# Modelo de Negocio y Viabilidad Comercial — RutaOro Colima
**Producto:** Plataforma SaaS de Inteligencia Operativa, Geoespacial y Fiscal para Movilidad Metropolitana  
**Sector:** Gig Economy (Reparto y Movilidad Urbana — Uber, DiDi, Mercado Libre Extra) en Colima y Villa de Álvarez

---

## 1. Propuesta de Valor (Por qué paga el cliente)
Un repartidor promedio trabaja 35–48 horas semanales sin saber cuánto pierde en kilómetros vacíos ni cuánto se retiene por impuestos (10.1% con RFC vs. 36% sin RFC) y desgaste de llantas/aceite. **RutaOro** sustituye la intuición con decisiones cuantificadas:
- Identifica las **5 Horas de Oro de la semana** con mayor retorno neto libre.
- Posiciona al conductor mediante **Radar UTM-13N (`cKDTree`)** junto a **516 comercios reales** y la gasolinera más cercana.
- Simula escenarios antes de encender el motor (clima, gasolina, vehículo, desgaste por km y régimen SAT).

---

## 2. Segmentos de Clientes y Estructura de Precios (Calibrado al Mercado de Colima 2026)
> **Benchmark económico local (Colima–Villa de Álvarez, 2026):** Con salario mínimo diario de **\$315.04 MXN/día** (**\$9,582 MXN/mes**, umbral neto IMSS en plataformas donde ~15.6% logra cruzarlo), ingreso promedio de repartidor en Colima de **\$2,500–\$3,200 MXN/semana** (**\$9,900–\$11,000/mes**, rango parcial \$1,800–\$2,300/sem) y gasolina Magna estatal CNE/CRE en **\$23.80 MXN/L** (`$22.60–$23.83/L`), los planes se diseñaron simbólicos y pagables con menos de 2 entregas al mes (`docs/E0/propuesta.md`: \$30–\$50 MXN).

| Plan / Modalidad | Quién Paga | Precio | Qué Incluye | Retorno Estimado al Cliente |
|---|---|---|---|---|
| **Explorador Urbano** | Repartidores nuevos y estudiantes (Adquisición Freemium) | **\$0 MXN / mes** | Centro de comando metropolitano, clima Open-Meteo 48h, 5 corredores en mapa, verificador SHA-256 y dataset abierto CC BY-SA 4.0 | Entrada sin fricción y demostración inmediata de valor |
| **Repartidor Pro** *(Core SaaS B2C)* | Conductores y repartidores activos en Colima/VdA (~3,500+ en zona conurbada) | **\$49 MXN / mes** *(\$39/mes semestral `-20%` o \$15/semana)* | Radar OSM 516 POIs + Ruta A→B UTM-13N, Simulador 24/7 Fiscal SAT + Optimizador Inverso de Meta, matriz 7×24 y Bitácora SQLite en la nube | Ahorro combustible (`~$613/mes`) + mejor franja (`+$1,470/mes`) = **\$2,083 MXN/mes** (~**43x ROI**) |
| **Flotilla & Analítica** *(B2B)* | Cooperativas locales de motomandados y dueños de flotillas Colima/VdA | **\$149 MXN / mes** *(\$119/mes semestral `-20%` o \$45/semana; `~$9.93/u`)* | Gestión hasta 15 unidades, laboratorio estadístico completo (Holt-Winters, ANOVA 2³, PCA/MANOVA), auditoría ISO 25012 y exportación Parquet ZSTD | Reducción de combustible ocioso y estandarización de turnos |
| **Datos como Servicio / Consultoría TDL Local** | Restaurantes locales, *dark kitchens* y comercios de Colima–Villa de Álvarez | **Desde \$590 MXN / reporte o API** | Acceso API JSON curado por zona/hora y auditorías de calidad de datos ISO/IEC 25012 | Base analítica local accesible sin ingeniería propia |

---

## 3. Estructura de Costos Reales de Operación ($0 en Fase MVP)

| Concepto de Costo Operativo | Etapa MVP Actual (Semestre) | Escalado Comercial (500 usuarios Pro) | Notas Técnicas |
|---|---|---|---|
| **Fuentes de Datos (OpenStreetMap, Open-Meteo, DENUE)** | **\$0 MXN / mes** | **\$0 MXN / mes** | APIs abiertas con atribución ODbL / CC BY 4.0 y caché local |
| **Automatización ETL y CI (GitHub Actions + Python)** | **\$0 MXN / mes** | **\$0 MXN / mes** | Repositorio privado/público en capa estándar (`0 */6 * * *`) |
| **Hosting Web FastAPI + SQLite + Let's Encrypt SSL** | **\$0 MXN** *(local / demo)* | **\$220 MXN / mes** *(VPS 2 vCPU ~\$180 + Dominio .mx prorrateado ~\$40)* | Arquitectura ligera (`-47.89%` RAM en Capa Oro; sirve cientos de peticiones < 50 ms) |
| **Mantenimiento Técnico & Actualización de POIs** | Equipo fundador | **~4 horas / mes** | Pipeline automatizado `single-pass` |

---

## 4. Punto de Equilibrio (*Break-Even*) y Proyección Financiera Conservadora
- **Costo fijo comercial estimado al salir a VPS + Dominio:** **\$220 MXN / mes**.
- **Punto de equilibrio:** Con solo **5 suscriptores en Plan Repartidor Pro** (`5 × $49 = $245 MXN/mes`), la infraestructura mensual queda 100% cubierta (o `1 Flotilla + 2 Pro = $247 MXN/mes`).
- **Meta Primer Trimestre (120 usuarios Pro en Colima/VdA — ~3.4% del padrón local + 10 Flotillas locales):**  
  `120 × $49 + 10 Flotillas × $149 = $7,370 MXN / mes` recurrentes con **97.0% de margen bruto operativo**, financiando soporte local y expansión hacia Manzanillo y Tecomán.
