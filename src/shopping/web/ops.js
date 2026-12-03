"use strict";
// Operator page: the whole carbon-aware cycle on one screen (signal -> mode -> placement -> worker -> scheduler -> assistant).
// Plain JS, no external requests. The operator token lives only in this page's memory: it is typed into a form, never put in a URL.
const main = document.querySelector("#ops-main");
const REFRESH_MS = 2500;
let token = "", timer = null, busy = false, controls = null, events = null;

function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) e.append(c.nodeType ? c : document.createTextNode(String(c)));
  return e;
}
let toastTimer = null;
function notify(msg, isError) {
  const el = document.querySelector("#toast"); el.textContent = msg; el.className = "toast" + (isError ? " err" : ""); el.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.hidden = true; }, 5000);
}
async function api(method, path, body) {
  const headers = { Authorization: "Bearer " + token };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const r = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const text = await r.text(); let data; try { data = JSON.parse(text); } catch (e) { data = text; }
  if (!r.ok) { const err = new Error((data && data.error) || r.statusText); err.status = r.status; throw err; }
  return data;
}
const num = (x, d = 1) => (x === null || x === undefined ? "–" : Number(x).toFixed(d));
const sci = (x) => (x === null || x === undefined ? "–" : x === 0 ? "0" : Number(x).toPrecision(2));
const clock = (iso) => { const d = new Date(iso); return isNaN(d) ? String(iso) : d.toLocaleTimeString("en-GB"); };
const ago = (s) => (s < 90 ? Math.round(s) + " s ago" : Math.round(s / 60) + " min ago");
const est = () => h("span", { class: "badge MISSING", title: "Estimate from configured factors, not a measurement" }, "ESTIMATE");
const card = (title, ...kids) => h("section", { class: "card", "aria-label": title }, h("h2", {}, title), kids);
const table = (head, rows) => h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, head.map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, rows)));

// ------------------------------------------------------------------ login
function showLogin(message) {
  clearInterval(timer); controls = null; events = null;
  const input = h("input", { type: "password", id: "token", autocomplete: "off", required: true });
  const form = h("form", { class: "card", onsubmit: async (e) => {
    e.preventDefault(); token = input.value; input.value = "";
    try { await api("GET", "/ops/mode"); start(); } catch (err) { token = ""; showLogin(err.status === 403 || err.status === 401 ? "Wrong operator token." : "Error: " + err.message); }
  } }, h("h2", {}, "Operator console"),
    h("p", { class: "muted" }, "Enter the operator token. It is sent only in a request header and is not stored."),
    message ? h("p", { role: "alert", class: "RED" }, message) : "",
    h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, "Operator token"), input), h("button", { class: "primary", type: "submit" }, "Sign in")));
  main.replaceChildren(form); input.focus();
}

