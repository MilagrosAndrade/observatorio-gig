"""
Suite Integral de Pruebas para:
1. Experimento Factorial E2 (Mtro. Joel - Unidad 4): 2^3, ANOVA 2 vías y matriz fraccionada 2^(4-1).
2. Evaluación ISO/IEC 25010 & 25012 (Mtra. Isis - Unidad 4) y Sello TDL.
3. Fuentes OSM/Open-Meteo en caché local.
4. Plataforma Web Comercial RutaOro (FastAPI + SQLite + Auth JWT + Mapa cKDTree + Simulador + Bitácora).
"""
import os
import json
import pandas as pd
import pytest
from fastapi.testclient import TestClient

import tablero.app as web_app
from tablero.auth_db import ObservatorioDB


@pytest.fixture
def cliente_web_aislado(tmp_path, monkeypatch):
    """Provee un TestClient con base SQLite temporal limpia para no ensuciar la BD local."""
    db_temp = ObservatorioDB(db_path=str(tmp_path / "test_obs.db"))
    monkeypatch.setattr(web_app, "db", db_temp)
    return TestClient(web_app.app)


# ------------------------------------------------------------------------------
# 1. PRUEBAS ESTADÍSTICA E2 (JOEL) Y CALIDAD ISO (ISIS)
# ------------------------------------------------------------------------------
def test_experimento_factorial_e2_archivos_y_validez():
    assert os.path.exists("calidad/experimento_factorial_e2.csv")
    assert os.path.exists("calidad/anova_2vias_e2.csv")
    assert os.path.exists("calidad/matriz_2_4_fraccionado_e2.csv")
    assert os.path.exists("docs/E2/experimento_factorial.md")
    assert os.path.exists("docs/E2/graficas_experimento_e2.png")

    df23 = pd.read_csv("calidad/experimento_factorial_e2.csv")
    assert len(df23) == 16  # 2^3 * 2 réplicas
    assert set(df23["Bloque"].unique()) == {1, 2}
    assert (df23["Tiempo_ms"] > 0).all()

    df24 = pd.read_csv("calidad/matriz_2_4_fraccionado_e2.csv")
    assert len(df24) == 16
    assert int(df24["En_Fraccion_2_4_1"].sum()) == 8  # ahorro 50%


def test_evaluacion_iso_e2_y_retrospectiva_psp():
    from src.evaluacion_iso_e2 import ejecutar_evaluacion_iso
    from src.auditoria_sello_tdl_e3 import calcular_retrospectiva_psp

    df_iso = ejecutar_evaluacion_iso()
    assert len(df_iso[df_iso["norma"] == "ISO/IEC 25010"]) == 8
    assert len(df_iso[df_iso["norma"] == "ISO/IEC 25012"]) == 15
    assert (df_iso["calificacion"] >= 90).all()
    assert os.path.exists("calidad/ast_mantenibilidad.json")
    assert os.path.exists("calidad/antecedentes_iso_modelos.json")
    assert os.path.exists("docs/E2/evaluacion_iso_25010_25012.md")
    assert os.path.exists("docs/E2/auditoria_cruzada.md")

    df_psp = calcular_retrospectiva_psp()
    assert len(df_psp) >= 5  # E0 a E4 completos
    assert "yield_revision_pct" in df_psp.columns
    assert "error_estimacion_pct" in df_psp.columns

    # Verificar bitácora 21 días / 84 corridas y resumen Sello TDL + artefactos E1-E4
    df_cap = pd.read_csv("calidad/bitacora_captura.csv")
    assert len(df_cap) >= 84
    with open("calidad/sello_tdl_resumen.json", "r", encoding="utf-8") as f:
        sello = json.load(f)
    assert sello["sello_aprobado"] is True
    assert sello["disponibilidad_14d_pct"] >= 95.0
    assert os.path.exists("calidad/psp_por_integrante.csv")
    for doc_e4 in [
        "docs/E4/ENTREGA.md",
        "docs/E4/reporte_inteligencia.md",
        "docs/E4/reporte_tecnico_final.md",
        "docs/E4/modelo_negocio.md",
        "docs/E4/guion_pitch_demo_day.md",
        "docs/relatoria-final.md",
    ]:
        assert os.path.exists(doc_e4)

    for est_art in [
        "calidad/estadistica_e1_detalle.json",
        "calidad/anova_23_factorial_e2.csv",
        "calidad/efectos_principales_23_e2.csv",
        "calidad/validacion_no_parametrica_e2.csv",
        "calidad/matriz_correlaciones_e3.csv",
        "calidad/matriz_covarianzas_e3.csv",
        "calidad/cargas_pca_e3.csv",
        "calidad/scree_pca_e3.csv",
        "calidad/mahalanobis_qq_e3.csv",
    ]:
        assert os.path.exists(est_art)


