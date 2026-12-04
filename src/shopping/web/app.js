"use strict";
// Smart Shopping web UI: plain HTML/CSS/JS, no framework, no external requests. Charts are inline SVG.
const $ = (s) => document.querySelector(s);
const main = $("#main");
const SVGNS = "http://www.w3.org/2000/svg";

function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) e.append(c.nodeType ? c : document.createTextNode(String(c)));
  return e;
}
function s(tag, attrs, ...kids) {
  const e = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
  for (const c of kids.flat()) if (c !== null && c !== undefined) e.append(c.nodeType ? c : document.createTextNode(String(c)));
  return e;
}
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* storage is optional */ } },
};

// ------------------------------------------------------------------ texts (en, sk)
const L = {
  skip: ["Skip to content", "Preskočiť na obsah"],
  navCatalog: ["Laptops", "Notebooky"], navCompare: ["Compare", "Porovnanie"], navWatch: ["Price watch", "Sledovanie cien"], navOps: ["Operator", "Operátor"],
  navLabel: ["Main", "Hlavná navigácia"], langLabel: ["Language", "Jazyk"],
  footer: ["Prices in this demonstration are synthetic and the energy signal is simulated. Recommendations are rule-based; the assistant only phrases them.",
    "Ceny v tejto ukážke sú syntetické a energetický signál je simulovaný. Odporúčania sú založené na pravidlách; asistent ich len formuluje."],
  mode: ["Energy mode", "Energetický režim"], modeUnknown: ["Energy mode unavailable.", "Energetický režim nie je dostupný."],
  modeGREEN: ["Energy is clean and cheap: AI explanations may use the local model and background work runs normally.", "Energia je čistá a lacná: AI vysvetlenia môžu používať lokálny model a práca na pozadí beží normálne."],
  modeAMBER: ["Energy is only moderately clean or cheap: explanations use a smaller model and heavy background work is postponed.", "Energia je len stredne čistá alebo lacná: vysvetlenia používajú menší model a náročná práca na pozadí sa odkladá."],
  modeRED: ["In RED mode explanations are simplified to save energy: a fixed template answers without an AI model.", "V režime RED sú vysvetlenia zjednodušené kvôli úspore energie: odpovedá pevná šablóna bez AI modelu."],
  estPerAnswer: ["last answer: about {0} gCO2e (ESTIMATE)", "posledná odpoveď: približne {0} gCO2e (ODHAD)"],
  search: ["Search brand or model", "Hľadať značku alebo model"], brand: ["Brand", "Značka"], allBrands: ["All brands", "Všetky značky"],
  budget: ["Maximum price (EUR)", "Maximálna cena (EUR)"], sort: ["Sort", "Zoradenie"], sortAsc: ["Price, low to high", "Cena, od najnižšej"], sortDesc: ["Price, high to low", "Cena, od najvyššej"], sortName: ["Name", "Názov"],
  results: ["{0} laptop(s)", "Počet notebookov: {0}"], none: ["No laptop matches the filters.", "Filtrom nevyhovuje žiadny notebook."],
  bestOffer: ["Best offer", "Najlepšia ponuka"], atShop: ["at {0}", "v obchode {0}"], shops: ["{0} shops", "{0} obchodov"], shopsOne: ["1 shop", "1 obchod"],
  priceAge: ["price seen {0}", "cena zistená {0}"], noOffer: ["no offer", "bez ponuky"], details: ["Details", "Detail"], compareChk: ["Compare", "Porovnať"],
  compareBar: ["Selected for comparison: {0} of {1}", "Vybrané na porovnanie: {0} z {1}"], openCompare: ["Compare side by side", "Porovnať vedľa seba"], clear: ["Clear", "Zrušiť výber"],
  ago: ["{0} ago", "pred {0}"], min: ["min", "min"], hr: ["h", "h"], day: ["d", "d"],
  back: ["← Back to laptops", "← Späť na notebooky"], offers: ["Offers from shops", "Ponuky z obchodov"], shop: ["Shop", "Obchod"], price: ["Price", "Cena"], observed: ["Observed", "Zistené"],
  history: ["Last 30 days", "Posledných 30 dní"], histAlt: ["Daily lowest price over the last 30 days, with the reference price", "Najnižšia denná cena za posledných 30 dní s referenčnou cenou"],
  reference: ["30-day reference {0}", "30-dňová referencia {0}"], refText: ["Reference (median of the daily lowest offers): {0} over {1} days.", "Referencia (medián denných najnižších ponúk): {0} za {1} dní."],
  vsRef: ["The current price is {0} % {1} the reference.", "Aktuálna cena je o {0} % {1} referencie."], below: ["below", "pod"], above: ["above", "nad"], noDelta: ["Not enough days for a comparison with the reference.", "Na porovnanie s referenciou nie je dosť dní."],
  forecast: ["Next 7 days", "Nasledujúcich 7 dní"], fcAlt: ["Seven-day price forecast", "Sedemdňová predpoveď ceny"], fcNone: ["No forecast yet.", "Predpoveď zatiaľ nie je."],
  fcMeta: ["Model {0} · {1} · generated {2}", "Model {0} · {1} · vytvorená {2}"], fcDay: ["+{0} d", "+{0} d"], fcNow: ["now", "teraz"], fcChange: ["Expected change by day 7: {0} %", "Očakávaná zmena do 7. dňa: {0} %"],
  fcStatusFRESH: ["current", "aktuálna"], fcStatusSTALE: ["outdated", "zastaraná"], fcStatusMISSING: ["missing", "chýba"], uncertain: ["Model estimates are uncertain.", "Odhady modelu sú neisté."],
  recommendation: ["Recommendation", "Odporúčanie"], BUY_NOW: ["BUY NOW", "KÚPIŤ TERAZ"], WAIT: ["WAIT", "POČKAŤ"], INSUFFICIENT_EVIDENCE: ["INSUFFICIENT EVIDENCE", "NEDOSTATOK DÔKAZOV"],
  reasons: ["Reasons", "Dôvody"], caveats: ["Caveats", "Výhrady"], prefBrands: ["Preferred brands (comma separated)", "Preferované značky (oddelené čiarkou)"], yourBudget: ["Your budget (EUR)", "Váš rozpočet (EUR)"],
  overBudget: ["The best offer is above your budget.", "Najlepšia ponuka je nad vaším rozpočtom."], withinBudget: ["The best offer fits your budget.", "Najlepšia ponuka sa zmestí do rozpočtu."],
  alternatives: ["Alternatives within your budget", "Alternatívy v rámci rozpočtu"], noAlt: ["No alternative found for this budget.", "Pre tento rozpočet sa nenašla alternatíva."],
  market: ["Market context", "Trhový kontext"],
  explainTitle: ["AI explanation", "AI vysvetlenie"], explain: ["Explain the recommendation", "Vysvetliť odporúčanie"], askLabel: ["Or ask your own question", "Alebo sa opýtajte vlastnú otázku"], ask: ["Ask", "Opýtať sa"],
  thinking: ["Working on the answer…", "Pripravujem odpoveď…"], you: ["You", "Vy"], explainQ: ["Explain the recommendation", "Vysvetliť odporúčanie"],
  route: ["Route", "Trasa"], model: ["Model", "Model"], energyMode: ["Energy mode", "Energetický režim"], noModel: ["none (fixed template)", "žiadny (pevná šablóna)"],
  standIn: ["stand-in (template, not a language model)", "náhradný model (šablóna, nie jazykový model)"],
  routeTEMPLATE: ["TEMPLATE: fixed text, no AI model", "TEMPLATE: pevný text, bez AI modelu"], routeSMALL: ["SMALL: small local model", "SMALL: malý lokálny model"], routeLARGE: ["LARGE: large external model", "LARGE: veľký externý model"],
  routeCACHE: ["CACHE: earlier answer reused", "CACHE: znovu použitá skoršia odpoveď"], routeREFUSED: ["REFUSED: not a shopping question", "REFUSED: nejde o nákupnú otázku"],
  flagged: ["The AI answer did not pass the output check, so the template answered.", "AI odpoveď neprešla kontrolou výstupu, preto odpovedala šablóna."],
  watchTitle: ["Price watch", "Sledovanie ceny"], target: ["Target price (EUR)", "Cieľová cena (EUR)"], save: ["Save watch", "Uložiť sledovanie"], remove: ["Remove watch", "Zrušiť sledovanie"],
  watching: ["Watching: alert at {0} or lower ({1}).", "Sledované: upozornenie pri {0} alebo menej ({1})."], active: ["active", "aktívne"], paused: ["paused", "pozastavené"], pause: ["Pause", "Pozastaviť"], resume: ["Resume", "Obnoviť"],
  watchSaved: ["Watch saved.", "Sledovanie uložené."], watchRemoved: ["Watch removed.", "Sledovanie zrušené."], badTarget: ["Enter a target price above 0.", "Zadajte cieľovú cenu vyššiu ako 0."],
  watchHelp: ["You get an alert in this app when the best offer reaches the target price.", "Upozornenie v aplikácii dostanete, keď najlepšia ponuka dosiahne cieľovú cenu."],
  watchesTitle: ["My watches", "Moje sledovania"], noWatches: ["No watches yet. Open a laptop and set a target price.", "Zatiaľ nič nesledujete. Otvorte notebook a nastavte cieľovú cenu."],
  laptop: ["Laptop", "Notebook"], now: ["Now", "Teraz"], status: ["Status", "Stav"], actions: ["Actions", "Akcie"],
  alertsTitle: ["Alerts", "Upozornenia"], noAlerts: ["No alerts yet.", "Zatiaľ žiadne upozornenia."], alertText: ["{0} reached {1} at {2} (your target: {3}).", "{0} dosiahol {1} v obchode {2} (váš cieľ: {3})."],
  markRead: ["Mark as read", "Označiť ako prečítané"], markAll: ["Mark all as read", "Označiť všetko ako prečítané"], newAlert: ["new", "nové"], readAlert: ["read", "prečítané"], unread: ["unread alerts", "neprečítané upozornenia"],
  compareTitle: ["Compare laptops", "Porovnanie notebookov"], pickMore: ["Pick two to six laptops in the catalogue to compare them.", "Vyberte v katalógu dva až šesť notebookov na porovnanie."],
  cmpLowest: ["Lowest price", "Najnižšia cena"], cmpShop: ["Shop", "Obchod"], cmpShops: ["Shops with an offer", "Obchody s ponukou"], cmpRef: ["30-day reference", "30-dňová referencia"], cmpDelta: ["Price vs reference", "Cena voči referencii"],
  cmpFc: ["7-day forecast", "7-dňová predpoveď"], cmpAdvice: ["Recommendation", "Odporúčanie"], cmpRemove: ["Remove {0}", "Odstrániť {0}"], removeShort: ["Remove", "Odstrániť"], openDetail: ["Open details", "Otvoriť detail"],
  r_few: ["too few observation days for a reliable reference", "príliš málo dní pozorovaní pre spoľahlivú referenciu"], r_fall: ["a fall is expected within seven days", "do siedmich dní sa očakáva pokles"],
  r_above: ["the price is above the 30-day reference", "cena je nad 30-dňovou referenciou"], r_below: ["the price is below the 30-day reference", "cena je pod 30-dňovou referenciou"],
  r_rise: ["a rise is expected within seven days", "do siedmich dní sa očakáva rast"], r_none: ["no clear signal", "žiadny jasný signál"], r_budget: ["the best offer is above your budget", "najlepšia ponuka je nad vaším rozpočtom"],
  l_ai: ["AI-generated explanation based on the evidence shown", "AI vygenerované vysvetlenie založené na zobrazených dôkazoch"], l_simple: ["simplified explanation", "zjednodušené vysvetlenie"], l_none: ["not answered", "bez odpovede"],
  n_red: ["AI explanations are simplified to save energy.", "AI vysvetlenia sú zjednodušené kvôli úspore energie."],
  c_nofc: ["no fresh forecast", "žiadna aktuálna predpoveď"], c_brand: ["not one of your preferred brands", "nie je medzi vašimi preferovanými značkami"],
  loading: ["Loading…", "Načítavam…"], error: ["Something went wrong: {0}", "Niečo sa pokazilo: {0}"],
  specsTitle: ["Specifications", "Parametre"], specsNote: ["Synthetic specification data for demonstration, not real products.", "Syntetické parametre na ukážku, nie skutočné produkty."],
  specRam: ["RAM", "RAM"], specSsd: ["SSD storage", "SSD úložisko"], specCpu: ["Processor", "Procesor"], specGpu: ["Graphics", "Grafika"], specScreen: ["Screen", "Displej"],
  specWeight: ["Weight", "Hmotnosť"], specBattery: ["Battery", "Batéria"], specRating: ["Rating", "Hodnotenie"], specLaunch: ["On sale since", "V predaji od"],
  specReviews: ["{0} reviews", "{0} hodnotení"], perGb: ["Price per GB of RAM", "Cena za 1 GB RAM"], cmpBest: ["best", "najlepšie"], cmpBestHelp: ["Best value in this row", "Najlepšia hodnota v tomto riadku"],
  histTitle: ["Price history", "Vývoj ceny"], r7d: ["Week", "Týždeň"], r30d: ["Month", "Mesiac"], r6m: ["6 months", "Pol roka"], r1y: ["Year", "Rok"], rall: ["Since launch", "Od začiatku predaja"],
  rangeLabel: ["Time range", "Časové obdobie"], histAlt2: ["Daily lowest price for the selected period with simulated events marked", "Najnižšia denná cena za zvolené obdobie s vyznačenými simulovanými udalosťami"],
  histStats: ["{0} to {1}: from {2} to {3} ({4} %), lowest {5}, highest {6}.", "{0} až {1}: z {2} na {3} ({4} %), najnižšia {5}, najvyššia {6}."], histNone: ["No price history for this period.", "Pre toto obdobie nie je história cien."],
  eventsTitle: ["Simulated market events in this period", "Simulované trhové udalosti v tomto období"], eventsNote: ["Events are simulated scenarios that move the synthetic prices; they are not real news.", "Udalosti sú simulované scenáre, ktoré posúvajú syntetické ceny; nejde o skutočné správy."],
  simulated: ["SIMULATED", "SIMULOVANÉ"], evEffect: ["effect on this laptop {0} %", "vplyv na tento notebook {0} %"], evOngoing: ["started before this period", "začala pred týmto obdobím"],
  specTableTitle: ["Specification comparison", "Porovnanie parametrov"], specShow: ["Specifications shown in the table", "Parametre zobrazené v tabuľke"], specCol: ["Specification", "Parameter"],
  specAll: ["All", "Všetky"], specNone: ["None", "Žiadne"], specEmpty: ["Select at least one specification to show the table.", "Vyberte aspoň jeden parameter, aby sa zobrazila tabuľka."],
  specUsb: ["USB ports (A + C)", "USB porty (A + C)"], specUsbA: ["USB-A ports", "USB-A porty"], specUsbC: ["USB-C ports", "USB-C porty"], specHdmi: ["HDMI port", "HDMI port"], specSd: ["SD card reader", "Čítačka SD kariet"],
  specRefresh: ["Refresh rate", "Obnovovacia frekvencia"], specRes: ["Resolution", "Rozlíšenie"], specOs: ["Operating system", "Operačný systém"], specTouch: ["Touchscreen", "Dotykový displej"], yes: ["yes", "áno"], no: ["no", "nie"],
  moreFilters: ["More filters (specifications)", "Ďalšie filtre (parametre)"], activeFilters: ["{0} active", "{0} aktívne"], resetFilters: ["Reset filters", "Zrušiť filtre"], priceMin: ["Minimum price (EUR)", "Minimálna cena (EUR)"],
  fRam: ["RAM at least", "RAM aspoň"], fSsd: ["SSD at least", "SSD aspoň"], fScrMin: ["Screen from (inch)", "Displej od (palce)"], fScrMax: ["Screen up to (inch)", "Displej do (palce)"], fWeight: ["Weight up to (kg)", "Hmotnosť do (kg)"],
  fBattery: ["Battery at least (Wh)", "Batéria aspoň (Wh)"], fRating: ["Rating at least", "Hodnotenie aspoň"], fUsb: ["USB ports at least", "USB portov aspoň"], fUsbC: ["USB-C ports at least", "USB-C portov aspoň"],
  fGpu: ["Graphics", "Grafika"], gpuAny: ["Any", "Akákoľvek"], gpuIntegrated: ["Integrated", "Integrovaná"], gpuDedicated: ["Dedicated", "Dedikovaná"], fHz: ["Refresh rate at least (Hz)", "Obnovovacia frekvencia aspoň (Hz)"],
  fOs: ["Operating system", "Operačný systém"], fAny: ["Any", "Akýkoľvek"], fNeed: ["Must have", "Musí mať"], sortRating: ["Rating, best first", "Hodnotenie, najlepšie prvé"], sortRam: ["RAM, most first", "RAM, najviac prvé"],
  outTitle: ["Simulated price outlook", "Simulovaný výhľad ceny"], outNote: ["A scenario based on the simulated events below, not a forecast of real prices.", "Scenár založený na simulovaných udalostiach nižšie, nie predpoveď skutočných cien."],
  outNow: ["Now", "Teraz"], outWeek: ["In a week", "O týždeň"], outMonth: ["In a month", "O mesiac"], outHalf: ["In 6 months", "O pol roka"], outPrice: ["Expected price", "Očakávaná cena"], outChange: ["Change against now", "Zmena oproti dnešku"],
  outCause: ["Why prices are moving:", "Prečo sa ceny hýbu:"],
  opMode: ["Energy mode", "Energetický režim"], opModeNow: ["Current mode", "Aktuálny režim"], opForce: ["Force a mode by hand", "Vynútiť režim ručne"], opFor: ["For", "Na"], opHours: ["{0} h", "{0} h"],
  opApply: ["Force mode", "Vynútiť režim"], opRemove: ["Remove forced mode", "Zrušiť vynútený režim"], opForced: ["Forced by hand until {0}.", "Vynútené ručne do {0}."], opAuto: ["The system decides the mode by itself.", "Režim určuje systém sám."],
  opApplied: ["Mode forced. The shop banner changes within seconds.", "Režim vynútený. Pruh v obchode sa zmení do pár sekúnd."], opRemoved: ["Forced mode removed.", "Vynútený režim zrušený."],
  opLive: ["Live console: simulate energy and market events", "Živá konzola: simulácia energie a trhových udalostí"], opLiveHelp: ["Change the energy situation, watch the background work move between servers and simulate market events such as a data-centre build-out.", "Zmeňte energetickú situáciu, sledujte presun práce medzi servermi a simulujte trhové udalosti, napríklad výstavbu dátových centier."],
  opOpenLive: ["Open the live console", "Otvoriť živú konzolu"], opImport: ["Add prices from a file", "Pridať ceny zo súboru"], opImportHelp: ["Upload a CSV or JSON file with prices.", "Nahrajte súbor CSV alebo JSON s cenami."], opImportBtn: ["Import", "Importovať"],
  opReview: ["AI answers to check", "AI odpovede na kontrolu"], opReviewNone: ["Nothing to check.", "Nič na kontrolu."], opApprove: ["Approve", "Schváliť"], opReject: ["Reject", "Zamietnuť"],
  opSignIn: ["Operator console", "Operátorská konzola"], opToken: ["Operator token", "Operátorský token"], opGo: ["Sign in", "Prihlásiť"],
};
const REASONS = {
  "too few observation days for a reliable reference": "r_few", "a fall is expected within seven days": "r_fall", "the price is above the 30-day reference": "r_above",
  "the price is below the 30-day reference": "r_below", "a rise is expected within seven days": "r_rise", "no clear signal": "r_none", "the best offer is above your budget": "r_budget",
  "no fresh forecast": "c_nofc", "AI-generated explanation based on the evidence shown": "l_ai", "simplified explanation": "l_simple", "not answered": "l_none", "AI explanations are simplified to save energy.": "n_red", "not one of your preferred brands": "c_brand",
};
let lang = store.get("lang") || ((navigator.language || "en").toLowerCase().startsWith("sk") ? "sk" : "en");
if (lang !== "sk" && lang !== "en") lang = "en";
const t = (k, ...a) => { const e = L[k]; let x = e ? e[lang === "sk" ? 1 : 0] : k; a.forEach((v, i) => { x = x.replace("{" + i + "}", v); }); return x; };
const tr = (text) => (REASONS[text] ? t(REASONS[text]) : text);
const nf = () => new Intl.NumberFormat(lang === "sk" ? "sk-SK" : "en-GB", { style: "currency", currency: "EUR" });
const eur = (x) => (x === null || x === undefined ? "–" : nf().format(Number(x)));
const pct = (x) => (x === null || x === undefined ? "–" : (x > 0 ? "+" : "") + Number(x).toFixed(1).replace(".", lang === "sk" ? "," : "."));
const parseTime = (iso) => new Date(/^\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(\.\d+)?$/.test(iso) ? iso.replace(" ", "T") + "Z" : iso);   // database times without a zone are UTC
function ago(iso) {
  const m = Math.max(0, Math.round((Date.now() - parseTime(iso).getTime()) / 60000));
  const v = m < 60 ? m + " " + t("min") : m < 48 * 60 ? Math.round(m / 60) + " " + t("hr") : Math.round(m / 1440) + " " + t("day");
  return t("ago", v);
}
const when = (iso) => { const d = parseTime(iso); return isNaN(d) ? String(iso) : d.toLocaleString(lang === "sk" ? "sk-SK" : "en-GB", { dateStyle: "short", timeStyle: "short" }); };

