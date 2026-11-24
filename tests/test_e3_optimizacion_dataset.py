"""
Suites de pruebas automatizadas para la Entrega E3:
1. Optimización vectorizada del pipeline E3 y equivalencia métrica espacial cKDTree (UTM 13N).
2. Endurecimiento de Puerta de Calidad: manejo seguro de NaN, duplicados y ganancia neta <= 0.
3. Reducción de memoria RAM e integridad del 100% de completitud (0 celdas nulas en Capa Oro).
4. Publicación de dataset curado con licencia abierta, datapackage.json y verificación SHA256SUMS.txt.
5. Evidencia reproducible de benchmark y análisis multivariado E3.
"""
import os
import json
import hashlib
import numpy as np
import pandas as pd
import pytest

from src.pipeline_e2_geo import (
    cargar_fuente_geoespacial,
    calcular_enriquecimiento_geoespacial,
)
from src.pipeline_e3_optimizado import (
    cargar_fuente_clima_bronce_v3,
    cargar_y_preparar_bronce_gig_v3,
    integrar_fuentes_v3,
    evaluar_puerta_calidad_v3,
    cargar_fuente_geoespacial_v3,
    calcular_enriquecimiento_geoespacial_v3,
)


def test_equivalencia_espacial_ckdtree_vs_fuerza_bruta():
    """Verifica que cKDTree en UTM 13N arroje exactamente las mismas distancias que la línea base E2."""
    df_plata = pd.read_parquet("data/plata/gig_observatorio_plata.parquet").head(40).copy()
    gdf_base = cargar_fuente_geoespacial()
    gdf_v3 = cargar_fuente_geoespacial_v3()

    res_base = calcular_enriquecimiento_geoespacial(df_plata, gdf_base)
    res_v3 = calcular_enriquecimiento_geoespacial_v3(df_plata, gdf_v3)

    np.testing.assert_allclose(
        res_v3["distancia_hub_cercano_km"].to_numpy(),
        res_base["distancia_hub_cercano_km"].to_numpy(),
        atol=1e-3,
    )
    assert list(res_v3["hub_comercial_referencia"]) == list(res_base["hub_comercial_referencia"])


def test_puerta_calidad_v3_endurecida_offline(tmp_path):
    """Comprueba que la puerta vectorizada E3 aísle NaNs, duplicados y ganancia neta <= 0 sin colapsar."""
    df_clima = cargar_fuente_clima_bronce_v3("data/bronze/clima_colima_raw.json")
    df_base = cargar_y_preparar_bronce_gig_v3("data/bronze/gig_viajes_raw.csv").iloc[60:66].copy()
    df_base["plataforma"] = "Uber"
    df_base["zona"] = "Colima Centro"
    df_base["municipio"] = "Colima"
    df_base["tarifa_dinamica"] = 1.4
    df_base["duracion_min"] = 15.0
    df_base["ganancia_bruta"] = 90.0
    df_base["gasto_gasolina_estimado"] = 12.0
    df_base["latitud"] = 19.25
    df_base["longitud"] = -103.72
    df_base["id_registro"] = [f"E3-TEST-{i:02d}" for i in range(6)]

    df_int = integrar_fuentes_v3(df_base, df_clima)
    # Inyectar 3 errores críticos que rompían o fugaban en E1
    df_int.loc[df_int.index[0], "latitud"] = np.nan
    df_int.loc[df_int.index[1], "ganancia_bruta"] = 10.0  # menor que gasolina (12.0) -> neto <= 0
    df_int = pd.concat([df_int, df_int.iloc[[2]]], ignore_index=True)  # id_registro duplicado

    df_ok, df_bad = evaluar_puerta_calidad_v3(df_int, ruta_cuarentena=str(tmp_path), guardar_archivo=False)
    assert len(df_ok) == 4
    assert len(df_bad) == 3
    motivos = " | ".join(df_bad["motivo_rechazo"].tolist())
    assert "Coordenadas" in motivos
    assert "Ganancia neta" in motivos
    assert "duplicado" in motivos


def test_capa_oro_y_dataset_publicado_cero_nulos():
    """Certifica 100.0% de completitud (0 celdas nulas) y optimización de tipos en Capa Oro y Publicado."""
    rutas = [
        "data/oro/gig_observatorio_oro.parquet",
        "data/publicado/gig_economy_colima_curado_v3.parquet",
    ]
    for r in rutas:
        assert os.path.exists(r), f"Falta {r}"
        df = pd.read_parquet(r)
        assert not df.empty
        assert int(df.isna().sum().sum()) == 0, f"{r} aún contiene valores nulos"
        assert "ganancia_raw" not in df.columns
        assert "distancia_raw" not in df.columns


def test_paquete_abierto_licencia_y_checksums():
    """Verifica LICENSE, datapackage.json y correspondencia criptográfica real de SHA256SUMS.txt."""
    base_dir = "data/publicado"
    for req in ["LICENSE", "datapackage.json", "SHA256SUMS.txt"]:
        assert os.path.exists(os.path.join(base_dir, req)), f"Falta {req} en {base_dir}"

    with open(os.path.join(base_dir, "LICENSE"), "r", encoding="utf-8") as f:
        lic = f.read()
    assert "CC BY-SA 4.0" in lic and "ODbL" in lic

    with open(os.path.join(base_dir, "datapackage.json"), "r", encoding="utf-8") as f:
        dp = json.load(f)
    assert dp["version"] == "3.0.0"
    assert dp["metrics"]["completeness_pct"] == 100.0

    with open(os.path.join(base_dir, "SHA256SUMS.txt"), "r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]

    assert len(lines) >= 6
    for ln in lines:
        expected_hash, fname = ln.split(None, 1)
        fpath = os.path.join(base_dir, fname)
        assert os.path.exists(fpath)
        h = hashlib.sha256()
        with open(fpath, "rb") as fb:
            for chunk in iter(lambda: fb.read(65536), b""):
                h.update(chunk)
        assert h.hexdigest() == expected_hash, f"Checksum mismatch en {fname}"


def test_artefactos_benchmark_y_multivariado_e3():
    """Verifica existencia y validez de los resultados de benchmark E3 y análisis multivariado."""
    assert os.path.exists("calidad/benchmark_e3.csv")
    assert os.path.exists("calidad/errores_antes_despues_e3.csv")
    assert os.path.exists("calidad/metricas_multivariado_e3.csv")
    assert os.path.exists("docs/E3/benchmark_comparativo_e3.png")
    assert os.path.exists("docs/E3/mapa_multivariado_pca.png")

    df_b = pd.read_csv("calidad/benchmark_e3.csv")
    assert len(df_b) >= 2
    assert (df_b["nulos_oro_despues"] == 0).all()
    assert (df_b["ahorro_ram_pct"] > 30.0).all()

    df_e = pd.read_csv("calidad/errores_antes_despues_e3.csv")
    assert (df_e["errores_despues_e3"] == 0).all()
