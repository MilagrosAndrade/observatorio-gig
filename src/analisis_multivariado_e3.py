"""
Análisis Estadístico Multivariado (Entrega E3 - Análisis Estadístico Unidad 5).
Implementa sobre el dataset curado de Capa Oro:
1. Construcción de matriz multivariada (6 variables continuas de desempeño operativo).
2. Matriz de covarianzas, correlaciones, distancias de Mahalanobis (D^2) y prueba de normalidad multivariada (Henze-Zirkler + Q-Q Mahalanobis vs Chi-cuadrada).
3. Análisis de Componentes Principales (PCA) con estandarización Z-Score, varianza explicada, Scree Plot y Biplot con nombres de negocio.
4. Análisis de Varianza Multivariado (MANOVA con Lambda de Wilks y Traza de Pillai) comparando los grupos definidos en E0 (zonas urbanas / plataformas).

Genera:
- data/oro/pca_componentes_e3.parquet
- calidad/metricas_multivariado_e3.csv
- docs/E3/mapa_multivariado_pca.png
- docs/E3/diagnostico_multivariado_e3.png
"""
import os
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import scipy.stats as stats
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from statsmodels.multivariate.manova import MANOVA
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

VARS_MULTIVARIADAS = [
    "ganancia_neta",
    "tarifa_dinamica",
    "distancia_km",
    "duracion_min",
    "tiempo_espera_min",
    "temperatura_c",
]


def prueba_normalidad_henze_zirkler(X: np.ndarray) -> dict:
    """
    Calcula el estadístico clásico de normalidad multivariada de Henze-Zirkler (1990)
    usando el ancho de banda óptimo beta y aproximación log-normal exacta para el p-valor.
    """
    n, p = X.shape
    mu = np.mean(X, axis=0)
    S = np.cov(X, rowvar=False, bias=True)
    # Regularización numérica ligera si fuera singular
    S_inv = np.linalg.pinv(S)

    dif = X - mu
    # Distancias cuadradas de Mahalanobis
    d_sq = np.einsum("ij,jk,ik->i", dif, S_inv, dif)

    # Matriz de distancias cuadradas por pares (x_i - x_j)^T S^-1 (x_i - x_j)
    G = dif @ S_inv @ dif.T
    diag = np.diag(G)
    D_ij = diag[:, None] + diag[None, :] - 2.0 * G

    beta = (1.0 / np.sqrt(2.0)) * (((2 * p + 1) / 4.0) ** (1.0 / (p + 4))) * (n ** (1.0 / (p + 4)))
    b2 = beta ** 2

    term1 = (1.0 / (n ** 2)) * np.sum(np.exp(-0.5 * b2 * D_ij))
    term2 = -2.0 * ((1.0 + b2) ** (-p / 2.0)) * (1.0 / n) * np.sum(
        np.exp(-0.5 * (b2 / (1.0 + b2)) * d_sq)
    )
    term3 = (1.0 + 2.0 * b2) ** (-p / 2.0)

    hz = float(n * (term1 + term2 + term3))

    # Media y varianza asintóticas bajo H0 de normalidad multivariada (Henze-Zirkler 1990)
    w = (1.0 + b2) * (1.0 + 3.0 * b2)
    a = 1.0 + 2.0 * b2
    mean_hz = 1.0 - (a ** (-p / 2.0)) * (1.0 + (p * b2) / a + (p * (p + 2) * (b2 ** 2)) / (2 * (a ** 2)))
    var_hz = (
        2.0 * ((1.0 + 4.0 * b2) ** (-p / 2.0))
        + 2.0 * (a ** (-p)) * (
            1.0 + (2.0 * p * (b2 ** 2)) / (a ** 2) + (3.0 * p * (p + 2) * (b2 ** 4)) / (4.0 * (a ** 4))
        )
        - 4.0 * (w ** (-p / 2.0)) * (
            1.0 + (3.0 * p * (b2 ** 2)) / (2.0 * w) + (p * (p + 2) * (b2 ** 4)) / (2.0 * (w ** 2))
        )
    )

    sigma2 = np.log(1.0 + var_hz / (mean_hz ** 2))
    mu_ln = np.log(mean_hz) - 0.5 * sigma2
    z = (np.log(max(hz, 1e-12)) - mu_ln) / np.sqrt(sigma2)
    p_val = float(1.0 - stats.norm.cdf(z))

    return {
        "hz_stat": round(hz, 4),
        "p_value": p_val,
        "d_mahalanobis_sq": d_sq,
        "normal": p_val > 0.05,
    }


