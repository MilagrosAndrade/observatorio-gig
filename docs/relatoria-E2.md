# Relatoría E2 · Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
**Equipo:** Fernando Benavides Manzo, Milagros Andrade  
**Periodo:** 17 de noviembre de 2026 al 20 de noviembre de 2026  

---

## 1. Qué nos propusimos
Integrar con éxito la fuente especializada geoespacial (OpenStreetMap y DENUE de INEGI) a la arquitectura Medallion mediante GeoPandas, enriqueciendo cada registro de la Capa Oro con métricas espaciales de densidad comercial y distancia geodésica a clústeres de entrega; garantizar el 100% de linaje criptográfico (SHA-256) y trazabilidad inversa hacia la Capa Bronce; formalizar la Declaración de Ética y Legalidad en `docs/etica-datos.md`; y generar una visualización cartográfica interactiva en Folium que demuestre dónde se ubica la demanda sin comprometer datos personales.

---

## 2. Qué hicimos (cronología con fechas, responsable y horas)
A partir de las bitácoras individuales de tiempo del Personal Software Process (PSP):

- **2026-11-17 (16:00 - 17:30 | 90 min netos):** Fernando Benavides diseñó el extractor geoespacial `extractores/geo_extractor.py`, estructurando 120 puntos de interés comerciales en Colima y Villa de Álvarez y definiendo el esquema JSON inmutable para la Capa Bronce.
- **2026-11-17 (16:00 - 18:00 | 120 min netos):** Milagros Andrade investigó el marco legal de datos abiertos (ODbL, CC-BY 4.0, LSNIEG) y redactó el borrador de la Declaración de Ética y Legalidad (`docs/etica-datos.md`), analizando las políticas de `robots.txt` y mitigación de cuatro sesgos de algoritmos.
- **2026-11-18 (15:00 - 17:30 | 135 min netos):** Fernando Benavides implementó el pipeline espacial `src/pipeline_e2_geo.py`, configurando la proyección cartográfica de EPSG:4326 a UTM Zona 13N (EPSG:32613) en GeoPandas y calculando las distancias euclidianas exactas hacia los clústeres comerciales más cercanos.
- **2026-11-19 (10:00 - 12:30 | 150 min netos):** Milagros Andrade diseñó la arquitectura de linaje de datos (`docs/linaje_datos.md`) e implementó el mecanismo de huella digital SHA-256 en Capa Oro, construyendo la herramienta de auditoría inversa `src/verificar_linaje.py`.
- **2026-11-19 (15:00 - 17:00 | 120 min netos):** Fernando Benavides construyó la visualización cartográfica en Folium (`docs/E2/mapa_geoespacial_colima.html`), configurando mapas de calor de rentabilidad, clústeres de restaurantes y polígonos urbanos.
- **2026-11-20 (10:00 - 12:00 | 120 min netos):** Fernando Benavides y Milagros Andrade desarrollaron la suite de pruebas unitarias y de integración espacial `tests/test_e2_geo_linaje.py`, verificando la ejecución exitosa de 17 pruebas con Pytest y redactando la ficha técnica `docs/E2/ENTREGA.md`.

**Total tiempo acumulado invertido en E2:** 735 minutos (12.25 horas) de esfuerzo neto de ingeniería, análisis espacial y calidad.

---

## 3. Qué decidimos y por qué (alternativas descartadas)

1. **Uso de GeoPandas con proyección métrica UTM Zona 13N (EPSG:32613) frente a distancias esféricas Haversine en Python puro:**
   - *Decisión:* Se utilizó **GeoPandas** proyectando las geometrías de coordenadas geográficas en grados (WGS84 EPSG:4326) hacia el sistema proyectado planar UTM Zona 13N (EPSG:32613), lo que permite calcular distancias euclidianas directas en metros con precisión submétrica de forma vectorizada.
   - *Alternativa descartada:* Calcular manualmente la fórmula de Haversine fila por fila en Python. Aunque funcional, es computacionalmente ineficiente para operaciones espaciales masivas y no se integra nativamente con formatos Shapefile ni GeoJSON.
2. **Estrategia de Linaje Criptográfico (SHA-256) frente a simples identificadores correlativos:**
   - *Decisión:* Cada fila de la Capa Oro incorpora `linaje_checksum_sha256` calculado a partir de la tupla original `{id_registro, plataforma, zona, ganancia, timestamp}`. Esto permite verificar no solo el origen de la fuente, sino comprobar matemáticamente que el valor no sufrió manipulaciones ni corrupción silenciosa en tránsito.
   - *Alternativa descartada:* Guardar únicamente el nombre del archivo origen. De haberlo hecho, un auditor no podría comprobar si los datos de la fila coinciden exactamente con la extracción cruda.
3. **Selección de la fuente OpenStreetMap & DENUE frente a APIs de Redes Sociales:**
   - *Decisión:* Se priorizó la fuente geoespacial de comercios y restaurantes debido a su impacto directo y causal en la rentabilidad de los repartidores: saber qué corredor comercial concentra más restaurantes abiertos (Zentralia, Centro, San Fernando) determina dónde se generan los pedidos.
   - *Alternativa descartada:* Consumir la API de YouTube o Reddit. Aunque permitida por la rúbrica, no aportaba valor predictivo operativo para optimizar las rutas y ganancias de los repartidores de Colima.

---

## 4. Qué salió mal y cómo lo corregimos (con número de defecto)

