/* ============================================================================
   RutaOro Colima · Observatorio Gig Economy (Frontend Completo SaaS)
   ============================================================================ */

const STATE = {
  token: localStorage.getItem("rutaoro_token") || null,
  usuario: null,
  resumenData: null,
  mapaData: null,
  ingenieriaData: null,
  estadisticaData: null,
  calidadData: null,
  simResult: null,
  selectedHours: new Set([19, 20, 21, 22, 23]),
  selectedDays: new Set(["Vie", "Sab", "Dom"]),
  charts: {},
  map: null,
  layers: { heat: null, pois: null, zonas: null, radarMarker: null, radarCircle: null },
};

const ALL_DAYS = ["Lun", "Mar", "Mie", "Jue", "Vie", "Sab", "Dom"];

const VIEW_TITLES = {
  landing: "Producto & Planes",
  dashboard: "Centro de Comando",
  mapa: "Mapa Geoespacial OSM",
  simulador: "Simulador de Horarios 24/7",
  bitacora: "Mi Cuenta & Bitácora",
  ingenieria: "Ingeniería de Datos · Mtro. Román",
  estadistica: "Análisis Estadístico · Mtro. Joel",
  calidad: "Calidad Sello TDL · Mtra. Isis",
};

function toast(msg, isError = false) {
  const c = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " err" : "");
  el.textContent = msg;
  c.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

function fmtMXN(v) {
  return "$" + Number(v || 0).toLocaleString("es-MX", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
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
// NAVEGACIÓN Y TEMA
// ----------------------------------------------------------------------------
function switchView(viewName) {
  if (viewName !== "mapa" && STATE.map && STATE.layers.heat && STATE.map.hasLayer(STATE.layers.heat)) {
    STATE.map.removeLayer(STATE.layers.heat);
  }

  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.view === viewName));
  const target = document.getElementById(`view-${viewName}`);
  if (target) target.classList.add("active");

  const titleEl = document.getElementById("topbar-view-title");
  if (titleEl) titleEl.textContent = VIEW_TITLES[viewName] || "Observatorio";

  if (document.getElementById("sidebar").classList.contains("open")) {
    document.getElementById("sidebar").classList.remove("open");
  }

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

function toggleTheme() {
  const html = document.documentElement;
  const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", next);
  localStorage.setItem("rutaoro_theme", next);
  const lbl = document.getElementById("theme-label");
  if (lbl) lbl.textContent = next === "dark" ? "Modo Claro" : "Modo Oscuro";

  if (STATE.resumenData && document.getElementById("view-dashboard").classList.contains("active")) renderDashboardCharts();
  if (STATE.simResult && document.getElementById("view-simulador").classList.contains("active")) renderSimuladorResultados(STATE.simResult);
  if (STATE.ingenieriaData && document.getElementById("view-ingenieria").classList.contains("active")) cargarIngenieria();
  if (STATE.estadisticaData && document.getElementById("view-estadistica").classList.contains("active")) cargarEstadistica();
  if (STATE.calidadData && document.getElementById("view-calidad").classList.contains("active")) cargarCalidad();
}

// ----------------------------------------------------------------------------
// LANDING & ROI
// ----------------------------------------------------------------------------
function recalcularROI() {
  const hrs = Number(document.getElementById("roi-hrs").value || 35);
  document.getElementById("roi-hrs-lbl").textContent = `${hrs} h`;
  const veh = document.getElementById("roi-veh").value;
  const factorGas = veh === "auto" ? 1.75 : (veh === "hibrido" ? 1.25 : 1.0);
  const ahorroGas = Math.round(hrs * 18.5 * factorGas);
  const extraTarifa = Math.round(hrs * 61.0);
  const roi = Math.max(4, Math.round((ahorroGas + extraTarifa) / 149));
  document.getElementById("roi-gas").textContent = `$${ahorroGas.toLocaleString("es-MX")} MXN`;
  document.getElementById("roi-extra").textContent = `+$${extraTarifa.toLocaleString("es-MX")} MXN`;
  document.getElementById("roi-x").textContent = `${roi}x mensual`;
}

async function seleccionarPlan(plan) {
  if (!STATE.usuario) {
    openAuthModal("register");
    document.getElementById("reg-plan").value = plan;
    return;
  }
  try {
    const res = await apiFetch("/api/auth/profile", {
      method: "PUT",
      body: JSON.stringify({ plan_suscripcion: plan }),
    });
    STATE.usuario = res.usuario;
    renderAuthHeader();
    toast(`Plan actualizado a ${plan.replace("_", " ").toUpperCase()}`);
    switchView("bitacora");
  } catch (e) {
    toast(e.message, true);
  }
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
  const errEl = document.getElementById("login-error");
  errEl.textContent = "";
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
    closeAuthModal();
    renderAuthHeader();
    toast(`Sesión iniciada: ${STATE.usuario.nombre_completo}`);
    if (document.getElementById("view-bitacora").classList.contains("active")) cargarVistaBitacora();
  } catch (e) {
    errEl.textContent = e.message;
  }
}

