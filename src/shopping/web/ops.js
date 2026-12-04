"use strict";
// Operator page: the whole carbon-aware cycle on one screen (signal -> mode -> placement -> worker -> scheduler -> assistant) in plain language, SK and EN.
// Plain JS, no external requests. The operator token lives only in this page's memory: it is typed into a form, never put in a URL.
const main = document.querySelector("#ops-main");
const REFRESH_MS = 2500;
let token = "", timer = null, busy = false, controls = null, events = null;
let lang = "en";
try { lang = localStorage.getItem("lang") || ((navigator.language || "en").toLowerCase().startsWith("sk") ? "sk" : "en"); } catch (e) { lang = "en"; }
if (lang !== "sk" && lang !== "en") lang = "en";
const T = (en, sk) => (lang === "sk" ? sk : en);                      // every visible text is given in both languages at the place where it is used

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
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.hidden = true; }, 6000);
}
async function api(method, path, body) {
  const headers = { Authorization: "Bearer " + token };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const r = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const text = await r.text(); let data; try { data = JSON.parse(text); } catch (e) { data = text; }
  if (!r.ok) { const err = new Error((data && data.error) || r.statusText); err.status = r.status; throw err; }
  return data;
}
const num = (x, d = 1) => (x === null || x === undefined ? "–" : Number(x).toFixed(d).replace(".", lang === "sk" ? "," : "."));
const sci = (x) => (x === null || x === undefined ? "–" : x === 0 ? "0" : Number(x).toPrecision(2));
const pct = (x) => (x === null || x === undefined ? "–" : (x > 0 ? "+" : "") + num(x, 1) + " %");
const clock = (iso) => { const d = new Date(iso); return isNaN(d) ? String(iso) : d.toLocaleTimeString(lang === "sk" ? "sk-SK" : "en-GB"); };
const ago = (s) => (s < 90 ? T(`${Math.round(s)} s ago`, `pred ${Math.round(s)} s`) : T(`${Math.round(s / 60)} min ago`, `pred ${Math.round(s / 60)} min`));
const est = () => h("span", { class: "badge MISSING", title: T("Estimate from configured factors, not a measurement", "Odhad z nastavených koeficientov, nie meranie") }, T("ESTIMATE", "ODHAD"));
const sim = () => h("span", { class: "badge MISSING" }, T("SIMULATED", "SIMULOVANÉ"));
const card = (title, ...kids) => h("section", { class: "card", "aria-label": title }, h("h2", {}, title), kids);
const table = (head, rows) => h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, head.map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, rows)));
const MODE_TEXT = {
  GREEN: () => T("Energy is clean and cheap. Everything runs normally.", "Energia je čistá a lacná. Všetko beží normálne."),
  AMBER: () => T("Energy is so-so. The shop uses a smaller AI model and heavy jobs wait.", "Energia je priemerná. Obchod používa menší AI model a náročné úlohy čakajú."),
  RED: () => T("Energy is dirty or expensive. No AI model answers, only fixed texts, and heavy jobs move to the eco server.", "Energia je špinavá alebo drahá. AI model neodpovedá, len pevné texty, a náročné úlohy sa presunú na eko server."),
};
const MODE_NAME = { GREEN: () => T("GREEN", "ZELENÁ"), AMBER: () => T("AMBER", "ORANŽOVÁ"), RED: () => T("RED", "ČERVENÁ") };

