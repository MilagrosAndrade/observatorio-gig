"""
Suites de pruebas unitarias y de integración para la Entrega E2:
1. Verificación de la fuente especializada geoespacial (OpenStreetMap / DENUE).
2. Procesamiento espacial con GeoPandas (CRS y proyecciones métricas).
3. Linaje de datos y trazabilidad completa (Data Lineage) en Capa Oro.
4. Integridad criptográfica SHA-256.
5. Verificación del mapa cartográfico interactivo de Folium.
"""
import os
import json
import hashlib
import pytest
import pandas as pd
import geopandas as gpd

def test_fuente_geoespacial_bronce():
    """Verifica que el archivo geoespacial en Capa Bronce sea válido y contenga los POIs esperados."""
    ruta = "data/bronze/geo_establecimientos_colima_raw.json"
    assert os.path.exists(ruta), f"No existe el archivo de Capa Bronce: {ruta}"
    
    with open(ruta, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    assert "metadata" in data
    assert "features" in data
    assert len(data["features"]) >= 100, f"Se esperaban al menos 100 POIs, se encontraron {len(data['features'])}"
    
    # Comprobar campos clave en el primer POI
    poi = data["features"][0]
    for col in ["id_poi", "nombre_comercial", "categoria_servicio", "latitud", "longitud", "zona_urbana", "linaje_hash"]:
        assert col in poi, f"Falta el atributo {col} en el POI"

def test_procesamiento_geopandas_utm():
    """Verifica que GeoPandas procese los puntos con CRS geográfico y proyecte a métrico."""
    from extractores.geo_extractor import extraer_puntos_interes_comerciales
    from src.pipeline_e2_geo import cargar_fuente_geoespacial
    
    gdf_pois = cargar_fuente_geoespacial()
    assert isinstance(gdf_pois, gpd.GeoDataFrame)
    assert gdf_pois.crs == "EPSG:4326"
    
    # Proyección a UTM métrico
    gdf_utm = gdf_pois.to_crs(epsg=32613)
    assert gdf_utm.crs.to_epsg() == 32613
    assert not gdf_utm.empty

def test_linaje_capa_oro_completitud():
    """Verifica que el 100% de los registros en Capa Oro contengan metadatos de linaje."""
    ruta_oro = "data/oro/gig_observatorio_oro.parquet"
    assert os.path.exists(ruta_oro), f"No existe {ruta_oro}"
    
    df_oro = pd.read_parquet(ruta_oro)
    assert not df_oro.empty
    
    columnas_linaje = [
        "linaje_fuente_bronce",
        "linaje_fecha_ingesta",
        "linaje_pipeline_version",
        "linaje_checksum_sha256",
        "distancia_hub_cercano_km",
        "densidad_comercios_zona",
        "hub_comercial_referencia"
    ]
    
    for col in columnas_linaje:
        assert col in df_oro.columns, f"Falta columna de linaje/geoespacial en Capa Oro: {col}"
        assert df_oro[col].isna().sum() == 0, f"Columna {col} tiene valores nulos en Capa Oro"

def test_verificacion_criptografica_sha256():
    """Verifica que el checksum SHA-256 coincida con la huella digital calculada."""
    from src.verificar_linaje import auditar_linaje_global
    
    # Debe pasar la auditoría al 100%
    exito_auditoria = auditar_linaje_global()
    assert exito_auditoria is True, "La auditoría global de linaje encontró registros inconsistentes"

def test_mapa_interactivo_folium_valido():
    """Verifica que el mapa interactivo en HTML exista y contenga capas cartográficas."""
    ruta_mapa = "docs/E2/mapa_geoespacial_colima.html"
    assert os.path.exists(ruta_mapa), f"Falta el mapa cartográfico en {ruta_mapa}"
    
    tamano_kb = os.path.getsize(ruta_mapa) / 1024.0
    assert tamano_kb > 20.0, f"El mapa HTML es demasiado pequeño ({tamano_kb:.1f} KB), posible error de generación"
    
    with open(ruta_mapa, "r", encoding="utf-8") as f:
        contenido = f.read()
        
    assert "leaflet" in contenido.lower() or "folium" in contenido.lower()
    assert "Zentralia" in contenido or "Tercer Anillo" in contenido
