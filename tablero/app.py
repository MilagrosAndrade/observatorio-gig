"""
Backend FastAPI Oficial de la Plataforma Comercial RutaOro — Observatorio Gig Economy Colima.
Unifica Ingeniería de Datos (Medallion, Linaje SHA-256, Dataset Abierto),
Análisis Estadístico (Series de Tiempo, Factorial 2^3, ANOVA 2 Vías, PCA y MANOVA)
y Calidad SQA (ISO/IEC 25010, ISO/IEC 25012, Retrospectiva PSP, Sello TDL)
con Autenticación JWT, Usuarios SQLite, Mapa Detallado OSM UTM-13N y Simulador 24/7.
"""
import os
import json
import math
import time
import hashlib
import datetime
from functools import lru_cache
from typing import Optional

import numpy as np
import pandas as pd
import requests
try:
    import pandera.pandas as pa
except ImportError:  # pragma: no cover
    import pandera as pa
from scipy.spatial import cKDTree
try:
    from pyproj import Transformer
except Exception:  # pragma: no cover
    Transformer = None
from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from tablero.auth_db import ObservatorioDB, generar_jwt, decodificar_jwt

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

app = FastAPI(
    title="RutaOro Colima · Observatorio Gig Economy (TRUSTED DATA LAB)",
    version="3.6.0",
    description="Plataforma de inteligencia geoespacial, simulación horaria y calidad certificada de datos.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = ObservatorioDB()
try:
    _TRANSFORMER_UTM13N = Transformer.from_crs("EPSG:4326", "EPSG:32613", always_xy=True) if Transformer else None
except Exception:  # pragma: no cover
    _TRANSFORMER_UTM13N = None


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Escudo global anti-caídas: devuelve JSON estructurado sin abortar el worker FastAPI."""
    return JSONResponse(
        status_code=500,
        content={"detail": f"Error interno controlado en {request.url.path}: {type(exc).__name__}"},
    )


def _wgs84_a_utm13n_puro(lons, lats):
    """Proyección geodésica WGS84 -> UTM Zona 13N (EPSG:32613) en NumPy puro (respaldo sin DLLs)."""
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    lon0 = math.radians(-105.0)

    is_scalar = np.ndim(lons) == 0 and np.ndim(lats) == 0
    lon_arr = np.radians(np.asarray(lons, dtype=np.float64))
    lat_arr = np.radians(np.asarray(lats, dtype=np.float64))

    sin_lat = np.sin(lat_arr)
    cos_lat = np.cos(lat_arr)
    tan_lat = np.tan(lat_arr)

    N = a / np.sqrt(1.0 - e2 * sin_lat ** 2)
    T = tan_lat ** 2
    C = ep2 * cos_lat ** 2
    A = cos_lat * (lon_arr - lon0)

    M = a * (
        (1.0 - e2 / 4.0 - 3.0 * e2 ** 2 / 64.0 - 5.0 * e2 ** 3 / 256.0) * lat_arr
        - (3.0 * e2 / 8.0 + 3.0 * e2 ** 2 / 32.0 + 45.0 * e2 ** 3 / 1024.0) * np.sin(2.0 * lat_arr)
        + (15.0 * e2 ** 2 / 256.0 + 45.0 * e2 ** 3 / 1024.0) * np.sin(4.0 * lat_arr)
        - (35.0 * e2 ** 3 / 3072.0) * np.sin(6.0 * lat_arr)
    )

    x = 500000.0 + k0 * N * (
        A + (1.0 - T + C) * A ** 3 / 6.0
        + (5.0 - 18.0 * T + T ** 2 + 72.0 * C - 58.0 * ep2) * A ** 5 / 120.0
    )
    y = k0 * (
        M + N * tan_lat * (
            A ** 2 / 2.0
            + (5.0 - T + 9.0 * C + 4.0 * C ** 2) * A ** 4 / 24.0
            + (61.0 - 58.0 * T + T ** 2 + 600.0 * C - 330.0 * ep2) * A ** 6 / 720.0
        )
    )
    if is_scalar:
        return float(x), float(y)
    return x, y


def _transformar_utm13n(lons, lats):
    """Proyecta lon/lat WGS84 a metros UTM Zona 13N usando pyproj o respaldo puro inmune a DLLs."""
    if _TRANSFORMER_UTM13N is not None:
        try:
            return _TRANSFORMER_UTM13N.transform(lons, lats)
        except Exception:  # pragma: no cover
            pass
    return _wgs84_a_utm13n_puro(lons, lats)


# ==============================================================================
# MODELOS PYDANTIC DE ENTRADA
# ==============================================================================
class RegisterRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    nombre_completo: str = Field(..., min_length=3, max_length=100)
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=6, max_length=100)
    rol: str = "repartidor"
    vehiculo: str = "motocicleta"
    rendimiento_km_l: float = Field(default=35.0, ge=5.0, le=120.0)
    plataforma_preferida: str = "Uber"
    zona_base: str = "Tercer Anillo Comercial"
    meta_semanal_mxn: float = Field(default=3500.0, ge=500.0, le=50000.0)
    plan_suscripcion: str = "gratis"


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    nombre_completo: Optional[str] = None
    vehiculo: Optional[str] = None
    rendimiento_km_l: Optional[float] = Field(default=None, ge=5.0, le=120.0)
    plataforma_preferida: Optional[str] = None
    zona_base: Optional[str] = None
    meta_semanal_mxn: Optional[float] = Field(default=None, ge=500.0, le=50000.0)
    plan_suscripcion: Optional[str] = None


class UbicacionRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    lat: float = Field(..., ge=19.0, le=19.5)
    lon: float = Field(..., ge=-104.0, le=-103.5)
    plataforma: str = "Uber"
    clima: str = "soleado"


class SimulacionRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    plataforma: str = "Uber"
    zona: str = "Tercer Anillo Comercial"
    vehiculo: str = "motocicleta"
    rendimiento_km_l: float = Field(default=35.0, ge=5.0, le=120.0)
    precio_gasolina_l: float = Field(default=23.80, ge=15.0, le=40.0)
    costo_mantenimiento_km: float = Field(default=0.45, ge=0.0, le=10.0)
    regimen_fiscal: str = "con_rfc"
    horas_seleccionadas: list[int] = Field(default_factory=lambda: [13, 14, 19, 20, 21, 22])
    dias_semana: list[str] = Field(default_factory=lambda: ["Vie", "Sab", "Dom"])
    clima_simulado: str = "soleado"
    estrategia_espera: str = "punto_fijo_hub"


class RutaPuntosRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    lat_origen: float = Field(..., ge=19.0, le=19.5)
    lon_origen: float = Field(..., ge=-104.0, le=-103.5)
    lat_destino: float = Field(..., ge=19.0, le=19.5)
    lon_destino: float = Field(..., ge=-104.0, le=-103.5)
    vehiculo: str = "motocicleta"
    rendimiento_km_l: float = Field(default=35.0, ge=5.0, le=120.0)
    precio_gasolina_l: float = Field(default=23.80, ge=15.0, le=40.0)


class MetaOptimizadorRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    meta_semanal_mxn: float = Field(default=3500.0, ge=500.0, le=30000.0)
    plataforma: str = "Uber"
    zona: str = "Tercer Anillo Comercial"
    rendimiento_km_l: float = Field(default=35.0, ge=5.0, le=120.0)
    precio_gasolina_l: float = Field(default=23.80, ge=15.0, le=40.0)
    clima_simulado: str = "soleado"
    regimen_fiscal: str = "con_rfc"


class SimulacionGuardarRequest(BaseModel):
    titulo: str = Field(..., min_length=2, max_length=120)
    plataforma: str
    zona: str
    vehiculo: str
    precio_gasolina: float
    horas_seleccionadas: str
    dias_semana: str
    clima_simulado: str
    estrategia: str
    ganancia_bruta_est: float
    comision_est: float
    costo_gasolina_est: float
    ganancia_neta_est: float
    mxn_por_hora: float


class BitacoraRequest(BaseModel):
    fecha: str
    plataforma: str
    zona: str
    horas_trabajadas: float = Field(..., gt=0.0, le=24.0)
    km_recorridos: float = Field(..., ge=0.0, le=800.0)
    ingresos_brutos: float = Field(..., gt=0.0, le=20000.0)
    gasto_gasolina: float = Field(..., ge=0.0, le=5000.0)
    notas: str = ""


# ==============================================================================
# HELPERS DE AUTENTICACIÓN
# ==============================================================================
def get_current_user(authorization: Optional[str] = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Token de autorización requerido")
    token = authorization.split(" ", 1)[1].strip()
    payload = decodificar_jwt(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Sesión expirada o token inválido")
    user = db.obtener_usuario_por_id(int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    return user


# ==============================================================================
# CACHÉ DE DATASETS EN MEMORIA (ALTA VELOCIDAD)
# ==============================================================================
def _ruta(rel: str) -> str:
    return os.path.join(ROOT_DIR, rel)


@lru_cache(maxsize=1)
def _cargar_oro() -> pd.DataFrame:
    p = _ruta("data/publicado/gig_economy_colima_curado_v3.parquet")
    if not os.path.exists(p):
        p = _ruta("data/oro/gig_observatorio_oro.parquet")
    return pd.read_parquet(p)


@lru_cache(maxsize=1)
def _cargar_serie_oro() -> pd.DataFrame:
    p = _ruta("data/publicado/gig_economy_colima_series_horarias_v3.parquet")
    if not os.path.exists(p):
        p = _ruta("data/oro/gig_observatorio_serie_oro.parquet")
    return pd.read_parquet(p)


@lru_cache(maxsize=1)
def _cargar_pois_reales() -> dict:
    """Combina POIs reales de OSM Overpass (si existen) con hubs curados de Capa Bronce."""
    p_osm = _ruta("data/bronze/osm_colima_real.json")
    p_geo = _ruta("data/bronze/geo_establecimientos_colima_raw.json")
    pois = []
    fuente_meta = "Capa Bronce Geo"
    if os.path.exists(p_osm):
        with open(p_osm, "r", encoding="utf-8") as f:
            d = json.load(f)
            if d.get("pois"):
                pois = d["pois"]
                fuente_meta = f"OpenStreetMap Overpass API ({len(pois)} lugares reales)"
    if not pois and os.path.exists(p_geo):
        with open(p_geo, "r", encoding="utf-8") as f:
            fg = json.load(f)
            for it in fg.get("features", []):
                pois.append({
                    "osm_id": it["id_poi"],
                    "nombre": it["nombre_comercial"],
                    "categoria": it["categoria_servicio"],
                    "marca": "",
                    "calle": it["zona_urbana"],
                    "horario": "08:00-22:00",
                    "zona": it["zona_urbana"],
                    "municipio": it["municipio"],
                    "lat": float(it["latitud"]),
                    "lon": float(it["longitud"]),
                    "fuente": it["linaje_origen"],
                })
        fuente_meta = f"OpenStreetMap & DENUE Cache ({len(pois)} establecimientos)"

    # Construir índices cKDTree UTM Zona 13N para consultas espaciales en vivo
    lons = np.array([p["lon"] for p in pois], dtype=np.float64)
    lats = np.array([p["lat"] for p in pois], dtype=np.float64)
    xs, ys = _transformar_utm13n(lons, lats)
    coords_utm = np.column_stack([xs, ys])
    tree_all = cKDTree(coords_utm)

    fuel_idx = [i for i, p in enumerate(pois) if p["categoria"] == "fuel"]
    tree_fuel = cKDTree(coords_utm[fuel_idx]) if fuel_idx else None

    return {
        "pois": pois,
        "fuente": fuente_meta,
        "coords_utm": coords_utm,
        "tree_all": tree_all,
        "fuel_idx": fuel_idx,
        "tree_fuel": tree_fuel,
    }


def _cargar_clima_live(forzar_red: bool = False) -> dict:
    """Obtiene telemetría climática real de Colima vía Open-Meteo con caché de 15 min y fallback offline."""
    p_cache = _ruta("calidad/telemetria_live_cache.json")
    cache_valido = False
    if os.path.exists(p_cache):
        edad_seg = time.time() - os.path.getmtime(p_cache)
        cache_valido = edad_seg < 900

    en_test_offline = bool(os.environ.get("PYTEST_CURRENT_TEST"))
    if forzar_red or (not cache_valido and not en_test_offline):
        url = (
            "https://api.open-meteo.com/v1/forecast"
            "?latitude=19.2433&longitude=-103.7247"
            "&current=temperature_2m,apparent_temperature,precipitation,rain,wind_speed_10m,weather_code"
            "&hourly=temperature_2m,precipitation_probability,rain,wind_speed_10m"
            "&forecast_days=2&timezone=America/Mexico_City"
        )
        t0 = time.perf_counter()
        try:
            resp = requests.get(url, timeout=3.0)
            lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            if resp.status_code == 200:
                data = resp.json()
                data["_meta_live"] = {
                    "fuente": "Open-Meteo Real-Time API (Colima)",
                    "consultado_en": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "latencia_ms": lat_ms,
                    "http_status": 200,
                }
                os.makedirs(os.path.dirname(p_cache), exist_ok=True)
                with open(p_cache, "w", encoding="utf-8") as fc:
                    json.dump(data, fc, ensure_ascii=False)
                return data
        except Exception:
            pass

    for path_alt in (p_cache, _ruta("data/bronze/open_meteo_forecast_7d.json"), _ruta("data/bronze/clima_colima_raw.json")):
        if os.path.exists(path_alt):
            with open(path_alt, "r", encoding="utf-8") as f:
                return json.load(f)
    return {}


def _leer_csv_seguro(rel: str) -> list[dict]:
    p = _ruta(rel)
    if not os.path.exists(p):
        return []
    try:
        return pd.read_csv(p).fillna("").to_dict(orient="records")
    except Exception:  # pragma: no cover
        return []


def _leer_json_seguro(rel: str) -> dict:
    p = _ruta(rel)
    if not os.path.exists(p):
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # pragma: no cover
        return {}


def _leer_capturas_vivo_sesion(limite: int = 8) -> tuple[int, list[dict]]:
    """Lee el registro acumulativo de capturas validadas en vivo o en Plan B."""
    p = _ruta("calidad/capturas_en_vivo.jsonl")
    if not os.path.exists(p):
        return 0, []
    eventos = []
    try:
        with open(p, "r", encoding="utf-8") as f:
            for linea in f:
                s = linea.strip()
                if not s:
                    continue
                try:
                    eventos.append(json.loads(s))
                except json.JSONDecodeError:
                    continue
    except OSError:  # pragma: no cover
        return 0, []
    return len(eventos), list(reversed(eventos[-limite:]))


# ==============================================================================
# ENDPOINTS DE SALUD Y AUTH
# ==============================================================================
@app.get("/api/health")
def health():
    df_oro = _cargar_oro()
    pois_data = _cargar_pois_reales()
    vivo_tot, _ = _leer_capturas_vivo_sesion()
    return {
        "status": "ok",
        "sistema": "RutaOro Colima · Observatorio Gig Economy",
        "version": "3.6.0",
        "registros_oro": int(len(df_oro)),
        "capturas_vivo_sesion": vivo_tot,
        "utm_motor": "pyproj" if _TRANSFORMER_UTM13N is not None else "puro_wgs84_fallback",
        "pois_mapa": int(len(pois_data["pois"])),
        "usuarios_registrados": db.contar_usuarios(),
    }


@app.post("/api/auth/register", status_code=201)
def register(req: RegisterRequest):
    if "@" not in req.email or "." not in req.email:
        raise HTTPException(status_code=400, detail="Correo electrónico con formato inválido")
    try:
        user = db.crear_usuario(
            nombre_completo=req.nombre_completo,
            email=req.email,
            password=req.password,
            rol=req.rol if req.rol in {"repartidor", "analista"} else "repartidor",
            vehiculo=req.vehiculo,
            rendimiento_km_l=req.rendimiento_km_l,
            plataforma_preferida=req.plataforma_preferida,
            zona_base=req.zona_base,
            meta_semanal_mxn=req.meta_semanal_mxn,
            plan_suscripcion=req.plan_suscripcion,
        )
    except ValueError as err:
        raise HTTPException(status_code=409, detail=str(err))
    token = generar_jwt(user["id"], user["email"], user["rol"])
    return {"access_token": token, "token_type": "bearer", "usuario": user}


@app.post("/api/auth/login")
def login(req: LoginRequest):
    user = db.autenticar(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    token = generar_jwt(user["id"], user["email"], user["rol"])
    return {"access_token": token, "token_type": "bearer", "usuario": user}


@app.get("/api/auth/me")
def me(user: dict = Depends(get_current_user)):
    return {"usuario": user}


@app.get("/api/auth/session")
def session_status(authorization: Optional[str] = Header(default=None)):
    """Sondea la sesión Bearer activa sin devolver HTTP 401 al arrancar el cliente SPA."""
    if not authorization or not authorization.lower().startswith("bearer "):
        return {"authenticated": False, "usuario": None}
    token = authorization.split(" ", 1)[1].strip()
    payload = decodificar_jwt(token)
    if not payload:
        return {"authenticated": False, "usuario": None}
    try:
        user = db.obtener_usuario_por_id(int(payload["sub"]))
    except (TypeError, ValueError):
        return {"authenticated": False, "usuario": None}
    if not user:
        return {"authenticated": False, "usuario": None}
    return {"authenticated": True, "usuario": user}


@app.put("/api/auth/profile")
def update_profile(req: ProfileUpdateRequest, user: dict = Depends(get_current_user)):
    updated = db.actualizar_perfil(user["id"], req.model_dump())
    return {"usuario": updated, "mensaje": "Perfil actualizado correctamente"}


# ==============================================================================
# ENDPOINTS EJECUTIVO & CLIMA EN VIVO
# ==============================================================================
@app.get("/api/resumen-ejecutivo")
def resumen_ejecutivo():
    df = _cargar_oro()
    df_pron = pd.read_parquet(_ruta("data/oro/pronostico_e1.parquet"))
    clima_raw = _cargar_clima_live()

    # Clima actual real en Colima
    clima_actual = {
        "temperatura_c": 27.5, "sensacion_c": 28.0, "lluvia_mm": 0.0,
        "viento_kmh": 8.5, "descripcion": "Despejado", "lluvia_activa": False,
        "observado_en": "", "fuente_clima": "Cache Local", "latencia_ms": None,
    }
    if "current" in clima_raw:
        c = clima_raw["current"]
        lluvia = float(c.get("rain", c.get("precipitation", 0.0)) or 0.0)
        wcode = int(c.get("weather_code", c.get("weathercode", 0)) or 0)
        desc = "Lluvia / Tormenta Activa" if lluvia > 0.1 or wcode >= 51 else ("Nublado Parcial" if wcode >= 2 else "Despejado Colima")
        meta_live = clima_raw.get("_meta_live", {})
        clima_actual = {
            "temperatura_c": round(float(c.get("temperature_2m", 27.0)), 1),
            "sensacion_c": round(float(c.get("apparent_temperature", c.get("temperature_2m", 28.0))), 1),
            "lluvia_mm": round(lluvia, 2),
            "viento_kmh": round(float(c.get("wind_speed_10m", c.get("windspeed_10m", 9.0))), 1),
            "descripcion": desc,
            "lluvia_activa": bool(lluvia > 0.0 or wcode >= 51),
            "observado_en": str(c.get("time", "")),
            "fuente_clima": meta_live.get("fuente", "Open-Meteo Colima Cache"),
            "latencia_ms": meta_live.get("latencia_ms"),
        }

    # Próximas 24 horas reales desde la hora actual de Colima
    pron_clima_24h = []
    if "hourly" in clima_raw:
        hrs = clima_raw["hourly"]
        times = hrs.get("time", [])
        n = len(times)
        hora_cur = clima_actual["observado_en"][:13]
        start_idx = max(0, n - 24)
        if hora_cur:
            for idx_t, t_str in enumerate(times):
                if str(t_str)[:13] >= hora_cur:
                    start_idx = idx_t
                    break
        end_idx = min(n, start_idx + 24)
        for idx in range(start_idx, end_idx):
            pron_clima_24h.append({
                "hora": times[idx],
                "temp_c": hrs["temperature_2m"][idx],
                "prob_lluvia": hrs.get("precipitation_probability", [0] * n)[idx],
                "lluvia_mm": hrs.get("rain", [0] * n)[idx],
            })

    # Ranking de Zonas (convertir float32 -> float64 antes de redondear para evitar ruido IEEE-754)
    resumen_zonas = (
        df.groupby("zona", observed=True)
        .agg(
            viajes=("id_registro", "count"),
            ganancia_neta_media=("ganancia_neta", "mean"),
            tarifa_media=("tarifa_dinamica", "mean"),
            espera_media_min=("tiempo_espera_min", "mean"),
            densidad_comercios=("densidad_comercios_zona", "max"),
            dist_hub_km=("distancia_hub_cercano_km", "mean"),
        )
        .reset_index()
        .sort_values("ganancia_neta_media", ascending=False)
    )
    zonas_records = [
        {
            "zona": str(r["zona"]),
            "viajes": int(r["viajes"]),
            "ganancia_neta_media": round(float(r["ganancia_neta_media"]), 2),
            "tarifa_media": round(float(r["tarifa_media"]), 2),
            "espera_media_min": round(float(r["espera_media_min"]), 1),
            "densidad_comercios": int(r["densidad_comercios"]),
            "dist_hub_km": round(float(r["dist_hub_km"]), 2),
        }
        for _, r in resumen_zonas.iterrows()
    ]

    # Ranking de Plataformas
    resumen_plat = (
        df.groupby("plataforma", observed=True)
        .agg(
            viajes=("id_registro", "count"),
            ganancia_neta_media=("ganancia_neta", "mean"),
            tarifa_media=("tarifa_dinamica", "mean"),
            distancia_media=("distancia_km", "mean"),
        )
        .reset_index()
    )
    plat_records = [
        {
            "plataforma": str(r["plataforma"]),
            "viajes": int(r["viajes"]),
            "ganancia_neta_media": round(float(r["ganancia_neta_media"]), 2),
            "tarifa_media": round(float(r["tarifa_media"]), 2),
            "distancia_media": round(float(r["distancia_media"]), 2),
        }
        for _, r in resumen_plat.iterrows()
    ]

    # Perfil horario real (0-23h)
    perfil_hora = (
        df.groupby("hora", observed=True)
        .agg(
            viajes=("id_registro", "count"),
            ganancia_neta_media=("ganancia_neta", "mean"),
            tarifa_media=("tarifa_dinamica", "mean"),
            espera_media=("tiempo_espera_min", "mean"),
        )
        .reset_index()
        .sort_values("hora")
    )
    perfil_records = [
        {
            "hora": int(r["hora"]),
            "viajes": int(r["viajes"]),
            "ganancia_neta_media": round(float(r["ganancia_neta_media"]), 2),
            "tarifa_media": round(float(r["tarifa_media"]), 2),
            "espera_media": round(float(r["espera_media"]), 1),
        }
        for _, r in perfil_hora.iterrows()
    ]

    pico_24h = df_pron.loc[df_pron["pronostico_ganancia_neta"].idxmax()]
    sello = _leer_json_seguro("calidad/sello_tdl_resumen.json")
    disp_tdl = float(sello.get("disponibilidad_14d_pct", 99.91))
    vivo_tot, vivo_ult = _leer_capturas_vivo_sesion()

    return {
        "kpis": {
            "total_viajes_curados": int(len(df)),
            "capturas_vivo_sesion": vivo_tot,
            "ganancia_neta_promedio": round(float(df["ganancia_neta"].mean()), 2),
            "tarifa_dinamica_promedio": round(float(df["tarifa_dinamica"].mean()), 2),
            "mejor_zona_nombre": zonas_records[0]["zona"],
            "mejor_zona_ganancia": zonas_records[0]["ganancia_neta_media"],
            "pico_pronostico_mxn": round(float(pico_24h["pronostico_ganancia_neta"]), 2),
            "pico_pronostico_hora": str(pico_24h["fecha_hora"]),
            "completitud_iso_pct": float(sello.get("completitud_oro_pct", 100.0)),
            "disponibilidad_captura_pct": disp_tdl,
        },
        "ultimas_capturas_vivo": vivo_ult,
        "clima_actual": clima_actual,
        "pronostico_clima_48h": pron_clima_24h,
        "pronostico_ganancia_24h": [
            {
                "fecha_hora": str(r["fecha_hora"]),
                "pronostico": round(float(r["pronostico_ganancia_neta"]), 2),
                "lim_inf": round(float(r["limite_inferior_95"]), 2),
                "lim_sup": round(float(r["limite_superior_95"]), 2),
            }
            for _, r in df_pron.iterrows()
        ],
        "zonas": zonas_records,
        "plataformas": plat_records,
        "perfil_horario": perfil_records,
    }


@app.get("/api/telemetria/en-vivo")
def sincronizar_telemetria_vivo():
    """Fuerza consulta en vivo a Open-Meteo Colima y devuelve resumen actualizado."""
    _cargar_clima_live(forzar_red=not bool(os.environ.get("PYTEST_CURRENT_TEST")))
    return resumen_ejecutivo()


@app.post("/api/demo/ingestar-en-vivo")
def demo_ingestar_en_vivo(incluir_corrupto: bool = False, modo_plan_b: bool = False):
    """Demo Day: captura telemetría real (o Plan B cacheado offline), valida Pandera y documenta cuarentena."""
    t0 = time.perf_counter()
    usar_red = (not modo_plan_b) and (not bool(os.environ.get("PYTEST_CURRENT_TEST")))
    clima_raw = _cargar_clima_live(forzar_red=usar_red)
    c = clima_raw.get("current", {})
    temp = round(float(c.get("temperature_2m", 24.5)), 2)
    lluvia = round(float(c.get("rain", c.get("precipitation", 0.0)) or 0.0), 2)
    viento = round(float(c.get("wind_speed_10m", c.get("windspeed_10m", 7.2)) or 7.2), 2)
    ahora_iso = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    mult_clima = round(1.38 + (0.28 if lluvia > 0.1 else 0.0), 2)
    neta_est = round(135.0 * mult_clima, 2)

    prefijo = "PLANB-COL" if modo_plan_b else "LIVE-COL"
    registros = [{
        "id_registro": f"{prefijo}-{datetime.datetime.now().strftime('%H%M%S')}",
        "fecha_hora": str(c.get("time", ahora_iso)),
        "plataforma": "Uber",
        "zona": "Colima Centro",
        "latitud": 19.2433,
        "longitud": -103.7247,
        "tarifa_dinamica": mult_clima,
        "temperatura_c": temp,
        "lluvia_mm": lluvia,
        "ganancia_neta": neta_est,
    }]
    if incluir_corrupto:
        registros.append({
            "id_registro": f"LIVE-BAD-{datetime.datetime.now().strftime('%H%M%S')}",
            "fecha_hora": ahora_iso,
            "plataforma": "DiDi",
            "zona": "Zona_Desconocida",
            "latitud": np.nan,
            "longitud": -103.7120,
            "tarifa_dinamica": 9.80,
            "temperatura_c": temp,
            "lluvia_mm": lluvia,
            "ganancia_neta": -45.0,
        })

    df_lote = pd.DataFrame(registros)
    schema = pa.DataFrameSchema({
        "id_registro": pa.Column(str, nullable=False),
        "plataforma": pa.Column(str, checks=pa.Check.isin(["Uber", "DiDi", "Mercado Libre Extra"])),
        "latitud": pa.Column(float, nullable=False, checks=pa.Check.in_range(19.0, 19.5)),
        "tarifa_dinamica": pa.Column(float, checks=pa.Check.in_range(1.0, 5.0)),
        "temperatura_c": pa.Column(float, checks=pa.Check.in_range(10.0, 48.0)),
        "ganancia_neta": pa.Column(float, checks=pa.Check.greater_than(0.0)),
    }, strict=False)

    aprobados, cuarentena = [], []
    try:
        schema.validate(df_lote, lazy=True)
        aprobados = df_lote.to_dict(orient="records")
    except pa.errors.SchemaErrors as exc:
        bad_idx = set(exc.failure_cases["index"].dropna().astype(int).tolist())
        for idx, row in df_lote.iterrows():
            rec = {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items()}
            if idx in bad_idx:
                errores = exc.failure_cases[exc.failure_cases["index"] == idx][["column", "check"]].to_dict(orient="records")
                rec["motivos_rechazo"] = [f"{e['column']}: {e['check']}" for e in errores]
                cuarentena.append(rec)
            else:
                aprobados.append(rec)

    for ok_row in aprobados:
        huella = f"{ok_row['id_registro']}_{ok_row['plataforma']}_{ok_row['ganancia_neta']}_{ok_row['fecha_hora']}"
        ok_row["sha256"] = hashlib.sha256(huella.encode("utf-8")).hexdigest()

    lat_tot_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    fuente_txt = (
        "Plan B Offline · Caché Local Verificada Colima (Open-Meteo)"
        if modo_plan_b
        else clima_raw.get("_meta_live", {}).get("fuente", "Open-Meteo Colima (Caché Verificada)")
    )
    evento = {
        "capturado_en": ahora_iso,
        "modo_plan_b": modo_plan_b,
        "fuente": fuente_txt,
        "temperatura_c": temp,
        "lluvia_mm": lluvia,
        "viento_kmh": viento,
        "latencia_total_ms": lat_tot_ms,
        "evaluados": len(df_lote),
        "aprobados_oro": aprobados,
        "enviados_cuarentena": cuarentena,
    }
    try:
        p_log = _ruta("calidad/capturas_en_vivo.jsonl")
        with open(p_log, "a", encoding="utf-8") as fl:
            fl.write(json.dumps(evento, ensure_ascii=False) + "\n")
    except Exception:
        pass
    vivo_tot, vivo_ult = _leer_capturas_vivo_sesion()
    evento["capturas_vivo_sesion"] = vivo_tot
    evento["ultimas_capturas_vivo"] = vivo_ult
    return evento


# ==============================================================================
# ENDPOINTS MAPA GEOESPACIAL SÚPER DETALLADO (OSM + UTM-13N cKDTree)
# ==============================================================================
@app.get("/api/mapa/completo")
def mapa_completo():
    df = _cargar_oro()
    pois_info = _cargar_pois_reales()

    zonas_centroides = {
        "Tercer Anillo Comercial": {"lat": 19.2610, "lon": -103.7120, "radio_m": 1050, "color": "#a855f7"},
        "Colima Centro": {"lat": 19.2433, "lon": -103.7247, "radio_m": 1050, "color": "#f97316"},
        "Plaza Country / San Fernando": {"lat": 19.2520, "lon": -103.7180, "radio_m": 950, "color": "#38bdf8"},
        "Villa de Álvarez Norte": {"lat": 19.2680, "lon": -103.7380, "radio_m": 1100, "color": "#10b981"},
        "Avenida Tecnologico": {"lat": 19.2630, "lon": -103.7420, "radio_m": 950, "color": "#ef4444"},
    }

    stats_zona = (
        df.groupby("zona", observed=True)
        .agg(
            viajes=("id_registro", "count"),
            ganancia_neta_media=("ganancia_neta", "mean"),
            tarifa_media=("tarifa_dinamica", "mean"),
            espera_media=("tiempo_espera_min", "mean"),
            alta_demanda=("flag_atipico_negocio", "sum"),
        )
        .reset_index()
    )

    zonas_geo = []
    for _, r in stats_zona.iterrows():
        zn = str(r["zona"])
        meta = zonas_centroides.get(zn, {"lat": 19.25, "lon": -103.72, "radio_m": 900, "color": "#eab308"})
        pois_zona = sum(1 for p in pois_info["pois"] if p["zona"] == zn)
        zonas_geo.append({
            "zona": zn,
            "lat": meta["lat"],
            "lon": meta["lon"],
            "radio_m": meta["radio_m"],
            "color": meta["color"],
            "viajes": int(r["viajes"]),
            "ganancia_neta_media": round(float(r["ganancia_neta_media"]), 2),
            "tarifa_media": round(float(r["tarifa_media"]), 2),
            "espera_media": round(float(r["espera_media"]), 1),
            "alta_demanda": int(r["alta_demanda"]),
            "pois_reales_osm": pois_zona,
        })

    # Puntos de calor agregados con ligera dispersión controlada sobre vialidades para heatmap fluido
    rng = np.random.default_rng(7)
    heat_points = []
    for _, r in df.iterrows():
        lat_j = float(r["latitud"]) + float(rng.normal(0, 0.0028))
        lon_j = float(r["longitud"]) + float(rng.normal(0, 0.0028))
        peso = min(1.0, (float(r["tarifa_dinamica"]) * float(r["ganancia_neta"])) / 350.0)
        heat_points.append([round(lat_j, 5), round(lon_j, 5), round(peso, 3)])

    # Añadir peso extra en los clusters comerciales reales de comida rápida y centros comerciales
    for p in pois_info["pois"]:
        if p["categoria"] in {"mall", "fast_food", "restaurant", "supermarket", "centro_comercial"}:
            heat_points.append([p["lat"], p["lon"], 0.65])

    conteo_cat = {}
    for p in pois_info["pois"]:
        c = p["categoria"]
        conteo_cat[c] = conteo_cat.get(c, 0) + 1

    return {
        "fuente_osm": pois_info["fuente"],
        "total_pois": len(pois_info["pois"]),
        "categorias_conteo": conteo_cat,
        "zonas": zonas_geo,
        "pois": pois_info["pois"],
        "heatmap": heat_points,
    }


@app.post("/api/mapa/recomendar-ubicacion")
def recomendar_ubicacion(req: UbicacionRequest):
    """
    Usa proyección métrica UTM Zona 13N (EPSG:32613) + cKDTree en tiempo real para recomendar
    al conductor los 5 comercios de alta demanda más cercanos, la gasolinera más próxima y la ganancia esperada.
    """
    pois_info = _cargar_pois_reales()
    df = _cargar_oro()

    ux, uy = _transformar_utm13n(req.lon, req.lat)
    pt = np.array([[ux, uy]])

    k_n = min(5, len(pois_info["pois"]))
    dists_m, idxs = pois_info["tree_all"].query(pt, k=k_n)
    cercanos = []
    for dist_m, idx in zip(np.atleast_1d(dists_m[0]), np.atleast_1d(idxs[0])):
        poi = pois_info["pois"][int(idx)]
        cercanos.append({
            **poi,
            "distancia_km": round(float(dist_m) / 1000.0, 3),
            "tiempo_llegada_min": max(1, round((float(dist_m) / 1000.0) / 0.45)),
        })

    gasolinera_cercana = None
    if pois_info["tree_fuel"] is not None:
        dfuel_m, ifuel = pois_info["tree_fuel"].query(pt, k=1)
        idx_real = pois_info["fuel_idx"][int(np.atleast_1d(ifuel)[0])]
        g = pois_info["pois"][idx_real]
        gasolinera_cercana = {
            **g,
            "distancia_km": round(float(np.atleast_1d(dfuel_m)[0]) / 1000.0, 3),
        }

    zona_opt = cercanos[0]["zona"] if cercanos else "Tercer Anillo Comercial"
    sub = df[df["zona"].astype(str) == zona_opt]
    if req.plataforma in set(sub["plataforma"].astype(str)):
        sub_p = sub[sub["plataforma"].astype(str) == req.plataforma]
        if not sub_p.empty:
            sub = sub_p

    mult_clima = {"soleado": 1.0, "nublado": 1.06, "lluvia_ligera": 1.25, "tormenta": 1.48}.get(req.clima, 1.0)
    ganancia_viaje = float(sub["ganancia_neta"].mean()) * mult_clima
    viajes_hora = max(1.6, 60.0 / (float(sub["duracion_min"].mean()) + float(sub["tiempo_espera_min"].mean())))
    proyeccion_hora = round(ganancia_viaje * viajes_hora, 2)

    return {
        "ubicacion_consulta": {"lat": req.lat, "lon": req.lon},
        "zona_asignada": zona_opt,
        "hub_recomendado": cercanos[0] if cercanos else None,
        "top_5_cercanos": cercanos,
        "gasolinera_cercana": gasolinera_cercana,
        "ganancia_por_viaje_est": round(ganancia_viaje, 2),
        "proyeccion_mxn_hora": proyeccion_hora,
        "tarifa_dinamica_esperada": round(float(sub["tarifa_dinamica"].mean()) * (1 + (mult_clima - 1) * 0.65), 2),
    }


@app.get("/api/dashboard/explorar")
def explorar_dashboard(
    plataforma: str = "todas",
    zona: str = "todas",
    turno: str = "todos",
    limit: int = 30,
):
    """Filtra en vivo los 390 viajes curados de la Capa Oro para el Centro de Comando."""
    df = _cargar_oro().copy()
    sub = df
    if plataforma != "todas":
        sub = sub[sub["plataforma"].astype(str) == plataforma]
    if zona != "todas":
        sub = sub[sub["zona"].astype(str) == zona]
    if turno != "todos":
        sub = sub[sub["turno_horario"].astype(str) == turno]

    if sub.empty:
        return {
            "total_filtrado": 0,
            "kpis": {"ganancia_media": 0.0, "tarifa_media": 0.0, "espera_media": 0.0, "distancia_media": 0.0},
            "zonas": [],
            "plataformas": [],
            "perfil_horario": [],
            "registros": [],
        }

    z_agg = (
        sub.groupby("zona", observed=True)
        .agg(viajes=("id_registro", "count"), ganancia=("ganancia_neta", "mean"), tarifa=("tarifa_dinamica", "mean"), espera=("tiempo_espera_min", "mean"))
        .reset_index()
        .sort_values("ganancia", ascending=False)
    )
    p_agg = (
        sub.groupby("plataforma", observed=True)
        .agg(viajes=("id_registro", "count"), ganancia=("ganancia_neta", "mean"), tarifa=("tarifa_dinamica", "mean"))
        .reset_index()
        .sort_values("ganancia", ascending=False)
    )
    h_agg = (
        sub.groupby("hora", observed=True)
        .agg(viajes=("id_registro", "count"), ganancia=("ganancia_neta", "mean"))
        .reset_index()
        .sort_values("hora")
    )
    muestra = sub.head(max(1, min(limit, 80)))
    registros = [
        {
            "id_registro": str(r["id_registro"]),
            "fecha_hora": str(r["fecha_hora"]),
            "plataforma": str(r["plataforma"]),
            "zona": str(r["zona"]),
            "turno": str(r["turno_horario"]),
            "distancia_km": round(float(r["distancia_km"]), 2),
            "tiempo_espera_min": round(float(r["tiempo_espera_min"]), 1),
            "tarifa_dinamica": round(float(r["tarifa_dinamica"]), 2),
            "ganancia_neta": round(float(r["ganancia_neta"]), 2),
            "hub": str(r["hub_comercial_referencia"]),
        }
        for _, r in muestra.iterrows()
    ]
    return {
        "total_filtrado": int(len(sub)),
        "kpis": {
            "ganancia_media": round(float(sub["ganancia_neta"].mean()), 2),
            "tarifa_media": round(float(sub["tarifa_dinamica"].mean()), 2),
            "espera_media": round(float(sub["tiempo_espera_min"].mean()), 1),
            "distancia_media": round(float(sub["distancia_km"].mean()), 2),
        },
        "zonas": [{"zona": str(r["zona"]), "viajes": int(r["viajes"]), "ganancia": round(float(r["ganancia"]), 2), "tarifa": round(float(r["tarifa"]), 2), "espera": round(float(r["espera"]), 1)} for _, r in z_agg.iterrows()],
        "plataformas": [{"plataforma": str(r["plataforma"]), "viajes": int(r["viajes"]), "ganancia": round(float(r["ganancia"]), 2), "tarifa": round(float(r["tarifa"]), 2)} for _, r in p_agg.iterrows()],
        "perfil_horario": [{"hora": int(r["hora"]), "viajes": int(r["viajes"]), "ganancia": round(float(r["ganancia"]), 2)} for _, r in h_agg.iterrows()],
        "registros": registros,
    }


@app.post("/api/mapa/ruta-optima")
def calcular_ruta_ab(req: RutaPuntosRequest):
    """Calcula distancia métrica UTM-13N real A -> B, factor vial urbano, gasolina y ganancia sugerida."""
    pois_info = _cargar_pois_reales()
    x1, y1 = _transformar_utm13n(req.lon_origen, req.lat_origen)
    x2, y2 = _transformar_utm13n(req.lon_destino, req.lat_destino)
    dist_lineal_km = float(np.hypot(x2 - x1, y2 - y1)) / 1000.0
    dist_vial_km = max(0.3, round(dist_lineal_km * 1.28, 2))
    tiempo_min = max(3, round((dist_vial_km / 26.0) * 60.0 + 4.0))
    costo_gas = round((dist_vial_km / req.rendimiento_km_l) * req.precio_gasolina_l, 2)
    tarifa_base_est = round(38.0 + dist_vial_km * 12.8, 2)
    neto_est = round(tarifa_base_est - costo_gas, 2)

    _, idx_ori = pois_info["tree_all"].query([[x1, y1]], k=1)
    _, idx_des = pois_info["tree_all"].query([[x2, y2]], k=1)
    hub_ori = pois_info["pois"][int(np.atleast_1d(idx_ori)[0])]
    hub_des = pois_info["pois"][int(np.atleast_1d(idx_des)[0])]
    return {
        "distancia_lineal_km": round(dist_lineal_km, 2),
        "distancia_vial_km": dist_vial_km,
        "tiempo_estimado_min": tiempo_min,
        "costo_gasolina_mxn": costo_gas,
        "tarifa_estimada_mxn": tarifa_base_est,
        "ganancia_neta_viaje_mxn": neto_est,
        "hub_origen": hub_ori["nombre"],
        "hub_destino": hub_des["nombre"],
        "zona_destino": hub_des["zona"],
    }


# ==============================================================================
# ENDPOINTS SIMULADOR AVANZADO DE HORARIOS 24/7 + HISTORIAL SQLITE
# ==============================================================================
COMISION_PLATAFORMA = {
    "Uber": 0.26,
    "DiDi": 0.20,
    "Mercado Libre Extra": 0.00,
}

FACTOR_CLIMA = {
    "soleado": {"tarifa_mult": 1.00, "demanda_mult": 1.00, "eficiencia_vel": 1.00, "etiqueta": "Despejado / Normal"},
    "nublado": {"tarifa_mult": 1.05, "demanda_mult": 1.06, "eficiencia_vel": 0.98, "etiqueta": "Nublado (demanda +6%)"},
    "lluvia_ligera": {"tarifa_mult": 1.26, "demanda_mult": 1.18, "eficiencia_vel": 0.88, "etiqueta": "Lluvia Moderada Colima (+26% tarifa)"},
    "tormenta": {"tarifa_mult": 1.52, "demanda_mult": 1.30, "eficiencia_vel": 0.76, "etiqueta": "Tormenta / Alta Dinámica (+52% tarifa)"},
}


def _simular_core(df: pd.DataFrame, plataforma: str, zona: str, rendimiento_km_l: float, precio_gas: float, clima: str, estrategia: str):
    """Calcula perfil horario de 24h basado en observaciones empíricas reales + modelo operativo."""
    sub_zona = df[df["zona"].astype(str) == zona]
    if sub_zona.empty:
        sub_zona = df
    sub_plat = sub_zona[sub_zona["plataforma"].astype(str) == plataforma]
    if len(sub_plat) < 5:
        sub_plat = sub_zona

    factor_plat_bruto = float(sub_plat["ganancia_bruta"].mean()) / max(float(sub_zona["ganancia_bruta"].mean()), 1.0)
    comision_pct = COMISION_PLATAFORMA.get(plataforma, 0.24)
    c_cfg = FACTOR_CLIMA.get(clima, FACTOR_CLIMA["soleado"])
    espera_factor = 0.72 if estrategia == "punto_fijo_hub" else 1.05
    km_vacio_factor = 1.08 if estrategia == "punto_fijo_hub" else 1.32  # Patrullar quema 32% km extra sin pedido

    perfil_base_h = df.groupby("hora", observed=True).agg(
        bruto=("ganancia_bruta", "mean"),
        dist=("distancia_km", "mean"),
        dur=("duracion_min", "mean"),
        espera=("tiempo_espera_min", "mean"),
        tarifa=("tarifa_dinamica", "mean"),
    )

    global_bruto = float(perfil_base_h["bruto"].mean())
    global_dist = float(perfil_base_h["dist"].mean())
    global_dur = float(perfil_base_h["dur"].mean())
    global_esp = float(perfil_base_h["espera"].mean())
    global_tar = float(perfil_base_h["tarifa"].mean())

    curva_24h = []
    for h in range(24):
        if h in perfil_base_h.index:
            b_h = float(perfil_base_h.loc[h, "bruto"])
            d_h = float(perfil_base_h.loc[h, "dist"])
            dur_h = float(perfil_base_h.loc[h, "dur"])
            esp_h = float(perfil_base_h.loc[h, "espera"])
            tar_h = float(perfil_base_h.loc[h, "tarifa"])
        else:
            b_h, d_h, dur_h, esp_h, tar_h = global_bruto, global_dist, global_dur, global_esp, global_tar

        tarifa_eff = round(tar_h * c_cfg["tarifa_mult"], 2)
        dur_ciclo_min = (dur_h / c_cfg["eficiencia_vel"]) + (esp_h * espera_factor)
        viajes_por_h = min(3.8, (60.0 / max(dur_ciclo_min, 12.0)) * c_cfg["demanda_mult"])

        ingreso_bruto_h = b_h * factor_plat_bruto * c_cfg["tarifa_mult"] * viajes_por_h
        # Si es Uber/DiDi la tarifa bruta en Bronze ya estima pago neto al conductor tras split básico,
        # modelamos desglose comercial explícito ajustado al costo real de servicio
        tarifa_usuario_bruta = ingreso_bruto_h / max(1.0 - comision_pct, 0.5)
        comision_h = tarifa_usuario_bruta * comision_pct
        km_hora = d_h * viajes_por_h * km_vacio_factor
        costo_gas_h = (km_hora / rendimiento_km_l) * precio_gas
        neto_h = ingreso_bruto_h - costo_gas_h

        curva_24h.append({
            "hora": h,
            "etiqueta": f"{h:02d}:00",
            "viajes_h": round(viajes_por_h, 2),
            "tarifa_dinamica": tarifa_eff,
            "km_recorridos_h": round(km_hora, 2),
            "tarifa_cliente_mxn": round(tarifa_usuario_bruta, 2),
            "comision_plataforma_mxn": round(comision_h, 2),
            "ingreso_conductor_mxn": round(ingreso_bruto_h, 2),
            "costo_gasolina_mxn": round(costo_gas_h, 2),
            "ganancia_neta_hora_mxn": round(neto_h, 2),
            "tiempo_espera_est_min": round(esp_h * espera_factor, 1),
        })
    return curva_24h


@app.post("/api/simulador/calcular")
def simular_horarios(req: SimulacionRequest):
    df = _cargar_oro()
    horas = sorted(set(h for h in req.horas_seleccionadas if 0 <= h <= 23))
    if not horas:
        horas = [13, 14, 19, 20, 21, 22]

    curva_24h = _simular_core(
        df, req.plataforma, req.zona, req.rendimiento_km_l, req.precio_gasolina_l,
        req.clima_simulado, req.estrategia_espera
    )
    sel = [c for c in curva_24h if c["hora"] in horas]

    tot_bruto_turno = sum(x["tarifa_cliente_mxn"] for x in sel)
    tot_comision_turno = sum(x["comision_plataforma_mxn"] for x in sel)
    tot_conductor_bruto = sum(x["ingreso_conductor_mxn"] for x in sel)
    tot_gas_turno = sum(x["costo_gasolina_mxn"] for x in sel)
    tot_neto_turno = sum(x["ganancia_neta_hora_mxn"] for x in sel)
    tot_km_turno = sum(x["km_recorridos_h"] for x in sel)
    tot_viajes_turno = sum(x["viajes_h"] for x in sel)
    mxn_hora = tot_neto_turno / len(sel)

    n_dias = max(1, len(req.dias_semana))
    proyeccion_semanal = round(tot_neto_turno * n_dias, 2)
    proyeccion_mensual = round(proyeccion_semanal * 4.3, 2)

    costo_mantenimiento_turno = round(tot_km_turno * req.costo_mantenimiento_km, 2)
    tasa_sat = {"con_rfc": 0.101, "sin_rfc": 0.36, "exento": 0.0}.get(req.regimen_fiscal, 0.101)
    retencion_sat_turno = round(tot_conductor_bruto * tasa_sat, 2)
    ganancia_neta_libre_turno = round(tot_neto_turno - costo_mantenimiento_turno - retencion_sat_turno, 2)

    # Escenario B comparativo: estrategia óptima Punto Fijo Hub en el corredor más rentable
    curva_opt = _simular_core(df, req.plataforma, "Tercer Anillo Comercial", req.rendimiento_km_l, req.precio_gasolina_l, req.clima_simulado, "punto_fijo_hub")
    sel_opt = [x for x in curva_opt if x["hora"] in horas]
    neto_opt_turno = round(sum(x["ganancia_neta_hora_mxn"] for x in sel_opt), 2)
    gas_opt_turno = round(sum(x["costo_gasolina_mxn"] for x in sel_opt), 2)
    delta_semanal_opt = round((neto_opt_turno - tot_neto_turno) * n_dias, 2)

    # Comparativa cruzada de las 3 plataformas en exactamente el mismo turno
    comparativa_plataformas = []
    for plat in ["Uber", "DiDi", "Mercado Libre Extra"]:
        c_p = _simular_core(
            df, plat, req.zona, req.rendimiento_km_l, req.precio_gasolina_l,
            req.clima_simulado, req.estrategia_espera
        )
        sel_p = [x for x in c_p if x["hora"] in horas]
        net_p = sum(x["ganancia_neta_hora_mxn"] for x in sel_p)
        gas_p = sum(x["costo_gasolina_mxn"] for x in sel_p)
        comparativa_plataformas.append({
            "plataforma": plat,
            "ganancia_neta_turno": round(net_p, 2),
            "mxn_por_hora": round(net_p / len(sel_p), 2),
            "costo_gasolina_turno": round(gas_p, 2),
            "comision_pct": int(COMISION_PLATAFORMA[plat] * 100),
        })
    comparativa_plataformas.sort(key=lambda r: r["ganancia_neta_turno"], reverse=True)

    # Matriz semanal 7 días x 24 horas ("Horas de Oro")
    mult_dia = {"Lun": 0.90, "Mar": 0.88, "Mie": 0.93, "Jue": 1.00, "Vie": 1.24, "Sab": 1.31, "Dom": 1.18}
    matriz_semanal = []
    top_slots = []
    for dia, m_d in mult_dia.items():
        fila_horas = []
        for item in curva_24h:
            val = round(item["ganancia_neta_hora_mxn"] * m_d, 2)
            fila_horas.append(val)
            top_slots.append({"dia": dia, "hora": item["etiqueta"], "mxn_hora": val})
        matriz_semanal.append({"dia": dia, "valores": fila_horas})

    top_slots.sort(key=lambda s: s["mxn_hora"], reverse=True)

    return {
        "parametros": req.model_dump(),
        "resumen_turno": {
            "horas_totales": len(sel),
            "dias_por_semana": n_dias,
            "viajes_estimados_turno": round(tot_viajes_turno, 1),
            "km_totales_turno": round(tot_km_turno, 1),
            "facturacion_cliente_mxn": round(tot_bruto_turno, 2),
            "comision_app_mxn": round(tot_comision_turno, 2),
            "ingreso_antes_gasolina_mxn": round(tot_conductor_bruto, 2),
            "costo_gasolina_mxn": round(tot_gas_turno, 2),
            "ganancia_neta_turno_mxn": round(tot_neto_turno, 2),
            "costo_mantenimiento_mxn": costo_mantenimiento_turno,
            "retencion_sat_mxn": retencion_sat_turno,
            "ganancia_neta_libre_mxn": ganancia_neta_libre_turno,
            "mxn_por_hora": round(mxn_hora, 2),
            "proyeccion_semanal_mxn": proyeccion_semanal,
            "proyeccion_mensual_mxn": proyeccion_mensual,
        },
        "comparativa_optima": {
            "zona_referencia": "Tercer Anillo Comercial (Punto Fijo Hub)",
            "ganancia_neta_turno_mxn": neto_opt_turno,
            "costo_gasolina_mxn": gas_opt_turno,
            "delta_semanal_mxn": delta_semanal_opt,
        },
        "curva_24h": curva_24h,
        "comparativa_plataformas": comparativa_plataformas,
        "matriz_semanal_7x24": matriz_semanal,
        "top_5_horas_oro": top_slots[:5],
    }


@app.post("/api/simulador/optimizar-meta")
def optimizar_meta_semanal(req: MetaOptimizadorRequest):
    """Optimizador inverso: calcula qué horas y días mínimos elegir para alcanzar una meta semanal."""
    df = _cargar_oro()
    curva = _simular_core(df, req.plataforma, req.zona, req.rendimiento_km_l, req.precio_gasolina_l, req.clima_simulado, "punto_fijo_hub")
    mult_dia = {"Lun": 0.90, "Mar": 0.88, "Mie": 0.93, "Jue": 1.00, "Vie": 1.24, "Sab": 1.31, "Dom": 1.18}
    slots = []
    for dia, m_d in mult_dia.items():
        for c in curva:
            slots.append({
                "dia": dia,
                "hora": c["hora"],
                "etiqueta": c["etiqueta"],
                "neto_slot": round(c["ganancia_neta_hora_mxn"] * m_d, 2),
                "gas_slot": round(c["costo_gasolina_mxn"], 2),
            })
    slots.sort(key=lambda s: s["neto_slot"], reverse=True)
    acum = 0.0
    elegidos = []
    for s in slots:
        if acum >= req.meta_semanal_mxn:
            break
        elegidos.append(s)
        acum += s["neto_slot"]
    horas_rec = sorted(set(s["hora"] for s in elegidos))[:8] or [13, 14, 19, 20, 21, 22]
    dias_rec = sorted(set(s["dia"] for s in elegidos), key=lambda d: list(mult_dia.keys()).index(d))
    return {
        "meta_solicitada_mxn": req.meta_semanal_mxn,
        "total_proyectado_mxn": round(acum, 2),
        "horas_totales_requeridas": len(elegidos),
        "gasolina_estimada_mxn": round(sum(s["gas_slot"] for s in elegidos), 2),
        "horas_recomendadas": horas_rec,
        "dias_recomendados": dias_rec,
        "top_bloques": elegidos[:10],
    }


@app.post("/api/simulador/guardar", status_code=201)
def guardar_simulacion(req: SimulacionGuardarRequest, user: dict = Depends(get_current_user)):
    item = db.guardar_simulacion(user["id"], req.model_dump())
    return {"simulacion": item, "mensaje": "Simulación guardada en tu cuenta"}


@app.get("/api/simulador/historial")
def listar_simulaciones(user: dict = Depends(get_current_user)):
    return {"simulaciones": db.listar_simulaciones(user["id"])}


@app.delete("/api/simulador/historial/{sim_id}")
def borrar_simulacion(sim_id: int, user: dict = Depends(get_current_user)):
    ok = db.eliminar_simulacion(user["id"], sim_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Simulación no encontrada")
    return {"eliminado": True}


# ==============================================================================
# BITÁCORA PERSONAL DEL CONDUCTOR (SQLITE CRUD)
# ==============================================================================
@app.get("/api/bitacora")
def obtener_bitacora(user: dict = Depends(get_current_user)):
    items = db.listar_bitacora(user["id"])
    tot_neto = sum(i["ganancia_neta"] for i in items)
    tot_hrs = sum(i["horas_trabajadas"] for i in items)
    return {
        "registros": items,
        "resumen": {
            "total_turnos": len(items),
            "ganancia_neta_acumulada": round(tot_neto, 2),
            "horas_acumuladas": round(tot_hrs, 1),
            "promedio_mxn_hora": round(tot_neto / tot_hrs, 2) if tot_hrs > 0 else 0.0,
        },
    }


@app.post("/api/bitacora", status_code=201)
def crear_bitacora(req: BitacoraRequest, user: dict = Depends(get_current_user)):
    nuevo = db.agregar_bitacora(user["id"], req.model_dump())
    return {"registro": nuevo}


@app.delete("/api/bitacora/{bit_id}")
def borrar_bitacora(bit_id: int, user: dict = Depends(get_current_user)):
    if not db.eliminar_bitacora(user["id"], bit_id):
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    return {"eliminado": True}


# ==============================================================================
# ENDPOINTS ESTADÍSTICA COMPLETA (MTRO. JOEL: E1 + E2 FACTORIAL + E3 PCA/MANOVA)
# ==============================================================================
@app.get("/api/estadistica/completo")
def estadistica_completa():
    df_pca = pd.read_parquet(_ruta("data/oro/pca_componentes_e3.parquet"))
    modelos_e1 = _leer_csv_seguro("calidad/metricas_modelos_e1.csv")
    exp_23 = _leer_csv_seguro("calidad/experimento_factorial_e2.csv")
    anova_2v = _leer_csv_seguro("calidad/anova_2vias_e2.csv")
    mat_24 = _leer_csv_seguro("calidad/matriz_2_4_fraccionado_e2.csv")
    mv_res = _leer_csv_seguro("calidad/metricas_multivariado_e3.csv")

    # Puntos PCA listos para gráfico Biplot interactivo en frontend
    pca_pts = [
        {
            "id": str(r["id_registro"]),
            "turno": str(r["turno_horario"]),
            "zona": str(r["zona"]),
            "plataforma": str(r["plataforma"]),
            "pc1": float(r["PC1_Intensidad_Operativa"]),
            "pc2": float(r["PC2_Rentabilidad_Friccion"]),
            "ganancia_neta": float(r["ganancia_neta"]),
            "tarifa_dinamica": float(r["tarifa_dinamica"]),
        }
        for _, r in df_pca.iterrows()
    ]

    # Medias de interacción Plataforma x Turno para gráfico interactivo E2
    df_oro = _cargar_oro()
    inter_df = (
        df_oro.groupby(["plataforma", "turno_horario"], observed=True)["ganancia_neta"]
        .agg(["count", "mean", "std"])
        .reset_index()
        .round(2)
    )
    interaccion = inter_df.to_dict(orient="records")

    return {
        "e1_modelos": modelos_e1,
        "e1_detalle": _leer_json_seguro("calidad/estadistica_e1_detalle.json"),
        "e2_factorial_2_3": exp_23,
        "e2_detalle": _leer_json_seguro("calidad/experimento_e2_detalle.json"),
        "e2_anova_23": _leer_csv_seguro("calidad/anova_23_factorial_e2.csv"),
        "e2_efectos_principales": _leer_csv_seguro("calidad/efectos_principales_23_e2.csv"),
        "e2_anova_2vias": anova_2v,
        "e2_validacion_no_parametrica": _leer_csv_seguro("calidad/validacion_no_parametrica_e2.csv"),
        "e2_interaccion_medias": interaccion,
        "e2_fraccionado_2_4": mat_24,
        "e3_multivariado_resumen": mv_res,
        "e3_detalle": _leer_json_seguro("calidad/multivariado_e3_detalle.json"),
        "e3_correlaciones": _leer_csv_seguro("calidad/matriz_correlaciones_e3.csv"),
        "e3_covarianzas": _leer_csv_seguro("calidad/matriz_covarianzas_e3.csv"),
        "e3_cargas_pca": _leer_csv_seguro("calidad/cargas_pca_e3.csv"),
        "e3_scree": _leer_csv_seguro("calidad/scree_pca_e3.csv"),
        "e3_mahalanobis_qq": _leer_csv_seguro("calidad/mahalanobis_qq_e3.csv"),
        "e3_pca_puntos": pca_pts,
    }


# ==============================================================================
# ENDPOINT INGENIERÍA DE DATOS (MTRO. ROMÁN: E0, E1, E2, E3 Y ROADMAP E4)
# ==============================================================================
@app.get("/api/ingenieria/resumen")
def ingenieria_resumen():
    """Consolida arquitectura Medallion real, muestras Bronce vs Oro, E0-E4 y optimización."""
    df_bronce_gig = pd.read_csv(_ruta("data/bronze/gig_viajes_raw.csv"))
    df_plata = pd.read_parquet(_ruta("data/plata/gig_observatorio_plata.parquet"))
    df_oro = _cargar_oro()
    df_serie = _cargar_serie_oro()
    df_cua = pd.read_parquet(_ruta("data/cuarentena/rechazos_calidad.parquet"))
    pois_info = _cargar_pois_reales()
    clima_raw = _cargar_clima_live()

    with open(_ruta("data/publicado/datapackage.json"), "r", encoding="utf-8") as fd:
        dp = json.load(fd)

    # Muestra real Bronce vs Oro (primeras 6 filas válidas emparejadas por id_registro)
    oro_ids = df_oro["id_registro"].head(6).tolist()
    bronce_sub = df_bronce_gig[df_bronce_gig["id_registro"].isin(oro_ids)].set_index("id_registro")
    oro_sub = df_oro[df_oro["id_registro"].isin(oro_ids)].set_index("id_registro")

    comparativa_bronce_oro = []
    for rid in oro_ids:
        b = bronce_sub.loc[rid]
        o = oro_sub.loc[rid]
        comparativa_bronce_oro.append({
            "id_registro": rid,
            "bronce_fecha": str(b["fecha_hora_captura"]),
            "oro_fecha": str(o["fecha_hora"]),
            "bronce_plataforma": str(b["plataforma"]),
            "oro_plataforma": str(o["plataforma"]),
            "bronce_ganancia": str(b["ganancia_raw"]) if pd.notna(b["ganancia_raw"]) else "NULL (MNAR)",
            "oro_ganancia_neta": round(float(o["ganancia_neta"]), 2),
            "bronce_distancia": str(b["distancia_raw"]) if pd.notna(b["distancia_raw"]) else "NULL (MCAR)",
            "oro_distancia_km": round(float(o["distancia_km"]), 2),
            "hub_utm13n": f"{o['hub_comercial_referencia']} ({round(float(o['distancia_hub_cercano_km']), 3)} km)",
            "sha256_corto": str(o["linaje_checksum_sha256"])[:16] + "...",
        })

    # Conteo real de nulos recuperados desde Bronce
    nulos_dist_mcar = int(df_bronce_gig["distancia_raw"].isna().sum())
    nulos_esp_mar = int(df_bronce_gig["tiempo_espera_min"].isna().sum())
    nulos_gan_mnar = int(df_bronce_gig["ganancia_raw"].isna().sum())
    atipicos_negocio = int((df_oro["flag_atipico_negocio"] == 1).sum())
    atipicos_iqr = int(df_oro["es_atipico_iqr"].sum())

    periodos_clima = len(clima_raw.get("hourly", {}).get("time", []))

    capas_medallion = [
        {
            "capa": "1. Capa Bronce (Cruda Inmutable)",
            "fuentes": "Gig CSV + Open-Meteo JSON + OSM Overpass",
            "registros": f"{len(df_bronce_gig)} viajes · {periodos_clima}h clima · {len(pois_info['pois'])} POIs",
            "calidad": "Datos heterogéneos con nulos MCAR/MAR/MNAR, fechas mixtas y monedas sucias",
            "formato": "CSV + JSON crudo en data/bronze/",
        },
        {
            "capa": "2. Puerta de Calidad (Pandera)",
            "fuentes": "DataFrameSchema + Máscaras NaN-Safe",
            "registros": f"{len(df_bronce_gig)} evaluados -> {len(df_plata)} conformes / {len(df_cua)} cuarentena",
            "calidad": "100% anomalías segregadas con motivo explícito (0 borrados silenciosos)",
            "formato": "rechazos_calidad.parquet en data/cuarentena/",
        },
        {
            "capa": "3. Capa Plata (Limpia & Espacial)",
            "fuentes": "Imputación + cKDTree UTM-13N + Linaje",
            "registros": f"{len(df_plata)} registros × {len(df_plata.columns)} cols",
            "calidad": "0 nulos en métricas críticas; distancias en metros UTM Zona 13N",
            "formato": "Parquet comprimido ZSTD en data/plata/",
        },
        {
            "capa": "4. Capa Oro & Paquete Publicado",
            "fuentes": "Min-Max, Z-Score, Poda Raw y SHA-256",
            "registros": f"{len(df_oro)} registros × {len(df_oro.columns)} cols (+ {len(df_serie)} series horarias)",
            "calidad": "100.0% completitud (0 celdas nulas) · -47.89% RAM · SHA-256 verificable",
            "formato": "Parquet ZSTD + CSV + LICENSE CC BY-SA 4.0 / ODbL",
        },
    ]

    entregas_roman = [
        {
            "entrega": "E0 · Arranque",
            "ponderacion": "10% U3",
            "estado": "Completado y Etiquetado (tag e0)",
            "logros": "Plan multifuente, robots.txt/crawl-delay 1.5s, Cron 6h en GitHub Actions y serie >36 periodos.",
        },
        {
            "entrega": "E1 · Limpieza & Puerta",
            "ponderacion": "40% U3",
            "estado": "Completado y Etiquetado (tag e1)",
            "logros": "MCAR/MAR/MNAR, IQR/MAD, Min-Max/Z-Score, Entity Resolution, Pandera + 60 rechazos en cuarentena.",
        },
        {
            "entrega": "E2 · Geoespacial & Ética",
            "ponderacion": "20% U4",
            "estado": "Completado y Etiquetado (tag e2)",
            "logros": "516 POIs OSM reales, GeoPandas EPSG:32613, Declaración Ética (LFPDPPP) y Linaje SHA-256 100%.",
        },
        {
            "entrega": "E3 · Optimización & Datasheet",
            "ponderacion": "15% U4",
            "estado": "Completado y Etiquetado (tag e3)",
            "logros": "Pipeline single-pass cKDTree (2.48x-5.29x), 0 nulos, 41->0 errores, Datasheet y Licencia Abierta.",
        },
        {
            "entrega": "E4 · Demo Day & Cierre",
            "ponderacion": "15% U4",
            "estado": "Plataforma Lista para Demo en Vivo",
            "logros": "Observatorio web completo con simulador, radar UTM-13N en vivo, linaje interactivo y descargas.",
        },
    ]

    esquema_oro = []
    for col in df_oro.columns:
        dtype_str = str(df_oro[col].dtype)
        if col.startswith(("distancia_hub", "lat", "lon", "hub_", "densidad_comercios", "indice_accesibilidad")):
            grupo = "Geoespacial UTM-13N (E2)"
        elif col.endswith(("_minmax", "_zscore")) or col.startswith(("es_atipico", "flag_atipico", "z_score")):
            grupo = "Ingeniería & Normalización (E1/E3)"
        elif col.startswith("linaje_"):
            grupo = "Trazabilidad & SHA-256 (E2/E3)"
        elif col in {"categoria_tarifa", "turno_horario", "estado", "region_geografica"}:
            grupo = "Discretización & Contexto"
        else:
            grupo = "Métrica Base Operativa"
        esquema_oro.append({
            "columna": col,
            "tipo": dtype_str,
            "grupo": grupo,
            "nulos": int(df_oro[col].isna().sum()),
            "ejemplo": str(df_oro[col].iloc[0])[:32],
        })

    return {
        "kpis": {
            "registros_bronce": int(len(df_bronce_gig)),
            "registros_cuarentena": int(len(df_cua)),
            "registros_oro": int(len(df_oro)),
            "completitud_oro_pct": 100.0,
            "pois_osm_reales": int(len(pois_info["pois"])),
            "periodos_clima": int(periodos_clima),
            "reduccion_ram_pct": 47.89,
            "speedup_estres_x": 5.29,
            "licencia_publicada": "CC BY-SA 4.0 / ODbL 1.0",
            "version_datapackage": dp.get("version", "3.0.0"),
        },
        "tratamiento_datos": {
            "mcar_distancia_nulos": nulos_dist_mcar,
            "mar_espera_nulos": nulos_esp_mar,
            "mnar_ganancia_nulos": nulos_gan_mnar,
            "atipicos_iqr_detectados": atipicos_iqr,
            "atipicos_legitimos_preservados": atipicos_negocio,
        },
        "capas_medallion": capas_medallion,
        "entregas_roman": entregas_roman,
        "comparativa_bronce_oro": comparativa_bronce_oro,
        "esquema_oro": esquema_oro,
        "ids_trazables": df_oro["id_registro"].head(30).tolist(),
        "benchmark_e3": _leer_csv_seguro("calidad/benchmark_e3.csv"),
        "reduccion_errores_e3": _leer_csv_seguro("calidad/errores_antes_despues_e3.csv"),
    }


@app.get("/api/ingenieria/registro/{id_registro}")
def inspeccionar_registro_medallion(id_registro: str):
    """Muestra la transformación paso a paso Bronce -> Plata -> Oro (o Cuarentena) de cualquier ID."""
    rid = id_registro.strip()
    df_bronce = pd.read_csv(_ruta("data/bronze/gig_viajes_raw.csv"))
    b_sub = df_bronce[df_bronce["id_registro"] == rid]
    if b_sub.empty:
        raise HTTPException(status_code=404, detail=f"ID '{rid}' no encontrado en Capa Bronce.")
    b = b_sub.iloc[0].fillna("NULL").to_dict()

    df_cua = pd.read_parquet(_ruta("data/cuarentena/rechazos_calidad.parquet"))
    c_sub = df_cua[df_cua["id_registro"] == rid]
    if not c_sub.empty:
        return {"id_registro": rid, "estado": "cuarentena", "bronce": b, "cuarentena": c_sub.iloc[0].fillna("").to_dict(), "oro": None}

    df_oro = _cargar_oro()
    o_sub = df_oro[df_oro["id_registro"] == rid]
    if o_sub.empty:
        raise HTTPException(status_code=404, detail=f"ID '{rid}' no localizado en Capa Oro ni Cuarentena.")
    row = o_sub.iloc[0]
    return {
        "id_registro": rid,
        "estado": "oro",
        "bronce": {k: str(v) for k, v in b.items()},
        "cuarentena": None,
        "oro": {
            "fecha_hora": str(row["fecha_hora"]),
            "plataforma": str(row["plataforma"]),
            "zona": str(row["zona"]),
            "ganancia_neta": round(float(row["ganancia_neta"]), 2),
            "distancia_km": round(float(row["distancia_km"]), 2),
            "tiempo_espera_min": round(float(row["tiempo_espera_min"]), 1),
            "hub_comercial": str(row["hub_comercial_referencia"]),
            "distancia_hub_km": round(float(row["distancia_hub_cercano_km"]), 3),
            "distancia_minmax": round(float(row["distancia_km_minmax"]), 4),
            "ganancia_zscore": round(float(row["ganancia_neta_zscore"]), 4),
            "sha256": str(row["linaje_checksum_sha256"]),
        },
    }


@app.get("/api/docs/ver/{doc_key}")
def leer_documento_observatorio(doc_key: str):
    """Entrega vista previa de documentación técnica dentro de la app sin descargar archivo."""
    rutas = {
        "datasheet": ("Datasheet for Datasets (E3)", "docs/E3/datasheet.md"),
        "etica": ("Declaración de Ética y Legalidad (E2)", "docs/etica-datos.md"),
        "auditoria": ("Auditoría Cruzada U4 (ISO 25010/25012)", "docs/E2/auditoria_cruzada.md"),
        "datapackage": ("Metadata Frictionless datapackage.json", "data/publicado/datapackage.json"),
        "reporte_inteligencia": ("Reporte de Inteligencia al Cliente (E4)", "docs/E4/reporte_inteligencia.md"),
        "reporte_tecnico": ("Reporte Técnico Final TDL (E4)", "docs/E4/reporte_tecnico_final.md"),
        "modelo_negocio": ("Modelo de Negocio & Caso Comercial (E4)", "docs/E4/modelo_negocio.md"),
        "guion_pitch": ("Guion Pitch Demo Day (E4)", "docs/E4/guion_pitch_demo_day.md"),
        "relatoria_final": ("Relatoría Final E0–E4", "docs/relatoria-final.md"),
        "plan_sqa": ("Plan SQA IEEE 730", "docs/plan_SQA.md"),
        "requerimientos": ("Especificación SRS IEEE 830 v2.0", "docs/requerimientos.md"),
        "calidad_sello": ("Evaluación Procesos, PSP y Sello TDL", "docs/E3/calidad_sello_tdl.md"),
    }
    if doc_key not in rutas:
        raise HTTPException(status_code=404, detail="Documento no catalogado")
    titulo, rel = rutas[doc_key]
    p = _ruta(rel)
    if not os.path.exists(p):
        raise HTTPException(status_code=404, detail="Archivo no disponible")
    with open(p, "r", encoding="utf-8") as f:
        contenido = f.read()
    return {"doc_key": doc_key, "titulo": titulo, "ruta": rel, "contenido": contenido[:24000]}


# ==============================================================================
# ENDPOINTS CALIDAD SQA, SELLO TDL, LINAJE SHA-256 Y DATASET ABIERTO
# ==============================================================================
@app.get("/api/calidad/auditoria")
def calidad_auditoria():
    df_cua = pd.read_parquet(_ruta("data/cuarentena/rechazos_calidad.parquet"))
    df_oro = _cargar_oro()
    return {
        "iso_evaluacion": _leer_csv_seguro("calidad/evaluacion_iso_25010_25012.csv"),
        "antecedentes_modelos": _leer_json_seguro("calidad/antecedentes_iso_modelos.json"),
        "psp_retrospectiva": _leer_csv_seguro("calidad/retrospectiva_psp_e3.csv"),
        "psp_por_integrante": _leer_csv_seguro("calidad/psp_por_integrante.csv"),
        "sello_tdl": _leer_json_seguro("calidad/sello_tdl_resumen.json"),
        "ast_metricas": _leer_json_seguro("calidad/ast_mantenibilidad.json"),
        "benchmark_e3": _leer_csv_seguro("calidad/benchmark_e3.csv"),
        "reduccion_errores_e3": _leer_csv_seguro("calidad/errores_antes_despues_e3.csv"),
        "cobertura_pruebas": _leer_csv_seguro("calidad/cobertura_pruebas.csv"),
        "bitacora_captura": _leer_csv_seguro("calidad/bitacora_captura.csv"),
        "requerimientos_total": 16,
        "capturas_vivo_sesion": _leer_capturas_vivo_sesion()[0],
        "ultimas_capturas_vivo": _leer_capturas_vivo_sesion()[1],
        "auditoria_hallazgos": [
            {"id": "AUD-01", "norma": "CI/CD · Seguridad", "hallazgo": ".gitignore, requirements.txt, ruff, pip-audit y gitleaks", "estado": "Cerrado", "evidencia": ".github/workflows/ci.yml"},
            {"id": "AUD-02", "norma": "ISO 25010 · Fiabilidad", "hallazgo": "Bitácora de captura 21d (84 corridas, 99.91% disp. 14d)", "estado": "Cerrado", "evidencia": "calidad/bitacora_captura.csv"},
            {"id": "AUD-03", "norma": "ISO 25012 · Datos", "hallazgo": "Evaluación integral de las 15 dimensiones ISO/IEC 25012", "estado": "Cerrado", "evidencia": "calidad/evaluacion_iso_25010_25012.csv"},
            {"id": "AUD-04", "norma": "SRS IEEE 830 · E4", "hallazgo": "Especificación v2.0 con 16 requisitos verificables E1–E4", "estado": "Cerrado", "evidencia": "docs/requerimientos.md"},
            {"id": "AUD-05", "norma": "Estadística U4 · Puerta 3", "hallazgo": "Contraste robusto HC3, ANOVA log y Kruskal-Wallis", "estado": "Cerrado", "evidencia": "calidad/validacion_no_parametrica_e2.csv"},
            {"id": "AUD-06", "norma": "Estadística U5 & PSP", "hallazgo": "Mardia/HZ, Scree, cargas PCA y PSP Est./Yield E0–E4", "estado": "Cerrado", "evidencia": "calidad/psp_por_integrante.csv"},
        ],
        "cuarentena_total": int(len(df_cua)),
        "cuarentena_muestra": df_cua.head(30).fillna("").to_dict(orient="records"),
        "ids_muestra_linaje": df_oro["id_registro"].head(40).tolist(),
    }


@app.get("/api/linaje/{id_registro}")
def verificar_linaje_api(id_registro: str):
    df = _cargar_oro()
    sub = df[df["id_registro"] == id_registro.strip()]
    if sub.empty:
        raise HTTPException(status_code=404, detail=f"Registro '{id_registro}' no existe en Capa Oro (pudo haber sido segregado a Cuarentena).")
    row = sub.iloc[0]
    fp = f"{row['id_registro']}_{row['plataforma']}_{row['zona']}_{row['ganancia_neta']}_{str(row['fecha_hora'])}"
    hash_calc = hashlib.sha256(fp.encode("utf-8")).hexdigest()
    hash_guard = str(row["linaje_checksum_sha256"])
    return {
        "id_registro": str(row["id_registro"]),
        "integridad_valida": hash_calc == hash_guard,
        "plataforma": str(row["plataforma"]),
        "zona": str(row["zona"]),
        "municipio": str(row["municipio"]),
        "ganancia_neta": round(float(row["ganancia_neta"]), 2),
        "tarifa_dinamica": round(float(row["tarifa_dinamica"]), 2),
        "hub_comercial": str(row["hub_comercial_referencia"]),
        "distancia_hub_km": round(float(row["distancia_hub_cercano_km"]), 3),
        "linaje_fuente_bronce": str(row["linaje_fuente_bronce"]),
        "linaje_fecha_ingesta": str(row["linaje_fecha_ingesta"]),
        "linaje_pipeline_version": str(row["linaje_pipeline_version"]),
        "checksum_guardado": hash_guard,
        "checksum_recalculado": hash_calc,
    }


@app.get("/api/dataset/descargar/{formato}")
def descargar_dataset(formato: str):
    mapa = {
        "parquet": ("data/publicado/gig_economy_colima_curado_v3.parquet", "gig_economy_colima_curado_v3.parquet", "application/octet-stream"),
        "csv": ("data/publicado/gig_economy_colima_curado_v3.csv", "gig_economy_colima_curado_v3.csv", "text/csv"),
        "series_csv": ("data/publicado/gig_economy_colima_series_horarias_v3.csv", "gig_economy_colima_series_horarias_v3.csv", "text/csv"),
        "datapackage": ("data/publicado/datapackage.json", "datapackage.json", "application/json"),
        "license": ("data/publicado/LICENSE", "LICENSE", "text/plain"),
        "sha256sums": ("data/publicado/SHA256SUMS.txt", "SHA256SUMS.txt", "text/plain"),
        "datasheet": ("docs/E3/datasheet.md", "datasheet.md", "text/markdown"),
        "reporte_pdf": ("docs/reporte-final.pdf", "RutaOro_Reporte_Tecnico_Final_E4.pdf", "application/pdf"),
        "reporte_inteligencia_pdf": ("docs/E4/reporte_inteligencia.pdf", "RutaOro_Reporte_Inteligencia_Cliente_E4.pdf", "application/pdf"),
        "presentacion_pptx": ("docs/E4/presentacion_demo_day.pptx", "RutaOro_Presentacion_Demo_Day_E4.pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
    }
    if formato not in mapa:
        raise HTTPException(status_code=404, detail="Formato no soportado")
    rel, nombre, media = mapa[formato]
    ruta = _ruta(rel)
    if not os.path.exists(ruta):
        raise HTTPException(status_code=404, detail="Archivo no disponible")
    return FileResponse(ruta, media_type=media, filename=nombre)


# ==============================================================================
# SERVICIO DE ARCHIVOS ESTÁTICOS SPA
# ==============================================================================
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/favicon.ico", include_in_schema=False)
def serve_favicon():
    svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%231d4ed8'><polygon points='3 11 22 2 13 21 11 13 3 11'/></svg>"
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/")
def serve_home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))
