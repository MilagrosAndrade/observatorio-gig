# Arquitectura de Linaje y Trazabilidad de Datos (Data Lineage)
## Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
### Proyecto Integrador: TRUSTED DATA LAB
**Norma de Referencia:** ISO/IEC 25012 (Calidad de Datos - Trazabilidad y Credibilidad)  
**Fecha:** Noviembre de 2026 | **Versión:** 1.0 (Entrega E2)  

---

## 1. Diagrama de Linaje Medallion de Extremo a Extremo

```mermaid
flowchart TD
    subgraph Fuentes["FUENTES EXTERNAS (Cost $0)"]
        F1["Open-Meteo REST API\n(Clima Horario Colima)"]
        F2["Telemetría de Movilidad\n(Viajes y Tarifas Dinámicas)"]
        F3["OpenStreetMap / DENUE\n(POIs Comerciales & Hubs)"]
    end

    subgraph Bronce["CAPA BRONCE (data/bronze/) - Datos Crudos Inmutables"]
        B1["clima_colima_raw.json\n(408 periodos horarios)"]
        B2["gig_viajes_raw.csv\n(450 transacciones crudas)"]
        B3["geo_establecimientos_colima_raw.json\n(120 POIs comerciales)"]
    end

    subgraph Puerta["PUERTA DE CALIDAD (src/pipeline_e1.py)"]
        PQ["Validación Pandera DataFrameSchema\nReglas de negocio y rangos válidos"]
        Q["data/cuarentena/\n(60 registros no conformes aislados)"]
    end

    subgraph Plata["CAPA PLATA (data/plata/) - Limpios & Enriquecidos"]
        P1["gig_observatorio_plata.parquet\n- Imputación MCAR/MAR/MNAR\n- Detección IQR y MAD\n- Unión espacial GeoPandas\n- Inyección de huella SHA-256"]
    end

    subgraph Oro["CAPA ORO (data/oro/) - Certificados para Modelos"]
        O1["gig_observatorio_oro.parquet\n(Transaccional completo + Linaje)"]
        O2["gig_observatorio_serie_oro.parquet\n(Serie temporal continua agregada)"]
        O3["pronostico_e1.parquet\n(Proyecciones Holt-Winters a 24h)"]
    end

    subgraph Consumo["PRODUCTOS DE CONSUMO Y AUDITORÍA"]
        C1["docs/E2/mapa_geoespacial_colima.html\n(Visualización cartográfica interactiva)"]
        C2["src/verificar_linaje.py\n(Herramienta de auditoría inversa)"]
        C3["tests/test_e2_geo_linaje.py\n(Pruebas de verificación de linaje)"]
    end

    F1 --> B1
    F2 --> B2
    F3 --> B3

    B1 --> PQ
    B2 --> PQ
    PQ -- Fallos de Calidad --> Q
    PQ -- Registros Conformes --> P1
    B3 --> P1

    P1 --> O1
    P1 --> O2
    O2 --> O3

    O1 --> C1
    O1 --> C2
    O1 --> C3
```

---

## 2. Metadatos de Linaje en cada Registro de Capa Oro

Cada registro transaccional en `data/oro/gig_observatorio_oro.parquet` cuenta con 4 atributos de trazabilidad auditables:

| Atributo de Linaje | Tipo | Descripción | Ejemplo de Valor Real |
|---|---|---|---|
| `linaje_fuente_bronce` | String | Identificador URI de los archivos crudos en Capa Bronce que originaron el dato | `data/bronze/gig_viajes_raw.csv#REG-GIG-0001;clima_colima_raw.json#2026-10-26 07:00:00;geo_establecimientos_colima_raw.json` |
| `linaje_fecha_ingesta` | DateTime (ISO) | Timestamp exacto de cuando la fuente cruda fue capturada | `2026-10-26 07:10:00` |
| `linaje_pipeline_version` | String | Versión y firma del pipeline que realizó las transformaciones y puertas de calidad | `ETL_v2.0_E2_GeoLinaje` |
| `linaje_checksum_sha256` | String (Hash) | Huella digital criptográfica SHA-256 calculada a partir de los datos crudos originales | `55faef1e0dde7da2a4b9d0993e17eab39a17d4bd2df30f35502adf4e1dd64d79` |

---

## 3. Instrucciones de Auditoría Inversa con la CLI

Cualquier evaluador o docente puede auditar el linaje de los datos ejecutando:

```bash
# 1. Auditoría global de la Capa Oro
python src/verificar_linaje.py --audit

# 2. Rastrear un registro específico hasta su origen crudo
python src/verificar_linaje.py REG-GIG-0042
```