async function submitRegister(ev) {
  ev.preventDefault();
  const errEl = document.getElementById("register-error");
  errEl.textContent = "";
  try {
    const res = await apiFetch("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({
        nombre_completo: document.getElementById("reg-nombre").value,
        email: document.getElementById("reg-email").value,
        password: document.getElementById("reg-pass").value,
        vehiculo: document.getElementById("reg-vehiculo").value,
        rendimiento_km_l: Number(document.getElementById("reg-rend").value),
        plataforma_preferida: document.getElementById("reg-plat").value,
        plan_suscripcion: document.getElementById("reg-plan").value,
      }),
    });
    STATE.token = res.access_token;
    STATE.usuario = res.usuario;
    localStorage.setItem("rutaoro_token", STATE.token);
    closeAuthModal();
    renderAuthHeader();
    toast(`Cuenta creada con éxito: ${STATE.usuario.nombre_completo}`);
    switchView("bitacora");
  } catch (e) {
    errEl.textContent = e.message;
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
    const res = await apiFetch("/api/auth/me");
    STATE.usuario = res.usuario;
  } catch (_) {
    STATE.token = null;
    localStorage.removeItem("rutaoro_token");
  }
  renderAuthHeader();
}

// ----------------------------------------------------------------------------
// CENTRO DE COMANDO
// ----------------------------------------------------------------------------
async function cargarDashboard() {
  if (!STATE.resumenData) STATE.resumenData = await apiFetch("/api/resumen-ejecutivo");
  const d = STATE.resumenData;
  document.getElementById("kpi-ganancia").textContent = fmtMXN(d.kpis.ganancia_neta_promedio);
  document.getElementById("kpi-mejor-zona").textContent = cleanZoneName(d.kpis.mejor_zona_nombre);
  document.getElementById("kpi-mejor-zona-val").textContent = `${fmtMXN(d.kpis.mejor_zona_ganancia)} neto/viaje`;
  document.getElementById("kpi-pico").textContent = fmtMXN(d.kpis.pico_pronostico_mxn);
  document.getElementById("kpi-pico-hora").textContent = `Hora pico: ${d.kpis.pico_pronostico_hora.slice(11, 16)} h`;
  document.getElementById("dash-clima-badge").textContent = `${d.clima_actual.temperatura_c} °C · ${d.clima_actual.descripcion}`;

  const tbody = document.querySelector("#tbl-dash-zonas tbody");
  tbody.innerHTML = d.zonas.map(z => `
    <tr>
      <td><strong>${cleanZoneName(z.zona)}</strong></td>
      <td class="num">${z.viajes}</td>
      <td class="num text-emerald"><strong>${fmtMXN(z.ganancia_neta_media)}</strong></td>
      <td class="num">${z.tarifa_media}x</td>
      <td class="num nowrap">${z.espera_media_min} min</td>
      <td class="num nowrap">${z.dist_hub_km} km</td>
    </tr>
  `).join("");

  renderDashboardCharts();
}

