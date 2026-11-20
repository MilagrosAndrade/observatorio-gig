# Declaración de Ética y Legalidad de Datos
## Observatorio de Rentabilidad para Repartidores y Conductores (Gig Economy Colima)
### Proyecto Integrador: TRUSTED DATA LAB
**Institución:** Tecnológico Nacional de México — Instituto Tecnológico de Colima  
**Fecha:** Noviembre de 2026 | **Versión:** 2.0 (Entrega E2)  

---

## 1. Declaración de Principios Éticos
El Observatorio de Rentabilidad para Repartidores opera bajo los más altos estándares éticos en la ciencia e ingeniería de datos. El propósito exclusivo del sistema es empoderar a los trabajadores independientes de la economía de plataformas (*gig economy*) en la zona conurbada de Colima y Villa de Álvarez con información verídica, demostrable y certificada para reducir tiempos muertos y optimizar su economía familiar, sin vulnerar derechos de terceros ni saturar infraestructuras ajenas.

---

## 2. Marco Legal y Términos de Servicio por Fuente

El observatorio consume y procesa tres fuentes heterogéneas de datos, cada una sujeta a un régimen jurídico y técnico particular:

### Fuente 1: Meteorología y Clima (Open-Meteo API)
- **Base Legal de Uso:** Consumo de datos abiertos meteorológicos generados a partir de modelos públicos de reanálisis (NOAA, DWD, ECMWF).
- **Términos de Servicio (ToS):** Servicio gratuito para fines educativos, académicos y no comerciales. No requiere registro ni intercambio de llaves API propietarias.
- **Licencia de los Datos:** *Open Database License (ODbL) 1.0* y *Creative Commons Attribution 4.0 International (CC BY 4.0)*. Se otorga la atribución correspondiente en toda publicación del observatorio.
- **Análisis Técnico de Acceso:** 
  - Protocolo REST sin restricciones en `robots.txt` para endpoints de forecast.
  - Tasa de consulta limitada a un máximo de 10,000 peticiones diarias por IP (el observatorio consume 4 peticiones diarias en esquema batch de 6 horas, representando menos del 0.04% del límite permitido).

### Fuente 2: Telemetría de Movilidad y Tarifas (Gig Platforms / Tráfico)
- **Base Legal de Uso:** Principio de transparencia de precios públicos y tarifas al consumidor. El observatorio recopila multiplicadores de tarifa dinámica y tiempos de viaje visibles al usuario público.
- **Términos de Servicio y Análisis de `robots.txt`:**
  - Se implementa el módulo formal [`extractores/base.py`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/extractores/base.py) que lee e interpreta dinámicamente el archivo `robots.txt` del dominio destino con `urllib.robotparser`.
  - **Identificación Honesta:** Se declara obligatoriamente la cabecera HTTP:  
    `User-Agent: TDL-Observatorio/1.0 (proyecto academico; contacto: 23460507@colima.tecnm.mx)`.
  - **Cortesía y Prevención de Denegación de Servicio (DoS):** Se respeta un intervalo de espera (*crawl delay*) mínimo de 1.5 a 2.0 segundos entre solicitudes sucesivas hacia el mismo host.
  - **Backoff Exponencial:** Ante cualquier código HTTP 429 (*Too Many Requests*) o 5xx, el extractor duplica progresivamente el tiempo de espera antes de reintentar, evitando sobrecargar los servidores.
  - **Regla Innegociable:** Si un endpoint o sitio prohíbe explícitamente el scraping en su `robots.txt` o términos contractuales, el observatorio **no realiza scraping** y recurre a conjuntos de datos abiertos homologados o APIs oficiales autorizadas.

### Fuente 3: Establecimientos Comerciales y Puntos de Interés (OpenStreetMap & DENUE INEGI)
- **Base Legal de Uso:** Información geográfica y de unidades económicas de dominio público provista por el Directorio Estadístico Nacional de Unidades Económicas (DENUE - INEGI) bajo la Ley del Sistema Nacional de Información Estadística y Geográfica (LSNIEG), y datos colaborativos abiertos de OpenStreetMap.
- **Términos de Servicio:** Consumo mediante la Overpass API respetando la política de uso razonable (*Fair Use Policy*).
- **Licencia de los Datos:** *Open Database License (ODbL)* para OpenStreetMap y *Libre Uso No Exclusivo* del INEGI para investigación académica y desarrollo tecnológico.
- **Atribución:** © Colaboradores de OpenStreetMap (ODbL) e Instituto Nacional de Estadística y Geografía (INEGI).