// ------------------------------------------------------------------ state and api
const device = (() => { let d = store.get("device"); if (!d) { d = (crypto.randomUUID ? crypto.randomUUID() : "xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx".replace(/x/g, () => Math.floor(Math.random() * 16).toString(16))); store.set("device", d); } return d; })();
const session = "s-" + Math.random().toString(16).slice(2, 10);
const state = { range: "30d", picked: [], status: null, unread: 0, estimate: null, budget: "", brands: "", chat: {}, filters: { q: "", brand: "", max: "", sort: "price", adv: { priceMin: "", ram: "", ssd: "", scrMin: "", scrMax: "", wMax: "", batMin: "", ratMin: "", usbMin: "", usbcMin: "", gpu: "", hzMin: "", os: "", touch: false, sd: false, hdmi: false } }, allBrands: null, opsToken: "" };

async function api(method, path, body, ops) {
  const headers = { "X-Device-Id": device };
  if (body !== undefined && typeof body !== "string") headers["Content-Type"] = "application/json";
  if (ops) headers["Authorization"] = "Bearer " + state.opsToken;
  const r = await fetch(path, { method, headers, body: body === undefined ? undefined : (typeof body === "string" ? body : JSON.stringify(body)) });
  const text = await r.text();
  let data; try { data = JSON.parse(text); } catch (e) { data = text; }
  if (!r.ok) throw new Error((data && data.error) || r.statusText);
  return data;
}
let toastTimer = null;
function notify(msg, isError) {
  const el = $("#toast"); el.textContent = msg; el.className = "toast" + (isError ? " err" : ""); el.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.hidden = true; }, 5000);
}
const guard = (fn) => async (...a) => { try { await fn(...a); } catch (e) { notify(t("error", e.message), true); } };

