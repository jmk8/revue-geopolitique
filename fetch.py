"""Récupère les flux RSS, enrichit (image / chapô manquants), classe et écrit data/news.json."""
import calendar
import concurrent.futures as cf
import hashlib
import html
import json
import logging
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import feedparser

from classify import COUNTRIES, detect_places, detect_themes
from sources import FEEDS

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
NEWS_FILE = DATA / "news.json"
OG_CACHE_FILE = DATA / "og_cache.json"

WINDOW_HOURS = 48
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"
SUMMARY_MAX = 320
SHORT_SUMMARY = 80          # en dessous, on va chercher og:description
OG_CACHE_DAYS = 7

log = logging.getLogger("revue")


# ---------------------------------------------------------------- utilitaires
def http_get(url, timeout=15, limit=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "fr,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(limit) if limit else r.read()


def is_http(url):
    return isinstance(url, str) and url.lower().startswith(("http://", "https://"))


TRACKING = re.compile(r"^(utm_|at_|xtor|cmp|ref$|src$|ns_)", re.I)


def clean_link(url):
    p = urllib.parse.urlsplit(url.strip())
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if not TRACKING.match(k)]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), ""))


def strip_html(s):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s or "", flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    # bruit fréquent des flux WordPress / Guardian
    s = re.sub(r"\s*The post .{0,200}? appeared first on .{0,100}?\.?$", "", s)
    s = re.sub(r"\s*(Continue reading|Lire la suite|Read more)\W*$", "", s, flags=re.I)
    s = re.sub(r"\s*\[(…|\.\.\.)\]\s*$", "…", s)
    return s


def truncate(s, n=SUMMARY_MAX):
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0]
    return cut.rstrip(",;:.- ") + "…"


def entry_time(e):
    for k in ("published_parsed", "updated_parsed"):
        t = e.get(k)
        if t:
            return calendar.timegm(t)
    return None


def entry_image(e):
    best, best_w = None, -1
    for m in e.get("media_content", []) or []:
        url = m.get("url")
        if not is_http(url):
            continue
        typ, medium = m.get("type", ""), m.get("medium", "")
        if typ.startswith("video") or medium == "video":
            continue
        try:
            w = int(m.get("width") or 0)
        except ValueError:
            w = 0
        if w > best_w:
            best, best_w = url, w
    if best:
        return best
    for m in e.get("media_thumbnail", []) or []:
        if is_http(m.get("url")):
            return m["url"]
    for enc in e.get("enclosures", []) or []:
        if "image" in (enc.get("type") or "") and is_http(enc.get("href")):
            return enc["href"]
    for blob in [e.get("summary", "")] + [c.get("value", "") for c in e.get("content", []) or []]:
        m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', blob or "", re.I)
        if m and is_http(html.unescape(m.group(1))):
            return html.unescape(m.group(1))
    return None


def upgrade_image(url):
    # BBC : vignettes 240 px dans le flux, la même image existe en 800 px
    if url and "ichef.bbci.co.uk" in url:
        return re.sub(r"/(\d{2,3})/cpsprodpb/", "/800/cpsprodpb/", url)
    return url


META_RX = re.compile(r"<meta\s[^>]*>", re.I)
ATTR_RX = re.compile(r'([\w:-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')


def fetch_og(url):
    """Lit le début de la page article et renvoie og:image / og:description."""
    raw = http_get(url, timeout=12, limit=500_000)
    text = raw.decode("utf-8", errors="ignore")
    head = text.split("</head>", 1)[0]
    out = {}
    for tag in META_RX.findall(head):
        attrs = {m.group(1).lower(): (m.group(2) if m.group(2) is not None else m.group(3)) for m in ATTR_RX.finditer(tag)}
        key = (attrs.get("property") or attrs.get("name") or "").lower()
        val = html.unescape(attrs.get("content") or "").strip()
        if not val:
            continue
        if key in ("og:image", "og:image:url", "twitter:image") and "image" not in out:
            img = urllib.parse.urljoin(url, val)
            if is_http(img):
                out["image"] = img
        elif key in ("og:description", "description", "twitter:description") and "description" not in out:
            out["description"] = val
    return out


