"use strict";

const REGIONS = ["Europe", "Moyen-Orient", "Afrique", "Asie-Pacifique", "Amériques", "Monde"];
const THEMES = ["Diplomatie", "Défense", "Conflits"];
const OTHER = "Autres";

const saved = JSON.parse(localStorage.getItem("revue-filtres") || "{}");
const state = { data: null, region: saved.region || null, country: null, theme: saved.theme || null, q: "" };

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

// --- filtres
const matchQ = (it) => !state.q || norm(`${it.title} ${it.summary} ${it.source} ${it.countries.join(" ")}`).includes(state.q);
const matchRegion = (it) => !state.region || it.regions.includes(state.region);
const matchCountry = (it) => !state.country || it.countries.includes(state.country);
const matchTheme = (it) => !state.theme || (state.theme === OTHER ? it.themes.length === 0 : it.themes.includes(state.theme));

function chip(label, count, on, onclick) {
  return el("button", { type: "button", class: "chip" + (on ? " on" : ""), onclick }, label, el("span", { class: "n" }, String(count)));
}

function save() {
  localStorage.setItem("revue-filtres", JSON.stringify({ region: state.region, theme: state.theme }));
}

function renderFilters(items) {
  // Régions (comptées avec thème + recherche)
  const base = items.filter((it) => matchTheme(it) && matchQ(it));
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
    const list = [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "fr"));
    const cc = $("countries");
    cc.replaceChildren();
    for (const [c, n] of list) cc.append(chip(c, n, state.country === c, () => { state.country = state.country === c ? null : c; render(); }));
    cRow.hidden = list.length === 0;
  } else {
    cRow.hidden = true;
  }

  // Thèmes (comptés avec région + pays + recherche)
  const geo = items.filter((it) => matchRegion(it) && matchCountry(it) && matchQ(it));
  const th = $("themes");
  th.replaceChildren(chip("Tous", geo.length, !state.theme, () => { state.theme = null; save(); render(); }));
  for (const t of THEMES) {
    const n = geo.filter((it) => it.themes.includes(t)).length;
    th.append(chip(t, n, state.theme === t, () => { state.theme = state.theme === t ? null : t; save(); render(); }));
  }
  const nOther = geo.filter((it) => it.themes.length === 0).length;
  th.append(chip("Hors thème", nOther, state.theme === OTHER, () => { state.theme = state.theme === OTHER ? null : OTHER; save(); render(); }));
}

function card(it, i) {
  const img = it.image
    ? el("div", { class: "thumb" }, el("img", { src: it.image, alt: "", loading: i < 12 ? "eager" : "lazy", referrerpolicy: "no-referrer",
        onerror: (e) => e.target.parentElement.classList.add("none") }))
    : null;
  const tags = el("div", { class: "tags" });
  for (const t of it.themes) tags.append(el("span", { class: `tag t-${t}` }, t));
  for (const c of it.countries.slice(0, 4)) tags.append(el("span", { class: "tag" }, c));
  const safe = /^https?:\/\//i.test(it.link) ? it.link : "#";
  return el("a", { class: "card", href: safe, target: "_blank", rel: "noopener noreferrer" },
    img,
    el("div", { class: "body" },
      el("div", { class: "src" }, el("b", {}, it.source), el("span", { class: "lang" }, it.lang.toUpperCase()), "· " + ago(it.published)),
      el("h2", {}, it.title),
      it.summary ? el("p", {}, it.summary) : null,
      tags));
}

function renderMeta() {
  const d = state.data;
  const meta = $("meta");
  if (!d || !d.generated) { meta.textContent = "Aucune donnée pour l'instant."; return; }
  const t = new Date(d.generated * 1000);
  meta.replaceChildren(
    `${d.items.length} articles · ${d.window_hours} dernières heures · mis à jour à ` +
    t.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }) + ` (${t.toLocaleDateString("fr-FR")})`);
  if (d.errors && d.errors.length) {
    const w = el("span", { class: "warn", title: d.errors.map((e) => `${e.source} : ${e.error}`).join("\n") },
      ` · ${d.errors.length} flux indisponible${d.errors.length > 1 ? "s" : ""}`);
    meta.append(w);
  }
}

function render() {
  if (!state.data) return;
  const items = state.data.items;
  renderFilters(items);
  const shown = items.filter((it) => matchRegion(it) && matchCountry(it) && matchTheme(it) && matchQ(it));
  $("grid").replaceChildren(...shown.map((it, i) => card(it, i)));
  $("empty").hidden = shown.length > 0 || items.length === 0;
}

async function loadNews() {
  const r = await fetch("/api/news");
  state.data = await r.json();
  renderMeta();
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