// ------------------------------------------------------------------ shell: navigation, energy banner, language
function renderShell() {
  document.documentElement.lang = lang;
  $("#skip").textContent = t("skip");
  $("#nav").setAttribute("aria-label", t("navLabel")); $("#lang").setAttribute("aria-label", t("langLabel"));
  document.querySelectorAll("#lang button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  const route = location.hash.split("/")[1] || "";
  const cur = route === "laptop" ? "" : route;
  const link = (href, key, extra) => h("a", { href, "aria-current": cur === href.replace("#/", "") ? "page" : null }, t(key), extra || "");
  $("#nav").replaceChildren(link("#/", "navCatalog"),
    link("#/compare", "navCompare", state.picked.length ? h("span", { class: "count", "aria-hidden": "true" }, state.picked.length) : ""),
    link("#/watches", "navWatch", state.unread ? h("span", { class: "count", "aria-hidden": "true" }, state.unread) : ""));
  const ops = $("#ops-link"); ops.textContent = t("navOps"); ops.setAttribute("aria-current", cur === "ops" ? "page" : "false");
  const w = $("#nav a[href='#/watches']"); if (w && state.unread) w.setAttribute("aria-label", `${t("navWatch")}, ${state.unread} ${t("unread")}`);
  const c = $("#nav a[href='#/compare']"); if (c && state.picked.length) c.setAttribute("aria-label", `${t("navCompare")}, ${state.picked.length}`);
  $("#foot").textContent = t("footer");
  renderEnergy();
}
function renderEnergy() {
  const m = state.status && state.status.mode, e = $("#energy");
  if (!m) { e.replaceChildren(h("div", { class: "box muted" }, t("modeUnknown"))); return; }
  e.replaceChildren(h("div", { class: "box " + m }, h("span", { class: "badge " + m }, `${t("mode")}: ${m}`), h("span", { class: "txt" }, t("mode" + m)),
    state.estimate !== null ? h("span", { class: "est" }, t("estPerAnswer", Number(state.estimate) === 0 ? "0" : Number(state.estimate).toPrecision(2))) : ""));
}
async function refreshStatus() { try { state.status = await api("GET", "/status"); } catch (e) { /* the banner is optional */ } renderEnergy(); }
async function refreshAlerts() { try { state.unread = (await api("GET", "/alerts?unread=1")).length; } catch (e) { /* optional */ } renderShell(); }

// ------------------------------------------------------------------ charts (inline SVG)
function lineChart({ points, ref, refLabel, alt, labels, width = 640, height = 220, marks = [] }) {
  const W = Math.max(300, Math.min(width, Math.round(main.clientWidth - 34))), H = height, L0 = 46, R = 12, T = 16, B = 30;
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, class: "chart", role: "img", "aria-label": alt });
  svg.append(s("title", {}, alt));
  const ys = points.map((p) => p.y).concat(ref === undefined || ref === null ? [] : [ref]);
  let lo = Math.min(...ys), hi = Math.max(...ys); const pad = (hi - lo) * 0.15 || hi * 0.02 || 1; lo -= pad; hi += pad;
  const X = (i) => L0 + (points.length === 1 ? (W - L0 - R) / 2 : (i * (W - L0 - R)) / (points.length - 1)), Y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  for (let k = 0; k < 4; k++) {
    const v = lo + ((hi - lo) * k) / 3, y = Y(v);
    svg.append(s("line", { x1: L0, x2: W - R, y1: y, y2: y, class: "grid-l" }), s("text", { x: L0 - 6, y: y + 4, "text-anchor": "end" }, Math.round(v)));
  }
  svg.append(s("line", { x1: L0, x2: L0, y1: T, y2: H - B, class: "axis" }), s("line", { x1: L0, x2: W - R, y1: H - B, y2: H - B, class: "axis" }));
  if (ref !== undefined && ref !== null) svg.append(s("line", { x1: L0, x2: W - R, y1: Y(ref), y2: Y(ref), class: "ref" }), s("text", { x: W - R, y: Y(ref) - 5, "text-anchor": "end", class: "refl" }, refLabel));
  marks.forEach((m) => { svg.append(s("line", { x1: X(m.i), x2: X(m.i), y1: T, y2: H - B, class: "evt" }), s("text", { x: X(m.i) + 3, y: T + 9, class: "evtl" }, m.n)); });
  svg.append(s("polyline", { points: points.map((p, i) => `${X(i).toFixed(1)},${Y(p.y).toFixed(1)}`).join(" "), class: "line" }));
  points.forEach((p, i) => { if (points.length <= 10 || i === points.length - 1) svg.append(s("circle", { cx: X(i), cy: Y(p.y), r: 3.5, class: "dot" }, s("title", {}, `${labels[i]}: ${eur(p.y)}`))); });
  const last = points[points.length - 1];
  svg.append(s("text", { x: X(points.length - 1), y: Y(last.y) - 9, "text-anchor": "end", class: "val" }, eur(last.y)));
  const step = Math.max(1, Math.ceil(points.length / 6));
  labels.forEach((lab, i) => { if (i % step === 0 || i === labels.length - 1) svg.append(s("text", { x: X(i), y: H - 10, "text-anchor": i === 0 ? "start" : (i === labels.length - 1 ? "end" : "middle") }, lab)); });
  return svg;
}
const monthYear = (d) => new Date(d + "T00:00:00").toLocaleDateString(lang === "sk" ? "sk-SK" : "en-GB", { month: "short", year: "2-digit" });
const shortDate = (d) => new Date(d + "T00:00:00").toLocaleDateString(lang === "sk" ? "sk-SK" : "en-GB", { day: "numeric", month: "numeric" });

