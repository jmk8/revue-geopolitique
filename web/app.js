"use strict";

const REGIONS = ["Europe", "Moyen-Orient", "Afrique", "Asie-Pacifique", "Amériques", "Monde"];
const DEFAULT_THEMES = ["Diplomatie", "Défense", "Conflits"];
const OTHER = "Autres";
const WINDOWS = [[24, "24 h"], [48, "48 h"], [168, "7 jours"]];
const SORTS = [["recent", "Récents"], ["une", "À la une"]];
const TYPES = [[null, "Toutes sources"], ["info", "Actualité"], ["analyse", "Analyse"], ["officiel", "Officiel"], ["défense", "Défense"]];
const VIEWS = [["list", "Liste"], ["map", "Carte"]];
const READ_KEY = "revue-lus";
const READ_DAYS = 8;

const saved = JSON.parse(localStorage.getItem("revue-filtres") || "{}");
const state = {
  data: null, q: "", country: null,
  region: saved.region || null, theme: saved.theme || null,
  window: saved.window || 48, sort: saved.sort || "recent", type: saved.type || null,
  unreadOnly: !!saved.unreadOnly, showOff: false, view: saved.view || "list",
};

// Adresse directe : http://127.0.0.1:8765/#carte ouvre la vue carte, #liste la liste
if (location.hash === "#carte") state.view = "map";
else if (location.hash === "#liste") state.view = "list";

const $ = (id) => document.getElementById(id);
const norm = (s) => (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function el(tag, attrs = {}, ...children) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.className = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v);
  }
  for (const c of children) if (c != null) n.append(c);
  return n;
}

function ago(ts) {
  const s = Date.now() / 1000 - ts;
  if (s < 3600) return `il y a ${Math.max(1, Math.round(s / 60))} min`;
  if (s < 86400) return `il y a ${Math.round(s / 3600)} h`;
  const d = new Date(ts * 1000);
  return d.toLocaleDateString("fr-FR", { weekday: "long" }) + " " + d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
}

function save() {
  const { region, theme, window, sort, type, unreadOnly, view } = state;
  localStorage.setItem("revue-filtres", JSON.stringify({ region, theme, window, sort, type, unreadOnly, view }));
}

// --- lus / non lus (stockés dans le navigateur, purgés après READ_DAYS jours)
const read = (() => {
  let m = {};
  try { m = JSON.parse(localStorage.getItem(READ_KEY) || "{}"); } catch { m = {}; }
  const limit = Date.now() / 1000 - READ_DAYS * 86400;
  for (const [k, t] of Object.entries(m)) if (t < limit) delete m[k];
  localStorage.setItem(READ_KEY, JSON.stringify(m));
  return m;
})();
const isRead = (it) => it.id in read;
function markRead(items) {
  const now = Math.round(Date.now() / 1000);
  for (const it of items) read[it.id] = now;
  localStorage.setItem(READ_KEY, JSON.stringify(read));
}

// --- filtres
const themesList = () => (state.data && state.data.themes) || DEFAULT_THEMES;
const themeClass = (t) => "t" + themesList().indexOf(t);
const inWindow = (it) => it.published >= Date.now() / 1000 - state.window * 3600;
const matchQ = (it) => !state.q || norm(`${it.title} ${it.summary} ${it.source} ${it.countries.join(" ")}`).includes(state.q);
const matchRegion = (it) => !state.region || it.regions.includes(state.region);
const matchCountry = (it) => !state.country || it.countries.includes(state.country);
const matchTheme = (it) => !state.theme || (state.theme === OTHER ? it.themes.length === 0 : it.themes.includes(state.theme));
const matchType = (it) => !state.type || (it.source_type || "info") === state.type;
const matchOff = (it) => state.showOff || !it.offtopic;
// Filtre « non lus » : un groupe reste visible tant qu'un de ses articles n'est pas lu (voir groupClusters)
const matchBase = (it) => inWindow(it) && matchType(it) && matchOff(it) && matchQ(it);

function chip(label, count, on, onclick) {
  return el("button", { type: "button", class: "chip" + (on ? " on" : ""), onclick }, label,
    count == null ? null : el("span", { class: "n" }, String(count)));
}

function seg(id, options, current, onpick) {
  $(id).replaceChildren(...options.map(([v, label]) =>
    el("button", { type: "button", class: v === current ? "on" : "", onclick: () => onpick(v) }, label)));
}