def test_datos_osm_y_clima_colima_cache():
    assert os.path.exists("data/bronze/osm_colima_real.json")
    assert os.path.exists("data/bronze/open_meteo_forecast_7d.json")
    with open("data/bronze/osm_colima_real.json", "r", encoding="utf-8") as f:
        osm = json.load(f)
    assert len(osm.get("pois", [])) >= 100


# ------------------------------------------------------------------------------
# 2. PRUEBAS FULL-STACK DE LA PLATAFORMA WEB COMERCIAL
# ------------------------------------------------------------------------------
def test_web_health_y_home(cliente_web_aislado):
    r_home = cliente_web_aislado.get("/")
    assert r_home.status_code == 200
    assert "RutaOro" in r_home.text
    assert cliente_web_aislado.get("/favicon.ico").status_code == 200

    r_h = cliente_web_aislado.get("/api/health")
    assert r_h.status_code == 200
    body = r_h.json()
    assert body["status"] == "ok"
    assert body["registros_oro"] == 390
    assert body["pois_mapa"] >= 100


def test_web_registro_login_perfil_y_seguridad(cliente_web_aislado):
    # Sin token debe dar 401 en /me, y 200 sin sesión en /session (cero errores 401 al arrancar UI)
    assert cliente_web_aislado.get("/api/auth/me").status_code == 401
    r_sess_anon = cliente_web_aislado.get("/api/auth/session")
    assert r_sess_anon.status_code == 200
    assert r_sess_anon.json() == {"authenticated": False, "usuario": None}
    r_sess_stale = cliente_web_aislado.get("/api/auth/session", headers={"Authorization": "Bearer token-viejo-invalido"})
    assert r_sess_stale.status_code == 200
    assert r_sess_stale.json()["authenticated"] is False

    # Registro de usuario nuevo
    reg_payload = {
        "nombre_completo": "Andrea Morales Prueba",
        "email": "andrea.prueba@colima.mx",
        "password": "MiPasswordSeguro123",
        "vehiculo": "motocicleta",
        "rendimiento_km_l": 38.0,
        "plataforma_preferida": "DiDi",
        "plan_suscripcion": "pro_repartidor",
    }
    r_reg = cliente_web_aislado.post("/api/auth/register", json=reg_payload)
    assert r_reg.status_code == 201
    token = r_reg.json()["access_token"]
    assert r_reg.json()["usuario"]["email"] == "andrea.prueba@colima.mx"

    # Duplicado debe fallar con 409
    assert cliente_web_aislado.post("/api/auth/register", json=reg_payload).status_code == 409

    # Login inválido -> 401
    assert cliente_web_aislado.post("/api/auth/login", json={"email": "andrea.prueba@colima.mx", "password": "wrong"}).status_code == 401

    # Login válido
    r_log = cliente_web_aislado.post("/api/auth/login", json={"email": "andrea.prueba@colima.mx", "password": "MiPasswordSeguro123"})
    assert r_log.status_code == 200
    headers = {"Authorization": f"Bearer {token}"}

    # Consultar perfil y actualizar meta
    r_sess_ok = cliente_web_aislado.get("/api/auth/session", headers=headers)
    assert r_sess_ok.status_code == 200
    assert r_sess_ok.json()["authenticated"] is True
    assert r_sess_ok.json()["usuario"]["email"] == "andrea.prueba@colima.mx"
    r_me = cliente_web_aislado.get("/api/auth/me", headers=headers)
    assert r_me.status_code == 200
    r_upd = cliente_web_aislado.put("/api/auth/profile", json={"meta_semanal_mxn": 4800.0}, headers=headers)
    assert r_upd.status_code == 200
    assert r_upd.json()["usuario"]["meta_semanal_mxn"] == 4800.0