// ------------------------------------------------------------------ catalogue
const MAX_PICK = 6;
const name = (p) => `${p.brand} ${p.model}`;
const num = (x) => String(x).replace(".", lang === "sk" ? "," : ".");
const gb = (x) => (x >= 1024 && x % 1024 === 0 ? x / 1024 + " TB" : x + " GB");
const specLine = (sp) => `${gb(sp.ram_gb)} RAM · ${gb(sp.ssd_gb)} SSD · ${num(sp.screen_in)}" · ${sp.usb_total} USB · ★\u00a0${num(sp.rating)}`;
const yn = (v) => (v ? t("yes") : t("no"));
const pixels = (r) => { const m = /^(\d+)x(\d+)$/.exec(r || ""); return m ? Number(m[1]) * Number(m[2]) : null; };
function togglePick(id, on) {
  const i = state.picked.indexOf(id);
  if (on && i < 0 && state.picked.length < MAX_PICK) state.picked.push(id);
  if (!on && i >= 0) state.picked.splice(i, 1);
}
async function viewCatalog() {
  if (!state.allBrands) { const all = await api("GET", "/products"); state.allBrands = [...new Set(all.map((x) => x.brand))].sort(); state.allSpecs = all.map((x) => x.specs).filter(Boolean); }
  const f = state.filters;
  const q = h("input", { type: "search", id: "f-q", value: f.q });
  const brand = h("select", { id: "f-brand" }, h("option", { value: "" }, t("allBrands")), state.allBrands.map((b) => h("option", { value: b, selected: b === f.brand }, b)));
  const max = h("input", { type: "number", id: "f-max", min: "0", step: "50", inputmode: "numeric", value: f.max });
  const sort = h("select", { id: "f-sort" }, [["price", "sortAsc"], ["price_desc", "sortDesc"], ["name", "sortName"], ["rating", "sortRating"], ["ram", "sortRam"]].map(([v, k]) => h("option", { value: v, selected: v === f.sort }, t(k))));
  const count = h("div", { class: "muted", role: "status" }), grid = h("div", { class: "grid" }), bar = h("div");
  const field = (label, el) => h("label", { class: "field" }, h("span", {}, label), el);
  // advanced filters on the specifications: [key, label, kind, options]; "min"/"max" compare numbers, "eq" compares text, "flag" must be present
  const A = f.adv, advEls = {};
  const sel = (key, vals, fmt) => { const e = h("select", { id: "a-" + key }, h("option", { value: "" }, t("fAny")), vals.map((v) => h("option", { value: v, selected: String(v) === A[key] }, fmt ? fmt(v) : v))); advEls[key] = e; return e; };
  const numIn = (key, step) => { const e = h("input", { type: "number", id: "a-" + key, min: "0", step, inputmode: "decimal", value: A[key] }); advEls[key] = e; return e; };
  const flag = (key, label) => { const e = h("input", { type: "checkbox", id: "a-" + key, checked: !!A[key] }); advEls[key] = e; return h("label", { class: "check" }, e, label); };
  const osList = [...new Set((state.allSpecs || []).map((x) => x.os))].sort();
  const adv = h("details", { class: "card adv", id: "adv", open: Object.values(A).some((v) => v !== "" && v !== false) }, h("summary", { id: "adv-sum" }, t("moreFilters")),
    h("div", { class: "row end" }, field(t("priceMin"), numIn("priceMin", "50")), field(t("fRam"), sel("ram", [8, 16, 32, 64], (v) => v + " GB")), field(t("fSsd"), sel("ssd", [256, 512, 1024, 2048], gb)),
      field(t("fScrMin"), numIn("scrMin", "0.1")), field(t("fScrMax"), numIn("scrMax", "0.1")), field(t("fWeight"), numIn("wMax", "0.1")), field(t("fBattery"), numIn("batMin", "5")),
      field(t("fRating"), sel("ratMin", [3, 3.5, 4, 4.5], num)), field(t("fUsb"), sel("usbMin", [1, 2, 3, 4, 5])), field(t("fUsbC"), sel("usbcMin", [1, 2, 3])),
      field(t("fGpu"), (() => { const e = h("select", { id: "a-gpu" }, [["", "gpuAny"], ["integrated", "gpuIntegrated"], ["dedicated", "gpuDedicated"]].map(([v, k]) => h("option", { value: v, selected: v === A.gpu }, t(k)))); advEls.gpu = e; return e; })()),
      field(t("fHz"), sel("hzMin", [60, 90, 120, 144])), field(t("fOs"), sel("os", osList))),
    h("div", { class: "row" }, h("strong", {}, t("fNeed") + ":"), flag("touch", t("specTouch")), flag("sd", t("specSd")), flag("hdmi", t("specHdmi")),
      h("button", { type: "button", id: "adv-reset", onclick: () => { Object.keys(A).forEach((k) => { A[k] = k === "touch" || k === "sd" || k === "hdmi" ? false : ""; const e = advEls[k]; if (e.type === "checkbox") e.checked = false; else e.value = ""; }); guard(load)(); } }, t("resetFilters"))));
  const num0 = (v) => (v === "" ? null : Number(v));
  function passes(it) {
    if (!Object.values(A).some((v) => v !== "" && v !== false)) return true;
    const sp = it.specs; if (!sp) return false;
    const ge = (v, lim) => lim === null || v >= lim, le = (v, lim) => lim === null || v <= lim;
    return ge(sp.ram_gb, num0(A.ram)) && ge(sp.ssd_gb, num0(A.ssd)) && ge(sp.screen_in, num0(A.scrMin)) && le(sp.screen_in, num0(A.scrMax)) && le(sp.weight_kg, num0(A.wMax)) && ge(sp.battery_wh, num0(A.batMin))
      && ge(sp.rating, num0(A.ratMin)) && ge(sp.usb_total, num0(A.usbMin)) && ge(sp.usb_c, num0(A.usbcMin)) && (!A.gpu || sp.gpu_type === A.gpu) && ge(sp.refresh_hz, num0(A.hzMin))
      && (!A.os || sp.os === A.os) && (!A.touch || sp.touchscreen) && (!A.sd || sp.sd_card) && (!A.hdmi || sp.hdmi);
  }
  async function load() {
    Object.assign(f, { q: q.value, brand: brand.value, max: max.value, sort: sort.value });
    Object.keys(A).forEach((k) => { const e = advEls[k]; A[k] = e.type === "checkbox" ? e.checked : e.value; });
    const p = new URLSearchParams({ q: f.q, sort: ["rating", "ram"].includes(f.sort) ? "price" : f.sort }); if (f.max) p.set("max_price", f.max); if (A.priceMin) p.set("min_price", A.priceMin);
    let items = (await api("GET", "/products?" + p)).filter((x) => (!f.brand || x.brand === f.brand) && passes(x));
    if (f.sort === "rating") items.sort((x, y) => ((y.specs || {}).rating || 0) - ((x.specs || {}).rating || 0));
    if (f.sort === "ram") items.sort((x, y) => ((y.specs || {}).ram_gb || 0) - ((x.specs || {}).ram_gb || 0));
    const sum = $("#adv-sum"); if (!sum) return;                        // the shopper has already left the catalogue: do not touch the next page
    const nAct = Object.values(A).filter((v) => v !== "" && v !== false).length;
    sum.textContent = t("moreFilters") + (nAct ? " · " + t("activeFilters", nAct) : "");
    count.textContent = t("results", items.length);
    grid.replaceChildren(...(items.length ? items.map(card) : [h("p", { class: "muted" }, t("none"))]));
    renderBar();
  }
  function card(it) {
    const b = it.best_offer, full = state.picked.length >= MAX_PICK && !state.picked.includes(it.id);
    return h("article", { class: "card" + (b ? " best" : ""), "aria-label": name(it) },
      h("h2", {}, h("a", { href: "#/laptop/" + encodeURIComponent(it.id) }, name(it))),
      it.specs ? h("div", { class: "muted specline" }, specLine(it.specs)) : "",
      b ? [h("div", { class: "muted" }, t("bestOffer")), h("div", { class: "price" }, eur(b.price)), h("div", {}, t("atShop", b.retailer), " · ", it.retailers === 1 ? t("shopsOne") : t("shops", it.retailers)),
        h("div", { class: "muted" }, t("priceAge", ago(b.observed_at)))] : h("div", { class: "muted" }, t("noOffer")),
      h("div", { class: "row" }, h("a", { href: "#/laptop/" + encodeURIComponent(it.id), class: "primary", role: "button", style: null }, t("details")),
        h("label", { class: "check" }, h("input", { type: "checkbox", "data-id": it.id, checked: state.picked.includes(it.id), disabled: full, "aria-label": `${t("compareChk")}: ${name(it)}`, onchange: (e) => { togglePick(it.id, e.target.checked); renderBar(); renderShell(); } }), t("compareChk"))));
  }
  function syncChecks() {
    grid.querySelectorAll("input[type=checkbox]").forEach((c) => { const on = state.picked.includes(c.dataset.id); c.checked = on; c.disabled = !on && state.picked.length >= MAX_PICK; });
  }
  function renderBar() {
    syncChecks();
    bar.replaceChildren(state.picked.length ? h("div", { class: "card row" }, h("span", {}, t("compareBar", state.picked.length, MAX_PICK)),
      h("a", { href: "#/compare", class: "primary", role: "button" }, t("openCompare")),
      h("button", { type: "button", onclick: () => { state.picked.length = 0; load(); renderShell(); } }, t("clear"))) : "");
  }
  [q, brand, max, sort].concat(Object.values(advEls)).forEach((e) => e.addEventListener("change", guard(load)));
  q.addEventListener("input", () => { clearTimeout(q._t); q._t = setTimeout(guard(load), 300); });
  main.replaceChildren(h("h2", {}, t("navCatalog")), h("form", { class: "row end", onsubmit: (e) => e.preventDefault(), role: "search" }, field(t("search"), q), field(t("brand"), brand), field(t("budget"), max), field(t("sort"), sort)), adv, count, bar, grid);
  await load();
}

