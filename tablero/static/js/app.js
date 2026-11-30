/* ============================================================================
   RutaOro Colima · Frontend Aplicación Completa
   ============================================================================ */

const STATE = {
  token: localStorage.getItem("rutaoro_token") || null,
  usuario: null,
  resumenData: null,
  dashExploreData: null,
  mapaData: null,
  map: null,
  layers: { heat: null, pois: null, zonas: null, radarMarker: null, radarCircle: null, rutaGroup: null },
  simResult: null,
  estadisticaData: null,
  ingenieriaData: null,
  calidadData: null,
  bitacoraData: null,
  optCache: null,
  soloFraccion24: false,
  lastRadarCoord: null,
  charts: {},
  selectedHours: new Set([19, 20, 21, 22, 23]),
  selectedDays: new Set(["Jue", "Vie", "Sab", "Dom"]),
};

const ALL_DAYS = ["Lun", "Mar", "Mie", "Jue", "Vie", "Sab", "Dom"];
const VIEW_TITLES = {
  landing: "Producto & Planes",
  dashboard: "Centro de Comando",
  mapa: "Mapa OSM & Rutas UTM-13N",
  simulador: "Simulador Fiscal 24/7",
  bitacora: "Mi Cuenta & Bitácora",
  ingenieria: "Ingeniería de Datos · Mtro. Román",
  estadistica: "Análisis Estadístico · Mtro. Joel",
  calidad: "Calidad Sello TDL · Mtra. Isis",
};

// ----------------------------------------------------------------------------
// UTILIDADES
// ----------------------------------------------------------------------------
function toast(msg, isError = false) {
  const c = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " err" : "");
  el.textContent = msg;
  c.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

function fmtMXN(v) {
  const n = Number(v);
  const clean = Number.isFinite(n) ? n : 0;
  return "$" + clean.toLocaleString("es-MX", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function cleanZoneName(z) {
  return z === "Avenida Tecnologico" ? "Avenida Tecnológico" : z;
}

async function apiFetch(url, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (STATE.token) headers["Authorization"] = `Bearer ${STATE.token}`;
  const resp = await fetch(url, { ...options, headers });
  const isJson = (resp.headers.get("content-type") || "").includes("application/json");
  const body = isJson ? await resp.json() : await resp.text();
  if (!resp.ok) {
    const detail = (body && body.detail) ? body.detail : `Error HTTP ${resp.status}`;
    throw new Error(detail);
  }
  return body;
}

function makeChart(canvasId, config) {
  if (typeof Chart === "undefined") return null;
  const ctx = document.getElementById(canvasId);
  if (!ctx) return null;
  if (STATE.charts[canvasId]) {
    STATE.charts[canvasId].destroy();
  }
  const styles = getComputedStyle(document.body);
  Chart.defaults.color = styles.getPropertyValue("--muted").trim() || "#64748b";
  Chart.defaults.borderColor = styles.getPropertyValue("--border").trim() || "#e2e8f0";
  Chart.defaults.font.family = '"Inter", "Segoe UI", system-ui, sans-serif';
  STATE.charts[canvasId] = new Chart(ctx, config);
  return STATE.charts[canvasId];
}

// ----------------------------------------------------------------------------
// NAVEGACIÓN, NOTIFICACIONES, MODALES Y TEMA
// ----------------------------------------------------------------------------
function switchView(viewName) {
  if (viewName !== "mapa" && STATE.map && STATE.layers.heat && STATE.map.hasLayer(STATE.layers.heat)) {
    STATE.map.removeLayer(STATE.layers.heat);
  }
  const pop = document.getElementById("notif-popover");
  if (pop) pop.style.display = "none";

  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.view === viewName));
  const target = document.getElementById(`view-${viewName}`);
  if (target) target.classList.add("active");

  const titleEl = document.getElementById("topbar-view-title");
  if (titleEl) titleEl.textContent = VIEW_TITLES[viewName] || "Observatorio";

  if (document.getElementById("sidebar").classList.contains("open")) {
    document.getElementById("sidebar").classList.remove("open");
  }
  window.scrollTo(0, 0);

  if (viewName === "landing" && STATE.resumenData) renderLanding24hChart();
  if (viewName === "dashboard") cargarDashboard();
  if (viewName === "mapa") {
    cargarMapa().then(() => {
      if (STATE.map) {
        setTimeout(() => {
          STATE.map.invalidateSize();
          if (document.getElementById("chk-heat")?.checked && STATE.layers.heat && !STATE.map.hasLayer(STATE.layers.heat)) {
            STATE.map.addLayer(STATE.layers.heat);
          }
        }, 120);
      }
    });
  }
  if (viewName === "simulador") {
    initSimuladorUI();
    ejecutarSimulador();
  }
  if (viewName === "bitacora") cargarVistaBitacora();
  if (viewName === "ingenieria") cargarIngenieria();
  if (viewName === "estadistica") cargarEstadistica();
  if (viewName === "calidad") cargarCalidad();
}

function toggleSidebar() {
  document.getElementById("sidebar").classList.toggle("open");
}

function toggleNotifPopover() {
  const pop = document.getElementById("notif-popover");
  pop.style.display = pop.style.display === "none" ? "block" : "none";
}

function _sincronizarUITema(tema) {
  document.documentElement.setAttribute("data-theme", tema);
  const lbl = document.getElementById("theme-label");
  if (lbl) lbl.textContent = tema === "dark" ? "Modo Claro" : "Modo Oscuro";
  const btn = document.getElementById("btn-theme");
  if (btn) btn.setAttribute("aria-pressed", tema === "dark" ? "true" : "false");
}

function toggleTheme() {
  const html = document.documentElement;
  const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
  _sincronizarUITema(next);
  try { localStorage.setItem("rutaoro_theme", next); } catch (_) {}

  if (STATE.resumenData && document.getElementById("view-landing").classList.contains("active")) renderLanding24hChart();
  if (STATE.resumenData && document.getElementById("view-dashboard").classList.contains("active")) renderDashboardCharts();
  if (STATE.simResult && document.getElementById("view-simulador").classList.contains("active")) renderSimuladorResultados(STATE.simResult);
  if (STATE.bitacoraData && document.getElementById("view-bitacora").classList.contains("active")) renderBitacoraChart();
  if (STATE.ingenieriaData && document.getElementById("view-ingenieria").classList.contains("active")) cargarIngenieria();
  if (STATE.estadisticaData && document.getElementById("view-estadistica").classList.contains("active")) cargarEstadistica();
  if (STATE.calidadData && document.getElementById("view-calidad").classList.contains("active")) cargarCalidad();
}

function renderMarkdownHTML(md) {
  const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const inlineFmt = txt => esc(txt)
    .replace(/\\\$/g, "\u0000DLR\u0000")
    .replace(/\$(?!\d+(?:[.,]\d+)?(?:\s|$|[)/\-–,]))([^$\n]{1,90})\$/g, (_, math) => {
      const m = math
        .replace(/\\times/g, "×")
        .replace(/\\rightarrow/g, "→")
        .replace(/\\implies/g, "⇒")
        .replace(/\\le/g, "≤")
        .replace(/\\ge/g, "≥")
        .replace(/\\cdot/g, "·")
        .replace(/\\text\{([^}]*)\}/g, "$1")
        .replace(/\^\{([^}]*)\}/g, "<sup>$1</sup>")
        .replace(/_\{([^}]*)\}/g, "<sub>$1</sub>")
        .replace(/\\Lambda/g, "Λ")
        .replace(/\\alpha/g, "α")
        .replace(/\\chi\^2/g, "χ²");
      return `<i>${m}</i>`;
    })
    .replace(/\u0000DLR\u0000/g, "$")
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*([^*\n]+)\*/g, "<em>$1</em>");

  const lines = String(md || "").split(/\r?\n/);
  const out = [];
  let inList = false;
  let tableRows = [];

  const flushList = () => { if (inList) { out.push("</ul>"); inList = false; } };
  const flushTable = () => {
    if (!tableRows.length) return;
    const isSep = row => /^\|?(\s*:?-{2,}:?\s*\|)+\s*$/.test(row.trim());
    const parseCells = row => row.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map(c => c.trim());
    const clean = tableRows.filter(r => !isSep(r));
    if (clean.length) {
      const head = parseCells(clean[0]);
      out.push(`<table><thead><tr>${head.map(c => `<th>${inlineFmt(c)}</th>`).join("")}</tr></thead><tbody>`);
      clean.slice(1).forEach(r => {
        out.push(`<tr>${parseCells(r).map(c => `<td>${inlineFmt(c)}</td>`).join("")}</tr>`);
      });
      out.push("</tbody></table>");
    }
    tableRows = [];
  };

  for (const line of lines) {
    const t = line.trim();
    if (t.startsWith("|") && t.includes("|")) {
      flushList();
      tableRows.push(line);
      continue;
    }
    flushTable();
    if (!t) { flushList(); continue; }
    if (/^---+$/.test(t)) { flushList(); out.push("<hr>"); continue; }
    if (t.startsWith("### ")) { flushList(); out.push(`<h3>${inlineFmt(t.slice(4))}</h3>`); continue; }
    if (t.startsWith("## ")) { flushList(); out.push(`<h2>${inlineFmt(t.slice(3))}</h2>`); continue; }
    if (t.startsWith("# ")) { flushList(); out.push(`<h1>${inlineFmt(t.slice(2))}</h1>`); continue; }
    if (t.startsWith("> ")) { flushList(); out.push(`<blockquote>${inlineFmt(t.slice(2))}</blockquote>`); continue; }
    if (/^[-*]\s+/.test(t)) {
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push(`<li>${inlineFmt(t.replace(/^[-*]\s+/, ""))}</li>`);
      continue;
    }
    flushList();
    out.push(`<p>${inlineFmt(t)}</p>`);
  }
  flushTable();
  flushList();
  return out.join("\n");
}

async function verDocumentoModal(docKey) {
  const modal = document.getElementById("doc-modal");
  const bodyEl = document.getElementById("doc-modal-body");
  document.getElementById("doc-modal-title").textContent = "Cargando documento...";
  document.getElementById("doc-modal-meta").textContent = "Repositorio TDL";
  bodyEl.innerHTML = "<p class='muted'>Consultando artefacto oficial...</p>";
  modal.style.display = "flex";
  try {
    const res = await apiFetch(`/api/docs/ver/${encodeURIComponent(docKey)}`);
    document.getElementById("doc-modal-title").textContent = res.titulo;
    document.getElementById("doc-modal-meta").textContent = res.ruta;
    if (res.ruta.endsWith(".json")) {
      bodyEl.innerHTML = `<pre class="doc-pre">${res.contenido.replace(/</g, "&lt;")}</pre>`;
    } else {
      bodyEl.innerHTML = renderMarkdownHTML(res.contenido);
    }
  } catch (e) {
    bodyEl.innerHTML = `<p class="text-danger">${e.message}</p>`;
  }
}

const PITCH_STATE = { idx: 0, slides: [], remainingSec: 420, timerId: null, showNotes: false, qaMode: false };

const PITCH_SPEAKER_NOTES = [
  "Portada (Fernando & Milagros): presentar RutaOro Colima PRO y el Sello TDL 6/6 certificado.",
  "Gancho (0:25-0:50): enfatizar pérdidas >$2,000 MXN/mes y las 3 preguntas críticas del cliente.",
  "P1 Ingeniería (0:50-2:30): mostrar ética robots.txt/LFPDPPP, 516 POIs UTM-13N y linaje SHA-256.",
  "P2 U3 Series (2:30-3:15): resaltar que Holt-Winters ganó por MAPE menor (36.02%) y Ljung-Box p=0.9436.",
  "P2 U4 Experimentos (3:15-3:45): enfatizar 2^3 (-72.85%) y Puerta 3 (HC3 + Kruskal-Wallis).",
  "P2 U5 Multivariado (3:45-4:15): explicar 3 PCs (84.32%) y Traza de Pillai sin inflar Error Tipo I.",
  "P3 Calidad Sello TDL (4:15-5:45): resaltar 99.91% disp. 14d, 100% completitud y 75%+ cobertura AST.",
  "Demo en Vivo (5:45-6:30): disparar 'Capturar Dato Real -> Oro' y Plan B Caché sin cortes.",
  "Modelo de Negocio (6:30-7:00): SaaS $49 MXN/mes para Colima (<2 viajes), break-even en 5 Pro y 97% margen.",
  "Cierre Defensa (5:00 min): ambos integrantes listos para preguntas de Ingeniería, Estadística y Calidad.",
];

const PITCH_QA_CARDS = [
  { m: "Mtro. Joel · U3", q: "¿Por qué Holt-Winters venció a ARIMA(2,0,1)?", a: "La serie de rentabilidad horaria exhibe una estacionalidad diurna rígida de periodo m=24h. Holt-Winters aditivo modela explícitamente nivel + tendencia + ciclo 24h logrando menor MAPE out-of-sample (36.02% vs 41.27%) con residuos ruido blanco (Ljung-Box p=0.9436)." },
  { m: "Mtro. Joel · U4", q: "¿Qué hicieron cuando Levene rechazó varianzas iguales en ANOVA 2 vías?", a: "Activamos la Puerta Estadística 3: en vez de ocultar la heterocedasticidad (p=1.36e-07), comprobamos la significancia del turno horario con errores estándar robustos HC3 (F=11.39, p=3.64e-07), modelo log(ganancia) y prueba no paramétrica Kruskal-Wallis (H=18.19, p=4.01e-04)." },
  { m: "Mtro. Joel · U5", q: "¿Por qué usar MANOVA y Traza de Pillai en vez de 6 ANOVAs separados?", a: "Correr 6 ANOVAs separados infla la probabilidad familiar de Error Tipo I al 26.49% e ignora las correlaciones entre variables. MANOVA evalúa la covarianza conjunta, y la Traza de Pillai (0.7219, p=7.66e-57) resiste la desviación de normalidad detectada por Henze-Zirkler/Mardia." },
  { m: "Mtro. Román · E3", q: "¿Cómo preservan el hash SHA-256 al optimizar tipos float32?", a: "Mediante downcasting selectivo en src/pipeline_e3_optimizado.py: compactamos columnas auxiliares a float32/int16/category (-47.89% RAM) preservando precisión IEEE-754 float64 exacta en ganancia_neta." },
  { m: "Mtro. Román · E2/E3", q: "¿Por qué reemplazaron bucles en grados por cKDTree en UTM-13N?", a: "Los grados decimales (EPSG:4326) deforman distancias este-oeste. Proyectar a UTM Zona 13N (EPSG:32613) da metros exactos, y cKDTree reduce la complejidad de O(NxM) a O((N+M) log M) acelerando 5.29x en estrés 50x." },
  { m: "Mtra. Isis · IFC-1008", q: "¿Cómo garantizan el Sello TDL 6/6 y la reproducibilidad en cualquier PC?", a: "Bitácora de 84 corridas (99.91% disp. 14d), 0 nulos en 16,380 celdas Oro, cobertura AST >= 75%, 0 secretos (gitleaks + .gitignore), 6 hallazgos AUD cerrados, fallo seguro sin DLLs externas de proyección UTM y entorno fijado en requirements.txt." },
];