function applyLanguage() {
  document.documentElement.lang = lang;
  document.querySelector("#skip").textContent = T("Skip to content", "Preskočiť na obsah");
  document.querySelector("#ops-title").textContent = T("Smart Shopping: operator", "Smart Shopping: operátor");
  document.querySelector("#ops-shop").textContent = T("Shop", "Obchod");
  document.querySelector("#ops-foot").textContent = T("Energy, emission and cost figures are ESTIMATES from configured factors; the energy signal is simulated unless a real feed is configured.",
    "Údaje o energii, emisiách a nákladoch sú ODHADY z nastavených koeficientov; energetický signál je simulovaný, pokiaľ nie je nastavený skutočný zdroj.");
  document.querySelectorAll("#lang button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
}
document.querySelectorAll("#lang button").forEach((b) => b.addEventListener("click", () => {
  lang = b.dataset.lang; try { localStorage.setItem("lang", lang); } catch (e) { /* optional */ }
  applyLanguage(); controls = null; events = null; if (token) { main.replaceChildren(); refresh(); } else showLogin();
}));

// ------------------------------------------------------------------ login
function showLogin(message) {
  clearInterval(timer); controls = null; events = null; applyLanguage();
  const input = h("input", { type: "password", id: "token", autocomplete: "off", required: true });
  const form = h("form", { class: "card", onsubmit: async (e) => {
    e.preventDefault(); token = input.value; input.value = "";
    try { await api("GET", "/ops/mode"); start(); } catch (err) { token = ""; showLogin(err.status === 403 || err.status === 401 ? T("Wrong operator token.", "Nesprávny operátorský token.") : T("Error: ", "Chyba: ") + err.message); }
  } }, h("h2", {}, T("Operator console", "Operátorská konzola")),
    h("p", { class: "muted" }, T("Enter the operator token. It is sent only in a request header and is not stored.", "Zadajte operátorský token. Posiela sa len v hlavičke požiadavky a neukladá sa.")),
    message ? h("p", { role: "alert", class: "RED" }, message) : "",
    h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, T("Operator token", "Operátorský token")), input), h("button", { class: "primary", type: "submit" }, T("Sign in", "Prihlásiť"))));
  main.replaceChildren(form); input.focus();
}

