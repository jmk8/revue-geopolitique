"""Teste des flux RSS avant de les ajouter à sources.py (ou tous les flux actuels, sans argument).

Pour chaque flux : nombre d'articles, combien sont datés, combien ont moins de 7 jours,
combien ont un chapô, et le titre le plus récent.

    .venv\\Scripts\\python.exe tools\\test_feeds.py https://exemple.fr/feed [autres adresses…]
    .venv\\Scripts\\python.exe tools\\test_feeds.py            (tous les flux de sources.py)
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import feedparser  # noqa: E402

import fetch  # noqa: E402


def check(name, url, now):
    try:
        entries = feedparser.parse(fetch.http_get(url, timeout=20)).entries
    except Exception as exc:
        return f"ÉCHEC {name[:28]:28} {str(exc)[:100]}"
    if not entries:
        return f"VIDE  {name[:28]:28} aucun article"
    times = [fetch.entry_time(e) for e in entries]
    dated = sum(1 for t in times if t)
    recent = sum(1 for t in times if t and now - t < fetch.WINDOW_HOURS * 3600)
    summaries = sum(1 for e in entries if len(fetch.strip_html(e.get("summary", ""))) >= fetch.SHORT_SUMMARY)
    warn = "" if dated == len(entries) and recent else "  ← à vérifier"
    title = fetch.strip_html(entries[0].get("title", ""))[:60]
    return (f"OK    {name[:28]:28} {len(entries):3d} articles, {dated:3d} datés, {recent:3d} récents, "
            f"{summaries:3d} chapôs | {title}{warn}")


def main(urls):
    now = time.time()
    feeds = [(u, u) for u in urls] or [(f"{f[0]} ({f[5] or f[3] or '-'})", f[1]) for f in fetch.ALL_FEEDS]
    for name, url in feeds:
        print(check(name, url, now))


if __name__ == "__main__":
    main(sys.argv[1:])