// ------------------------------------------------------------------ compare
const SPEC_DEFS = [["ram", "specRam", (x) => x.ram_gb, 1, (x) => gb(x.ram_gb)], ["ssd", "specSsd", (x) => x.ssd_gb, 1, (x) => gb(x.ssd_gb)], ["cpu", "specCpu", null, 0, (x) => x.cpu], ["gpu", "specGpu", null, 0, (x) => x.gpu],
  ["screen", "specScreen", (x) => x.screen_in, 0, (x) => num(x.screen_in) + '"'], ["weight", "specWeight", (x) => x.weight_kg, -1, (x) => num(x.weight_kg.toFixed(2)) + " kg"],
  ["battery", "specBattery", (x) => x.battery_wh, 1, (x) => x.battery_wh + " Wh"],
  ["usb", "specUsb", (x) => x.usb_total, 1, (x) => `${x.usb_total} (${x.usb_a} A + ${x.usb_c} C)`], ["hdmi", "specHdmi", null, 0, (x) => yn(x.hdmi)], ["sd", "specSd", null, 0, (x) => yn(x.sd_card)],
  ["hz", "specRefresh", (x) => x.refresh_hz, 1, (x) => x.refresh_hz + " Hz"], ["res", "specRes", (x) => pixels(x.resolution), 1, (x) => x.resolution], ["os", "specOs", null, 0, (x) => x.os], ["touch", "specTouch", null, 0, (x) => yn(x.touchscreen)],
  ["launch", "specLaunch", null, 0, (x) => x.launch_date]];
