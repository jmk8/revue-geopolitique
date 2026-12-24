"""Récupère les flux RSS, enrichit (image / chapô manquants), classe et écrit data/news.json."""
import calendar
import concurrent.futures as cf
import hashlib
import html
import json
import logging
import re
import threading
import time
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

import feedparser

from classify import COUNTRIES, THEMES, detect_places, detect_themes, is_offtopic
from cluster import assign as assign_clusters
from sources import FEEDS, POLITICS_FEEDS, SOURCES

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
NEWS_FILE = DATA / "news.json"
OG_CACHE_FILE = DATA / "og_cache.json"

# Tous les flux sous une même forme : (nom, url, langue, région, thème, pays).
# Le pays n'est renseigné que pour la politique intérieure (POLITICS_FEEDS).
ALL_FEEDS = [f + (None,) for f in FEEDS] + [(n, u, lang, None, t, c) for n, u, lang, t, c in POLITICS_FEEDS]

WINDOW_HOURS = 7 * 24      # la page propose 24 h / 48 h / 7 jours
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"
SUMMARY_MAX = 320
SHORT_SUMMARY = 80          # en dessous, on va chercher og:description
OG_CACHE_DAYS = 8

log = logging.getLogger("revue")


# ---------------------------------------------------------------- utilitaires
def http_get(url, timeout=15, limit=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "fr,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit) if limit else r.read()
        encoding = (r.headers.get("Content-Encoding") or "").lower()
    # Certains serveurs (ONU) envoient du gzip sans qu'on l'ait demandé ; urllib ne le décompresse pas.
    # decompressobj accepte un contenu tronqué (lecture limitée à `limit` octets).
    if encoding == "gzip" or data[:2] == b"\x1f\x8b":
        data = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data)
    return data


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
    data = http_get(feed[1], timeout=20)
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


def _keep_previous(items, since, now):
    """Reprend les articles du passage précédent encore dans la fenêtre mais sortis des flux.

    Les flux ne gardent souvent que 20 à 50 articles : sans cela, la vue « 7 jours »
    serait presque vide pour les sources à fort volume. Rien d'autre n'est conservé."""
    old = load_json(NEWS_FILE, {}).get("items", [])
    kept = 0
    for it in old:
        key = clean_link(it.get("link", ""))
        if key in items or it.get("source") not in SOURCES:
            continue
        if not (since <= it.get("published", 0) <= now + 3600):
            continue
        items[key] = {
            "id": it["id"], "title": it["title"], "link": it["link"], "summary": it.get("summary", ""),
            "image": it.get("image"), "source": it["source"], "lang": it.get("lang", "en"),
            "published": it["published"],
            "_region_hints": set(it.get("feed_regions", [])), "_theme_hints": set(it.get("feed_themes", [])),
            "_country_hints": set(it.get("feed_countries", [])), "_revue": it.get("revue", True),
        }
        kept += 1
    return kept