function renderDashboardCharts() {
  const d = STATE.resumenData;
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
          fill: true,
          tension: 0.35,
          borderWidth: 2,
        },
        {
          label: "Límite Superior 95%",
          data: d.pronostico_ganancia_24h.map(x => x.lim_sup),
          borderColor: "rgba(4, 120, 87, 0.5)",
          borderDash: [5, 5],
          pointRadius: 0,
        },
        {
          label: "Límite Inferior 95%",
          data: d.pronostico_ganancia_24h.map(x => x.lim_inf),
          borderColor: "rgba(100, 116, 139, 0.45)",
          borderDash: [5, 5],
          pointRadius: 0,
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
          type: "line",
          label: "Temperatura (°C)",
          data: climaSlice.map(x => x.temp_c),
          borderColor: "#b45309",
          yAxisID: "y",
          tension: 0.3,
          borderWidth: 2,
        },
        {
          type: "bar",
          label: "Probabilidad Lluvia (%)",
          data: climaSlice.map(x => x.prob_lluvia),
          backgroundColor: "rgba(29, 78, 216, 0.45)",
          yAxisID: "y1",
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { position: "left", title: { display: true, text: "°C" } },
        y1: { position: "right", min: 0, max: 100, grid: { drawOnChartArea: false }, title: { display: true, text: "% Lluvia" } },
      },
    },
  });

  makeChart("chart-dash-plataformas", {
    type: "bar",
    data: {
      labels: d.plataformas.map(p => p.plataforma),
      datasets: [{
        label: "Ganancia Neta Media ($ MXN)",
        data: d.plataformas.map(p => p.ganancia_neta_media),
        backgroundColor: ["#1d4ed8", "#047857", "#475569"],
        borderRadius: 6,
      }],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });
}

// ----------------------------------------------------------------------------
// MAPA GEOESPACIAL OSM + RADAR UTM-13N
// ----------------------------------------------------------------------------
async function cargarMapa() {
  if (!STATE.mapaData) STATE.mapaData = await apiFetch("/api/mapa/completo");
  const m = STATE.mapaData;
  document.getElementById("mapa-sub").textContent =
    `${m.fuente_osm} · ${m.zonas.length} corredores estratégicos · Proyección métrica EPSG:32613 (UTM Zona 13N)`;

  if (!STATE.map && typeof L !== "undefined") {
    const lightTiles = L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
      attribution: "&copy; OpenStreetMap &copy; CARTO", maxZoom: 19,
    });
    const osmTiles = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors", maxZoom: 19,
    });
    const darkTiles = L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      attribution: "&copy; OpenStreetMap &copy; CARTO", maxZoom: 19,
    });
    const satTiles = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
      attribution: "Tiles &copy; Esri", maxZoom: 19,
    });

    STATE.map = L.map("leaflet-map", {
      center: [19.2550, -103.7250],
      zoom: 13,
      layers: [osmTiles],
    });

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
      L.circle([z.lat, z.lon], {
        radius: z.radio_m, color: z.color, weight: 2, fillOpacity: 0.12,
      }).bindPopup(`
        <div style="font-size:13px; color:#0f172a;">
          <b>${cleanZoneName(z.zona)}</b><br>
          Ganancia media: <b>${fmtMXN(z.ganancia_neta_media)}</b><br>
          Tarifa dinámica: ${z.tarifa_media}x<br>
          Espera media: ${z.espera_media} min<br>
          Comercios OSM: ${z.pois_reales_osm}
        </div>
      `).addTo(STATE.layers.zonas);
    });

    STATE.layers.pois = L.markerClusterGroup ? L.markerClusterGroup({ chunkedLoading: true }) : L.layerGroup();
    STATE.layers.pois.addTo(STATE.map);
    filtrarMapaPOIs();

    STATE.map.on("click", e => consultarRadarPunto(e.latlng.lat, e.latlng.lng));
  }
}

