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

## 2. Segmentos de Clientes y Estructura de Precios

| Plan / Modalidad | Quién Paga | Precio | Qué Incluye | Retorno Estimado al Cliente |
|---|---|---|---|---|
| **Explorador Urbano** | Repartidores nuevos y estudiantes (Adquisición Freemium) | **$0 MXN / mes** | Centro de comando metropolitano, clima Open-Meteo 48h, 5 corredores en mapa, verificador SHA-256 y dataset abierto CC BY-SA 4.0 | Entrada sin fricción y demostración inmediata de valor |
| **Repartidor Pro** *(Core SaaS B2C)* | Conductores y repartidores activos en Colima/VdA (~3,500+ en zona conurbada) | **$149 MXN / mes** *(\$119 semestral o \$49/semana)* | Radar OSM 516 POIs + Ruta A→B UTM-13N, Simulador 24/7 Fiscal SAT + Optimizador Inverso de Meta, matriz 7×24 y Bitácora SQLite en la nube | Ahorro proyectado + ingreso pico > **\$2,700 MXN/mes** (~**18x–19x ROI** sobre la suscripción) |
| **Flotilla & Analítica** *(B2B)* | Cooperativas de reparto, dueños de flotillas de motos/autos y analistas urbanos | **$299 MXN / mes** | Gestión hasta 15 unidades, laboratorio estadístico completo (Holt-Winters, ANOVA 2³, PCA/MANOVA), auditoría ISO 25012 y exportación Parquet ZSTD | Reducción de combustible ocioso y estandarización de turnos |
| **Datos como Servicio / Consultoría TDL** | Restaurantes fantasma (*dark kitchens*), desarrolladores locales y aseguradoras | **Desde \$1,800 MXN / reporte o API** | Acceso API JSON curado por zona/hora y auditorías de calidad de datos ISO/IEC 25012 | Base analítica lista sin costo de ingeniería propia |

---

## 3. Estructura de Costos Reales de Operación ($0 en Fase MVP)

| Concepto de Costo Operativo | Etapa MVP Actual (Semestre) | Escalado Comercial (500 usuarios Pro) | Notas Técnicas |
|---|---|---|---|
| **Fuentes de Datos (OpenStreetMap, Open-Meteo, DENUE)** | **$0 MXN / mes** | **$0 MXN / mes** | APIs abiertas con atribución ODbL / CC BY 4.0 y caché local |
| **Automatización ETL y CI (GitHub Actions + Python)** | **$0 MXN / mes** | **$0 MXN / mes** | Repositorio privado/público en capa estándar (`0 */6 * * *`) |
| **Hosting Web FastAPI + SQLite + Let's Encrypt SSL** | **$0 MXN** *(local / demo)* | **\$220 MXN / mes** *(VPS 2 vCPU + Dominio .mx amortizado)* | Arquitectura ligera (`-47.89%` RAM en Capa Oro; sirve cientos de peticiones < 50 ms) |
| **Mantenimiento Técnico & Actualización de POIs** | Equipo fundador | **~4 horas / mes** | Pipeline automatizado `single-pass` |

---

## 4. Punto de Equilibrio (*Break-Even*) y Proyección Financiera Conservadora
- **Costo fijo comercial estimado al salir a VPS + Dominio:** **\$350 MXN / mes**.
- **Punto de equilibrio:** Con solo **3 suscriptores en Plan Repartidor Pro** (`3 × $149 = $447 MXN`), la infraestructura mensual queda 100% cubierta.
- **Meta Primer Trimestre (120 usuarios Pro en Colima/VdA — ~3.4% del padrón local):**  
  `120 × $149 + 10 Flotillas × $299 = $20,870 MXN / mes` con margen bruto operativo superior al **97%**, financiando soporte local y expansión hacia Manzanillo y Tecomán.
