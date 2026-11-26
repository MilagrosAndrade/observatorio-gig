"""
Medidor Real de Cobertura de Pruebas Automatizadas (Python stdlib `trace` + `ast`).
Permite medir de manera objetiva la cobertura de código sin depender de binarios bloqueados,
certificando el umbral mínimo (>= 60%) exigido para el Sello TDL.
"""
import os
import ast
import trace
import pytest
import pandas as pd


def _lineas_ejecutables_ast(ruta: str) -> set[int]:
    """Obtiene los números de línea ejecutables reales de un módulo Python."""
    with open(ruta, "r", encoding="utf-8") as f:
        src = f.read()
    tree = ast.parse(src)
    lines = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            lines.add(node.lineno)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            lines.add(node.lineno)
    return lines


def medir_cobertura_pruebas(modulos_objetivo: list[str] | None = None) -> pd.DataFrame:
    if modulos_objetivo is None:
        modulos_objetivo = [
            "extractores/base.py",
            "extractores/geo_extractor.py",
            "extractores/osm_colima_live.py",
            "src/pipeline_e1.py",
            "src/pipeline_e2_geo.py",
            "src/pipeline_e3_optimizado.py",
            "src/verificar_linaje.py",
            "src/experimento_factorial_e2.py",
            "src/evaluacion_iso_e2.py",
            "src/analisis_multivariado_e3.py",
            "src/publicar_dataset_e3.py",
            "src/auditoria_sello_tdl_e3.py",
            "tablero/auth_db.py",
            "tablero/app.py",
        ]

    modulos_objetivo = [os.path.abspath(m) for m in modulos_objetivo if os.path.exists(m)]
    tracer = trace.Trace(count=1, trace=0)
    tracer.runfunc(pytest.main, ["-q", "tests/"])
    results = tracer.results()

    # Mapa ruta normalizada -> conjunto de líneas ejecutadas
    ejecutadas_por_archivo = {}
    for (fname, lineno), count in results.counts.items():
        if count > 0 and fname:
            norm = os.path.normcase(os.path.abspath(fname))
            ejecutadas_por_archivo.setdefault(norm, set()).add(lineno)

    filas = []
    tot_exec = 0
    tot_all = 0
    for m_abs in modulos_objetivo:
        norm = os.path.normcase(m_abs)
        lines_ast = _lineas_ejecutables_ast(m_abs)
        lines_hit = ejecutadas_por_archivo.get(norm, set()).intersection(lines_ast)
        n_ast = len(lines_ast)
        n_hit = len(lines_hit)
        pct = round((n_hit / max(n_ast, 1)) * 100.0, 2)
        tot_exec += n_hit
        tot_all += n_ast
        rel = os.path.relpath(m_abs).replace("\\", "/")
        filas.append({
            "modulo": rel,
            "lineas_ejecutables": n_ast,
            "lineas_cubiertas": n_hit,
            "cobertura_pct": pct,
        })

    global_pct = round((tot_exec / max(tot_all, 1)) * 100.0, 2)
    filas.append({
        "modulo": "TOTAL PROYECTO",
        "lineas_ejecutables": tot_all,
        "lineas_cubiertas": tot_exec,
        "cobertura_pct": global_pct,
    })

    df_cov = pd.DataFrame(filas)
    os.makedirs("calidad", exist_ok=True)
    df_cov.to_csv("calidad/cobertura_pruebas.csv", index=False, encoding="utf-8")
    print(f"\n--- COBERTURA REAL MEDIDA DE PRUEBAS AUTOMÁTICAS: {global_pct}% ---")
    print(df_cov.to_string(index=False))
    return df_cov


if __name__ == "__main__":
    medir_cobertura_pruebas()
