"""
Generador de la Presentación Ejecutiva Demo Day (docs/E4/presentacion_demo_day.pptx)
para el Proyecto Integrador TRUSTED DATA LAB — Observatorio RutaOro Colima.

Produce 10 diapositivas widescreen 16:9 cronometradas para los 7 minutos de Pitch +
5 minutos de preguntas cruzadas, leyendo métricas vivas e incrustando las gráficas reales.
"""
import os
import json
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

NAVY = RGBColor(11, 19, 36)
SLATE_DARK = RGBColor(15, 23, 42)
SURFACE_ALT = RGBColor(241, 245, 249)
WHITE = RGBColor(255, 255, 255)
TEXT_MUTED = RGBColor(71, 85, 105)
TEXT_LIGHT_MUTED = RGBColor(148, 163, 184)
COBALT = RGBColor(29, 78, 216)
EMERALD = RGBColor(4, 120, 87)
AMBER = RGBColor(180, 83, 9)


def _bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _run(paragraph, text: str):
    """Agrega un run con texto compatible con python-pptx."""
    run = paragraph.add_run()
    run.text = text
    return run


def _header_bar(slide, titulo: str, badge_txt: str, accent: RGBColor = COBALT, dark: bool = False) -> None:
    bg_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    bg_bar.fill.solid()
    bg_bar.fill.fore_color.rgb = NAVY if not dark else RGBColor(19, 31, 56)
    bg_bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.18), Inches(9.4), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = _run(p, titulo)
    r.font.name = "Segoe UI"
    r.font.size = Pt(22)
    r.font.bold = True
    r.font.color.rgb = WHITE

    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.1), Inches(0.24), Inches(2.75), Inches(0.45))
    pill.fill.solid()
    pill.fill.fore_color.rgb = accent
    pill.line.fill.background()
    ptf = pill.text_frame
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pr = _run(pp, badge_txt)
    pr.font.name = "Segoe UI"
    pr.font.size = Pt(11.5)
    pr.font.bold = True
    pr.font.color.rgb = WHITE


def _kpi_card(slide, left: float, top: float, width: float, height: float, label: str, valor: str, sub: str, accent: RGBColor, dark: bool = False) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = RGBColor(22, 32, 51) if dark else WHITE
    card.line.color.rgb = accent
    card.line.width = Pt(1.5)

    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.12), Inches(width - 0.32), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    r1 = _run(p1, label.upper())
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(9.5)
    r1.font.bold = True
    r1.font.color.rgb = TEXT_LIGHT_MUTED if dark else TEXT_MUTED

    p2 = tf.add_paragraph()
    p2.space_before = Pt(4)
    r2 = _run(p2, valor)
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(22)
    r2.font.bold = True
    r2.font.color.rgb = WHITE if dark else accent

    p3 = tf.add_paragraph()
    p3.space_before = Pt(3)
    r3 = _run(p3, sub)
    r3.font.name = "Segoe UI"
    r3.font.size = Pt(10.5)
    r3.font.color.rgb = TEXT_LIGHT_MUTED if dark else TEXT_MUTED


def _bullets_box(slide, left: float, top: float, width: float, height: float, title: str, items: list[tuple[str, str]], dark: bool = False) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(22, 32, 51) if dark else WHITE
    box.line.color.rgb = RGBColor(51, 65, 85) if dark else RGBColor(203, 213, 225)
    box.line.width = Pt(1)

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.16), Inches(width - 0.4), Inches(height - 0.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    r0 = _run(p0, title)
    r0.font.name = "Segoe UI"
    r0.font.size = Pt(14)
    r0.font.bold = True
    r0.font.color.rgb = WHITE if dark else SLATE_DARK

    for bold_lead, desc in items:
        p = tf.add_paragraph()
        p.space_before = Pt(7)
        rb = _run(p, f"▪ {bold_lead}: ")
        rb.font.name = "Segoe UI"
        rb.font.size = Pt(11.5)
        rb.font.bold = True
        rb.font.color.rgb = RGBColor(96, 165, 250) if dark else COBALT
        rd = _run(p, desc)
        rd.font.name = "Segoe UI"
        rd.font.size = Pt(11.5)
        rd.font.color.rgb = WHITE if dark else RGBColor(30, 41, 59)


def _footer(slide, text_left: str, num: int) -> None:
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.2), Inches(0.3))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    r = _run(p, f"RutaOro Colima · Trusted Data Lab (TecNM)   |   {text_left}   |   Lámina {num} / 10")
    r.font.name = "Segoe UI"
    r.font.size = Pt(9.5)
    r.font.color.rgb = TEXT_LIGHT_MUTED


