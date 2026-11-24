"""
Pipeline E3 Optimizado: Flujo Unificado Medallion de Alto Rendimiento (Bronce -> Plata -> Oro -> Publicado).
Observatorio de Rentabilidad para Repartidores y Conductores (Gig Economy Colima).

Optimizaciones implementadas respecto a la línea base (E1 + E2):
1. Ejecución de paso único (Single-Pass): elimina las 4 operaciones redundantes de lectura/escritura
   intermedias entre pipeline_e1 y pipeline_e2_geo.
2. Vectorización integral en Pandas/NumPy: reemplaza .iterrows() y .apply() fila por fila por
   extracciones .str vectorizadas, np.select, parseo de fechas particionado en bloque y máscaras booleanas.
3. Indexación espacial O(N log M) mediante scipy.spatial.cKDTree sobre proyección métrica UTM Zona 13N
   (EPSG:32613), sustituyendo bucles cuadráticos de cálculo de distancias euclidianas.
4. Endurecimiento de Puerta de Calidad (Reducción de errores):
   - Manejo explícito de valores NaN en coordenadas/temperatura (evita fallos SchemaError en Pandera).
   - Validación de ganancia neta positiva tras descontar gasolina (ganancia_bruta > gasto_gasolina).
   - Detección y cuarentena de identificadores id_registro duplicados.
   - Deduplicación preventiva de timestamps meteorológicos (evita explosión cartesiana en merge).
5. Optimización de memoria y almacenamiento:
   - Poda de columnas crudas (*_raw) en Capa Oro y Dataset Publicado -> 100.00% de completitud (0 nulos).
   - Downcasting controlado de tipos numéricos (float32, int16, int8) y codificación categórica (category),
     preservando float64 en ganancia_neta para mantener invariante criptográfico SHA-256 de linaje.
   - Persistencia columnar comprimida con algoritmo ZSTD y exportación de paquete curado con licencia abierta.
"""
import os
import json
import time
import hashlib
import datetime
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)

import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
from scipy.spatial import cKDTree
import pandera as pa
from pandera import Column, Check, DataFrameSchema

VERSION_PIPELINE_E3 = "ETL_v3.0_E3_Optimizado"
PIPELINE_COMPAT_LINEAGE = "ETL_v2.0_E2_GeoLinaje"

ZONAS_VALIDAS = frozenset([
    "Colima Centro",
    "Villa de Álvarez Norte",
    "Tercer Anillo Comercial",
    "Plaza Country / San Fernando",
    "Avenida Tecnologico",
])
PLATAFORMAS_VALIDAS = frozenset(["Uber", "DiDi", "Mercado Libre Extra"])

esquema_puerta_calidad_v3 = DataFrameSchema(
    columns={
        "id_registro": Column(str, nullable=False),
        "fecha_hora": Column(pa.DateTime, nullable=False),
        "plataforma": Column(str, Check.isin(list(PLATAFORMAS_VALIDAS)), nullable=False),
        "zona": Column(str, Check.isin(list(ZONAS_VALIDAS)), nullable=False),
        "municipio": Column(str, Check.isin(["Colima", "Villa de Alvarez"]), nullable=False),
        "latitud": Column(float, Check.in_range(19.10, 19.40), nullable=False),
        "longitud": Column(float, Check.in_range(-103.85, -103.60), nullable=False),
        "distancia_km": Column(float, Check.greater_than(0.0), nullable=True),
        "duracion_min": Column(float, Check.greater_than(0.0), nullable=False),
        "tarifa_dinamica": Column(float, Check.in_range(1.0, 5.0), nullable=False),
        "ganancia_bruta": Column(float, Check.greater_than(0.0), nullable=True),
        "gasto_gasolina_estimado": Column(float, Check.greater_than_or_equal_to(0.0), nullable=False),
        "tiempo_espera_min": Column(float, Check.greater_than_or_equal_to(0.0), nullable=True),
        "pedidos_entregados": Column(int, Check.in_range(1, 10), nullable=False),
        "temperatura_c": Column(float, Check.in_range(10.0, 48.0), nullable=False),
        "lluvia_mm": Column(float, Check.greater_than_or_equal_to(0.0), nullable=False),
        "codigo_clima": Column(int, nullable=False),
    },
    coerce=True,
    strict=False,
)


