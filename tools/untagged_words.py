"""Mots les plus fréquents dans les titres des articles sans thème (hors sujet exclus).

Aide à compléter les listes de mots-clés de classify.py : un mot fréquent ici qui relève
d'un thème est un bon candidat. Lit data/news.json (le dernier passage).

    .venv\\Scripts\\python.exe tools\\untagged_words.py [nombre de mots, 40 par défaut]
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from classify import norm  # noqa: E402
from cluster import STOP  # noqa: E402

WORD = re.compile(r"[a-z][a-z'-]{3,}")


def main(top=40):
    data = json.loads((ROOT / "data" / "news.json").read_text(encoding="utf-8"))
    items = [it for it in data["items"] if not it["themes"] and not it.get("offtopic")]
    print(f"{len(items)} articles sans thème sur {len(data['items'])}\n")
    for lang in ("fr", "en"):
        counts, example = Counter(), {}
        for it in items:
            if it.get("lang") != lang:
                continue
            words = set()
            for w in WORD.findall(norm(it["title"]).lower()):
                w = w.split("'", 1)[-1].strip("-")
                if len(w) >= 4 and w not in STOP:
                    words.add(w)
            for w in words:
                counts[w] += 1
                example.setdefault(w, it["title"])
        print(f"--- {lang} ---")
        for w, n in counts.most_common(top):
            print(f"{n:4d}  {w:<18} ex. : {example[w][:90]}")
        print()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
