"use strict";

const REGIONS = ["Europe", "Moyen-Orient", "Afrique", "Asie-Pacifique", "Amériques", "Monde"];
const DEFAULT_THEMES = ["Diplomatie", "Défense", "Conflits"];
const OTHER = "Autres";
const WINDOWS = [[24, "24 h"], [48, "48 h"], [168, "7 jours"]];
const SORTS = [["recent", "Récents"], ["une", "À la une"]];
const TYPES = [[null, "Toutes sources"], ["info", "Actualité"], ["analyse", "Analyse"], ["officiel", "Officiel"], ["défense", "Défense"]];
const VIEWS = [["list", "Liste"], ["map", "Carte"], ["politique", "Politique"]];
const READ_KEY = "revue-lus";
const READ_DAYS = 8;
const FAV_KEY = "revue-favoris";

const saved = JSON.parse(localStorage.getItem("revue-filtres") || "{}");
const state = {
  data: null, q: "", country: null, pair: null,
  region: saved.region || null, theme: saved.theme || null, polCountry: saved.polCountry || null,
  window: saved.window || 48, sort: saved.sort || "recent", type: saved.type || null,
  unreadOnly: !!saved.unreadOnly, favOnly: !!saved.favOnly, showOff: false, view: saved.view || "list",
};

// Adresse directe : http://127.0.0.1:8765/#carte ouvre la vue carte, #liste la liste, #politique la vue Politique
if (location.hash === "#carte") state.view = "map";
else if (location.hash === "#liste") state.view = "list";
else if (location.hash === "#politique") state.view = "politique";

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
  const { region, theme, polCountry, window, sort, type, unreadOnly, favOnly, view } = state;
  localStorage.setItem("revue-filtres", JSON.stringify({ region, theme, polCountry, window, sort, type, unreadOnly, favOnly, view }));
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

// --- favoris : copie de l'article gardée dans le navigateur, sans limite de durée
// (l'article reste consultable après sa sortie de la fenêtre de 7 jours), jusqu'à ce qu'on le retire
const favs = (() => {
  try { return JSON.parse(localStorage.getItem(FAV_KEY) || "{}"); } catch { return {}; }
})();
const FAV_FIELDS = ["id", "title", "link", "summary", "image", "source", "lang", "published", "paywall", "source_type",
                    "countries", "countries_minor", "regions", "themes", "feed_countries", "revue"];
const isFav = (it) => it.id in favs;
function toggleFav(it) {
  if (isFav(it)) delete favs[it.id];
  else favs[it.id] = { ...Object.fromEntries(FAV_FIELDS.map((k) => [k, it[k]])), saved: Math.round(Date.now() / 1000) };
  localStorage.setItem(FAV_KEY, JSON.stringify(favs));
}
const favList = () => Object.values(favs).sort((a, b) => b.saved - a.saved);

// --- filtres
const themesList = () => (state.data && state.data.themes) || DEFAULT_THEMES;
const themeClass = (t) => "t" + themesList().indexOf(t);
const inWindow = (it) => it.published >= Date.now() / 1000 - state.window * 3600;
const matchQ = (it) => !state.q || norm(`${it.title} ${it.summary} ${it.source} ${it.countries.join(" ")}`).includes(state.q);
const matchRegion = (it) => !state.region || it.regions.includes(state.region);
const matchCountry = (it) => !state.country || it.countries.includes(state.country);
// Paire de pays (trait de la carte) : les deux pays sont cités, en pays principal ou en passant
const allCountries = (it) => [...new Set([...it.countries, ...(it.countries_minor || [])])];
const matchPair = (it) => !state.pair || state.pair.every((c) => allCountries(it).includes(c));
// Vue Politique : pays du flux de politique intérieure, ou pays principal d'un article de la revue classé « Politique »
const polCountries = (it) => [...new Set([...(it.feed_countries || []),
  ...(it.revue !== false && it.themes.includes("Politique") ? it.countries : [])])];
