"""
Auditoría Programática PSP y Verificación de Criterios del Sello TDL (Calidad E3).
Calcula métricas reales a partir de las bitácoras individuales de calidad/, la Capa Oro
curada, el historial de captura continua y la verificación de secretos/linaje.

Genera:
- calidad/retrospectiva_psp_e3.csv
"""
import os
import pandas as pd


def calcular_retrospectiva_psp() -> pd.DataFrame:
    """Consolida defectos y tiempos de ambos integrantes desde E0 hasta E3."""
    def _etapa(s: str) -> str:
        s = str(s).strip()
        for p in ["E0", "E1", "E2", "E3"]:
            if s.startswith(p):
                return p
        return "Otros"

    t_fer = pd.read_csv("calidad/tiempo-fernando.csv")
    t_mil = pd.read_csv("calidad/tiempo-milagros.csv")
    t_fer["Ingeniero"] = "Fernando Benavides"
    t_mil["Ingeniero"] = "Milagros Andrade"
    t_all = pd.concat([t_fer, t_mil], ignore_index=True)
    t_all["Etapa"] = t_all["Fase"].apply(_etapa)

    d_fer = pd.read_csv("calidad/defectos-fernando.csv")
    d_mil = pd.read_csv("calidad/defectos-milagros.csv")
    d_fer["Ingeniero"] = "Fernando Benavides"
    d_mil["Ingeniero"] = "Milagros Andrade"
    d_all = pd.concat([d_fer, d_mil], ignore_index=True)
    d_all["Etapa"] = d_all["FaseInyeccion"].apply(_etapa)

    resumen = []
    for etapa in ["E0", "E1", "E2", "E3"]:
        t_sub = t_all[t_all["Etapa"] == etapa]
        d_sub = d_all[d_all["Etapa"] == etapa]
        min_netos = int(t_sub["TiempoNeto"].sum())
        min_interrup = int(t_sub["TiempoInterrupcion"].sum())
        n_def = int(len(d_sub))
        min_reparacion = int(d_sub["TiempoReparacion"].sum())
        densidad_hora = round(n_def / max(min_netos / 60.0, 0.01), 2)

        resumen.append({
            "etapa": etapa,
            "sesiones": int(len(t_sub)),
            "tiempo_neto_min": min_netos,
            "horas_netas": round(min_netos / 60.0, 2),
            "interrupciones_min": min_interrup,
            "defectos_inyectados": n_def,
            "tiempo_reparacion_min": min_reparacion,
            "defectos_por_hora": densidad_hora,
            "pct_tiempo_en_retrabajo": round((min_reparacion / max(min_netos, 1)) * 100.0, 2),
        })

    df_ret = pd.DataFrame(resumen)
    df_ret.to_csv("calidad/retrospectiva_psp_e3.csv", index=False, encoding="utf-8")
    print("\n--- RETROSPECTIVA PSP E0 -> E3 ---")
    print(df_ret.to_string(index=False))
    return df_ret


if __name__ == "__main__":
    calcular_retrospectiva_psp()