// ------------------------------------------------------------------ the signal controls (built once, so typing is not interrupted)
const PRESETS = { GREEN: { intensity: 120, price: 0.10 }, AMBER: { intensity: 350, price: 0.15 }, RED: { intensity: 520, price: 0.35 } };
function buildControls(sim) {
  const intensity = h("input", { type: "number", id: "c-int", min: "0", max: "2000", step: "10", value: sim.intensity ?? "" });
  const price = h("input", { type: "number", id: "c-price", min: "-1", max: "10", step: "0.01", value: sim.price ?? "" });
  const renewable = h("input", { type: "checkbox", id: "c-ren", checked: !!sim.renewable });
  const send = async (body, ok) => { try { await api("PUT", "/ops/simulation", body); notify(ok); refresh(); } catch (e) { notify(e.message, true); } };
  const preset = (m) => h("button", { type: "button", class: "preset " + m, "data-preset": m, onclick: () => {
    intensity.value = PRESETS[m].intensity; price.value = PRESETS[m].price; renewable.checked = false;
    send({ ...PRESETS[m], renewable: false }, `Simulated signal set: ${m} preset (${PRESETS[m].intensity} gCO2e/kWh)`); } }, `${m} · ${PRESETS[m].intensity} g`);
  const node = card("Simulated energy signal",
    h("p", { class: "muted" }, "Sets the SIMULATED carbon intensity and price. The controller decides the mode from it within one control step."),
    h("div", { class: "row" }, preset("GREEN"), preset("AMBER"), preset("RED")),
    h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, "Carbon intensity (gCO2e/kWh)"), intensity), h("label", { class: "field" }, h("span", {}, "Price (EUR/kWh)"), price),
      h("label", { class: "check" }, renewable, "Renewable window open")),
    h("div", { class: "row" }, h("button", { type: "button", class: "primary", id: "c-apply", onclick: () => {
      const body = { intensity: intensity.value === "" ? undefined : Number(intensity.value), price: price.value === "" ? undefined : Number(price.value), renewable: renewable.checked };
      send(body, "Simulated signal set (custom values)"); } }, "Apply custom values"),
      h("button", { type: "button", id: "c-clear", onclick: async () => { try { await api("DELETE", "/ops/simulation"); notify("Simulation cleared: the time-of-day wave is used again"); refresh(); } catch (e) { notify(e.message, true); } } }, "Clear simulation"),
      h("button", { type: "button", id: "c-step", onclick: async () => { try { await api("POST", "/ops/step"); refresh(); } catch (e) { notify(e.message, true); } } }, "Run control loop now")),
    h("div", { class: "muted", id: "sim-state" }));
  return { node };
}

// ------------------------------------------------------------------ simulated market events (what-if), built once
const EVENT_PRESETS = [["datacenter-buildout", "Data-centre build-out (RAM prices up)"], ["ssd-surge", "SSD price surge"], ["sale", "Retailer sale (-8 %)"], ["supply-recovery", "Memory supply recovers"]];
function buildEvents() {
  const strength = h("input", { type: "number", id: "ev-strength", min: "0.1", max: "5", step: "0.1", value: "1" });
  const out = h("div", { id: "ev-result", class: "muted", "aria-live": "polite" }), list = h("div", { id: "ev-list" });
  const fire = (code, label) => h("button", { type: "button", class: "preset", "data-event": code, onclick: async () => {
    try {
      const res = await api("POST", "/ops/price-events", { code, strength: Number(strength.value) || 1 });
      const lo = Math.min(...res.changes.map((c) => c.effect_pct)), hi = Math.max(...res.changes.map((c) => c.effect_pct));
      out.textContent = `SIMULATED event "${res.title_en}": ${res.changes.length} new prices imported (${res.imported.status}), effect ${lo === hi ? num(lo) : num(lo) + " to " + num(hi)} % by laptop.`;
      notify("Simulated market event applied: see the laptop price history"); refresh();
    } catch (e) { notify(e.message, true); } } }, label);
  const node = card("Simulated market events (what-if)",
    h("p", { class: "muted" }, "Applies a SIMULATED market event to the synthetic prices: one new price per laptop and shop is imported through the normal importer. Memory-driven events raise prices in proportion to the laptop's RAM (or SSD), so large-RAM laptops move most. Open a laptop to see the jump in its price history."),
    h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, "Strength (multiplier of the preset effect)"), strength)),
    h("div", { class: "row" }, EVENT_PRESETS.map(([c, l]) => fire(c, l))), out, list);
  return { node, update(events) {
    list.replaceChildren(table(["Starts", "Event", "Driver", "Source"], events.slice().reverse().slice(0, 6).map((e) => h("tr", {}, h("td", {}, e.starts_on), h("td", {}, e.title_en), h("td", {}, e.driver), h("td", {}, e.source, " ", h("span", { class: "badge MISSING" }, "SIMULATED"))))));
  } };
}