const isPol = () => state.view === "politique";
// Liste et Carte : seulement les articles venus d'un flux de la revue géopolitique (pas la politique intérieure)
const inView = (it) => (isPol() ? polCountries(it).length > 0 : it.revue !== false);
const matchPol = (it) => !state.polCountry || polCountries(it).includes(state.polCountry);
const matchGeo = (it) => (isPol() ? matchPol(it) : matchRegion(it) && matchCountry(it) && matchPair(it));
const matchTheme = (it) => !state.theme || (state.theme === OTHER ? it.themes.length === 0 : it.themes.includes(state.theme));
const matchType = (it) => !state.type || (it.source_type || "info") === state.type;
const matchOff = (it) => state.showOff || !it.offtopic;
// Filtre « non lus » : un groupe reste visible tant qu'un de ses articles n'est pas lu (voir groupClusters)
// En vue « Favoris », période, type de source et hors-sujet ne s'appliquent pas : un favori reste visible
const matchBase = (it) => matchQ(it) && (state.favOnly || (inWindow(it) && matchType(it) && matchOff(it) && inView(it)));

function chip(label, count, on, onclick) {
  return el("button", { type: "button", class: "chip" + (on ? " on" : ""), onclick }, label,
    count == null ? null : el("span", { class: "n" }, String(count)));
}

function seg(id, options, current, onpick) {
  $(id).replaceChildren(...options.map(([v, label]) =>
    el("button", { type: "button", class: v === current ? "on" : "", onclick: () => onpick(v) }, label)));
}

function renderControls(items) {
  seg("view", VIEWS, state.view, (v) => {
    // entre la revue et la vue Politique, le thème choisi n'a plus le même sens : on le retire
    if ((v === "politique") !== isPol()) state.theme = null;
    state.view = v; save(); render();
  });
  seg("window", WINDOWS, state.window, (v) => { state.window = v; save(); render(); });
  seg("sort", SORTS, state.sort, (v) => { state.sort = v; save(); render(); });
  seg("types", TYPES, state.type, (v) => { state.type = v; save(); render(); });
  const u = $("unread");
  u.className = "chip" + (state.unreadOnly ? " on" : "");
  u.textContent = "Non lus seulement";
  const nOff = items.filter((it) => it.offtopic && inWindow(it) && inView(it)).length;
  const o = $("offtopic");
  o.className = "chip" + (state.showOff ? " on" : "");
  o.replaceChildren("Hors sujet", el("span", { class: "n" }, String(nOff)));
  o.title = "Sport, culture, people… détectés par mots-clés et masqués par défaut";
  o.hidden = nOff === 0 || state.favOnly;
  const nFav = Object.keys(favs).length;
  const f = $("favs");
  f.className = "chip" + (state.favOnly ? " on" : "");
  f.replaceChildren("★ Favoris", el("span", { class: "n" }, String(nFav)));
  f.title = "Articles mis de côté avec ☆ ; gardés dans ce navigateur jusqu'à ce qu'on les retire";
  for (const id of ["window", "types"]) $(id).hidden = state.favOnly;
}

function renderPolCountries(base) {
  const counts = new Map();
  for (const it of base) for (const c of polCountries(it)) counts.set(c, (counts.get(c) || 0) + 1);
  if (state.polCountry && !counts.has(state.polCountry)) counts.set(state.polCountry, 0);
  const list = [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "fr"));
  $("pol-countries").replaceChildren(
    chip("Tous", base.length, !state.polCountry, () => { state.polCountry = null; save(); render(); }),
    ...list.map(([c, n]) => chip(c, n, state.polCountry === c, () => {
      state.polCountry = state.polCountry === c ? null : c; save(); render();
    })));
}