// ------------------------------------------------------------------ controls built once, so typing is not interrupted
const PRESETS = { GREEN: { intensity: 120, price: 0.10 }, AMBER: { intensity: 350, price: 0.15 }, RED: { intensity: 520, price: 0.35 } };
// Optional scenarios: a short sequence of simulated energy situations, played step by step through the same
// operator endpoints as the buttons above. Everything stays simulated; the shop simply reacts to each step.
const STEP_SECONDS = 20;
const SCENARIOS = {
  peak: { name: () => T("Evening peak", "Večerná špička"),
    steps: [{ intensity: 120, price: 0.10 }, { intensity: 350, price: 0.15 }, { intensity: 520, price: 0.35 }, { intensity: 350, price: 0.15 }, { intensity: 120, price: 0.10 }],
    shopper: () => T("The shop goes from the normal mode to the careful mode and then to the saving mode, and back. The banner colour and text change, the AI assistant answers go from the full model to a short cached answer or a rule-based answer, and the price-watch worker is paused in the saving mode and resumes afterwards.",
      "Obchod prejde z bežného režimu do opatrného a potom do úsporného a späť. Zmení sa farba a text lišty, AI asistent prejde z plného modelu na krátku odpoveď z vyrovnávacej pamäte alebo pravidlovú odpoveď a úloha sledovania cien sa v úspornom režime pozastaví a potom pokračuje.") },
  mixed: { name: () => T("Mixed signals", "Zmiešané signály"),
    steps: [{ intensity: 520, price: 0.08 }, { intensity: 120, price: 0.35 }, { intensity: 350, price: 0.15, renewable: true }, { intensity: 120, price: 0.10 }],
    shopper: () => T("Cheap but dirty electricity, then clean but expensive electricity, then a renewable surplus. The stricter of the two signals decides, so the shopper sees the careful or saving mode in the first two steps and the normal mode again once renewable energy is available.",
      "Lacná, ale špinavá elektrina, potom čistá, ale drahá elektrina a nakoniec prebytok obnoviteľnej energie. Rozhoduje prísnejší zo signálov, takže nakupujúci vidí v prvých dvoch krokoch opatrný alebo úsporný režim a po získaní obnoviteľnej energie znova bežný režim.") },
};
let scenarioTimer = null;
function scenarioStatus(text) { const el = document.getElementById("sc-status"); if (el) el.textContent = text; }
function stopScenario(text) {
  if (scenarioTimer) { clearTimeout(scenarioTimer); scenarioTimer = null; }
  const run = document.getElementById("sc-run"), stop = document.getElementById("sc-stop");
  if (run) run.disabled = false; if (stop) stop.disabled = true;
  scenarioStatus(text || "");
}
async function playStep(key, i) {
  const sc = SCENARIOS[key]; if (!sc) return;
  if (i >= sc.steps.length) { stopScenario(T("Scenario finished. The last situation stays set until you change it.", "Scenár skončil. Posledná situácia zostáva nastavená, kým ju nezmeníte.")); return; }
  const step = { renewable: false, ...sc.steps[i] };
  scenarioStatus(T(`Step ${i + 1} of ${sc.steps.length}: ${step.intensity} g CO2/kWh, ${step.price.toFixed(2)} EUR/kWh${step.renewable ? ", renewable energy" : ""}. Next step in ${STEP_SECONDS} s.`,
    `Krok ${i + 1} z ${sc.steps.length}: ${step.intensity} g CO2/kWh, ${step.price.toFixed(2)} EUR/kWh${step.renewable ? ", obnoviteľná energia" : ""}. Ďalší krok o ${STEP_SECONDS} s.`));
  try { await api("PUT", "/ops/simulation", step); await applyNow(); } catch (e) { stopScenario(); notify(e.message, true); return; }
  scenarioTimer = setTimeout(() => playStep(key, i + 1), STEP_SECONDS * 1000);
}
async function applyNow() { try { await api("POST", "/ops/step"); } catch (e) { /* the controller runs on its own as well */ } await refresh(); }
function buildControls(simState) {
  const intensity = h("input", { type: "number", id: "c-int", min: "0", max: "2000", step: "10", value: simState.intensity ?? "" });
  const price = h("input", { type: "number", id: "c-price", min: "-1", max: "10", step: "0.01", value: simState.price ?? "" });
  const renewable = h("input", { type: "checkbox", id: "c-ren", checked: !!simState.renewable });
  const send = async (body, ok) => { stopScenario(); try { await api("PUT", "/ops/simulation", body); notify(ok); await applyNow(); } catch (e) { notify(e.message, true); } };
  const PNAME = { GREEN: () => T("Clean and cheap", "Čistá a lacná"), AMBER: () => T("So-so", "Priemerná"), RED: () => T("Dirty and expensive", "Špinavá a drahá") };
  const preset = (m) => h("button", { type: "button", class: "preset " + m, "data-preset": m, onclick: () => {
    intensity.value = PRESETS[m].intensity; price.value = PRESETS[m].price; renewable.checked = false;
    send({ ...PRESETS[m], renewable: false }, T(`Energy situation set: ${PNAME[m]()}. The mode changes within a few seconds.`, `Energetická situácia nastavená: ${PNAME[m]()}. Režim sa zmení za pár sekúnd.`)); } }, PNAME[m]());
  const ovMode = h("select", { id: "o-mode", "aria-label": T("Mode", "Režim") }, ["GREEN", "AMBER", "RED"].map((m) => h("option", { value: m }, MODE_NAME[m]())));
  const ovHours = h("select", { id: "o-hours", "aria-label": T("Hours", "Hodiny") }, [1, 2, 4, 8].map((x) => h("option", { value: x }, T(`${x} h`, `${x} h`))));
  const scSelect = h("select", { id: "sc-select", "aria-label": T("Scenario", "Scenár"), onchange: () => { scInfo.textContent = T("What the shopper sees: ", "Čo uvidí nakupujúci: ") + SCENARIOS[scSelect.value].shopper(); } },
    Object.entries(SCENARIOS).map(([k, v]) => h("option", { value: k }, v.name())));
  const scInfo = h("p", { class: "muted", id: "sc-info" }, T("What the shopper sees: ", "Čo uvidí nakupujúci: ") + SCENARIOS.peak.shopper());
  const node = card(T("Try it: change the energy situation", "Vyskúšajte: zmeňte energetickú situáciu"),
    h("p", { class: "muted" }, T("Pick a situation. The system reacts within seconds: the mode changes, the worker may move to another server and the shop's AI answers change.",
      "Vyberte situáciu. Systém zareaguje do pár sekúnd: zmení sa režim, úloha sa môže presunúť na iný server a zmenia sa AI odpovede v obchode.")),
    h("div", { class: "row" }, preset("GREEN"), preset("AMBER"), preset("RED"), h("button", { type: "button", id: "c-clear", onclick: async () => { stopScenario(); try { await api("DELETE", "/ops/simulation"); notify(T("Simulation cleared: the time-of-day wave is used again.", "Simulácia zrušená: znova sa používa denný priebeh.")); await applyNow(); } catch (e) { notify(e.message, true); } } }, T("Back to automatic", "Späť na automatiku"))),
    h("h3", {}, T("Or play a scenario", "Alebo prehrajte scenár")),
    h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, T("Scenario", "Scenár")), scSelect),
      h("button", { type: "button", class: "primary", id: "sc-run", onclick: () => { stopScenario(); document.getElementById("sc-run").disabled = true; document.getElementById("sc-stop").disabled = false; playStep(scSelect.value, 0); } }, T("Play scenario", "Prehrať scenár")),
      h("button", { type: "button", id: "sc-stop", disabled: true, onclick: () => stopScenario(T("Scenario stopped. The current situation stays set.", "Scenár zastavený. Aktuálna situácia zostáva nastavená.")) }, T("Stop", "Zastaviť"))),
    scInfo, h("div", { class: "muted", id: "sc-status", "aria-live": "polite" }),
    h("details", {}, h("summary", {}, T("Set exact values", "Nastaviť presné hodnoty")),
      h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, T("CO2 per kWh of electricity (g)", "CO2 na kWh elektriny (g)")), intensity), h("label", { class: "field" }, h("span", {}, T("Electricity price (EUR/kWh)", "Cena elektriny (EUR/kWh)")), price),
        h("label", { class: "check" }, renewable, T("Renewable energy available", "Obnoviteľná energia je k dispozícii")),
        h("button", { type: "button", class: "primary", id: "c-apply", onclick: () => {
          const body = { intensity: intensity.value === "" ? undefined : Number(intensity.value), price: price.value === "" ? undefined : Number(price.value), renewable: renewable.checked };
          send(body, T("Values set.", "Hodnoty nastavené.")); } }, T("Apply", "Použiť")))),
    h("div", { class: "muted", id: "sim-state" }),
    h("h3", {}, T("Or force a mode by hand", "Alebo vynúťte režim ručne")),
    h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, T("Mode", "Režim")), ovMode), h("label", { class: "field" }, h("span", {}, T("For", "Na")), ovHours),
      h("button", { type: "button", class: "primary", id: "o-apply", onclick: async () => { try { await api("PUT", "/ops/mode-override", { mode: ovMode.value, hours: Number(ovHours.value) }); notify(T(`Mode forced to ${MODE_NAME[ovMode.value]()}.`, `Režim vynútený na ${MODE_NAME[ovMode.value]()}.`)); await applyNow(); } catch (e) { notify(e.message, true); } } }, T("Force mode", "Vynútiť režim")),
      h("button", { type: "button", id: "o-clear", onclick: async () => { try { await api("DELETE", "/ops/mode-override"); notify(T("Manual mode removed: the system decides again.", "Ručný režim zrušený: rozhoduje znova systém.")); await applyNow(); } catch (e) { notify(e.message, true); } } }, T("Remove forced mode", "Zrušiť vynútený režim"))));
  return { node };
}

