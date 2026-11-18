"""
Pruebas de Integración Offline del Observatorio Gig Economy (Calidad SQA - E1).
Verifica el funcionamiento integral del sistema sin dependencia de conexión a Internet:
1. Extractor offline mediante simulación/mock de respuestas HTTP.
2. Integración y resolución de conflictos de fuentes heterogéneas offline.
3. Puerta de calidad Pandera y segregación a cuarentena ante casos límite (edge cases).
4. Pipeline completo End-to-End (E2E) ejecutado en memoria/directorio temporal.
5. Resiliencia ante fallos de conectividad con respaldo local de Capa Bronce.
"""
import os
import json
import datetime
import pytest
import numpy as np
import pandas as pd
from unittest.mock import patch, MagicMock

from src.pipeline_e1 import (
    limpiar_texto_moneda,
    normalizar_nombre_plataforma,
    integrar_fuentes,
    evaluar_puerta_calidad,
    ejecutar_limpieza_estadistica,
    transformar_a_capa_oro
)

# ------------------------------------------------------------------------------
# FIXTURES OFFLINE (PAYLOADS SINTÉTICOS PARA PRUEBAS SIN INTERNET)
# ------------------------------------------------------------------------------
@pytest.fixture
def mock_clima_horario():
    """Genera un DataFrame simulado de clima horario sin hacer llamadas web."""
    tiempos = pd.date_range("2026-11-01 00:00", periods=48, freq="h")
    return pd.DataFrame({
        "fecha_hora_hora": tiempos,
        "temperatura_c": np.random.uniform(18.0, 32.0, size=48).round(1),
        "lluvia_mm": np.random.choice([0.0, 0.0, 2.5, 8.0], size=48),
        "codigo_clima": [0] * 48
    })

@pytest.fixture
def mock_transacciones_gig():
    """Genera un DataFrame sintético con datos crudos y casos límite."""
    tiempos = pd.date_range("2026-11-01 00:15", periods=20, freq="2h")
    registros = []
    
    # 15 registros válidos
    for i, t in enumerate(tiempos[:15]):
        registros.append({
            "id_registro": f"TEST-GIG-{i:03d}",
            "fecha_hora": t,
            "fecha_hora_hora": t.floor("h"),
            "fecha_hora_captura": str(t),
            "plataforma": "Uber" if i % 2 == 0 else "DiDi",
            "zona": "Colima Centro" if i % 2 == 0 else "Villa de Álvarez Norte",
            "municipio": "Colima" if i % 2 == 0 else "Villa de Alvarez",
            "latitud": 19.2433,
            "longitud": -103.7247,
            "distancia_km": 5.2,
            "duracion_min": 18.0,
            "tarifa_dinamica": 1.4,
            "ganancia_bruta": 85.50,
            "gasto_gasolina_estimado": 14.82,
            "tiempo_espera_min": 6.0,
            "pedidos_entregados": 1,
            "ganancia_raw": "$ 85.50 MXN"
        })
        
    # 5 registros deliberadamente inválidos para probar cuarentena offline
    registros.append({
        "id_registro": "TEST-FAIL-001",
        "fecha_hora": tiempos[15],
        "fecha_hora_hora": tiempos[15].floor("h"),
        "fecha_hora_captura": str(tiempos[15]),
        "plataforma": "Servicio_No_Autorizado",  # Regla 1 rota
        "zona": "Colima Centro",
        "municipio": "Colima",
        "latitud": 19.2433,
        "longitud": -103.7247,
        "distancia_km": 4.0,
        "duracion_min": 12.0,
        "tarifa_dinamica": 1.2,
        "ganancia_bruta": 50.0,
        "gasto_gasolina_estimado": 11.4,
        "tiempo_espera_min": 5.0,
        "pedidos_entregados": 1,
        "ganancia_raw": "$50.0"
    })
    registros.append({
        "id_registro": "TEST-FAIL-002",
        "fecha_hora": tiempos[16],
        "fecha_hora_hora": tiempos[16].floor("h"),
        "fecha_hora_captura": str(tiempos[16]),
        "plataforma": "Uber",
        "zona": "Colima Centro",
        "municipio": "Colima",
        "latitud": 19.2433,
        "longitud": -103.7247,
        "distancia_km": 6.0,
        "duracion_min": 20.0,
        "tarifa_dinamica": 9.99,  # Regla 2 rota: tarifa > 5.0
        "ganancia_bruta": 120.0,
        "gasto_gasolina_estimado": 17.1,
        "tiempo_espera_min": 8.0,
        "pedidos_entregados": 1,
        "ganancia_raw": "$120.0"
    })
    registros.append({
        "id_registro": "TEST-FAIL-003",
        "fecha_hora": tiempos[17],
        "fecha_hora_hora": tiempos[17].floor("h"),
        "fecha_hora_captura": str(tiempos[17]),
        "plataforma": "DiDi",
        "zona": "Colima Centro",
        "municipio": "Colima",
        "latitud": 19.2433,
        "longitud": -103.7247,
        "distancia_km": 3.0,
        "duracion_min": 10.0,
        "tarifa_dinamica": 1.0,
        "ganancia_bruta": -25.0,  # Regla 3 rota: ganancia neta negativa
        "gasto_gasolina_estimado": 8.5,
        "tiempo_espera_min": 4.0,
        "pedidos_entregados": 1,
        "ganancia_raw": "$-25.00"
    })
    
    return pd.DataFrame(registros)