function renderFilters(items) {
  const pool = items.filter(matchBase);
  $("regions-row").hidden = isPol();
  $("pol-row").hidden = !isPol();
  if (isPol()) {
    $("countries-row").hidden = true;
    renderPolCountries(pool.filter(matchTheme));
    return renderThemes(pool);
  }
  // Régions (comptées avec thème + recherche)
  const base = pool.filter(matchTheme);
  const reg = $("regions");
  reg.replaceChildren(chip("Toutes", base.length, !state.region, () => { state.region = null; state.country = null; state.pair = null; save(); render(); }));
  for (const r of REGIONS) {
    const n = base.filter((it) => it.regions.includes(r)).length;
    reg.append(chip(r, n, state.region === r, () => { state.region = state.region === r ? null : r; state.country = null; state.pair = null; save(); render(); }));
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
      chip(c, n, state.country === c, () => { state.country = state.country === c ? null : c; state.pair = null; render(); })));
    cRow.hidden = list.length === 0;
  } else {
    cRow.hidden = true;
  }

  renderThemes(pool);
}

// Thèmes (comptés avec région + pays + recherche)
function renderThemes(pool) {
  const geo = pool.filter(matchGeo);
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
  // pays du flux (politique intérieure) : l'article ne nomme souvent pas son pays
  for (const c of [...new Set([...it.countries, ...(it.feed_countries || [])])].slice(0, 4)) tags.append(el("span", { class: "tag" }, c));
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

  const star = el("button", { type: "button", class: "fav" + (isFav(it) ? " on" : ""), onclick: () => {
    toggleFav(it);
    if (state.favOnly) return render();
    star.classList.toggle("on", isFav(it));
    star.textContent = isFav(it) ? "★" : "☆";
    star.title = isFav(it) ? "Retirer des favoris" : "Ajouter aux favoris";
    renderControls(state.data.items);
  } }, isFav(it) ? "★" : "☆");
  star.title = isFav(it) ? "Retirer des favoris" : "Ajouter aux favoris";
  star.setAttribute("aria-label", star.title);

  const node = el("article", { class: "card" + (g.read ? " read" : "") }, star,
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
  const n = d.items.filter((it) => inWindow(it) && inView(it)).length;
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
const NS = "http://www.w3.org/2000/svg";
const mk = (tag, attrs = {}) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); return n; };

// Point où placer le nombre d'un pays : dans son plus grand polygone, le point le plus éloigné des bords
// (le centre de gravité tombe parfois hors du pays : Croatie, Norvège…)
function labelPoint(d) {
  const rings = [];
  let cur = null, x = 0, y = 0;
  for (const [, cmd, args] of d.matchAll(/([Mlz])([^Mlz]*)/g)) {
    const v = args.trim() ? args.trim().split(/[\s,]+/).map(Number) : [];
    if (cmd === "M") { x = v[0]; y = v[1]; cur = [[x, y]]; rings.push(cur); }
    else if (cmd === "l") for (let i = 0; i + 1 < v.length; i += 2) { x += v[i]; y += v[i + 1]; cur.push([x, y]); }
  }
  const area = (r) => Math.abs(r.reduce((s, [ax, ay], i) => { const [bx, by] = r[(i + 1) % r.length]; return s + ax * by - bx * ay; }, 0)) / 2;
  const ring = rings.reduce((a, b) => (area(b) > area(a) ? b : a));
  const inside = (px, py) => {
    let ok = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if ((yi > py) !== (yj > py) && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi) ok = !ok;
    }
    return ok;
  };
  const edgeDist = (px, py) => {
    let m = Infinity;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [ax, ay] = ring[j], [bx, by] = ring[i];
      const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
      const t = l2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
      m = Math.min(m, Math.hypot(px - ax - t * dx, py - ay - t * dy));
    }
    return m;
  };
  const xs = ring.map((p) => p[0]), ys = ring.map((p) => p[1]);
  let x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  let best = [(x0 + x1) / 2, (y0 + y1) / 2], bestD = -1;
  for (let pass = 0; pass < 3; pass++) {
    const N = 14, sx = (x1 - x0) / N, sy = (y1 - y0) / N;
    for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
      const px = x0 + i * sx, py = y0 + j * sy;
      if (!inside(px, py)) continue;
      const dd = edgeDist(px, py);
      if (dd > bestD) { bestD = dd; best = [px, py]; }
    }
    // affinage autour du meilleur point
    [x0, x1, y0, y1] = [best[0] - sx, best[0] + sx, best[1] - sy, best[1] + sy];
  }
  return best;
}