// ------------------------------------------------------------------ simulated market events (what-if), built once
function buildEvents(presetInfo) {
  const strength = h("select", { id: "ev-strength", "aria-label": T("Strength", "Sila") }, [["0.5", T("weak", "slabá")], ["1", T("normal", "bežná")], ["2", T("strong", "silná")]].map(([v, l]) => h("option", { value: v, selected: v === "1" }, l)));
  const brand = h("select", { id: "ev-brand", "aria-label": T("Brand", "Značka") }, presetInfo.brands.map((b) => h("option", { value: b, selected: b === "Delta" }, b)));
  const out = h("div", { id: "ev-result", "aria-live": "polite" }), list = h("div", { id: "ev-list" });
  const show = (res) => {
    const rows = res.projection.slice().sort((a, b) => Math.abs(b.peak_pct) - Math.abs(a.peak_pct)).slice(0, 8);
    out.replaceChildren(h("h3", {}, T("SIMULATED event: ", "SIMULOVANÁ udalosť: ") + (lang === "sk" ? res.title_sk : res.title_en) + (res.brand ? " (" + res.brand + ")" : "")),
      h("p", {}, lang === "sk" ? res.desc_sk : res.desc_en),
      h("p", { class: "muted" }, T(`${res.changes.length} new prices were imported now. The table shows the expected price change against the price before the event (biggest changes first).`,
        `Práve sa nahralo ${res.changes.length} nových cien. Tabuľka ukazuje očakávanú zmenu ceny oproti cene pred udalosťou (najväčšie zmeny hore).`)),
      table([T("Laptop", "Notebook"), T("Now", "Teraz"), T("In a week", "O týždeň"), T("In a month", "O mesiac"), T("In 6 months", "O pol roka")],
        rows.map((r) => h("tr", {}, h("td", {}, r.name), [r.now_pct, r.week_pct, r.month_pct, r.half_year_pct].map((v) => h("td", { class: "num " + (v > 0 ? "WAIT" : v < 0 ? "BUY_NOW" : "") }, pct(v)))))),
      h("p", { class: "muted" }, T("Open a laptop in the shop to see the jump in its price history and the simulated outlook.", "Otvorte notebook v obchode a uvidíte skok v histórii ceny a simulovaný výhľad.")));
  };
  const fire = (p) => h("button", { type: "button", class: "event-btn", "data-event": p.code, onclick: async () => {
    try {
      const body = { code: p.code, strength: Number(strength.value) || 1 }; if (p.needs_brand) body.brand = brand.value;
      show(await api("POST", "/ops/price-events", body)); notify(T("Simulated market event applied.", "Simulovaná trhová udalosť bola použitá.")); refresh();
    } catch (e) { notify(e.message, true); } } },
    h("strong", {}, lang === "sk" ? p.title_sk : p.title_en), h("span", { class: "muted" }, lang === "sk" ? p.desc_sk : p.desc_en));
  const node = card(T("Simulate a market event", "Simulujte udalosť na trhu"),
    h("p", { class: "muted" }, T("Pick an event. Prices of the demo laptops change a little right away and then keep moving over the next week, month and half a year. The data is synthetic.",
      "Vyberte udalosť. Ceny ukážkových notebookov sa trochu zmenia hneď a potom sa ďalej menia počas týždňa, mesiaca a pol roka. Dáta sú syntetické.")),
    h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, T("Strength", "Sila")), strength), h("label", { class: "field" }, h("span", {}, T("Brand (only for the brand event)", "Značka (len pre udalosť so značkou)")), brand)),
    h("div", { class: "event-list" }, presetInfo.presets.map(fire)), out, list);
  return { node, update(evs) {
    list.replaceChildren(h("h3", {}, T("Recent events", "Posledné udalosti")), table([T("Starts", "Začiatok"), T("Event", "Udalosť"), T("Source", "Zdroj")], evs.slice().reverse().slice(0, 6).map((e) => h("tr", {}, h("td", {}, e.starts_on), h("td", {}, lang === "sk" ? e.title_sk : e.title_en), h("td", {}, e.source === "operator" ? T("operator", "operátor") : T("demo history", "demo história"), " ", sim())))));
  } };
}

