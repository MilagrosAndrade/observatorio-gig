"""
Ejecutor Reproducible de Notebooks Jupyter (.ipynb) en Python Puro (sin dependencia jupyter/nbclient).
Ejecuta cada celda de código en su directorio nativo con matplotlib en modo Agg, capturando
stdout, resultados de la última expresión y gráficas PNG incrustadas en el estándar nbformat v4.
"""
import os
import io
import ast
import sys
import json
import glob
import base64
import traceback
from contextlib import redirect_stdout, redirect_stderr

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _capturar_figuras() -> list[dict]:
    """Convierte todas las figuras abiertas de matplotlib a salidas display_data PNG."""
    salidas = []
    for num in list(plt.get_fignums()):
        fig = plt.figure(num)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        salidas.append({
            "output_type": "display_data",
            "metadata": {},
            "data": {
                "image/png": b64,
                "text/plain": [f"<Figure {num} rendered>"],
            },
        })
    plt.close("all")
    return salidas


def ejecutar_notebook(ruta_nb: str) -> tuple[int, int]:
    """Ejecuta un archivo .ipynb en memoria y persiste sus salidas reales en JSON."""
    ruta_abs = os.path.abspath(ruta_nb)
    nb_dir = os.path.dirname(ruta_abs)
    with open(ruta_abs, "r", encoding="utf-8") as f:
        nb = json.load(f)

    # Asegurar que el directorio raíz del proyecto sea importable desde notebooks en subcarpetas
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    captured_show_outputs: list[dict] = []

    def _display(*objs):
        for obj in objs:
            data = {"text/plain": repr(obj).splitlines(keepends=True)}
            if hasattr(obj, "to_html"):
                try:
                    data["text/html"] = obj.to_html().splitlines(keepends=True)
                except Exception:
                    pass
            captured_show_outputs.append({
                "output_type": "display_data",
                "metadata": {},
                "data": data,
            })

    ns = {"__name__": "__main__", "display": _display}
    exec_count = 0
    total_outputs = 0
    cwd_orig = os.getcwd()
    old_show = plt.show

    try:
        os.chdir(nb_dir)
        if repo_root not in sys.path:
            sys.path.insert(0, repo_root)

        def _hook_show(*args, **kwargs):
            captured_show_outputs.extend(_capturar_figuras())

        plt.show = _hook_show

        for cell in nb.get("cells", []):
            if cell.get("cell_type") != "code":
                continue
            code = "\n".join(
                l for l in "".join(cell.get("source", [])).splitlines()
                if not l.lstrip().startswith("%")
            )
            exec_count += 1
            cell["execution_count"] = exec_count
            captured_show_outputs.clear()
            buf_out = io.StringIO()
            outputs = []

            if code.strip():
                try:
                    tree = ast.parse(code, mode="exec")
                    last_expr = None
                    if tree.body and isinstance(tree.body[-1], ast.Expr):
                        last_expr = ast.Expression(tree.body.pop().value)
                        ast.fix_missing_locations(last_expr)
                    ast.fix_missing_locations(tree)

                    with redirect_stdout(buf_out), redirect_stderr(buf_out):
                        if tree.body:
                            exec(compile(tree, filename=ruta_nb, mode="exec"), ns)
                        if last_expr is not None:
                            val = eval(compile(last_expr, filename=ruta_nb, mode="eval"), ns)
                            if val is not None:
                                er_data = {"text/plain": repr(val).splitlines(keepends=True)}
                                if hasattr(val, "to_html"):
                                    try:
                                        er_data["text/html"] = val.to_html().splitlines(keepends=True)
                                    except Exception:
                                        pass
                                outputs.append({
                                    "output_type": "execute_result",
                                    "execution_count": exec_count,
                                    "metadata": {},
                                    "data": er_data,
                                })
                except Exception:
                    buf_out.write(traceback.format_exc())
                    raise

            txt = buf_out.getvalue()
            if txt:
                outputs.insert(0, {
                    "output_type": "stream",
                    "name": "stdout",
                    "text": txt.splitlines(keepends=True),
                })

            # Capturar figuras generadas vía plt.show() o dejadas abiertas en la celda
            captured_show_outputs.extend(_capturar_figuras())
            outputs.extend(captured_show_outputs)
            cell["outputs"] = outputs
            total_outputs += len(outputs)
    finally:
        plt.show = old_show
        plt.close("all")
        os.chdir(cwd_orig)

    with open(ruta_abs, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)
        f.write("\n")

    return exec_count, total_outputs


def ejecutar_todos_notebooks() -> dict[str, tuple[int, int]]:
    objetivos = sorted(glob.glob("laboratorio/*.ipynb") + glob.glob("docs/**/*.ipynb", recursive=True))
    resumen = {}
    for p in objetivos:
        cells, outs = ejecutar_notebook(p)
        resumen[p] = (cells, outs)
        print(f"[OK] {p}: {cells} celdas ejecutadas, {outs} salidas incrustadas")
    return resumen


if __name__ == "__main__":
    ejecutar_todos_notebooks()
