"""Classement par mots-clés : pays / régions et thèmes.

Syntaxe des mots-clés :
  - insensible à la casse et aux accents ;
  - "mot*"  = préfixe (mot, mots, motif...) ;
  - "=MOT"  = sensible à la casse (pour les sigles : US, UE, UN...).
Les mots-clés les plus longs sont testés en premier : "Corée du Nord" l'emporte sur "Corée".
"""
import re
import unicodedata

REGIONS = ["Europe", "Moyen-Orient", "Afrique", "Asie-Pacifique", "Amériques", "Monde"]

# Pays : (région, mots-clés séparés par des virgules)
COUNTRIES = {
    # ---------------- Europe ----------------
    "France": ("Europe", "france, francais, francaise, francais, francaises, french, elysee, quai d'orsay, macron"),
    "Allemagne": ("Europe", "allemagne, allemand, allemande, allemands, allemandes, germany, german, germans, berlin, bundeswehr"),
    "Royaume-Uni": ("Europe", "royaume-uni, britannique*, grande-bretagne, british, britain, =UK, londres, london, downing street"),
    "Italie": ("Europe", "italie, italien*, italy, italian*, rome"),
    "Espagne": ("Europe", "espagne, espagnol*, spain, spanish, madrid"),
    "Portugal": ("Europe", "portugal, portugais*, portuguese, lisbonne, lisbon"),
    "Belgique": ("Europe", "belgique, belge*, belgium, belgian*"),
    "Pays-Bas": ("Europe", "pays-bas, neerlandais*, netherlands, dutch, la haye, the hague, amsterdam"),
    "Suisse": ("Europe", "suisse*, switzerland, swiss, geneve, geneva, berne"),
    "Autriche": ("Europe", "autriche, autrichien*, austria, austrian*, vienne, vienna"),
    "Pologne": ("Europe", "pologne, polonais*, poland, polish, varsovie, warsaw"),
    "Tchéquie": ("Europe", "tchequie, republique tcheque, tcheque*, czech*, prague"),
    "Slovaquie": ("Europe", "slovaquie, slovaque*, slovakia, slovak"),
    "Hongrie": ("Europe", "hongrie, hongrois*, hungary, hungarian*, budapest, orban"),
    "Roumanie": ("Europe", "roumanie, roumain*, romania, romanian*, bucarest, bucharest"),
    "Bulgarie": ("Europe", "bulgarie, bulgare*, bulgaria, bulgarian*, sofia"),
    "Grèce": ("Europe", "grece, grec, grecs, grecque*, greece, greek*, athenes, athens"),
    "Serbie": ("Europe", "serbie, serbe*, serbia, serbian*, belgrade"),
    "Kosovo": ("Europe", "kosovo, kosovar*, pristina"),
    "Bosnie-Herzégovine": ("Europe", "bosnie, bosnia*, sarajevo"),
    "Croatie": ("Europe", "croatie, croate*, croatia*, zagreb"),
    "Slovénie": ("Europe", "slovenie, slovene*, slovenia*"),
    "Albanie": ("Europe", "albanie, albanais*, albania*, tirana"),
    "Macédoine du Nord": ("Europe", "macedoine du nord, north macedonia*, skopje"),
    "Monténégro": ("Europe", "montenegro*"),
    "Moldavie": ("Europe", "moldavie, moldave*, moldova*, chisinau, transnistrie, transnistria"),
    "Ukraine": ("Europe", "ukraine, ukrainien*, ukrainian*, kiev, kyiv, kharkiv, odessa, zaporijia, zaporizhzhia, donbass, donbas, donetsk, louhansk, luhansk, kherson, crimee, crimea, zelensky*, zelenskyy"),
    "Biélorussie": ("Europe", "bielorussie, bielorusse*, belarus*, minsk, loukachenko, lukashenko"),
    "Russie": ("Europe", "russie, russe, russes, russian*, russia, moscou, moscow, kremlin, poutine, putin, lavrov, kaliningrad"),
    "Lituanie": ("Europe", "lituanie, lituanien*, lithuania*, vilnius"),
    "Lettonie": ("Europe", "lettonie, letton*, latvia*, riga"),
    "Estonie": ("Europe", "estonie, estonien*, estonia*, tallinn"),
    "Finlande": ("Europe", "finlande, finlandais*, finland, finnish, helsinki"),
    "Suède": ("Europe", "suede, suedois*, sweden, swedish, stockholm"),
    "Norvège": ("Europe", "norvege, norvegien*, norway, norwegian*, oslo"),
    "Danemark": ("Europe", "danemark, danois*, denmark, danish, copenhague, copenhagen"),
    "Groenland": ("Europe", "groenland*, greenland*, nuuk"),
    "Islande": ("Europe", "islande, islandais*, iceland*, reykjavik"),
    "Irlande": ("Europe", "irlande, irlandais*, ireland, irish, dublin"),
    "Turquie": ("Europe", "turquie, turc, turcs, turque*, turkey, turkish, turkiye, ankara, istanbul, erdogan"),
    "Géorgie": ("Europe", "georgie, georgien*, tbilissi, tbilisi"),
    "Arménie": ("Europe", "armenie, armenien*, armenia*, erevan, yerevan"),
    "Azerbaïdjan": ("Europe", "azerbaidjan*, azerbaijan*, azeri*, bakou, baku, haut-karabakh, karabakh"),
    "Chypre": ("Europe", "chypre, chypriote*, cyprus, cypriot*"),
    "Union européenne": ("Europe", "union europeenne, european union, =UE, =EU, commission europeenne, european commission, parlement europeen, european parliament, bruxelles, brussels"),
    # ---------------- Moyen-Orient ----------------
    "Israël": ("Moyen-Orient", "israel*, tel-aviv, tel aviv, jerusalem, tsahal, =IDF, netanyahu, netanyahou"),
    "Palestine": ("Moyen-Orient", "palestin*, gaza*, cisjordanie, west bank, hamas, ramallah"),
    "Liban": ("Moyen-Orient", "liban, libanais*, lebanon, lebanese, beyrouth, beirut, hezbollah"),
    "Syrie": ("Moyen-Orient", "syrie, syrien*, syria, syrian*, damas, damascus, alep, aleppo"),
    "Jordanie": ("Moyen-Orient", "jordanie, jordanien*, jordan, jordanian*, amman"),
    "Irak": ("Moyen-Orient", "irak, iraq, irakien*, iraqi*, bagdad, baghdad, kurdistan irakien, erbil"),
    "Iran": ("Moyen-Orient", "iran, iranien*, iranian*, teheran, tehran, khamenei, gardiens de la revolution, revolutionary guard*"),
    "Arabie saoudite": ("Moyen-Orient", "arabie saoudite, saoudien*, saudi*, riyad, riyadh"),
    "Yémen": ("Moyen-Orient", "yemen*, houthi*, sanaa, aden"),
    "Oman": ("Moyen-Orient", "oman, omanais*, omani*, mascate, muscat"),
    "Émirats arabes unis": ("Moyen-Orient", "emirats, emirati*, =UAE, abou dhabi, abu dhabi, dubai"),
    "Qatar": ("Moyen-Orient", "qatar*, doha"),
    "Bahreïn": ("Moyen-Orient", "bahrein*, bahrain*"),
    "Koweït": ("Moyen-Orient", "koweit*, kuwait*"),
    # ---------------- Afrique ----------------
    "Égypte": ("Afrique", "egypte, egyptien*, egypt, egyptian*, le caire, cairo, sissi, sisi"),
    "Libye": ("Afrique", "libye, libyen*, libya*, tripoli, benghazi"),
    "Tunisie": ("Afrique", "tunisie, tunisien*, tunisia*, tunis"),
    "Algérie": ("Afrique", "algerie, algerien*, algeria*, alger, algiers"),
    "Maroc": ("Afrique", "maroc, marocain*, morocco, moroccan*, rabat, sahara occidental, western sahara"),
    "Mauritanie": ("Afrique", "mauritanie, mauritanien*, mauritania*, nouakchott"),
    "Sénégal": ("Afrique", "senegal*, dakar"),
    "Mali": ("Afrique", "mali, malien*, malian*, bamako"),
    "Burkina Faso": ("Afrique", "burkina*, ouagadougou"),
    "Niger": ("Afrique", "niger, nigerien, nigerienne, nigeriens, nigeriennes, niamey"),
    "Tchad": ("Afrique", "tchad*, chad, chadian*, ndjamena, n'djamena"),
    "Soudan du Sud": ("Afrique", "soudan du sud, sud-soudan*, south sudan*, juba"),
    "Soudan": ("Afrique", "soudan, soudanais*, sudan, sudanese, khartoum, darfour, darfur, fsr, =RSF"),
    "Éthiopie": ("Afrique", "ethiopie, ethiopien*, ethiopia*, addis-abeba, addis ababa, tigray"),
    "Érythrée": ("Afrique", "erythree, erythreen*, eritrea*, asmara"),
    "Somalie": ("Afrique", "somalie, somalien*, somalia*, mogadiscio, mogadishu, shebab, al-shabab, somaliland"),
    "Djibouti": ("Afrique", "djibouti*"),
    "Kenya": ("Afrique", "kenya*, nairobi"),
    "Ouganda": ("Afrique", "ouganda*, uganda*, kampala"),
    "Tanzanie": ("Afrique", "tanzanie, tanzanien*, tanzania*, dodoma"),
    "Rwanda": ("Afrique", "rwanda*, kigali"),
    "Burundi": ("Afrique", "burundi*, gitega, bujumbura"),
    "RD Congo": ("Afrique", "republique democratique du congo, democratic republic of congo, democratic republic of the congo, =RDC, =DRC, rd congo, congo-kinshasa, kinshasa, goma, m23, congo, congolais*, congolese"),
    "Congo-Brazzaville": ("Afrique", "congo-brazzaville, republique du congo, brazzaville"),
    "Gabon": ("Afrique", "gabon*, libreville"),
    "Cameroun": ("Afrique", "cameroun*, cameroon*, yaounde"),
    "Centrafrique": ("Afrique", "centrafrique, centrafricain*, central african republic, bangui"),
    "Nigeria": ("Afrique", "nigeria, nigerian, nigerians, nigerian*, abuja, lagos, boko haram"),
    "Ghana": ("Afrique", "ghana*, accra"),
    "Côte d'Ivoire": ("Afrique", "cote d'ivoire, ivoirien*, ivory coast, ivorian*, abidjan"),
    "Guinée-Bissau": ("Afrique", "guinee-bissau, guinea-bissau, bissau"),
    "Guinée équatoriale": ("Afrique", "guinee equatoriale, equatorial guinea, malabo"),
    "Guinée": ("Afrique", "guinee, guineen*, guinea, guinean*, conakry"),
    "Sierra Leone": ("Afrique", "sierra leone*, freetown"),
    "Liberia": ("Afrique", "liberia*, monrovia"),
    "Togo": ("Afrique", "togo*, lome"),
    "Bénin": ("Afrique", "benin*, cotonou, porto-novo"),
    "Gambie": ("Afrique", "gambie, gambia*, banjul"),
    "Angola": ("Afrique", "angola*, luanda"),
    "Mozambique": ("Afrique", "mozambique, mozambicain*, mozambican*, maputo, cabo delgado"),
    "Zambie": ("Afrique", "zambie, zambia*, lusaka"),
    "Zimbabwe": ("Afrique", "zimbabwe*, harare"),
    "Malawi": ("Afrique", "malawi*, lilongwe"),
    "Namibie": ("Afrique", "namibie, namibia*, windhoek"),
    "Botswana": ("Afrique", "botswana*, gaborone"),
    "Afrique du Sud": ("Afrique", "afrique du sud, sud-africain*, south africa*, pretoria, johannesburg, le cap, cape town"),
    "Madagascar": ("Afrique", "madagascar, malgache*, malagasy, antananarivo"),
    # ---------------- Asie-Pacifique ----------------
    "Chine": ("Asie-Pacifique", "chine, chinois*, china, chinese, pekin, beijing, xi jinping, hong kong, shanghai, xinjiang, tibet*, ouighour*, uyghur*"),
    "Taïwan": ("Asie-Pacifique", "taiwan*, taipei"),
    "Japon": ("Asie-Pacifique", "japon, japonais*, japan, japanese, tokyo"),
    "Corée du Nord": ("Asie-Pacifique", "coree du nord, nord-coree*, nord-coreen*, north korea*, pyongyang, kim jong"),
    "Corée du Sud": ("Asie-Pacifique", "coree du sud, sud-coree*, sud-coreen*, south korea*, seoul"),
    "Mongolie": ("Asie-Pacifique", "mongolie, mongol*"),
    "Inde": ("Asie-Pacifique", "inde, indien, indienne, indiens, indiennes, india, indian, indians, new delhi, delhi, modi, cachemire, kashmir*"),
    "Pakistan": ("Asie-Pacifique", "pakistan*, islamabad, karachi, lahore"),
    "Afghanistan": ("Asie-Pacifique", "afghan*, kaboul, kabul, taliban*, talibans"),
    "Bangladesh": ("Asie-Pacifique", "bangladesh*, dacca, dhaka"),
    "Sri Lanka": ("Asie-Pacifique", "sri lanka*, colombo"),
    "Népal": ("Asie-Pacifique", "nepal*, katmandou, kathmandu"),
    "Birmanie": ("Asie-Pacifique", "birmanie, birman*, myanmar, burma*, naypyidaw, rangoun, yangon, junte birmane"),
    "Thaïlande": ("Asie-Pacifique", "thailande, thailandais*, thailand, thai, bangkok"),
    "Cambodge": ("Asie-Pacifique", "cambodge, cambodgien*, cambodia*, phnom penh"),
    "Laos": ("Asie-Pacifique", "laos, laotien*, vientiane"),
    "Vietnam": ("Asie-Pacifique", "vietnam*, viet nam, hanoi"),
    "Malaisie": ("Asie-Pacifique", "malaisie, malaisien*, malaysia*, kuala lumpur"),
    "Singapour": ("Asie-Pacifique", "singapour, singapore*"),
    "Indonésie": ("Asie-Pacifique", "indonesie, indonesien*, indonesia*, jakarta"),
    "Philippines": ("Asie-Pacifique", "philippines, philippin*, filipino*, manille, manila"),
    "Australie": ("Asie-Pacifique", "australie, australien*, australia*, canberra, sydney"),
    "Nouvelle-Zélande": ("Asie-Pacifique", "nouvelle-zelande, new zealand*, wellington"),
    "Papouasie-Nouvelle-Guinée": ("Asie-Pacifique", "papouasie-nouvelle-guinee, papua new guinea"),
    "Kazakhstan": ("Asie-Pacifique", "kazakhstan*, kazakh*, astana"),
    "Ouzbékistan": ("Asie-Pacifique", "ouzbekistan, uzbekistan, ouzbek*, uzbek*, tachkent, tashkent"),
    "Kirghizistan": ("Asie-Pacifique", "kirghizistan, kyrgyzstan, bichkek, bishkek"),
    "Tadjikistan": ("Asie-Pacifique", "tadjikistan, tajikistan, douchanbe, dushanbe"),
    "Turkménistan": ("Asie-Pacifique", "turkmenistan, achgabat, ashgabat"),
    # ---------------- Amériques ----------------
    "États-Unis": ("Amériques", "etats-unis, etats unis, united states, =US, =USA, =U.S., americain, americaine, americains, americaines, american, americans, washington, maison blanche, white house, pentagone, pentagon, trump, rubio, hegseth, congres americain, us congress"),
    "Canada": ("Amériques", "canada, canadien*, canadian*, ottawa"),
    "Mexique": ("Amériques", "mexique, mexicain*, mexico, mexican*"),
    "Cuba": ("Amériques", "cuba, cubain*, cuban*, la havane, havana"),
    "Haïti": ("Amériques", "haiti*, port-au-prince"),
    "Venezuela": ("Amériques", "venezuela*, caracas, maduro"),
    "Colombie": ("Amériques", "colombie, colombien*, colombia*, bogota"),
    "Équateur": ("Amériques", "equateur, equatorien*, ecuador*, quito"),
    "Pérou": ("Amériques", "perou, peruvien*, peru, peruvian*, lima"),
    "Bolivie": ("Amériques", "bolivie, bolivien*, bolivia*, la paz"),
    "Brésil": ("Amériques", "bresil, bresilien*, brazil*, brasilia, lula"),
    "Argentine": ("Amériques", "argentine*, argentin, argentins, argentina, buenos aires, milei"),
    "Chili": ("Amériques", "chili, chilien*, chile, chilean*, santiago du chili"),
    "Paraguay": ("Amériques", "paraguay*, asuncion"),
    "Uruguay": ("Amériques", "uruguay*, montevideo"),
    "Panama": ("Amériques", "panama*"),
    "Nicaragua": ("Amériques", "nicaragua*, managua"),
    "Honduras": ("Amériques", "honduras, hondurien*, honduran*"),
    "Guatemala": ("Amériques", "guatemala*"),
    "Salvador": ("Amériques", "el salvador, salvador, salvadorien*, salvadoran*, bukele"),
    "République dominicaine": ("Amériques", "republique dominicaine, dominican republic"),
    # Leurre : absorbe "latino-américain", "Latin America"... pour ne pas les compter comme États-Unis
    "_": ("Monde", "latin america*, amerique latine, latino-americain*, sud-americain*, south america*, amerique du sud, central america*, amerique centrale"),
    # ---------------- Monde (organisations) ----------------
    "ONU": ("Monde", "onu, nations unies, united nations, =UN, conseil de securite, security council, guterres, unesco, unicef, =OMS, =WHO, casques bleus, peacekeep*"),
    "OTAN": ("Monde", "otan, nato, alliance atlantique, rutte"),
}