// ------------------------------------------------------------------ live cards
function modeCard(mode, simState) {
  const sig = mode.signals || {};
  const level = sig.intensity === null || sig.intensity === undefined ? "" : sig.intensity < 200 ? T("low", "nízke") : sig.intensity < 400 ? T("medium", "stredné") : T("high", "vysoké");
  return card(T("What is happening now", "Čo sa deje teraz"),
    h("div", { class: "row" }, h("span", { class: "badge big " + mode.mode, id: "mode-badge" }, mode.mode), (MODE_NAME[mode.mode]() !== mode.mode ? h("span", { id: "mode-name" }, MODE_NAME[mode.mode]()) : "")),
    h("p", {}, MODE_TEXT[mode.mode]()),
    mode.override ? h("p", {}, h("span", { class: "badge AMBER" }, T("forced by hand", "vynútený ručne")), " ", T(`${MODE_NAME[mode.override.mode]()} until ${clock(mode.override.expires_at)}`, `${MODE_NAME[mode.override.mode]()} do ${clock(mode.override.expires_at)}`)) : "",
    h("div", { class: "row" }, h("span", { class: "chip" }, h("b", {}, T("CO2 of electricity", "CO2 elektriny")), h("span", {}, `${num(sig.intensity, 0)} g/kWh ${level ? "(" + level + ")" : ""}`)),
      h("span", { class: "chip" }, h("b", {}, T("Electricity price", "Cena elektriny")), h("span", {}, `${num(sig.price, 3)} EUR/kWh`)),
      h("span", { class: "chip" }, h("b", {}, T("Renewable energy", "Obnoviteľná energia")), h("span", {}, sig.renewable ? T("yes", "áno") : T("no", "nie"))),
      h("span", { class: "chip" }, h("b", {}, T("Signal", "Signál")), h("span", {}, simState && simState.available && simState.intensity !== undefined && simState.active !== false ? T("SIMULATED (operator)", "SIMULOVANÝ (operátor)") : T("simulated daily wave", "simulovaný denný priebeh")))));
}
function placementCard(mode, rt, placement) {
  const target = rt.target_pool || mode.placement_target;
  const w = rt.worker.filter((x) => x.running)[0] || rt.worker[0];
  const POOL = { standard: T("standard server", "štandardný server"), eco: T("eco server", "eko server") };
  return card(T("Where the background work runs", "Kde beží práca na pozadí"),
    h("p", { class: "muted" }, T("In RED mode the heavy forecasting work moves to the eco server (green energy). The shop keeps answering.", "V režime RED sa náročné počítanie predpovedí presunie na eko server (zelená energia). Obchod medzitým odpovedá ďalej.")),
    h("div", { class: "row" }, h("span", { class: "chip" }, h("b", {}, T("Work should run on", "Práca má bežať na")), h("span", { id: "target-pool", "data-pool": target }, POOL[target] || target)),
      h("span", { class: "chip" }, h("b", {}, T("It runs now on", "Teraz beží na")), h("span", { id: "worker-where" }, w ? `${w.node} (${w.pool ? w.pool : "?"})` : T("no signal yet", "zatiaľ bez signálu"))),
      w ? h("span", { class: "chip" }, h("b", {}, T("Worker", "Pracovník")), h("span", {}, `${w.pod}, ${w.running ? T("running", "beží") : T("not responding", "neodpovedá")}, ${ago(w.age_s)}`)) : ""),
    h("h3", {}, T("Servers", "Servery")), table([T("Server", "Server"), T("Pool", "Skupina"), T("Closed for normal work", "Zatvorený pre bežnú prácu"), T("Ready", "Pripravený"), T("Worker here", "Pracovník tu")], rt.nodes.map((n) => h("tr", {}, h("td", {}, n.node), h("td", {}, n.pool), h("td", {}, n.blocked ? T("yes", "áno") : T("no", "nie")),
      h("td", {}, n.ready ? T("yes", "áno") : T("no", "nie")), h("td", {}, rt.worker.filter((x) => x.node === n.node && x.running).map((x) => x.pod).join(", ") || "–")))),
    h("h3", {}, T("Latest moves", "Posledné presuny")), table([T("Time", "Čas"), T("Mode", "Režim"), T("Target", "Cieľ"), T("Result", "Výsledok")], placement.decisions.slice(0, 4).map((d) => h("tr", {}, h("td", {}, clock(d.decided_at)), h("td", {}, h("span", { class: "badge " + d.mode }, d.mode)), h("td", {}, d.target_pool),
      h("td", {}, h("span", { class: "badge " + (d.outcome === "applied" ? "BUY_NOW" : d.outcome === "unchanged" ? "MISSING" : "AMBER") }, d.outcome))))));
}
function schedulerCard(jobs, models) {
  const active = models.find((m) => m.active);
  const DEC = { run: T("ran", "spustená"), defer: T("postponed", "odložená"), deferred: T("postponed", "odložená"), skip: T("skipped", "preskočená") };
  return card(T("Price forecasts (background jobs)", "Predpovede cien (úlohy na pozadí)"),
    h("p", { class: "muted" }, T("Forecasts are heavy to compute, so in AMBER and RED mode some of them wait for cleaner energy.", "Predpovede sú náročné na výpočet, preto v režimoch AMBER a RED niektoré čakajú na čistejšiu energiu.")),
    h("div", { class: "row" }, h("span", { class: "chip" }, h("b", {}, T("Forecast model", "Model predpovede")), h("span", { id: "active-model" }, active ? active.model_id : "–")),
      h("span", { class: "chip" }, h("b", {}, T("Waiting jobs", "Čakajúce úlohy")), h("span", {}, jobs.open.length))),
    table([T("Time", "Čas"), T("Laptop", "Notebook"), T("What happened", "Čo sa stalo"), T("Mode", "Režim"), h("span", {}, "gCO2e ", est())], jobs.log.slice(0, 5).map((j) => h("tr", {}, h("td", {}, clock(j.decided_at)), h("td", {}, j.laptop_id), h("td", {}, DEC[j.decision] || j.decision),
      h("td", {}, j.mode ? h("span", { class: "badge " + j.mode }, j.mode) : "–"), h("td", { class: "num" }, sci(j.gco2e))))));
}
const ROUTES = { TEMPLATE: () => T("fixed text", "pevný text"), SMALL: () => T("small model", "malý model"), LARGE: () => T("large model", "veľký model"), CACHE: () => T("saved answer", "uložená odpoveď"), REFUSED: () => T("refused", "odmietnuté") };
function assistantCard(carbon) {
  const modes = ["GREEN", "AMBER", "RED"], count = (m, r) => (carbon.router.find((x) => x.mode === m && x.route === r) || { count: 0 }).count;
  const j = carbon.jobs;
  return card(T("AI assistant and energy use", "AI asistent a spotreba energie"),
    h("p", { class: "muted" }, T("How the assistant answered in each mode. A fixed text calls no AI model, so it has no model energy; the small overhead of the API that serves the answer is still counted.", "Ako asistent odpovedal v jednotlivých režimoch. Pevný text nevolá AI model, takže nemá energiu modelu; malá réžia API, ktoré odpoveď doručí, sa stále počíta.")),
    table([T("Mode", "Režim"), ...Object.keys(ROUTES).map((r) => ROUTES[r]())],
      modes.map((m) => h("tr", {}, h("td", {}, h("span", { class: "badge " + m }, m)), Object.keys(ROUTES).map((r) => h("td", { class: "num" }, count(m, r)))))),
    h("div", { class: "row", id: "models-used" }, ...(carbon.models || []).filter((x) => x.model !== "none").map((x) => h("span", { class: "chip" }, h("b", {}, x.model === "local:stand-in" ? "local:stand-in" : x.model),
      h("span", { class: x.model === "local:stand-in" ? "stand-in" : "" }, x.model === "local:stand-in" ? T("stand-in (template, not a language model)", "náhradný model (šablóna, nie jazykový model)") : T("language model", "jazykový model")), h("span", {}, ` ${x.count}`)))),
    h("p", { class: "muted" }, T("Estimated per answer, average by mode:", "Odhad na odpoveď, priemer podľa režimu:")),
    table([T("Mode", "Režim"), h("span", {}, T("model gCO2e ", "model gCO2e "), est()), h("span", {}, T("API gCO2e ", "API gCO2e "), est()), h("span", {}, T("SCI gCO2e (model + API + M) ", "SCI gCO2e (model + API + M) "), est()), h("span", {}, T("cost EUR ", "cena EUR "), est())],
      modes.map((m) => { const a = carbon.answers_by_mode[m]; return h("tr", {}, h("td", {}, h("span", { class: "badge " + m }, m)),
        h("td", { class: "num answer-model", "data-mode": m }, a ? sci(a.average_model_gco2e ?? a.average_gco2e) : "–"), h("td", { class: "num answer-api", "data-mode": m }, a ? sci(a.average_api_gco2e) : "–"), h("td", { class: "num answer-sci", "data-mode": m }, a ? sci(a.average_sci_gco2e) : "–"), h("td", { class: "num answer-cost", "data-mode": m }, a ? sci(a.average_cost_eur) : "–")); })),
    h("div", { class: "row" }, h("span", { class: "chip" }, h("b", {}, T("Forecast jobs run", "Spustené predpovede")), h("span", {}, j.n)),
      h("span", { class: "chip" }, h("b", {}, T("Energy of jobs (kWh)", "Energia úloh (kWh)")), h("span", { id: "est-kwh" }, sci(j.total_kwh))),
      h("span", { class: "chip" }, h("b", {}, T("Emissions of jobs (gCO2e)", "Emisie úloh (gCO2e)")), h("span", {}, sci(j.total_gco2e)), est()),
      h("span", { class: "chip" }, h("b", {}, T("Cost of jobs (EUR)", "Cena úloh (EUR)")), h("span", { id: "est-cost" }, sci(j.total_cost_eur)), est()),
      h("span", { class: "chip" }, h("b", {}, T("SCI per job (gCO2e)", "SCI na úlohu (gCO2e)")), h("span", { id: "est-sci-job" }, sci(j.average_sci_gco2e)), est())),
    h("p", { class: "muted" }, T("Cost = estimated energy x the simulated electricity price. SCI adds the share of the server's manufacturing carbon (assumed figures) to the emissions of one answer or one job; the idle power of the servers is reported separately.", "Cena = odhadovaná energia × simulovaná cena elektriny. SCI pripočíta k emisiám jednej odpovede alebo úlohy podiel emisií z výroby servera (predpokladané hodnoty); voľnobeh serverov sa uvádza zvlášť.")),
    carbon.idle ? h("div", { class: "row" }, ...["standard", "eco"].map((pool) => h("span", { class: "chip" }, h("b", {}, T("Idle power, ", "Voľnobeh, ") + pool + " (W)"), h("span", { class: "idle-w", "data-pool": pool }, sci(carbon.idle.power_w_by_pool[pool])), est()))) : "",
    h("p", { class: "muted" }, carbon.notice));
}

