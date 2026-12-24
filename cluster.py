"""Regroupe les articles qui traitent du même événement (sans dépendance externe).

Principe : chaque titre (+ début du chapô) devient un ensemble de mots significatifs,
pondérés par leur rareté (IDF) ; deux articles proches dans le temps et dont la similarité
dépasse SIM_MIN sont rapprochés. Les pays détectés comptent comme des mots, ce qui aide
à rapprocher un titre français et un titre anglais sur le même sujet.
"""
import math
import re

from classify import norm

SIM_MIN = 0.22          # similarité minimale entre deux articles d'un même groupe
MAX_GAP_HOURS = 36      # écart de publication maximal entre deux articles rapprochés
SUMMARY_CHARS = 0       # début du chapô pris en compte (0 = titre seul : moins de faux regroupements)

STOP = set("""
a au aux avec ce ces cet cette dans de des du elle en et est il ils la le les leur leurs lui mais ne ni
nos notre nous on ou par pas pour qu que qui sa se ses son sont sur ta te tes ton tu un une vos votre
vous apres avant chez comme contre depuis entre face fait faire hier lors moins plus selon sous tout
tous toute toutes tres deja encore ans an jour jours mardi lundi mercredi jeudi vendredi samedi dimanche
etre avoir ont été ete sera seront doit peut veut dit dire va vont aussi alors ainsi dont celle celui
the of and to in on for with at by from is are was were be been has have had its it this that these
those as an or but not no after before over under into about amid says said say new more than will
would could can may might his her their they them he she we you our who what when where why how which
also just still now year years day days week first last two three one report reports
monday tuesday wednesday thursday friday saturday sunday video live direct interview analyse analysis
""".split())

# Petit lexique commun français / anglais : aide à rapprocher deux titres de langues différentes.
CANON = {}
for group in """mort meurt deces dies died dead death decede
frappe strike airstrike raid bombardement
treve truce ceasefire cessez-le-feu
tue kill killed killing meurtrier deadly
accord deal agreement
sommet summit
guerre war
attaque attack
otage hostage
manifestation manifestant protest protester
election elect vote scrutin
pret loan
sanction sanctions
noel christmas
nucleaire nuclear
fmi imf
onu un
otan nato
exportation export
puce chip
enquete investigation probe
proces trial
condamne convicted sentenced guilty
explosion blast
seisme earthquake
inondation flood
migrant migrants
refugie refugee
ministre minister
elu elected
demission resign resigns resigned
arrestation arrested arrest
armee army military militaire
soldat soldier
frontiere border
negociation negotiation pourparler
paix peace
gouvernement government
parlement parliament
tarif tariff douane
petrole oil crude
gaz gas
incendie fire wildfire blaze
glissement landslide coulee
tempete storm
ouragan hurricane
secheresse drought
humanitaire humanitarian
expulsion deportation expulse deported
juge judge
tribunal court
menace threat threaten
avertit warn
retrait withdrawal
pape pope
assassinat assassination assassine assassinated
enleve kidnapped abducted enlevement kidnapping
espion spy espionnage espionage
navire ship vessel
petrolier tanker
blocus blockade
cyberattaque cyberattack
epidemie outbreak epidemic
secours rescue
disparu missing
blesse injured wounded
dette debt
ble wheat
""".strip().splitlines():
    words = group.split()
    for w in words:
        CANON[w] = words[0]

WORD = re.compile(r"[a-z0-9][a-z0-9'-]*")


def _tokens(it):
    text = norm(f"{it['title']} {it.get('summary', '')[:SUMMARY_CHARS]}").lower()
    toks = set()
    for w in WORD.findall(text):
        w = w.strip("'-")
        if "'" in w:                      # l'armée -> armée
            w = w.split("'", 1)[1]
        if len(w) < 3 and not w.isdigit():
            continue
        if w in STOP or (w.isdigit() and len(w) == 4 and w.startswith("20")):
            continue
        if len(w) > 4 and w.endswith("s"):  # pluriel grossier
            w = w[:-1]
        toks.add(CANON.get(w, w))
    toks |= {"#" + c for c in it.get("countries", [])}
    return toks


def assign(items):
    """Ajoute à chaque article : cluster (id du groupe) et cluster_sources (nb de sources distinctes)."""
    toks = [_tokens(it) for it in items]
    n = len(items)
    df = {}
    for ts in toks:
        for t in ts:
            df[t] = df.get(t, 0) + 1
    idf = {t: math.log((n + 1) / (c + 0.5)) for t, c in df.items()}

    def sim(a, b):
        inter = a & b
        if len(inter) < 2:
            return 0.0
        si = sum(idf[t] for t in inter)
        return si / (sum(idf[t] for t in a | b) or 1)

    # Tri chronologique ; chaque article rejoint le groupe le plus proche s'il en existe un.
    order = sorted(range(n), key=lambda i: items[i]["published"])
    clusters = []                      # liste de listes d'indices
    of = {}
    by_token = {}                      # mot -> groupes qui le contiennent (pour limiter les comparaisons)
    for i in order:
        cand = set()
        for t in toks[i]:
            cand.update(by_token.get(t, ()))
        best, best_s = None, SIM_MIN
        for c in cand:
            members = clusters[c]
            s = max((sim(toks[i], toks[j]) for j in members
                     if abs(items[i]["published"] - items[j]["published"]) <= MAX_GAP_HOURS * 3600), default=0)
            # un groupe déjà large doit ressembler en moyenne, pas seulement à un membre (évite les chaînes)
            if s >= SIM_MIN and len(members) >= 3:
                avg = sum(sim(toks[i], toks[j]) for j in members) / len(members)
                s = s if avg >= SIM_MIN * 0.5 else 0
            if s > best_s:
                best, best_s = c, s
        if best is None:
            best = len(clusters)
            clusters.append([])
        clusters[best].append(i)
        of[i] = best
        for t in toks[i]:
            by_token.setdefault(t, set()).add(best)

    for members in clusters:
        cid = items[members[0]]["id"]
        nsrc = len({items[j]["source"] for j in members})
        for j in members:
            items[j]["cluster"] = cid
            items[j]["cluster_sources"] = nsrc
    return items