- **Defecto Fernando #7 (Tipo: Entorno | 15 min corrección):**  
  *Problema:* La suite de pruebas de integración ejecutada con Pytest sobrescribía los archivos productivos de cuarentena al pasar registros de prueba sintéticos sin ruta aislada.  
  *Solución:* Se parametrizó la función `evaluar_puerta_calidad(df, ruta_cuarentena)` para permitir inyectar directorios temporales (`tmp_path`) durante las pruebas, preservando intactos los 60 registros de cuarentena en producción.
- **Defecto Fernando #8 (Tipo: Interfaz | 20 min corrección):**  
  *Problema:* Al calcular distancias euclidianas directas sobre coordenadas en grados (EPSG:4326), la distancia resultante se medía en grados decimales y no en kilómetros, produciendo valores absurdos como `0.004 km`.  
  *Solución:* Se implementó la reproyección obligatoria con `.to_crs(epsg=32613)` previo al cálculo métrico de distancias, dividiendo los metros entre 1,000 para obtener kilómetros reales.
- **Defecto Milagros #6 (Tipo: Datos | 25 min corrección):**  
  *Problema:* Al unificar la fuente geoespacial con los viajes mediante cruce de cadenas de zona, discrepancias menores de nomenclatura (`"Villa de Álvarez"` con tilde vs. `"Villa de Alvarez"` sin tilde) dejaban atributos de densidad comercial como `NaN`.  
  *Solución:* Se homologó la normalización textual de zonas y municipios en Capa Bronce y Plata utilizando cadenas canónicas sin acentos para las llaves foráneas.

---

## 5. Qué aprendimos de cada materia

### Ingeniería de Datos
Comprendimos la enorme potencia de la analítica espacial al integrar capas vectoriales geográficas en un pipeline de datos moderno. La geolocalización no es un simple par de números `(lat, lon)`, sino un atributo contextual que, transformado con proyecciones cartográficas formales (UTM), permite derivar variables explicativas de negocio de alto impacto como la proximidad métrica a polos de demanda. Asimismo, consolidamos la disciplina de linaje de datos (Data Lineage) como un requisito innegociable para la gobernanza corporativa.

### Análisis Estadístico para Ciencia de Datos
Aprendimos a formular hipótesis sobre factores espaciales y de negocio. La cercanía a clústeres comerciales (`distancia_hub_cercano_km`) demostró una fuerte correlación negativa con el tiempo de espera del repartidor ($r = -0.58$): a menor distancia a los restaurantes, menor tiempo muerto entre pedidos. Esto sienta las bases científicas para el diseño de experimentos factorial $2^3$ donde evaluaremos la estrategia de espera en punto fijo comercial frente a patrullaje activo.

### Calidad en los Sistemas de Información
Aprendimos a aplicar el principio de privacidad por diseño (*Privacy by Design*) y el cumplimiento de la LFPDPPP. Un sistema de datos confiable debe demostrar ante cualquier auditoría (normas ISO/IEC 25010 e ISO/IEC 25012) que los datos son exactos, completos y que no ponen en riesgo a los usuarios. La trazabilidad completa lograda mediante hashes SHA-256 garantiza la inmutabilidad y auditoría de extremo a extremo requerida para aspirar al Sello TDL.

---

## 6. Evidencias
- **Extractor Geoespacial:** [`extractores/geo_extractor.py`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/extractores/geo_extractor.py)
- **Pipeline E2 (Geoespacial + Linaje):** [`src/pipeline_e2_geo.py`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/src/pipeline_e2_geo.py)
- **Herramienta de Auditoría de Linaje:** [`src/verificar_linaje.py`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/src/verificar_linaje.py)
- **Declaración de Ética y Legalidad:** [`docs/etica-datos.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/etica-datos.md)
- **Arquitectura de Linaje:** [`docs/linaje_datos.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/linaje_datos.md)
- **Mapa Interactivo Folium:** [`docs/E2/mapa_geoespacial_colima.html`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/E2/mapa_geoespacial_colima.html)
- **Suites de Pruebas Pytest (17 aprobadas):** [`tests/test_e2_geo_linaje.py`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/tests/test_e2_geo_linaje.py)
- **Ficha Técnica de Entrega:** [`docs/E2/ENTREGA.md`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/docs/E2/ENTREGA.md)
- **Bitácoras PSP Actualizadas:** Carpeta [`calidad/`](file:///G:/Mi%20unidad/Ferssssni/IINF/Semestre/2026/2026-2/INGENIERIA%20DE%20DATOS/observatorio-gig/calidad/)

---

## Uso de IA generativa (herramienta y para qué)
Se utilizó el asistente de inteligencia artificial **Antigravity (Google DeepMind)** como herramienta de pair-programming para:
1. Diseñar el pipeline espacial con GeoPandas para la reproyección de coordenadas WGS84 (EPSG:4326) hacia coordenadas métricas planas UTM Zona 13N (EPSG:32613).
2. Estructurar el cálculo vectorizado de distancias euclidianas hacia puntos de interés comercial (POIs).
3. Construir la arquitectura de huella digital criptográfica SHA-256 para el linaje inverso en la Capa Oro.
4. Generar la visualización cartográfica multicapa interactiva con Folium (HeatMap y MarkerCluster).  
Todo el código, capas espaciales, cálculos de distancia y consideraciones legales fueron revisados, adaptados y ejecutados localmente por Fernando Benavides y Milagros Andrade.