// ------------------------------------------------------------------ rendering of the live cards
function modeCard(mode, sim) {
  const sig = mode.signals || {};
  return card("Operating mode", h("div", { class: "row" }, h("span", { class: "badge big " + mode.mode, id: "mode-badge" }, mode.mode),
    h("span", {}, `policy v${mode.policy_version}`), mode.override ? h("span", { class: "badge AMBER" }, `override ${mode.override.mode} until ${clock(mode.override.expires_at)}`) : h("span", { class: "muted" }, "no override")),
    h("div", {}, h("strong", {}, "Reason: "), mode.reason), h("div", { class: "muted" }, `since ${clock(mode.since)}`),
    h("div", { class: "row" }, h("span", { class: "chip" }, h("b", {}, "Carbon intensity"), h("span", {}, `${num(sig.intensity, 0)} gCO2e/kWh`)),
      h("span", { class: "chip" }, h("b", {}, "Price"), h("span", {}, `${num(sig.price, 3)} EUR/kWh`)),
      h("span", { class: "chip" }, h("b", {}, "Renewable"), h("span", {}, sig.renewable ? "yes" : "no")),
      h("span", { class: "chip" }, h("b", {}, "Signal"), h("span", {}, sim && sim.available && sim.intensity !== undefined && sim.active !== false ? "SIMULATED (operator)" : "simulated feed"))));
}
function placementCard(mode, rt, placement) {
  const target = rt.target_pool || mode.placement_target;
  const w = rt.worker.filter((x) => x.running)[0] || rt.worker[0];
  return card("Placement and worker pod",
    h("div", { class: "row" }, h("span", { class: "chip" }, h("b", {}, "Target node pool"), h("span", { id: "target-pool" }, target)),
      h("span", { class: "chip" }, h("b", {}, "Worker pod runs on"), h("span", { id: "worker-where" }, w ? `${w.node} (${w.pool ? "pool " + w.pool : "pool unknown"})` : "no heartbeat yet")),
      w ? h("span", { class: "chip" }, h("b", {}, "Worker pod"), h("span", {}, `${w.pod}, ${w.running ? "running" : "not responding"}, seen ${ago(w.age_s)}`)) : ""),
    h("h3", {}, "Nodes"), table(["Node", "Pool", "Taint energy-role", "Ready", "Pods of the worker"], rt.nodes.map((n) => h("tr", {}, h("td", {}, n.node), h("td", {}, n.pool), h("td", {}, n.blocked ? h("span", { class: "badge RED" }, "blocked (NoExecute)") : h("span", { class: "badge GREEN" }, "open")),
      h("td", {}, n.ready ? "yes" : "no"), h("td", {}, rt.worker.filter((x) => x.node === n.node && x.running).map((x) => x.pod).join(", ") || "–")))),
    h("h3", {}, "Last placement decisions"), table(["Time", "Mode", "Target", "Outcome", "Reason"], placement.decisions.slice(0, 5).map((d) => h("tr", {}, h("td", {}, clock(d.decided_at)), h("td", {}, h("span", { class: "badge " + d.mode }, d.mode)), h("td", {}, d.target_pool),
      h("td", {}, h("span", { class: "badge " + (d.outcome === "applied" ? "BUY_NOW" : d.outcome === "unchanged" ? "MISSING" : "AMBER") }, d.outcome)), h("td", {}, d.reason)))));
}
function schedulerCard(jobs, models) {
  const active = models.find((m) => m.active);
  return card("Forecast scheduler and model", h("div", { class: "row" }, h("span", { class: "chip" }, h("b", {}, "Active forecast model"), h("span", { id: "active-model" }, active ? active.model_id : "–")),
    active ? h("span", { class: "chip" }, h("b", {}, "MAE (baseline)"), h("span", {}, `${active.mae === null ? "–" : num(active.mae, 2)} (${active.baseline_mae === null ? "–" : num(active.baseline_mae, 2)})`)) : "",
    h("span", { class: "chip" }, h("b", {}, "Open jobs"), h("span", {}, jobs.open.length))),
    table(["Time", "Laptop", "Decision", "Reason", "Mode", h("span", {}, "gCO2e ", est())], jobs.log.slice(0, 7).map((j) => h("tr", {}, h("td", {}, clock(j.decided_at)), h("td", {}, j.laptop_id), h("td", {}, h("span", { class: "badge " + (j.decision === "run" ? "BUY_NOW" : "AMBER") }, j.decision)),
      h("td", {}, j.reason), h("td", {}, j.mode ? h("span", { class: "badge " + j.mode }, j.mode) : "–"), h("td", { class: "num" }, sci(j.gco2e))))));
}
const ROUTES = ["TEMPLATE", "SMALL", "LARGE", "CACHE", "REFUSED"];
function assistantCard(carbon) {
  const modes = ["GREEN", "AMBER", "RED"], count = (m, r) => (carbon.router.find((x) => x.mode === m && x.route === r) || { count: 0 }).count;
  return card("Assistant: router decisions by mode",
    table(["Mode", ...ROUTES, h("span", {}, "avg gCO2e per answer ", est())], modes.map((m) => h("tr", {}, h("td", {}, h("span", { class: "badge " + m }, m)), ROUTES.map((r) => h("td", { class: "num" }, count(m, r))),
      h("td", { class: "num" }, carbon.answers_by_mode[m] ? sci(carbon.answers_by_mode[m].average_gco2e) : "–")))),
    h("p", { class: "muted" }, "TEMPLATE answers call no model, so they are counted as 0 gCO2e. The router uses the template in RED."));
}
function estimateCard(carbon) {
  const j = carbon.jobs;
  return card("Estimated energy and emissions", h("p", {}, carbon.notice),
    h("div", { class: "row" }, h("span", { class: "chip" }, h("b", {}, "Forecast jobs run"), h("span", {}, j.n)),
      h("span", { class: "chip" }, h("b", {}, "Energy of jobs (kWh)"), h("span", { id: "est-kwh" }, sci(j.total_kwh))),
      h("span", { class: "chip" }, h("b", {}, "Emissions of jobs (gCO2e)"), h("span", {}, sci(j.total_gco2e))),
      h("span", { class: "chip" }, h("b", {}, "Average per job (gCO2e)"), h("span", {}, sci(j.average_gco2e)))),
    h("div", { class: "row" }, Object.entries(carbon.answers_by_mode).map(([m, v]) => h("span", { class: "chip" }, h("b", {}, `Per answer in ${m} (gCO2e)`), h("span", {}, `${sci(v.average_gco2e)} (n=${v.n})`)))));
}