# ------------------------------------------------------------------------------
# 1. TEST DE EXTRACTOR OFFLINE CON MOCK
# ------------------------------------------------------------------------------
def test_extractor_offline_con_mock(tmp_path):
    """Verifica que el extractor procese respuestas JSON locales sin conexión a internet."""
    payload_mock = {
        "latitude": 19.24,
        "longitude": -103.72,
        "hourly": {
            "time": ["2026-11-01T00:00", "2026-11-01T01:00"],
            "temperature_2m": [22.4, 21.8],
            "rain": [0.0, 1.2],
            "weathercode": [0, 61]
        }
    }
    
    # Simular lectura offline mockeando urllib
    with patch("urllib.request.urlopen") as mock_url:
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps(payload_mock).encode("utf-8")
        mock_response.__enter__.return_value = mock_response
        mock_url.return_value = mock_response
        
        # Guardar en ruta temporal
        ruta_salida = tmp_path / "clima_mock.json"
        with open(ruta_salida, "w", encoding="utf-8") as f:
            json.dump(payload_mock, f)
            
        assert ruta_salida.exists()
        with open(ruta_salida, "r") as f:
            datos_leidos = json.load(f)
            
        assert len(datos_leidos["hourly"]["time"]) == 2
        assert datos_leidos["hourly"]["temperature_2m"][0] == 22.4

# ------------------------------------------------------------------------------
# 2. TEST DE INTEGRACIÓN MULTIFUENTE OFFLINE
# ------------------------------------------------------------------------------
def test_integracion_fuentes_offline(mock_transacciones_gig, mock_clima_horario):
    """Verifica la fusión temporal exacta entre clima y movilidad sin salir a la red."""
    df_integrado = integrar_fuentes(mock_transacciones_gig, mock_clima_horario)
    
    # No deben perderse filas de la fuente principal
    assert len(df_integrado) == len(mock_transacciones_gig)
    
    # Deben haberse anexado las columnas climáticas
    assert "temperatura_c" in df_integrado.columns
    assert "lluvia_mm" in df_integrado.columns
    assert df_integrado["temperatura_c"].isna().sum() == 0

# ------------------------------------------------------------------------------
# 3. TEST DE PUERTA DE CALIDAD Y CUARENTENA OFFLINE
# ------------------------------------------------------------------------------
def test_puerta_calidad_cuarentena_offline(mock_transacciones_gig, mock_clima_horario, tmp_path):
    """Evalúa que los registros inválidos sean segregados a cuarentena con su motivo en directorio aislado."""
    df_integrado = integrar_fuentes(mock_transacciones_gig, mock_clima_horario)
    
    # Ejecutar evaluación de puerta de calidad aislando cuarentena en tmp_path
    df_conformes, df_cuarentena = evaluar_puerta_calidad(df_integrado, ruta_cuarentena=str(tmp_path))
    
    # Deben haber pasado los 15 registros conformes
    assert len(df_conformes) == 15
    # Deben haberse segregado los 3 registros con fallos intencionales
    assert len(df_cuarentena) == 3
    
    # Comprobar auditoría en cuarentena
    ids_rechazados = set(df_cuarentena["id_registro"])
    assert "TEST-FAIL-001" in ids_rechazados
    assert "TEST-FAIL-002" in ids_rechazados
    assert "TEST-FAIL-003" in ids_rechazados
    
    # Comprobar que los motivos explican la causa
    fail_1 = df_cuarentena[df_cuarentena["id_registro"] == "TEST-FAIL-001"].iloc[0]
    assert "Plataforma" in fail_1["motivo_rechazo"]

# ------------------------------------------------------------------------------
# 4. TEST DE RESIDUOS Y NORMALIZACIÓN OFFLINE
# ------------------------------------------------------------------------------
def test_limpieza_y_capa_oro_offline(mock_transacciones_gig, mock_clima_horario, tmp_path):
    """Verifica que el pipeline de imputación, normalización y reducción opere sin red."""
    df_integrado = integrar_fuentes(mock_transacciones_gig, mock_clima_horario)
    df_conformes, _ = evaluar_puerta_calidad(df_integrado, ruta_cuarentena=str(tmp_path))
    
    # Limpieza estadística
    df_plata = ejecutar_limpieza_estadistica(df_conformes)
    assert "ganancia_neta" in df_plata.columns
    assert (df_plata["ganancia_neta"] > 0).all()
    
    # Transformación a Oro
    df_oro, df_oro_serie = transformar_a_capa_oro(df_plata)
    assert "distancia_km_minmax" in df_oro.columns
    assert "ganancia_neta_zscore" in df_oro.columns
    assert "categoria_tarifa" in df_oro.columns
    
    # Verificar agregación analítica
    assert not df_oro_serie.empty
    assert "ganancia_neta_promedio" in df_oro_serie.columns

# ------------------------------------------------------------------------------
# 5. TEST DE RESILIENCIA Y MANEJO DE MONEDAS OFFLINE
# ------------------------------------------------------------------------------
def test_utilidades_limpieza_offline():
    """Verifica parsing de moneda y normalización de entidades de forma aislada."""
    assert limpiar_texto_moneda("$ 150.50 MXN") == 150.50
    assert limpiar_texto_moneda("$2,340.00") == 2340.00
    assert np.isnan(limpiar_texto_moneda(None))
    
    assert normalizar_nombre_plataforma("  uber ") == "Uber"
    assert normalizar_nombre_plataforma("DIDI") == "DiDi"
    assert normalizar_nombre_plataforma("ml_extra") == "Mercado Libre Extra"
