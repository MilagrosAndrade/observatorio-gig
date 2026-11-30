"""
Generador del Jupyter Notebook de Experimentos Factoriales (Análisis Estadístico E2 - Unidad 4).
Ubicación: laboratorio/experimento_e2.ipynb y docs/E2/experimento.ipynb
"""
import os
import json


def generar_notebook_experimento():
    nb = {
        "cells": [],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }

    def add_md(src):
        nb["cells"].append({"cell_type": "markdown", "metadata": {}, "source": [l + "\n" for l in src.split("\n")]})

    def add_code(src):
        nb["cells"].append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [l + "\n" for l in src.split("\n")]})

    add_md("""# Proyecto Integrador: TRUSTED DATA LAB
## Observatorio de Rentabilidad para Repartidores (Gig Economy Colima)
### Laboratorio Estadístico E2: Diseño Factorial $2^3$, ANOVA de Dos Vías y Fraccionado $2^{4-1}$
**Asignatura:** Análisis Estadístico para Ciencia de Datos (Unidad 4) — Mtro. Joel  
**Integrantes:** Fernando Benavides Manzo, Milagros Andrade""")

    add_code("""import pandas as pd
import scipy.stats as stats
import statsmodels.api as sm
from statsmodels.formula.api import ols
import matplotlib.pyplot as plt
import seaborn as sns

df_23 = pd.read_csv('../calidad/experimento_factorial_e2.csv')
print('Corridas Aleatorizadas del Experimento 2^3 (con Bloqueo):')
df_23.head(16)""")

    add_code("""# ANOVA de efectos fijos del experimento factorial 2^3
mod_23 = ols('Tiempo_ms ~ C(Bloque) + A_Vectorizacion * B_cKDTree * C_ZSTD', data=df_23).fit()
print(sm.stats.anova_lm(mod_23, typ=2))
w, p = stats.shapiro(mod_23.resid)
print(f'Shapiro-Wilk residuos 2^3: W={w:.4f}, p={p:.4f}')""")

    add_code("""# ANOVA de Dos Vías con Interacción: Plataforma (3) x Turno Horario (4)
df_oro = pd.read_parquet('../data/publicado/gig_economy_colima_curado_v3.parquet')
df_oro['plataforma'] = df_oro['plataforma'].astype(str)
df_oro['turno_horario'] = df_oro['turno_horario'].astype(str)
mod_2v = ols('ganancia_neta ~ C(plataforma) * C(turno_horario)', data=df_oro).fit()
print(sm.stats.anova_lm(mod_2v, typ=2))

plt.figure(figsize=(9, 5))
sns.pointplot(data=df_oro, x='turno_horario', y='ganancia_neta', hue='plataforma', order=['Madrugada', 'Mañana', 'Tarde', 'Noche'])
plt.title('Gráfica de Interacción: Plataforma × Turno Horario')
plt.ylabel('Ganancia Neta ($ MXN)')
plt.show()

# Puerta Estadística 3: Validación Robusta HC3 y Kruskal-Wallis No Paramétrico
val_np = pd.read_csv('../calidad/validacion_no_parametrica_e2.csv')
print('Validación Puerta Estadística 3 (Sin supuesto normal/homocedástico):')
display(val_np)""")

    add_code("""# Matriz Completa 2^4 vs Fraccionada 2^(4-1) (Resolución IV, I = ABCD)
df_24 = pd.read_csv('../calidad/matriz_2_4_fraccionado_e2.csv')
print('Corridas totales en 2^4:', len(df_24), '| Corridas en 2^(4-1):', df_24['En_Fraccion_2_4_1'].sum())
df_24[df_24['En_Fraccion_2_4_1']]""")

    for ruta in ["laboratorio/experimento_e2.ipynb", "docs/E2/experimento.ipynb"]:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        txt_nb = json.dumps(nb, indent=2, ensure_ascii=False)
        if ruta.startswith("docs/"):
            txt_nb = txt_nb.replace("../data/", "../../data/").replace("../calidad/", "../../calidad/")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(txt_nb)
        print(f"[OK] Notebook generado: {ruta}")


if __name__ == "__main__":
    generar_notebook_experimento()