const winners = (vals, dir) => { const ok = vals.filter((v) => v !== null && v !== undefined); if (!dir || ok.length < 2 || new Set(ok).size < 2) return vals.map(() => false); const best = dir > 0 ? Math.max(...ok) : Math.min(...ok); return vals.map((v) => v === best); };
function shownSpecs() { let hidden = []; try { const v = JSON.parse(store.get("specHidden") || "[]"); if (Array.isArray(v)) hidden = v; } catch (e) { /* default */ } return SPEC_DEFS.map((d) => d[0]).filter((k) => !hidden.includes(k)); }
async function viewCompare() {
  main.replaceChildren(h("h2", {}, t("compareTitle")));
  if (state.picked.length < 2) { main.append(h("p", { class: "muted" }, t("pickMore")), h("a", { href: "#/", class: "primary", role: "button" }, t("navCatalog"))); return; }
  const ids = state.picked.slice();
  const [rows, details] = await Promise.all([api("GET", "/products/compare?ids=" + ids.map(encodeURIComponent).join(",")), Promise.all(ids.map((i) => api("GET", `/products/${encodeURIComponent(i)}/insights`)))]);
  const prices = rows.map((r) => (r.best_offer ? r.best_offer.price : Infinity)), lowest = Math.min(...prices);
  const perGb = rows.map((r) => (r.best_offer && r.specs ? r.best_offer.price / r.specs.ram_gb : null));
  const ratingWin = winners(rows.map((r) => (r.specs ? r.specs.rating : null)), 1), perGbWin = winners(perGb, -1);
  // price, shop, rating and advice stay outside the specification table
  const cols = rows.map((r, i) => {
    const d = details[i], b = r.best_offer, fc = d.future;
    const dd = (k, v, best) => [h("dt", {}, k), h("dd", { class: best ? "bestval" : null }, v, best ? h("span", { class: "tag", title: t("cmpBestHelp") }, "✓ " + t("cmpBest")) : "")];
    return h("section", { class: "col", "aria-label": name(r.product) },
      h("h3", { class: "tight" }, h("a", { href: "#/laptop/" + encodeURIComponent(r.product.id) }, name(r.product))),
      b && b.price === lowest ? h("span", { class: "badge BUY_NOW" }, t("cmpLowest")) : "",
      h("dl", {}, dd(t("bestOffer"), b ? eur(b.price) : "–"), dd(t("cmpShop"), b ? b.retailer : "–"), dd(t("cmpShops"), r.retailers),
        r.specs ? [dd(t("specRating"), `★ ${num(r.specs.rating)} / 5 (${t("specReviews", r.specs.reviews)})`, ratingWin[i]), dd(t("perGb"), perGb[i] === null ? "–" : eur(perGb[i]), perGbWin[i])] : "",
        dd(t("cmpRef"), eur(r.reference_30d)), dd(t("cmpDelta"), r.discount_delta_pct === null ? "–" : pct(r.discount_delta_pct) + " %"),
        dd(t("cmpFc"), fc.status === "MISSING" || fc.change === null || fc.change === undefined ? t("fcStatusMISSING") : pct(fc.change * 100) + " %"),
        dd(t("cmpAdvice"), h("span", { class: "badge " + r.action }, t(r.action)))),
      h("button", { type: "button", "aria-label": t("cmpRemove", name(r.product)), onclick: () => { togglePick(r.product.id, false); renderShell(); guard(viewCompare)(); } }, t("removeShort")));
  });
  const withSpecs = rows.filter((r) => r.specs);
  const tableBox = h("div", { class: "card", id: "spec-card" });
  function renderTable() {
    const on = new Set(shownSpecs());
    const defs = SPEC_DEFS.filter((d) => on.has(d[0]));
    const setOn = (list) => { store.set("specHidden", JSON.stringify(SPEC_DEFS.map((x) => x[0]).filter((k) => !list.includes(k)))); renderTable(); };
    const filter = h("fieldset", { class: "spec-filter" }, h("legend", {}, t("specShow")),
      SPEC_DEFS.map((d) => h("label", { class: "check" }, h("input", { type: "checkbox", "data-spec": d[0], checked: on.has(d[0]), onchange: (e) => setOn(SPEC_DEFS.map((x) => x[0]).filter((k) => (k === d[0] ? e.target.checked : on.has(k)))) }), t(d[1]))),
      h("button", { type: "button", id: "spec-all", onclick: () => setOn(SPEC_DEFS.map((x) => x[0])) }, t("specAll")), h("button", { type: "button", id: "spec-none", onclick: () => setOn([]) }, t("specNone")));
    const table = defs.length ? h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": t("specTableTitle") }, h("table", { class: "spec-table", id: "spec-table" },
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t("specCol")), rows.map((r) => h("th", { scope: "col" }, name(r.product))))),
      h("tbody", {}, defs.map(([k, label, get, dir, show]) => { const win = winners(rows.map((r) => (r.specs && get ? get(r.specs) : null)), dir);
        return h("tr", { "data-spec": k }, h("th", { scope: "row" }, t(label)), rows.map((r, i) => h("td", { class: win[i] ? "bestval" : null }, r.specs ? show(r.specs) : "–", win[i] ? h("span", { class: "tag", title: t("cmpBestHelp") }, "✓ " + t("cmpBest")) : ""))); })))) : h("p", { class: "muted" }, t("specEmpty"));
    tableBox.replaceChildren(h("h3", {}, t("specTableTitle")), filter, table, h("div", { class: "muted" }, t("specsNote")));
  }
  main.append(h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": t("compareTitle") }, h("div", { class: "compare", style: null, id: "cmp" }, cols)));
  $("#cmp").style.setProperty("--n", String(cols.length));
  if (withSpecs.length) { renderTable(); main.append(tableBox); }
}