def test_web_mapa_radar_simulador_y_bitacora(cliente_web_aislado):
    # Mapa completo
    r_map = cliente_web_aislado.get("/api/mapa/completo")
    assert r_map.status_code == 200
    m = r_map.json()
    assert len(m["zonas"]) == 5
    assert len(m["pois"]) >= 100

    # Radar UTM-13N por coordenadas reales en Zentralia Colima
    r_rad = cliente_web_aislado.post("/api/mapa/recomendar-ubicacion", json={
        "lat": 19.2610, "lon": -103.7120, "plataforma": "Uber", "clima": "lluvia_ligera"
    })
    assert r_rad.status_code == 200
    rad = r_rad.json()
    assert len(rad["top_5_cercanos"]) == 5
    assert rad["proyeccion_mxn_hora"] > 0

    # Simulador 24/7
    r_sim = cliente_web_aislado.post("/api/simulador/calcular", json={
        "plataforma": "Uber",
        "zona": "Tercer Anillo Comercial",
        "vehiculo": "motocicleta",
        "rendimiento_km_l": 35.0,
        "precio_gasolina_l": 23.8,
        "horas_seleccionadas": [19, 20, 21, 22],
        "dias_semana": ["Vie", "Sab", "Dom"],
        "clima_simulado": "lluvia_ligera",
        "estrategia_espera": "punto_fijo_hub",
    })
    assert r_sim.status_code == 200
    sim = r_sim.json()
    assert len(sim["curva_24h"]) == 24
    assert len(sim["comparativa_plataformas"]) == 3
    assert len(sim["matriz_semanal_7x24"]) == 7
    assert sim["resumen_turno"]["ganancia_neta_turno_mxn"] > 0
    assert "ganancia_neta_libre_mxn" in sim["resumen_turno"]
    assert "comparativa_optima" in sim

    # Ruta A -> B en mapa + Optimizador inverso de meta semanal (Magna Colima $23.80/L)
    r_ruta = cliente_web_aislado.post("/api/mapa/ruta-optima", json={
        "lat_origen": 19.2610, "lon_origen": -103.7120,
        "lat_destino": 19.2433, "lon_destino": -103.7247,
        "rendimiento_km_l": 35.0, "precio_gasolina_l": 23.8,
    })
    assert r_ruta.status_code == 200
    assert r_ruta.json()["distancia_vial_km"] > 0

    r_opt = cliente_web_aislado.post("/api/simulador/optimizar-meta", json={
        "meta_semanal_mxn": 3500.0, "plataforma": "Uber", "zona": "Tercer Anillo Comercial",
    })
    assert r_opt.status_code == 200
    assert r_opt.json()["total_proyectado_mxn"] >= 3500.0
    assert r_opt.json()["gasolina_estimada_mxn"] < 94.0

    # Login demo y guardado en SQLite + bitácora
    r_log = cliente_web_aislado.post("/api/auth/login", json={"email": "repartidor@colima.gig.mx", "password": "Colima2026!"})
    assert r_log.status_code == 200
    hdrs = {"Authorization": f"Bearer {r_log.json()['access_token']}"}

    r_save = cliente_web_aislado.post("/api/simulador/guardar", headers=hdrs, json={
        "titulo": "Turno Viernes Noche Test",
        "plataforma": "Uber",
        "zona": "Tercer Anillo Comercial",
        "vehiculo": "motocicleta",
        "precio_gasolina": 23.8,
        "horas_seleccionadas": "19,20,21,22",
        "dias_semana": "Vie,Sab,Dom",
        "clima_simulado": "lluvia_ligera",
        "estrategia": "punto_fijo_hub",
        "ganancia_bruta_est": 700.0,
        "comision_est": 180.0,
        "costo_gasolina_est": 45.0,
        "ganancia_neta_est": 655.0,
        "mxn_por_hora": 163.75,
    })
    assert r_save.status_code == 201
    sim_id = r_save.json()["simulacion"]["id"]
    assert len(cliente_web_aislado.get("/api/simulador/historial", headers=hdrs).json()["simulaciones"]) >= 1
    assert cliente_web_aislado.delete(f"/api/simulador/historial/{sim_id}", headers=hdrs).status_code == 200

    # Bitácora CRUD
    r_b = cliente_web_aislado.post("/api/bitacora", headers=hdrs, json={
        "fecha": "2026-11-26", "plataforma": "DiDi", "zona": "Colima Centro",
        "horas_trabajadas": 4.0, "km_recorridos": 50.0, "ingresos_brutos": 520.0, "gasto_gasolina": 40.0
    })
    assert r_b.status_code == 201
    bit_id = r_b.json()["registro"]["id"]
    assert r_b.json()["registro"]["ganancia_neta"] == 480.0
    r_b_list = cliente_web_aislado.get("/api/bitacora", headers=hdrs)
    assert r_b_list.status_code == 200 and r_b_list.json()["resumen"]["total_turnos"] >= 1
    assert cliente_web_aislado.delete(f"/api/bitacora/{bit_id}", headers=hdrs).status_code == 200
    assert cliente_web_aislado.delete("/api/bitacora/999999", headers=hdrs).status_code == 404