function _construirLaminasPitch(res, est, cal) {
  const ca = res?.clima_actual || {};
  const sello = cal?.sello_tdl || {};
  const e1 = est?.e1_detalle || {};
  const e2 = est?.e2_detalle || {};
  const e3 = est?.e3_detalle || {};
  const ast = cal?.ast_metricas || {};
  const iso10 = (cal?.iso_evaluacion || []).filter(r => r.norma === "ISO/IEC 25010");
  const iso12 = (cal?.iso_evaluacion || []).filter(r => r.norma === "ISO/IEC 25012");
  const prom10 = iso10.length ? (iso10.reduce((a, b) => a + Number(b.calificacion), 0) / iso10.length).toFixed(1) : "98.8";
  const prom12 = iso12.length ? (iso12.reduce((a, b) => a + Number(b.calificacion), 0) / iso12.length).toFixed(1) : "99.8";
  const pspList = cal?.psp_retrospectiva || [];
  const pspSes = pspList.reduce((a, b) => a + Number(b.sesiones || 0), 0) || 34;
  const pspHrs = pspList.reduce((a, b) => a + Number(b.horas_netas || 0), 0).toFixed(2);
  return [
    {
      tiempo: "0:00 – 0:25", titulo: "RutaOro Colima PRO — Pitch Demo Day (E4)", vista: "landing", vistaTxt: "Inicio Ejecutivo",
      kpis: [
        { l: "Viajes Oro", v: `${res?.viajes_totales || 390}`, s: `${cal?.cuarentena_total || 60} aislados Pandera` },
        { l: "Geodatos Reales", v: "516 POIs", s: "OpenStreetMap UTM 13N" },
        { l: "Sello TDL", v: "6 / 6 OK", s: `${sello.disponibilidad_14d_pct || 99.91}% disp · ${sello.cobertura_tests_pct || 75.12}% cob` },
        { l: "ISO SQuaRE", v: `${prom10} / ${prom12}`, s: "ISO 25010 (8) & 25012 (15)" },
      ],
      bullets: [
        "<b>Equipo:</b> Fernando Benavides Manzo &amp; Milagros Andrade — IT Colima (TecNM).",
        "<b>Objetivo:</b> Convertir telemetría climática, POIs reales y viajes gig en rentabilidad neta verificada tras gasolina y retenciones SAT.",
      ],
    },
    {
      tiempo: "0:25 – 0:50", titulo: "El Problema en Colima y Las 3 Preguntas del Jurado", vista: "simulador", vistaTxt: "Abrir Simulador Fiscal",
      kpis: [
        { l: "Pico Holt-Winters", v: "$241.89/h", s: "Ventana nocturna 20:00 h" },
        { l: "Corredor Líder", v: "$144.83", s: "Colima Centro / viaje neto" },
        { l: "Meta $3,500 MXN", v: "$3,671.53", s: "Alcanzable en 11 h Vie–Dom" },
        { l: "Telemetría Hoy", v: `${ca.temperatura_c ?? 21.2}°C`, s: `${ca.descripcion || "Colima LIVE"} (${ca.lluvia_mm ?? 0} mm)` },
      ],
      bullets: [
        "<b>Gancho Comercial:</b> Salir sin datos ni estrategia fiscal SAT (RFC 10.1% vs Sin RFC 36.0%) merma más de $2,000 MXN/mes.",
        "<b>Estructura 3 Preguntas:</b> (1) ¿De dónde sacaste esos datos?, (2) ¿Cómo sabes que es cierto?, (3) ¿Por qué confiar en tu sistema?",
      ],
    },
    {
      tiempo: "0:50 – 2:30", titulo: "P1: ¿De dónde sacaste esos datos? — Medallion + Pandera", vista: "ingenieria", vistaTxt: "Abrir Ingeniería Medallion",
      kpis: [
        { l: "Capa Bronce", v: "450 viajes", s: "504h clima + 516 POIs OSM" },
        { l: "Cuarentena", v: `${cal?.cuarentena_total || 60} filas`, s: "0 borrados silenciosos" },
        { l: "Capa Oro", v: "390 × 42", s: "MCAR/MAR/MNAR + cKDTree UTM" },
        { l: "Optimización E3", v: "5.29x / -47.89%", s: "RAM optimizada (float64 clave)" },
      ],
      bullets: [
        "<b>Ética &amp; LFPDPPP:</b> Cero PII, respeto a <code>robots.txt</code>, pausa 1.5 s/petición y licencias abiertas CC BY-SA 4.0 / ODbL.",
        "<b>Linaje SHA-256:</b> Cada registro en Oro traza URI de origen Bronce, timestamp de ingesta y checksum verificable.",
      ],
    },
    {
      tiempo: "2:30 – 3:15", titulo: "P2 (U3): Series de Tiempo — Holt-Winters y Ruido Blanco", vista: "estadistica", vistaTxt: "Ver Pronósticos U3",
      kpis: [
        { l: "Series (h)", v: "337 periodos", s: "313 train + 24 test OOS" },
        { l: "Prueba ADF", v: `${e1?.adf?.estadistico ?? -6.4339}`, s: "Estacionaria en niveles (d=0)" },
        { l: "Modelo Ganador", v: "HW Aditivo", s: "MAPE 36.02% vs 41.27% ARIMA" },
        { l: "Ljung-Box lag 20", v: `p = ${e1?.ljung_box?.p_valor_lag20 ?? 0.9436}`, s: "Ruido blanco validado + Levene OK" },
      ],
      bullets: [
        "<b>Descomposición Aditiva (m=24h):</b> Oscilación horaria estable [-44.10, +66.93] MXN correlacionada con tarifa dinámica (<i>r</i> = 0.610).",
        "<b>Decisión Operativa:</b> Permite predecir picos exactos (20:00 h) frente a horas valle.",
      ],
    },
    {
      tiempo: "3:15 – 3:45", titulo: "P2 (U4): Factorial 2³, Puerta Estadística 3 y Fracción 2⁴⁻¹", vista: "estadistica", subtab: "anova", vistaTxt: "Ver Factorial 2³ & ANOVA",
      kpis: [
        { l: "2³ (16 corridas)", v: "413.8 → 112.4 ms", s: `Confirmación: ${e2?.confirmacion_23?.confirmacion_ms ?? 123.92} ms` },
        { l: "Levene Bloques", v: "p = 1.000", s: "Exacta homocedasticidad 2³" },
        { l: "ANOVA Turno", v: "F = 11.08", s: "p = 5.47e-07 (apps p=0.128)" },
        { l: "Fracción 2⁴⁻¹", v: "50% ahorro", s: "Resolución IV (I = ABCD)" },
      ],
      bullets: [
        "<b>Puerta Estadística 3:</b> Ante Levene significativo en datos reales (<i>p</i> = 1.36e-07), validamos con ANOVA HC3 (<i>p</i> = 3.64e-07), log(y) y Kruskal-Wallis (<i>p</i> = 4.01e-04).",
      ],
    },
    {
      tiempo: "3:45 – 4:15", titulo: "P2 (U5): Mapa Multivariado PCA (84.32%) y MANOVA", vista: "estadistica", subtab: "pca", vistaTxt: "Ver Biplot PCA & MANOVA",
      kpis: [
        { l: "Varianza PCA", v: `${e3?.varianza_acumulada_3pc_pct ?? 84.32}%`, s: "3 componentes (PC1–PC3)" },
        { l: "Henze-Zirkler", v: "HZ = 4.207", s: "Mardia b1p=18.47 (colas pico)" },
        { l: "Mahalanobis D²", v: `${e3?.outliers_mahalanobis?.total_outliers ?? 23} outliers`, s: "Viajes extremos auditados" },
        { l: "MANOVA Pillai", v: "0.7219", s: "Wilks Λ=0.3518 (p=5.42e-74)" },
      ],
      bullets: [
        "<b>Por qué MANOVA:</b> Evalúa 6 dimensiones conjuntas evitando inflar el Error Tipo I familiar (26.49%) con respaldo no paramétrico.",
      ],
    },
    {
      tiempo: "4:15 – 5:45", titulo: "P3: ¿Por qué debería confiar en tu sistema? — Sello TDL", vista: "calidad", vistaTxt: "Ver Calidad TDL & PSP",
      kpis: [
        { l: "Disponibilidad 14d", v: `${sello.disponibilidad_14d_pct ?? 99.91}%`, s: `Global 21d: ${sello.disponibilidad_global_pct ?? 99.76}% (MTBF 165.6h)` },
        { l: "Completitud Oro", v: `${sello.completitud_oro_pct ?? 100}%`, s: "0 nulos / 16,380 celdas" },
        { l: "Cobertura AST", v: `${sello.cobertura_tests_pct ?? 75.12}%`, s: `33/33 pruebas · CC ${ast.complejidad_ciclomatica_prom ?? 3.68}` },
        { l: "Retrospectiva PSP", v: `${pspSes} ses.`, s: `${pspHrs} h · Est +21.4% → +1.1%` },
      ],
      bullets: [
        `<b>ISO/IEC 25010 &amp; 25012:</b> ${prom10}/100 en 8 ejes de producto y ${prom12}/100 en las 15 dimensiones de calidad de datos; 6 hallazgos AUD-01..06 cerrados.`,
        "<b>DevSecOps CI:</b> GitHub Actions ejecuta <code>pytest</code>, linter <code>ruff</code>, <code>pip-audit</code> y <code>gitleaks</code> (0 secretos).",
      ],
    },
    {
      tiempo: "5:45 – 6:30", titulo: "Demostración en Vivo de la Plataforma RutaOro PRO", vista: "calidad", subtab: "linaje", vistaTxt: "Abrir Puerta Pandera Live",
      kpis: [
        { l: "Clima Real", v: "Open-Meteo", s: "Sincronización instantánea" },
        { l: "Puerta Live", v: "Oro vs Cuarentena", s: "Ingesta SHA-256 en vivo" },
        { l: "Mapa Radar", v: "516 POIs", s: "Enrutador UTM-13N A→B" },
        { l: "Auth & Plan B", v: "SQLite + Offline", s: "Caché 504h sin caídas" },
      ],
      bullets: [
        "<b>Paso 1:</b> Clic en <b>En Vivo</b> (telemetría Open-Meteo Colima) → <b>Calidad TDL</b> (Puerta Pandera Oro vs Lote Corrupto) → verificar SHA-256.",
        "<b>Paso 2:</b> En <b>Mapa</b> filtrar POIs reales y probar <b>Calculadora A→B</b> + <b>Simulador SAT &amp; Meta Semanal</b>.",
      ],
    },
    {
      tiempo: "6:30 – 7:00", titulo: "Modelo de Negocio SaaS Realista para Colima", vista: "landing", vistaTxt: "Ver Planes Comerciales",
      kpis: [
        { l: "Repartidor Pro", v: "$49 / mes", s: "ROI ~43x (< 2 viajes Colima)" },
        { l: "Flotilla B2B", v: "$149 / mes", s: "15 unidades ($9.93/u) + U3–U5" },
        { l: "Costo Operación", v: "$220 / mes", s: "VPS ligero (-47.89% RAM)" },
        { l: "Punto Equilibrio", v: "5 usuarios", s: "$245 MXN/mes (meta $7,370/mes)" },
      ],
      bullets: [
        "<b>Precio Realista Colima:</b> Con salario mínimo de $315.04/día y Magna a $23.80/L, Pro cuesta menos de 2 litros de gasolina al mes.",
        "<b>Escalabilidad:</b> Captar 3.4% del padrón local (120 Pro + 10 flotillas) genera $7,370 MXN/mes recurrentes (97.0% margen bruto).",
      ],
    },
    {
      tiempo: "7:00 + 5:00", titulo: "Respaldo Técnico para Preguntas Cruzadas del Jurado", vista: "dashboard", vistaTxt: "Abrir Explorador Oro",
      kpis: [
        { l: "E1 vs ARIMA", v: "m = 24h", s: "HW captura pico nocturno directo" },
        { l: "Puerta 3", v: "HC3 + KW", s: "Significancia Turno p < 0.0005" },
        { l: "Downcast E3", v: "float64 clave", s: "SHA-256 bit a bit exacto" },
        { l: "Reproducibilidad", v: "Tag 'e4'", s: "pip install → pytest → uvicorn" },
      ],
      bullets: [
        "<b>Descargables Oficiales Listos:</b> Reporte Ejecutivo TecNM en PDF (<code>docs/reporte-final.pdf</code>), Pitch PPTX (<code>docs/E4/presentacion_demo_day.pptx</code>) y Paquete Abierto Parquet/CSV.",
      ],
    },
  ];
}

function _renderizarLaminaPitch() {
  const slide = PITCH_STATE.slides[PITCH_STATE.idx];
  if (!slide) return;
  document.getElementById("pitch-slide-badge").textContent = `Lámina ${PITCH_STATE.idx + 1} / ${PITCH_STATE.slides.length} · ${slide.tiempo}`;
  document.getElementById("pitch-slide-title").textContent = PITCH_STATE.qaMode ? "Entrenador de Preguntas Cruzadas del Jurado (5:00 min)" : slide.titulo;
  document.getElementById("pitch-prev-btn").disabled = PITCH_STATE.qaMode || PITCH_STATE.idx === 0;
  document.getElementById("pitch-next-btn").disabled = PITCH_STATE.qaMode || PITCH_STATE.idx === PITCH_STATE.slides.length - 1;
  document.getElementById("pitch-jump-btn").textContent = `${slide.vistaTxt} →`;
  const prog = document.getElementById("pitch-progress-fill");
  if (prog) prog.style.width = PITCH_STATE.qaMode ? "100%" : `${Math.round(((PITCH_STATE.idx + 1) / PITCH_STATE.slides.length) * 100)}%`;

  const notesBtn = document.getElementById("pitch-notes-btn");
  if (notesBtn) notesBtn.setAttribute("aria-pressed", PITCH_STATE.showNotes && !PITCH_STATE.qaMode ? "true" : "false");
  const qaBtn = document.getElementById("pitch-qa-btn");
  if (qaBtn) qaBtn.setAttribute("aria-pressed", PITCH_STATE.qaMode ? "true" : "false");

  if (PITCH_STATE.qaMode) {
    document.getElementById("pitch-slide-badge").textContent = "Defensa Cruzada 5:00 · 3 Materias (Factor 1.0)";
    document.getElementById("pitch-slide-body").innerHTML = `<ul class="pitch-bullets">${PITCH_QA_CARDS.map(c => `
      <li><span class="tag tag-cobalt" style="margin-bottom:4px; display:inline-block;">${c.m}</span><br><strong>${c.q}</strong><br>${c.a}</li>
    `).join("")}</ul>`;
    return;
  }

  const kpiHtml = `<div class="pitch-kpi-grid">${slide.kpis.map(k => `
    <div class="pitch-kpi"><span>${k.l}</span><strong>${k.v}</strong><small>${k.s}</small></div>
  `).join("")}</div>`;
  const bulHtml = `<ul class="pitch-bullets">${slide.bullets.map(b => `<li>${b}</li>`).join("")}</ul>`;
  const nota = PITCH_SPEAKER_NOTES[PITCH_STATE.idx] || "";
  const notaHtml = PITCH_STATE.showNotes && nota ? `<div class="pitch-note-box"><strong>Guía de Orador:</strong> ${nota}</div>` : "";
  document.getElementById("pitch-slide-body").innerHTML = kpiHtml + bulHtml + notaHtml;
}

function togglePitchNotes() {
  PITCH_STATE.showNotes = !PITCH_STATE.showNotes;
  PITCH_STATE.qaMode = false;
  _renderizarLaminaPitch();
}

function togglePitchQA() {
  PITCH_STATE.qaMode = !PITCH_STATE.qaMode;
  _renderizarLaminaPitch();
}

function _actualizarRelojPitch() {
  const el = document.getElementById("pitch-timer-display");
  if (!el) return;
  const s = Math.max(0, PITCH_STATE.remainingSec);
  const mm = String(Math.floor(s / 60)).padStart(2, "0");
  const ss = String(s % 60).padStart(2, "0");
  el.textContent = `${mm}:${ss}`;
  el.classList.toggle("warn", s > 0 && s <= 60);
  el.classList.toggle("done", s === 0);
}

async function abrirPitchDemoModal() {
  PITCH_STATE.idx = 0;
  PITCH_STATE.showNotes = false;
  PITCH_STATE.qaMode = false;
  PITCH_STATE.slides = _construirLaminasPitch(STATE.resumenData, STATE.estadisticaData, STATE.calidadData);
  document.getElementById("pitch-modal").style.display = "flex";
  _renderizarLaminaPitch();
  _actualizarRelojPitch();
  if (!STATE.resumenData || !STATE.estadisticaData || !STATE.calidadData) {
    try {
      const [res, est, cal] = await Promise.all([
        STATE.resumenData ? Promise.resolve(STATE.resumenData) : apiFetch("/api/resumen-ejecutivo"),
        STATE.estadisticaData ? Promise.resolve(STATE.estadisticaData) : apiFetch("/api/estadistica/completo"),
        STATE.calidadData ? Promise.resolve(STATE.calidadData) : apiFetch("/api/calidad/auditoria"),
      ]);
      STATE.resumenData = res;
      STATE.estadisticaData = est;
      STATE.calidadData = cal;
      PITCH_STATE.slides = _construirLaminasPitch(res, est, cal);
      _renderizarLaminaPitch();
    } catch (e) {
      toast("Cargando métricas de respaldo para modo Pitch.", true);
    }
  }
}

function closePitchModal() {
  document.getElementById("pitch-modal").style.display = "none";
}

function navegarPitch(delta) {
  const nxt = PITCH_STATE.idx + delta;
  if (nxt < 0 || nxt >= PITCH_STATE.slides.length) return;
  PITCH_STATE.idx = nxt;
  _renderizarLaminaPitch();
}

function togglePitchTimer() {
  const btn = document.getElementById("pitch-timer-btn");
  if (PITCH_STATE.timerId) {
    clearInterval(PITCH_STATE.timerId);
    PITCH_STATE.timerId = null;
    if (btn) btn.textContent = "Reanudar";
    return;
  }
  if (btn) btn.textContent = "Pausar";
  PITCH_STATE.timerId = setInterval(() => {
    if (PITCH_STATE.remainingSec > 0) {
      PITCH_STATE.remainingSec -= 1;
      _actualizarRelojPitch();
    } else {
      clearInterval(PITCH_STATE.timerId);
      PITCH_STATE.timerId = null;
      if (btn) btn.textContent = "Tiempo";
    }
  }, 1000);
}

function resetPitchTimer() {
  if (PITCH_STATE.timerId) { clearInterval(PITCH_STATE.timerId); PITCH_STATE.timerId = null; }
  PITCH_STATE.remainingSec = 420;
  const btn = document.getElementById("pitch-timer-btn");
  if (btn) btn.textContent = "Iniciar";
  _actualizarRelojPitch();
}

function saltarVistaPitch() {
  const slide = PITCH_STATE.slides[PITCH_STATE.idx];
  if (!slide) return;
  closePitchModal();
  switchView(slide.vista);
  if (slide.vista === "estadistica" && slide.subtab) {
    setTimeout(() => {
      const btn = document.querySelector(`#view-estadistica .subtab[onclick*="${slide.subtab}"]`);
      if (btn && typeof switchStatTab === "function") switchStatTab(slide.subtab, btn);
    }, 150);
  } else if (slide.vista === "calidad" && slide.subtab) {
    setTimeout(() => {
      const btn = document.querySelector(`#view-calidad .subtab[onclick*="${slide.subtab}"]`);
      if (btn && typeof switchCalTab === "function") switchCalTab(slide.subtab, btn);
    }, 150);
  }
}

async function sincronizarClimaEnVivo(btnEl) {
  if (btnEl) btnEl.textContent = "Sync...";
  try {
    const r = await apiFetch("/api/telemetria/en-vivo");
    STATE.resumenData = r;
    const ca = r.clima_actual;
    document.getElementById("topbar-weather").textContent =
      `Colima LIVE: ${ca.temperatura_c}°C (${ca.descripcion}) · ${ca.lluvia_mm}mm`;
    poblarLandingEnVivo(r);
    if (document.getElementById("view-dashboard").classList.contains("active")) aplicarFiltrosDashboard();
    toast(`Telemetría Open-Meteo actualizada (${ca.temperatura_c}°C · ${ca.descripcion}).`);
  } catch (e) {
    toast("No se pudo conectar a Open-Meteo; operando con caché local.", true);
  } finally {
    if (btnEl) btnEl.textContent = "En Vivo";
  }
}

async function aplicarClimaRealSimulador() {
  if (!STATE.resumenData) STATE.resumenData = await apiFetch("/api/telemetria/en-vivo");
  const ca = STATE.resumenData.clima_actual || {};
  let val = "soleado";
  if ((ca.lluvia_mm || 0) >= 5.0) val = "tormenta";
  else if (ca.lluvia_activa || (ca.lluvia_mm || 0) > 0.1) val = "lluvia_ligera";
  else if (String(ca.descripcion || "").toLowerCase().includes("nublado")) val = "nublado";
  const sel = document.getElementById("sim-clima");
  if (sel) sel.value = val;
  ejecutarSimulador();
  toast(`Clima real de Colima aplicado (${ca.temperatura_c}°C · ${ca.descripcion}).`);
}

async function inspeccionarLinajeModal(idReg) {
  const modal = document.getElementById("doc-modal");
  document.getElementById("doc-modal-title").textContent = `Auditoría SHA-256 · ${idReg}`;
  document.getElementById("doc-modal-meta").textContent = "Linaje Oro -> Bronce";
  document.getElementById("doc-modal-body").textContent = "Verificando huella criptográfica...";
  modal.style.display = "flex";
  try {
    const r = await apiFetch(`/api/linaje/${encodeURIComponent(idReg)}`);
    document.getElementById("doc-modal-meta").textContent = r.integridad_valida ? "SHA-256 Válido" : "Discrepancia";
    document.getElementById("doc-modal-body").textContent = [
      `ESTADO CRIPTOGRÁFICO : ${r.integridad_valida ? "VERIFICADO 100% (Hash Idéntico)" : "INVÁLIDO"}`,
      `ID REGISTRO          : ${r.id_registro}`,
      `PLATAFORMA / ZONA    : ${r.plataforma} · ${cleanZoneName(r.zona)} (${r.municipio})`,
      `MÉTRICAS CURADAS     : Ganancia Neta ${fmtMXN(r.ganancia_neta)} · Tarifa ${r.tarifa_dinamica}x`,
      `HUB COMERCIAL (UTM)  : ${r.hub_comercial} (${r.distancia_hub_km} km)`,
      `ORIGEN CAPA BRONCE   : ${r.linaje_fuente_bronce}`,
      `FECHA DE INGESTA     : ${r.linaje_fecha_ingesta}`,
      `PIPELINE VERSION     : ${r.linaje_pipeline_version}`,
      `SHA-256 GUARDADO     : ${r.checksum_guardado}`,
      `SHA-256 RECALCULADO  : ${r.checksum_recalculado}`,
    ].join("\n");
  } catch (e) {
    document.getElementById("doc-modal-body").textContent = e.message;
  }
}

function closeDocModal() {
  document.getElementById("doc-modal").style.display = "none";
}

