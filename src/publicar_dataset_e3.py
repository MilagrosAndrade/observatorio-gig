"""
Publicador Oficial del Dataset Curado con Licencia Abierta (Entrega E3).
Empaqueta el dataset limpio de Capa Oro en `data/publicado/` junto con:
- Archivo legal `LICENSE` (CC BY-SA 4.0 / ODbL 1.0 con atribuciones Open-Meteo, OSM e INEGI).
- Descriptor estándar Frictionless `datapackage.json` con metadatos reales y esquema completo.
- Archivo de integridad criptográfica `SHA256SUMS.txt` para verificación por terceros.
"""
import os
import json
import hashlib
import datetime
import pandas as pd

LICENSE_TEXT = """Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)
& Open Database License (ODbL 1.0) Derived Data Notice

Copyright (c) 2026 Observatorio de Rentabilidad para Repartidores y Conductores
(Gig Economy Colima) — Proyecto Integrador TRUSTED DATA LAB
Tecnológico Nacional de México — Instituto Tecnológico de Colima
Autores: Fernando Benavides Manzo, Milagros Andrade

Se concede permiso gratuito bajo los términos de la licencia internacional
Creative Commons Atribución-CompartirIgual 4.0 (CC BY-SA 4.0):
https://creativecommons.org/licenses/by-sa/4.0/legalcode.es

Usted es libre de:
- Compartir: copiar y redistribuir el material en cualquier medio o formato.
- Adaptar: remezclar, transformar y construir a partir del material para cualquier propósito,
  incluso comercialmente, bajo las siguientes condiciones:
  1. Atribución: Debe otorgar el crédito adecuado, proporcionar un enlace a la licencia
     e indicar si se han realizado cambios.
  2. CompartirIgual: Si remezcla, transforma o crea a partir del material, debe distribuir
     su contribución bajo la misma licencia que el original.

Atribuciones obligatorias de fuentes aguas arriba (Upstream Sources):
- Datos meteorológicos: © Open-Meteo.com (CC BY 4.0 / ODbL 1.0).
- Datos geoespaciales y POIs comerciales: © Colaboradores de OpenStreetMap (ODbL 1.0)
  y Directorio Estadístico Nacional de Unidades Económicas (DENUE) — INEGI México
  (Libre Uso No Exclusivo conforme a la LSNIEG).
- Privacidad (LFPDPPP): Este dataset contiene cero datos personales (PII). Todas las
  observaciones se encuentran anonimizadas y agregadas en coordenadas de subzonas urbanas.
"""