def test_web_estadistica_calidad_linaje_y_descargas(cliente_web_aislado):
    assert cliente_web_aislado.get("/api/resumen-ejecutivo").status_code == 200
    r_est = cliente_web_aislado.get("/api/estadistica/completo")
    assert r_est.status_code == 200
    assert len(r_est.json()["e3_pca_puntos"]) == 390

    r_cal = cliente_web_aislado.get("/api/calidad/auditoria")
    assert r_cal.status_code == 200
    assert r_cal.json()["cuarentena_total"] == 60

    r_ing = cliente_web_aislado.get("/api/ingenieria/resumen")
    assert r_ing.status_code == 200
    ing_data = r_ing.json()
    assert ing_data["kpis"]["registros_oro"] == 390
    assert ing_data["kpis"]["pois_osm_reales"] == 516
    assert len(ing_data["capas_medallion"]) == 4
    assert len(ing_data["entregas_roman"]) == 5
    assert len(ing_data["comparativa_bronce_oro"]) >= 5
    assert len(ing_data["esquema_oro"]) == 42

    # Explorador Dashboard filtrado + vacio
    r_exp = cliente_web_aislado.get("/api/dashboard/explorar?plataforma=Uber&zona=Colima%20Centro&turno=Noche")
    assert r_exp.status_code == 200 and r_exp.json()["total_filtrado"] > 0
    r_exp_empty = cliente_web_aislado.get("/api/dashboard/explorar?plataforma=Inexistente")
    assert r_exp_empty.status_code == 200 and r_exp_empty.json()["total_filtrado"] == 0

    # Trazador Medallion registro a registro (Oro, Cuarentena y 404) + Visor Docs
    r_tr_oro = cliente_web_aislado.get("/api/ingenieria/registro/REG-GIG-0001")
    assert r_tr_oro.status_code == 200 and r_tr_oro.json()["estado"] == "oro"
    r_tr_cua = cliente_web_aislado.get("/api/ingenieria/registro/REG-GIG-0003")
    assert r_tr_cua.status_code == 200 and r_tr_cua.json()["estado"] == "cuarentena"
    assert cliente_web_aislado.get("/api/ingenieria/registro/NO-EXISTE").status_code == 404

    for dkey in [
        "datasheet", "etica", "auditoria", "datapackage",
        "reporte_inteligencia", "reporte_tecnico", "modelo_negocio",
        "guion_pitch", "relatoria_final", "plan_sqa", "requerimientos", "calidad_sello",
    ]:
        assert cliente_web_aislado.get(f"/api/docs/ver/{dkey}").status_code == 200
    assert cliente_web_aislado.get("/api/docs/ver/invalido").status_code == 404

    est_json = r_est.json()
    assert "e1_detalle" in est_json and est_json["e1_detalle"]["adf"]["estacionaria"] is True
    assert "e2_detalle" in est_json and len(est_json["e2_detalle"]["residuos_23"]) == 16
    assert "e3_detalle" in est_json and len(est_json["e3_detalle"]["manova_4_criterios"]) == 4
    assert len(est_json["e2_validacion_no_parametrica"]) == 5
    assert len(est_json["e3_scree"]) == 6
    assert len(est_json["e3_cargas_pca"]) == 6
    cal_json = r_cal.json()
    assert cal_json["sello_tdl"]["sello_aprobado"] is True
    assert cal_json["ast_metricas"]["modulos"] >= 20
    assert len(cal_json["auditoria_hallazgos"]) == 6
    assert len(cal_json["antecedentes_modelos"]["modelos_proceso"]) == 5

    r_demo_ok = cliente_web_aislado.post("/api/demo/ingestar-en-vivo?incluir_corrupto=false")
    assert r_demo_ok.status_code == 200 and len(r_demo_ok.json()["aprobados_oro"]) == 1
    r_demo_bad = cliente_web_aislado.post("/api/demo/ingestar-en-vivo?incluir_corrupto=true")
    assert r_demo_bad.status_code == 200 and len(r_demo_bad.json()["enviados_cuarentena"]) == 1
    r_plan_b = cliente_web_aislado.post("/api/demo/ingestar-en-vivo?incluir_corrupto=false&modo_plan_b=true")
    assert r_plan_b.status_code == 200 and r_plan_b.json()["modo_plan_b"] is True and "Plan B" in r_plan_b.json()["fuente"]
    assert cliente_web_aislado.get("/api/telemetria/en-vivo").status_code == 200

    r_lin = cliente_web_aislado.get("/api/linaje/REG-GIG-0001")
    assert r_lin.status_code == 200
    assert r_lin.json()["integridad_valida"] is True
    assert cliente_web_aislado.get("/api/linaje/NO-EXISTE").status_code == 404

    for fmt in ["parquet", "csv", "series_csv", "datapackage", "license", "sha256sums", "datasheet", "reporte_pdf", "reporte_inteligencia_pdf", "presentacion_pptx"]:
        assert cliente_web_aislado.get(f"/api/dataset/descargar/{fmt}").status_code == 200
    assert cliente_web_aislado.get("/api/dataset/descargar/invalido").status_code == 404

    r_home = cliente_web_aislado.get("/")
    assert r_home.status_code == 200
    assert all(tok in r_home.text for tok in ("pitch-modal", "reporte_pdf", "reporte_inteligencia_pdf", "presentacion_pptx", "abrirCertificadoTDLModal", "ISO/IEC 42001"))