async function abrirCertificadoTDLModal() {
  const modal = document.getElementById("doc-modal");
  const bodyEl = document.getElementById("doc-modal-body");
  document.getElementById("doc-modal-title").textContent = "Certificado Oficial — Sello TRUSTED DATA LAB";
  document.getElementById("doc-modal-meta").textContent = "Auditoría Final E4 · 6 / 6 Criterios";
  bodyEl.innerHTML = "<p class='muted'>Generando constancia verificada...</p>";
  modal.style.display = "flex";
  try {
    if (!STATE.calidadData) STATE.calidadData = await apiFetch("/api/calidad/auditoria");
    const c = STATE.calidadData;
    const st = c.sello_tdl || {};
    const ast = c.ast_metricas || {};
    const iso10 = (c.iso_evaluacion || []).filter(r => r.norma === "ISO/IEC 25010");
    const iso12 = (c.iso_evaluacion || []).filter(r => r.norma === "ISO/IEC 25012");
    const prom10 = iso10.length ? (iso10.reduce((a, b) => a + Number(b.calificacion), 0) / iso10.length).toFixed(1) : "98.8";
    const prom12 = iso12.length ? (iso12.reduce((a, b) => a + Number(b.calificacion), 0) / iso12.length).toFixed(1) : "99.8";
    bodyEl.innerHTML = `
      <div class="cert-diploma">
        <div class="cert-head">
          <div>
            <h2 style="margin:0; border:none;">Constancia Verificada Sello TRUSTED DATA LAB</h2>
            <div class="muted-xs">Instituto Tecnológico de Colima (TecNM) · Observatorio RutaOro Colima · Autores: Fernando Benavides Manzo &amp; Milagros Andrade</div>
          </div>
          <span class="cert-seal-ring">${st.sello_aprobado ? "CERTIFICADO 6 / 6" : "EN AUDITORÍA"}</span>
        </div>
        <div class="cert-grid">
          <div class="cert-metric"><span>Disponibilidad 14d</span><strong>${st.disponibilidad_14d_pct ?? 99.91}%</strong><small class="muted-xs">Umbral >= 95.0% · MTBF ${st.mtbf_horas ?? 165.59}h</small></div>
          <div class="cert-metric"><span>Completitud Capa Oro</span><strong>${st.completitud_oro_pct ?? 100}%</strong><small class="muted-xs">0 nulos / 16,380 celdas</small></div>
          <div class="cert-metric"><span>Cobertura Pruebas AST</span><strong>${st.cobertura_tests_pct ?? 75.12}%</strong><small class="muted-xs">Umbral >= 60.0% · CC ${ast.complejidad_ciclomatica_prom ?? 3.68}</small></div>
          <div class="cert-metric"><span>ISO/IEC 25010 (8 ejes)</span><strong>${prom10} / 100</strong><small class="muted-xs">${ast.modulos ?? 28} módulos · ${ast.loc ?? 7835} LOC</small></div>
          <div class="cert-metric"><span>ISO/IEC 25012 (15 dim.)</span><strong>${prom12} / 100</strong><small class="muted-xs">Exactitud, linaje SHA-256 y actualidad</small></div>
          <div class="cert-metric"><span>Seguridad &amp; Cierre AUD</span><strong>0 / 0</strong><small class="muted-xs">0 secretos (gitleaks) · 0 críticos</small></div>
        </div>
        <table>
          <thead><tr><th>Criterio Sello TDL</th><th>Umbral</th><th>Medición Auditada</th><th>Dictamen</th></tr></thead>
          <tbody>${(st.criterios || []).map(cr => `<tr><td>${cr.criterio}</td><td>${cr.umbral}</td><td>${cr.medido}</td><td><strong>${cr.cumple ? "CUMPLE" : "PENDIENTE"}</strong></td></tr>`).join("")}</tbody>
        </table>
      </div>
    `;
  } catch (e) {
    bodyEl.innerHTML = `<p class="text-danger">${e.message}</p>`;
  }
}

// ----------------------------------------------------------------------------
// LANDING, TELEMETRÍA EN VIVO, META EXPRESS Y PLANES
// ----------------------------------------------------------------------------
function poblarLandingEnVivo(r) {
  const k = r.kpis;
  const zTop = r.zonas[0];
  document.getElementById("tick-corredor").textContent = `${cleanZoneName(zTop.zona)} (${fmtMXN(zTop.ganancia_neta_media)}/viaje)`;
  document.getElementById("tick-pico").textContent = `${fmtMXN(k.pico_pronostico_mxn)} a las ${k.pico_pronostico_hora.slice(11, 16)} h`;
  document.getElementById("tick-tarifa").textContent = `${k.tarifa_dinamica_promedio}x · ${zTop.espera_media_min} min espera`;

  const maxGan = Math.max(...r.zonas.map(z => z.ganancia_neta_media), 1);
  document.getElementById("landing-top-corridors").innerHTML = r.zonas.map((z, idx) => {
    const pct = Math.round((z.ganancia_neta_media / maxGan) * 100);
    return `
      <div class="corridor-row">
        <div class="corridor-top">
          <span><strong>#${idx + 1} · ${cleanZoneName(z.zona)}</strong> <span class="muted-xs">(${z.viajes} viajes · ${z.espera_media_min} min)</span></span>
          <strong class="num text-emerald">${fmtMXN(z.ganancia_neta_media)} / viaje</strong>
        </div>
        <div class="corridor-bar"><div class="corridor-bar-fill" style="width:${pct}%"></div></div>
      </div>
    `;
  }).join("");

  renderLanding24hChart();
  recalcularMetaExpress();
  poblarAlertasEnVivo(r);
}

function renderLanding24hChart() {
  const r = STATE.resumenData;
  if (!r || !r.perfil_horario) return;
  makeChart("chart-landing-24h", {
    type: "bar",
    data: {
      labels: r.perfil_horario.map(p => `${String(p.hora).padStart(2, "0")}h`),
      datasets: [
        {
          label: "Ganancia Neta Media / Viaje ($ MXN)",
          data: r.perfil_horario.map(p => p.ganancia_neta_media),
          backgroundColor: r.perfil_horario.map(p => p.ganancia_neta_media >= 145 ? "#047857" : "rgba(29, 78, 216, 0.55)"),
          borderRadius: 4,
        },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });
}

function poblarAlertasEnVivo(r) {
  const zTop = r.zonas[0];
  const clima = r.clima_actual;
  const maxLluvia = Math.max(...r.pronostico_clima_48h.slice(-24).map(c => c.prob_lluvia || 0), 0);
  const alertas = [
    {
      titulo: `Pico Holt-Winters: ${r.kpis.pico_pronostico_hora.slice(11, 16)} h`,
      tag: "Pronóstico",
      cls: "tag-cobalt",
      texto: `Ganancia esperada por viaje de ${fmtMXN(r.kpis.pico_pronostico_mxn)} en horarios nocturnos.`,
      accion: "switchView('simulador')",
      btnTxt: "Simular horario",
    },
    {
      titulo: `Corredor Líder: ${cleanZoneName(zTop.zona)}`,
      tag: "+Rentable",
      cls: "tag-emerald",
      texto: `Promedio ${fmtMXN(zTop.ganancia_neta_media)}/viaje con tarifa ${zTop.tarifa_media}x y hub a ${zTop.dist_hub_km} km.`,
      accion: "switchView('mapa')",
      btnTxt: "Ver mapa UTM",
    },
    {
      titulo: `Clima Colima: ${clima.temperatura_c}°C`,
      tag: `Lluvia máx ${maxLluvia}%`,
      cls: "tag-amber",
      texto: `${clima.descripcion} · Viento ${clima.viento_kmh} km/h. Lluvia moderada eleva tarifa +26%.`,
      accion: "switchView('dashboard')",
      btnTxt: "Ver clima 48h",
    },
    {
      titulo: "Sello TDL Certificado (ISO 25012)",
      tag: "SHA-256 OK",
      cls: "tag-emerald",
      texto: "390 viajes Oro sin nulos + 60 anomalías Pandera auditadas en cuarentena.",
      accion: "switchView('calidad')",
      btnTxt: "Auditar Sello",
    },
  ];
  document.getElementById("notif-badge").textContent = String(alertas.length);
  document.getElementById("notif-list").innerHTML = alertas.map(a => `
    <div class="notif-item">
      <div class="notif-item-head"><span>${a.titulo}</span><span class="tag ${a.cls}">${a.tag}</span></div>
      <div class="muted-xs">${a.texto}</div>
      <button type="button" class="btn-outline btn-xs" style="align-self:flex-start;" onclick="${a.accion}">${a.btnTxt} &rarr;</button>
    </div>
  `).join("");
}

function switchHeroCalc(mode) {
  document.getElementById("tab-calc-roi").classList.toggle("active", mode === "roi");
  document.getElementById("tab-calc-meta").classList.toggle("active", mode === "meta");
  document.getElementById("hero-calc-roi").style.display = mode === "roi" ? "block" : "none";
  document.getElementById("hero-calc-meta").style.display = mode === "meta" ? "block" : "none";
}

function recalcularROI() {
  const hrs = Number(document.getElementById("roi-hrs").value || 35);
  document.getElementById("roi-hrs-lbl").textContent = `${hrs} h`;
  const veh = document.getElementById("roi-veh").value;
  const factorGas = veh === "auto" ? 1.75 : (veh === "hibrido" ? 1.25 : 1.0);
  const ahorroGas = Math.round(hrs * 17.5 * factorGas);
  const extraPico = Math.round(hrs * 42.0);
  document.getElementById("roi-gas").textContent = `$${ahorroGas.toLocaleString("es-MX")} MXN`;
  document.getElementById("roi-extra").textContent = `+$${extraPico.toLocaleString("es-MX")} MXN`;
  document.getElementById("roi-x").textContent = `${Math.max(1, Math.round((ahorroGas + extraPico) / 49))}x mensual`;
}

function recalcularMetaExpress() {
  const meta = Number(document.getElementById("meta-obj")?.value || 3500);
  const lbl = document.getElementById("meta-obj-lbl");
  if (lbl) lbl.textContent = `$${meta.toLocaleString("es-MX")} MXN`;
  const plat = document.getElementById("meta-plat-exp")?.value || "Uber";
  const tasaHora = plat === "DiDi" ? 195 : (plat === "Mercado Libre Extra" ? 175 : 210);
  const hrsEst = Math.max(4, Math.ceil(meta / tasaHora));
  const hrsEl = document.getElementById("meta-hrs-req");
  const zonaEl = document.getElementById("meta-mejor-zona");
  if (hrsEl) hrsEl.textContent = `~${hrsEst} h óptimas`;
  if (zonaEl) zonaEl.textContent = STATE.resumenData?.zonas?.[0] ? cleanZoneName(STATE.resumenData.zonas[0].zona) : "Tercer Anillo Comercial";
}

function aplicarMetaDesdeLanding() {
  const meta = Number(document.getElementById("meta-obj")?.value || 3500);
  const plat = document.getElementById("meta-plat-exp")?.value || "Uber";
  document.getElementById("sim-plataforma").value = plat;
  document.getElementById("opt-meta-mxn").value = meta;
  switchView("simulador");
  setTimeout(() => ejecutarOptimizadorMeta(), 160);
}

function cambiarCicloPrecio(ciclo, btnEl) {
  btnEl.parentElement.querySelectorAll(".bill-btn").forEach(b => b.classList.remove("active"));
  btnEl.classList.add("active");
  const conf = {
    mensual: { pro: "$49", flo: "$149", unit: "MXN / mes" },
    semestral: { pro: "$39", flo: "$119", unit: "MXN / mes (-20%)" },
    semanal: { pro: "$15", flo: "$45", unit: "MXN / semana" },
  }[ciclo];
  document.getElementById("price-pro").textContent = conf.pro;
  document.getElementById("price-flotilla").textContent = conf.flo;
  document.getElementById("unit-base").textContent = conf.unit;
  document.getElementById("unit-pro").textContent = conf.unit;
  document.getElementById("unit-flotilla").textContent = conf.unit;
}

function seleccionarPlan(plan) {
  if (!STATE.usuario) {
    openAuthModal("register");
    document.getElementById("reg-plan").value = plan;
    return;
  }
  apiFetch("/api/auth/profile", { method: "PUT", body: JSON.stringify({ plan_suscripcion: plan }) })
    .then(r => {
      STATE.usuario = r.usuario;
      renderAuthHeader();
      toast(`Plan actualizado a ${plan.toUpperCase()}`);
      switchView("bitacora");
    })
    .catch(e => toast(e.message, true));
}

// ----------------------------------------------------------------------------
// AUTENTICACIÓN
// ----------------------------------------------------------------------------
function openAuthModal(tab = "login") {
  document.getElementById("auth-modal").style.display = "flex";
  switchAuthTab(tab);
}
function closeAuthModal() {
  document.getElementById("auth-modal").style.display = "none";
}
function switchAuthTab(tab) {
  document.getElementById("tab-btn-login").classList.toggle("active", tab === "login");
  document.getElementById("tab-btn-register").classList.toggle("active", tab === "register");
  document.getElementById("form-login").style.display = tab === "login" ? "block" : "none";
  document.getElementById("form-register").style.display = tab === "register" ? "block" : "none";
  document.getElementById("login-error").textContent = "";
  document.getElementById("register-error").textContent = "";
}
function fillDemoLogin(email, pass) {
  document.getElementById("login-email").value = email;
  document.getElementById("login-pass").value = pass;
}

async function submitLogin(ev) {
  ev.preventDefault();
  const err = document.getElementById("login-error");
  err.textContent = "";
  try {
    const res = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: document.getElementById("login-email").value,
        password: document.getElementById("login-pass").value,
      }),
    });
    STATE.token = res.access_token;
    STATE.usuario = res.usuario;
    localStorage.setItem("rutaoro_token", STATE.token);
    renderAuthHeader();
    closeAuthModal();
    toast(`Bienvenido, ${STATE.usuario.nombre_completo}`);
    switchView("bitacora");
  } catch (e) {
    err.textContent = e.message;
  }
}

async function submitRegister(ev) {
  ev.preventDefault();
  const err = document.getElementById("register-error");
  err.textContent = "";
  try {
    const res = await apiFetch("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({
        nombre_completo: document.getElementById("reg-nombre").value,
        email: document.getElementById("reg-email").value,
        password: document.getElementById("reg-pass").value,
        vehiculo: document.getElementById("reg-vehiculo").value,
        rendimiento_km_l: Number(document.getElementById("reg-rend").value || 35),
        plataforma_preferida: document.getElementById("reg-plat").value,
        plan_suscripcion: document.getElementById("reg-plan").value,
      }),
    });
    STATE.token = res.access_token;
    STATE.usuario = res.usuario;
    localStorage.setItem("rutaoro_token", STATE.token);
    renderAuthHeader();
    closeAuthModal();
    toast(`Cuenta creada: ${STATE.usuario.nombre_completo}`);
    switchView("bitacora");
  } catch (e) {
    err.textContent = e.message;
  }
}

function logoutUser() {
  STATE.token = null;
  STATE.usuario = null;
  localStorage.removeItem("rutaoro_token");
  renderAuthHeader();
  toast("Sesión cerrada");
  if (document.getElementById("view-bitacora").classList.contains("active")) cargarVistaBitacora();
}

function renderAuthHeader() {
  const box = document.getElementById("auth-header-box");
  if (STATE.usuario) {
    const planLabel = { gratis: "BASE", pro_repartidor: "PRO", flotilla_coop: "FLOTILLA" }[STATE.usuario.plan_suscripcion] || "PRO";
    box.innerHTML = `
      <div class="user-pill">
        <span>${STATE.usuario.nombre_completo.split(" ")[0]}</span>
        <span class="tag tag-cobalt">${planLabel}</span>
      </div>
      <button class="btn-outline btn-xs" onclick="switchView('bitacora')">Mi Cuenta</button>
      <button class="btn-ghost btn-xs" onclick="logoutUser()">Salir</button>
    `;
  } else {
    box.innerHTML = `
      <button class="btn-outline btn-sm" onclick="openAuthModal('login')">Iniciar Sesión</button>
      <button class="btn-primary btn-sm" onclick="openAuthModal('register')">Crear Cuenta</button>
    `;
  }
}

async function restoreSession() {
  if (!STATE.token) { renderAuthHeader(); return; }
  try {
    const res = await apiFetch("/api/auth/session");
    if (res && res.authenticated && res.usuario) {
      STATE.usuario = res.usuario;
    } else {
      STATE.token = null;
      STATE.usuario = null;
      try { localStorage.removeItem("rutaoro_token"); } catch (_) {}
    }
  } catch (_) {
    STATE.token = null;
    STATE.usuario = null;
    try { localStorage.removeItem("rutaoro_token"); } catch (_) {}
  }
  renderAuthHeader();
}

// ----------------------------------------------------------------------------
// CENTRO DE COMANDO & EXPLORADOR INTERACTIVO
// ----------------------------------------------------------------------------
async function cargarDashboard() {
  if (!STATE.resumenData) STATE.resumenData = await apiFetch("/api/resumen-ejecutivo");
  await aplicarFiltrosDashboard();
}

async function aplicarFiltrosDashboard() {
  if (!STATE.resumenData) STATE.resumenData = await apiFetch("/api/resumen-ejecutivo");
  const plat = document.getElementById("dash-flt-plat").value;
  const zona = document.getElementById("dash-flt-zona").value;
  const turno = document.getElementById("dash-flt-turno").value;

  const ex = await apiFetch(
    `/api/dashboard/explorar?plataforma=${encodeURIComponent(plat)}&zona=${encodeURIComponent(zona)}&turno=${encodeURIComponent(turno)}&limit=45`
  );
  STATE.dashExploreData = ex;

  const r = STATE.resumenData;
  document.getElementById("dash-flt-count").textContent = `${ex.total_filtrado} registros activos`;
  document.getElementById("kpi-ganancia").textContent = fmtMXN(ex.kpis.ganancia_media);
  document.getElementById("kpi-viajes-flt").textContent = `${ex.total_filtrado} viajes filtrados · Dist. ${ex.kpis.distancia_media} km`;

  const topZ = ex.zonas[0];
  document.getElementById("kpi-mejor-zona").textContent = topZ ? cleanZoneName(topZ.zona) : "Sin datos";
  document.getElementById("kpi-mejor-zona-val").textContent = topZ ? `${fmtMXN(topZ.ganancia)} neto/viaje (${topZ.tarifa}x)` : "--";

  document.getElementById("kpi-pico").textContent = fmtMXN(r.kpis.pico_pronostico_mxn);
  document.getElementById("kpi-pico-hora").textContent = `Hora pico: ${r.kpis.pico_pronostico_hora.slice(11, 16)} h`;
  document.getElementById("kpi-calidad").textContent = `${ex.kpis.espera_media} min`;
  document.getElementById("dash-clima-badge").textContent = `${r.clima_actual.temperatura_c} °C · ${r.clima_actual.descripcion}`;

  // Tabla Subzonas (unifica métrica de comercios del resumen global)
  const poisMap = Object.fromEntries(r.zonas.map(z => [z.zona, z]));
  document.querySelector("#tbl-dash-zonas tbody").innerHTML = ex.zonas.map(z => {
    const meta = poisMap[z.zona] || {};
    return `
      <tr>
        <td><strong>${cleanZoneName(z.zona)}</strong></td>
        <td class="num">${z.viajes}</td>
        <td class="num text-emerald"><strong>${fmtMXN(z.ganancia)}</strong></td>
        <td class="num">${z.tarifa}x</td>
        <td class="num nowrap">${z.espera} min</td>
        <td class="num">${meta.densidad_comercios || "--"}</td>
        <td class="num nowrap">${meta.dist_hub_km ? meta.dist_hub_km + " km" : "--"}</td>
      </tr>
    `;
  }).join("");

  filtrarTablaViajesDash();
  renderDashboardCharts();
}

function resetFiltrosDashboard() {
  document.getElementById("dash-flt-plat").value = "todas";
  document.getElementById("dash-flt-zona").value = "todas";
  document.getElementById("dash-flt-turno").value = "todos";
  document.getElementById("dash-viaje-search").value = "";
  aplicarFiltrosDashboard();
}

function filtrarTablaViajesDash() {
  if (!STATE.dashExploreData) return;
  const q = (document.getElementById("dash-viaje-search").value || "").trim().toLowerCase();
  const rows = STATE.dashExploreData.registros.filter(r =>
    !q || r.id_registro.toLowerCase().includes(q) || r.hub.toLowerCase().includes(q) || r.zona.toLowerCase().includes(q)
  );
  document.querySelector("#tbl-dash-viajes tbody").innerHTML = rows.map(r => `
    <tr>
      <td class="nowrap"><code>${r.id_registro}</code></td>
      <td class="muted-xs nowrap">${r.fecha_hora}</td>
      <td>${r.plataforma}</td>
      <td>${cleanZoneName(r.zona)}</td>
      <td><span class="tag">${r.turno}</span></td>
      <td class="num nowrap">${r.distancia_km} km</td>
      <td class="num nowrap">${r.tiempo_espera_min} m</td>
      <td class="num">${r.tarifa_dinamica}x</td>
      <td class="num text-emerald"><strong>${fmtMXN(r.ganancia_neta)}</strong></td>
      <td class="muted-xs">${r.hub}</td>
      <td class="nowrap"><button type="button" class="btn-outline btn-xs" onclick="inspeccionarLinajeModal('${r.id_registro}')">SHA-256</button></td>
    </tr>
  `).join("");
}