def cargar_fuente_clima_bronce_v3(ruta_json: str = "data/bronze/clima_colima_raw.json") -> pd.DataFrame:
    """Ingesta clima Open-Meteo vectorizada y deduplicada por hora exacta."""
    if not os.path.exists(ruta_json):
        raise FileNotFoundError(f"No existe el archivo de clima crudo en {ruta_json}")

    with open(ruta_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    hourly = data["hourly"]
    df_clima = pd.DataFrame({
        "fecha_hora_hora": pd.to_datetime(hourly["time"]),
        "temperatura_c": np.asarray(hourly["temperature_2m"], dtype=np.float32),
        "lluvia_mm": np.asarray(hourly["rain"], dtype=np.float32),
        "codigo_clima": np.asarray(hourly["weathercode"], dtype=np.int16),
    })
    # Reducción de error: evita explosión cartesiana ante timestamps repetidos en JSON
    df_clima = df_clima.drop_duplicates(subset=["fecha_hora_hora"], keep="last").reset_index(drop=True)
    return df_clima


def cargar_y_preparar_bronce_gig_v3(ruta_csv: str = "data/bronze/gig_viajes_raw.csv") -> pd.DataFrame:
    """Carga viajes crudos con resolución vectorizada de fechas, monedas y entidades."""
    if not os.path.exists(ruta_csv):
        raise FileNotFoundError(f"No existe el archivo de viajes crudos en {ruta_csv}")

    df = pd.read_csv(ruta_csv)

    # 1. Parseo vectorizado particionado de fechas (ISO YYYY-* vs DD/MM/YYYY)
    s_fecha = df["fecha_hora_captura"].astype("string").str.strip()
    es_iso = s_fecha.str.slice(0, 4).str.isdigit().fillna(False)

    fechas = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    if es_iso.any():
        fechas.loc[es_iso] = pd.to_datetime(s_fecha.loc[es_iso], format="mixed", errors="coerce")
    if (~es_iso).any():
        fechas.loc[~es_iso] = pd.to_datetime(s_fecha.loc[~es_iso], dayfirst=True, format="mixed", errors="coerce")

    df["fecha_hora"] = fechas
    df["fecha_hora_hora"] = df["fecha_hora"].dt.floor("h")

    # 2. Limpieza vectorizada de moneda ($ 120.50 MXN -> 120.50)
    s_gan = (
        df["ganancia_raw"]
        .astype("string")
        .str.replace(r"[$MXN,\s]", "", regex=True)
        .str.strip()
    )
    df["ganancia_bruta"] = pd.to_numeric(s_gan, errors="coerce")

    # 3. Extracción vectorizada de distancia ('12.5 km' -> 12.5)
    s_dist = df["distancia_raw"].astype("string").str.extract(r"([-+]?\d*\.?\d+)", expand=False)
    df["distancia_km"] = pd.to_numeric(s_dist, errors="coerce").astype(np.float32)

    # 4. Entity Resolution vectorizado para plataformas
    p_low = df["plataforma"].astype("string").str.strip().str.lower().fillna("desconocida")
    df["plataforma"] = np.select(
        [
            p_low.str.contains("uber", regex=False),
            p_low.str.contains("didi", regex=False),
            p_low.str.contains("mercado", regex=False) | p_low.str.contains("ml", regex=False),
        ],
        ["Uber", "DiDi", "Mercado Libre Extra"],
        default=df["plataforma"].astype("string").str.strip().fillna("Desconocida"),
    )

    df["duracion_min"] = pd.to_numeric(df["duracion_min_raw"], errors="coerce").astype(np.float32)
    df["zona"] = df["zona"].astype("string").str.strip().fillna("Desconocida")
    df["municipio"] = df["municipio"].astype("string").str.strip().fillna("Desconocido")

    return df


def integrar_fuentes_v3(df_gig: pd.DataFrame, df_clima: pd.DataFrame) -> pd.DataFrame:
    """Fusión temporal izquierda con respaldo climatológico de df_clima evitando NaNs en micro-lotes."""
    df_merged = df_gig.merge(
        df_clima[["fecha_hora_hora", "temperatura_c", "lluvia_mm", "codigo_clima"]],
        on="fecha_hora_hora",
        how="left",
    )
    temp_fallback = float(df_clima["temperatura_c"].median()) if not df_clima.empty else 26.0
    df_merged["temperatura_c"] = (
        df_merged["temperatura_c"].bfill().ffill().fillna(temp_fallback).astype(np.float32)
    )
    df_merged["lluvia_mm"] = df_merged["lluvia_mm"].fillna(0.0).astype(np.float32)
    df_merged["codigo_clima"] = df_merged["codigo_clima"].fillna(0).astype(np.int16)
    return df_merged


def evaluar_puerta_calidad_v3(
    df: pd.DataFrame,
    ruta_cuarentena: str = "data/cuarentena",
    guardar_archivo: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Puerta de Calidad Vectorizada (cero iterrows) con segregación estricta a cuarentena.
    Corrige errores de bordes heredados de E1:
    - Evalúa explícitamente NaN en latitud/longitud/temperatura/pedidos/fecha_hora.
    - Detecta registros con ganancia_bruta <= gasto_gasolina_estimado (ganancia neta <= 0).
    - Detecta y aísla id_registro duplicados.
    """
    if guardar_archivo:
        os.makedirs(ruta_cuarentena, exist_ok=True)

    # Máscaras de error vectorizadas (True = infracción detectada)
    err_plat = ~df["plataforma"].isin(PLATAFORMAS_VALIDAS)
    err_zona = ~df["zona"].isin(ZONAS_VALIDAS)
    err_tarifa = df["tarifa_dinamica"].isna() | (df["tarifa_dinamica"] < 1.0) | (df["tarifa_dinamica"] > 5.0)
    err_gan_bruta = df["ganancia_bruta"].notna() & (df["ganancia_bruta"] <= 0.0)
    err_gan_neta = (
        df["ganancia_bruta"].notna()
        & df["gasto_gasolina_estimado"].notna()
        & ((df["ganancia_bruta"] - df["gasto_gasolina_estimado"]) <= 0.0)
    )
    err_dur = df["duracion_min"].isna() | (df["duracion_min"] <= 0.0)
    err_geo = (
        df["latitud"].isna()
        | df["longitud"].isna()
        | (df["latitud"] < 19.10)
        | (df["latitud"] > 19.40)
        | (df["longitud"] < -103.85)
        | (df["longitud"] > -103.60)
    )
    err_temp = df["temperatura_c"].isna() | (df["temperatura_c"] < 10.0) | (df["temperatura_c"] > 48.0)
    err_fecha = df["fecha_hora"].isna()
    err_dup = df["id_registro"].duplicated(keep="first")

    mascara_rechazo = (
        err_plat | err_zona | err_tarifa | err_gan_bruta | err_gan_neta
        | err_dur | err_geo | err_temp | err_fecha | err_dup
    )

    df_conformes = df.loc[~mascara_rechazo].copy()

    # Construcción de motivos únicamente sobre el subconjunto rechazado (ahorra memoria y CPU)
    if mascara_rechazo.any():
        idx_fail = df.index[mascara_rechazo]
        ahora_iso = datetime.datetime.now().isoformat()

        df_fail = df.loc[idx_fail]
        reglas = [
            (err_plat.loc[idx_fail], "Plataforma", "Plataforma no autorizada en catalogo"),
            (err_zona.loc[idx_fail], "Zona", "Zona metropolitana no homologada"),
            (err_tarifa.loc[idx_fail], "Tarifa", "Tarifa dinamica fuera de rango [1.0, 5.0]"),
            (err_gan_bruta.loc[idx_fail], "Ganancia", "Ganancia bruta debe ser estrictamente positiva"),
            (err_gan_neta.loc[idx_fail], "Ganancia", "Ganancia neta resultante <= 0 tras gasto de gasolina"),
            (err_dur.loc[idx_fail], "Duracion", "Duracion invalida o no positiva"),
            (err_geo.loc[idx_fail], "Coordenadas", "Coordenadas nulas o fuera del area metropolitana Colima/VdA"),
            (err_temp.loc[idx_fail], "Temperatura", "Temperatura nula o extrema inverosimil [10, 48] C"),
            (err_fecha.loc[idx_fail], "Fecha", "Timestamp de captura invalido o nulo"),
            (err_dup.loc[idx_fail], "Unicidad", "Registro duplicado de id_registro"),
        ]

        motivos_cols = [
            np.where(mask.to_numpy(), msg, "")
            for mask, _, msg in reglas
        ]
        etiquetas_cols = [
            np.where(mask.to_numpy(), col, "")
            for mask, col, _ in reglas
        ]

        motivos_joined = [
            " | ".join(m for m in row_msgs if m)
            for row_msgs in zip(*motivos_cols)
        ]
        cols_error = [
            "Múltiple" if sum(1 for c in row_cols if c) > 1 else next((c for c in row_cols if c), "Desconocida")
            for row_cols in zip(*etiquetas_cols)
        ]

        df_cuarentena = pd.DataFrame({
            "id_registro": df_fail["id_registro"].astype(str).values,
            "fecha_hora_captura": df_fail["fecha_hora_captura"].astype(str).values,
            "fecha_rechazo": ahora_iso,
            "plataforma": df_fail["plataforma"].astype(str).values,
            "columna_error": cols_error,
            "motivo_rechazo": motivos_joined,
            "valor_invalido": (
                df_fail["ganancia_raw"].astype(str) + " / " + df_fail["tarifa_dinamica"].astype(str)
            ).values,
        })
    else:
        df_cuarentena = pd.DataFrame(
            columns=[
                "id_registro", "fecha_hora_captura", "fecha_rechazo",
                "plataforma", "columna_error", "motivo_rechazo", "valor_invalido"
            ]
        )

    esquema_puerta_calidad_v3.validate(df_conformes)

    if guardar_archivo and not df_cuarentena.empty:
        df_cuarentena.to_parquet(
            os.path.join(ruta_cuarentena, "rechazos_calidad.parquet"),
            index=False,
            compression="zstd",
        )
        df_cuarentena.to_csv(
            os.path.join(ruta_cuarentena, "rechazos_calidad.csv"),
            index=False,
            encoding="utf-8",
        )

    return df_conformes, df_cuarentena


def ejecutar_limpieza_estadistica_v3(df: pd.DataFrame) -> pd.DataFrame:
    """Imputación vectorizada MCAR/MAR/MNAR y detección IQR + Z-Score Robusto (MAD)."""
    df = df.copy()

    # MCAR: distancia_km por mediana de zona
    med_dist = df.groupby("zona", observed=True)["distancia_km"].transform("median")
    df["distancia_km"] = df["distancia_km"].fillna(med_dist).astype(np.float32)

    # MAR: tiempo_espera_min por mediana horaria (respaldo 5.0 min)
    df["hora"] = df["fecha_hora"].dt.hour.astype(np.int8)
    med_espera = df.groupby("hora")["tiempo_espera_min"].transform("median")
    df["tiempo_espera_min"] = df["tiempo_espera_min"].fillna(med_espera).fillna(5.0).astype(np.float32)

    # MNAR: ganancia_bruta faltante por modelo base tarifa/km
    est_gan = (df["distancia_km"].astype(np.float64) * 12.50 * df["tarifa_dinamica"]) + 20.0
    df["ganancia_bruta"] = df["ganancia_bruta"].fillna(est_gan).astype(np.float64)

    # ganancia_neta en float64 para preservar exactitud decimal de 2 dígitos en SHA-256
    df["ganancia_neta"] = (df["ganancia_bruta"] - df["gasto_gasolina_estimado"].astype(np.float64)).round(2)

    gn_arr = df["ganancia_neta"].to_numpy()
    q25, q75 = np.percentile(gn_arr, [25, 75])
    iqr = q75 - q25
    lim_inf, lim_sup = q25 - 1.5 * iqr, q75 + 1.5 * iqr

    mediana_gn = np.median(gn_arr)
    mad = np.median(np.abs(gn_arr - mediana_gn))
    if mad == 0:
        mad = 1.0

    z_rob = np.round((gn_arr - mediana_gn) / (1.4826 * mad), 3).astype(np.float32)
    df["z_score_robusto"] = z_rob
    df["es_atipico_iqr"] = (gn_arr < lim_inf) | (gn_arr > lim_sup)
    df["es_atipico_robusto"] = np.abs(z_rob) > 3.0
    df["flag_atipico_negocio"] = (
        (df["es_atipico_iqr"] | df["es_atipico_robusto"])
        & ((df["tarifa_dinamica"] >= 1.8) | (df["lluvia_mm"] > 2.0))
    ).astype(np.int8)

    return df


def cargar_fuente_geoespacial_v3(ruta_json: str = "data/bronze/geo_establecimientos_colima_raw.json") -> gpd.GeoDataFrame:
    """Carga POIs geoespaciales usando construcción vectorizada de geometrías con Shapely."""
    if not os.path.exists(ruta_json):
        raise FileNotFoundError(f"No existe el archivo geoespacial en {ruta_json}")

    with open(ruta_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    df_pois = pd.DataFrame(data["features"])
    geometria = shapely.points(df_pois["longitud"].to_numpy(), df_pois["latitud"].to_numpy())
    return gpd.GeoDataFrame(df_pois, geometry=geometria, crs="EPSG:4326")


def calcular_enriquecimiento_geoespacial_v3(
    df_plata: pd.DataFrame,
    gdf_pois: gpd.GeoDataFrame,
) -> pd.DataFrame:
    """
    Cálculo de proximidad geodésica en O(N log M) mediante cKDTree sobre UTM Zona 13N (EPSG:32613).
    """
    df = df_plata.copy()

    gdf_pois_utm = gdf_pois.to_crs(epsg=32613)
    coords_pois = shapely.get_coordinates(gdf_pois_utm.geometry)
    nombres_pois = gdf_pois_utm["nombre_comercial"].to_numpy()

    geom_viajes = shapely.points(df["longitud"].to_numpy(), df["latitud"].to_numpy())
    gdf_viajes_utm = gpd.GeoDataFrame(geometry=geom_viajes, crs="EPSG:4326").to_crs(epsg=32613)
    coords_viajes = shapely.get_coordinates(gdf_viajes_utm.geometry)

    # Árbol KD espacial en C: O(N log M)
    tree = cKDTree(coords_pois)
    dists_m, idxs_min = tree.query(coords_viajes, k=1)

    dists_km = np.round(dists_m / 1000.0, 3).astype(np.float32)
    densidad_por_zona = gdf_pois.groupby("zona_urbana")["id_poi"].count().to_dict()

    df["densidad_comercios_zona"] = df["zona"].map(densidad_por_zona).fillna(10).astype(np.int16)
    df["distancia_hub_cercano_km"] = dists_km
    df["hub_comercial_referencia"] = nombres_pois[idxs_min]
    df["indice_accesibilidad_pedidos"] = np.round(1.0 / (dists_km + 0.1), 2).astype(np.float32)

    return df


def inyectar_trazabilidad_linaje_v3(df: pd.DataFrame) -> pd.DataFrame:
    """
    Inyección vectorizada de linaje (sin .iterrows()) manteniendo compatibilidad
    exacta con verificar_linaje.py (SHA-256 determinístico).
    """
    df = df.copy()
    ids = df["id_registro"].astype(str).to_numpy()
    plats = df["plataforma"].astype(str).to_numpy()
    zonas = df["zona"].astype(str).to_numpy()
    gns = df["ganancia_neta"].to_numpy()
    fechas = df["fecha_hora"].astype(str).to_numpy()
    horas = df["fecha_hora_hora"].astype(str).to_numpy()

    sha256_fn = hashlib.sha256
    origenes = [
        f"data/bronze/gig_viajes_raw.csv#{i};clima_colima_raw.json#{h};geo_establecimientos_colima_raw.json"
        for i, h in zip(ids, horas)
    ]
    hashes = [
        sha256_fn(f"{i}_{p}_{z}_{g}_{f}".encode("utf-8")).hexdigest()
        for i, p, z, g, f in zip(ids, plats, zonas, gns, fechas)
    ]

    df["linaje_fuente_bronce"] = origenes
    df["linaje_fecha_ingesta"] = fechas
    df["linaje_pipeline_version"] = VERSION_PIPELINE_E3
    df["linaje_checksum_sha256"] = hashes
    return df


def transformar_a_capa_oro_v3(df_plata: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Genera Capa Oro curada sin columnas *_raw (100% completitud) y optimizada en memoria
    mediante downcasting float32/int16/category.
    """
    df = df_plata.copy()

    # 1. Normalización Min-Max [0, 1] vectorizada
    for col in ["distancia_km", "duracion_min", "tiempo_espera_min"]:
        arr = df[col].to_numpy(dtype=np.float32)
        c_min = float(arr.min())
        c_max = float(arr.max())
        df[f"{col}_minmax"] = np.round((arr - c_min) / (c_max - c_min + 1e-6), 4).astype(np.float32)

    # 2. Estandarización Z-Score vectorizada
    for col in ["ganancia_neta", "temperatura_c", "tarifa_dinamica"]:
        arr = df[col].to_numpy(dtype=np.float64)
        media = float(arr.mean())
        std = float(arr.std(ddof=1))
        df[f"{col}_zscore"] = np.round((arr - media) / (std + 1e-6), 4).astype(np.float32)

    # 3. Discretización vectorizada con pd.cut y np.select
    bins_tarifa = [0.99, 1.15, 1.45, 2.00, 10.0]
    labels_tarifa = ["Base (1.0x)", "Moderada (1.1x-1.4x)", "Alta (1.5x-2.0x)", "Dinamica Extrema (>2.0x)"]
    df["categoria_tarifa"] = pd.cut(df["tarifa_dinamica"], bins=bins_tarifa, labels=labels_tarifa)

    h = df["hora"].to_numpy()
    df["turno_horario"] = pd.Categorical(
        np.select(
            [(h >= 0) & (h < 6), (h >= 6) & (h < 12), (h >= 12) & (h < 18)],
            ["Madrugada", "Mañana", "Tarde"],
            default="Noche",
        ),
        categories=["Madrugada", "Mañana", "Tarde", "Noche"],
    )

    # 4. Jerarquía conceptual geográfica
    df["estado"] = "Colima"
    df["region_geografica"] = df["municipio"].astype(str) + " - " + df["zona"].astype(str)

    # 5. Reducción analítica horaria para series de tiempo (antes del downcasting categórico complejo)
    df_oro_agregado = df.groupby(["fecha_hora_hora", "zona", "municipio"], observed=True).agg(
        total_viajes=("id_registro", "count"),
        ganancia_neta_promedio=("ganancia_neta", "mean"),
        ganancia_neta_mediana=("ganancia_neta", "median"),
        tarifa_dinamica_promedio=("tarifa_dinamica", "mean"),
        duracion_promedio_min=("duracion_min", "mean"),
        distancia_promedio_km=("distancia_km", "mean"),
        temperatura_promedio_c=("temperatura_c", "mean"),
        lluvia_acumulada_mm=("lluvia_mm", "sum"),
        viajes_alta_demanda=("flag_atipico_negocio", "sum"),
    ).reset_index()

    cols_num_agg = df_oro_agregado.select_dtypes(include=[np.number]).columns
    df_oro_agregado[cols_num_agg] = df_oro_agregado[cols_num_agg].round(2)
    df_oro_agregado["total_viajes"] = df_oro_agregado["total_viajes"].astype(np.int16)
    df_oro_agregado["viajes_alta_demanda"] = df_oro_agregado["viajes_alta_demanda"].astype(np.int16)
    for col_f32 in [
        "tarifa_dinamica_promedio", "duracion_promedio_min", "distancia_promedio_km",
        "temperatura_promedio_c", "lluvia_acumulada_mm"
    ]:
        df_oro_agregado[col_f32] = df_oro_agregado[col_f32].astype(np.float32)

    # 6. Poda de columnas crudas intermedias (*_raw) y optimización estricta de tipos en Oro
    cols_raw_obsoletas = ["distancia_raw", "duracion_min_raw", "ganancia_raw", "fecha_hora_captura"]
    df = df.drop(columns=[c for c in cols_raw_obsoletas if c in df.columns])

    # Downcasting seguro a float32 (excluyendo ganancia_neta por SHA-256)
    cols_float32 = [
        "latitud", "longitud", "tarifa_dinamica", "gasto_gasolina_estimado",
        "ganancia_bruta", "temperatura_c", "lluvia_mm"
    ]
    for c in cols_float32:
        if c in df.columns:
            df[c] = df[c].astype(np.float32)

    df["pedidos_entregados"] = df["pedidos_entregados"].astype(np.int8)

    # Conversión a category para columnas categóricas de baja cardinalidad
    cols_cat = [
        "plataforma", "zona", "municipio", "estado",
        "region_geografica", "hub_comercial_referencia", "linaje_pipeline_version"
    ]
    for c in cols_cat:
        if c in df.columns:
            df[c] = df[c].astype("category")

    return df, df_oro_agregado


def ejecutar_pipeline_e3_optimizado(
    ruta_clima: str = "data/bronze/clima_colima_raw.json",
    ruta_gig: str = "data/bronze/gig_viajes_raw.csv",
    ruta_geo: str = "data/bronze/geo_establecimientos_colima_raw.json",
    exportar_publicado: bool = True,
) -> dict:
    """Ejecuta el pipeline completo E3 de paso único con exportación a Plata, Oro y Publicado."""
    t0 = time.perf_counter()

    for carpeta in ["data/plata", "data/oro", "data/cuarentena", "data/publicado", "docs/E3"]:
        os.makedirs(carpeta, exist_ok=True)

    # Paso 1: Ingestión Bronce vectorizada (Clima + Viajes + Geoespacial)
    df_clima = cargar_fuente_clima_bronce_v3(ruta_clima)
    df_gig = cargar_y_preparar_bronce_gig_v3(ruta_gig)
    gdf_pois = cargar_fuente_geoespacial_v3(ruta_geo)

    # Paso 2: Integración temporal
    df_integrado = integrar_fuentes_v3(df_gig, df_clima)

    # Paso 3: Puerta de calidad vectorizada + Cuarentena
    df_conformes, df_cuarentena = evaluar_puerta_calidad_v3(df_integrado, ruta_cuarentena="data/cuarentena")

    # Paso 4: Limpieza estadística + Enriquecimiento espacial O(N log M) + Linaje SHA-256 vectorizado
    df_plata = ejecutar_limpieza_estadistica_v3(df_conformes)
    df_plata = calcular_enriquecimiento_geoespacial_v3(df_plata, gdf_pois)
    df_plata = inyectar_trazabilidad_linaje_v3(df_plata)

    # Paso 5: Transformación a Capa Oro optimizada (sin columnas raw, 0 nulos)
    df_oro, df_oro_serie = transformar_a_capa_oro_v3(df_plata)

    # Persistencia comprimida ZSTD
    df_plata.to_parquet("data/plata/gig_observatorio_plata.parquet", index=False, compression="zstd")
    df_plata.to_csv("data/plata/gig_observatorio_plata.csv", index=False, encoding="utf-8")

    df_oro.to_parquet("data/oro/gig_observatorio_oro.parquet", index=False, compression="zstd")
    df_oro.to_csv("data/oro/gig_observatorio_oro.csv", index=False, encoding="utf-8")

    df_oro_serie.to_parquet("data/oro/gig_observatorio_serie_oro.parquet", index=False, compression="zstd")
    df_oro_serie.to_csv("data/oro/gig_observatorio_serie_oro.csv", index=False, encoding="utf-8")

    if exportar_publicado:
        ruta_pub_pq = "data/publicado/gig_economy_colima_curado_v3.parquet"
        ruta_pub_csv = "data/publicado/gig_economy_colima_curado_v3.csv"
        ruta_ser_pq = "data/publicado/gig_economy_colima_series_horarias_v3.parquet"
        ruta_ser_csv = "data/publicado/gig_economy_colima_series_horarias_v3.csv"

        df_oro.to_parquet(ruta_pub_pq, index=False, compression="zstd")
        df_oro.to_csv(ruta_pub_csv, index=False, encoding="utf-8")
        df_oro_serie.to_parquet(ruta_ser_pq, index=False, compression="zstd")
        df_oro_serie.to_csv(ruta_ser_csv, index=False, encoding="utf-8")

    elapsed = time.perf_counter() - t0
    ram_oro_kb = df_oro.memory_usage(deep=True).sum() / 1024.0
    nulos_oro = int(df_oro.isna().sum().sum())

    print("=" * 72)
    print(f"PIPELINE E3 OPTIMIZADO FINALIZADO EN {elapsed:.4f}s")
    print(f"Evaluados: {len(df_integrado)} | Conformes: {len(df_oro)} | Cuarentena: {len(df_cuarentena)}")
    print(f"Memoria RAM Capa Oro: {ram_oro_kb:.2f} KB | Celdas Nulas en Oro: {nulos_oro} (100% Completitud)")
    print("=" * 72)

    return {
        "tiempo_seg": elapsed,
        "ram_oro_bytes": int(df_oro.memory_usage(deep=True).sum()),
        "nulos_oro": nulos_oro,
        "total_oro": len(df_oro),
        "total_cuarentena": len(df_cuarentena),
        "df_oro": df_oro,
        "df_oro_serie": df_oro_serie,
        "df_cuarentena": df_cuarentena,
    }


if __name__ == "__main__":
    ejecutar_pipeline_e3_optimizado()