def test_extractores_eticos_y_pipelines_aislados(tmp_path, monkeypatch):
    """Cubre ExtractorEtico, OSM live mockeado, extractor geo, publicación, linaje y PCA offline."""
    from unittest.mock import patch, MagicMock
    from extractores.base import ExtractorEtico
    from extractores.osm_colima_live import extraer_osm_colima_en_vivo, extraer_clima_extendido_colima
    from extractores.geo_extractor import extraer_puntos_interes_comerciales
    from src.pipeline_e3_optimizado import ejecutar_pipeline_e3_optimizado
    from src.publicar_dataset_e3 import publicar_paquete_datos
    from src.verificar_linaje import verificar_linaje_registro
    from src.analisis_multivariado_e3 import prueba_normalidad_henze_zirkler, ejecutar_analisis_multivariado
    from src.experimento_factorial_e2 import construir_matriz_2_4_y_fraccionada, _ejecutar_corrida_factorial_2_3

    # 1. ExtractorEtico con mock HTTP 200 y bloqueo robots.txt
    ext = ExtractorEtico(pausa=0.01)
    mock_rp = MagicMock()
    mock_rp.can_fetch.return_value = True
    mock_rp.crawl_delay.return_value = 0.0
    ext.robots["https://ejemplo.org"] = mock_rp
    with patch.object(ext.sesion, "get") as mget:
        mresp = MagicMock(status_code=200)
        mresp.raise_for_status.return_value = None
        mget.return_value = mresp
        assert ext.get("https://ejemplo.org/datos").status_code == 200

    mock_rp_deny = MagicMock()
    mock_rp_deny.can_fetch.return_value = False
    ext.robots["https://bloqueado.org"] = mock_rp_deny
    with pytest.raises(PermissionError):
        ext.get("https://bloqueado.org/privado")

    # 2. OSM y Clima Live mockeados en tmp_path
    with patch("extractores.osm_colima_live.requests.post") as mpost:
        r_osm = MagicMock(ok=True, status_code=200)
        r_osm.json.return_value = {"elements": [{"id": 1, "lat": 19.261, "lon": -103.712, "tags": {"name": "Cafe Test", "amenity": "cafe"}}]}
        mpost.return_value = r_osm
        out_osm = str(tmp_path / "osm.json")
        res_osm = extraer_osm_colima_en_vivo(ruta_salida=out_osm)
        assert res_osm["metadata"]["total_pois_reales"] == 1

    with patch("extractores.osm_colima_live.requests.get") as mget_c:
        r_cl = MagicMock()
        r_cl.json.return_value = {"hourly": {"time": ["2026-11-26T12:00"], "temperature_2m": [27.0], "rain": [0.0], "precipitation_probability": [0], "windspeed_10m": [5.0], "weathercode": [0]}}
        mget_c.return_value = r_cl
        out_c = str(tmp_path / "clima.json")
        assert len(extraer_clima_extendido_colima(ruta_salida=out_c)["hourly"]["time"]) == 1

    # 3. Verificador de linaje + matriz factorial + multivariado + publicación en directorio temporal
    assert verificar_linaje_registro("REG-GIG-0001") is True
    assert verificar_linaje_registro("REG-NO-EXISTE") is False
    df24 = construir_matriz_2_4_y_fraccionada()
    assert len(df24) == 16
    t_ms = _ejecutar_corrida_factorial_2_3(1, 1, 1, str(tmp_path))
    assert t_ms > 0

    df_oro = pd.read_parquet("data/publicado/gig_economy_colima_curado_v3.parquet")
    hz = prueba_normalidad_henze_zirkler(df_oro[["ganancia_neta", "tarifa_dinamica", "distancia_km", "duracion_min", "tiempo_espera_min", "temperatura_c"]].to_numpy())
    assert hz["hz_stat"] > 0

    # Copiar publicados en tmp_path para probar publicar_paquete_datos aislado
    pub_tmp = tmp_path / "pub"
    pub_tmp.mkdir()
    for fn in [
        "gig_economy_colima_curado_v3.parquet",
        "gig_economy_colima_curado_v3.csv",
        "gig_economy_colima_series_horarias_v3.parquet",
        "gig_economy_colima_series_horarias_v3.csv",
    ]:
        (pub_tmp / fn).write_bytes(open(os.path.join("data/publicado", fn), "rb").read())
    dp = publicar_paquete_datos(dir_pub=str(pub_tmp))
    assert dp["metrics"]["completeness_pct"] == 100.0

    # 4. Pipeline E3 y Multivariado completos en runtime
    res_p3 = ejecutar_pipeline_e3_optimizado(exportar_publicado=False)
    assert res_p3["nulos_oro"] == 0
    df_mv, _ = ejecutar_analisis_multivariado()
    assert not df_mv.empty

    # 5. Extractor geo en cwd temporal
    monkeypatch.chdir(tmp_path)
    assert len(extraer_puntos_interes_comerciales()["features"]) == 120


