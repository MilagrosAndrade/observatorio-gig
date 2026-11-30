"""
Generador Reproducible del Reporte de Inteligencia para el Cliente (Exactamente 2 Páginas)
en docs/E4/reporte_inteligencia.docx y docs/E4/reporte_inteligencia.pdf.

Traduce los hallazgos estadísticos U3–U5, el enrutamiento espacial OSM y la certificación
Sello TDL a lenguaje claro para repartidores, flotillas y comercios de Colima–Villa de Álvarez.
"""
import os
import json
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from src.generar_reporte_final_e4 import (
    _configurar_encabezado_y_pie,
    _h1,
    _h2,
    _body,
    _bullet,
    _tabla,
    _figura,
)


def construir_reporte_inteligencia() -> tuple[str, str]:
    """Genera el briefing ejecutivo de 2 páginas para el cliente en DOCX y PDF."""
    with open("calidad/sello_tdl_resumen.json", "r", encoding="utf-8") as f:
        sello = json.load(f)
    with open("calidad/estadistica_e1_detalle.json", "r", encoding="utf-8") as f:
        e1 = json.load(f)

    doc = Document()
    doc.core_properties.author = "Fer Benavidessss"
    doc.core_properties.title = "Reporte de Inteligencia Operativa para el Cliente — RutaOro Colima"
    _configurar_encabezado_y_pie(doc)

    # Ajustar ligeramente márgenes para cuadrar exactamente 2 páginas densas y legibles
    sec = doc.sections[0]
    sec.top_margin = Inches(0.80)
    sec.bottom_margin = Inches(0.62)
    sec.left_margin = Inches(0.68)
    sec.right_margin = Inches(0.68)

    p_tit = doc.add_paragraph()
    p_tit.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_tit.paragraph_format.space_before = Pt(2)
    p_tit.paragraph_format.space_after = Pt(2)
    rt = p_tit.add_run("Reporte de Inteligencia Operativa para el Cliente — RutaOro Colima")
    rt.font.name = "Arial"
    rt.font.size = Pt(14.5)
    rt.bold = True
    rt.font.color.rgb = RGBColor(15, 23, 42)

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(6)
    rs = p_sub.add_run(
        "Dirigido a: Conductores y repartidores (Uber, DiDi, Mercado Libre Extra) y flotillas en Colima–Villa de Álvarez   |   "
        "Trusted Data Lab (IT Colima · TecNM)   |   Certificado Sello TDL 6/6"
    )
    rs.font.name = "Arial"
    rs.font.size = Pt(9)
    rs.italic = True
    rs.font.color.rgb = RGBColor(71, 85, 105)

    _h1(doc, "1. El Problema que Cuesta Dinero Todos los Días")
    _body(
        doc,
        "Salir a repartir por intuición en horas valle o dar vueltas buscando pedidos ('kilómetros vacíos') erosiona la "
        "ganancia real: tras comisiones (20%–26%), gasolina ($24.50 MXN/L) y desgaste mecánico ($0.45–$1.15/km), una mala "
        "jornada deja menos de $80 MXN/h. RutaOro Colima integró 390 viajes auditados, 516 comercios reales de "
        "OpenStreetMap y 504+ horas de clima Open-Meteo para responder cuándo, dónde y cómo operar con 95% de certeza."
    )

    _h1(doc, "2. Tres Hallazgos Demostrados (con Incertidumbre Real)")
    _h2(doc, "Hallazgo 1 · El horario pesa mucho más que cambiar de aplicación")
    _bullet(
        doc,
        "Evidencia estadística y margen de incertidumbre: ",
        f"El turno horario define la utilidad neta libre (ANOVA robusto HC3 y Kruskal-Wallis p = 4.01e-04), sin brecha "
        f"significativa entre apps (p = 0.128). Nuestro modelo ganador Holt-Winters (Ljung-Box p = {e1['ljung_box']['p_valor_lag20']}) "
        f"proyecta el pico máximo a las 20:00 h en $241.89 MXN/h, con un intervalo realista del 95% entre $143.81 y "
        f"$339.97 MXN según clima y demanda puntual."
    )

    _h2(doc, "Hallazgo 2 · Dos zonas lideran Colima y la lluvia dispara la tarifa")
    _bullet(
        doc,
        "Corredores de mayor demanda y catalizador climático: ",
        "Colima Centro ($144.83/viaje neto), Av. Tecnológico ($133.21) y Tercer Anillo / Zentralia ($127.11) concentran "
        "pedidos encadenados con esperas menores (~9.6 min). La tarifa dinámica explica gran parte del ingreso (r = 0.610) "
        "y la lluvia moderada eleva el multiplicador +26% (hasta +52% en tormenta), aunque reduce la velocidad vial ~12%–24%."
    )

    _h2(doc, "Hallazgo 3 · Esperar en Punto Fijo Hub + orden fiscal SAT ahorra más de $800/mes")
    _bullet(
        doc,
        "Eficiencia operativa en calle y retenciones SAT: ",
        "Patrullar sin rumbo incrementa ~32% el kilometraje ocioso. Estacionarse a menos de 500 m de un clúster comercial "
        "(radar UTM-13N) y regularizar el RFC (retención 10.1% frente al 36.0% punitivo sin RFC) eleva la utilidad operativa "
        "hasta $253.46 MXN/h netas ($358.36/h en pico sábado 13:00 h)."
    )

    _figura(
        doc,
        "docs/E1/graficas_pronostico_e1.png",
        "Figura 1. Serie horaria verificada en Colima–Villa de Álvarez, ajuste Holt-Winters y validación de ruido blanco.",
        ancho=4.75,
    )

    _h1(doc, "3. Plan Semanal Recomendado y Garantía de Confianza")
    _tabla(
        doc,
        "Tabla 1. Plan de acción optimizado para alcanzar meta de $3,500+ MXN con mínimo desgaste.",
        ["Acción Práctica", "Ventana / Ubicación Óptima", "Impacto Cuantificado"],
        [
            ["1. Turno Partido Oro", "Vie–Dom · 13:00–15:00 y 19:00–23:00 h", "$3,668.08 MXN proyectados en 11 h ($94.47 gas)"],
            ["2. Posición Punto Fijo", "Colima Centro o Zentralia (<500 m hub)", "-32% km vacíos y menor tiempo muerto (9.6 min)"],
            ["3. Control SAT & Bitácora", "Régimen Con RFC + registro SQLite diario", "Ahorro fiscal >25% y seguimiento real vs. meta"],
        ],
        [1.75, 2.55, 2.84],
    )

    _body(
        doc,
        f"Por qué confiar en estas cifras: RutaOro separa anomalías sin borrar datos silenciosamente (60 filas aisladas en "
        f"Pandera, {sello['completitud_oro_pct']}% completitud en 390 registros Oro), garantiza {sello['disponibilidad_14d_pct']}% "
        f"de disponibilidad medida en 14 días, trazabilidad SHA-256 verificable en tablero web, {sello['cobertura_tests_pct']}% "
        f"de cobertura en pruebas automatizadas y certificación Sello Trusted Data Lab (6/6 criterios aprobados).",
        bold_prefix="Respaldo de Calidad SQuaRE (ISO 25010 98.8/100 · ISO 25012 99.8/100): ",
    )

    os.makedirs("docs/E4", exist_ok=True)
    ruta_docx = os.path.abspath("docs/E4/reporte_inteligencia.docx")
    ruta_pdf = os.path.abspath("docs/E4/reporte_inteligencia.pdf")
    doc.save(ruta_docx)

    from docx2pdf import convert
    convert(ruta_docx, ruta_pdf)
    print(f"[OK] Reporte Inteligencia Cliente (2 páginas) generado en {ruta_pdf}")
    return ruta_docx, ruta_pdf


if __name__ == "__main__":
    construir_reporte_inteligencia()