async function loadWorld() {
  if (!world) {
    world = await (await fetch("/world.json")).json();
    world.labels = Object.fromEntries(Object.entries(world.countries).map(([c, d]) => [c, labelPoint(d)]));
  }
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

// --- zoom (molette) et déplacement (glisser) : on change le viewBox ; pastilles et traits gardent leur taille à l'écran
const zoom = { base: null, vb: null, drag: null, moved: false };
const MAX_ZOOM = 12;

function unitsPerPx() {
  const r = $("map").getBoundingClientRect();
  return r.width && r.height ? Math.max(zoom.vb.w / r.width, zoom.vb.h / r.height) : 1;
}

function clampView() {
  const { base, vb } = zoom;
  vb.w = Math.min(base.w, Math.max(base.w / MAX_ZOOM, vb.w));
  vb.h = vb.w * base.h / base.w;
  vb.x = Math.min(base.x + base.w - vb.w, Math.max(base.x, vb.x));
  vb.y = Math.min(base.y + base.h - vb.h, Math.max(base.y, vb.y));
}

function applyView() {
  if (!zoom.vb) return;
  const svg = $("map");
  const { x, y, w, h } = zoom.vb;
  svg.setAttribute("viewBox", `${x} ${y} ${w} ${h}`);
  const k = unitsPerPx();
  for (const g of svg.querySelectorAll(".badge")) g.setAttribute("transform", `translate(${g.dataset.x} ${g.dataset.y}) scale(${k})`);
  $("map-reset").disabled = w >= zoom.base.w;
}

function zoomAt(f, cx, cy) {
  const { vb } = zoom;
  const w = Math.min(zoom.base.w, Math.max(zoom.base.w / MAX_ZOOM, vb.w / f));
  const r = w / vb.w;
  vb.x = cx - (cx - vb.x) * r;
  vb.y = cy - (cy - vb.y) * r;
  vb.w = w;
  clampView();
  applyView();
}

function svgPoint(e) {
  const pt = new DOMPoint(e.clientX, e.clientY).matrixTransform($("map").getScreenCTM().inverse());
  return [pt.x, pt.y];
}

function setupZoom() {
  const svg = $("map");
  svg.addEventListener("wheel", (e) => {
    if (!zoom.vb) return;
    e.preventDefault();
    const dy = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY;
    zoomAt(Math.exp(-dy * 0.002), ...svgPoint(e));
  }, { passive: false });
  svg.addEventListener("pointerdown", (e) => {
    if (!zoom.vb || e.button !== 0) return;
    zoom.drag = { x: e.clientX, y: e.clientY, vx: zoom.vb.x, vy: zoom.vb.y, id: e.pointerId };
    zoom.moved = false;
  });
  svg.addEventListener("pointermove", (e) => {
    const d = zoom.drag;
    if (!d) return;
    const dx = e.clientX - d.x, dy = e.clientY - d.y;
    if (!zoom.moved && Math.hypot(dx, dy) < 5) return;
    if (!zoom.moved) { zoom.moved = true; svg.setPointerCapture(d.id); svg.classList.add("dragging"); $("map-tip").hidden = true; }
    const k = unitsPerPx();
    zoom.vb.x = d.vx - dx * k;
    zoom.vb.y = d.vy - dy * k;
    clampView();
    applyView();
  });
  const end = () => {
    zoom.drag = null;
    svg.classList.remove("dragging");
    // le clic qui suit un glisser ne sélectionne rien
    if (zoom.moved) setTimeout(() => { zoom.moved = false; }, 0);
  };
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", end);
  const center = () => [zoom.vb.x + zoom.vb.w / 2, zoom.vb.y + zoom.vb.h / 2];
  $("map-in").addEventListener("click", () => zoom.vb && zoomAt(1.6, ...center()));
  $("map-out").addEventListener("click", () => zoom.vb && zoomAt(1 / 1.6, ...center()));
  $("map-reset").addEventListener("click", () => { if (zoom.vb) { zoom.vb = { ...zoom.base }; applyView(); } });
  window.addEventListener("resize", applyView);
}

function showTip(e, text) {
  if (zoom.moved) return;
  const tip = $("map-tip");
  tip.hidden = false;
  tip.textContent = text;
  const r = $("map").parentElement.getBoundingClientRect();
  tip.style.left = `${e.clientX - r.left + 14}px`;
  tip.style.top = `${e.clientY - r.top + 14}px`;
}

const plural = (n, word) => `${n} ${word}${n > 1 ? "s" : ""}`;

async function renderMap(pool) {
  const w = await loadWorld();
  const svg = $("map");
  const cr = state.data.country_regions || {};
  const tip = $("map-tip");

  // Comptage en sujets (groupes d'articles sur le même événement), comme les cartes sous la carte.
  // « Non lus seulement » : un sujet compte tant qu'un de ses articles concernés n'est pas lu.
  const key = (it) => it.cluster || it.id;
  const counts = new Map(), pairs = new Map();
  const add = (m, k, v) => { if (!m.has(k)) m.set(k, new Set()); m.get(k).add(v); };
  for (const it of pool) {
    if (state.unreadOnly && isRead(it)) continue;
    for (const c of it.countries) add(counts, c, key(it));
    const all = allCountries(it).filter((c) => c in w.countries).sort((a, b) => a.localeCompare(b, "fr"));
    for (let i = 0; i < all.length; i++)
      for (let j = i + 1; j < all.length; j++) add(pairs, `${all[i]}|${all[j]}`, key(it));
  }
  const nOf = (c) => (counts.get(c) || new Set()).size;

  const max = Math.max(0, ...Object.keys(w.countries).map(nOf));
  const classes = bins(Math.max(1, max));
  const ramp = dark.matches ? SEQ_DARK : SEQ_LIGHT;
  const colorOf = (n) => {
    if (!n) return null;
    const i = classes.findIndex(([lo, hi]) => n >= lo && n <= hi);
    return ramp[Math.round((i < 0 ? classes.length - 1 : i) * (ramp.length - 1) / Math.max(1, classes.length - 1))];
  };

  const pickCountry = (name) => {
    if (zoom.moved) return;
    if (!nOf(name) && state.country !== name) return;
    state.country = state.country === name ? null : name;
    state.pair = null;
    if (state.country) state.region = cr[name] || state.region;
    save(); render();
  };
  const pickPair = (pair) => {
    if (zoom.moved) return;
    const same = state.pair && state.pair.join("|") === pair.join("|");
    state.pair = same ? null : pair;
    state.country = null;
    if (state.pair) state.region = null;
    save(); render();
  };

  svg.replaceChildren();
  svg.append(mk("path", { d: w.background.join(""), class: "land none" }));
  const lands = mk("g");
  svg.append(lands);
  for (const [name, d] of Object.entries(w.countries)) {
    const n = nOf(name);
    const p = mk("path", { d, class: "land" + (n ? " has" : " none") + (state.country === name ? " sel" : "") +
      (state.region && cr[name] !== state.region ? " dim" : "") });
    const fill = colorOf(n);
    if (fill) p.style.fill = fill;
    p.addEventListener("mousemove", (e) => showTip(e, `${name} — ${plural(n, "sujet")}`));
    p.addEventListener("mouseleave", () => { tip.hidden = true; });
    p.addEventListener("click", () => pickCountry(name));
    lands.append(p);
  }
  // une sélection au-dessus des voisins (contour visible en entier)
  const sel = lands.querySelector(".sel");
  if (sel) lands.append(sel);

  // vue d'ensemble : recadrage sur les terres (l'Antarctique est omis : pas de bande vide en bas)
  if (!zoom.base) {
    const bb = svg.getBBox();
    zoom.base = { x: bb.x - 4, y: bb.y - 4, w: bb.width + 8, h: bb.height + 8 };
    zoom.vb = { ...zoom.base };
  }

  // traits entre deux pays cités dans un même sujet ; légèrement courbés pour distinguer ceux qui se croisent
  const selPair = state.pair && state.pair.join("|");
  const links = mk("g", { class: "links" + (state.country || selPair ? " focus" : "") });
  const pairList = [...pairs].map(([k, s]) => [k, s.size]).sort((a, b) => a[1] - b[1]);
  const maxPair = Math.max(1, ...pairList.map(([, n]) => n));
  for (const [k, n] of pairList) {
    const pair = k.split("|");
    const [[ax, ay], [bx, by]] = pair.map((c) => w.labels[c]);
    const dx = bx - ax, dy = by - ay;
    const cx = (ax + bx) / 2 - dy * 0.15, cy = (ay + by) / 2 + dx * 0.15;
    const d = `M${ax} ${ay}Q${cx} ${cy} ${bx} ${by}`;
    const on = k === selPair || (state.country && pair.includes(state.country));
    const g = mk("g", { class: "link" + (on ? " on" : "") + (k === selPair ? " sel" : "") });
    const width = 1 + 4 * Math.sqrt(n / maxPair);
    g.append(mk("path", { d, class: "line", style: `stroke-width:${width.toFixed(2)}px` }), mk("path", { d, class: "hit" }));
    g.addEventListener("mousemove", (e) => showTip(e, `${pair[0]} – ${pair[1]} — ${plural(n, "sujet")}`));
    g.addEventListener("mouseleave", () => { tip.hidden = true; });
    g.addEventListener("click", () => pickPair(pair));
    links.append(g);
  }
  // trait sélectionné au premier plan
  const selLink = links.querySelector(".link.sel");
  if (selLink) links.append(selLink);
  svg.append(links);

  // pastilles : nombre de sujets par pays (les plus gros au-dessus)
  const badges = mk("g", { class: "badges" });
  for (const name of Object.keys(w.countries).filter(nOf).sort((a, b) => nOf(a) - nOf(b))) {
    const n = nOf(name), [x, y] = w.labels[name];
    const bw = 8 + 6.5 * String(n).length;
    const g = mk("g", { class: "badge" + (state.country === name ? " sel" : ""), "data-x": x, "data-y": y });
    g.append(mk("rect", { x: -bw / 2, y: -8, width: bw, height: 16, rx: 8 }));
    const t = mk("text", { x: 0, y: 0.5 });
    t.textContent = String(n);
    g.append(t);
    g.addEventListener("mousemove", (e) => showTip(e, `${name} — ${plural(n, "sujet")}`));
    g.addEventListener("mouseleave", () => { tip.hidden = true; });
    g.addEventListener("click", () => pickCountry(name));
    badges.append(g);
  }
  svg.append(badges);
  applyView();

  $("map-legend").replaceChildren(
    el("span", { class: "lg-title" }, "Sujets par pays (pays principal) :"),
    ...classes.map(([lo, hi]) => el("span", { class: "lg" }, el("i", { style: `background:${colorOf(lo)}` }), lo === hi ? `${lo}` : `${lo}–${hi}`)),
    el("span", { class: "lg" }, el("i", { class: "zero" }), "aucun"),
    el("span", { class: "lg" }, el("i", { class: "link-key" }), "sujet citant les deux pays (même en passant)"),
    el("span", { class: "lg hint" }, "Molette : zoom · glisser : déplacer"));

  // tableau : tous les pays cités (y compris organisations et pays trop petits pour la carte)
  const list = [...counts].map(([c, s]) => [c, s.size]).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "fr"));
  $("map-list").replaceChildren(...list.map(([c, n]) =>
    chip(c + (c in w.countries ? "" : " ·"), n, state.country === c, () => {
      state.country = state.country === c ? null : c;
      state.pair = null;
      if (state.country && cr[c] && cr[c] !== "Monde") state.region = cr[c];
      else if (state.country) state.region = null;
      save(); render();
    })));
  $("map-list").title = "· = absent de la carte (organisation ou pays trop petit à cette échelle)";
}