def test_unidades_web_y_db_directas(tmp_path):
    """Valida directamente la capa de datos ObservatorioDB y las funciones del backend en hilo principal."""
    from tablero import app as web_app
    from tablero.auth_db import ObservatorioDB, hash_password, verificar_password

    db_tmp = ObservatorioDB(db_path=str(tmp_path / "unit.db"))
    assert db_tmp.contar_usuarios() >= 3
    h = hash_password("Secreta123!")
    assert verificar_password("Secreta123!", h) is True
    assert verificar_password("Incorrecta", h) is False

    u = db_tmp.crear_usuario("Ana Tester", "ana.unit@colima.mx", "ClaveUnit99")
    assert db_tmp.autenticar("ana.unit@colima.mx", "ClaveUnit99")["id"] == u["id"]
    upd = db_tmp.actualizar_perfil(u["id"], {"meta_semanal_mxn": 4800.0})
    assert upd["meta_semanal_mxn"] == 4800.0

    # Llamadas directas a lógica analítica de endpoints
    assert web_app.health()["registros_oro"] == 390
    assert len(web_app.resumen_ejecutivo()["zonas"]) == 5
    assert web_app.explorar_dashboard(plataforma="Uber", zona="Colima Centro", turno="Noche")["total_filtrado"] > 0
    assert web_app.mapa_completo()["total_pois"] == 516
    assert web_app.recomendar_ubicacion(web_app.UbicacionRequest(lat=19.2610, lon=-103.7120))["proyeccion_mxn_hora"] > 0
    assert web_app.calcular_ruta_ab(web_app.RutaPuntosRequest(lat_origen=19.261, lon_origen=-103.712, lat_destino=19.2433, lon_destino=-103.7247))["distancia_vial_km"] > 0
    assert web_app.simular_horarios(web_app.SimulacionRequest())["resumen_turno"]["ganancia_neta_libre_mxn"] != 0
    assert web_app.optimizar_meta_semanal(web_app.MetaOptimizadorRequest(meta_semanal_mxn=3000.0))["total_proyectado_mxn"] >= 3000.0
    assert len(web_app.ingenieria_resumen()["esquema_oro"]) == 42
    assert web_app.inspeccionar_registro_medallion("REG-GIG-0001")["estado"] == "oro"
    assert web_app.inspeccionar_registro_medallion("REG-GIG-0003")["estado"] == "cuarentena"
    est_dir = web_app.estadistica_completa()
    assert est_dir["e3_pca_puntos"] and len(est_dir["e3_scree"]) == 6 and len(est_dir["e2_validacion_no_parametrica"]) == 5
    cal_dir = web_app.calidad_auditoria()
    assert cal_dir["cuarentena_total"] == 60 and cal_dir["sello_tdl"]["sello_aprobado"] is True
    assert web_app.verificar_linaje_api("REG-GIG-0001")["integridad_valida"] is True
    assert web_app.leer_documento_observatorio("reporte_inteligencia")["doc_key"] == "reporte_inteligencia"
    assert web_app.sincronizar_telemetria_vivo()["clima_actual"]["temperatura_c"] > 0
    assert len(web_app.demo_ingestar_en_vivo(incluir_corrupto=True)["enviados_cuarentena"]) == 1