# Mots désignant une région sans pays précis
REGION_WORDS = {
    "Europe": "europe, europeen, europeenne, europeens, europeennes, european*, balkans, pays baltes, baltic*, baltique",
    "Moyen-Orient": "moyen-orient, proche-orient, middle east*, mideast, golfe persique, persian gulf, mer rouge, red sea",
    "Afrique": "afrique, africain*, africa*, sahel*, maghreb, corne de l'afrique, horn of africa",
    "Asie-Pacifique": "asie, asiatique*, asia*, indo-pacifique, indo-pacific, ocean pacifique, pacific, mer de chine, south china sea, asie centrale, central asia",
    "Amériques": "amerique latine, latin america*, amerique du sud, south america*, caraibes, caribbean, amerique centrale, central america*",
    "Monde": "=G7, =G20, =BRICS, brics",
}

THEMES = ["Diplomatie", "Défense", "Conflits"]

THEME_WORDS = {
    "Diplomatie": {
        "fr": "diplomat*, ambassad*, sommet, sommets, negociation*, negocier, negocie, pourparlers, accord, accords, traite de paix, traite international, traites internationaux, sanction*, chef de la diplomatie, affaires etrangeres, secretaire d'etat, mediation*, mediateur*, emissaire*, envoye special, consul, consuls, consulat*, visite officielle, visite d'etat, bilateral*, multilateral*, relations internationales, geopoliti*, droits de douane, alliance*, onu, nations unies, conseil de securite, union europeenne, =UE, =G7, =G20, brics, otan, entretien telephonique, rencontre avec, partenariat strategique, reconnaissance de l'etat",
        "en": "diplomat*, embass*, ambassador*, summit*, negotiat*, talks, peace deal, peace plan, peace process, agreement*, accord, accords, treaty, treaties, sanction*, foreign minister*, foreign ministry, foreign policy, secretary of state, state department, mediat*, envoy*, consul, consulate*, state visit, bilateral*, multilateral*, geopoliti*, tariff*, alliance*, united nations, =UN, security council, european union, =EU, =G7, =G20, brics, nato, phone call, strategic partnership, recognition of",
    },
    "Défense": {
        "fr": "armee, armees, militaire*, defense, ministre des armees, otan, missile*, drone*, fregate*, sous-marin*, porte-avions, avion de combat, avions de combat, avions de chasse, rafale, f-35, f-16, munition*, armement*, arme, armes, arme nucleaire, dissuasion, pentagone, etat-major, marine nationale, armee de l'air, forces speciales, soldat*, troupes, exercice militaire, exercices militaires, navire de guerre, navires de guerre, industrie de defense, budget de la defense, conscription, service militaire, mobilisation, hypersonique*, renseignement*, espion*, espionnage, cyberdefense, dgse, =CIA, mossad, tsahal, bundeswehr, nucleaire militaire, char, chars, blinde*, artillerie, obus, base militaire, base navale, legion etrangere, opex, sentinelle, barkhane, gendarmerie maritime",
        "en": "army, armies, armed forces, military, militar*, defense, defence, pentagon, nato, missile*, drone*, frigate*, submarine*, aircraft carrier*, warship*, fighter jet*, fighter aircraft, combat aircraft, f-35, f-16, rafale, munition*, ammunition, weapon*, arms, nuclear deterrent, deterrence, navy, naval, air force, special forces, soldier*, troop*, military exercise*, drills, defense industry, defence industry, defense budget, defence budget, conscription, mobilization, mobilisation, hypersonic*, intelligence agenc*, spy, spies, espionage, cyber defense, =CIA, mossad, =IDF, bundeswehr, battle tank*, artillery, shells, air defense, air defence, procurement, marines, pentagon, hegseth",
    },
    "Conflits": {
        "fr": "guerre*, frappe*, bombard*, bombe*, attaque*, offensive*, combat, combats, combattant*, affrontement*, rebelle*, insurge*, djihad*, jihad*, terroris*, attentat*, otage*, cessez-le-feu, treve, invasion, envahi*, coup d'etat, putsch*, putschiste*, junte, milice*, genocide, massacre*, bataille, tue, tues, tuee, tuees, tuer, morts civils, victimes civiles, conflit*, violences, crise humanitaire, humanitaire, refugies, deplaces, annexion, occupation militaire, front ukrainien, ligne de front, insurrection, enlevement*, embuscade*, explosion*",
        "en": "war, wars, warfare, wartime, strike*, airstrike*, air strike*, bomb*, attack*, offensive*, combat, fighting, fighters, clash*, rebel*, insurgen*, jihad*, terror*, hostage*, ceasefire, cease-fire, truce, invasion, invad*, coup, putsch, junta, militia*, genocide, massacre*, battle*, shelling, killed, killing*, civilian casualties, conflict*, violence, humanitarian, refugee*, displaced, annex*, occupation, frontline, front line, insurgency, abduct*, kidnap*, ambush*, explosion*, gunmen, armed group*",
    },
}