function renderSelection() {
  const box = $("selection");
  box.hidden = !state.pair;
  if (!state.pair) return;
  box.replaceChildren(
    "Sujets citant à la fois ", el("b", {}, state.pair[0]), " et ", el("b", {}, state.pair[1]), " ",
    el("button", { type: "button", class: "chip ghost", onclick: () => { state.pair = null; render(); } }, "Retirer ce filtre"));
}

function render() {
  if (!state.data) return;
  const items = state.favOnly ? favList() : state.data.items;
  renderMeta();
  renderControls(state.data.items);
  renderFilters(items);
  const pool = items.filter((it) => matchBase(it) && matchTheme(it));
  const shown = pool.filter(matchGeo);
  const groups = groupClusters(shown);
  $("map-view").hidden = state.view !== "map";
  if (state.view === "map") renderMap(pool);
  renderSelection();
  $("grid").replaceChildren(...groups.map((g, i) => card(g, i)));
  $("empty").hidden = groups.length > 0 || (items.length === 0 && !state.favOnly);
  $("empty").textContent = state.favOnly && !items.length
    ? "Aucun favori : cliquez sur ☆ en haut d'un article pour le garder ici."
    : "Aucun article ne correspond à ces filtres.";
  $("mark-all").onclick = () => { markRead(shown); render(); };
  $("mark-all").hidden = !groups.some((g) => !g.read);
}