def test_entregables_finales_e4_y_formato_tecnm():
    """Verifica existencia e integridad real del Reporte Técnico Ejecutivo PDF/DOCX y Presentación Demo Day PPTX."""
    import pymupdf
    from pptx import Presentation

    assert os.path.exists("docs/reporte-final.docx") and os.path.getsize("docs/reporte-final.docx") > 20_000
    assert os.path.exists("docs/reporte-final.pdf") and os.path.getsize("docs/reporte-final.pdf") > 50_000
    with pymupdf.open("docs/reporte-final.pdf") as pdf:
        assert len(pdf) >= 6
        texto_p1 = pdf[0].get_text()
        assert "INSTITUTO TECNOLÓGICO DE COLIMA" in texto_p1
        assert "Benavides Manzo Fernando" in texto_p1
        texto_all = "\n".join(p.get_text() for p in pdf)
        assert "Sello" in texto_all and "Holt-Winters" in texto_all and "Google Notebook" in texto_all

    assert os.path.exists("docs/E4/presentacion_demo_day.pptx")
    prs = Presentation("docs/E4/presentacion_demo_day.pptx")
    assert len(prs.slides) == 10
    texto_slide1 = "\n".join(sh.text for sh in prs.slides[0].shapes if sh.has_text_frame)
    assert "RutaOro Colima PRO" in texto_slide1 and "Fernando Benavides Manzo" in texto_slide1

    assert os.path.exists("docs/E4/reporte_inteligencia.pdf")
    with pymupdf.open("docs/E4/reporte_inteligencia.pdf") as pdf_cl:
        assert len(pdf_cl) == 2
        txt_cl = "\n".join(p.get_text() for p in pdf_cl)
        assert "Holt-Winters" in txt_cl and "Sello" in txt_cl


