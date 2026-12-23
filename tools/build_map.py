"""Génère web/world.json (contours des pays en chemins SVG) à partir de world-atlas.

À lancer une seule fois, ou si l'on change la liste des pays de classify.py :
    python tools/build_map.py chemin/vers/countries-110m.json

Source des contours : world-atlas 2 (countries-110m.json), dérivé de Natural Earth
(domaine public) ; licence ISC, Michael Bostock. https://github.com/topojson/world-atlas
Projection : Natural Earth I. Antarctique omis.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from classify import COUNTRIES  # noqa: E402

# Nom dans classify.py -> nom dans world-atlas (seulement quand ils diffèrent de la traduction évidente)
ATLAS = {
    "France": "France", "Allemagne": "Germany", "Royaume-Uni": "United Kingdom", "Italie": "Italy", "Espagne": "Spain",
    "Portugal": "Portugal", "Belgique": "Belgium", "Pays-Bas": "Netherlands", "Suisse": "Switzerland", "Autriche": "Austria",
    "Pologne": "Poland", "Tchéquie": "Czechia", "Slovaquie": "Slovakia", "Hongrie": "Hungary", "Roumanie": "Romania",
    "Bulgarie": "Bulgaria", "Grèce": "Greece", "Serbie": "Serbia", "Kosovo": "Kosovo", "Bosnie-Herzégovine": "Bosnia and Herz.",
    "Croatie": "Croatia", "Slovénie": "Slovenia", "Albanie": "Albania", "Macédoine du Nord": "Macedonia", "Monténégro": "Montenegro",
    "Moldavie": "Moldova", "Ukraine": "Ukraine", "Biélorussie": "Belarus", "Russie": "Russia", "Lituanie": "Lithuania",
    "Lettonie": "Latvia", "Estonie": "Estonia", "Finlande": "Finland", "Suède": "Sweden", "Norvège": "Norway",
    "Danemark": "Denmark", "Groenland": "Greenland", "Islande": "Iceland", "Irlande": "Ireland", "Turquie": "Turkey",
    "Géorgie": "Georgia", "Arménie": "Armenia", "Azerbaïdjan": "Azerbaijan", "Chypre": "Cyprus",
    "Israël": "Israel", "Palestine": "Palestine", "Liban": "Lebanon", "Syrie": "Syria", "Jordanie": "Jordan", "Irak": "Iraq",
    "Iran": "Iran", "Arabie saoudite": "Saudi Arabia", "Yémen": "Yemen", "Oman": "Oman", "Émirats arabes unis": "United Arab Emirates",
    "Qatar": "Qatar", "Koweït": "Kuwait",
    "Égypte": "Egypt", "Libye": "Libya", "Tunisie": "Tunisia", "Algérie": "Algeria", "Maroc": "Morocco", "Mauritanie": "Mauritania",
    "Sénégal": "Senegal", "Mali": "Mali", "Burkina Faso": "Burkina Faso", "Niger": "Niger", "Tchad": "Chad",
    "Soudan du Sud": "S. Sudan", "Soudan": "Sudan", "Éthiopie": "Ethiopia", "Érythrée": "Eritrea", "Somalie": "Somalia",
    "Djibouti": "Djibouti", "Kenya": "Kenya", "Ouganda": "Uganda", "Tanzanie": "Tanzania", "Rwanda": "Rwanda", "Burundi": "Burundi",
    "RD Congo": "Dem. Rep. Congo", "Congo-Brazzaville": "Congo", "Gabon": "Gabon", "Cameroun": "Cameroon",
    "Centrafrique": "Central African Rep.", "Nigeria": "Nigeria", "Ghana": "Ghana", "Côte d'Ivoire": "Côte d'Ivoire",
    "Guinée-Bissau": "Guinea-Bissau", "Guinée équatoriale": "Eq. Guinea", "Guinée": "Guinea", "Sierra Leone": "Sierra Leone",
    "Liberia": "Liberia", "Togo": "Togo", "Bénin": "Benin", "Gambie": "Gambia", "Angola": "Angola", "Mozambique": "Mozambique",
    "Zambie": "Zambia", "Zimbabwe": "Zimbabwe", "Malawi": "Malawi", "Namibie": "Namibia", "Botswana": "Botswana",
    "Afrique du Sud": "South Africa", "Madagascar": "Madagascar",
    "Chine": "China", "Taïwan": "Taiwan", "Japon": "Japan", "Corée du Nord": "North Korea", "Corée du Sud": "South Korea",
    "Mongolie": "Mongolia", "Inde": "India", "Pakistan": "Pakistan", "Afghanistan": "Afghanistan", "Bangladesh": "Bangladesh",
    "Sri Lanka": "Sri Lanka", "Népal": "Nepal", "Birmanie": "Myanmar", "Thaïlande": "Thailand", "Cambodge": "Cambodia",
    "Laos": "Laos", "Vietnam": "Vietnam", "Malaisie": "Malaysia", "Indonésie": "Indonesia", "Philippines": "Philippines",
    "Australie": "Australia", "Nouvelle-Zélande": "New Zealand", "Papouasie-Nouvelle-Guinée": "Papua New Guinea",
    "Kazakhstan": "Kazakhstan", "Ouzbékistan": "Uzbekistan", "Kirghizistan": "Kyrgyzstan", "Tadjikistan": "Tajikistan",
    "Turkménistan": "Turkmenistan",
    "États-Unis": "United States of America", "Canada": "Canada", "Mexique": "Mexico", "Cuba": "Cuba", "Haïti": "Haiti",
    "Venezuela": "Venezuela", "Colombie": "Colombia", "Équateur": "Ecuador", "Pérou": "Peru", "Bolivie": "Bolivia",
    "Brésil": "Brazil", "Argentine": "Argentina", "Chili": "Chile", "Paraguay": "Paraguay", "Uruguay": "Uruguay",
    "Panama": "Panama", "Nicaragua": "Nicaragua", "Honduras": "Honduras", "Guatemala": "Guatemala", "Salvador": "El Salvador",
    "République dominicaine": "Dominican Rep.",
}


def natural_earth(lon, lat):
    l, p = math.radians(lon), math.radians(lat)
    p2 = p * p
    p4 = p2 * p2
    x = l * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)))
    y = p * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))
    return x, y


def main(src):
    topo = json.loads(Path(src).read_text(encoding="utf-8"))
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(indices):
        pts = []
        for i in indices:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.extend(a if not pts else a[1:])
        return pts

    W = 1000
    xmax, _ = natural_earth(180, 0)
    _, ymax = natural_earth(0, 90)
    k = W / (2 * xmax)
    H = round(2 * ymax * k)

    def path(rings):
        out = []
        for r in rings:
            pts = [natural_earth(lon, lat) for lon, lat in r]
            coords = [(round((x + xmax) * k, 1), round((ymax - y) * k, 1)) for x, y in pts]
            # chemin relatif pour réduire la taille
            d = [f"M{coords[0][0]} {coords[0][1]}"]
            px, py = coords[0]
            for cx, cy in coords[1:]:
                dx, dy = round(cx - px, 1), round(cy - py, 1)
                if dx == 0 and dy == 0:
                    continue
                d.append(f"l{dx:g} {dy:g}")
                px, py = round(px + dx, 1), round(py + dy, 1)
            out.append("".join(d) + "z")
        return "".join(out)

    by_name, jumps = {}, []
    for g in topo["objects"]["countries"]["geometries"]:
        name = g["properties"]["name"]
        if name == "Antarctica" or g.get("type") is None:
            continue
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        rings = [ring(r) for poly in polys for r in poly]
        for n, r in enumerate(rings):
            if any(abs(a - b) > 180 for (a, _), (b, _) in zip(r, r[1:])):
                # anneau à cheval sur l'antiméridien (Tchoukotka, Fidji) : on le ramène sur le bord droit
                jumps.append(name)
                rings[n] = [(min(lon + 360 if lon < 0 else lon, 180), lat) for lon, lat in r]
        by_name[name] = path(rings)

    reverse = {v: k for k, v in ATLAS.items()}
    missing = [n for n in ATLAS.values() if n not in by_name]
    if missing:
        raise SystemExit(f"Noms absents de world-atlas : {missing}")
    unknown = [c for c in ATLAS if c not in COUNTRIES]
    if unknown:
        raise SystemExit(f"Pays absents de classify.py : {unknown}")
    off_map = [c for c, (r, _) in COUNTRIES.items() if c not in ATLAS and r != "Monde" and c != "_"]

    out = {
        "source": "world-atlas 2 (Natural Earth 1:110m, domaine public ; licence ISC M. Bostock)",
        "width": W, "height": H,
        "countries": {reverse[n]: d for n, d in by_name.items() if n in reverse},
        "background": [d for n, d in by_name.items() if n not in reverse],
        "off_map": off_map,
    }
    dest = ROOT / "web" / "world.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{dest} : {dest.stat().st_size // 1024} Ko, {len(out['countries'])} pays, "
          f"hors carte (trop petits à cette échelle) : {off_map}, anneaux ramenés au bord (antiméridien) : {sorted(set(jumps))}")


if __name__ == "__main__":
    main(sys.argv[1])