function renderControls(items) {
  seg("view", VIEWS, state.view, (v) => { state.view = v; save(); render(); });
  seg("window", WINDOWS, state.window, (v) => { state.window = v; save(); render(); });
  seg("sort", SORTS, state.sort, (v) => { state.sort = v; save(); render(); });
  seg("types", TYPES, state.type, (v) => { state.type = v; save(); render(); });
  const u = $("unread");
  u.className = "chip" + (state.unreadOnly ? " on" : "");
  u.textContent = "Non lus seulement";
  const nOff = items.filter((it) => it.offtopic && inWindow(it)).length;
  const o = $("offtopic");
  o.className = "chip" + (state.showOff ? " on" : "");
  o.replaceChildren("Hors sujet", el("span", { class: "n" }, String(nOff)));
  o.title = "Sport, culture, people… détectés par mots-clés et masqués par défaut";
  o.hidden = nOff === 0;
}

function renderFilters(items) {
  const pool = items.filter(matchBase);
  // Régions (comptées avec thème + recherche)
  const base = pool.filter(matchTheme);
  const reg = $("regions");
  reg.replaceChildren(chip("Toutes", base.length, !state.region, () => { state.region = null; state.country = null; save(); render(); }));
  for (const r of REGIONS) {
    const n = base.filter((it) => it.regions.includes(r)).length;
    reg.append(chip(r, n, state.region === r, () => { state.region = state.region === r ? null : r; state.country = null; save(); render(); }));
  }

  // Pays de la région choisie
  const cRow = $("countries-row");
  if (state.region) {
    const counts = new Map();
    const cr = state.data.country_regions || {};
    for (const it of base.filter(matchRegion))
      for (const c of it.countries) if (cr[c] === state.region) counts.set(c, (counts.get(c) || 0) + 1);
    if (state.country && !counts.has(state.country)) counts.set(state.country, 0);
    const list = [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "fr"));
    $("countries").replaceChildren(...list.map(([c, n]) =>
      chip(c, n, state.country === c, () => { state.country = state.country === c ? null : c; render(); })));
    cRow.hidden = list.length === 0;
  } else {
    cRow.hidden = true;
  }

  // Thèmes (comptés avec région + pays + recherche)
  const geo = pool.filter((it) => matchRegion(it) && matchCountry(it));
  const th = $("themes");
  th.replaceChildren(chip("Tous", geo.length, !state.theme, () => { state.theme = null; save(); render(); }));
  for (const t of themesList()) {
    const n = geo.filter((it) => it.themes.includes(t)).length;
    th.append(chip(t, n, state.theme === t, () => { state.theme = state.theme === t ? null : t; save(); render(); }));
  }
  const nOther = geo.filter((it) => it.themes.length === 0).length;
  th.append(chip("Hors thème", nOther, state.theme === OTHER, () => { state.theme = state.theme === OTHER ? null : OTHER; save(); render(); }));
}

// --- groupes d'articles (même événement)
function groupClusters(shown) {
  const groups = new Map();
  for (const it of shown) {
    const k = it.cluster || it.id;
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(it);
  }
  let list = [...groups.values()].map((members) => {
    // article principal : français de préférence, avec image et chapô, puis le plus récent
    const score = (it) => (it.lang === "fr" ? 4 : 0) + (it.image ? 2 : 0) + (it.summary ? 1 : 0);
    const lead = [...members].sort((a, b) => score(b) - score(a) || b.published - a.published)[0];
    const newest = Math.max(...members.map((it) => it.published));
    const sources = new Set(members.map((it) => it.source)).size;
    return { lead, members, newest, sources, read: members.every(isRead) };
  });
  if (state.unreadOnly) list = list.filter((g) => !g.read);
  if (state.sort === "une") list.sort((a, b) => b.sources - a.sources || b.newest - a.newest);
  else list.sort((a, b) => b.newest - a.newest);
  return list;
}

function srcLine(it) {
  return el("div", { class: "src" }, el("b", {}, it.source), el("span", { class: "lang" }, it.lang.toUpperCase()),
    it.paywall ? el("span", { class: "pay", title: "Source en partie réservée aux abonnés" }, "€") : null,
    it.source_type && it.source_type !== "info" ? el("span", { class: "kind" }, it.source_type) : null,
    "· " + ago(it.published));
}