def test_resiliencia_utm_puro_notebooks_y_validaciones(cliente_web_aislado):
    """Garantiza respaldo UTM-13N sin DLLs, validación anti-fallos HTTP 422 y notebooks con salidas."""
    import glob
    import json
    import numpy as np
    from tablero.app import _wgs84_a_utm13n_puro, _transformar_utm13n

    # Exactitud matemática de proyección WGS84 -> UTM 13N pura (Colima y Villa de Álvarez)
    x_s, y_s = _wgs84_a_utm13n_puro(-103.7247, 19.2433)
    x_a, y_a = _wgs84_a_utm13n_puro(np.array([-103.7247, -103.7380]), np.array([19.2433, 19.2680]))
    assert 630_000 < x_s < 640_000 and 2_120_000 < y_s < 2_140_000
    assert np.allclose(x_a[0], x_s) and np.allclose(y_a[0], y_s)
    tx, ty = _transformar_utm13n(-103.7120, 19.2610)
    assert 630_000 < tx < 640_000 and 2_120_000 < ty < 2_140_000

    # Entradas extremas / corruptas rechazadas limpiamente con 422 (nunca 500 ni caída)
    assert cliente_web_aislado.post("/api/simulador/calcular", json={"rendimiento_km_l": 0.0}).status_code == 422
    assert cliente_web_aislado.post("/api/mapa/recomendar-ubicacion", json={"lat": 0.0, "lon": -103.7}).status_code == 422
    assert cliente_web_aislado.post("/api/simulador/optimizar-meta", json={"meta_semanal_mxn": -50.0}).status_code == 422

    # Todos los notebooks ejecutados con salidas incrustadas reales
    nbs = sorted(glob.glob("laboratorio/*.ipynb") + glob.glob("docs/**/*.ipynb", recursive=True))
    assert len(nbs) == 7
    for p_nb in nbs:
        nb = json.load(open(p_nb, encoding="utf-8"))
        total_out = sum(len(c.get("outputs", [])) for c in nb["cells"])
        assert total_out > 0, f"Notebook sin salidas ejecutadas: {p_nb}"