def norm(s: str) -> str:
    """Retire les accents ; garde la casse."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.replace("’", "'").replace("‘", "'").replace("‑", "-").replace("–", "-")


def _compile(mapping):
    """mapping: {label: "kw1, kw2"} -> (regex insensible, regex sensible, table)"""
    ci, cs = [], []
    for label, words in mapping.items():
        for w in words.split(","):
            w = w.strip()
            if not w:
                continue
            sensitive = w.startswith("=")
            if sensitive:
                w = w[1:]
            else:
                w = norm(w).lower()
            prefix = w.endswith("*")
            w = w.rstrip("*")
            (cs if sensitive else ci).append((w, prefix, label))

    def build(entries, flags):
        if not entries:
            return None, []
        entries = sorted(entries, key=lambda e: -len(e[0]))
        parts = []
        for i, (w, prefix, _) in enumerate(entries):
            body = re.escape(w).replace(r"\ ", r"\s+")
            tail = r"[\w-]*" if prefix else r"(?![\w])"
            # pas précédé d'une lettre ni d'un trait d'union ("latino-americain" != "americain")
            parts.append(rf"(?P<k{i}>(?<![\w-]){body}{tail})")
        rx = re.compile("|".join(parts), flags)
        return rx, [e[2] for e in entries]

    return build(ci, re.IGNORECASE), build(cs, 0)


def _find(compiled, text):
    found = []
    t = norm(text)
    for (rx, labels), src in ((compiled[0], t.lower()), (compiled[1], t)):
        if rx is None:
            continue
        for m in rx.finditer(src):
            found.append(labels[int(m.lastgroup[1:])])
    return found


_COUNTRY_RX = _compile({k: v[1] for k, v in COUNTRIES.items()})
_REGION_RX = _compile(REGION_WORDS)
_THEME_RX = {lang: _compile({t: THEME_WORDS[t][lang] for t in THEMES}) for lang in ("fr", "en")}


def detect_places(text: str):
    """Retourne (pays triés par fréquence, régions)."""
    hits = _find(_COUNTRY_RX, text)
    counts = {}
    for c in hits:
        counts[c] = counts.get(c, 0) + 1
    counts.pop("_", None)
    countries = sorted(counts, key=lambda c: -counts[c])
    regions = []
    for c in countries:
        r = COUNTRIES[c][0]
        if r not in regions:
            regions.append(r)
    for r in _find(_REGION_RX, text):
        if r not in regions:
            regions.append(r)
    return countries, regions


def detect_themes(text: str, lang: str):
    hits = _find(_THEME_RX.get(lang, _THEME_RX["en"]), text)
    return [t for t in THEMES if t in hits]