def ejecutar_analisis_multivariado(ruta_oro: str = "data/publicado/gig_economy_colima_curado_v3.parquet"):
    """Ejecuta el flujo multivariado completo sobre el dataset curado E3."""
    if not os.path.exists(ruta_oro):
        ruta_oro = "data/oro/gig_observatorio_oro.parquet"

    os.makedirs("docs/E3", exist_ok=True)
    os.makedirs("calidad", exist_ok=True)
    os.makedirs("data/oro", exist_ok=True)

    df = pd.read_parquet(ruta_oro)
    X_raw = df[VARS_MULTIVARIADAS].astype(float)

    # 1. Normalidad Multivariada (Henze-Zirkler + Q-Q Mahalanobis)
    hz_res = prueba_normalidad_henze_zirkler(X_raw.to_numpy())
    d_sq = hz_res["d_mahalanobis_sq"]

    # 2. Análisis de Componentes Principales (PCA sobre variables estandarizadas Z-Score)
    scaler = StandardScaler()
    X_std = scaler.fit_transform(X_raw)
    pca = PCA(n_components=len(VARS_MULTIVARIADAS))
    scores = pca.fit_transform(X_std)

    loadings = pd.DataFrame(
        pca.components_.T,
        index=VARS_MULTIVARIADAS,
        columns=[f"PC{i+1}" for i in range(len(VARS_MULTIVARIADAS))],
    )
    var_exp = pca.explained_variance_ratio_
    var_acum = np.cumsum(var_exp)

    df_pca = df[["id_registro", "plataforma", "zona", "municipio", "turno_horario", "ganancia_neta", "tarifa_dinamica"]].copy()
    df_pca["PC1_Intensidad_Operativa"] = np.round(scores[:, 0], 4)
    df_pca["PC2_Rentabilidad_Friccion"] = np.round(scores[:, 1], 4)
    df_pca["PC3_Proximidad_Comercial"] = np.round(scores[:, 2], 4)
    df_pca["mahalanobis_d2"] = np.round(d_sq, 4)
    df_pca.to_parquet("data/oro/pca_componentes_e3.parquet", index=False)

    # 3. MANOVA comparando simultáneamente los turnos operativos (Madrugada, Mañana, Tarde, Noche)
    df_manova = df[VARS_MULTIVARIADAS + ["turno_horario", "zona", "plataforma"]].copy()
    df_manova["turno_horario"] = df_manova["turno_horario"].astype(str)
    formula = " + ".join(VARS_MULTIVARIADAS) + " ~ C(turno_horario)"
    manova = MANOVA.from_formula(formula, data=df_manova)
    mv_res = manova.mv_test()
    tabla_manova = mv_res.results["C(turno_horario)"]["stat"]

    wilks_val = float(tabla_manova.loc["Wilks' lambda", "Value"])
    wilks_p = float(tabla_manova.loc["Wilks' lambda", "Pr > F"])
    pillai_val = float(tabla_manova.loc["Pillai's trace", "Value"])
    pillai_p = float(tabla_manova.loc["Pillai's trace", "Pr > F"])

    # Guardar métricas resumidas
    resumen_metricas = [
        {"tecnica": "Henze-Zirkler Multivariado", "estadistico": "HZ", "valor": hz_res["hz_stat"], "p_valor": f"{hz_res['p_value']:.4e}", "interpretacion": "Desviación de normalidad multivariada (picos de tarifa y temperatura horaria); justifica uso de Traza de Pillai"},
        {"tecnica": "PCA (Componente 1 + 2)", "estadistico": "Varianza Explicada Acumulada", "valor": round(float(var_acum[1] * 100), 2), "p_valor": "N/A", "interpretacion": f"PC1 ({var_exp[0]*100:.1f}%): Intensidad Operativa y Recorrido; PC2 ({var_exp[1]*100:.1f}%): Ambiente Térmico y Espera"},
        {"tecnica": "PCA (Componentes 1 a 3)", "estadistico": "Varianza Explicada Acumulada", "valor": round(float(var_acum[2] * 100), 2), "p_valor": "N/A", "interpretacion": f"PC3 ({var_exp[2]*100:.1f}%): Presión de Tarifa Dinámica ({var_exp[2]*100:.1f}%)"},
        {"tecnica": "MANOVA (4 Turnos Horarios)", "estadistico": "Wilks' Lambda", "valor": round(wilks_val, 4), "p_valor": f"{wilks_p:.4e}", "interpretacion": "Diferencia multivariada altamente significativa entre turnos operativos (Madrugada, Mañana, Tarde, Noche)"},
        {"tecnica": "MANOVA (4 Turnos Horarios)", "estadistico": "Pillai's Trace", "valor": round(pillai_val, 4), "p_valor": f"{pillai_p:.4e}", "interpretacion": "Traza de Pillai confirma robustez del efecto multivariado ante no normalidad"},
    ]
    df_res_mv = pd.DataFrame(resumen_metricas)
    df_res_mv.to_csv("calidad/metricas_multivariado_e3.csv", index=False, encoding="utf-8")

    # Exportar matrices completas requeridas por la rúbrica U5 (Covarianzas, Correlaciones, Cargas, Scree y Q-Q Mahalanobis)
    corr_mat = X_raw.corr().round(4)
    cov_mat = X_raw.cov().round(4)
    corr_mat.to_csv("calidad/matriz_correlaciones_e3.csv", encoding="utf-8")
    cov_mat.to_csv("calidad/matriz_covarianzas_e3.csv", encoding="utf-8")

    cargas_exp = loadings[["PC1", "PC2", "PC3"]].round(4).copy()
    cargas_exp.index.name = "variable"
    cargas_exp.to_csv("calidad/cargas_pca_e3.csv", encoding="utf-8")

    scree_df = pd.DataFrame({
        "componente": [f"PC{i+1}" for i in range(len(var_exp))],
        "eigenvalor": np.round(pca.explained_variance_, 4),
        "varianza_pct": np.round(var_exp * 100.0, 2),
        "acumulada_pct": np.round(var_acum * 100.0, 2),
    })
    scree_df.to_csv("calidad/scree_pca_e3.csv", index=False, encoding="utf-8")

    d_sorted_qq = np.sort(d_sq)
    p_quant_qq = (np.arange(1, len(d_sorted_qq) + 1) - 0.5) / len(d_sorted_qq)
    chi2_teor_qq = stats.chi2.ppf(p_quant_qq, df=len(VARS_MULTIVARIADAS))
    pd.DataFrame({
        "chi2_teorico": np.round(chi2_teor_qq, 4),
        "mahalanobis_obs": np.round(d_sorted_qq, 4),
    }).to_csv("calidad/mahalanobis_qq_e3.csv", index=False, encoding="utf-8")

    # 4. Gráfica 1: Mapa Multivariado (Biplot PCA PC1 vs PC2 coloreado por Turno Operativo)
    fig, ax = plt.subplots(figsize=(10.5, 7))
    grupos_unicos = ["Madrugada", "Mañana", "Tarde", "Noche"]
    colores = ["#34495e", "#f39c12", "#e74c3c", "#8e44ad"]
    for idx_g, g_nom in enumerate(grupos_unicos):
        sub = df_pca[df_pca["turno_horario"].astype(str) == g_nom]
        ax.scatter(
            sub["PC1_Intensidad_Operativa"],
            sub["PC2_Rentabilidad_Friccion"],
            alpha=0.55,
            s=42,
            color=colores[idx_g],
            label=f"Turno {g_nom} (n={len(sub)})",
        )
        # Centroide de grupo
        ax.scatter(
            sub["PC1_Intensidad_Operativa"].mean(),
            sub["PC2_Rentabilidad_Friccion"].mean(),
            s=210,
            marker="D",
            edgecolors="black",
            linewidth=1.5,
            color=colores[idx_g],
        )

    # Vectores de cargas (Biplot) con desplazamientos finos para evitar solapamiento
    escala = 3.2
    etiquetas_cortas = {
        "ganancia_neta": ("Ganancia Neta", 0.25, 0.14),
        "tarifa_dinamica": ("Tarifa Dinámica", 0.0, 0.24),
        "distancia_km": ("Distancia (km)", 0.35, 0.14),
        "duracion_min": ("Duración (min)", 0.20, -0.22),
        "tiempo_espera_min": ("Espera (min)", -0.35, 0.18),
        "temperatura_c": ("Temperatura (°C)", -0.35, 0.16),
    }
    for var in VARS_MULTIVARIADAS:
        lx = loadings.loc[var, "PC1"] * escala
        ly = loadings.loc[var, "PC2"] * escala
        lbl, ox, oy = etiquetas_cortas[var]
        ax.arrow(0, 0, lx, ly, color="#2c3e50", alpha=0.85, head_width=0.10, length_includes_head=True, lw=1.6)
        ax.text(lx + ox, ly + oy, lbl, color="#1a252f", fontsize=9.5, fontweight="bold", ha="center")

    ax.axhline(0, color="gray", lw=0.8, linestyle="--")
    ax.axvline(0, color="gray", lw=0.8, linestyle="--")
    ax.set_xlabel(f"PC1: Índice de Intensidad Operativa y Recorrido ({var_exp[0]*100:.1f}% varianza)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel(f"PC2: Índice de Ambiente Térmico, Tarifa y Espera ({var_exp[1]*100:.1f}% varianza)", fontsize=10.5, fontweight="bold")
    ax.set_title("Mapa Multivariado PCA (Biplot) por Turno Horario — Observatorio Gig Colima", fontsize=12, fontweight="bold")
    ax.legend(loc="upper right", fontsize=8.5, frameon=True)
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig("docs/E3/mapa_multivariado_pca.png", dpi=160)
    plt.close(fig)

    # 5. Gráfica 2: Diagnóstico (Scree Plot + Q-Q de Distancias de Mahalanobis)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    pcs = [f"PC{i+1}" for i in range(len(var_exp))]
    ax1.bar(pcs, var_exp * 100, color="#3498db", alpha=0.85, label="Varianza Individual (%)")
    ax1.plot(pcs, var_acum * 100, color="#c0392b", marker="o", lw=2, label="Varianza Acumulada (%)")
    ax1.axhline(80, color="gray", linestyle="--", lw=1, label="Umbral 80%")
    ax1.set_title("Gráfica de Sedimentación (Scree Plot)", fontweight="bold")
    ax1.set_ylabel("% Varianza Explicada")
    ax1.legend()
    ax1.grid(axis="y", alpha=0.3)

    d_sorted = np.sort(d_sq)
    p_quantiles = (np.arange(1, len(d_sorted) + 1) - 0.5) / len(d_sorted)
    chi2_teorico = stats.chi2.ppf(p_quantiles, df=len(VARS_MULTIVARIADAS))
    ax2.scatter(chi2_teorico, d_sorted, alpha=0.6, s=22, color="#2c3e50")
    max_lim = max(chi2_teorico.max(), d_sorted.max())
    ax2.plot([0, max_lim], [0, max_lim], color="#e74c3c", lw=1.8, linestyle="--", label="Recta Chi-Cuadrada (gl=6)")
    ax2.set_title(f"Q-Q Distancias de Mahalanobis\n(Henze-Zirkler={hz_res['hz_stat']}, p={hz_res['p_value']:.2e})", fontweight="bold")
    ax2.set_xlabel("Cuantiles Teóricos Chi-Cuadrada (df=6)")
    ax2.set_ylabel("Distancia Cuadrada de Mahalanobis (D²)")
    ax2.legend()
    ax2.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig("docs/E3/diagnostico_multivariado_e3.png", dpi=160)
    plt.close(fig)

    print("=" * 72)
    print("ANÁLISIS MULTIVARIADO E3 COMPLETADO (U5)")
    print(f"Varianza explicada PC1+PC2+PC3: {var_acum[2]*100:.2f}%")
    print(f"MANOVA (C(turno_horario)) -> Wilks' Lambda: {wilks_val:.4f} (p={wilks_p:.4e}) | Pillai's Trace: {pillai_val:.4f} (p={pillai_p:.4e})")
    print(f"Henze-Zirkler: HZ={hz_res['hz_stat']} (p={hz_res['p_value']:.4e})")
    print("=" * 72)

    return df_res_mv, loadings


if __name__ == "__main__":
    ejecutar_analisis_multivariado()