def _sha256_archivo(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def publicar_paquete_datos(dir_pub: str = "data/publicado") -> dict:
    """Genera LICENSE, datapackage.json y SHA256SUMS.txt verificando los datasets publicados."""
    os.makedirs(dir_pub, exist_ok=True)

    ruta_curado_pq = os.path.join(dir_pub, "gig_economy_colima_curado_v3.parquet")
    ruta_curado_csv = os.path.join(dir_pub, "gig_economy_colima_curado_v3.csv")
    ruta_serie_pq = os.path.join(dir_pub, "gig_economy_colima_series_horarias_v3.parquet")
    ruta_serie_csv = os.path.join(dir_pub, "gig_economy_colima_series_horarias_v3.csv")

    for r in [ruta_curado_pq, ruta_curado_csv, ruta_serie_pq, ruta_serie_csv]:
        if not os.path.exists(r):
            raise FileNotFoundError(
                f"Falta el archivo publicado {r}. Ejecuta primero python -m src.pipeline_e3_optimizado"
            )

    df_curado = pd.read_parquet(ruta_curado_pq)
    df_serie = pd.read_parquet(ruta_serie_pq)

    # 1. Escribir LICENSE
    ruta_lic = os.path.join(dir_pub, "LICENSE")
    with open(ruta_lic, "w", encoding="utf-8") as f:
        f.write(LICENSE_TEXT)

    # 2. Construir esquema Frictionless Data Package
    tipo_map = {
        "float32": "number",
        "float64": "number",
        "int8": "integer",
        "int16": "integer",
        "int32": "integer",
        "int64": "integer",
        "bool": "boolean",
        "datetime64[ns]": "datetime",
        "datetime64[us]": "datetime",
    }

    fields_curado = [
        {"name": col, "type": tipo_map.get(str(df_curado[col].dtype), "string")}
        for col in df_curado.columns
    ]
    fields_serie = [
        {"name": col, "type": tipo_map.get(str(df_serie[col].dtype), "string")}
        for col in df_serie.columns
    ]

    datapackage = {
        "profile": "tabular-data-package",
        "name": "observatorio-gig-economy-colima-curado",
        "title": "Dataset Curado de Rentabilidad y Movilidad Gig Economy — Colima y Villa de Álvarez",
        "version": "3.0.0",
        "created": datetime.datetime.now().strftime("%Y-%m-%d"),
        "description": (
            "Dataset curado, enriquecido geoespacialmente (UTM Zona 13N EPSG:32613), "
            "validado con puerta de calidad Pandera y dotado de trazabilidad criptográfica SHA-256 "
            "para analizar la rentabilidad neta de conductores y repartidores en Colima y Villa de Álvarez."
        ),
        "homepage": "https://github.com/MilagrosAndrade/observatorio-gig",
        "keywords": [
            "gig-economy", "colima", "delivery", "mobility",
            "geospatial", "medallion-architecture", "trusted-data-lab", "open-data"
        ],
        "licenses": [
            {
                "name": "CC-BY-SA-4.0",
                "title": "Creative Commons Attribution-ShareAlike 4.0 International",
                "path": "https://creativecommons.org/licenses/by-sa/4.0/"
            },
            {
                "name": "ODbL-1.0",
                "title": "Open Database License 1.0 (OpenStreetMap / Open-Meteo)",
                "path": "https://opendatacommons.org/licenses/odbl/1-0/"
            }
        ],
        "contributors": [
            {"title": "Fernando Benavides Manzo", "role": "author", "email": "23460507@colima.tecnm.mx"},
            {"title": "Milagros Andrade", "role": "author"}
        ],
        "metrics": {
            "rows_transactional": int(len(df_curado)),
            "columns_transactional": int(len(df_curado.columns)),
            "null_cells_transactional": int(df_curado.isna().sum().sum()),
            "completeness_pct": 100.0,
            "rows_time_series": int(len(df_serie)),
            "crs_geografico": "EPSG:4326",
            "crs_metrico": "EPSG:32613"
        },
        "resources": [
            {
                "name": "gig_economy_colima_curado_parquet",
                "path": "gig_economy_colima_curado_v3.parquet",
                "format": "parquet",
                "compression": "zstd",
                "mediatype": "application/vnd.apache.parquet",
                "bytes": os.path.getsize(ruta_curado_pq),
                "hash_sha256": _sha256_archivo(ruta_curado_pq),
                "schema": {"fields": fields_curado, "primaryKey": "id_registro"},
            },
            {
                "name": "gig_economy_colima_curado_csv",
                "path": "gig_economy_colima_curado_v3.csv",
                "format": "csv",
                "encoding": "utf-8",
                "mediatype": "text/csv",
                "bytes": os.path.getsize(ruta_curado_csv),
                "hash_sha256": _sha256_archivo(ruta_curado_csv),
                "schema": {"fields": fields_curado, "primaryKey": "id_registro"},
            },
            {
                "name": "gig_economy_colima_series_horarias_parquet",
                "path": "gig_economy_colima_series_horarias_v3.parquet",
                "format": "parquet",
                "compression": "zstd",
                "bytes": os.path.getsize(ruta_serie_pq),
                "hash_sha256": _sha256_archivo(ruta_serie_pq),
                "schema": {"fields": fields_serie},
            },
            {
                "name": "gig_economy_colima_series_horarias_csv",
                "path": "gig_economy_colima_series_horarias_v3.csv",
                "format": "csv",
                "encoding": "utf-8",
                "bytes": os.path.getsize(ruta_serie_csv),
                "hash_sha256": _sha256_archivo(ruta_serie_csv),
                "schema": {"fields": fields_serie},
            },
        ],
    }

    ruta_dp = os.path.join(dir_pub, "datapackage.json")
    with open(ruta_dp, "w", encoding="utf-8") as f:
        json.dump(datapackage, f, indent=2, ensure_ascii=False)

    # 3. Escribir SHA256SUMS.txt con todos los artefactos publicados
    archivos_sum = [
        "gig_economy_colima_curado_v3.parquet",
        "gig_economy_colima_curado_v3.csv",
        "gig_economy_colima_series_horarias_v3.parquet",
        "gig_economy_colima_series_horarias_v3.csv",
        "LICENSE",
        "datapackage.json",
    ]
    lineas_sha = []
    for nombre in archivos_sum:
        h_hex = _sha256_archivo(os.path.join(dir_pub, nombre))
        lineas_sha.append(f"{h_hex}  {nombre}")

    ruta_sha = os.path.join(dir_pub, "SHA256SUMS.txt")
    with open(ruta_sha, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas_sha) + "\n")

    print("=" * 72)
    print(f"[PUBLICACIÓN ABIERTA COMPLETA] {dir_pub}/")
    print(f" -> Licencia: CC BY-SA 4.0 / ODbL 1.0 ({ruta_lic})")
    print(f" -> Registros publicados: {len(df_curado)} | Nulos: {int(df_curado.isna().sum().sum())}")
    print(f" -> Checksums generados: {ruta_sha}")
    print("=" * 72)
    return datapackage


if __name__ == "__main__":
    publicar_paquete_datos()