async function refresh() {
  if (busy || !token) return; busy = true;
  try {
    const [mode, sim, placement, rt, jobs, models, carbon, evList] = await Promise.all(["mode", "simulation", "placement", "runtime", "jobs", "models", "carbon"].map((p) => api("GET", "/ops/" + p)).concat([api("GET", "/price-events")]));
    if (!controls) { controls = buildControls(sim); }
    if (!events) { events = buildEvents(); }
    events.update(evList);
    const live = h("div", { class: "ops-grid" }, modeCard(mode, sim), controls.node, events.node, placementCard(mode, rt, placement), schedulerCard(jobs, models), assistantCard(carbon), estimateCard(carbon));
    const active = document.activeElement;                       // keep the signal controls (and their focus and typed values) between refreshes
    main.replaceChildren(h("div", { class: "row" }, h("span", { class: "muted", id: "updated" }, `Updated ${new Date().toLocaleTimeString("en-GB")} · refreshes every ${REFRESH_MS / 1000} s`)), live);
    const state = controls.node.querySelector("#sim-state");
    state.textContent = sim.available ? `Current simulated values: ${num(sim.intensity, 0)} gCO2e/kWh, ${num(sim.price, 3)} EUR/kWh, renewable ${sim.renewable ? "yes" : "no"}` : (sim.reason || "Simulation is not available");
    if (active && active.id && active.closest && active.closest(".ops-grid")) { const again = document.getElementById(active.id); if (again) again.focus(); }
  } catch (e) {
    if (e.status === 401 || e.status === 403) { token = ""; showLogin("The session ended: enter the operator token again."); } else notify("Refresh failed: " + e.message, true);
  }
  busy = false;
}
function start() { main.replaceChildren(h("p", { class: "muted" }, "Loading…")); refresh(); clearInterval(timer); timer = setInterval(refresh, REFRESH_MS); }
document.querySelector("#skip").addEventListener("click", (e) => { e.preventDefault(); main.focus(); });
showLogin();