// ------------------------------------------------------------------ detail
async function viewDetail(id) {
  const budget = h("input", { type: "number", id: "d-budget", min: "0", step: "10", inputmode: "numeric", value: state.budget });
  const brands = h("input", { type: "text", id: "d-brands", value: state.brands });
  const box = h("div"), chat = h("div", { class: "chat", "aria-live": "polite" }), ask = h("input", { type: "text", id: "d-ask", maxlength: "400" });
  const field = (label, el) => h("label", { class: "field" }, h("span", {}, label), el);
  const history = (state.chat[id] = state.chat[id] || []);
  const histBox = h("div", { class: "card" }), outBox = h("div");
  async function loadOutlook() {
    const o = await api("GET", `/products/${encodeURIComponent(id)}/outlook`);
    if (!o.active || o.price_now === null) { outBox.replaceChildren(); return; }
    const H = { week: "outWeek", month: "outMonth", half_year: "outHalf" };
    outBox.replaceChildren(h("div", { class: "card outlook", id: "outlook" }, h("h3", {}, t("outTitle"), " ", h("span", { class: "badge MISSING" }, t("simulated"))), h("p", { class: "muted" }, t("outNote")),
      h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, [""].concat(["outNow"].concat(o.horizons.map((x) => H[x.key]))).map((k) => h("th", { scope: "col", class: k ? "num" : null }, k ? t(k) : "")))),
        h("tbody", {}, h("tr", {}, h("th", { scope: "row" }, t("outPrice")), h("td", { class: "num" }, eur(o.price_now)), o.horizons.map((x) => h("td", { class: "num" }, eur(x.price)))),
          h("tr", {}, h("th", { scope: "row" }, t("outChange")), h("td", { class: "num" }, "–"), o.horizons.map((x) => h("td", { class: "num " + (x.change_pct > 0 ? "WAIT" : x.change_pct < 0 ? "BUY_NOW" : "") }, pct(x.change_pct))))))),
      h("strong", {}, t("outCause")), h("ul", { class: "plain" }, o.events.map((e) => h("li", {}, (lang === "sk" ? e.title_sk : e.title_en) + " (" + e.starts_on + ")", h("span", { class: "evt-desc" }, lang === "sk" ? e.desc_sk : e.desc_en))))));
  }
  let lastPast = null;
  const RANGES = ["7d", "30d", "6m", "1y", "all"];
  async function loadHistory() {
    const h2 = await api("GET", `/products/${encodeURIComponent(id)}/history?range=${state.range}`);
    const pts = h2.points, long = state.range === "6m" || state.range === "1y" || state.range === "all";
    const lab = (d) => (long ? monthYear(d) : shortDate(d));
    const marks = h2.events.map((e, n) => ({ e, n: n + 1, i: pts.findIndex((p) => p.date >= e.starts_on) })).filter((m) => m.i > 0 || (m.i === 0 && m.e.starts_on >= pts[0].date));
    const showRef = lastPast && lastPast.reference_30d !== null && (state.range === "7d" || state.range === "30d");
    histBox.replaceChildren(h("h3", {}, t("histTitle")),
      h("div", { class: "row tight", role: "group", "aria-label": t("rangeLabel") }, RANGES.map((r) => h("button", { type: "button", "data-range": r, "aria-pressed": String(r === state.range), class: r === state.range ? "primary" : null,
        onclick: guard(async () => { state.range = r; await loadHistory(); }) }, t("r" + r)))),
      pts.length >= 2 ? lineChart({ points: pts.map((x) => ({ y: x.price })), labels: pts.map((x) => lab(x.date)), ref: showRef ? lastPast.reference_30d : undefined, refLabel: showRef ? t("reference", eur(lastPast.reference_30d)) : "", alt: t("histAlt2"), marks }) : h("p", { class: "muted" }, t("histNone")),
      h2.stats ? h("div", { class: "muted", id: "hist-stats" }, t("histStats", new Date(h2.from + "T00:00:00").toLocaleDateString(lang === "sk" ? "sk-SK" : "en-GB"), new Date(h2.to + "T00:00:00").toLocaleDateString(lang === "sk" ? "sk-SK" : "en-GB"), eur(h2.stats.first), eur(h2.stats.last), pct(h2.stats.change_pct), eur(h2.stats.min), eur(h2.stats.max))) : "",
      lastPast && showRef ? h("div", { class: "muted" }, t("refText", eur(lastPast.reference_30d), lastPast.observation_days), " ", lastPast.discount_delta_pct === null ? t("noDelta") : t("vsRef", Math.abs(lastPast.discount_delta_pct).toFixed(1).replace(".", lang === "sk" ? "," : "."), lastPast.discount_delta_pct < 0 ? t("below") : t("above"))) : "",
      h2.events.length ? h("div", { id: "hist-events" }, h("h4", {}, t("eventsTitle")), h("ul", { class: "plain" }, h2.events.map((e, n) => h("li", {}, `${n + 1}. ${lang === "sk" ? e.title_sk : e.title_en} · ${e.starts_on} · ${t("evEffect", pct(e.effect_pct))} · `, h("span", { class: "badge MISSING" }, t("simulated")), e.starts_on < (pts[0] || {}).date ? " · " + t("evOngoing") : "", h("span", { class: "evt-desc" }, lang === "sk" ? e.desc_sk : e.desc_en)))),
        h("div", { class: "muted" }, t("eventsNote"))) : "");
  }
  const sendBtn = h("button", { type: "button", class: "primary" }, t("ask")), explainBtn = h("button", { type: "button", class: "primary" }, t("explain"));

  function renderChat() {
    chat.replaceChildren(...history.flatMap((x) => x.pending ? h("div", { class: "muted" }, t("thinking")) : [
      h("div", { class: "q" }, t("you") + ": " + (x.q || t("explainQ"))), h("div", { class: "a" }, x.res.answer),
      h("div", { class: "row" },
        h("span", { class: "chip" }, h("b", {}, t("route")), h("span", {}, t("route" + x.res.route))),
        h("span", { class: "chip" }, h("b", {}, t("model")), h("span", { class: x.res.model === "local:stand-in" ? "stand-in" : "" }, x.res.model === "local:stand-in" ? `${x.res.model}: ${t("standIn")}` : (x.res.model || t("noModel")))),
        h("span", { class: "chip" }, h("b", {}, t("energyMode")), h("span", { class: "badge " + x.res.mode }, x.res.mode))),
      x.res.flagged ? h("div", { class: "muted" }, t("flagged")) : "",
      h("div", { class: "muted" }, [x.res.label, x.res.notice].filter(Boolean).map(tr).join(" · "))]));
  }
  async function send(question) {
    const entry = { q: question, pending: true }; history.push(entry); renderChat(); sendBtn.disabled = explainBtn.disabled = true;
    try {
      const res = await api("POST", "/assistant/ask", { productId: id, question, sessionId: session, lang, budget: state.budget ? Number(state.budget) : undefined, brands: state.brands.split(",").map((x) => x.trim()).filter(Boolean) });
      Object.assign(entry, { res, pending: false });
      if (res.est_gco2e !== undefined && res.est_gco2e !== null) { state.estimate = res.est_gco2e; }
      ask.value = ""; refreshStatus();
    } catch (e) { history.pop(); notify(t("error", e.message), true); }
    sendBtn.disabled = explainBtn.disabled = false; renderChat();
  }
  sendBtn.addEventListener("click", () => send(ask.value.trim())); explainBtn.addEventListener("click", () => send(""));
  ask.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); send(ask.value.trim()); } });

  async function load() {
    state.budget = budget.value; state.brands = brands.value;
    const p = new URLSearchParams(); if (budget.value) p.set("budget", budget.value); if (brands.value.trim()) p.set("brands", brands.value.trim());
    const [d, watches] = await Promise.all([api("GET", `/products/${encodeURIComponent(id)}/insights?` + p), api("GET", "/watches")]);
    const best = d.present.best_offer, r = d.recommendation, f = d.future, past = d.past, mine = watches.find((w) => w.laptop_id === id);
    const target = h("input", { type: "number", id: "d-target", min: "1", step: "0.01", inputmode: "decimal", value: mine ? mine.target_price : "" });
    const saveWatch = guard(async () => {
      const v = Number(target.value); if (!(v > 0)) { notify(t("badTarget"), true); return; }
      await api("PUT", `/watches/${encodeURIComponent(id)}`, { targetPrice: v }); notify(t("watchSaved")); await load(); refreshAlerts();
    });
    lastPast = past;
    box.replaceChildren(
      h("div", { class: "card best" }, h("h2", {}, name(d.product)),
        best ? [h("div", { class: "muted" }, t("bestOffer")), h("div", { class: "price" }, eur(best.price)), h("div", {}, t("atShop", best.retailer), " · ", h("span", { class: "badge " + best.freshness }, best.freshness), " ", h("span", { class: "muted" }, t("priceAge", ago(best.observed_at))))] : h("div", {}, t("noOffer"))),
      d.specs ? h("div", { class: "card" }, h("h3", {}, t("specsTitle")), h("dl", { class: "specs two", id: "specs" }, [
        [t("specRam"), gb(d.specs.ram_gb)], [t("specSsd"), gb(d.specs.ssd_gb)], [t("specCpu"), d.specs.cpu], [t("specGpu"), d.specs.gpu], [t("specScreen"), num(d.specs.screen_in) + '"'],
        [t("specWeight"), num(d.specs.weight_kg.toFixed(2)) + " kg"], [t("specBattery"), d.specs.battery_wh + " Wh"],
        [t("specUsb"), `${d.specs.usb_total} (${d.specs.usb_a} A + ${d.specs.usb_c} C)`], [t("specHdmi"), yn(d.specs.hdmi)], [t("specSd"), yn(d.specs.sd_card)], [t("specRefresh"), d.specs.refresh_hz + " Hz"], [t("specRes"), d.specs.resolution],
        [t("specOs"), d.specs.os], [t("specTouch"), yn(d.specs.touchscreen)], [t("specRating"), `★ ${num(d.specs.rating)} / 5 (${t("specReviews", d.specs.reviews)})`], [t("specLaunch"), d.specs.launch_date]]
        .map(([k, v]) => h("div", { class: "spec-item" }, h("dt", {}, k), h("dd", {}, v)))), h("div", { class: "muted" }, t("specsNote"))) : "",
      h("div", { class: "card" }, h("h3", {}, t("offers")), h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, [t("shop"), t("price"), t("observed")].map((x) => h("th", { scope: "col" }, x)))),
        h("tbody", {}, d.present.offers.map((o, i) => h("tr", { class: i === 0 ? "best-row" : "" }, h("td", {}, o.retailer), h("td", { class: "num" }, eur(o.price)), h("td", {}, when(o.observed_at), " (", ago(o.observed_at), ")"))))))),
      h("div", { class: "card" }, h("h3", {}, t("recommendation")),
        h("div", { class: "row" }, h("span", { class: "badge " + r.action, style: null }, t(r.action))),
        r.reasons.length ? [h("strong", {}, t("reasons")), h("ul", { class: "plain" }, r.reasons.map((x) => h("li", {}, tr(x))))] : "",
        r.caveats.length ? [h("strong", {}, t("caveats")), h("ul", { class: "plain" }, r.caveats.map((x) => h("li", {}, tr(x))))] : "",
        r.within_budget === false ? h("p", {}, t("overBudget")) : (r.within_budget === true ? h("p", { class: "muted" }, t("withinBudget")) : ""),
        r.within_budget === false ? [h("h3", {}, t("alternatives")), (r.alternatives || []).length ? h("ul", { class: "plain" }, r.alternatives.map((a) => h("li", {}, h("a", { href: "#/laptop/" + encodeURIComponent(a.laptop_id) }, `${a.brand} ${a.model}`), `: ${eur(a.price)} `, t("atShop", a.retailer)))) : h("p", { class: "muted" }, t("noAlt"))] : ""),
      histBox, outBox,
      h("div", { class: "card" }, h("h3", {}, t("forecast")),
        f.status === "MISSING" ? h("p", { class: "muted" }, t("fcNone")) : [
          lineChart({ points: [{ y: best ? best.price : f.prices[0] }].concat(f.prices.map((y) => ({ y }))), labels: [t("fcNow")].concat(f.prices.map((_, i) => t("fcDay", i + 1))), ref: null, alt: t("fcAlt"), height: 200 }),
          h("div", { class: "muted" }, t("fcMeta", f.model_id, t("fcStatus" + f.status), ago(f.generated_at))),
          f.change !== null && f.change !== undefined ? h("div", {}, t("fcChange", pct(f.change * 100))) : "", h("div", { class: "muted" }, t("uncertain"))]),
      (d.market && d.market.signals.length) ? h("div", { class: "card" }, h("h3", {}, t("market")),
        d.market.signals.map((m) => h("div", {}, m.origin === "news"
          ? [`${m.label}: ${m.mentions} headlines from ${m.sources} sources in ${m.window_days} days. `, (m.examples || []).slice(0, 2).map((e) => e.link ? h("a", { href: e.link, rel: "noopener noreferrer", target: "_blank" }, e.title + " ") : e.title + " ")]
          : `${m.label} (${m.categories.join(", ")}): ${m.note || "operator note"}, until ${m.valid_until}.`)),
        h("div", { class: "muted" }, d.market.notice)) : "",
      h("div", { class: "card" }, h("h3", {}, t("watchTitle")), h("p", { class: "muted" }, t("watchHelp")),
        mine ? h("p", {}, t("watching", eur(mine.target_price), mine.enabled ? t("active") : t("paused"))) : "",
        h("div", { class: "row end" }, field(t("target"), target), h("button", { type: "button", class: "primary", onclick: saveWatch }, t("save")),
          mine ? h("button", { type: "button", onclick: guard(async () => { await api("DELETE", `/watches/${encodeURIComponent(id)}`); notify(t("watchRemoved")); await load(); refreshAlerts(); }) }, t("remove")) : "")));
  }
  [budget, brands].forEach((e) => e.addEventListener("change", guard(async () => { await load(); })));
  const origLoad = load; load = async () => { await origLoad(); await Promise.all([loadHistory(), loadOutlook()]); };
  main.replaceChildren(h("a", { href: "#/" }, t("back")),
    h("div", { class: "row end" }, field(t("yourBudget"), budget), field(t("prefBrands"), brands)), box,
    h("div", { class: "card" }, h("h3", {}, t("explainTitle")), h("div", { class: "row" }, explainBtn), chat,
      h("div", { class: "row end" }, field(t("askLabel"), ask), sendBtn)));
  renderChat(); await load();
}