function _colorCatOSM(cat) {
  const mapa = {
    restaurant: "#ea580c", fast_food: "#dc2626", cafe: "#059669",
    fuel: "#d97706", supermarket: "#2563eb", convenience: "#0891b2",
    pharmacy: "#16a34a", mall: "#7c3aed", hospital: "#e11d48", university: "#4f46e5",
  };
  return mapa[cat] || "#64748b";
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
    const marker = L.circleMarker([p.lat, p.lon], {
      radius: 6, color: "#fff", weight: 1.5, fillColor: color, fillOpacity: 0.92,
    });
    marker.bindPopup(`
      <div style="color:#0f172a; font-size:12.5px; min-width:190px;">
        <b>${p.nombre}</b><br>
        Categoría: <b>${p.categoria}</b><br>
        Zona: ${cleanZoneName(p.zona)}<br>
        Vialidad: ${p.calle}<br>
        Horario: ${p.horario}<br>
        <small style="color:#64748b;">Fuente: ${p.fuente}</small>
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

    document.getElementById("radar-resultado").innerHTML = `
      <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px;">
        <span class="tag tag-cobalt">${cleanZoneName(res.zona_asignada)}</span>
        <span class="tag tag-emerald num">${fmtMXN(res.proyeccion_mxn_hora)}/h est.</span>
      </div>
      <div class="radar-item">Tarifa dinámica esperada: <strong class="num">${res.tarifa_dinamica_esperada}x</strong> · ${fmtMXN(res.ganancia_por_viaje_est)}/viaje</div>
      ${gasHtml}
      <div style="margin-top:8px; font-weight:700;">Top 5 Hubs Comerciales (UTM-13N):</div>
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

// ----------------------------------------------------------------------------
// SIMULADOR 24/7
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
  const mapRend = { motocicleta: 35, auto_compacto: 14.5, auto_hibrido: 22, moto_electrica: 75 };
  document.getElementById("sim-rendimiento").value = mapRend[document.getElementById("sim-vehiculo").value] || 35;
  ejecutarSimulador();
}

async function ejecutarSimulador() {
  try {
    const payload = {
      plataforma: document.getElementById("sim-plataforma").value,
      zona: document.getElementById("sim-zona").value,
      vehiculo: document.getElementById("sim-vehiculo").value,
      rendimiento_km_l: Number(document.getElementById("sim-rendimiento").value || 35),
      precio_gasolina_l: Number(document.getElementById("sim-gasolina").value || 24.5),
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
  document.getElementById("sim-neta-turno").textContent = fmtMXN(rt.ganancia_neta_turno_mxn);
  document.getElementById("sim-viajes-turno").textContent = `${rt.viajes_estimados_turno} entregas en ${rt.horas_totales} h`;
  document.getElementById("sim-mxn-hora").textContent = `${fmtMXN(rt.mxn_por_hora)}/h`;
  document.getElementById("sim-km-turno").textContent = `Recorrido est.: ${rt.km_totales_turno} km`;
  document.getElementById("sim-gas-turno").textContent = `-${fmtMXN(rt.costo_gasolina_mxn)}`;
  document.getElementById("sim-comision-turno").textContent = `Comisión plataforma: ${fmtMXN(rt.comision_app_mxn)}`;
  document.getElementById("sim-semanal").textContent = fmtMXN(rt.proyeccion_semanal_mxn);
  document.getElementById("sim-mensual").textContent = `Mes (${rt.dias_por_semana}d/sem): ${fmtMXN(rt.proyeccion_mensual_mxn)}`;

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
    fila.valores.forEach(val => {
      const ratio = (val - vMin) / Math.max(vMax - vMin, 1);
      const rCol = Math.round(51 - ratio * 45);
      const gCol = Math.round(65 + ratio * 110);
      const bCol = Math.round(85 + ratio * 15);
      html += `<td class="hm-cell" style="background:rgb(${rCol},${gCol},${bCol})" title="${fila.dia}: $${val} MXN/h">${Math.round(val)}</td>`;
    });
    html += `</tr>`;
  });
  html += `</tbody></table>`;
  document.getElementById("heatmap-7x24").innerHTML = html;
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
        plataforma: p.plataforma,
        zona: p.zona,
        vehiculo: p.vehiculo,
        precio_gasolina: p.precio_gasolina_l,
        horas_seleccionadas: p.horas_seleccionadas.join(","),
        dias_semana: p.dias_semana.join(","),
        clima_simulado: p.clima_simulado,
        estrategia: p.estrategia_espera,
        ganancia_bruta_est: rt.ingreso_antes_gasolina_mxn,
        comision_est: rt.comision_app_mxn,
        costo_gasolina_est: rt.costo_gasolina_mxn,
        ganancia_neta_est: rt.ganancia_neta_turno_mxn,
        mxn_por_hora: rt.mxn_por_hora,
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
// MI CUENTA Y BITÁCORA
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

  const acum = bitRes.resumen.ganancia_neta_acumulada;
  const pct = Math.min(100, Math.round((acum / Math.max(u.meta_semanal_mxn, 1)) * 100));
  document.getElementById("bit-acumulado").textContent = `${fmtMXN(acum)} acumulados (${pct}%)`;
  document.getElementById("bit-meta-objetivo").textContent = `Meta: ${fmtMXN(u.meta_semanal_mxn)}`;
  document.getElementById("bit-progress").style.width = `${pct}%`;
  document.getElementById("bit-count").textContent = bitRes.resumen.total_turnos;
  document.getElementById("bit-hrs").textContent = `${bitRes.resumen.horas_acumuladas} h`;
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

  document.querySelector("#tbl-roman-roadmap tbody").innerHTML = ing.entregas_roman.map(e => `
    <tr>
      <td><strong>${e.entrega}</strong></td>
      <td class="nowrap"><span class="tag">${e.ponderacion}</span></td>
      <td><span class="tag ${e.estado.includes("Completado") ? "tag-emerald" : "tag-cobalt"}">${e.estado}</span></td>
      <td class="muted-xs">${e.logros}</td>
    </tr>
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
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { title: { display: true, text: "Milisegundos (ms)" } } },
    },
  });

  document.querySelector("#tbl-bronce-vs-oro tbody").innerHTML = ing.comparativa_bronce_oro.map(r => `
    <tr>
      <td class="nowrap"><code>${r.id_registro}</code></td>
      <td class="muted-xs">${r.bronce_fecha} &rarr; <strong>${r.oro_fecha}</strong></td>
      <td>${r.bronce_plataforma} &rarr; <strong>${r.oro_plataforma}</strong></td>
      <td class="num">${r.bronce_ganancia} &rarr; <strong class="text-emerald">${fmtMXN(r.oro_ganancia_neta)}</strong></td>
      <td class="num">${r.bronce_distancia} &rarr; <strong>${r.oro_distancia_km} km</strong></td>
      <td class="muted-xs">${r.hub_utm13n}</td>
      <td><code>${r.sha256_corto}</code></td>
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

// ----------------------------------------------------------------------------
// ESTADÍSTICA (MTRO. JOEL)
// ----------------------------------------------------------------------------
function switchStatTab(paneId, btnEl) {
  document.querySelectorAll(".stat-pane").forEach(p => p.classList.remove("active"));
  document.querySelectorAll(".subtab").forEach(b => b.classList.remove("active"));
  document.getElementById(paneId).classList.add("active");
  btnEl.classList.add("active");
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

  document.querySelector("#tbl-e1-modelos tbody").innerHTML = s.e1_modelos.map((m, idx) => `
    <tr>
      <td><strong>${m.modelo}</strong> ${idx === 0 ? '<span class="tag tag-emerald">Ganador</span>' : ""}</td>
      <td class="num">${m.MAE}</td><td class="num">${m.RMSE}</td><td class="num"><strong>${m.MAPE_pct}%</strong></td>
    </tr>
  `).join("");

  makeChart("chart-stat-e1", {
    type: "line",
    data: {
      labels: STATE.resumenData.pronostico_ganancia_24h.map(x => x.fecha_hora.slice(11, 16)),
      datasets: [
        { label: "Pronóstico Holt-Winters", data: STATE.resumenData.pronostico_ganancia_24h.map(x => x.pronostico), borderColor: "#047857", tension: 0.35, borderWidth: 2 },
        { label: "IC 95% Sup", data: STATE.resumenData.pronostico_ganancia_24h.map(x => x.lim_sup), borderColor: "rgba(180,83,9,0.5)", borderDash: [4,4], pointRadius: 0 },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  const turnos = ["Madrugada", "Mañana", "Tarde", "Noche"];
  const plats = ["Uber", "DiDi", "Mercado Libre Extra"];
  const colsPlat = { "Uber": "#1d4ed8", "DiDi": "#b45309", "Mercado Libre Extra": "#047857" };
  makeChart("chart-stat-interaccion", {
    type: "line",
    data: {
      labels: turnos,
      datasets: plats.map(pl => ({
        label: pl,
        borderColor: colsPlat[pl],
        backgroundColor: colsPlat[pl],
        tension: 0.2,
        borderWidth: 2,
        data: turnos.map(t => {
          const hit = s.e2_interaccion_medias.find(r => r.plataforma === pl && r.turno_horario === t);
          return hit ? hit.mean : null;
        }),
      })),
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  document.querySelector("#tbl-e2-anova tbody").innerHTML = s.e2_anova_2vias.map(a => `
    <tr>
      <td><code>${a[""] || a.Unnamed_0 || Object.values(a)[0]}</code></td>
      <td class="num nowrap">${Number(a.sum_sq || 0).toFixed(1)}</td>
      <td class="num nowrap">${a.df}</td>
      <td class="num nowrap">${a.F !== "" ? Number(a.F).toFixed(3) : "—"}</td>
      <td class="num nowrap">${a["PR(>F)"] !== "" ? Number(a["PR(>F)"]).toExponential(2) : "—"}</td>
    </tr>
  `).join("");

  document.querySelector("#tbl-e2-corridas tbody").innerHTML = s.e2_factorial_2_3.map(c => `
    <tr>
      <td class="num">#${c.Orden_Aleatorizado}</td><td>Bloque ${c.Bloque}</td>
      <td class="num">${c.A_Vectorizacion}</td><td class="num">${c.B_cKDTree}</td><td class="num">${c.C_ZSTD}</td>
      <td class="num"><strong>${c.Tiempo_ms} ms</strong></td>
    </tr>
  `).join("");

  const colorTurno = { Madrugada: "#64748b", "Mañana": "#d97706", Tarde: "#dc2626", Noche: "#1d4ed8" };
  makeChart("chart-stat-pca", {
    type: "scatter",
    data: {
      datasets: turnos.map(t => ({
        label: `Turno ${t}`,
        backgroundColor: colorTurno[t],
        pointRadius: 4,
        data: s.e3_pca_puntos.filter(p => p.turno === t).map(p => ({ x: p.pc1, y: p.pc2, id: p.id, gn: p.ganancia_neta })),
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { title: { display: true, text: "PC1: Índice Operativo (44.1%)" } },
        y: { title: { display: true, text: "PC2: Ambiente Térmico, Tarifa y Espera (23.5%)" } },
      },
      plugins: {
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.dataset.label} (${ctx.raw.id}): PC1=${ctx.raw.x}, PC2=${ctx.raw.y} ($${ctx.raw.gn})`,
          },
        },
      },
    },
  });

  document.querySelector("#tbl-e3-mv tbody").innerHTML = s.e3_multivariado_resumen.map(m => {
    const pv = (!m.p_valor || m.p_valor === "N/A") ? "—" : m.p_valor;
    return `<tr><td><strong>${m.tecnica}</strong></td><td>${m.estadistico}</td><td class="num nowrap">${m.valor}</td><td class="num nowrap">${pv}</td><td class="muted-xs">${m.interpretacion}</td></tr>`;
  }).join("");
}

// ----------------------------------------------------------------------------
// CALIDAD SELLO TDL, LINAJE SHA-256 & DESCARGAS (ISÍS)
// ----------------------------------------------------------------------------
async function cargarCalidad() {
  if (!STATE.calidadData) STATE.calidadData = await apiFetch("/api/calidad/auditoria");
  const c = STATE.calidadData;

  const totCov = c.cobertura_pruebas.find(r => r.modulo === "TOTAL PROYECTO");
  if (totCov) {
    const covOk = Number(totCov.cobertura_pct) >= 60.0;
    document.getElementById("sello-cov-txt").innerHTML = `Cobertura Tests: <strong class="num">${totCov.cobertura_pct}%</strong> (&ge;60%)`;
    const badgeEl = document.querySelector(".sello-badge-main");
    if (badgeEl) badgeEl.textContent = covOk ? "SELLO TDL VERIFICADO" : "SELLO EN REVISIÓN";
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

  makeChart("chart-cal-psp", {
    type: "line",
    data: {
      labels: c.psp_retrospectiva.map(p => p.etapa),
      datasets: [
        { label: "Densidad Defectos / Hora", data: c.psp_retrospectiva.map(p => p.defectos_por_hora), borderColor: "#b45309", yAxisID: "y", tension: 0.25, borderWidth: 2 },
        { label: "% Tiempo en Retrabajo", data: c.psp_retrospectiva.map(p => p.pct_tiempo_en_retrabajo), borderColor: "#1d4ed8", yAxisID: "y1", tension: 0.25, borderWidth: 2 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { position: "left", title: { display: true, text: "Def / hora" } },
        y1: { position: "right", grid: { drawOnChartArea: false }, title: { display: true, text: "% Retrabajo" } },
      },
    },
  });

  document.querySelector("#tbl-iso tbody").innerHTML = c.iso_evaluacion.map(i => `
    <tr>
      <td><span class="tag">${i.norma}</span></td>
      <td><strong>${i.caracteristica}</strong></td>
      <td class="muted-xs">${i.valor_medido}</td>
      <td class="num text-emerald"><strong>${i.calificacion}/100</strong></td>
    </tr>
  `).join("");

  document.getElementById("cuarentena-tot").textContent = c.cuarentena_total;
  document.querySelector("#tbl-cuarentena tbody").innerHTML = c.cuarentena_muestra.map(q => `
    <tr><td class="nowrap"><code>${q.id_registro}</code></td><td class="nowrap">${q.plataforma}</td><td>${q.columna_error}</td><td class="text-danger">${q.motivo_rechazo}</td></tr>
  `).join("");

  const sel = document.getElementById("linaje-select");
  if (sel.children.length === 0) {
    sel.innerHTML = c.ids_muestra_linaje.map(id => `<option value="${id}">${id}</option>`).join("");
    document.getElementById("linaje-input").value = c.ids_muestra_linaje[0] || "REG-GIG-0001";
    verificarLinajeSeleccionado(document.getElementById("linaje-input").value);
  }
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
  const savedTheme = localStorage.getItem("rutaoro_theme") || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  const lbl = document.getElementById("theme-label");
  if (lbl) lbl.textContent = savedTheme === "dark" ? "Modo Claro" : "Modo Oscuro";

  recalcularROI();
  await restoreSession();

  try {
    const [health, resumen] = await Promise.all([apiFetch("/api/health"), apiFetch("/api/resumen-ejecutivo")]);
    STATE.resumenData = resumen;
    document.getElementById("hm-viajes").textContent = health.registros_oro;
    document.getElementById("hm-pois").textContent = health.pois_mapa;
    const ca = resumen.clima_actual;
    document.getElementById("topbar-weather").textContent =
      `Colima: ${ca.temperatura_c}°C (${ca.descripcion}) · ${health.pois_mapa} POIs OSM`;
  } catch (e) {
    console.error(e);
    document.getElementById("topbar-weather").textContent = "Colima En Línea";
  }
}

window.addEventListener("DOMContentLoaded", bootstrap);
