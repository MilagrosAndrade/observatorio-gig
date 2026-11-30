"""
Generador del Jupyter Notebook de Análisis Estadístico Multivariado (Entrega E3 - Unidad 5).
Ubicación: laboratorio/multivariado_e3.ipynb y docs/E3/multivariado.ipynb
"""
import os
import json


def generar_notebook_multivariado():
    nb = {
        "cells": [],
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3"
            },
            "language_info": {
                "name": "python",
                "version": "3.11"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 5
    }

    def add_md(source):
        nb["cells"].append({
            "cell_type": "markdown",
            "metadata": {},
            "source": [line + "\n" for line in source.split("\n")]
        })

    def add_code(source):
        nb["cells"].append({
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [line + "\n" for line in source.split("\n")]
        })

    add_md("""# Proyecto Integrador: TRUSTED DATA LAB
## Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
### Laboratorio Estadístico E3: Análisis Multivariado (PCA, Normalidad Multivariada y MANOVA)
**Asignatura:** Análisis Estadístico para Ciencia de Datos (Unidad 5) — Mtro. Joel  
**Integrantes:** Fernando Benavides Manzo, Milagros Andrade  

---
### Contenido del Laboratorio:
1. **Matriz Multivariada ($p = 6$ variables):** Vector de medias, matriz de covarianzas y correlaciones.
2. **Normalidad Multivariada:** Prueba de Henze-Zirkler, distancias cuadradas de Mahalanobis ($D^2$) y gráfico Q-Q vs $\\chi^2_6$.
3. **Análisis de Componentes Principales (PCA):** Estandarización Z-Score, gráfica de sedimentación, varianza explicada, interpretación de cargas con nombres de negocio y Biplot.
4. **MANOVA (5 Subzonas Metropolitanas):** Lambda de Wilks y Traza de Pillai explicando su ventaja sobre múltiples ANOVAs univariados.
5. **Mapa de Perfiles Multivariados para el Cliente:** Interpretación estratégica para repartidores en Colima y Villa de Álvarez.""")

    add_code("""import numpy as np
import pandas as pd
import scipy.stats as stats
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from statsmodels.multivariate.manova import MANOVA
from src.analisis_multivariado_e3 import prueba_normalidad_henze_zirkler, VARS_MULTIVARIADAS

sns.set_theme(style='whitegrid')
df = pd.read_parquet('../data/publicado/gig_economy_colima_curado_v3.parquet')
X = df[VARS_MULTIVARIADAS].astype(float)
print(f'Matriz Multivariada: {X.shape[0]} observaciones x {X.shape[1]} variables')
print('\\nVector de Medias:\\n', X.mean().round(3))""")

    add_code("""# Matriz de Correlaciones y Covarianzas
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
sns.heatmap(X.corr(), annot=True, cmap='coolwarm', fmt='.2f', ax=axes[0])
axes[0].set_title('Matriz de Correlaciones de Pearson')
sns.heatmap(X.cov(), annot=True, cmap='Blues', fmt='.1f', ax=axes[1])
axes[1].set_title('Matriz de Covarianzas')
plt.tight_layout()
plt.show()""")

    add_code("""# Prueba de Normalidad Multivariada (Henze-Zirkler) y Q-Q de Mahalanobis
hz = prueba_normalidad_henze_zirkler(X.to_numpy())
print(f"Estadístico Henze-Zirkler (HZ): {hz['hz_stat']} | p-valor: {hz['p_value']:.4e}")

d_sorted = np.sort(hz['d_mahalanobis_sq'])
p_q = (np.arange(1, len(d_sorted) + 1) - 0.5) / len(d_sorted)
chi2_q = stats.chi2.ppf(p_q, df=X.shape[1])

plt.figure(figsize=(6.5, 5))
plt.scatter(chi2_q, d_sorted, alpha=0.6)
m = max(chi2_q.max(), d_sorted.max())
plt.plot([0, m], [0, m], 'r--', label='Chi-cuadrada teórica (gl=6)')
plt.title(f'Q-Q Plot Distancias de Mahalanobis (HZ={hz["hz_stat"]})')
plt.xlabel('Cuantiles Chi-cuadrada')
plt.ylabel('Distancia de Mahalanobis D²')
plt.legend()
plt.show()""")

    add_code("""# Análisis de Componentes Principales (PCA) con estandarización Z-Score
scaler = StandardScaler()
X_std = scaler.fit_transform(X)
pca = PCA(n_components=len(VARS_MULTIVARIADAS))
scores = pca.fit_transform(X_std)

loadings = pd.DataFrame(
    pca.components_.T,
    index=VARS_MULTIVARIADAS,
    columns=[f'PC{i+1}' for i in range(len(VARS_MULTIVARIADAS))]
)
print('Varianza Explicada por Componente:', (pca.explained_variance_ratio_ * 100).round(2))
print('Varianza Acumulada:', (np.cumsum(pca.explained_variance_ratio_) * 100).round(2))
loadings.round(3)""")

    add_code("""# MANOVA: Comparación multivariada entre los 4 turnos horarios operativos
df_mv = df[VARS_MULTIVARIADAS + ['turno_horario', 'zona']].copy()
df_mv['turno_horario'] = df_mv['turno_horario'].astype(str)
formula = ' + '.join(VARS_MULTIVARIADAS) + ' ~ C(turno_horario)'
manova = MANOVA.from_formula(formula, data=df_mv)
print(manova.mv_test())""")

    add_md("""### Interpretación Estratégica (MANOVA vs Múltiples ANOVA)
Correr 6 pruebas ANOVA separadas inflaría el error Tipo I familiar ($1 - (1 - 0.05)^6 \\approx 26.5\\%$) e ignoraría la estructura de covarianza entre la distancia, la tarifa dinámica, el tiempo muerto y la distancia al hub comercial. **MANOVA** evalúa la diferencia simultánea sobre el vector de medias completo usando la **Traza de Pillai** (estadístico robusto ante la desviación de normalidad multivariada causada por picos de tarifa dinámica) y **Lambda de Wilks**.""")

    for ruta in ["laboratorio/multivariado_e3.ipynb", "docs/E3/multivariado.ipynb"]:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        txt_nb = json.dumps(nb, indent=2, ensure_ascii=False)
        if ruta.startswith("docs/"):
            txt_nb = txt_nb.replace("../data/", "../../data/").replace("../calidad/", "../../calidad/")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(txt_nb)
        print(f"[OK] Notebook generado: {ruta}")


if __name__ == "__main__":
    generar_notebook_multivariado()