# ---------------------------------------------------------------- étapes
def fetch_feed(feed):
    name, url, lang, region, theme = feed
    data = http_get(url, timeout=20)
    parsed = feedparser.parse(data)
    if not parsed.entries and parsed.bozo:
        raise ValueError(f"flux illisible ({parsed.bozo_exception})")
    return feed, parsed.entries


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def build(progress=lambda msg: None):
    DATA.mkdir(exist_ok=True)
    now = time.time()
    since = now - WINDOW_HOURS * 3600
    errors, items = [], {}

    progress("Lecture des flux RSS…")
    with cf.ThreadPoolExecutor(12) as ex:
        futures = {ex.submit(fetch_feed, f): f for f in FEEDS}
        for fut in cf.as_completed(futures):
            feed = futures[fut]
            try:
                (name, url, lang, region, theme), entries = fut.result()
            except Exception as exc:
                log.warning("Flux en échec %s : %s", feed[1], exc)
                errors.append({"source": feed[0], "url": feed[1], "error": str(exc)[:200]})
                continue
            for e in entries:
                link, title = e.get("link"), strip_html(e.get("title", ""))
                if not is_http(link) or not title:
                    continue
                ts = entry_time(e)
                if ts is None or ts < since or ts > now + 3600:
                    continue
                key = clean_link(link)
                it = items.get(key)
                if it is None:
                    it = items[key] = {
                        "id": hashlib.sha1(key.encode()).hexdigest()[:12],
                        "title": title,
                        "link": link,
                        "summary": strip_html(e.get("summary", "")),
                        "image": upgrade_image(entry_image(e)),
                        "source": name,
                        "lang": lang,
                        "published": ts,
                        "_region_hints": set(),
                        "_theme_hints": set(),
                    }
                if region:
                    it["_region_hints"].add(region)
                if theme:
                    it["_theme_hints"].add(theme)

    # Doublons de titre au sein d'une même source (liens différents)
    seen = {}
    for key, it in list(items.items()):
        tkey = (it["source"], re.sub(r"\W+", "", it["title"].lower()))
        if tkey in seen:
            keep = items[seen[tkey]]
            keep["_region_hints"] |= it["_region_hints"]
            keep["_theme_hints"] |= it["_theme_hints"]
            del items[key]
        else:
            seen[tkey] = key

    # Enrichissement : image ou chapô manquants -> page de l'article
    cache = load_json(OG_CACHE_FILE, {})
    cache = {k: v for k, v in cache.items() if v.get("t", 0) > now - OG_CACHE_DAYS * 86400}
    todo = [it for it in items.values()
            if (not it["image"] or len(it["summary"]) < SHORT_SUMMARY) and it["link"] not in cache]
    if todo:
        progress(f"Recherche des images manquantes ({len(todo)} articles)…")

        def job(it):
            try:
                return it["link"], fetch_og(it["link"])
            except Exception as exc:
                log.info("og échec %s : %s", it["link"], exc)
                return it["link"], {}

        with cf.ThreadPoolExecutor(16) as ex:
            for link, og in ex.map(job, todo):
                og["t"] = now
                cache[link] = og
    write_json(OG_CACHE_FILE, cache)

    progress("Classement…")
    out = []
    for it in items.values():
        og = cache.get(it["link"], {})
        if not it["image"] and og.get("image"):
            it["image"] = upgrade_image(og["image"])
        if len(it["summary"]) < SHORT_SUMMARY and len(og.get("description", "")) > len(it["summary"]):
            it["summary"] = strip_html(og["description"])
        it["summary"] = truncate(it["summary"])
        if it["summary"].strip(" .…").lower() == it["title"].strip(" .…").lower():
            it["summary"] = ""

        text = f"{it['title']} . {it['summary']}"
        countries, regions = detect_places(text)
        for r in sorted(it.pop("_region_hints")):
            if r not in regions:
                regions.append(r)
        if not regions:
            regions = ["Monde"]
        themes = detect_themes(text, it["lang"])
        for t in sorted(it.pop("_theme_hints")):
            if t not in themes:
                themes.append(t)
        it.update(countries=countries, regions=regions, themes=themes)
        out.append(it)

    out.sort(key=lambda x: -x["published"])
    result = {
        "generated": now,
        "window_hours": WINDOW_HOURS,
        "feeds_total": len(FEEDS),
        "errors": errors,
        "country_regions": {c: r for c, (r, _) in COUNTRIES.items() if c != "_"},
        "items": out,
    }
    write_json(NEWS_FILE, result)
    log.info("Génération terminée : %d articles, %d flux en échec", len(out), len(errors))
    return result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    t0 = time.time()
    r = build(print)
    print(f"{len(r['items'])} articles en {time.time() - t0:.1f}s, erreurs : {r['errors']}")