def build(progress=lambda msg: None):
    DATA.mkdir(exist_ok=True)
    now = time.time()
    since = now - WINDOW_HOURS * 3600
    errors, items, feeds = [], {}, []

    progress("Lecture des flux RSS…")
    with cf.ThreadPoolExecutor(12) as ex:
        futures = {ex.submit(fetch_feed, f): f for f in ALL_FEEDS}
        for fut in cf.as_completed(futures):
            feed = futures[fut]
            try:
                (name, url, lang, region, theme, country), entries = fut.result()
            except Exception as exc:
                log.warning("Flux en échec %s : %s", feed[1], exc)
                errors.append({"source": feed[0], "url": feed[1], "error": str(exc)[:200]})
                continue
            stat = {"source": name, "url": url, "entries": len(entries), "recent": 0, "newest": None}
            feeds.append(stat)
            for e in entries:
                link, title = e.get("link"), strip_html(e.get("title", ""))
                if not is_http(link) or not title:
                    continue
                ts = entry_time(e)
                if ts is not None and ts <= now + 3600:
                    stat["newest"] = max(stat["newest"] or 0, ts)
                if ts is None or ts < since or ts > now + 3600:
                    continue
                stat["recent"] += 1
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
                        "_country_hints": set(),   # politique intérieure : pays du flux
                        "_revue": False,           # vrai s'il vient d'au moins un flux de la revue géopolitique
                    }
                if region:
                    it["_region_hints"].add(region)
                if theme:
                    it["_theme_hints"].add(theme)
                if country:
                    it["_country_hints"].add(country)
                else:
                    it["_revue"] = True

    # Flux qui répondent mais n'ont rien publié dans la fenêtre : probablement cassés ou abandonnés
    silent = [{"source": f["source"], "url": f["url"],
               "error": "aucun article" if not f["entries"] else "aucun article daté de moins de %d jours" % (WINDOW_HOURS // 24)}
              for f in feeds if f["recent"] == 0]
    for f in silent:
        log.warning("Flux muet %s : %s", f["url"], f["error"])

    kept = _keep_previous(items, since, now)

    # Doublons de titre au sein d'une même source (liens différents)
    seen = {}
    for key, it in list(items.items()):
        tkey = (it["source"], re.sub(r"\W+", "", it["title"].lower()))
        if tkey in seen:
            keep = items[seen[tkey]]
            keep["_region_hints"] |= it["_region_hints"]
            keep["_theme_hints"] |= it["_theme_hints"]
            keep["_country_hints"] |= it["_country_hints"]
            keep["_revue"] = keep["_revue"] or it["_revue"]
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

        # Au plus 3 requêtes simultanées par site (au-delà, certains répondent 429)
        per_host = {}
        for it in todo:
            per_host.setdefault(urllib.parse.urlsplit(it["link"]).netloc, threading.Semaphore(3))

        def job(it):
            try:
                with per_host[urllib.parse.urlsplit(it["link"]).netloc]:
                    return it["link"], fetch_og(it["link"]), True
            except Exception as exc:
                log.info("og échec %s : %s", it["link"], exc)
                # 403/404 : inutile de réessayer ; 429, 5xx, délai dépassé : on réessaiera au prochain passage
                code = getattr(exc, "code", None)
                return it["link"], {}, code in (401, 403, 404, 410)

        with cf.ThreadPoolExecutor(16) as ex:
            for link, og, cacheable in ex.map(job, todo):
                if cacheable:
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

        region_hints, theme_hints = sorted(it.pop("_region_hints")), sorted(it.pop("_theme_hints"))
        country_hints, revue = sorted(it.pop("_country_hints")), it.pop("_revue")
        countries, minor, regions = detect_places(it["title"], it["summary"])
        for r in region_hints:
            if r not in regions:
                regions.append(r)
        if not regions:
            regions = ["Monde"]
        themes, geo_score = detect_themes(it["title"], it["summary"], it["lang"])
        for t in theme_hints:
            if t not in themes:
                themes.append(t)
        info = SOURCES.get(it["source"], {})
        it.update(countries=countries, countries_minor=minor, regions=regions, themes=themes,
                  offtopic=info.get("type", "info") == "info" and not theme_hints and is_offtopic(it["title"], it["summary"], it["lang"], geo_score),
                  source_type=info.get("type", "info"), paywall=bool(info.get("payant")),
                  feed_regions=region_hints, feed_themes=theme_hints, feed_countries=country_hints, revue=revue)
        out.append(it)

    out.sort(key=lambda x: -x["published"])
    progress("Regroupement des articles par événement…")
    assign_clusters(out)
    result = {
        "generated": now,
        "window_hours": WINDOW_HOURS,
        "feeds_total": len(ALL_FEEDS),
        "errors": errors,
        "silent": silent,
        "themes": THEMES,
        "country_regions": {c: r for c, (r, _) in COUNTRIES.items() if c != "_"},
        "items": out,
    }
    write_json(NEWS_FILE, result)
    log.info("Génération terminée : %d articles (dont %d repris du passage précédent), %d flux en échec, %d muets",
             len(out), kept, len(errors), len(silent))
    return result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    t0 = time.time()
    r = build(print)
    print(f"{len(r['items'])} articles en {time.time() - t0:.1f}s")
    for e in r["errors"]:
        print(f"  en échec : {e['source']} ({e['url']}) : {e['error']}")
    for e in r["silent"]:
        print(f"  muet : {e['source']} ({e['url']}) : {e['error']}")