// ------------------------------------------------------------------ price watch and alerts
async function viewWatches() {
  const [w, a, prods] = await Promise.all([api("GET", "/watches"), api("GET", "/alerts"), api("GET", "/products")]);
  const byId = Object.fromEntries(prods.map((p) => [p.id, p])), nm = (id) => (byId[id] ? name(byId[id]) : id);
  const markRead = (ids) => guard(async () => { await api("POST", "/alerts/read", { ids }); await refreshAlerts(); await viewWatches(); });
  const unread = a.filter((x) => !x.read_at);
  const newest = a.slice().reverse();
  main.replaceChildren(h("h2", {}, t("navWatch")),
    h("div", { class: "card" }, h("h3", {}, t("alertsTitle")), a.length ? h("div", { class: "scroll" }, h("table", {}, h("tbody", {}, newest.map((x) => h("tr", { class: x.read_at ? "" : "unread" },
      h("td", {}, h("span", { class: "badge " + (x.read_at ? "MISSING" : "BUY_NOW") }, x.read_at ? t("readAlert") : t("newAlert"))),
      h("td", {}, h("a", { href: "#/laptop/" + encodeURIComponent(x.laptop_id) }, nm(x.laptop_id)), " ", t("alertText", "", eur(x.price), x.retailer, eur(x.target_price)).replace(/^\s+/, ""), " ", h("span", { class: "muted" }, ago(x.created_at))),
      h("td", {}, x.read_at ? "" : h("button", { type: "button", onclick: markRead([x.id]), "aria-label": `${t("markRead")}: ${nm(x.laptop_id)}` }, t("markRead")))))))) : h("p", { class: "muted" }, t("noAlerts")),
      unread.length ? h("div", { class: "row" }, h("button", { type: "button", class: "primary", onclick: markRead(unread.map((x) => x.id)) }, t("markAll"))) : ""),
    h("div", { class: "card" }, h("h3", {}, t("watchesTitle")), w.length ? h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, [t("laptop"), t("target"), t("now"), t("status"), t("actions")].map((x) => h("th", { scope: "col" }, x)))),
      h("tbody", {}, w.map((x) => h("tr", {}, h("td", {}, h("a", { href: "#/laptop/" + encodeURIComponent(x.laptop_id) }, nm(x.laptop_id))), h("td", {}, eur(x.target_price)),
        h("td", {}, byId[x.laptop_id] && byId[x.laptop_id].best_offer ? eur(byId[x.laptop_id].best_offer.price) : "–"), h("td", {}, x.enabled ? t("active") : t("paused")),
        h("td", {}, h("div", { class: "row tight" }, h("button", { type: "button", onclick: guard(async () => { await api("PUT", `/watches/${encodeURIComponent(x.laptop_id)}`, { targetPrice: x.target_price, enabled: !x.enabled }); await viewWatches(); }) }, x.enabled ? t("pause") : t("resume")),
          h("button", { type: "button", onclick: guard(async () => { await api("DELETE", `/watches/${encodeURIComponent(x.laptop_id)}`); await viewWatches(); }) }, t("remove"))))))))) : h("p", { class: "muted" }, t("noWatches"))));
}

// ------------------------------------------------------------------ operator: mode, forced mode, price import, review queue
async function viewOps() {
  if (!state.opsToken) {
    const tok = h("input", { type: "password", id: "o-token", "aria-label": t("opToken"), placeholder: t("opToken") });
    main.replaceChildren(h("div", { class: "card" }, h("h2", {}, t("opSignIn")), h("div", { class: "row" }, tok, h("button", { class: "primary", onclick: guard(async () => { state.opsToken = tok.value; try { await api("GET", "/ops/mode", undefined, true); } catch (e) { state.opsToken = ""; throw e; } await viewOps(); }) }, t("opGo")))));
    return;
  }
  const [mode, review, imports] = await Promise.all(["mode", "review-queue", "imports"].map((p) => api("GET", "/ops/" + p, undefined, true)));
  const ov = h("select", { id: "ov-mode", "aria-label": t("opMode") }, ["GREEN", "AMBER", "RED"].map((m) => h("option", { value: m }, m))), hrs = h("select", { id: "ov-hours", "aria-label": t("opFor") }, [1, 2, 4, 8].map((x) => h("option", { value: x }, t("opHours", x))));
  const file = h("input", { type: "file", accept: ".csv,.json", "aria-label": t("opImport") });
  const settle = async (msg) => { try { await api("POST", "/ops/step", "", true); } catch (e) { /* the control loop also runs by itself */ } notify(msg); await viewOps(); await refreshStatus(); };
  main.replaceChildren(
    h("div", { class: "card" }, h("h2", {}, t("opModeNow")), h("div", { class: "row" }, h("span", { class: "badge big " + mode.mode, id: "op-mode" }, mode.mode)), h("p", {}, t("mode" + mode.mode)),
      h("p", { class: "muted", id: "op-forced" }, mode.override ? t("opForced", when(mode.override.expires_at)) : t("opAuto")),
      h("h3", {}, t("opForce")), h("div", { class: "row end" }, h("label", { class: "field" }, h("span", {}, t("opMode")), ov), h("label", { class: "field" }, h("span", {}, t("opFor")), hrs),
        h("button", { class: "primary", id: "ov-apply", onclick: guard(async () => { await api("PUT", "/ops/mode-override", { mode: ov.value, hours: Number(hrs.value) }, true); await settle(t("opApplied")); }) }, t("opApply")),
        h("button", { id: "ov-clear", onclick: guard(async () => { await api("DELETE", "/ops/mode-override", undefined, true); await settle(t("opRemoved")); }) }, t("opRemove")))),
    h("div", { class: "card" }, h("h2", {}, t("opLive")), h("p", {}, t("opLiveHelp")), h("a", { href: "/ops.html", class: "primary", role: "button", id: "open-live" }, t("opOpenLive"))),
    h("div", { class: "card" }, h("h2", {}, t("opImport")), h("p", { class: "muted" }, t("opImportHelp")), h("div", { class: "row" }, file, h("button", { onclick: guard(async () => {
      if (!file.files[0]) return; const f = file.files[0]; const res = await api("POST", `/ops/imports?format=${f.name.endsWith(".json") ? "json" : "csv"}&source=${encodeURIComponent(f.name)}`, await f.text(), true); notify(`${res.status}: +${res.inserted}, ${res.rejected} rejected`); await viewOps(); }) }, t("opImportBtn"))),
      h("div", { class: "scroll" }, h("table", {}, h("tbody", {}, imports.slice(0, 5).map((i) => h("tr", {}, h("td", {}, when(i.started_at)), h("td", {}, i.source), h("td", {}, i.status), h("td", {}, `+${i.inserted} / ${i.rejected}`))))))),
    h("div", { class: "card" }, h("h2", {}, t("opReview")), review.length ? h("div", { class: "scroll" }, h("table", {}, h("tbody", {}, review.map((r) => h("tr", {}, h("td", {}, r.question), h("td", {}, r.reason), h("td", {}, r.decision || [["approved", t("opApprove")], ["rejected", t("opReject")]].map(([v, l]) => h("button", { onclick: guard(async () => { await api("POST", `/ops/review-queue/${r.id}/decision`, { decision: v }, true); await viewOps(); }) }, l)))))))) : h("p", { class: "muted" }, t("opReviewNone"))));
}

// ------------------------------------------------------------------ router
async function render() {
  renderShell();
  const parts = location.hash.replace(/^#\/?/, "").split("/"), view = parts[0];
  main.setAttribute("aria-busy", "true");
  try {
    if (view === "laptop" && parts[1]) await viewDetail(decodeURIComponent(parts[1]));
    else if (view === "compare") await viewCompare();
    else if (view === "watches") await viewWatches();
    else if (view === "ops") await viewOps();
    else await viewCatalog();
  } catch (e) { main.replaceChildren(h("div", { class: "card", role: "alert" }, t("error", e.message))); }
  main.removeAttribute("aria-busy");
  document.title = "Smart Shopping";
}
window.addEventListener("hashchange", () => { render(); refreshAlerts(); main.focus({ preventScroll: true }); window.scrollTo(0, 0); });
document.querySelectorAll("#lang button").forEach((b) => b.addEventListener("click", () => { lang = b.dataset.lang; store.set("lang", lang); render(); }));
$("#skip").addEventListener("click", (e) => { e.preventDefault(); main.focus(); });
refreshStatus(); refreshAlerts(); render();
setInterval(refreshStatus, 30000); setInterval(refreshAlerts, 30000);