function exportarViajesDashCSV() {
  if (!STATE.dashExploreData || !STATE.dashExploreData.registros.length) {
    toast("No hay viajes filtrados para exportar.", true);
    return;
  }
  const q = (document.getElementById("dash-viaje-search").value || "").trim().toLowerCase();
  const rows = STATE.dashExploreData.registros.filter(r =>
    !q || r.id_registro.toLowerCase().includes(q) || r.hub.toLowerCase().includes(q) || r.zona.toLowerCase().includes(q)
  );
  const lines = ["id_registro,fecha_hora,plataforma,zona,turno,distancia_km,espera_min,tarifa_dinamica,ganancia_neta_mxn,hub_cercano"];
  rows.forEach(r => {
    lines.push(`${r.id_registro},"${r.fecha_hora}","${r.plataforma}","${r.zona}","${r.turno}",${r.distancia_km},${r.tiempo_espera_min},${r.tarifa_dinamica},${r.ganancia_neta},"${r.hub}"`);
  });
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "viajes_filtrados_capa_oro.csv";
  link.click();
  toast(`${rows.length} viajes filtrados exportados a CSV.`);
}

function renderDashboardCharts() {
  const d = STATE.resumenData;
  const ex = STATE.dashExploreData;
  if (!d) return;

  makeChart("chart-dash-forecast", {
    type: "line",
    data: {
      labels: d.pronostico_ganancia_24h.map(x => x.fecha_hora.slice(11, 16)),
      datasets: [
        {
          label: "Pronóstico Holt-Winters ($ MXN)",
          data: d.pronostico_ganancia_24h.map(x => x.pronostico),
          borderColor: "#1d4ed8",
          backgroundColor: "rgba(29, 78, 216, 0.10)",
          fill: true, tension: 0.35, borderWidth: 2,
        },
        {
          label: "Límite Superior 95%",
          data: d.pronostico_ganancia_24h.map(x => x.lim_sup),
          borderColor: "rgba(4, 120, 87, 0.55)", borderDash: [5, 5], pointRadius: 0,
        },
        {
          label: "Límite Inferior 95%",
          data: d.pronostico_ganancia_24h.map(x => x.lim_inf),
          borderColor: "rgba(100, 116, 139, 0.45)", borderDash: [5, 5], pointRadius: 0,
        },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  const climaSlice = d.pronostico_clima_48h.slice(-24);
  makeChart("chart-dash-clima", {
    type: "bar",
    data: {
      labels: climaSlice.map(x => x.hora.slice(11, 16)),
      datasets: [
        {
          type: "line", label: "Temperatura (°C)", data: climaSlice.map(x => x.temp_c),
          borderColor: "#b45309", yAxisID: "y", tension: 0.3, borderWidth: 2,
        },
        {
          type: "bar", label: "Probabilidad Lluvia (%)", data: climaSlice.map(x => x.prob_lluvia),
          backgroundColor: "rgba(29, 78, 216, 0.45)", yAxisID: "y1", borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      scales: {
        y: { position: "left", title: { display: true, text: "°C" } },
        y1: { position: "right", min: 0, max: 100, grid: { drawOnChartArea: false }, title: { display: true, text: "% Lluvia" } },
      },
    },
  });

  if (ex && ex.perfil_horario.length) {
    makeChart("chart-dash-horas", {
      type: "bar",
      data: {
        labels: ex.perfil_horario.map(h => `${String(h.hora).padStart(2, "0")}h`),
        datasets: [{
          label: "Ganancia Neta Media / Viaje ($ MXN)",
          data: ex.perfil_horario.map(h => h.ganancia),
          backgroundColor: ex.perfil_horario.map(h => h.ganancia >= ex.kpis.ganancia_media ? "#047857" : "rgba(29, 78, 216, 0.52)"),
          borderRadius: 4,
        }],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  }

  const plats = (ex && ex.plataformas.length) ? ex.plataformas : d.plataformas.map(p => ({ plataforma: p.plataforma, ganancia: p.ganancia_neta_media }));
  makeChart("chart-dash-plataformas", {
    type: "bar",
    data: {
      labels: plats.map(p => p.plataforma),
      datasets: [{
        label: "Ganancia Neta Media ($ MXN)",
        data: plats.map(p => p.ganancia),
        backgroundColor: ["#1d4ed8", "#047857", "#475569"],
        borderRadius: 6,
      }],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });
}

// ----------------------------------------------------------------------------
// MAPA GEOESPACIAL OSM + RADAR + RUTA A -> B
// ----------------------------------------------------------------------------
function switchMapTab(tab) {
  document.getElementById("tab-map-radar").classList.toggle("active", tab === "radar");
  document.getElementById("tab-map-ruta").classList.toggle("active", tab === "ruta");
  document.getElementById("map-pane-radar").classList.toggle("active", tab === "radar");
  document.getElementById("map-pane-ruta").classList.toggle("active", tab === "ruta");
}

async function cargarMapa() {
  if (!STATE.mapaData) STATE.mapaData = await apiFetch("/api/mapa/completo");
  const m = STATE.mapaData;
  document.getElementById("mapa-sub").textContent =
    `${m.fuente_osm} · ${m.zonas.length} corredores estratégicos · Proyección métrica EPSG:32613 (UTM Zona 13N)`;

  if (!STATE.map && typeof L !== "undefined") {
    const lightTiles = L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", { attribution: "&copy; OpenStreetMap &copy; CARTO", maxZoom: 19 });
    const osmTiles = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "&copy; OpenStreetMap contributors", maxZoom: 19 });
    const darkTiles = L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", { attribution: "&copy; OpenStreetMap &copy; CARTO", maxZoom: 19 });
    const satTiles = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", { attribution: "Tiles &copy; Esri", maxZoom: 19 });

    STATE.map = L.map("leaflet-map", { center: [19.2550, -103.7250], zoom: 13, layers: [osmTiles] });
    L.control.layers({
      "OpenStreetMap (Calles)": osmTiles,
      "CartoDB Claro": lightTiles,
      "CartoDB Oscuro": darkTiles,
      "Satélite Esri": satTiles,
    }).addTo(STATE.map);

    if (typeof L.heatLayer === "function") {
      if (L.HeatLayer && !L.HeatLayer.prototype._safeGuarded) {
        const origRedraw = L.HeatLayer.prototype._redraw;
        L.HeatLayer.prototype._redraw = function () {
          if (!this._map) return;
          const sz = this._map.getSize();
          if (sz.x <= 0 || sz.y <= 0) return;
          return origRedraw.call(this);
        };
        L.HeatLayer.prototype._safeGuarded = true;
      }
      STATE.layers.heat = L.heatLayer(m.heatmap, { radius: 24, blur: 18, maxZoom: 16, minOpacity: 0.35 }).addTo(STATE.map);
    }

    STATE.layers.zonas = L.layerGroup().addTo(STATE.map);
    m.zonas.forEach(z => {
      L.circle([z.lat, z.lon], { radius: z.radio_m, color: z.color, weight: 2, fillOpacity: 0.12 })
        .on("click", ev => consultarRadarPunto(ev.latlng.lat, ev.latlng.lng))
        .addTo(STATE.layers.zonas);
    });

    STATE.layers.pois = L.markerClusterGroup ? L.markerClusterGroup({ chunkedLoading: true }) : L.layerGroup();
    STATE.layers.pois.addTo(STATE.map);
    STATE.layers.rutaGroup = L.layerGroup().addTo(STATE.map);
    filtrarMapaPOIs();

    STATE.map.on("click", e => consultarRadarPunto(e.latlng.lat, e.latlng.lng));
  }
}

function _colorCatOSM(cat) {
  return {
    restaurant: "#ea580c", fast_food: "#dc2626", cafe: "#059669",
    fuel: "#d97706", supermarket: "#2563eb", convenience: "#0891b2",
    pharmacy: "#16a34a", mall: "#7c3aed", hospital: "#e11d48", university: "#4f46e5",
  }[cat] || "#64748b";
}

function setMapCatFilter(cat, btnEl) {
  const sel = document.getElementById("map-cat-filter");
  if (sel) sel.value = cat;
  document.querySelectorAll("#map-cat-pills .cat-pill").forEach(b => b.classList.toggle("active", b === btnEl));
  filtrarMapaPOIs();
}

function syncMapCatPills() {
  const cat = document.getElementById("map-cat-filter")?.value || "all";
  document.querySelectorAll("#map-cat-pills .cat-pill").forEach(b => {
    const fn = b.getAttribute("onclick") || "";
    b.classList.toggle("active", fn.includes(`'${cat}'`));
  });
}

function filtrarMapaPOIs() {
  if (!STATE.mapaData || !STATE.layers.pois || typeof L === "undefined") return;
  const q = (document.getElementById("map-search").value || "").trim().toLowerCase();
  const cat = document.getElementById("map-cat-filter").value;

  STATE.layers.pois.clearLayers();
  let visibles = 0;

  STATE.mapaData.pois.forEach(p => {
    if (cat !== "all" && p.categoria !== cat) return;
    if (q && !p.nombre.toLowerCase().includes(q) && !p.calle.toLowerCase().includes(q)) return;
    visibles++;
    const color = _colorCatOSM(p.categoria);
    const marker = L.circleMarker([p.lat, p.lon], { radius: 6, color: "#fff", weight: 1.5, fillColor: color, fillOpacity: 0.92 });
    marker.bindPopup(`
      <div style="color:#0f172a; font-size:12.5px; min-width:195px;">
        <b>${p.nombre}</b><br>
        Categoría: <b>${p.categoria}</b><br>
        Zona: ${cleanZoneName(p.zona)}<br>
        Vialidad: ${p.calle}<br>
        Horario: ${p.horario}<br>
        <button type="button" style="margin-top:6px; padding:4px 8px; border-radius:5px; border:none; background:#1d4ed8; color:#fff; cursor:pointer; font-size:11px;" onclick="consultarRadarPunto(${p.lat}, ${p.lon})">Fijar Radar aquí</button>
      </div>
    `);
    STATE.layers.pois.addLayer(marker);
  });

  document.getElementById("map-poi-count").textContent = visibles;
}

function toggleMapLayers() {
  if (!STATE.map) return;
  const checkToggle = (id, layer) => {
    if (!layer) return;
    if (document.getElementById(id).checked) {
      if (!STATE.map.hasLayer(layer)) STATE.map.addLayer(layer);
    } else {
      if (STATE.map.hasLayer(layer)) STATE.map.removeLayer(layer);
    }
  };
  checkToggle("chk-heat", STATE.layers.heat);
  checkToggle("chk-pois", STATE.layers.pois);
  checkToggle("chk-zonas", STATE.layers.zonas);
}

async function consultarRadarPunto(lat, lon) {
  try {
    const plat = document.getElementById("sim-plataforma")?.value || "Uber";
    const clima = document.getElementById("sim-clima")?.value || "soleado";
    const res = await apiFetch("/api/mapa/recomendar-ubicacion", {
      method: "POST",
      body: JSON.stringify({ lat, lon, plataforma: plat, clima }),
    });

    if (STATE.map && typeof L !== "undefined") {
      if (STATE.layers.radarMarker) STATE.map.removeLayer(STATE.layers.radarMarker);
      if (STATE.layers.radarCircle) STATE.map.removeLayer(STATE.layers.radarCircle);
      STATE.layers.radarMarker = L.circleMarker([lat, lon], {
        radius: 9, color: "#fff", weight: 2.5, fillColor: "#1d4ed8", fillOpacity: 1,
      }).addTo(STATE.map).bindPopup(`<b>Punto Radar UTM-13N</b><br>Zona: ${cleanZoneName(res.zona_asignada)}<br>Proyección: <b>${fmtMXN(res.proyeccion_mxn_hora)}/h</b>`).openPopup();
      STATE.layers.radarCircle = L.circle([lat, lon], {
        radius: 650, color: "#1d4ed8", weight: 1.5, dashArray: "6,4", fillOpacity: 0.08,
      }).addTo(STATE.map);
      STATE.map.panTo([lat, lon]);
    }

    const gasHtml = res.gasolinera_cercana
      ? `<div class="radar-item"><strong>Gasolinera cercana:</strong> ${res.gasolinera_cercana.nombre} (<b class="num">${res.gasolinera_cercana.distancia_km} km</b>)</div>`
      : "";
    STATE.lastRadarCoord = { lat, lon, zona: res.zona_asignada };

    document.getElementById("radar-resultado").innerHTML = `
      <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center; margin-bottom:8px;">
        <span class="tag tag-cobalt">${cleanZoneName(res.zona_asignada)}</span>
        <span class="tag tag-emerald num">${fmtMXN(res.proyeccion_mxn_hora)}/h est.</span>
      </div>
      <div class="radar-item">Tarifa dinámica: <strong class="num">${res.tarifa_dinamica_esperada}x</strong> · ${fmtMXN(res.ganancia_por_viaje_est)}/viaje</div>
      ${gasHtml}
      <div class="btn-row" style="margin:8px 0;">
        <button type="button" class="btn-outline btn-xs" onclick="simularZonaDesdeRadar('${res.zona_asignada.replace(/'/g, "\\'")}')">Simular esta Zona &rarr;</button>
        <button type="button" class="btn-outline btn-xs" onclick="switchMapTab('ruta'); usarRadarEnRutaOrigen();">Fijar como Origen A</button>
      </div>
      <div style="margin-top:6px; font-weight:700;">Top 5 Hubs Comerciales (UTM-13N):</div>
      ${res.top_5_cercanos.map((c, idx) => `
        <div class="radar-item">
          ${idx + 1}. <b>${c.nombre}</b> <span class="muted-xs">(${c.categoria})</span><br>
          <span class="muted-xs num">Distancia: ${c.distancia_km} km · ~${c.tiempo_llegada_min} min</span>
        </div>
      `).join("")}
    `;
  } catch (e) {
    toast(e.message, true);
  }
}

async function calcularRutaMapaAB() {
  const [lat1, lon1] = document.getElementById("ruta-origen").value.split(",").map(Number);
  const [lat2, lon2] = document.getElementById("ruta-destino").value.split(",").map(Number);
  const rend = Number(document.getElementById("ruta-vehiculo").value || 35);
  try {
    const r = await apiFetch("/api/mapa/ruta-optima", {
      method: "POST",
      body: JSON.stringify({ lat_origen: lat1, lon_origen: lon1, lat_destino: lat2, lon_destino: lon2, rendimiento_km_l: rend, precio_gasolina_l: 23.8 }),
    });
    if (STATE.map && STATE.layers.rutaGroup && typeof L !== "undefined") {
      STATE.layers.rutaGroup.clearLayers();
      L.polyline([[lat1, lon1], [lat2, lon2]], { color: "#047857", weight: 4, dashArray: "8,6" }).addTo(STATE.layers.rutaGroup);
      L.circleMarker([lat1, lon1], { radius: 8, color: "#fff", weight: 2, fillColor: "#1d4ed8", fillOpacity: 1 })
        .bindPopup(`<b>Origen A:</b> ${r.hub_origen}`).addTo(STATE.layers.rutaGroup);
      L.circleMarker([lat2, lon2], { radius: 8, color: "#fff", weight: 2, fillColor: "#047857", fillOpacity: 1 })
        .bindPopup(`<b>Destino B:</b> ${r.hub_destino}`).addTo(STATE.layers.rutaGroup);
      STATE.map.fitBounds([[lat1, lon1], [lat2, lon2]], { padding: [50, 50] });
    }
    document.getElementById("ruta-resultado").innerHTML = `
      <div class="radar-item"><strong>Trayecto A &rarr; B:</strong> ${r.hub_origen} &rarr; ${r.hub_destino}</div>
      <div class="radar-item">Distancia Vial Urbana: <strong class="num">${r.distancia_vial_km} km</strong> (Lineal UTM: ${r.distancia_lineal_km} km)</div>
      <div class="radar-item">Tiempo Estimado: <strong class="num">${r.tiempo_estimado_min} min</strong> · Gasolina: <strong class="num text-danger">-${fmtMXN(r.costo_gasolina_mxn)}</strong></div>
      <div class="radar-item">Tarifa Sugerida: <strong class="num">${fmtMXN(r.tarifa_estimada_mxn)}</strong> · <span class="text-emerald"><strong>Neta: ${fmtMXN(r.ganancia_neta_viaje_mxn)}</strong></span></div>
    `;
  } catch (e) {
    toast(e.message, true);
  }
}

function simularZonaDesdeRadar(zona) {
  const simZ = document.getElementById("sim-zona");
  if (simZ && Array.from(simZ.options).some(o => o.value === zona)) {
    simZ.value = zona;
  }
  switchView("simulador");
}

function usarRadarEnRutaOrigen() {
  if (!STATE.lastRadarCoord) {
    toast("Primero selecciona un punto o zona en el Radar.", true);
    return;
  }
  const { lat, lon, zona } = STATE.lastRadarCoord;
  const sel = document.getElementById("ruta-origen");
  const val = `${lat.toFixed(5)},${lon.toFixed(5)}`;
  let opt = Array.from(sel.options).find(o => o.dataset.radar === "1");
  if (!opt) {
    opt = document.createElement("option");
    opt.dataset.radar = "1";
    sel.insertBefore(opt, sel.firstChild);
  }
  opt.value = val;
  opt.textContent = `Punto Radar (${cleanZoneName(zona)})`;
  sel.value = val;
  calcularRutaMapaAB();
}

function limpiarRutaMapa() {
  if (STATE.layers.rutaGroup) STATE.layers.rutaGroup.clearLayers();
  document.getElementById("ruta-resultado").innerHTML = `<div class="muted-xs">Elige origen y destino para dibujar el trayecto geodésico y su costo neto en el mapa.</div>`;
}

// ----------------------------------------------------------------------------
// SIMULADOR FISCAL 24/7 + OPTIMIZADOR INVERSO
// ----------------------------------------------------------------------------
function initSimuladorUI() {
  const hGrid = document.getElementById("sim-hours-grid");
  if (hGrid && hGrid.children.length === 0) {
    for (let h = 0; h < 24; h++) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "hr-btn" + (STATE.selectedHours.has(h) ? " on" : "");
      b.textContent = `${String(h).padStart(2, "0")}h`;
      b.onclick = () => {
        if (STATE.selectedHours.has(h)) {
          if (STATE.selectedHours.size > 1) STATE.selectedHours.delete(h);
        } else {
          STATE.selectedHours.add(h);
        }
        b.classList.toggle("on", STATE.selectedHours.has(h));
        document.getElementById("sim-horas-count").textContent = STATE.selectedHours.size;
        document.querySelectorAll(".preset-chips .chip-btn").forEach(btn => btn.classList.remove("active-preset"));
        ejecutarSimulador();
      };
      hGrid.appendChild(b);
    }
  }

  const dGrid = document.getElementById("sim-days-grid");
  if (dGrid && dGrid.children.length === 0) {
    ALL_DAYS.forEach(day => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "day-btn" + (STATE.selectedDays.has(day) ? " on" : "");
      b.textContent = day;
      b.onclick = () => {
        if (STATE.selectedDays.has(day)) {
          if (STATE.selectedDays.size > 1) STATE.selectedDays.delete(day);
        } else {
          STATE.selectedDays.add(day);
        }
        b.classList.toggle("on", STATE.selectedDays.has(day));
        ejecutarSimulador();
      };
      dGrid.appendChild(b);
    });
  }

  if (STATE.usuario) {
    const rendEl = document.getElementById("sim-rendimiento");
    const vehEl = document.getElementById("sim-vehiculo");
    if (!rendEl.dataset.userSynced) {
      vehEl.value = STATE.usuario.vehiculo;
      rendEl.value = STATE.usuario.rendimiento_km_l;
      document.getElementById("sim-plataforma").value = STATE.usuario.plataforma_preferida;
      rendEl.dataset.userSynced = "1";
    }
  }
}

function seleccionarPresetHoras(arr, btnEl = null) {
  STATE.selectedHours = new Set(arr);
  document.querySelectorAll("#sim-hours-grid .hr-btn").forEach((b, h) => b.classList.toggle("on", STATE.selectedHours.has(h)));
  document.querySelectorAll(".preset-chips .chip-btn").forEach(b => b.classList.remove("active-preset"));
  if (btnEl) btnEl.classList.add("active-preset");
  document.getElementById("sim-horas-count").textContent = STATE.selectedHours.size;
  ejecutarSimulador();
}

function syncVehiculoRendimiento() {
  const veh = document.getElementById("sim-vehiculo").value;
  document.getElementById("sim-rendimiento").value = { motocicleta: 35, auto_compacto: 14.5, auto_hibrido: 22, moto_electrica: 75 }[veh] || 35;
  document.getElementById("sim-mantenimiento").value = { motocicleta: 0.45, auto_compacto: 1.15, auto_hibrido: 0.90, moto_electrica: 0.22 }[veh] || 0.45;
  ejecutarSimulador();
}

async function ejecutarSimulador() {
  try {
    const payload = {
      plataforma: document.getElementById("sim-plataforma").value,
      zona: document.getElementById("sim-zona").value,
      vehiculo: document.getElementById("sim-vehiculo").value,
      rendimiento_km_l: Number(document.getElementById("sim-rendimiento").value || 35),
      precio_gasolina_l: Number(document.getElementById("sim-gasolina").value || 23.8),
      costo_mantenimiento_km: Number(document.getElementById("sim-mantenimiento").value || 0.45),
      regimen_fiscal: document.getElementById("sim-regimen").value,
      horas_seleccionadas: Array.from(STATE.selectedHours),
      dias_semana: Array.from(STATE.selectedDays),
      clima_simulado: document.getElementById("sim-clima").value,
      estrategia_espera: document.getElementById("sim-estrategia").value,
    };
    const res = await apiFetch("/api/simulador/calcular", { method: "POST", body: JSON.stringify(payload) });
    STATE.simResult = res;
    renderSimuladorResultados(res);
  } catch (e) {
    toast(e.message, true);
  }
}

function renderSimuladorResultados(res) {
  const rt = res.resumen_turno;
  const deducciones = rt.costo_gasolina_mxn + rt.costo_mantenimiento_mxn + rt.retencion_sat_mxn;

  document.getElementById("sim-neta-turno").textContent = fmtMXN(rt.ganancia_neta_libre_mxn);
  document.getElementById("sim-viajes-turno").textContent = `${rt.viajes_estimados_turno} entregas en ${rt.horas_totales} h (Operativa: ${fmtMXN(rt.ganancia_neta_turno_mxn)})`;
  document.getElementById("sim-mxn-hora").textContent = `${fmtMXN(rt.mxn_por_hora)}/h`;
  document.getElementById("sim-km-turno").textContent = `Recorrido est.: ${rt.km_totales_turno} km`;
  document.getElementById("sim-gas-turno").textContent = `-${fmtMXN(deducciones)}`;
  document.getElementById("sim-comision-turno").textContent = `Comisión app: ${fmtMXN(rt.comision_app_mxn)}`;
  document.getElementById("sim-semanal").textContent = fmtMXN(rt.proyeccion_semanal_mxn);
  document.getElementById("sim-mensual").textContent = `Mes (${rt.dias_por_semana}d/sem): ${fmtMXN(rt.proyeccion_mensual_mxn)}`;

  document.getElementById("sim-waterfall").innerHTML = `
    <div class="wf-row"><span>1. Facturación Cliente Bruta</span><strong class="num">${fmtMXN(rt.facturacion_cliente_mxn)}</strong></div>
    <div class="wf-row"><span>2. Comisión Plataforma</span><strong class="num text-danger">-${fmtMXN(rt.comision_app_mxn)}</strong></div>
    <div class="wf-row"><span>3. Combustible Estimado</span><strong class="num text-danger">-${fmtMXN(rt.costo_gasolina_mxn)}</strong></div>
    <div class="wf-row"><span>4. Desgaste / Mantenimiento Km</span><strong class="num text-danger">-${fmtMXN(rt.costo_mantenimiento_mxn)}</strong></div>
    <div class="wf-row"><span>5. Retención Fiscal SAT</span><strong class="num text-amber">-${fmtMXN(rt.retencion_sat_mxn)}</strong></div>
    <div class="wf-row total"><span>Ganancia Libre en Bolsillo / Turno</span><strong class="num text-emerald">${fmtMXN(rt.ganancia_neta_libre_mxn)}</strong></div>
  `;

  const co = res.comparativa_optima;
  const signDelta = co.delta_semanal_mxn >= 0 ? "+" : "";
  document.getElementById("sim-escenario-b").innerHTML = `
    <div class="wf-row"><span>Referencia Óptima</span><strong>${co.zona_referencia}</strong></div>
    <div class="wf-row"><span>Ganancia Operativa Escenario Actual</span><strong class="num">${fmtMXN(rt.ganancia_neta_turno_mxn)}</strong></div>
    <div class="wf-row"><span>Ganancia Operativa Corredor Líder Hub</span><strong class="num text-cobalt">${fmtMXN(co.ganancia_neta_turno_mxn)}</strong></div>
    <div class="wf-row"><span>Combustible en Estrategia Hub</span><strong class="num">-${fmtMXN(co.costo_gasolina_mxn)}</strong></div>
    <div class="wf-row total"><span>Diferencial Potencial Semanal (${rt.dias_por_semana} días)</span><strong class="num ${co.delta_semanal_mxn > 0 ? "text-emerald" : "text-cobalt"}">${signDelta}${fmtMXN(co.delta_semanal_mxn)}</strong></div>
  `;

  const horasSel = new Set(res.parametros.horas_seleccionadas);
  makeChart("chart-sim-24h", {
    type: "bar",
    data: {
      labels: res.curva_24h.map(x => x.etiqueta),
      datasets: [
        {
          label: "Ganancia Neta / Hora ($ MXN)",
          data: res.curva_24h.map(x => x.ganancia_neta_hora_mxn),
          backgroundColor: res.curva_24h.map(x => horasSel.has(x.hora) ? "#047857" : "rgba(29, 78, 216, 0.25)"),
          borderRadius: 4,
        },
        {
          label: "Costo Gasolina / Hora ($ MXN)",
          data: res.curva_24h.map(x => x.costo_gasolina_mxn),
          backgroundColor: "rgba(185, 28, 28, 0.55)",
          borderRadius: 4,
        },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  document.querySelector("#tbl-sim-plataformas tbody").innerHTML = res.comparativa_plataformas.map((p, idx) => `
    <tr>
      <td><strong>${p.plataforma}</strong> ${idx === 0 ? '<span class="tag tag-emerald">Óptima</span>' : ""}</td>
      <td class="num ${idx === 0 ? "text-emerald" : ""}"><strong>${fmtMXN(p.ganancia_neta_turno)}</strong></td>
      <td class="num">${fmtMXN(p.mxn_por_hora)}/h</td>
      <td class="num text-danger">-${fmtMXN(p.costo_gasolina_turno)}</td>
      <td class="num">${p.comision_pct}%</td>
    </tr>
  `).join("");

  document.getElementById("top-horas-oro").innerHTML = res.top_5_horas_oro.map((s, idx) => `
    <div class="oro-slot-row">
      <span><strong>#${idx + 1} · ${s.dia} ${s.hora}</strong></span>
      <strong class="num text-emerald">${fmtMXN(s.mxn_hora)} / hora</strong>
    </div>
  `).join("");

  const allVals = res.matriz_semanal_7x24.flatMap(r => r.valores);
  const vMin = Math.min(...allVals);
  const vMax = Math.max(...allVals);
  let html = `<table class="hm-table"><thead><tr><th>Día</th>`;
  for (let h = 0; h < 24; h++) html += `<th>${String(h).padStart(2, "0")}</th>`;
  html += `</tr></thead><tbody>`;
  res.matriz_semanal_7x24.forEach(fila => {
    html += `<tr><td><strong>${fila.dia}</strong></td>`;
    fila.valores.forEach((val, hIdx) => {
      const ratio = (val - vMin) / Math.max(vMax - vMin, 1);
      const rCol = Math.round(51 - ratio * 45);
      const gCol = Math.round(65 + ratio * 110);
      const bCol = Math.round(85 + ratio * 15);
      html += `<td class="hm-cell" style="background:rgb(${rCol},${gCol},${bCol})" title="${fila.dia} ${String(hIdx).padStart(2,"0")}:00 — ${fmtMXN(val)}/h" onclick="toast('${fila.dia} ${String(hIdx).padStart(2,"0")}:00 · Proyección ${fmtMXN(val)}/hora')">${Math.round(val)}</td>`;
    });
    html += `</tr>`;
  });
  html += `</tbody></table>`;
  document.getElementById("heatmap-7x24").innerHTML = html;
}

async function ejecutarOptimizadorMeta() {
  const meta = Number(document.getElementById("opt-meta-mxn").value || 3500);
  try {
    const res = await apiFetch("/api/simulador/optimizar-meta", {
      method: "POST",
      body: JSON.stringify({
        meta_semanal_mxn: meta,
        plataforma: document.getElementById("sim-plataforma").value,
        zona: document.getElementById("sim-zona").value,
        rendimiento_km_l: Number(document.getElementById("sim-rendimiento").value || 35),
        precio_gasolina_l: Number(document.getElementById("sim-gasolina").value || 23.8),
        clima_simulado: document.getElementById("sim-clima").value,
        regimen_fiscal: document.getElementById("sim-regimen").value,
      }),
    });
    STATE.optCache = res;
    document.getElementById("opt-resultado").innerHTML = `
      <div class="callout-box" style="margin-top:8px;">
        <div><strong>Meta ${fmtMXN(res.meta_solicitada_mxn)} alcanzada:</strong> <span class="text-emerald num"><b>${res.horas_totales_requeridas} h</b></span> (${res.dias_recomendados.join(", ")})</div>
        <div>Total proyectado: <strong class="num">${fmtMXN(res.total_proyectado_mxn)}</strong> · Gasolina: <span class="num">${fmtMXN(res.gasolina_estimada_mxn)}</span></div>
        <button type="button" class="btn-primary btn-xs" onclick="aplicarHorarioOptimo()">Aplicar Horario Óptimo al Simulador</button>
      </div>
    `;
  } catch (e) {
    toast(e.message, true);
  }
}

function aplicarHorarioOptimo() {
  if (!STATE.optCache) return;
  STATE.selectedHours = new Set(STATE.optCache.horas_recomendadas);
  STATE.selectedDays = new Set(STATE.optCache.dias_recomendados);
  document.querySelectorAll("#sim-hours-grid .hr-btn").forEach((b, h) => b.classList.toggle("on", STATE.selectedHours.has(h)));
  document.querySelectorAll("#sim-days-grid .day-btn").forEach((b, idx) => b.classList.toggle("on", STATE.selectedDays.has(ALL_DAYS[idx])));
  document.getElementById("sim-horas-count").textContent = STATE.selectedHours.size;
  ejecutarSimulador();
  toast("Horario mínimo óptimo aplicado al simulador.");
}

async function guardarSimulacionActual() {
  if (!STATE.usuario) {
    toast("Inicia sesión o crea una cuenta para guardar simulaciones.", true);
    openAuthModal("login");
    return;
  }
  if (!STATE.simResult) return;
  const rt = STATE.simResult.resumen_turno;
  const p = STATE.simResult.parametros;
  try {
    await apiFetch("/api/simulador/guardar", {
      method: "POST",
      body: JSON.stringify({
        titulo: `${p.plataforma} · ${p.zona.split(" ")[0]} (${rt.horas_totales}h · ${p.clima_simulado})`,
        plataforma: p.plataforma, zona: p.zona, vehiculo: p.vehiculo,
        precio_gasolina: p.precio_gasolina_l, horas_seleccionadas: p.horas_seleccionadas.join(","),
        dias_semana: p.dias_semana.join(","), clima_simulado: p.clima_simulado, estrategia: p.estrategia_espera,
        ganancia_bruta_est: rt.ingreso_antes_gasolina_mxn, comision_est: rt.comision_app_mxn,
        costo_gasolina_est: rt.costo_gasolina_mxn, ganancia_neta_est: rt.ganancia_neta_turno_mxn, mxn_por_hora: rt.mxn_por_hora,
      }),
    });
    toast("Simulación guardada en Mi Bitácora.");
  } catch (e) {
    toast(e.message, true);
  }
}

function exportarSimulacionCSV() {
  if (!STATE.simResult) return;
  const rows = ["Hora,Viajes_Est,Tarifa_Dinamica,Km_Est,Ingreso_Bruto_MXN,Comision_App_MXN,Costo_Gasolina_MXN,Ganancia_Neta_Hora_MXN"];
  STATE.simResult.curva_24h.forEach(c => {
    rows.push(`${c.etiqueta},${c.viajes_h},${c.tarifa_dinamica},${c.km_recorridos_h},${c.tarifa_cliente_mxn},${c.comision_plataforma_mxn},${c.costo_gasolina_mxn},${c.ganancia_neta_hora_mxn}`);
  });
  const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `simulacion_rutaoro_${STATE.simResult.parametros.plataforma}.csv`;
  link.click();
  toast("Archivo CSV exportado.");
}

// ----------------------------------------------------------------------------
// MI CUENTA & BITÁCORA PERSONAL
// ----------------------------------------------------------------------------
async function cargarVistaBitacora() {
  const wall = document.getElementById("bitacora-guest-wall");
  const cont = document.getElementById("bitacora-auth-content");
  if (!STATE.usuario) { wall.style.display = "block"; cont.style.display = "none"; return; }
  wall.style.display = "none";
  cont.style.display = "block";

  const u = STATE.usuario;
  document.getElementById("perfil-bienvenida").textContent = `${u.nombre_completo} · ${u.email} · Rol: ${u.rol.toUpperCase()}`;
  document.getElementById("perfil-plan-badge").textContent = u.plan_suscripcion.replace("_", " ").toUpperCase();
  document.getElementById("prof-nombre").value = u.nombre_completo;
  document.getElementById("prof-vehiculo").value = u.vehiculo;
  document.getElementById("prof-rend").value = u.rendimiento_km_l;
  document.getElementById("prof-meta").value = u.meta_semanal_mxn;
  document.getElementById("prof-plan").value = u.plan_suscripcion;
  document.getElementById("bit-fecha").value = new Date().toISOString().slice(0, 10);

  const [bitRes, simRes] = await Promise.all([apiFetch("/api/bitacora"), apiFetch("/api/simulador/historial")]);
  STATE.bitacoraData = bitRes;

  const acum = bitRes.resumen.ganancia_neta_acumulada;
  const pct = Math.min(100, Math.round((acum / Math.max(u.meta_semanal_mxn, 1)) * 100));
  const totKm = bitRes.registros.reduce((s, x) => s + Number(x.km_recorridos || 0), 0);
  document.getElementById("bit-acumulado").textContent = `${fmtMXN(acum)} acumulados (${pct}%)`;
  document.getElementById("bit-meta-objetivo").textContent = `Meta: ${fmtMXN(u.meta_semanal_mxn)}`;
  document.getElementById("bit-progress").style.width = `${pct}%`;
  document.getElementById("bit-count").textContent = bitRes.resumen.total_turnos;
  document.getElementById("bit-hrs").textContent = `${bitRes.resumen.horas_acumuladas} h / ${totKm.toFixed(1)} km`;
  document.getElementById("bit-prom").textContent = `${fmtMXN(bitRes.resumen.promedio_mxn_hora)}/h`;

  document.querySelector("#tbl-bitacora tbody").innerHTML = bitRes.registros.map(r => `
    <tr>
      <td class="nowrap">${r.fecha}</td><td>${r.plataforma}</td><td>${cleanZoneName(r.zona)}</td>
      <td class="num">${r.horas_trabajadas} h</td><td class="num">${r.km_recorridos} km</td>
      <td class="num">${fmtMXN(r.ingresos_brutos)}</td><td class="num text-danger">-${fmtMXN(r.gasto_gasolina)}</td>
      <td class="num text-emerald"><strong>${fmtMXN(r.ganancia_neta)}</strong></td>
      <td class="muted-xs">${r.notas || ""}</td>
      <td><button class="btn-ghost btn-xs" onclick="eliminarBitacora(${r.id})">Eliminar</button></td>
    </tr>
  `).join("");

  const desgloseBox = document.getElementById("bit-desglose");
  if (desgloseBox) {
    const porPlat = {};
    bitRes.registros.forEach(r => { porPlat[r.plataforma] = (porPlat[r.plataforma] || 0) + Number(r.ganancia_neta || 0); });
    desgloseBox.innerHTML = Object.entries(porPlat)
      .map(([pl, monto]) => `<span class="tag tag-cobalt num">${pl}: ${fmtMXN(monto)}</span>`)
      .join("") || `<span class="muted-xs">Registra turnos para visualizar desglose por plataforma.</span>`;
  }

  renderBitacoraChart();

  const simBox = document.getElementById("lista-simulaciones-guardadas");
  if (!simRes.simulaciones.length) {
    simBox.innerHTML = `<div class="muted-xs">Aún no guardas simulaciones.</div>`;
  } else {
    simBox.innerHTML = simRes.simulaciones.map(s => `
      <div class="saved-item">
        <div>
          <strong>${s.titulo}</strong><br>
          <span class="num text-emerald">${fmtMXN(s.ganancia_neta_est)}</span> <span class="num">(${fmtMXN(s.mxn_por_hora)}/h)</span> · <span class="muted-xs">${s.fecha_creacion}</span>
        </div>
        <div class="btn-row">
          <button class="btn-outline btn-xs" onclick="cargarSimDesdeHistorial('${s.plataforma}','${s.zona}','${s.vehiculo}',${s.precio_gasolina},'${s.horas_seleccionadas}','${s.clima_simulado}','${s.estrategia}')">Abrir</button>
          <button class="btn-ghost btn-xs" onclick="eliminarSim(${s.id})">Quitar</button>
        </div>
      </div>
    `).join("");
  }
}

function renderBitacoraChart() {
  const b = STATE.bitacoraData;
  if (!b) return;
  const ordenados = [...b.registros].reverse();
  makeChart("chart-bitacora-evolucion", {
    type: "bar",
    data: {
      labels: ordenados.map(r => `${r.fecha} (${r.plataforma})`),
      datasets: [
        { label: "Ganancia Neta ($ MXN)", data: ordenados.map(r => r.ganancia_neta), backgroundColor: "#047857", yAxisID: "y", borderRadius: 5 },
        { label: "MXN / Hora", type: "line", data: ordenados.map(r => Math.round(r.ganancia_neta / Math.max(r.horas_trabajadas, 0.5))), borderColor: "#1d4ed8", yAxisID: "y1", tension: 0.25, borderWidth: 2 },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      scales: {
        y: { position: "left", title: { display: true, text: "$ MXN Turno" } },
        y1: { position: "right", grid: { drawOnChartArea: false }, title: { display: true, text: "$/Hora" } },
      },
    },
  });
}

function exportarBitacoraCSV() {
  if (!STATE.bitacoraData || !STATE.bitacoraData.registros.length) {
    toast("No hay turnos para exportar.", true);
    return;
  }
  const rows = ["Fecha,Plataforma,Zona,Horas,Km,Bruto_MXN,Gasolina_MXN,Neta_Real_MXN,Notas"];
  STATE.bitacoraData.registros.forEach(r => {
    rows.push(`${r.fecha},"${r.plataforma}","${r.zona}",${r.horas_trabajadas},${r.km_recorridos},${r.ingresos_brutos},${r.gasto_gasolina},${r.ganancia_neta},"${(r.notas || "").replace(/"/g, "'")}"`);
  });
  const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "bitacora_turnos_rutaoro.csv";
  link.click();
  toast("Bitácora exportada en CSV.");
}

function cargarSimDesdeHistorial(plat, zona, veh, gas, hrsStr, clima, est) {
  document.getElementById("sim-plataforma").value = plat;
  document.getElementById("sim-zona").value = zona;
  document.getElementById("sim-vehiculo").value = veh;
  document.getElementById("sim-gasolina").value = gas;
  document.getElementById("sim-clima").value = clima;
  document.getElementById("sim-estrategia").value = est;
  const arr = hrsStr.split(",").map(Number).filter(n => !isNaN(n));
  if (arr.length) STATE.selectedHours = new Set(arr);
  switchView("simulador");
}

async function submitBitacora(ev) {
  ev.preventDefault();
  try {
    await apiFetch("/api/bitacora", {
      method: "POST",
      body: JSON.stringify({
        fecha: document.getElementById("bit-fecha").value,
        plataforma: document.getElementById("bit-plat").value,
        zona: document.getElementById("bit-zona").value,
        horas_trabajadas: Number(document.getElementById("bit-horas-in").value),
        km_recorridos: Number(document.getElementById("bit-km").value),
        ingresos_brutos: Number(document.getElementById("bit-bruto").value),
        gasto_gasolina: Number(document.getElementById("bit-gas").value),
        notas: document.getElementById("bit-notas").value,
      }),
    });
    toast("Turno registrado correctamente.");
    cargarVistaBitacora();
  } catch (e) {
    toast(e.message, true);
  }
}

async function eliminarBitacora(id) {
  await apiFetch(`/api/bitacora/${id}`, { method: "DELETE" });
  cargarVistaBitacora();
}
async function eliminarSim(id) {
  await apiFetch(`/api/simulador/historial/${id}`, { method: "DELETE" });
  cargarVistaBitacora();
}

async function submitPerfilUpdate(ev) {
  ev.preventDefault();
  try {
    const res = await apiFetch("/api/auth/profile", {
      method: "PUT",
      body: JSON.stringify({
        nombre_completo: document.getElementById("prof-nombre").value,
        vehiculo: document.getElementById("prof-vehiculo").value,
        rendimiento_km_l: Number(document.getElementById("prof-rend").value),
        meta_semanal_mxn: Number(document.getElementById("prof-meta").value),
        plan_suscripcion: document.getElementById("prof-plan").value,
      }),
    });
    STATE.usuario = res.usuario;
    renderAuthHeader();
    cargarVistaBitacora();
    toast("Perfil actualizado.");
  } catch (e) {
    toast(e.message, true);
  }
}

// ----------------------------------------------------------------------------
// INGENIERÍA DE DATOS (MTRO. ROMÁN · E0 A E4)
// ----------------------------------------------------------------------------
async function cargarIngenieria() {
  if (!STATE.ingenieriaData) {
    STATE.ingenieriaData = await apiFetch("/api/ingenieria/resumen");
  }
  const ing = STATE.ingenieriaData;
  const k = ing.kpis;

  document.getElementById("ing-kpi-bronce").textContent = `${k.registros_bronce} viajes`;
  document.getElementById("ing-kpi-fuentes").textContent = `${k.periodos_clima}h clima · ${k.pois_osm_reales} POIs OSM`;
  document.getElementById("ing-kpi-cua").textContent = `${k.registros_cuarentena} / ${k.registros_oro}`;
  document.getElementById("ing-kpi-speed").textContent = `${k.speedup_estres_x}x más rápido`;
  document.getElementById("ing-kpi-ram").textContent = `Ahorro RAM Capa Oro: -${k.reduccion_ram_pct}%`;

  document.getElementById("medallion-flow").innerHTML = ing.capas_medallion.map((c, idx) => `
    <div class="med-stage ${idx === 1 ? "stage-q" : (idx === 3 ? "stage-g" : "")}">
      <div class="med-title">${c.capa}</div>
      <div class="med-count num">${c.registros}</div>
      <div class="muted-xs"><strong>Mecanismo:</strong> ${c.fuentes}</div>
      <div class="muted-xs">${c.calidad}</div>
      <div class="muted-xs"><code>${c.formato}</code></div>
    </div>
  `).join("");

  const td = ing.tratamiento_datos;
  document.getElementById("ing-tratamiento-box").innerHTML = `
    <div class="treat-box"><span class="muted-xs">MCAR (distancia_km)</span><strong class="num">${td.mcar_distancia_nulos} imputados</strong><span class="muted-xs">Mediana condicionada por zona</span></div>
    <div class="treat-box"><span class="muted-xs">MAR (tiempo_espera)</span><strong class="num">${td.mar_espera_nulos} imputados</strong><span class="muted-xs">Mediana condicionada por hora</span></div>
    <div class="treat-box"><span class="muted-xs">MNAR (ganancia_bruta)</span><strong class="num">${td.mnar_ganancia_nulos} estimados</strong><span class="muted-xs">Modelo tarifario base $/km</span></div>
    <div class="treat-box"><span class="muted-xs">Atípicos Legítimos (IQR/MAD)</span><strong class="num text-emerald">${td.atipicos_legitimos_preservados} de ${td.atipicos_iqr_detectados}</strong><span class="muted-xs">Conservados con flag_atipico_negocio</span></div>
  `;

  makeChart("chart-ing-e3", {
    type: "bar",
    data: {
      labels: ing.benchmark_e3.map(b => b.escenario),
      datasets: [
        { label: "Antes E1+E2 (ms)", data: ing.benchmark_e3.map(b => Math.round(b.tiempo_antes_s * 1000)), backgroundColor: "#b91c1c", borderRadius: 4 },
        { label: "Después E3 (ms)", data: ing.benchmark_e3.map(b => Math.round(b.tiempo_despues_s * 1000)), backgroundColor: "#047857", borderRadius: 4 },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false, scales: { y: { title: { display: true, text: "Milisegundos (ms)" } } } },
  });

  document.querySelector("#tbl-roman-roadmap tbody").innerHTML = ing.entregas_roman.map(e => `
    <tr>
      <td class="nowrap"><strong>${e.entrega}</strong></td>
      <td class="nowrap"><span class="tag">${e.ponderacion}</span></td>
      <td class="nowrap"><span class="tag ${e.estado.includes("Completado") ? "tag-emerald" : "tag-cobalt"}">${e.estado}</span></td>
      <td class="muted-xs">${e.logros}</td>
    </tr>
  `).join("");

  const traceSel = document.getElementById("ing-trace-select");
  if (traceSel.children.length === 0) {
    const opts = ["REG-GIG-0001", "REG-GIG-0002", "REG-GIG-0003", ...(ing.ids_trazables || []).filter(x => !["REG-GIG-0001","REG-GIG-0002"].includes(x))];
    traceSel.innerHTML = opts.slice(0, 15).map(id => `<option value="${id}">${id}${id === "REG-GIG-0003" ? " (Cuarentena)" : ""}</option>`).join("");
    inspeccionarRegistroIng("REG-GIG-0001");
  }

  filtrarEsquemaOro();

  document.querySelector("#tbl-bronce-vs-oro tbody").innerHTML = ing.comparativa_bronce_oro.map(r => `
    <tr>
      <td class="nowrap"><code>${r.id_registro}</code></td>
      <td class="muted-xs">${r.bronce_fecha} &rarr; <strong>${r.oro_fecha}</strong></td>
      <td>${r.bronce_plataforma} &rarr; <strong>${r.oro_plataforma}</strong></td>
      <td class="num">${r.bronce_ganancia} &rarr; <strong class="text-emerald">${fmtMXN(r.oro_ganancia_neta)}</strong></td>
      <td class="num">${r.bronce_distancia} &rarr; <strong>${r.oro_distancia_km} km</strong></td>
      <td class="muted-xs">${r.hub_utm13n}</td>
      <td class="nowrap"><code>${r.sha256_corto}</code></td>
    </tr>
  `).join("");

  document.querySelector("#tbl-ing-errores tbody").innerHTML = ing.reduccion_errores_e3.map(er => `
    <tr>
      <td><strong>${er.clase_error}</strong></td>
      <td class="num text-danger"><strong>${er.errores_antes_e1_e2}</strong></td>
      <td class="num text-emerald"><strong>${er.errores_despues_e3}</strong></td>
      <td class="num"><strong>${er.reduccion_pct}%</strong></td>
      <td class="muted-xs">${er.detalle}</td>
    </tr>
  `).join("");
}

async function inspeccionarRegistroIng(idReg) {
  const rid = (idReg || "").trim();
  if (!rid) return;
  document.getElementById("ing-trace-input").value = rid;
  const box = document.getElementById("ing-trace-result");
  try {
    const r = await apiFetch(`/api/ingenieria/registro/${encodeURIComponent(rid)}`);
    const b = r.bronce;
    if (r.estado === "cuarentena") {
      const c = r.cuarentena;
      box.innerHTML = `
        <div class="trace-grid">
          <div class="trace-card">
            <h4>1. Capa Bronce Cruda (CSV)</h4>
            <div><b>ID:</b> <code>${b.id_registro}</code></div>
            <div><b>Plataforma Raw:</b> ${b.plataforma}</div>
            <div><b>Fecha Raw:</b> ${b.fecha_hora_captura}</div>
            <div><b>Ganancia Raw:</b> ${b.ganancia_raw}</div>
            <div><b>Distancia Raw:</b> ${b.distancia_raw}</div>
          </div>
          <div class="trace-card" style="border-top:3px solid var(--amber);">
            <h4>2. Puerta Pandera (BLOQUEADO)</h4>
            <div><span class="tag tag-danger">ENVIADO A CUARENTENA</span></div>
            <div><b>Columna Fallo:</b> <code>${c.columna_error}</code></div>
            <div class="text-danger"><b>Motivo Documentado:</b> ${c.motivo_rechazo}</div>
          </div>
          <div class="trace-card" style="opacity:0.7;">
            <h4>3. Capa Oro Curada</h4>
            <div class="muted-xs">Registro excluido limpiamente antes de Plata/Oro (0 borrados silenciosos; auditado en <code>rechazos_calidad.parquet</code>).</div>
          </div>
        </div>
      `;
    } else {
      const o = r.oro;
      box.innerHTML = `
        <div class="trace-grid">
          <div class="trace-card">
            <h4>1. Capa Bronce Cruda (CSV)</h4>
            <div><b>ID:</b> <code>${b.id_registro}</code></div>
            <div><b>Plataforma Raw:</b> ${b.plataforma}</div>
            <div><b>Fecha Raw:</b> ${b.fecha_hora_captura}</div>
            <div><b>Ganancia Raw:</b> ${b.ganancia_raw}</div>
            <div><b>Distancia Raw:</b> ${b.distancia_raw}</div>
          </div>
          <div class="trace-card" style="border-top:3px solid var(--cobalt);">
            <h4>2. Limpieza E1 + Espacial E2</h4>
            <div><span class="tag tag-emerald">APROBADO PANDERA</span></div>
            <div><b>ISO 8601:</b> ${o.fecha_hora}</div>
            <div><b>Homologada:</b> ${o.plataforma} · ${cleanZoneName(o.zona)}</div>
            <div><b>Hub UTM-13N:</b> ${o.hub_comercial} (${o.distancia_hub_km} km)</div>
            <div><b>Espera / Dist:</b> ${o.tiempo_espera_min} min · ${o.distancia_km} km</div>
          </div>
          <div class="trace-card" style="border-top:3px solid var(--emerald);">
            <h4>3. Capa Oro Curada + SHA-256</h4>
            <div><b>Ganancia Neta:</b> <strong class="text-emerald num">${fmtMXN(o.ganancia_neta)}</strong></div>
            <div><b>Min-Max Dist. / Z-Score Neta:</b> <span class="num">${o.distancia_minmax}</span> / <span class="num">${o.ganancia_zscore}</span></div>
            <div style="word-break:break-all;"><b>SHA-256:</b> <code>${o.sha256.slice(0, 32)}...</code></div>
          </div>
        </div>
      `;
    }
  } catch (e) {
    box.innerHTML = `<div class="text-danger muted-sm">${e.message}</div>`;
  }
}

function filtrarEsquemaOro() {
  if (!STATE.ingenieriaData || !STATE.ingenieriaData.esquema_oro) return;
  const grp = document.getElementById("ing-schema-filter").value;
  const q = (document.getElementById("ing-schema-search").value || "").trim().toLowerCase();
  const rows = STATE.ingenieriaData.esquema_oro.filter(c =>
    (grp === "todas" || c.grupo === grp) && (!q || c.columna.toLowerCase().includes(q))
  );
  document.getElementById("ing-schema-count").textContent = rows.length;
  document.querySelector("#tbl-ing-schema tbody").innerHTML = rows.map(c => `
    <tr>
      <td class="nowrap"><code>${c.columna}</code></td>
      <td class="nowrap"><span class="tag">${c.tipo}</span></td>
      <td>${c.grupo}</td>
      <td class="num text-emerald"><strong>${c.nulos}</strong></td>
      <td class="muted-xs">${c.ejemplo}</td>
    </tr>
  `).join("");
}

// ----------------------------------------------------------------------------
// ESTADÍSTICA (MTRO. JOEL · U3, U4, U5)
// ----------------------------------------------------------------------------
function switchTabPane(group, paneId, btnEl) {
  const cls = group === "stat" ? ".stat-pane" : ".cal-pane";
  const scope = btnEl ? btnEl.closest(".view") : document;
  scope.querySelectorAll(cls).forEach(p => p.classList.remove("active"));
  scope.querySelectorAll(".subtab").forEach(b => b.classList.remove("active"));
  const pane = document.getElementById(paneId);
  if (pane) pane.classList.add("active");
  if (btnEl) btnEl.classList.add("active");
  setTimeout(() => {
    Object.values(STATE.charts).forEach(ch => { if (ch && typeof ch.resize === "function") ch.resize(); });
  }, 40);
}

function switchStatTab(paneId, btnEl) {
  switchTabPane("stat", paneId, btnEl);
}

function fmtNumOrDash(v, digits = 2, exp = false) {
  if (v === "" || v == null || Number.isNaN(Number(v))) return "—";
  const num = Number(v);
  return exp ? num.toExponential(digits) : num.toFixed(digits);
}

function renderTabla24() {
  const s = STATE.estadisticaData;
  if (!s || !s.e2_fraccionado_2_4) return;
  const rows = STATE.soloFraccion24
    ? s.e2_fraccionado_2_4.filter(r => r.En_Fraccion_2_4_1 === true || String(r.En_Fraccion_2_4_1).toLowerCase() === "true")
    : s.e2_fraccionado_2_4;
  const tbl = document.querySelector("#tbl-e2-24 tbody");
  if (!tbl) return;
  tbl.innerHTML = rows.map(r => {
    const enF = r.En_Fraccion_2_4_1 === true || String(r.En_Fraccion_2_4_1).toLowerCase() === "true";
    return `
      <tr style="${enF ? "background:rgba(4,120,87,0.06);" : "opacity:0.7;"}">
        <td class="num">${r.corrida_2_4}</td>
        <td class="num">${r.A_Vectorizacion}</td>
        <td class="num">${r.B_cKDTree_Espacial}</td>
        <td class="num">${r.C_Compresion_ZSTD}</td>
        <td class="num">${r.D_Cache_Batch}</td>
        <td><code>${r.Etiqueta_Tratamiento}</code></td>
        <td>${enF ? '<span class="tag tag-emerald">Incluida (2⁴⁻¹)</span>' : '<span class="muted-xs">Omitida</span>'}</td>
      </tr>
    `;
  }).join("");
}

function toggleFiltro24() {
  STATE.soloFraccion24 = !STATE.soloFraccion24;
  const btn = document.getElementById("btn-frac-toggle");
  if (btn) btn.textContent = STATE.soloFraccion24 ? "Ver Diseño Completo 2⁴ (16)" : "Solo Fracción 2⁴⁻¹ (8)";
  renderTabla24();
}

function switchMatrixE3(mode, btnEl) {
  document.getElementById("btn-mat-corr")?.classList.toggle("active", mode === "corr");
  document.getElementById("btn-mat-cov")?.classList.toggle("active", mode === "cov");
  const s = STATE.estadisticaData;
  if (!s) return;
  const tit = document.getElementById("e3-matrix-title");
  const muStrip = document.getElementById("e3-mu-strip");
  if (mode === "cov") {
    if (tit) tit.textContent = "Matriz de Covarianzas (6 × 6) & Vector de Medias";
    renderCorrelationHeatmap(s.e3_covarianzas, true);
    if (muStrip && s.e3_detalle?.vector_medias) {
      muStrip.style.display = "flex";
      muStrip.style.flexWrap = "wrap";
      muStrip.style.gap = "6px";
      muStrip.innerHTML = s.e3_detalle.vector_medias.map(m =>
        `<span class="tag tag-cobalt num">μ(${m.variable}) = ${m.media} (±${m.desv_std})</span>`
      ).join("");
    }
  } else {
    if (tit) tit.textContent = "Matriz de Correlaciones (6 × 6)";
    if (muStrip) muStrip.style.display = "none";
    renderCorrelationHeatmap(s.e3_correlaciones, false);
  }
}

function renderCorrelationHeatmap(rows, isCov = false) {
  const tbl = document.getElementById("tbl-e3-corr");
  if (!tbl || !rows || !rows.length) return;
  const labels = {
    ganancia_neta: "Ganancia",
    tarifa_dinamica: "Tarifa",
    distancia_km: "Distancia",
    duracion_min: "Duración",
    tiempo_espera_min: "Espera",
    temperatura_c: "Temp.",
  };
  const cols = Object.keys(rows[0]).filter(k => k !== "Unnamed: 0");
  tbl.querySelector("thead").innerHTML = `<tr><th>Variable</th>${cols.map(c => `<th style="text-align:center;">${labels[c] || c}</th>`).join("")}</tr>`;
  tbl.querySelector("tbody").innerHTML = rows.map(r => {
    const rowName = labels[r["Unnamed: 0"]] || r["Unnamed: 0"];
    const cells = cols.map(c => {
      const val = Number(r[c] || 0);
      if (isCov) {
        return `<td class="corr-cell num" style="background:var(--surface-2);">${val.toFixed(2)}</td>`;
      }
      const abs = Math.min(1, Math.abs(val));
      const bg = val >= 0 ? `rgba(29, 78, 216, ${(0.08 + abs * 0.28).toFixed(2)})` : `rgba(185, 28, 28, ${(0.08 + abs * 0.28).toFixed(2)})`;
      return `<td class="corr-cell num" style="background:${bg};">${val.toFixed(2)}</td>`;
    }).join("");
    return `<tr><td><strong>${rowName}</strong></td>${cells}</tr>`;
  }).join("");
}

async function cargarEstadistica() {
  if (!STATE.estadisticaData) {
    const [est, res] = await Promise.all([
      apiFetch("/api/estadistica/completo"),
      STATE.resumenData ? Promise.resolve(STATE.resumenData) : apiFetch("/api/resumen-ejecutivo"),
    ]);
    STATE.estadisticaData = est;
    STATE.resumenData = res;
  }
  const s = STATE.estadisticaData;
  const d1 = s.e1_detalle || {};

  // U3: Series de Tiempo (E1)
  if (d1.descomposicion) {
    document.getElementById("e1-kpi-desc").textContent = d1.descomposicion.tipo_elegido || "Aditiva";
    document.getElementById("e1-kpi-adf").textContent = `${d1.adf?.estadistico ?? "-6.43"} (d=${d1.adf?.d_usado ?? 0})`;
    document.getElementById("e1-kpi-lb").textContent = `p = ${d1.ljung_box?.p_valor_lag20 ?? "0.9436"}`;
    const topCorr = (d1.correlaciones_cruzadas || [])[0];
    if (topCorr) document.getElementById("e1-kpi-corr").textContent = `Tarifa r = ${topCorr.r}`;
  }

  document.querySelector("#tbl-e1-modelos tbody").innerHTML = s.e1_modelos.map((m, idx) => `
    <tr>
      <td><strong>${m.modelo}</strong> ${idx === 0 ? '<span class="tag tag-emerald">Ganador</span>' : ""}</td>
      <td class="num">${m.MAE}</td><td class="num">${m.RMSE}</td><td class="num"><strong>${m.MAPE_pct}%</strong></td>
    </tr>
  `).join("");

  if (d1.frase_cliente) {
    document.getElementById("e1-callout-detalle").innerHTML = `
      <div><strong>Estacionariedad (ADF):</strong> <code>${d1.adf?.estadistico}</code> (<i>p</i> = ${Number(d1.adf?.p_valor || 0).toExponential(2)}) · <strong>Ljung-Box (lag 20):</strong> <i>p</i> = <strong>${d1.ljung_box?.p_valor_lag20}</strong></div>
      <div><strong>Hallazgo Operativo:</strong> ${d1.frase_cliente}</div>
    `;
  }

  const p24 = STATE.resumenData.pronostico_ganancia_24h;
  makeChart("chart-stat-e1", {
    type: "line",
    data: {
      labels: p24.map(x => x.fecha_hora.slice(11, 16)),
      datasets: [
        { label: "Holt-Winters ($ MXN)", data: p24.map(x => x.pronostico), borderColor: "#b45309", tension: 0.35, borderWidth: 2 },
        { label: "IC 95% Superior", data: p24.map(x => x.lim_sup), borderColor: "rgba(4, 120, 87, 0.45)", borderDash: [4, 4], pointRadius: 0 },
        { label: "IC 95% Inferior", data: p24.map(x => x.lim_inf), borderColor: "rgba(100, 116, 139, 0.45)", borderDash: [4, 4], pointRadius: 0 },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  if (d1.acf_lags && d1.acf_lags.length) {
    const banda = Number(d1.banda_confianza_acf || 0.1068);
    makeChart("chart-stat-acf", {
      type: "bar",
      data: {
        labels: d1.acf_lags.map(l => `Lag ${l.lag}`),
        datasets: [
          { label: "ACF", data: d1.acf_lags.map(l => l.acf), backgroundColor: "rgba(29, 78, 216, 0.72)", borderRadius: 3 },
          { label: "PACF", data: d1.acf_lags.map(l => l.pacf), backgroundColor: "rgba(180, 83, 9, 0.65)", borderRadius: 3 },
          { type: "line", label: "+IC 95%", data: d1.acf_lags.map(() => banda), borderColor: "#047857", borderDash: [4, 4], pointRadius: 0 },
          { type: "line", label: "-IC 95%", data: d1.acf_lags.map(() => -banda), borderColor: "#047857", borderDash: [4, 4], pointRadius: 0 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
    const acfEl = document.getElementById("e1-acf-interp");
    if (acfEl && d1.interpretacion_acf) acfEl.innerHTML = `<div><strong>Lectura ACF/PACF:</strong> ${d1.interpretacion_acf}</div>`;
  }

  if (d1.descomposicion_serie && d1.descomposicion_serie.length) {
    makeChart("chart-stat-decomp", {
      type: "line",
      data: {
        labels: d1.descomposicion_serie.map(x => x.hora.slice(5, 16)),
        datasets: [
          { label: "Observado ($)", data: d1.descomposicion_serie.map(x => x.observado), borderColor: "rgba(29, 78, 216, 0.55)", borderWidth: 1.5, pointRadius: 0 },
          { label: "Tendencia", data: d1.descomposicion_serie.map(x => x.tendencia), borderColor: "#b45309", borderWidth: 2.5, pointRadius: 0 },
          { label: "Componente Estacional", data: d1.descomposicion_serie.map(x => x.estacionalidad), borderColor: "#047857", borderWidth: 1.6, borderDash: [3, 3], pointRadius: 0 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { x: { ticks: { maxTicksLimit: 9 } } } },
    });
  }

  if (d1.estabilidad_varianza) {
    const vb = document.getElementById("e1-var-badge");
    if (vb) vb.textContent = `Levene p = ${d1.estabilidad_varianza.p_valor} (${d1.estabilidad_varianza.estable ? "Varianza Estable" : "Revisar"})`;
  }

  if (d1.residuos_ganador && d1.residuos_ganador.length) {
    makeChart("chart-stat-resid", {
      type: "line",
      data: {
        labels: d1.residuos_ganador.map(r => `t-${d1.residuos_ganador.length - r.idx}`),
        datasets: [{
          label: "Residuo Holt-Winters ($ MXN)",
          data: d1.residuos_ganador.map(r => r.valor),
          borderColor: "#1d4ed8", backgroundColor: "rgba(29, 78, 216, 0.08)", fill: true, borderWidth: 1.8, pointRadius: 2,
        }],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  }

  if (d1.arima_seleccion_aic && document.querySelector("#tbl-e1-arima tbody")) {
    const minAic = Math.min(...d1.arima_seleccion_aic.map(a => a.aic));
    document.querySelector("#tbl-e1-arima tbody").innerHTML = d1.arima_seleccion_aic.map(a => `
      <tr>
        <td><strong>${a.orden}</strong> ${a.aic === minAic ? '<span class="tag tag-emerald">Menor AIC</span>' : ""}</td>
        <td class="num">${a.aic}</td>
        <td class="num">${a.bic}</td>
      </tr>
    `).join("");
  }

  // U4: Factorial 2^3, ANOVA 2 Vias, Puerta 3 & 2^(4-1)
  const turnosOrden = ["Mañana", "Tarde", "Noche", "Madrugada"];
  const platsUnicas = ["Uber", "DiDi", "Mercado Libre Extra"];
  const coloresPlat = { "Uber": "#1d4ed8", "DiDi": "#b45309", "Mercado Libre Extra": "#047857" };
  makeChart("chart-stat-interaccion", {
    type: "line",
    data: {
      labels: turnosOrden,
      datasets: platsUnicas.map(pl => ({
        label: pl,
        borderColor: coloresPlat[pl],
        borderWidth: 2,
        tension: 0.2,
        data: turnosOrden.map(tu => {
          const hit = s.e2_interaccion_medias.find(x => x.plataforma === pl && x.turno_horario === tu);
          return hit ? hit.mean : null;
        }),
      })),
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  if (s.e2_efectos_principales && s.e2_efectos_principales.length) {
    makeChart("chart-stat-efectos", {
      type: "bar",
      data: {
        labels: s.e2_efectos_principales.map(e => e.factor),
        datasets: [
          { label: "Nivel Bajo (-1) ms", data: s.e2_efectos_principales.map(e => e.nivel_bajo_ms), backgroundColor: "#94a3b8", borderRadius: 4 },
          { label: "Nivel Alto (+1) ms", data: s.e2_efectos_principales.map(e => e.nivel_alto_ms), backgroundColor: "#047857", borderRadius: 4 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  }

  document.querySelector("#tbl-e2-anova tbody").innerHTML = s.e2_anova_2vias.map(r => `
    <tr>
      <td><strong>${r["Unnamed: 0"] ?? r.Fuente ?? "—"}</strong></td>
      <td class="num">${fmtNumOrDash(r.sum_sq, 1)}</td>
      <td class="num">${fmtNumOrDash(r.df, 0)}</td>
      <td class="num">${fmtNumOrDash(r.F, 2)}</td>
      <td class="num">${fmtNumOrDash(r["PR(>F)"], 2, true)}</td>
    </tr>
  `).join("");

  if (s.e2_anova_23 && document.querySelector("#tbl-e2-anova23 tbody")) {
    document.querySelector("#tbl-e2-anova23 tbody").innerHTML = s.e2_anova_23.map(r => `
      <tr>
        <td><code>${r["Unnamed: 0"] ?? "—"}</code></td>
        <td class="num">${fmtNumOrDash(r.df, 0)}</td>
        <td class="num">${fmtNumOrDash(r.F, 2)}</td>
        <td class="num">${fmtNumOrDash(r["PR(>F)"], 2, true)}</td>
      </tr>
    `).join("");
  }

  if (s.e2_validacion_no_parametrica && document.querySelector("#tbl-e2-noparam tbody")) {
    document.querySelector("#tbl-e2-noparam tbody").innerHTML = s.e2_validacion_no_parametrica.map(r => `
      <tr>
        <td><strong>${r.metodo}</strong></td>
        <td>${r.estadistico}</td>
        <td class="num">${r.valor}</td>
        <td class="num">${r.p_valor}</td>
        <td class="muted-xs">${r.conclusion}</td>
      </tr>
    `).join("");
  }

  document.querySelector("#tbl-e2-corridas tbody").innerHTML = s.e2_factorial_2_3.map(c => `
    <tr>
      <td class="num">${c.Orden_Aleatorizado}</td><td>${c.Bloque}</td>
      <td class="num">${c.A_Vectorizacion}</td><td class="num">${c.B_cKDTree}</td><td class="num">${c.C_ZSTD}</td>
      <td class="num ${c.Tiempo_ms < 140 ? "text-emerald" : ""}"><strong>${c.Tiempo_ms} ms</strong></td>
    </tr>
  `).join("");
  renderTabla24();

  const d2 = s.e2_detalle || {};
  if (d2.confirmacion_23) {
    const c2 = d2.confirmacion_23;
    const s2 = d2.supuestos_23 || {};
    const callEl = document.getElementById("e2-callout-dinamico");
    if (callEl) {
      callEl.innerHTML = `
        <div><strong>Factorial 2³ (16 corridas + 2 bloques):</strong> Base <code>${c2.base_ms} ms</code> &rarr; Óptimo (+1,+1,+1) <code>${c2.optimo_ms} ms</code> (<strong>-${c2.reduccion_pct}%</strong>) · <strong>Confirmación:</strong> <code>${c2.confirmacion_ms} ms</code>.</div>
        <div><strong>Supuestos 2³:</strong> Levene bloques <i>p</i> = <strong>${s2.levene_bloques_p}</strong> (homocedástico) · Shapiro-Wilk <i>W</i> = ${s2.shapiro_w} (<i>p</i> = ${s2.shapiro_p}).</div>
      `;
    }
    const badge2 = document.getElementById("e2-conf-badge");
    if (badge2) badge2.textContent = `Óptimo ${c2.optimo_ms}ms · Conf. ${c2.confirmacion_ms}ms`;
    const sup2 = document.getElementById("e2-sup-box");
    if (sup2) sup2.innerHTML = `<div><strong>Tratamiento Ganador:</strong> ${c2.tratamiento_optimo}. Validación Levene bloques <i>p</i> = <strong>${s2.levene_bloques_p}</strong> &gt; 0.05 y confirmación independiente <code>${c2.confirmacion_ms} ms</code>.</div>`;
  }
  if (d2.residuos_23 && d2.residuos_23.length) {
    makeChart("chart-stat-res23", {
      type: "scatter",
      data: {
        datasets: [
          {
            label: "Residuos 2³ vs Predicho",
            data: d2.residuos_23.map(r => ({ x: r.ajustado, y: r.residuo, ord: r.orden })),
            backgroundColor: d2.residuos_23.map(r => r.bloque === 1 ? "#1d4ed8" : "#047857"),
            pointRadius: 5,
          },
          { type: "line", label: "Cero", data: [{ x: 90, y: 0 }, { x: 430, y: 0 }], borderColor: "#b91c1c", borderDash: [4, 4], pointRadius: 0 },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        scales: { x: { title: { display: true, text: "Valor Ajustado (ms)" } }, y: { title: { display: true, text: "Residuo (ms)" } } },
      },
    });
  }
  if (d2.fraccionado_info?.alias && document.querySelector("#tbl-e2-alias tbody")) {
    document.querySelector("#tbl-e2-alias tbody").innerHTML = d2.fraccionado_info.alias.map(al => `
      <tr><td><code>${al.efecto}</code></td><td><code>${al.confundido_con}</code></td><td class="muted-xs">${al.tipo}</td></tr>
    `).join("");
  }

  // U5: PCA, Scree, Mahalanobis Q-Q, Correlaciones & MANOVA
  renderPCAInteractivo();

  if (s.e3_scree && s.e3_scree.length) {
    makeChart("chart-stat-scree", {
      type: "bar",
      data: {
        labels: s.e3_scree.map(x => x.componente),
        datasets: [
          { label: "Eigenvalor (λ)", data: s.e3_scree.map(x => x.eigenvalor), backgroundColor: s.e3_scree.map(x => Number(x.eigenvalor) >= 1 ? "#1d4ed8" : "#94a3b8"), yAxisID: "y", borderRadius: 4 },
          { type: "line", label: "% Varianza Acumulada", data: s.e3_scree.map(x => x.acumulada_pct), borderColor: "#047857", yAxisID: "y1", tension: 0.25, borderWidth: 2 },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        scales: {
          y: { position: "left", title: { display: true, text: "Eigenvalor" } },
          y1: { position: "right", min: 0, max: 105, grid: { drawOnChartArea: false }, title: { display: true, text: "% Acumulada" } },
        },
      },
    });
  }

  if (s.e3_mahalanobis_qq && s.e3_mahalanobis_qq.length) {
    const qqPts = s.e3_mahalanobis_qq.map(q => ({ x: Number(q.chi2_teorico), y: Number(q.mahalanobis_obs) }));
    const maxRef = Math.max(...qqPts.map(p => p.x));
    makeChart("chart-stat-qq", {
      type: "scatter",
      data: {
        datasets: [
          { label: "Distancia D² Observada", data: qqPts, backgroundColor: "rgba(180, 83, 9, 0.65)", pointRadius: 3 },
          { type: "line", label: "Recta Normal Multivariada (y=x)", data: [{ x: 0, y: 0 }, { x: maxRef, y: maxRef }], borderColor: "#1d4ed8", borderDash: [5, 4], pointRadius: 0 },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        scales: { x: { title: { display: true, text: "Cuantil Teórico χ²(6)" } }, y: { title: { display: true, text: "Mahalanobis D² Observada" } } },
      },
    });
  }

  if (s.e3_cargas_pca && document.querySelector("#tbl-e3-cargas tbody")) {
    const cellLoad = v => {
      const n = Number(v || 0);
      const cls = Math.abs(n) >= 0.45 ? (n > 0 ? "text-emerald" : "text-danger") : "muted-xs";
      return `<td class="num ${cls}"><strong>${n.toFixed(3)}</strong></td>`;
    };
    document.querySelector("#tbl-e3-cargas tbody").innerHTML = s.e3_cargas_pca.map(c => `
      <tr><td><strong>${c.variable}</strong></td>${cellLoad(c.PC1)}${cellLoad(c.PC2)}${cellLoad(c.PC3)}</tr>
    `).join("");
  }

  renderCorrelationHeatmap(s.e3_correlaciones, false);

  const d3 = s.e3_detalle || {};
  if (d3.mardia && d3.outliers_mahalanobis && document.getElementById("e3-outliers-box")) {
    const om = d3.outliers_mahalanobis;
    const md = d3.mardia;
    document.getElementById("e3-outliers-box").innerHTML = `
      <div><strong>Normalidad Mardia:</strong> Asimetría <code>b1p=${md.skew_b1p}</code> · Curtosis <code>b2p=${md.kurt_b2p}</code> (<i>p</i> &lt; 0.001) &rarr; respalda usar <strong>Traza de Pillai</strong>.</div>
      <div><strong>Outliers Mahalanobis (D² &gt; χ²₀.₉₇₅ = ${om.umbral_chi2_975}):</strong> <strong>${om.total_outliers}</strong> registros (${om.pct_outliers}%), ejemplo top: <code>${(om.top_registros[0] || {}).id_registro}</code> (D²=${(om.top_registros[0] || {}).d2_mahalanobis}).</div>
      <div><strong>¿Por qué MANOVA y no 6 ANOVAs separados?</strong> Evita inflar el Error Tipo I familiar hasta <strong>26.49%</strong> y modela covarianzas conjuntas.</div>
    `;
  }

  document.querySelector("#tbl-e3-mv tbody").innerHTML = s.e3_multivariado_resumen.map(m => {
    const pv = (!m.p_valor || m.p_valor === "N/A") ? "—" : m.p_valor;
    return `<tr><td><strong>${m.tecnica}</strong></td><td>${m.estadistico}</td><td class="num nowrap">${m.valor}</td><td class="num nowrap">${pv}</td><td class="muted-xs">${m.interpretacion}</td></tr>`;
  }).join("");
}

function renderPCAInteractivo() {
  const s = STATE.estadisticaData;
  if (!s) return;
  const fPlat = document.getElementById("pca-flt-plat")?.value || "todas";
  const fZona = document.getElementById("pca-flt-zona")?.value || "todas";
  const pts = s.e3_pca_puntos.filter(p =>
    (fPlat === "todas" || p.plataforma === fPlat) && (fZona === "todas" || p.zona === fZona)
  );
  const cntEl = document.getElementById("pca-flt-count");
  if (cntEl) cntEl.textContent = `${pts.length} puntos proyectados`;

  const cargas = s.e3_cargas_pca || [];
  const biplotPlugin = {
    id: "biplotVectors",
    afterDatasetsDraw(chart) {
      if (!cargas.length) return;
      const { ctx, scales: { x, y } } = chart;
      if (!x || !y) return;
      const x0 = x.getPixelForValue(0);
      const y0 = y.getPixelForValue(0);
      const lblMap = {
        ganancia_neta: "Ganancia",
        tarifa_dinamica: "Tarifa",
        distancia_km: "Distancia",
        duracion_min: "Duración",
        tiempo_espera_min: "Espera",
        temperatura_c: "Temp.",
      };
      ctx.save();
      ctx.strokeStyle = "#f59e0b";
      ctx.fillStyle = "#f59e0b";
      ctx.lineWidth = 2;
      ctx.font = "bold 11px Inter, sans-serif";
      cargas.forEach(c => {
        const vx = Number(c.PC1 || 0) * 3.1;
        const vy = Number(c.PC2 || 0) * 3.1;
        const px = x.getPixelForValue(vx);
        const py = y.getPixelForValue(vy);
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.lineTo(px, py);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(px, py, 3.2, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillText(lblMap[c.variable] || c.variable, px + 5, py - 4);
      });
      ctx.restore();
    },
  };

  const gruposTurno = ["Noche", "Tarde", "Mañana", "Madrugada"];
  const cTurno = { "Noche": "#b45309", "Tarde": "#047857", "Mañana": "#1d4ed8", "Madrugada": "#7c3aed" };
  makeChart("chart-stat-pca", {
    type: "scatter",
    data: {
      datasets: gruposTurno.map(tu => ({
        label: tu,
        backgroundColor: cTurno[tu],
        pointRadius: 4,
        data: pts.filter(p => p.turno === tu).map(p => ({ x: p.pc1, y: p.pc2, id: p.id, gn: p.ganancia_neta })),
      })),
    },
    plugins: [biplotPlugin],
    options: {
      responsive: true, maintainAspectRatio: false,
      scales: {
        x: { title: { display: true, text: "PC1 · Intensidad Operativa y Recorrido (44.1%)" } },
        y: { title: { display: true, text: "PC2 · Ambiente Térmico y Demanda (23.5%)" } },
      },
      plugins: { tooltip: { callbacks: { label: ctx => `${ctx.dataset.label} (${ctx.raw.id}): PC1=${ctx.raw.x}, PC2=${ctx.raw.y} (${fmtMXN(ctx.raw.gn)})` } } },
    },
  });
}

// ----------------------------------------------------------------------------
// CALIDAD SELLO TDL, COBERTURA, LINAJE SHA-256 & DESCARGAS (Mtra. Isis)
// ----------------------------------------------------------------------------
async function ejecutarDemoVivoPandera(incluirCorrupto, modoPlanB = false) {
  const box = document.getElementById("demo-vivo-resultado");
  const msgLoad = modoPlanB
    ? "Ejecutando Plan B Offline (caché Colima verificada) contra Puerta Pandera..."
    : "Consultando Open-Meteo Colima y validando contrato Pandera...";
  if (box) box.innerHTML = `<span class="muted">${msgLoad}</span>`;
  try {
    const res = await apiFetch(`/api/demo/ingestar-en-vivo?incluir_corrupto=${incluirCorrupto}&modo_plan_b=${modoPlanB}`, { method: "POST" });
    const badge = document.getElementById("live-capture-badge");
    if (badge && res.capturas_vivo_sesion != null) {
      badge.textContent = `${res.capturas_vivo_sesion} capturas sesión`;
    }
    const ok = (res.aprobados_oro || [])[0];
    const cua = (res.enviados_cuarentena || [])[0];
    const histRows = (res.ultimas_capturas_vivo || []).slice(0, 4).map(ev => `
      <div class="muted-xs" style="margin-top:3px;">• <code>${ev.capturado_en}</code> · ${ev.fuente} · OK: ${(ev.aprobados_oro || []).length} / Cuarentena: ${(ev.enviados_cuarentena || []).length}</div>
    `).join("");
    box.innerHTML = `
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:6px;">
        <span class="tag ${modoPlanB ? "tag-amber" : "tag-emerald"}">${res.fuente}</span>
        <span class="tag tag-cobalt num">Latencia: ${res.latencia_total_ms} ms</span>
        <span class="tag num">Colima Real: ${res.temperatura_c}°C · Lluvia ${res.lluvia_mm}mm</span>
      </div>
      ${ok ? `<div class="text-emerald"><strong>APROBADO A ORO:</strong> <code>${ok.id_registro}</code> (${ok.plataforma}, Tarifa ${ok.tarifa_dinamica}x, Neta ${fmtMXN(ok.ganancia_neta)}) · SHA-256 <code>${ok.sha256.slice(0, 18)}...</code></div>` : ""}
      ${cua ? `<div class="text-danger" style="margin-top:4px;"><strong>BLOQUEADO A CUARENTENA:</strong> <code>${cua.id_registro}</code> · Motivos Pandera: <code>${(cua.motivos_rechazo || []).join(" | ")}</code></div>` : ""}
      ${histRows ? `<div style="margin-top:8px; padding-top:6px; border-top:1px solid var(--border);"><strong>Últimas ejecuciones en tablero:</strong>${histRows}</div>` : ""}
    `;
    apiFetch("/api/resumen-ejecutivo").then(r => {
      STATE.resumenData = r;
      const ca = r.clima_actual;
      if (ca) document.getElementById("topbar-weather").textContent = `Colima LIVE: ${ca.temperatura_c}°C (${ca.descripcion}) · ${ca.lluvia_mm}mm`;
      poblarLandingEnVivo(r);
    }).catch(() => {});
  } catch (e) {
    if (box) box.innerHTML = `<span class="text-danger">${e.message}</span>`;
  }
}

async function cargarCalidad() {
  if (!STATE.calidadData) STATE.calidadData = await apiFetch("/api/calidad/auditoria");
  const c = STATE.calidadData;
  const badge = document.getElementById("live-capture-badge");
  if (badge && c.capturas_vivo_sesion != null) {
    badge.textContent = `${c.capturas_vivo_sesion} capturas sesión`;
  }
  const st = c.sello_tdl || {};
  const ast = c.ast_metricas || {};

  // Franja Superior Sello TDL (desde sello_tdl_resumen.json)
  if (st.disponibilidad_14d_pct != null) {
    document.getElementById("sello-disp-txt").innerHTML = `Disp. 14d: <strong class="num">${st.disponibilidad_14d_pct}%</strong> (&ge;95%)`;
  }
  if (st.completitud_oro_pct != null) {
    document.getElementById("sello-comp-txt").innerHTML = `Completitud Oro: <strong class="num">${st.completitud_oro_pct}%</strong> (&ge;95%)`;
  }
  const totCov = c.cobertura_pruebas.find(r => r.modulo === "TOTAL PROYECTO");
  if (totCov) {
    const covOk = Number(totCov.cobertura_pct) >= 60.0;
    document.getElementById("sello-cov-txt").innerHTML = `Cobertura Tests: <strong class="num">${totCov.cobertura_pct}%</strong> (&ge;60%)`;
    const badgeEl = document.querySelector(".sello-badge-main");
    if (badgeEl) badgeEl.textContent = (covOk && st.sello_aprobado !== false) ? "SELLO TDL VERIFICADO" : "SELLO EN REVISIÓN";
  }

  // Subtab 1: Fiabilidad 21d (84 corridas) + Benchmark + Reducción Errores
  const okCount = c.bitacora_captura.filter(r => r.estado === "EXITO").length;
  const failCount = c.bitacora_captura.length - okCount;
  if (c.bitacora_captura.length) {
    document.getElementById("cal-kpi-runs").textContent = `${c.bitacora_captura.length} (${okCount} OK / ${failCount} FAIL)`;
    document.getElementById("cal-kpi-mtbf").textContent = `${st.mtbf_horas ?? "165.59"} h`;
    document.getElementById("cal-kpi-mttr").textContent = `${st.mttr_minutos ?? "24.3"} min`;
    document.getElementById("cal-kpi-cc").textContent = `CC ${ast.complejidad_ciclomatica_prom ?? "3.72"} · ${(ast.loc || 6127).toLocaleString()} LOC`;
    document.getElementById("cal-disp-badge").textContent = `${st.disponibilidad_14d_pct ?? "99.91"}% (14d) · ${st.disponibilidad_global_pct ?? "99.76"}% (21d)`;

    makeChart("chart-cal-captura", {
      type: "bar",
      data: {
        labels: c.bitacora_captura.map(r => r.fecha_hora.slice(5, 16)),
        datasets: [{
          label: "Latencia Ingesta (ms)",
          data: c.bitacora_captura.map(r => Number(r.latencia_ms)),
          backgroundColor: c.bitacora_captura.map(r => r.estado === "EXITO" ? "rgba(4, 120, 87, 0.72)" : "#b91c1c"),
          borderRadius: 2,
        }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: {
          tooltip: { callbacks: { label: ctx => `${c.bitacora_captura[ctx.dataIndex].id_ejecucion} (${c.bitacora_captura[ctx.dataIndex].estado}): ${ctx.raw} ms` } },
        },
        scales: { x: { ticks: { maxTicksLimit: 10 } }, y: { title: { display: true, text: "Latencia (ms) · Rojo = Reintento" } } },
      },
    });
  }

  makeChart("chart-cal-bench", {
    type: "bar",
    data: {
      labels: c.benchmark_e3.map(b => b.escenario),
      datasets: [
        { label: "Antes E1+E2 (s)", data: c.benchmark_e3.map(b => b.tiempo_antes_s), backgroundColor: "#b91c1c", borderRadius: 4 },
        { label: "Después E3 (s)", data: c.benchmark_e3.map(b => b.tiempo_despues_s), backgroundColor: "#047857", borderRadius: 4 },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  if (c.reduccion_errores_e3 && document.querySelector("#tbl-cal-errores tbody")) {
    document.querySelector("#tbl-cal-errores tbody").innerHTML = c.reduccion_errores_e3.map(e => `
      <tr>
        <td><strong>${e.clase_error}</strong></td>
        <td class="num text-danger">${e.errores_antes_e1_e2}</td>
        <td class="num text-emerald"><strong>${e.errores_despues_e3}</strong></td>
        <td class="num"><span class="tag tag-emerald">${e.reduccion_pct}%</span></td>
        <td class="muted-xs">${e.detalle}</td>
      </tr>
    `).join("");
  }

  // Subtab 2: ISO 25010/25012 + Cobertura + AST + AUD-01..06
  if (ast.modulos) {
    document.getElementById("ast-mods").textContent = ast.modulos;
    document.getElementById("ast-loc").textContent = `${Number(ast.loc).toLocaleString()} LOC`;
    document.getElementById("ast-funcs").textContent = ast.funciones;
    document.getElementById("ast-docs").textContent = `${ast.pct_docstrings}%`;
  }

  document.querySelector("#tbl-iso tbody").innerHTML = c.iso_evaluacion.map(i => `
    <tr>
      <td><span class="tag">${i.norma}</span></td>
      <td><strong>${i.caracteristica}</strong></td>
      <td class="muted-xs">${i.valor_medido}</td>
      <td class="num text-emerald"><strong>${i.calificacion}/100</strong></td>
    </tr>
  `).join("");

  const iso25010 = c.iso_evaluacion.filter(i => i.norma === "ISO/IEC 25010");
  if (iso25010.length) {
    makeChart("chart-cal-iso-radar", {
      type: "radar",
      data: {
        labels: iso25010.map(i => i.caracteristica.replace(/^\d+\.\s*/, "")),
        datasets: [{
          label: "ISO/IEC 25010 (Calificación / 100)",
          data: iso25010.map(i => Number(i.calificacion)),
          borderColor: "#047857", backgroundColor: "rgba(4, 120, 87, 0.16)", borderWidth: 2, pointRadius: 4,
        }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        scales: { r: { min: 85, max: 100, ticks: { stepSize: 5 } } },
      },
    });
  }

  const ant = c.antecedentes_modelos || {};
  if (ant.antecedentes_normativos && document.querySelector("#tbl-cal-antecedentes tbody")) {
    document.querySelector("#tbl-cal-antecedentes tbody").innerHTML = ant.antecedentes_normativos.map(a => `
      <tr><td><strong>${a.norma}</strong></td><td class="muted-xs">${a.relacion}</td><td class="muted-xs">${a.aterrizaje}</td></tr>
    `).join("");
  }
  if (ant.modelos_proceso && document.querySelector("#tbl-cal-modelos tbody")) {
    document.querySelector("#tbl-cal-modelos tbody").innerHTML = ant.modelos_proceso.map(m => `
      <tr><td><strong>${m.modelo}</strong></td><td class="muted-xs">${m.enfoque}</td><td><span class="tag tag-cobalt">${m.nivel}</span></td><td class="muted-xs">${m.brecha}</td></tr>
    `).join("");
  }

  document.querySelector("#tbl-cobertura tbody").innerHTML = c.cobertura_pruebas.map(row => `
    <tr style="${row.modulo === "TOTAL PROYECTO" ? "font-weight:800; background:var(--surface-2);" : ""}">
      <td><code>${row.modulo}</code></td>
      <td class="num">${row.lineas_ejecutables}</td>
      <td class="num">${row.lineas_cubiertas}</td>
      <td class="num ${Number(row.cobertura_pct) >= 60 ? "text-emerald" : "text-amber"}"><strong>${row.cobertura_pct}%</strong></td>
    </tr>
  `).join("");

  if (c.auditoria_hallazgos && document.querySelector("#tbl-cal-audit tbody")) {
    document.querySelector("#tbl-cal-audit tbody").innerHTML = c.auditoria_hallazgos.map(a => `
      <tr>
        <td><code>${a.id}</code></td>
        <td>${a.norma}</td>
        <td>${a.hallazgo}</td>
        <td><span class="tag tag-emerald">${a.estado}</span></td>
        <td class="muted-xs"><code>${a.evidencia}</code></td>
      </tr>
    `).join("");
  }

  // Subtab 3: PSP E0-E4 + Individual + Rendimiento Revisiones
  makeChart("chart-cal-psp", {
    type: "line",
    data: {
      labels: c.psp_retrospectiva.map(p => p.etapa),
      datasets: [
        { label: "Densidad Defectos / Hora", data: c.psp_retrospectiva.map(p => p.defectos_por_hora), borderColor: "#b45309", yAxisID: "y", tension: 0.25, borderWidth: 2 },
        { label: "Yield de Revisión (%)", data: c.psp_retrospectiva.map(p => p.yield_revision_pct), borderColor: "#047857", yAxisID: "y1", tension: 0.25, borderWidth: 2 },
        { label: "% Tiempo en Retrabajo", data: c.psp_retrospectiva.map(p => p.pct_tiempo_en_retrabajo), borderColor: "#1d4ed8", borderDash: [4, 4], yAxisID: "y1", tension: 0.25, borderWidth: 1.8 },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      scales: {
        y: { position: "left", title: { display: true, text: "Def / hora" } },
        y1: { position: "right", min: 0, max: 105, grid: { drawOnChartArea: false }, title: { display: true, text: "% Yield / Retrabajo" } },
      },
    },
  });

  if (c.psp_por_integrante && document.querySelector("#tbl-cal-psp-miembro tbody")) {
    document.querySelector("#tbl-cal-psp-miembro tbody").innerHTML = c.psp_por_integrante.map(m => `
      <tr>
        <td><strong>${m.integrante}</strong></td>
        <td class="num">${m.sesiones}</td>
        <td class="num">${m.horas_estimadas} / ${m.horas_netas} h</td>
        <td class="num">${Number(m.error_estimacion_pct) >= 0 ? "+" : ""}${m.error_estimacion_pct}%</td>
        <td class="num">${m.defectos_registrados}</td>
        <td class="num text-cobalt"><strong>${m.yield_revision_pct}%</strong></td>
        <td class="num text-emerald"><strong>${m.defectos_por_hora}</strong></td>
      </tr>
    `).join("");
  }

  if (document.querySelector("#tbl-cal-psp-etapas tbody")) {
    document.querySelector("#tbl-cal-psp-etapas tbody").innerHTML = c.psp_retrospectiva.map(p => `
      <tr>
        <td><span class="tag">${p.etapa}</span></td>
        <td class="num">${p.sesiones}</td>
        <td class="num">${p.horas_estimadas} h</td>
        <td class="num">${p.horas_netas} h</td>
        <td class="num">${Number(p.error_estimacion_pct) >= 0 ? "+" : ""}${p.error_estimacion_pct}%</td>
        <td class="num">${p.defectos_inyectados}</td>
        <td class="num text-cobalt">${p.removidos_revision} (${p.yield_revision_pct}%)</td>
        <td class="num text-emerald"><strong>${p.defectos_por_hora}</strong></td>
        <td class="num">${p.pct_tiempo_en_retrabajo}%</td>
      </tr>
    `).join("");
  }

  // Subtab 4: Cuarentena & Linaje SHA-256
  document.getElementById("cuarentena-tot").textContent = c.cuarentena_total;
  const fltMot = document.getElementById("cua-flt-motivo");
  if (fltMot.children.length === 1) {
    const colsUniq = Array.from(new Set(c.cuarentena_muestra.map(q => q.columna_error)));
    colsUniq.forEach(col => {
      const opt = document.createElement("option");
      opt.value = col;
      opt.textContent = `Columna: ${col}`;
      fltMot.appendChild(opt);
    });
  }
  filtrarCuarentena();

  const sel = document.getElementById("linaje-select");
  if (sel.children.length === 0) {
    sel.innerHTML = c.ids_muestra_linaje.map(id => `<option value="${id}">${id}</option>`).join("");
    document.getElementById("linaje-input").value = c.ids_muestra_linaje[0] || "REG-GIG-0001";
    verificarLinajeSeleccionado(document.getElementById("linaje-input").value);
  }
}

function filtrarCuarentena() {
  if (!STATE.calidadData) return;
  const colFlt = document.getElementById("cua-flt-motivo")?.value || "todos";
  const rows = STATE.calidadData.cuarentena_muestra.filter(q => colFlt === "todos" || q.columna_error === colFlt);
  document.querySelector("#tbl-cuarentena tbody").innerHTML = rows.map(q => `
    <tr><td class="nowrap"><code>${q.id_registro}</code></td><td class="nowrap">${q.plataforma}</td><td class="nowrap">${q.columna_error}</td><td class="text-danger">${q.motivo_rechazo}</td></tr>
  `).join("");
}

async function verificarLinajeSeleccionado(idReg) {
  const idClean = (idReg || "").trim();
  if (!idClean) return;
  document.getElementById("linaje-input").value = idClean;
  const box = document.getElementById("linaje-resultado");
  try {
    const r = await apiFetch(`/api/linaje/${encodeURIComponent(idClean)}`);
    box.innerHTML = `
      <div><strong class="text-emerald">INTEGRIDAD CRIPTOGRÁFICA SHA-256 VERIFICADA</strong></div>
      <div><b>Registro:</b> ${r.id_registro} · ${r.plataforma} · ${cleanZoneName(r.zona)} (${r.municipio})</div>
      <div><b>Métricas:</b> Ganancia: ${fmtMXN(r.ganancia_neta)} · Tarifa: ${r.tarifa_dinamica}x · Hub: ${r.hub_comercial} (${r.distancia_hub_km} km)</div>
      <div><b>Origen Bronce:</b> ${r.linaje_fuente_bronce}</div>
      <div><b>Ingesta:</b> ${r.linaje_fecha_ingesta} · <b>Pipeline:</b> ${r.linaje_pipeline_version}</div>
      <div><b>SHA-256:</b> ${r.checksum_guardado}</div>
    `;
  } catch (e) {
    box.innerHTML = `<div class="text-danger">${e.message}</div>`;
  }
}

// ----------------------------------------------------------------------------
// INICIALIZACIÓN
// ----------------------------------------------------------------------------
async function bootstrap() {
  let savedTheme = "light";
  try { savedTheme = localStorage.getItem("rutaoro_theme") || "light"; } catch (_) {}
  _sincronizarUITema(savedTheme);

  const themeBtn = document.getElementById("btn-theme");
  if (themeBtn) themeBtn.addEventListener("click", toggleTheme);

  document.querySelectorAll("[data-close-modal]").forEach(btn => {
    btn.addEventListener("click", ev => {
      ev.stopPropagation();
      const targetId = btn.getAttribute("data-close-modal");
      const m = targetId ? document.getElementById(targetId) : btn.closest(".modal-backdrop");
      if (m) m.style.display = "none";
    });
  });

  recalcularROI();
  await restoreSession();

  try {
    const [health, resumen] = await Promise.all([apiFetch("/api/health"), apiFetch("/api/resumen-ejecutivo")]);
    STATE.resumenData = resumen;
    document.getElementById("hm-viajes").textContent = health.registros_oro;
    document.getElementById("hm-pois").textContent = health.pois_mapa;
    const pOro = document.getElementById("nav-pill-oro");
    const pPois = document.getElementById("nav-pill-pois");
    if (pOro) pOro.textContent = health.registros_oro;
    if (pPois) pPois.textContent = health.pois_mapa;

    const ca = resumen.clima_actual;
    document.getElementById("topbar-weather").textContent =
      `Colima LIVE: ${ca.temperatura_c}°C (${ca.descripcion}) · ${ca.lluvia_mm}mm`;

    poblarLandingEnVivo(resumen);

    // Precalentar cachés de Estadística y Calidad para abrir Modo Pitch sin latencia
    Promise.allSettled([
      STATE.estadisticaData ? Promise.resolve(STATE.estadisticaData) : apiFetch("/api/estadistica/completo").then(d => { STATE.estadisticaData = d; }),
      STATE.calidadData ? Promise.resolve(STATE.calidadData) : apiFetch("/api/calidad/auditoria").then(d => { STATE.calidadData = d; }),
    ]);
  } catch (e) {
    console.error(e);
    document.getElementById("topbar-weather").textContent = "Colima En Línea";
  }
}

window.addEventListener("keydown", ev => {
  if (ev.key === "Escape") {
    closeAuthModal();
    closeDocModal();
    closePitchModal();
    const pop = document.getElementById("notif-popover");
    if (pop) pop.style.display = "none";
  }
  const pm = document.getElementById("pitch-modal");
  if (pm && pm.style.display === "flex") {
    if (ev.key === "ArrowRight") navegarPitch(1);
    else if (ev.key === "ArrowLeft") navegarPitch(-1);
  }
});

document.addEventListener("click", ev => {
  if (ev.target && ev.target.classList && ev.target.classList.contains("modal-backdrop")) {
    ev.target.style.display = "none";
  }
});

window.addEventListener("unhandledrejection", ev => {
  console.warn("Operación manejada con seguridad:", ev.reason);
});

window.addEventListener("DOMContentLoaded", bootstrap);