const safeLink = (it) => (/^https?:\/\//i.test(it.link) ? it.link : "#");

function card(g, i) {
  const it = g.lead;
  const open = () => { markRead(g.members); node.classList.add("read"); };
  const img = it.image
    ? el("div", { class: "thumb" }, el("img", { src: it.image, alt: "", loading: i < 12 ? "eager" : "lazy", referrerpolicy: "no-referrer",
        onerror: (e) => e.target.parentElement.classList.add("none") }))
    : null;
  const tags = el("div", { class: "tags" });
  for (const t of it.themes) tags.append(el("span", { class: `tag ${themeClass(t)}` }, t));
  for (const c of it.countries.slice(0, 4)) tags.append(el("span", { class: "tag" }, c));
  for (const c of (it.countries_minor || []).slice(0, 2)) tags.append(el("span", { class: "tag minor", title: "Pays cité en passant" }, c));

  let also = null;
  const others = g.members.filter((m) => m !== it).sort((a, b) => b.published - a.published);
  if (others.length) {
    also = el("div", { class: "also" },
      el("div", { class: "also-head" }, `${g.sources} source${g.sources > 1 ? "s" : ""} sur ce sujet`));
    for (const m of others.slice(0, 5))
      also.append(el("a", { href: safeLink(m), target: "_blank", rel: "noopener noreferrer", onclick: open, onauxclick: open },
        el("b", {}, m.source), " ", m.title));
    if (others.length > 5) also.append(el("div", { class: "more" }, `et ${others.length - 5} autre${others.length > 6 ? "s" : ""}…`));
  }

  const node = el("article", { class: "card" + (g.read ? " read" : "") },
    el("a", { class: "main", href: safeLink(it), target: "_blank", rel: "noopener noreferrer", onclick: open, onauxclick: open },
      img,
      el("div", { class: "body" },
        srcLine(it),
        el("h2", {}, it.title),
        it.summary ? el("p", {}, it.summary) : null)),
    el("div", { class: "foot" }, also, tags));
  return node;
}

function renderMeta() {
  const d = state.data;
  const meta = $("meta");
  if (!d || !d.generated) { meta.textContent = "Aucune donnée pour l'instant."; return; }
  const t = new Date(d.generated * 1000);
  const n = d.items.filter(inWindow).length;
  const label = WINDOWS.find(([v]) => v === state.window)[1];
  meta.replaceChildren(
    `${n} articles · ${label} · ${d.feeds_total} flux · mis à jour à ` +
    t.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }) + ` (${t.toLocaleDateString("fr-FR")})`);
  const issues = [...(d.errors || []).map((e) => `En échec – ${e.source} : ${e.error}`),
                  ...(d.silent || []).map((e) => `Muet – ${e.source} : ${e.error}`)];
  if (issues.length) {
    const ne = (d.errors || []).length, ns = (d.silent || []).length;
    const parts = [];
    if (ne) parts.push(`${ne} flux en échec`);
    if (ns) parts.push(`${ns} flux muet${ns > 1 ? "s" : ""}`);
    meta.append(el("span", { class: "warn", title: issues.join("\n") }, " · " + parts.join(", ")));
  }
}

// --- carte
let world = null;
const SEQ_LIGHT = ["#b6d5f8", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"];
const SEQ_DARK = ["#0e3d7e", "#1b64be", "#338ced", "#84b9f3", "#cce3fd"];
const dark = window.matchMedia("(prefers-color-scheme: dark)");

async function loadWorld() {
  if (!world) world = await (await fetch("/world.json")).json();
  return world;
}

function bins(max) {
  // 5 classes de largeur croissante (échelle géométrique) : quelques pays très cités
  // n'écrasent pas les autres dans la première classe
  if (max <= 5) return Array.from({ length: max }, (_, i) => [i + 1, i + 1]);
  const edges = [0, 0.2, 0.4, 0.6, 0.8, 1].map((f) => Math.round(Math.pow(max, f)));
  const out = [];
  for (let i = 0; i < 5; i++) {
    const lo = i === 0 ? 1 : edges[i] + 1, hi = edges[i + 1];
    if (hi >= lo) out.push([lo, hi]);
  }
  return out;
}

async function renderMap(pool) {
  const w = await loadWorld();
  const svg = $("map");
  const counts = new Map();
  for (const it of pool) for (const c of it.countries) counts.set(c, (counts.get(c) || 0) + 1);
  const max = Math.max(0, ...[...counts.entries()].filter(([c]) => c in w.countries).map(([, n]) => n));
  const classes = bins(Math.max(1, max));
  const ramp = dark.matches ? SEQ_DARK : SEQ_LIGHT;
  const colorOf = (n) => {
    if (!n) return null;
    const i = classes.findIndex(([lo, hi]) => n >= lo && n <= hi);
    return ramp[Math.round((i < 0 ? classes.length - 1 : i) * (ramp.length - 1) / Math.max(1, classes.length - 1))];
  };
  const cr = state.data.country_regions || {};
  const NS = "http://www.w3.org/2000/svg";
  const mk = (tag, attrs) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); return n; };
  svg.setAttribute("viewBox", `0 0 ${w.width} ${w.height}`);
  svg.replaceChildren();
  svg.append(mk("path", { d: w.background.join(""), class: "land none" }));
  const tip = $("map-tip");
  for (const [name, d] of Object.entries(w.countries)) {
    const n = counts.get(name) || 0;
    const p = mk("path", { d, class: "land" + (n ? " has" : " none") + (state.country === name ? " sel" : "") +
      (state.region && cr[name] !== state.region ? " dim" : "") });
    const fill = colorOf(n);
    if (fill) p.style.fill = fill;
    p.addEventListener("mousemove", (e) => {
      tip.hidden = false;
      tip.textContent = `${name} — ${n} article${n > 1 ? "s" : ""}`;
      const r = svg.parentElement.getBoundingClientRect();
      tip.style.left = `${e.clientX - r.left + 14}px`;
      tip.style.top = `${e.clientY - r.top + 14}px`;
    });
    p.addEventListener("mouseleave", () => { tip.hidden = true; });
    p.addEventListener("click", () => {
      if (!n && state.country !== name) return;
      state.country = state.country === name ? null : name;
      if (state.country) state.region = cr[name] || state.region;
      save(); render();
    });
    svg.append(p);
  }
  // une sélection au-dessus des voisins (contour visible en entier)
  const sel = svg.querySelector(".sel");
  if (sel) svg.append(sel);
  // recadrage sur les terres (l'Antarctique est omis : pas de bande vide en bas)
  const bb = svg.getBBox();
  if (bb.width) svg.setAttribute("viewBox", `${bb.x - 4} ${bb.y - 4} ${bb.width + 8} ${bb.height + 8}`);

  $("map-legend").replaceChildren(
    el("span", { class: "lg-title" }, "Articles par pays (pays principal) :"),
    ...classes.map(([lo, hi]) => el("span", { class: "lg" }, el("i", { style: `background:${colorOf(lo)}` }), lo === hi ? `${lo}` : `${lo}–${hi}`)),
    el("span", { class: "lg" }, el("i", { class: "zero" }), "aucun"));

  // tableau : tous les pays cités (y compris organisations et pays trop petits pour la carte)
  const list = [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "fr"));
  $("map-list").replaceChildren(...list.map(([c, n]) =>
    chip(c + (c in w.countries ? "" : " ·"), n, state.country === c, () => {
      state.country = state.country === c ? null : c;
      if (state.country && cr[c] && cr[c] !== "Monde") state.region = cr[c];
      else if (state.country) state.region = null;
      save(); render();
    })));
  $("map-list").title = "· = absent de la carte (organisation ou pays trop petit à cette échelle)";
}