$("unread").addEventListener("click", () => { state.unreadOnly = !state.unreadOnly; save(); render(); });
$("favs").addEventListener("click", () => { state.favOnly = !state.favOnly; save(); render(); });
$("offtopic").addEventListener("click", () => { state.showOff = !state.showOff; render(); });
dark.addEventListener("change", () => state.view === "map" && render());
setupZoom();

async function loadNews() {
  state.data = await getJSON("/api/news");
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

async function getJSON(url, opts) {
  const r = await fetch(url, opts);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

async function waitForRefresh() {
  for (;;) {
    const st = await getJSON("/api/status");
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

// Une seule actualisation suivie à la fois ; si le serveur ne répond plus, le bouton est rendu et un message s'affiche
let refreshing = false;
async function track(job) {
  if (refreshing) return;
  refreshing = true;
  try {
    await job();
  } catch (exc) {
    setBusy(false, "Le serveur local ne répond pas : relancez le raccourci « Revue géopolitique ».");
  } finally {
    refreshing = false;
  }
}

const startRefresh = () => track(async () => {
  setBusy(true);
  await getJSON("/api/refresh", { method: "POST" });
  await waitForRefresh();
});

$("refresh").addEventListener("click", startRefresh);

// Page restée ouverte : nouvelle récupération quand les données ont plus de AUTO_REFRESH_MIN minutes
const AUTO_REFRESH_MIN = 60;
function autoRefresh() {
  const g = state.data && state.data.generated;
  if (g && Date.now() / 1000 - g > AUTO_REFRESH_MIN * 60) startRefresh();
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) autoRefresh(); });

let qTimer;
$("search").addEventListener("input", (e) => {
  clearTimeout(qTimer);
  qTimer = setTimeout(() => { state.q = norm(e.target.value.trim()); render(); }, 150);
});

// Ping régulier : garde le serveur local en vie tant que la page est ouverte, et relance la récupération si besoin
setInterval(() => { fetch("/api/status").catch(() => {}); autoRefresh(); }, 10 * 60 * 1000);

track(async () => {
  await loadNews();
  await waitForRefresh();
});
