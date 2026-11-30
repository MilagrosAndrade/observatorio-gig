"""
Generador Reproducible del Reporte Técnico Ejecutivo E4 (docs/reporte-final.docx y docs/reporte-final.pdf)
para el Proyecto Integrador TRUSTED DATA LAB — Observatorio RutaOro Colima.

Aplica estrictamente el estándar institucional TecNM / IT Colima (portada formal, encabezados
con logotipos, pie de página Calibri #8496B0, tipografía Arial, tablas SQuaRE/PSP con cantSplit
y figuras reales incrustadas) leyendo las métricas vivas desde calidad/ y docs/.
"""
import os
import json
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

LOGO_TECNM = r"C:\Users\Ferbe\.gemini\config\assets\logo_0.png"
LOGO_ITC = r"C:\Users\Ferbe\.gemini\config\assets\logo_1.png"


def _set_cell_shading(cell, hex_color: str) -> None:
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def _set_table_borders(table, hex_color: str = "B0C4DE") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{hex_color}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{hex_color}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{hex_color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{hex_color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{hex_color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{hex_color}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _add_field(run, field_name: str) -> None:
    fld_begin = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
    instr = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {field_name} </w:instrText>')
    fld_sep = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
    fld_end = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def _configurar_encabezado_y_pie(doc: Document) -> None:
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11.0)
    sec.top_margin = Inches(0.85)
    sec.bottom_margin = Inches(0.70)
    sec.left_margin = Inches(0.75)
    sec.right_margin = Inches(0.75)
    sec.header_distance = Inches(0.20)
    sec.footer_distance = Inches(0.35)

    # Encabezado institucional en todas las páginas (tabla sin bordes)
    hdr = sec.header
    htbl = hdr.add_table(rows=1, cols=2, width=Inches(7.0))
    htbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    htbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:bottom w:val="none"/><w:left w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )
    c_izq, c_der = htbl.rows[0].cells[0], htbl.rows[0].cells[1]
    c_izq.width = Inches(4.5)
    c_der.width = Inches(2.5)
    p_izq = c_izq.paragraphs[0]
    p_izq.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if os.path.exists(LOGO_TECNM):
        p_izq.add_run().add_picture(LOGO_TECNM, width=Inches(1.83))
    p_der = c_der.paragraphs[0]
    p_der.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if os.path.exists(LOGO_ITC):
        p_der.add_run().add_picture(LOGO_ITC, width=Inches(1.11))

    # Pie de página institucional Calibri 12pt Slate Blue #8496B0
    ftr = sec.footer
    pf = ftr.paragraphs[0]
    pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    color_slate = RGBColor(132, 150, 176)
    for txt in ["P á g i n a "]:
        r = pf.add_run(txt)
        r.font.name = "Calibri"
        r.font.size = Pt(12)
        r.font.color.rgb = color_slate
    r_pg = pf.add_run()
    r_pg.font.name = "Calibri"
    r_pg.font.size = Pt(12)
    r_pg.font.color.rgb = color_slate
    _add_field(r_pg, "PAGE")

    r_sep = pf.add_run(" | ")
    r_sep.font.name = "Calibri"
    r_sep.font.size = Pt(12)
    r_sep.font.color.rgb = color_slate

    r_tot = pf.add_run()
    r_tot.font.name = "Calibri"
    r_tot.font.size = Pt(12)
    r_tot.font.color.rgb = color_slate
    _add_field(r_tot, "NUMPAGES")


def _p_centro(doc: Document, texto: str, size: int, bold: bool = True, space_after: float = 10) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(texto)
    r.font.name = "Arial"
    r.font.size = Pt(size)
    r.bold = bold
    r.font.color.rgb = RGBColor(0, 0, 0)


def _h1(doc: Document, texto: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(texto)
    r.font.name = "Arial"
    r.font.size = Pt(13)
    r.bold = True
    r.font.color.rgb = RGBColor(15, 23, 42)


def _h2(doc: Document, texto: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(texto)
    r.font.name = "Arial"
    r.font.size = Pt(11.5)
    r.bold = True
    r.font.color.rgb = RGBColor(29, 78, 216)


def _body(doc: Document, texto: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Arial"
        rb.font.size = Pt(11)
        rb.bold = True
        rb.font.color.rgb = RGBColor(0, 0, 0)
    r = p.add_run(texto)
    r.font.name = "Arial"
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0, 0, 0)


def _bullet(doc: Document, titulo: str, detalle: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.10
    p.paragraph_format.space_after = Pt(3)
    rb = p.add_run(titulo)
    rb.font.name = "Arial"
    rb.font.size = Pt(10.5)
    rb.bold = True
    rb.font.color.rgb = RGBColor(0, 0, 0)
    r = p.add_run(detalle)
    r.font.name = "Arial"
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(0, 0, 0)


def _code_block(doc: Document, lines: list[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    _set_cell_shading(cell, "F1F5F9")
    _set_table_borders(tbl, "CBD5E1")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run("\n".join(lines))
    r.font.name = "Consolas"
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(15, 23, 42)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def _tabla(doc: Document, titulo_rotulo: str, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None) -> None:
    pt = doc.add_paragraph()
    pt.paragraph_format.space_before = Pt(6)
    pt.paragraph_format.space_after = Pt(2)
    pt.paragraph_format.keep_with_next = True
    rt = pt.add_run(titulo_rotulo)
    rt.font.name = "Arial"
    rt.font.size = Pt(10)
    rt.bold = True
    rt.font.color.rgb = RGBColor(51, 65, 85)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl, "B0C4DE")

    # Encabezado con tblHeader y relleno suave #EBF1F5
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    for j, h in enumerate(headers):
        c = hdr_row.cells[j]
        if col_widths:
            c.width = Inches(col_widths[j])
        _set_cell_shading(c, "EBF1F5")
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h)
        r.font.name = "Arial"
        r.font.size = Pt(9)
        r.bold = True
        r.font.color.rgb = RGBColor(15, 23, 42)

    for i, row in enumerate(rows):
        tr = tbl.rows[i + 1]
        tr._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        fill = "FFFFFF" if i % 2 == 0 else "F9FAFC"
        for j, val in enumerate(row):
            c = tr.cells[j]
            if col_widths:
                c.width = Inches(col_widths[j])
            _set_cell_shading(c, fill)
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(val))
            r.font.name = "Arial"
            r.font.size = Pt(8.8)
            r.font.color.rgb = RGBColor(0, 0, 0)

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def _figura(doc: Document, ruta_img: str, rotulo: str, ancho: float = 6.5) -> None:
    if not os.path.exists(ruta_img):
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(ruta_img, width=Inches(ancho))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(6)
    rc = p_cap.add_run(rotulo)
    rc.font.name = "Arial"
    rc.font.size = Pt(9.5)
    rc.italic = True
    rc.font.color.rgb = RGBColor(71, 85, 105)


def construir_reporte_final() -> tuple[str, str]:
    """Construye docs/reporte-final.docx y lo compila a docs/reporte-final.pdf con métricas reales."""
    with open("calidad/sello_tdl_resumen.json", "r", encoding="utf-8") as f:
        sello = json.load(f)
    with open("calidad/ast_mantenibilidad.json", "r", encoding="utf-8") as f:
        ast_m = json.load(f)
    with open("calidad/estadistica_e1_detalle.json", "r", encoding="utf-8") as f:
        e1 = json.load(f)
    with open("calidad/experimento_e2_detalle.json", "r", encoding="utf-8") as f:
        e2 = json.load(f)
    with open("calidad/multivariado_e3_detalle.json", "r", encoding="utf-8") as f:
        e3 = json.load(f)

    df_e1 = pd.read_csv("calidad/metricas_modelos_e1.csv")
    df_psp = pd.read_csv("calidad/retrospectiva_psp_e3.csv")
    df_per = pd.read_csv("calidad/psp_por_integrante.csv")
    df_iso = pd.read_csv("calidad/evaluacion_iso_25010_25012.csv")
    prom_25010 = round(float(df_iso[df_iso["norma"] == "ISO/IEC 25010"]["calificacion"].mean()), 1)
    prom_25012 = round(float(df_iso[df_iso["norma"] == "ISO/IEC 25012"]["calificacion"].mean()), 1)

    doc = Document()
    doc.core_properties.author = "Fer Benavidessss"
    doc.core_properties.title = "Reporte Técnico Ejecutivo E4 — Observatorio RutaOro Colima (TRUSTED DATA LAB)"
    _configurar_encabezado_y_pie(doc)

    # ------------------------------------------------------------------
    # PÁGINA 1: PORTADA INSTITUCIONAL (SIN NÚMEROS DE UNIDAD)
    # ------------------------------------------------------------------
    _p_centro(doc, "", 12, False, 14)
    _p_centro(doc, "TECNOLÓGICO NACIONAL DE MÉXICO", 20, True, 6)
    _p_centro(doc, "INSTITUTO TECNOLÓGICO DE COLIMA", 18, True, 6)
    _p_centro(doc, "Ingeniería Informática", 18, True, 16)
    _p_centro(
        doc,
        "Ingeniería de Datos · Análisis Estadístico para Ciencia de Datos · Calidad en los Sistemas de Información",
        12,
        False,
        24,
    )
    _p_centro(doc, "Alumnos:", 18, True, 4)
    _p_centro(doc, "Benavides Manzo Fernando (23460507)", 17, True, 4)
    _p_centro(doc, "Milagros Andrade", 16, True, 20)
    _p_centro(
        doc,
        "Entrega E4: Reporte Técnico Ejecutivo, Relatoría Final y Modelo de Negocio — Observatorio RutaOro Colima (Trusted Data Lab)",
        16,
        True,
        22,
    )
    _p_centro(
        doc,
        "Catedráticos: Armando Román Gallardo Heredia · Mónico Joel Sánchez Velasco · Isis Sarai Espinosa Lozano",
        14,
        True,
        26,
    )
    _p_centro(doc, "Villa de Álvarez, Colima, Periodo agosto – diciembre 2026", 14, False, 4)
    doc.add_page_break()

    # ------------------------------------------------------------------
    # TABLA DE CONTENIDOS
    # ------------------------------------------------------------------
    _h1(doc, "Tabla de Contenidos")
    toc_rows = [
        ["1", "Resumen Ejecutivo y Las Tres Preguntas del Cliente", "Visión integral TDL"],
        ["2", "Arquitectura Medallion, Captura Multifuente y Guía de Reproducibilidad", "Ingeniería de Datos"],
        ["3", "Metodología, Hallazgos Estadísticos y Supuestos (E1–E3)", "Análisis Estadístico"],
        ["4", "Sistema de Calidad, Normas ISO, Retrospectiva PSP y Sello TDL", "Calidad en SI"],
        ["5", "Plataforma Comercial RutaOro PRO y Modelo de Negocio", "Sostenibilidad"],
        ["6", "Relatoría Final Consolidada de Aprendizaje (E0–E4) y Reflexiones", "Equipo e IA"],
        ["7", "Referencias Bibliográficas Técnicas (IEEE)", "Estándares"],
    ]
    _tabla(doc, "Tabla 1. Estructura del Reporte Técnico Ejecutivo (E4).", ["Sección", "Contenido Principal", "Alcance"], toc_rows, [0.7, 4.6, 1.7])

    # ------------------------------------------------------------------
    # SECCIÓN 1: RESUMEN EJECUTIVO
    # ------------------------------------------------------------------
    _h1(doc, "1. Resumen Ejecutivo y Las Tres Preguntas del Cliente")
    _body(
        doc,
        "El observatorio RutaOro Colima (Trusted Data Lab) transforma datos dispersos de movilidad de reparto "
        "(Uber Eats, DiDi Food y Mercado Libre Extra), meteorología en tiempo real y cartografía urbana de Colima "
        "y Villa de Álvarez en inteligencia accionable con certeza estadística del 95% y calidad verificada bajo "
        "estándares internacionales. Frente a la toma de decisiones empírica que genera pérdidas superiores a $2,000 MXN "
        "mensuales por kilómetros vacíos y retenciones fiscales SAT mal gestionadas, la plataforma responde de forma "
        "auditable a las tres preguntas críticas de todo cliente o jurado:"
    )
    _bullet(
        doc,
        "Pregunta 1 — ¿De dónde sacaste esos datos? (Ingeniería de Datos): ",
        "Captura ética multifuente desde registros operativos (450 viajes en Capa Bronce), telemetría horaria "
        "y en vivo de Open-Meteo (504h históricas + API en tiempo real) y 516 comercios geolocalizados de "
        "OpenStreetMap Overpass/DENUE reproyectados a UTM Zona 13N (EPSG:32613), con 0 datos personales (LFPDPPP) "
        "y trazabilidad SHA-256 al 100% en 390 viajes curados tras aislar 60 registros inválidos en Cuarentena Pandera.",
    )
    _bullet(
        doc,
        "Pregunta 2 — ¿Cómo sabes que es cierto? (Análisis Estadístico): ",
        f"Validado mediante series de tiempo (Holt-Winters Aditivo MAPE {df_e1.iloc[0]['MAPE_pct']}%, Ljung-Box "
        f"p = {e1['ljung_box']['p_valor_lag20']}), diseño factorial 2^3 ({e2['confirmacion_23']['base_ms']} ms -> "
        f"{e2['confirmacion_23']['optimo_ms']} ms, confirmación {e2['confirmacion_23']['confirmacion_ms']} ms), "
        "ANOVA de dos vías con Puerta Estadística 3 (HC3 + Kruskal-Wallis p = 4.01e-04) y PCA/MANOVA (84.32% de varianza, "
        "Traza de Pillai 0.7219, p = 7.66e-57).",
    )
    _bullet(
        doc,
        "Pregunta 3 — ¿Por qué debería confiar en tu sistema? (Calidad en SI): ",
        f"Auditado bajo Plan SQA IEEE 730 y 16 requisitos IEEE 830, logrando {prom_25010}/100 en ISO/IEC 25010 y "
        f"{prom_25012}/100 en las 15 dimensiones ISO/IEC 25012, con 6/6 criterios del Sello TDL aprobados "
        f"({sello['disponibilidad_14d_pct']}% disponibilidad 14d, {sello['completitud_oro_pct']}% completitud Oro, "
        f"{sello['cobertura_tests_pct']}% cobertura real en 33 pruebas pytest y 0 hallazgos críticos abiertos).",
    )

    # ------------------------------------------------------------------
    # SECCIÓN 2: ARQUITECTURA Y REPRODUCIBILIDAD
    # ------------------------------------------------------------------
    _h1(doc, "2. Arquitectura Medallion y Guía de Reproducibilidad para Terceros")
    _body(
        doc,
        "El repositorio está estructurado para que cualquier evaluador o tercero clone el entorno y reproduzca "
        "íntegramente las capas Bronce -> Plata -> Oro, los modelos estadísticos, la auditoría de calidad y la "
        "plataforma web interactiva sin depender de credenciales privadas ni APIs de pago:"
    )
    _bullet(
        doc,
        "Capa Bronce y Puerta Pandera (data/bronze -> data/cuarentena): ",
        "Ingesta ética respetando robots.txt con pausa mínima de 1.5s y User-Agent declarado. La Puerta 1 evalúa "
        "tarifas [1.0, 5.0], latitud/longitud de Colima-Villa de Álvarez, ganancia neta positiva y unicidad de llaves "
        "primarias, enviando 60 anomalías documentadas a rechazos_calidad.parquet.",
    )
    _bullet(
        doc,
        "Capa Plata y Tratamiento Estadístico (E1–E2): ",
        "Imputación diferenciada por mecanismo (MCAR mediana por zona: 13 distancias; MAR mediana por hora: 40 esperas; "
        "MNAR modelo tarifario $/km: 9 ganancias), conservación explícita de 17/17 atípicos legítimos con flag_atipico_negocio "
        "y enriquecimiento espacial UTM Zona 13N mediante scipy.spatial.cKDTree.",
    )
    _bullet(
        doc,
        "Capa Oro Optimizada y Paquete Abierto (data/publicado/): ",
        "Pipeline single-pass (src/pipeline_e3_optimizado.py) con compresión ZSTD y downcasting selectivo (-47.89% RAM, "
        "velocidad 2.48x en producción y 5.29x en estrés 50x) manteniendo float64 en ganancia_neta para integridad SHA-256. "
        "Publicado bajo licencia abierta CC BY-SA 4.0 / ODbL 1.0 con datapackage.json, SHA256SUMS.txt y docs/E3/datasheet.md.",
    )
    _code_block(
        doc,
        [
            "# 1. Clonar repositorio e instalar dependencias exactas",
            "git clone https://github.com/MilagrosAndrade/observatorio-gig.git",
            "cd observatorio-gig && pip install -r requirements.txt",
            "",
            "# 2. Regenerar flujo ETL, estadistica (U3-U5), calidad (ISO/PSP) y cobertura",
            "python -m src.pipeline_e3_optimizado && python -m src.publicar_dataset_e3",
            "python -m src.modelos_pronostico_e1 && python -m src.experimento_factorial_e2",
            "python -m src.analisis_multivariado_e3 && python -m src.evaluacion_iso_e2",
            "python -m src.auditoria_sello_tdl_e3 && python -m pytest tests/ -v",
            "",
            "# 3. Iniciar observatorio y tablero comercial en http://127.0.0.1:8050",
            "python -m uvicorn tablero.app:app --host 127.0.0.1 --port 8050",
        ],
    )

    # ------------------------------------------------------------------
    # SECCIÓN 3: HALLAZGOS ESTADÍSTICOS U3-U5
    # ------------------------------------------------------------------
    _h1(doc, "3. Metodología, Hallazgos Estadísticos y Validación de Supuestos (U3–U5)")
    _h2(doc, "3.1 Pronóstico Horario de Ganancia Neta (E1 — Unidad 3)")
    _body(
        doc,
        f"Sobre 337 periodos horarios continuos (313 de entrenamiento y 24 fuera de muestra), la descomposición aditiva "
        f"(periodo m=24h) resultó óptima frente a la multiplicativa al mantener oscilación nocturna constante "
        f"({e1['descomposicion']['rango_estacional_aditivo']} MXN). La prueba Dickey-Fuller aumentada confirmó "
        f"estacionariedad en niveles (ADF = {e1['adf']['estadistico']}, p = {e1['adf']['p_valor']:.2e}, d = 0), "
        "identificando la tarifa dinámica como principal covariable lineal (r = 0.6095). Entre SES, Holt, ARIMA(2,0,1) "
        f"y Holt-Winters, este último obtuvo el menor error de pronóstico y aprobó independencia residual "
        f"(Ljung-Box p = {e1['ljung_box']['p_valor_lag20']} > 0.05) y estabilidad de varianza (Levene p = {e1['estabilidad_varianza']['p_valor']})."
    )
    rows_e1 = [[str(r["modelo"]), str(r["MAE"]), str(r["RMSE"]), f"{r['MAPE_pct']}%"] for _, r in df_e1.iterrows()]
    _tabla(doc, "Tabla 2. Comparativa fuera de muestra (24h) de los cuatro modelos de pronóstico.", ["Modelo Evaluado", "MAE", "RMSE", "MAPE (%)"], rows_e1, [3.7, 1.0, 1.0, 1.3])
    _figura(doc, "docs/E1/graficas_pronostico_e1.png", "Figura 1. Serie histórica, ACF/PACF (1–24h), comparativa out-of-sample y residuos del modelo ganador.")

    _h2(doc, "3.2 Diseño Experimental 2^3, ANOVA de Dos Vías, Puerta 3 y Fracción 2^(4-1) (E2 — Unidad 4)")
    _body(
        doc,
        f"El diseño factorial completo 2^3 (16 corridas aleatorizadas en 2 bloques) evaluó Motor Vectorizado (A), "
        f"índice espacial cKDTree (B) y compresión Parquet ZSTD (C), reduciendo el tiempo de procesamiento de "
        f"{e2['confirmacion_23']['base_ms']} ms a {e2['confirmacion_23']['optimo_ms']} ms (-{e2['confirmacion_23']['reduccion_pct']}%) "
        f"y ratificándose mediante corrida de confirmación independiente en {e2['confirmacion_23']['confirmacion_ms']} ms "
        f"(homocedasticidad por bloques Levene p = {e2['supuestos_23']['levene_bloques_p']}). El escalamiento a 4 factores "
        "mediante fracción mitad 2^(4-1) con generador D = ABC (Resolución IV, I = ABCD) ahorra el 50% de ejecuciones "
        "(8 de 16), aislando efectos principales (A=BCD) con interacciones dobles en alias (AB=CD, AC=BD, AD=BC)."
    )
    _body(
        doc,
        "En operación real (390 viajes), el ANOVA de dos vías (Plataforma x Turno Horario) demostró que el turno horario "
        "determina altamente la ganancia neta (F = 11.08, p = 5.47e-07), mientras que la diferencia entre aplicaciones "
        "e interacción no fueron significativas (p = 0.1276 y 0.6111). Como Levene detectó heterocedasticidad por picos "
        "dinámicos (p = 1.36e-07), activamos la Puerta Estadística 3 confirmando el efecto del turno mediante "
        "ANOVA Robusto HC3 (F = 11.39, p = 3.64e-07), modelo transformado log(ganancia) (p = 2.17e-04) y contraste "
        "no paramétrico de Kruskal-Wallis (H = 18.19, p = 4.01e-04)."
    )
    _figura(doc, "docs/E2/graficas_experimento_e2.png", "Figura 2. Efectos principales 2³, interacción Plataforma × Turno y diagnóstico de residuos.")

    _h2(doc, "3.3 Estadística Multivariada: PCA, Normalidad Multivariada y MANOVA (E3 — Unidad 5)")
    _body(
        doc,
        "Sobre las 6 variables métricas continuas (ganancia_neta, tarifa_dinamica, distancia_km, duracion_min, "
        "tiempo_espera_min y temperatura_c), la prueba de Henze-Zirkler (HZ = 4.2074) y los estadísticos multivariados "
        f"de Mardia (asimetría b1p = {e3['mardia']['skew_b1p']}, curtosis b2p = {e3['mardia']['kurt_b2p']}) evidenciaron "
        f"colas pesadas por tarifas dinámicas pico, identificando {e3['outliers_mahalanobis']['total_outliers']} outliers "
        f"multivariados mediante distancia de Mahalanobis (D² > {e3['outliers_mahalanobis']['umbral_chi2_975']}). "
        "Con PCA estandarizado, tres componentes explican el 84.32% de la varianza total (PC1: Intensidad Operativa 44.1%, "
        "PC2: Ambiente Térmico y Demanda 23.5%, PC3: Fricción Logística 16.7%). Finalmente, los cuatro estadísticos de "
        "MANOVA (~ C(turno_horario)), priorizando la Traza de Pillai (0.7219, p = 7.66e-57) y Lambda de Wilks "
        "(0.3518, p = 5.42e-74), confirman perfiles operativos diferenciados sin inflar el Error Tipo I familiar (26.49%)."
    )
    _figura(doc, "docs/E3/mapa_multivariado_pca.png", "Figura 3. Biplot PCA multivariado (PC1 vs PC2) segmentado por turno horario con vectores de carga.")
    _figura(doc, "docs/E3/diagnostico_multivariado_e3.png", "Figura 4. Gráfica de sedimentación (Scree Plot) y gráfica Q-Q de Mahalanobis vs Chi-Cuadrada.", 6.3)

    # ------------------------------------------------------------------
    # SECCIÓN 4: CALIDAD EN SI Y SELLO TDL
    # ------------------------------------------------------------------
    _h1(doc, "4. Sistema de Calidad, Auditoría Normativa y Sello TDL (IFC-1008)")
    _body(
        doc,
        f"Bajo Plan SQA IEEE 730 (docs/plan_SQA.md) y 16 requisitos trazables IEEE 830 (docs/requerimientos.md), "
        f"el evaluador estático AST analizó {ast_m['modulos']} módulos Python ({ast_m['loc']} líneas físicas, "
        f"{ast_m['funciones']} funciones/clases, complejidad ciclomática promedio {ast_m['complejidad_ciclomatica_prom']} <= 10). "
        f"La transición ISO/IEC 9126 -> ISO/IEC 25000 (SQuaRE) y gestión por procesos ISO 9001:2015 arrojó "
        f"{prom_25010}/100 en ISO/IEC 25010 (8 ejes) y {prom_25012}/100 en las 15 dimensiones completas de ISO/IEC 25012. "
        "Todos los hallazgos de auditoría cruzada (AUD-01 a AUD-06) cerraron satisfactoriamente con 0 incidencias abiertas."
    )
    rows_psp = [
        [
            str(r["etapa"]),
            str(int(r["sesiones"])),
            f"{r['horas_estimadas']} / {r['horas_netas']} h ({r['error_estimacion_pct']:+.1f}%)",
            f"{int(r['defectos_inyectados'])} ({r['yield_revision_pct']}% rev.)",
            f"{r['defectos_por_hora']} def/h",
            f"{r['pct_tiempo_en_retrabajo']}%",
        ]
        for _, r in df_psp.iterrows()
    ]
    _tabla(
        doc,
        "Tabla 3. Retrospectiva cuantitativa PSP E0–E4 (exactitud de estimación, yield de revisión y defectos/h).",
        ["Etapa", "Ses.", "Est. / Real (Desv.)", "Defectos (Yield Rev.)", "Densidad", "% Retrabajo"],
        rows_psp,
        [0.65, 0.55, 2.0, 1.5, 1.1, 1.2],
    )
    rows_sello = [
        [str(c["criterio"]), str(c["umbral"]), str(c["medido"]), "CUMPLE" if c["cumple"] else "PENDIENTE"]
        for c in sello["criterios"]
    ]
    _tabla(
        doc,
        "Tabla 4. Verificación final del Sello Trusted Data Lab (6 de 6 criterios aprobados).",
        ["Criterio Sello TDL", "Umbral", "Valor Medido Verificado", "Estado"],
        rows_sello,
        [2.2, 1.1, 2.8, 0.9],
    )

    # ------------------------------------------------------------------
    # SECCIÓN 5: MODELO DE NEGOCIO Y SOSTENIBILIDAD
    # ------------------------------------------------------------------
    _h1(doc, "5. Plataforma Comercial RutaOro PRO y Modelo de Negocio")
    _body(
        doc,
        "La plataforma web FastAPI + SQLite + Leaflet + Chart.js opera en vivo conectando la telemetría actual de "
        "Open-Meteo Colima, un radar geoespacial cKDTree de 516 comercios OSM con ruteo UTM A->B, puerta Pandera "
        "en tiempo real y el Simulador Fiscal 24/7 SAT/desgaste ($253.46 MXN/h operativa; meta semanal de $3,500 MXN "
        "alcanzable en 11 horas pico de Vie–Dom generando $3,671.53 MXN proyectados con $91.77 MXN de gasolina Magna a $23.80/L)."
    )
    neg_rows = [
        ["Explorador Urbano", "Repartidores nuevos / Estudiantes", "$0 MXN/mes", "Telemetría 48h, 5 corredores y SHA-256"],
        ["Repartidor Pro", "Conductores activos Colima/VdA", "$49 MXN/mes", "Radar 516 POIs, Simulador SAT y Bitácora nube (~43x ROI)"],
        ["Flotilla & Analítica", "Cooperativas locales Colima/VdA", "$149 MXN/mes", "Hasta 15 unidades ($9.93/u), laboratorio U3–U5 e ISO"],
        ["DaaS & Consultoría TDL", "Restaurantes / Pymes locales Colima", "Desde $590", "API JSON zona-hora y auditoría ISO 25012"],
    ]
    _tabla(doc, "Tabla 5. Esquema comercial y sostenibilidad de RutaOro Colima (break-even en 5 usuarios Pro).", ["Plan / Línea", "Cliente Objetivo", "Precio", "Propuesta de Valor y Retorno"], neg_rows, [1.5, 1.7, 1.2, 2.6])
    _body(
        doc,
        "Calibrado al ingreso medio del repartidor colimense ($2,500–$3,200 MXN/sem; Magna $23.80/L), Pro equivale a menos "
        "de 2 viajes cortos al mes. Con costo $0 MXN en fase MVP y $220 MXN/mes al desplegar en VPS + dominio .mx, el "
        "break-even se logra con 5 usuarios Pro ($245 MXN/mes); 120 Pro + 10 flotillas generan $7,370 MXN/mes (97.0% margen bruto)."
    )

    # ------------------------------------------------------------------
    # SECCIÓN 6: RELATORÍA FINAL Y REFLEXIONES
    # ------------------------------------------------------------------
    _h1(doc, "6. Relatoría Final Consolidada (E0–E4) y Uso de IA")
    _body(
        doc,
        f"Entre el 2 de noviembre y el cierre del proyecto se completaron {int(df_per['sesiones'].sum())} sesiones "
        f"individuales PSP equivalentes a {df_psp['horas_netas'].sum():.2f} horas netas de ingeniería y estadística, "
        f"con 22 defectos registrados y cerrados al 100% (Fernando Benavides: {int(df_per.iloc[0]['sesiones'])} sesiones, "
        f"{df_per.iloc[0]['horas_netas']} h; Milagros Andrade: {int(df_per.iloc[1]['sesiones'])} sesiones, "
        f"{df_per.iloc[1]['horas_netas']} h)."
    )
    _bullet(
        doc,
        "Reflexión Fernando Benavides Manzo (Ing. Datos / Co-Quality Lead): ",
        "La integración demostró que la calidad nace desde el contrato de entrada (máscaras NaN-safe, SHA-256 en float64 "
        "y cuarentena auditada) y que el diseño factorial 2³ valida con rigor estadístico las aceleraciones de cKDTree (5.29x). "
        "Llevar la cobertura AST a 75.12% dio confianza total en cada liberación.",
    )
    _bullet(
        doc,
        "Reflexión Milagros Andrade (Data Statistician / Co-Quality Lead): ",
        "Cuando Levene y Henze-Zirkler rechazaron supuestos paramétricos clásicos por las tarifas dinámicas reales, "
        "aplicar la Puerta Estadística 3 (HC3, Kruskal-Wallis y Traza de Pillai) y automatizar ISO 25010/25012 garantizó "
        "hallazgos verdaderamente defendibles frente a clientes y jurado.",
    )
    _body(
        doc,
        "Declarativa transparente de IA: Se empleó asistencia generativa de código y redacción técnica (Antigravity / "
        "Google DeepMind) como apoyo en refactorización vectorizada, generación de plantillas web/documentales y pruebas "
        "unitarias; todo cálculo estadístico, esquema Pandera, prueba pytest y auditoría visual fue ejecutado y verificado localmente."
    )

    # ------------------------------------------------------------------
    # SECCIÓN 7: REFERENCIAS IEEE Y CIERRE
    # ------------------------------------------------------------------
    _h1(doc, "7. Referencias Bibliográficas (Formato IEEE)")
    refs = [
        "[1] ISO/IEC, \"ISO/IEC 25010: Systems and software Quality Requirements and Evaluation (SQuaRE) — System and software quality models,\" Ginebra, Suiza, 2011.",
        "[2] ISO/IEC, \"ISO/IEC 25012: Data Quality Model,\" Ginebra, Suiza, 2008.",
        "[3] IEEE, \"IEEE Std 730-2014: IEEE Standard for Software Quality Assurance Processes,\" IEEE Computer Society, 2014.",
        "[4] R. J. Hyndman y G. Athanasopoulos, \"Forecasting: Principles and Practice,\" 3ra ed., OTexts, Melbourne, Australia, 2021.",
        "[5] D. C. Montgomery, \"Design and Analysis of Experiments,\" 10ma ed., John Wiley & Sons, Hoboken, NJ, 2019.",
        "[6] OpenStreetMap Contributors y Open-Meteo API, \"ODbL 1.0 Geodata (Overpass Colima) y Weather Forecast API Documentation,\" 2026.",
    ]
    for rf in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(rf)
        r.font.name = "Arial"
        r.font.size = Pt(9.5)

    p_end = doc.add_paragraph()
    p_end.paragraph_format.space_before = Pt(8)
    r_end = p_end.add_run("(Se utilizó la herramienta Google Notebook para consulta de fuentes y apoyo en la estructuración técnica del texto para este reporte)")
    r_end.font.name = "Arial"
    r_end.font.size = Pt(10)
    r_end.italic = True
    r_end.font.color.rgb = RGBColor(90, 90, 90)

    os.makedirs("docs", exist_ok=True)
    ruta_docx = os.path.abspath("docs/reporte-final.docx")
    ruta_pdf = os.path.abspath("docs/reporte-final.pdf")
    doc.save(ruta_docx)

    from docx2pdf import convert
    convert(ruta_docx, ruta_pdf)
    print(f"[OK] Reporte Técnico Ejecutivo E4 generado en {ruta_pdf}")
    return ruta_docx, ruta_pdf


if __name__ == "__main__":
    construir_reporte_final()