def construir_presentacion() -> str:
    with open("calidad/sello_tdl_resumen.json", "r", encoding="utf-8") as f:
        sello = json.load(f)
    with open("calidad/estadistica_e1_detalle.json", "r", encoding="utf-8") as f:
        e1 = json.load(f)
    with open("calidad/experimento_e2_detalle.json", "r", encoding="utf-8") as f:
        e2 = json.load(f)
    with open("calidad/multivariado_e3_detalle.json", "r", encoding="utf-8") as f:
        e3 = json.load(f)

    df_iso = pd.read_csv("calidad/evaluacion_iso_25010_25012.csv")
    prom_10 = round(float(df_iso[df_iso["norma"] == "ISO/IEC 25010"]["calificacion"].mean()), 1)
    prom_12 = round(float(df_iso[df_iso["norma"] == "ISO/IEC 25012"]["calificacion"].mean()), 1)
    df_psp = pd.read_csv("calidad/retrospectiva_psp_e3.csv")
    psp_ses = int(df_psp["sesiones"].sum())
    psp_hrs = round(float(df_psp["horas_netas"].sum()), 2)
    with open("calidad/ast_mantenibilidad.json", "r", encoding="utf-8") as f:
        ast_m = json.load(f)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: PORTADA
    s1 = prs.slides.add_slide(blank)
    _bg(s1, NAVY)
    tb = s1.shapes.add_textbox(Inches(0.7), Inches(1.1), Inches(11.8), Inches(3.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = _run(p0, "PROYECTO INTEGRADOR TRUSTED DATA LAB · DEMO DAY (E4)")
    r0.font.size, r0.font.bold, r0.font.color.rgb = Pt(13), True, RGBColor(96, 165, 250)
    p1 = tf.add_paragraph()
    p1.space_before = Pt(12)
    r1 = _run(p1, "RutaOro Colima PRO")
    r1.font.size, r1.font.bold, r1.font.color.rgb = Pt(46), True, WHITE
    p2 = tf.add_paragraph()
    p2.space_before = Pt(10)
    r2 = _run(p2, "Observatorio Certificado de Rentabilidad, Geoespacialidad y Calidad para Repartidores y Flotillas")
    r2.font.size, r2.font.color.rgb = Pt(20), TEXT_LIGHT_MUTED

    _kpi_card(s1, 0.7, 4.45, 2.8, 1.45, "Viajes Validados", "390 Oro", "60 aislados en Pandera (0 nulos)", EMERALD, dark=True)
    _kpi_card(s1, 3.7, 4.45, 2.8, 1.45, "Geodatos Reales", "516 POIs", "OpenStreetMap + UTM 13N", COBALT, dark=True)
    _kpi_card(s1, 6.7, 4.45, 2.8, 1.45, "Sello TDL", "6 / 6 OK", f"{sello['disponibilidad_14d_pct']}% Disp 14d · {sello['cobertura_tests_pct']}% Cob.", EMERALD, dark=True)
    _kpi_card(s1, 9.7, 4.45, 2.9, 1.45, "ISO SQuaRE", f"{prom_10}/{prom_12}", "ISO 25010 (8) & ISO 25012 (15)", AMBER, dark=True)
    tb_aut = s1.shapes.add_textbox(Inches(0.7), Inches(6.25), Inches(11.8), Inches(0.6))
    pa = tb_aut.text_frame.paragraphs[0]
    ra = _run(pa, "Presentan: Fernando Benavides Manzo & Milagros Andrade   ·   IT Colima (TecNM)   ·   Tag 'e4'")
    ra.font.size, ra.font.color.rgb = Pt(13), TEXT_LIGHT_MUTED

    # SLIDE 2: PROBLEMA Y PROPUESTA (0:00-0:50)
    s2 = prs.slides.add_slide(blank)
    _bg(s2, SURFACE_ALT)
    _header_bar(s2, "El Problema en Colima y Nuestra Propuesta (0:00 – 0:50)", "Público + $ MXN", COBALT)
    _bullets_box(
        s2, 0.55, 1.25, 6.0, 5.55,
        "¿Cuánto dinero pierde hoy un conductor sin datos?",
        [
            ("Decisiones a ciegas", "Salir en horas valle o patrullar sin zona reduce ingresos libres a menos de $80 MXN/h."),
            ("Kilómetros en vacío", "Circular sin hub comercial incrementa ~32% el consumo de gasolina Magna ($23.80/L) y desgaste."),
            ("Fricción fiscal SAT", "Desconocer el impacto entre retención con RFC (10.1%) y sin RFC (36.0%) merma utilidades."),
            ("Sector atendido", "Uber Eats, DiDi Food y Mercado Libre Extra en Colima y Villa de Álvarez (+3,500 operadores)."),
        ],
    )
    _kpi_card(s2, 6.85, 1.25, 2.85, 1.7, "Pico Pronosticado", "$241.89/h", "Holt-Winters a las 20:00 h (95% IC)", AMBER)
    _kpi_card(s2, 9.9, 1.25, 2.85, 1.7, "Corredor Líder", "$144.83", "Colima Centro / viaje neto (1.47x)", EMERALD)
    _kpi_card(s2, 6.85, 3.2, 5.9, 1.7, "Simulador Fiscal + Optimizador Inverso", "$3,671.53 MXN en 11h", "Meta semanal $3,500 MXN optimizada en Vie–Dom ($91.77 gasolina)", COBALT)
    _kpi_card(s2, 6.85, 5.15, 5.9, 1.65, "Las 3 Preguntas del Cliente Respondidas", "Obtener · Demostrar · Certificar", "Ingeniería (Román) · Estadística (Joel) · Calidad TDL (Isis)", SLATE_DARK)
    _footer(s2, "Bloque 1 · Gancho Comercial", 2)

    # SLIDE 3: P1 ¿DE DONDE SACASTE ESOS DATOS? (0:50-2:30)
    s3 = prs.slides.add_slide(blank)
    _bg(s3, SURFACE_ALT)
    _header_bar(s3, "P1: ¿De dónde sacaste esos datos? — Arquitectura Medallion", "Ing. de Datos · 0:50–2:30", COBALT)
    _kpi_card(s3, 0.55, 1.2, 2.85, 1.55, "1. Capa Bronce", "450 viajes", "Open-Meteo (504h + Live) + 516 POIs OSM", COBALT)
    _kpi_card(s3, 3.65, 1.2, 2.85, 1.55, "2. Puerta Pandera", "60 Cuarentena", "0 borrados silenciosos; rechazo documentado", AMBER)
    _kpi_card(s3, 6.75, 1.2, 2.85, 1.55, "3. Capa Plata/Oro", "390 × 42", "MCAR/MAR/MNAR + cKDTree EPSG:32613", EMERALD)
    _kpi_card(s3, 9.85, 1.2, 2.9, 1.55, "4. Optimización E3", "5.29x / -47.89%", "RAM optimizada; SHA-256 bit a bit exacto", COBALT)
    _bullets_box(
        s3, 0.55, 3.0, 12.2, 3.85,
        "Garantías de Captura Ética, Resolución Espacial y Linaje Trazable",
        [
            ("Ética & LFPDPPP", "Respeto estricto a robots.txt, pausa 1.5s/petición, atribución ODbL/CC BY-SA 4.0 y 0 datos personales (PII)."),
            ("Limpieza Estadística", "13 distancias MCAR (zona), 40 esperas MAR (hora), 9 ganancias MNAR ($/km) y 17/17 atípicos reales conservados con flag."),
            ("Linaje Criptográfico", "Cada fila en Capa Oro traza URI de origen Bronce, fecha de ingesta y hash SHA-256 verificable en tablero y CLI."),
            ("Publicación Abierta", "Paquete reproducible Parquet ZSTD + CSV + datapackage.json Frictionless + SHA256SUMS + Datasheet E3."),
        ],
    )
    _footer(s3, "Pregunta 1 del Cliente · Ingeniería Medallion", 3)

    # SLIDE 4: P2 PARTE 1 - U3 SERIES DE TIEMPO (2:30-3:15)
    s4 = prs.slides.add_slide(blank)
    _bg(s4, SURFACE_ALT)
    _header_bar(s4, "P2: ¿Cómo sabes que es cierto? — Series de Tiempo (U3)", "Estadística · Mtro. Joel", AMBER)
    _bullets_box(
        s4, 0.55, 1.25, 4.9, 5.55,
        "Evidencia Cuantitativa E1 (337 Periodos)",
        [
            ("Descomposición Aditiva", f"Varianza estable en picos diarios {e1['descomposicion']['rango_estacional_aditivo']} MXN."),
            ("Estacionariedad (ADF)", f"ADF = {e1['adf']['estadistico']} (p = 1.67e-08, d = 0). Tarifa r = 0.610."),
            ("Modelo Ganador Test 24h", "Holt-Winters Aditivo obtuvo menor MAPE (36.02%) frente a SES, Holt y ARIMA(2,0,1)."),
            ("Validación Residuos", f"Ljung-Box p = {e1['ljung_box']['p_valor_lag20']} (ruido blanco) + Levene p = {e1['estabilidad_varianza']['p_valor']} (estable)."),
        ],
    )
    if os.path.exists("docs/E1/graficas_pronostico_e1.png"):
        s4.shapes.add_picture("docs/E1/graficas_pronostico_e1.png", Inches(5.65), Inches(1.25), width=Inches(7.1))
    _footer(s4, "Pregunta 2 del Cliente · Unidad 3 Pronósticos", 4)

    # SLIDE 5: P2 PARTE 2 - U4 EXPERIMENTOS Y PUERTA 3 (3:15-3:45)
    s5 = prs.slides.add_slide(blank)
    _bg(s5, SURFACE_ALT)
    _header_bar(s5, "P2: Factorial 2³, Puerta Estadística 3 y Fracción 2⁴⁻¹ (U4)", "Estadística · Mtro. Joel", AMBER)
    _bullets_box(
        s5, 0.55, 1.25, 4.9, 5.55,
        "Evidencia Causal y Alternativas Robustas",
        [
            ("Factorial Real 2³ (16 corridas)", f"Base {e2['confirmacion_23']['base_ms']} ms → Óptimo {e2['confirmacion_23']['optimo_ms']} ms (-{e2['confirmacion_23']['reduccion_pct']}%)."),
            ("Confirmación Independiente", f"Tratamiento (+1,+1,+1) validado en {e2['confirmacion_23']['confirmacion_ms']} ms; Levene bloques p = 1.0."),
            ("ANOVA 2 Vías (Turno x App)", "Turno altamente sig. (F=11.08, p=5.47e-07); apps sin brecha (p=0.128)."),
            ("Puerta Estadística 3", "Ante Levene p<0.05 en tarifas pico: HC3 (p=3.64e-07), log(y) y Kruskal-Wallis (p=4.01e-04)."),
            ("Diseño 2⁴⁻¹ (Res. IV)", "Ahorro 50% (8 de 16 corridas), alias I=ABCD (AB=CD, AC=BD, AD=BC)."),
        ],
    )
    if os.path.exists("docs/E2/graficas_experimento_e2.png"):
        s5.shapes.add_picture("docs/E2/graficas_experimento_e2.png", Inches(5.65), Inches(1.25), width=Inches(6.95))
    _footer(s5, "Pregunta 2 del Cliente · Unidad 4 Experimentos", 5)

    # SLIDE 6: P2 PARTE 3 - U5 MULTIVARIADO PCA Y MANOVA (3:45-4:15)
    s6 = prs.slides.add_slide(blank)
    _bg(s6, SURFACE_ALT)
    _header_bar(s6, "P2: Mapa Multivariado PCA, Mardia y MANOVA (U5)", "Estadística · Mtro. Joel", AMBER)
    _bullets_box(
        s6, 0.55, 1.25, 4.9, 5.55,
        "Perfiles Operativos en 6 Dimensiones",
        [
            ("Normalidad Multivariada", f"Henze-Zirkler HZ=4.207 + Mardia (b1p={e3['mardia']['skew_b1p']}, {e3['outliers_mahalanobis']['total_outliers']} outliers D²)."),
            ("3 Componentes (84.32%)", "PC1 Intensidad (44.1%), PC2 Ambiente/Tarifa (23.5%), PC3 Fricción (16.7%)."),
            ("MANOVA 4 Criterios", "Traza de Pillai = 0.7219 (p=7.66e-57), Wilks Λ = 0.3518 (p=5.42e-74), HL y Roy."),
            ("Cero Inflación Error Tipo I", "Evita error familiar del 26.49% al modelar covarianzas conjuntamente."),
        ],
    )
    if os.path.exists("docs/E3/mapa_multivariado_pca.png"):
        s6.shapes.add_picture("docs/E3/mapa_multivariado_pca.png", Inches(5.65), Inches(1.25), width=Inches(7.05))
    _footer(s6, "Pregunta 2 del Cliente · Unidad 5 Multivariada", 6)

    # SLIDE 7: P3 ¿POR QUE DEBERIA CONFIAR? SELLO TDL (4:15-5:45)
    s7 = prs.slides.add_slide(blank)
    _bg(s7, SURFACE_ALT)
    _header_bar(s7, "P3: ¿Por qué debería confiar en tu sistema? — Sello TDL", "Calidad SQA · Mtra. Isis", EMERALD)
    _kpi_card(s7, 0.55, 1.2, 2.85, 1.5, "Disponibilidad 14d", f"{sello['disponibilidad_14d_pct']}%", "Global 21d: 99.76% (MTBF 165.6h)", EMERALD)
    _kpi_card(s7, 3.65, 1.2, 2.85, 1.5, "Completitud Oro", f"{sello['completitud_oro_pct']}%", "0 nulos / 16,380 celdas", EMERALD)
    _kpi_card(s7, 6.75, 1.2, 2.85, 1.5, "Cobertura AST", f"{sello['cobertura_tests_pct']}%", "33/33 pruebas pytest (>=60%)", COBALT)
    _kpi_card(s7, 9.85, 1.2, 2.9, 1.5, "Seguridad & Audit", "0 / 0", "0 secretos · 0 críticos abiertos", EMERALD)
    _bullets_box(
        s7, 0.55, 2.95, 12.2, 3.9,
        "Cumplimiento Normativo SQuaRE, PSP E0–E4 y Madurez DataOps",
        [
            ("ISO/IEC 25010 & 25012", f"{prom_10}/100 en las 8 características del producto (CC AST {ast_m['complejidad_ciclomatica_prom']} en {ast_m['modulos']} módulos) y {prom_12}/100 en las 15 dimensiones de datos."),
            (f"Retrospectiva PSP ({psp_ses} ses. / {psp_hrs:.2f} h)", "Exactitud de estimación mejoró de +21.4% (E0) a +1.1% (E4); Review Yield creció de 0.0% a 100.0%; densidad 0.28 def/h (E3)."),
            ("Modelos de Proceso", "Autoevaluación MoProSoft Nivel 2, CMMI Nivel 2, SPICE 2–3, ISO 9001:2015 y cierre verificado AUD-01..06."),
            ("DevSecOps & DataOps", "Pipeline CI automatizado con pytest, linter ruff, pip-audit de vulnerabilidades y gitleaks de secretos."),
        ],
    )
    _footer(s7, "Pregunta 3 del Cliente · Certificación Sello TDL", 7)

    # SLIDE 8: DEMO EN VIVO (5:45-6:30)
    s8 = prs.slides.add_slide(blank)
    _bg(s8, NAVY)
    _header_bar(s8, "Demostración en Vivo: RutaOro PRO (5:45–6:30)", "http://127.0.0.1:8050", EMERALD, dark=True)
    _bullets_box(
        s8, 0.55, 1.25, 6.0, 5.55,
        "Flujo Ejecutado Frente al Jurado",
        [
            ("1. Telemetría Real Colima", "Botón 'En Vivo' en Topbar consulta Open-Meteo real de hoy (21.2°C, lluvia 0.6 mm)."),
            ("2. Puerta Pandera Demo Day", "En Calidad TDL: 'Capturar Dato Real -> Oro' (SHA-256 live) vs 'Simular Lote Corrupto -> Cuarentena'."),
            ("3. Trazador Medallion & Biplot", "Auditar REG-GIG-0001 / REG-GIG-0003 y filtrar el Biplot PCA vectorial por plataforma/zona."),
            ("4. Simulador SAT & Mapa OSM", "Radar UTM-13N sobre Tercer Anillo y optimizador semanal de $3,500 MXN en 11 horas pico."),
        ],
        dark=True,
    )
    _kpi_card(s8, 6.85, 1.25, 5.9, 1.7, "Resiliencia / Plan B Offline", "Caché Verificada 100%", "SQLite local + Parquet + Open-Meteo 504h garantizan 0 caídas en vivo", EMERALD, dark=True)
    _kpi_card(s8, 6.85, 3.2, 5.9, 1.7, "Seguridad Aplicativa", "PBKDF2-SHA256 + JWT", "3 roles demo (Repartidor Pro, Docente Auditor, Admin) y registro SQLite", COBALT, dark=True)
    _kpi_card(s8, 6.85, 5.15, 5.9, 1.65, "Entregables Oficiales Descargables", "PDF / PPTX / Parquet", "Reporte docs/reporte-final.pdf y dataset CC BY-SA 4.0 integrados", AMBER, dark=True)
    _footer(s8, "Demostración Interactiva en Vivo", 8)

    # SLIDE 9: MODELO DE NEGOCIO (6:30-7:00)
    s9 = prs.slides.add_slide(blank)
    _bg(s9, SURFACE_ALT)
    _header_bar(s9, "Modelo de Negocio y Viabilidad Financiera (6:30 – 7:00)", "Sostenibilidad SaaS", EMERALD)
    _kpi_card(s9, 0.55, 1.2, 2.85, 1.6, "Explorador Base", "$0 / mes", "Adquisición freemium + dataset abierto", COBALT)
    _kpi_card(s9, 3.65, 1.2, 2.85, 1.6, "Repartidor Pro", "$49 / mes", "Menos de 2 viajes/mes · ROI ~43x", EMERALD)
    _kpi_card(s9, 6.75, 1.2, 2.85, 1.6, "Flotilla (B2B)", "$149 / mes", "15 unidades ($9.93/rep) + U3–U5 e ISO", AMBER)
    _kpi_card(s9, 9.85, 1.2, 2.9, 1.6, "DaaS / API Local", "Desde $590", "Reportes comercios Colima y API JSON", SLATE_DARK)
    _bullets_box(
        s9, 0.55, 3.05, 12.2, 3.8,
        "Estructura de Costos Reales en Colima, Punto de Equilibrio y Escalado",
        [
            ("Realidad Colima 2026", "Repartidores ganan $2,500–$3,200/sem con Magna en $23.80/L; Pro ($49/mes o $15/sem) equivale a <2L de gasolina."),
            ("Costo Operativo Comercial", "$220 MXN/mes en producción (VPS ligero con -47.89% RAM + dominio .mx; $0 en fase MVP)."),
            ("Punto de Equilibrio (Break-Even)", "Con solo 5 suscriptores en Plan Repartidor Pro ($245 MXN/mes) se cubre el 100% de operación."),
            ("Meta Trimestre 1", "120 conductores Pro (3.4% del padrón local) + 10 flotillas = $7,370 MXN/mes (97.0% margen bruto)."),
        ],
    )
    _footer(s9, "Modelo Económico y Retorno", 9)

    # SLIDE 10: PREGUNTAS CRUZADAS Y CIERRE
    s10 = prs.slides.add_slide(blank)
    _bg(s10, NAVY)
    _header_bar(s10, "Respaldo para Preguntas Cruzadas del Jurado (5:00 min)", "Tag 'e4' Certificado", COBALT, dark=True)
    _bullets_box(
        s10, 0.55, 1.25, 12.2, 5.55,
        "Respuestas Técnicas Listas Ante Defensa Individual (Factor 1.0)",
        [
            ("¿Por qué Holt-Winters venció a ARIMA(2,0,1)?", "Estacionalidad diurna rígida cada m=24h capturada explícitamente con menor error (MAPE 36.02% vs 41.27%)."),
            ("¿Cómo mitigaron la heterocedasticidad en ANOVA?", "Puerta Estadística 3: verificamos significancia de turno con HC3 (p=3.64e-07), log(y) y Kruskal-Wallis (p=4.01e-04)."),
            ("¿Por qué MANOVA y Traza de Pillai sobre ANOVAs separados?", "Controla inflación de Error Tipo I familiar (26.49%), modela covarianzas y resiste colas pesadas detectadas por Mardia/HZ."),
            ("¿Cómo preservan SHA-256 al optimizar a float32?", "Downcasting selectivo: compactamos columnas auxiliares (-47.89% RAM) conservando float64 exacto en ganancia_neta."),
            ("¿Cómo reproduce cualquier tercero el proyecto?", f"git clone -> pip install -r requirements.txt -> pytest (33/33, {sello['cobertura_tests_pct']}% cob.) -> uvicorn tablero.app:app."),
        ],
        dark=True,
    )
    _footer(s10, "Cierre Oficial E4 · Demo Day", 10)

    os.makedirs("docs/E4", exist_ok=True)
    out_pptx = os.path.abspath("docs/E4/presentacion_demo_day.pptx")
    prs.save(out_pptx)
    print(f"[OK] Presentación Demo Day (10 láminas 16:9) generada en {out_pptx}")
    return out_pptx


if __name__ == "__main__":
    construir_presentacion()