---

## 3. Privacidad y Protección de Datos Personales (LFPDPPP)

En estricto cumplimiento con la **Ley Federal de Protección de Datos Personales en Posesión de los Particulares (LFPDPPP)** y las directrices internacionales del RGPD/GDPR:

1. **Principio de Cero Datos Personales:**  
   El observatorio **NO recolecta, almacena, indexa ni procesa datos personales directos ni indirectos** de personas físicas. No se almacenan:
   - Nombres ni apellidos de repartidores, conductores o usuarios de plataformas.
   - Números de teléfono celular, correos electrónicos ni identificadores de cuenta.
   - Placas vehiculares, números de serie ni identificadores de dispositivos (IMEI/UUID).
2. **Anonimización y Agregación en el Borde (Edge Cleansing):**  
   Cualquier dato proveniente de telemetría de campo es agregado a nivel macroespacial (polígonos de zonas metropolitanas) y temporal (bloques horarios de 60 minutos). Las coordenadas individuales exactas se utilizan exclusivamente para determinar distancias al clúster comercial más cercano y no se publican a nivel de domicilio particular.

---

## 4. Identificación y Mitigación de Sesgos Algorítmicos

Todo sistema analítico entrenado con datos del mundo real está expuesto a sesgos sistémicos. El observatorio identifica y mitiga formalmente los siguientes cuatro sesgos:

| Sesgo Identificado | Causa Raíz en el Entorno | Impacto Potencial en el Repartidor | Estrategia de Mitigación Implementada |
|---|---|---|---|
| **Sesgo de Selección Temporal (Nocturno / Clima)** | Durante tormentas o madrugadas disminuye la cantidad de repartidores activos que reportan datos. | Sobreestimar la facilidad de encontrar viajes en horarios con escasa demanda real. | Ponderación de la muestra mediante factores de corrección por tasa de rechazo y análisis explícito de valores faltantes condicionados (MAR/MNAR). |
| **Sesgo de Centralismo Espacial** | Mayor concentración de transacciones en zonas comerciales consolidadas (Tercer Anillo y Centro) frente a la periferia de Villa de Álvarez. | Recomendar únicamente zonas céntricas, saturando el mercado y aumentando la competencia entre conductores. | Normalización territorial con métricas de ganancia neta por kilómetro recorrido ($\$ \text{MXN/km}$) en lugar de ganancias absolutas por viaje. |
| **Sesgo de Plataforma Dominante** | Uber cuenta con mayor cuota de mercado en Colima que DiDi o Mercado Libre Extra. | Favorecer a una plataforma sobre otra en las recomendaciones de ganancia bruta sin considerar las tasas de comisión diferenciales. | Descuento riguroso de las comisiones efectivas de cada plataforma ($25\% - 30\%$) y costos de combustible calculados a $\$2.85 \text{ MXN/km}$ para evaluar únicamente la **ganancia neta real en el bolsillo**. |
| **Sesgo de Atípicos Extremos** | Un viaje con tarifa $4.5\times$ durante un evento extraordinario puede distorsionar las estimaciones medias. | Expectativas irreales de ingreso horario para el trabajador. | Uso de **estimadores robustos** (mediana, MAD y rango intercuartílico IQR) y etiquetado con la bandera `flag_atipico_negocio = 1` para no inflar las proyecciones base. |

---

## 5. Gobernanza y Reproducibilidad
- **Trazabilidad Criptográfica:** Cada fila de la Capa Oro cuenta con su firma SHA-256 (`linaje_checksum_sha256`) y referencia al archivo crudo en Capa Bronce, garantizando que los datos no han sido alterados para forzar conclusiones premeditadas.
- **Acceso Abierto y Transparencia:** El código fuente del pipeline es 100% auditable y reproducible mediante el comando `python -m pytest tests/ -v`, asegurando que cualquier auditor, docente o ciudadano pueda clonar el repositorio y obtener idénticos resultados.
