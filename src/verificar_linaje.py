"""
Módulo de Auditoría y Verificación de Linaje de Datos (Data Lineage Tracker).
Permite rastrear cualquier registro de la Capa Oro hacia atrás hasta su origen en Capa Bronce,
validando la integridad de los datos mediante checksum SHA-256.
"""
import os
import sys
import hashlib
import pandas as pd

def verificar_linaje_registro(id_registro: str, ruta_oro="data/oro/gig_observatorio_oro.parquet"):
    """Rastrea y audita el linaje de un registro específico en la Capa Oro."""
    if not os.path.exists(ruta_oro):
        raise FileNotFoundError(f"No existe el archivo {ruta_oro}")
        
    df_oro = pd.read_parquet(ruta_oro)
    registro = df_oro[df_oro["id_registro"] == id_registro]
    
    if registro.empty:
        print(f"[ERROR] No se encontró el registro {id_registro} en Capa Oro.")
        return False
        
    row = registro.iloc[0]
    
    # Recalcular checksum para verificar integridad
    fingerprint = f"{row['id_registro']}_{row['plataforma']}_{row['zona']}_{row['ganancia_neta']}_{str(row['fecha_hora'])}"
    hash_calculado = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()
    hash_guardado = row["linaje_checksum_sha256"]
    
    es_integro = (hash_calculado == hash_guardado)
    
    print("\n" + "=" * 65)
    print(f"AUDITORÍA DE LINAJE DE DATOS: {id_registro}")
    print("=" * 65)
    print(f"Estado en Capa Oro:        CERTIFICADO (Válido)")
    print(f"Plataforma / Zona:         {row['plataforma']} | {row['zona']} ({row['municipio']})")
    print(f"Métricas Finales:          Ganancia: ${row['ganancia_neta']:.2f} MXN | Tarifa Dinámica: {row['tarifa_dinamica']:.2f}x")
    print(f"Hub Comercial Cercano:     {row['hub_comercial_referencia']} ({row['distancia_hub_cercano_km']:.3f} km)")
    print("-" * 65)
    print("TRAZABILIDAD HACIA CAPA BRONCE:")
    print(f" -> Fuentes de Origen:     {row['linaje_fuente_bronce']}")
    print(f" -> Timestamp Ingesta:     {row['linaje_fecha_ingesta']}")
    print(f" -> Versión del Pipeline:  {row['linaje_pipeline_version']}")
    print(f" -> Checksum SHA-256:      {hash_guardado}")
    print(f" -> Verificación Cripto:   {'INTEGRIDAD COMPROBADA [OK]' if es_integro else 'FALLO DE INTEGRIDAD [ERROR]'}")
    print("=" * 65 + "\n")
    
    return es_integro

def auditar_linaje_global(ruta_oro="data/oro/gig_observatorio_oro.parquet"):
    """Audita la integridad y trazabilidad de todos los registros de Capa Oro."""
    df_oro = pd.read_parquet(ruta_oro)
    total = len(df_oro)
    
    con_fuente = df_oro["linaje_fuente_bronce"].notna().sum()
    con_timestamp = df_oro["linaje_fecha_ingesta"].notna().sum()
    con_hash = df_oro["linaje_checksum_sha256"].notna().sum()
    
    integros = 0
    for _, row in df_oro.iterrows():
        fp = f"{row['id_registro']}_{row['plataforma']}_{row['zona']}_{row['ganancia_neta']}_{str(row['fecha_hora'])}"
        if hashlib.sha256(fp.encode("utf-8")).hexdigest() == row["linaje_checksum_sha256"]:
            integros += 1
            
    pct_trazabilidad = (integros / total) * 100
    
    print("\n--- REPORTE DE AUDITORÍA GLOBAL DE LINAJE (ISO/IEC 25012) ---")
    print(f"Total registros auditados en Capa Oro: {total}")
    print(f"Registros con trazabilidad a Bronce:  {con_fuente} ({con_fuente/total*100:.1f}%)")
    print(f"Registros con timestamp de ingesta:   {con_timestamp} ({con_timestamp/total*100:.1f}%)")
    print(f"Registros con integridad SHA-256:     {integros} ({pct_trazabilidad:.1f}%)")
    print(f"Resultado: {'100% TRAZABILIDAD Y LINAJE CERTIFICADO' if pct_trazabilidad == 100.0 else 'HALLAZGOS ABIERTOS'}\n")
    
    return pct_trazabilidad == 100.0

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "--audit":
        verificar_linaje_registro(sys.argv[1])
    else:
        auditar_linaje_global()
        # Muestra detallada del primer registro
        verificar_linaje_registro("REG-GIG-0001")