function render() {
  if (!state.data) return;
  const items = state.data.items;
  renderMeta();
  renderControls(items);
  renderFilters(items);
  const pool = items.filter((it) => matchBase(it) && matchTheme(it));
  const shown = pool.filter((it) => matchRegion(it) && matchCountry(it));
  const groups = groupClusters(shown);
  $("map-view").hidden = state.view !== "map";
  if (state.view === "map") renderMap(pool);
  $("grid").replaceChildren(...groups.map((g, i) => card(g, i)));
  $("empty").hidden = groups.length > 0 || items.length === 0;
  $("mark-all").onclick = () => { markRead(shown); render(); };
  $("mark-all").hidden = !groups.some((g) => !g.read);
}

$("unread").addEventListener("click", () => { state.unreadOnly = !state.unreadOnly; save(); render(); });
$("offtopic").addEventListener("click", () => { state.showOff = !state.showOff; render(); });
dark.addEventListener("change", () => state.view === "map" && render());

async function loadNews() {
  const r = await fetch("/api/news");
  state.data = await r.json();
  render();
}

// --- rafraîchissement
function setBusy(busy, msg) {
  const b = $("refresh");
  b.disabled = busy;
  b.classList.toggle("busy", busy);
  b.querySelector(".label").textContent = busy ? "Actualisation…" : "Actualiser";
  const s = $("status");
  s.hidden = !msg;
  s.textContent = msg || "";
}

async function waitForRefresh() {
  for (;;) {
    const st = await (await fetch("/api/status")).json();
    if (!st.running) {
      setBusy(false, st.error ? `Erreur lors de l'actualisation : ${st.error}` : "");
      await loadNews();
      return;
    }
    const empty = !state.data || !state.data.items.length;
    setBusy(true, empty ? (st.message || "Récupération des flux…") : "");
    await new Promise((r) => setTimeout(r, 1200));
  }
}

$("refresh").addEventListener("click", async () => {
  setBusy(true);
  await fetch("/api/refresh", { method: "POST" });
  waitForRefresh();
});

let qTimer;
$("search").addEventListener("input", (e) => {
  clearTimeout(qTimer);
  qTimer = setTimeout(() => { state.q = norm(e.target.value.trim()); render(); }, 150);
});

// Ping régulier : garde le serveur local en vie tant que la page est ouverte
setInterval(() => fetch("/api/status").catch(() => {}), 10 * 60 * 1000);

(async () => {
  await loadNews();
  waitForRefresh();
})();