async function refresh() {
  if (busy || !token) return; busy = true;
  try {
    const [mode, simState, placement, rt, jobs, models, carbon, evList] = await Promise.all(["mode", "simulation", "placement", "runtime", "jobs", "models", "carbon"].map((p) => api("GET", "/ops/" + p)).concat([api("GET", "/price-events")]));
    if (!controls) controls = buildControls(simState);
    if (!events) events = buildEvents(await api("GET", "/ops/price-event-presets"));
    events.update(evList);
    const live = h("div", { class: "ops-grid" }, modeCard(mode, simState), controls.node, events.node, placementCard(mode, rt, placement), schedulerCard(jobs, models), assistantCard(carbon));
    const active = document.activeElement;                       // keep the controls (and their focus and typed values) between refreshes
    main.replaceChildren(h("div", { class: "row" }, h("span", { class: "muted", id: "updated" }, T(`Updated ${new Date().toLocaleTimeString("en-GB")} · refreshes every ${REFRESH_MS / 1000} s`, `Aktualizované ${new Date().toLocaleTimeString("sk-SK")} · obnovuje sa každých ${REFRESH_MS / 1000} s`))), live);
    controls.node.querySelector("#sim-state").textContent = simState.available ? T(`Current simulated values: ${num(simState.intensity, 0)} g CO2/kWh, ${num(simState.price, 3)} EUR/kWh`, `Aktuálne simulované hodnoty: ${num(simState.intensity, 0)} g CO2/kWh, ${num(simState.price, 3)} EUR/kWh`) : (simState.reason || T("Simulation is not available.", "Simulácia nie je dostupná."));
    if (active && active.id && active.closest && active.closest(".ops-grid")) { const again = document.getElementById(active.id); if (again) again.focus(); }
  } catch (e) {
    if (e.status === 401 || e.status === 403) { token = ""; showLogin(T("The session ended: enter the operator token again.", "Relácia skončila: zadajte operátorský token znova.")); } else notify(T("Refresh failed: ", "Obnovenie zlyhalo: ") + e.message, true);
  }
  busy = false;
}
function start() { main.replaceChildren(h("p", { class: "muted" }, T("Loading…", "Načítavam…"))); refresh(); clearInterval(timer); timer = setInterval(refresh, REFRESH_MS); }
applyLanguage(); showLogin();
document.querySelector("#skip").addEventListener("click", (e) => { e.preventDefault(); main.focus(); });
