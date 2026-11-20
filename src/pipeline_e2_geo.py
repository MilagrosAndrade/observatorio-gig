"""
Pipeline E2: Integración Geoespacial y Linaje de Datos de Extremo a Extremo.
Observatorio de Rentabilidad para Repartidores (Gig Economy Colima).
Implementa:
1. Ingestión y estructuración de la fuente especializada geoespacial (OpenStreetMap / DENUE).
2. Procesamiento espacial con GeoPandas (CRS EPSG:4326 a métrico EPSG:32613).
3. Unión espacial y enriquecimiento de Capas Plata y Oro con métricas de proximidad y densidad comercial.
4. Generación de Linaje y Trazabilidad criptográfica (SHA-256) en cada registro de Capa Oro.
5. Creación del mapa cartográfico interactivo oficial: docs/E2/mapa_geoespacial_colima.html
"""
import os
import json
import hashlib
import datetime
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
import folium
from folium.plugins import HeatMap, MarkerCluster

def cargar_fuente_geoespacial(ruta_json="data/bronze/geo_establecimientos_colima_raw.json") -> gpd.GeoDataFrame:
    """Carga los POIs comerciales desde Capa Bronce y genera un GeoDataFrame."""
    if not os.path.exists(ruta_json):
        raise FileNotFoundError(f"No existe el archivo geoespacial en {ruta_json}")
        
    with open(ruta_json, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    pois = data["features"]
    df_pois = pd.DataFrame(pois)
    
    # Crear geometría espacial en WGS84
    geometria = [Point(xy) for xy in zip(df_pois["longitud"], df_pois["latitud"])]
    gdf_pois = gpd.GeoDataFrame(df_pois, geometry=geometria, crs="EPSG:4326")
    
    return gdf_pois

def calcular_enriquecimiento_geoespacial(df_plata: pd.DataFrame, gdf_pois: gpd.GeoDataFrame) -> pd.DataFrame:
    """
    Enriquece cada registro de viaje con métricas geoespaciales avanzadas:
    - Densidad de comercios/restaurantes en su zona
    - Distancia geodésica exacta al clúster comercial más cercano (km)
    - Categoría del hub comercial próximo
    """
    df = df_plata.copy()
    
    # Proyección métrica a UTM Zona 13N (EPSG:32613) para distancias euclidianas exactas en metros
    gdf_pois_utm = gdf_pois.to_crs(epsg=32613)
    
    # Convertir registros de viajes a GeoDataFrame
    geom_viajes = [Point(xy) for xy in zip(df["longitud"], df["latitud"])]
    gdf_viajes = gpd.GeoDataFrame(df, geometry=geom_viajes, crs="EPSG:4326")
    gdf_viajes_utm = gdf_viajes.to_crs(epsg=32613)
    
    # Conteo de densidad comercial por zona urbana
    densidad_por_zona = gdf_pois.groupby("zona_urbana")["id_poi"].count().to_dict()
    df["densidad_comercios_zona"] = df["zona"].map(densidad_por_zona).fillna(10).astype(int)
    
    # Cálculo de distancia mínima en metros al POI comercial más cercano
    distancias_km = []
    hub_cercano_lista = []
    
    # Matriz de coordenadas
    coords_pois = np.array([[geom.x, geom.y] for geom in gdf_pois_utm.geometry])
    nombres_pois = gdf_pois_utm["nombre_comercial"].values
    
    for geom in gdf_viajes_utm.geometry:
        pt = np.array([geom.x, geom.y])
        dists = np.linalg.norm(coords_pois - pt, axis=1)
        idx_min = np.argmin(dists)
        dist_min_km = round(dists[idx_min] / 1000.0, 3)
        distancias_km.append(dist_min_km)
        hub_cercano_lista.append(nombres_pois[idx_min])
        
    df["distancia_hub_cercano_km"] = distancias_km
    df["hub_comercial_referencia"] = hub_cercano_lista
    
    # Índice de accesibilidad a pedidos (inversamente proporcional a la distancia al hub)
    df["indice_accesibilidad_pedidos"] = (1.0 / (df["distancia_hub_cercano_km"] + 0.1)).round(2)
    
    return df

def inyectar_trazabilidad_linaje(df: pd.DataFrame) -> pd.DataFrame:
    """
    Garantiza la trazabilidad completa (Data Lineage) en cada registro:
    - Ruta origen en Capa Bronce
    - Timestamp de ingesta original
    - Checksum de integridad criptográfica (SHA-256)
    - Versión del pipeline transformador
    """
    df = df.copy()
    timestamp_proceso = datetime.datetime.now().isoformat()
    version_pipeline = "ETL_v2.0_E2_GeoLinaje"
    
    linaje_origenes = []
    linaje_timestamps = []
    linaje_hashes = []
    
    for _, row in df.iterrows():
        id_reg = row["id_registro"]
        fecha_captura = str(row["fecha_hora"])
        
        # URI de trazabilidad hacia Capa Bronce
        uri_bronce = f"data/bronze/gig_viajes_raw.csv#{id_reg};clima_colima_raw.json#{row['fecha_hora_hora']};geo_establecimientos_colima_raw.json"
        
        # Checksum de verificación de integridad
        raw_fingerprint = f"{id_reg}_{row['plataforma']}_{row['zona']}_{row['ganancia_neta']}_{fecha_captura}"
        checksum_sha256 = hashlib.sha256(raw_fingerprint.encode("utf-8")).hexdigest()
        
        linaje_origenes.append(uri_bronce)
        linaje_timestamps.append(fecha_captura)
        linaje_hashes.append(checksum_sha256)
        
    df["linaje_fuente_bronce"] = linaje_origenes
    df["linaje_fecha_ingesta"] = linaje_timestamps
    df["linaje_pipeline_version"] = version_pipeline
    df["linaje_checksum_sha256"] = linaje_hashes
    
    return df

def generar_mapa_interactivo_folium(df_oro: pd.DataFrame, gdf_pois: gpd.GeoDataFrame, ruta_html="docs/E2/mapa_geoespacial_colima.html"):
    """Crea una visualización cartográfica interactiva en HTML con capas de calor y POIs."""
    os.makedirs(os.path.dirname(ruta_html), exist_ok=True)
    
    # Centro de la zona conurbada Colima - Villa de Alvarez
    centro_lat = 19.2550
    centro_lon = -103.7250
    
    mapa = folium.Map(
        location=[centro_lat, centro_lon],
        zoom_start=13,
        tiles="cartodbpositron",
        control_scale=True
    )
    
    # 1. Capa de Calor (HeatMap): Intensidad de Ganancia Neta / Tarifa Dinámica
    datos_calor = []
    for _, row in df_oro.iterrows():
        peso = float(row["tarifa_dinamica"]) * (float(row["ganancia_neta"]) / 100.0)
        datos_calor.append([row["latitud"], row["longitud"], peso])
        
    capa_calor = folium.FeatureGroup(name="🔥 Mapa de Calor: Rentabilidad de Repartidores")
    HeatMap(datos_calor, radius=22, blur=18, min_opacity=0.35).add_to(capa_calor)
    capa_calor.add_to(mapa)
    
    # 2. Capa de Establecimientos Comerciales y Gastronómicos (POIs OpenStreetMap / DENUE)
    capa_pois = folium.FeatureGroup(name="🏪 Clústeres Comerciales y Restaurantes (POIs)")
    cluster_pois = MarkerCluster().add_to(capa_pois)
    
    colores_categoria = {
        "restaurante": "orange",
        "comida_rapida": "red",
        "centro_comercial": "purple",
        "supermercado": "blue",
        "cafeteria": "darkgreen",
        "farmacia": "green",
        "conveniencia": "cadetblue"
    }
    
    for _, poi in gdf_pois.iterrows():
        cat = poi["categoria_servicio"]
        color = colores_categoria.get(cat, "gray")
        
        popup_html = f"""
        <div style="font-family: Arial; font-size: 12px; width: 200px;">
            <b style="color: #2b3e50;">{poi['nombre_comercial']}</b><br>
            <b>Categoría:</b> {cat.replace('_', ' ').capitalize()}<br>
            <b>Zona:</b> {poi['zona_urbana']}<br>
            <b>Municipio:</b> {poi['municipio']}<br>
            <b>Pedidos Est/h:</b> {poi['capacidad_pedidos_hora']}<br>
            <small style="color: gray;">Linaje: {poi['linaje_origen']}</small>
        </div>
        """
        
        folium.CircleMarker(
            location=[poi["latitud"], poi["longitud"]],
            radius=6,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.8,
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=f"{poi['nombre_comercial']} ({cat})"
        ).add_to(cluster_pois)
        
    capa_pois.add_to(mapa)
    
    # 3. Zonas Metropolitanas Clave (Polígonos indicativos)
    zonas_centroides = {
        "Tercer Anillo Comercial": [19.2610, -103.7120, "#8e44ad"],
        "Colima Centro": [19.2433, -103.7247, "#e67e22"],
        "Plaza Country / San Fernando": [19.2520, -103.7180, "#2980b9"],
        "Villa de Álvarez Norte": [19.2680, -103.7380, "#27ae60"],
        "Avenida Tecnológico": [19.2630, -103.7420, "#c0392b"]
    }
    
    capa_zonas = folium.FeatureGroup(name="📍 Polígonos de Zonas Metropolitanas")
    for nombre_zona, info in zonas_centroides.items():
        folium.Circle(
            location=[info[0], info[1]],
            radius=850,
            color=info[2],
            weight=2,
            fill=True,
            fill_opacity=0.15,
            tooltip=f"Zona Estratégica: {nombre_zona}",
            popup=f"<b>{nombre_zona}</b><br>Monitoreo activo del Observatorio TDL"
        ).add_to(capa_zonas)
    capa_zonas.add_to(mapa)
    
    folium.LayerControl(collapsed=False).add_to(mapa)
    mapa.save(ruta_html)
    print(f"[OK] Mapa interactivo generado con éxito en: {ruta_html}")

def ejecutar_pipeline_e2():
    """Ejecuta la integración geoespacial completa y actualiza Capas Plata y Oro con linaje."""
    print("=" * 70)
    print("INICIANDO PIPELINE E2: INTEGRACIÓN GEOESPACIAL Y LINEAGE TRACKING")
    print("=" * 70)
    
    # 1. Cargar datos de Plata generados en E1
    ruta_plata = "data/plata/gig_observatorio_plata.parquet"
    if not os.path.exists(ruta_plata):
        raise FileNotFoundError(f"No existe {ruta_plata}. Ejecuta primero pipeline_e1.py")
    df_plata = pd.read_parquet(ruta_plata)
    print(f"[PASO 1] Capa Plata cargada: {len(df_plata)} registros.")
    
    # 2. Cargar fuente especializada geoespacial (OpenStreetMap / DENUE)
    gdf_pois = cargar_fuente_geoespacial()
    print(f"[PASO 2] Fuente Geoespacial cargada: {len(gdf_pois)} POIs comerciales.")
    
    # 3. Enriquecimiento espacial (GeoPandas / Shapely)
    print("[PASO 3] Realizando unión espacial y cálculo métrico de distancias a clústeres...")
    df_plata_geo = calcular_enriquecimiento_geoespacial(df_plata, gdf_pois)
    
    # 4. Inyección de Linaje y Trazabilidad (Data Lineage)
    print("[PASO 4] Generando metadatos de linaje y huella criptográfica SHA-256...")
    df_plata_linaje = inyectar_trazabilidad_linaje(df_plata_geo)
    
    # Guardar Capa Plata enriquecida
    df_plata_linaje.to_parquet("data/plata/gig_observatorio_plata.parquet", index=False)
    df_plata_linaje.to_csv("data/plata/gig_observatorio_plata.csv", index=False, encoding="utf-8")
    print(f" -> Capa Plata actualizada con linaje y atributos geoespaciales: {len(df_plata_linaje)} registros.")
    
    # 5. Actualizar Capa Oro y Serie Oro
    print("[PASO 5] Actualizando Capa Oro con linaje y agregación espacial...")
    ruta_oro = "data/oro/gig_observatorio_oro.parquet"
    df_oro = pd.read_parquet(ruta_oro)
    
    # Anexar atributos geoespaciales y linaje a Oro
    df_oro["distancia_hub_cercano_km"] = df_plata_linaje["distancia_hub_cercano_km"].values
    df_oro["densidad_comercios_zona"] = df_plata_linaje["densidad_comercios_zona"].values
    df_oro["hub_comercial_referencia"] = df_plata_linaje["hub_comercial_referencia"].values
    df_oro["indice_accesibilidad_pedidos"] = df_plata_linaje["indice_accesibilidad_pedidos"].values
    
    df_oro["linaje_fuente_bronce"] = df_plata_linaje["linaje_fuente_bronce"].values
    df_oro["linaje_fecha_ingesta"] = df_plata_linaje["linaje_fecha_ingesta"].values
    df_oro["linaje_pipeline_version"] = df_plata_linaje["linaje_pipeline_version"].values
    df_oro["linaje_checksum_sha256"] = df_plata_linaje["linaje_checksum_sha256"].values
    
    df_oro.to_parquet("data/oro/gig_observatorio_oro.parquet", index=False)
    df_oro.to_csv("data/oro/gig_observatorio_oro.csv", index=False, encoding="utf-8")
    print(" -> Capa Oro enriquecida con linaje y trazabilidad completa.")
    
    # 6. Generar Visualización Cartográfica Folium
    print("[PASO 6] Compilando mapa cartográfico interactivo...")
    generar_mapa_interactivo_folium(df_oro, gdf_pois, "docs/E2/mapa_geoespacial_colima.html")
    
    print("=" * 70)
    print("PIPELINE E2 FINALIZADO CON ÉXITO")
    print("=" * 70)

if __name__ == "__main__":
    ejecutar_pipeline_e2()
