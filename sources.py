"""Liste des flux RSS.

Chaque flux : nom affiché, URL, langue ("fr"/"en"),
région implicite (ou None) et thème implicite (ou None).
Les régions valides : Europe, Moyen-Orient, Afrique, Asie-Pacifique, Amériques, Monde.
Les thèmes valides : ceux de classify.THEMES (Diplomatie, Défense, Conflits, Nucléaire, Économie...).

Chaque nom de source doit avoir une entrée dans SOURCES (type et accès).
Tester une nouvelle adresse avant de l'ajouter : tools\test_feeds.py <url> (dates, chapôs,
articles récents). Un flux qui ne renvoie rien apparaît comme « muet » dans la page
(survol du bandeau d'état).

Les flux de politique intérieure sont dans POLITICS_FEEDS, plus bas.
"""

FEEDS = [
    # --- Français : généralistes ---
    ("Le Monde", "https://www.lemonde.fr/international/rss_full.xml", "fr", None, None),
    ("Le Monde", "https://www.lemonde.fr/afrique/rss_full.xml", "fr", "Afrique", None),
    ("Le Monde", "https://www.lemonde.fr/europe/rss_full.xml", "fr", "Europe", None),
    ("Le Monde", "https://www.lemonde.fr/ameriques/rss_full.xml", "fr", "Amériques", None),
    ("Le Monde", "https://www.lemonde.fr/asie-pacifique/rss_full.xml", "fr", "Asie-Pacifique", None),
    ("Le Monde", "https://www.lemonde.fr/proche-orient/rss_full.xml", "fr", "Moyen-Orient", None),
    ("France 24", "https://www.france24.com/fr/rss", "fr", None, None),
    ("France 24", "https://www.france24.com/fr/afrique/rss", "fr", "Afrique", None),
    ("France 24", "https://www.france24.com/fr/europe/rss", "fr", "Europe", None),
    ("France 24", "https://www.france24.com/fr/asie-pacifique/rss", "fr", "Asie-Pacifique", None),
    ("France 24", "https://www.france24.com/fr/moyen-orient/rss", "fr", "Moyen-Orient", None),
    ("RFI", "https://www.rfi.fr/fr/rss", "fr", None, None),
    ("RFI", "https://www.rfi.fr/fr/afrique/rss", "fr", "Afrique", None),
    ("RFI", "https://www.rfi.fr/fr/am%C3%A9riques/rss", "fr", "Amériques", None),
    ("RFI", "https://www.rfi.fr/fr/asie-pacifique/rss", "fr", "Asie-Pacifique", None),
    ("RFI", "https://www.rfi.fr/fr/moyen-orient/rss", "fr", "Moyen-Orient", None),
    ("RFI", "https://www.rfi.fr/fr/europe/rss", "fr", "Europe", None),
    ("Le Figaro", "https://www.lefigaro.fr/rss/figaro_international.xml", "fr", None, None),
    ("Courrier international", "https://www.courrierinternational.com/feed/all/rss.xml", "fr", None, None),
    ("TV5 Monde", "https://information.tv5monde.com/rsstaxo/354", "fr", None, None),
    ("Radio-Canada", "https://ici.radio-canada.ca/info/rss/info/international/en-continu", "fr", None, None),
    # --- Français : régionaux ---
    ("Jeune Afrique", "https://www.jeuneafrique.com/feed/", "fr", "Afrique", None),
    ("Africanews", "https://fr.africanews.com/feed/rss", "fr", "Afrique", None),
    ("Rapporteur (ex-Euractiv)", "https://www.rapporteur.com/fr/feed/", "fr", "Europe", None),
    # --- Français : analyse, officiel, défense ---
    ("Le Grand Continent", "https://legrandcontinent.eu/fr/feed/", "fr", None, None),
    ("IRIS", "https://www.iris-france.org/feed/", "fr", None, None),
    ("ONU Info", "https://news.un.org/feed/subscribe/fr/news/all/rss.xml", "fr", None, "Diplomatie"),
    ("Opex360", "https://www.opex360.com/feed/", "fr", None, "Défense"),
    # --- Anglais : généralistes ---
    ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml", "en", None, None),
    ("BBC", "https://feeds.bbci.co.uk/news/world/africa/rss.xml", "en", "Afrique", None),
    ("BBC", "https://feeds.bbci.co.uk/news/world/asia/rss.xml", "en", "Asie-Pacifique", None),
    ("BBC", "https://feeds.bbci.co.uk/news/world/europe/rss.xml", "en", "Europe", None),
    ("BBC", "https://feeds.bbci.co.uk/news/world/latin_america/rss.xml", "en", "Amériques", None),
    ("BBC", "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml", "en", "Moyen-Orient", None),
    ("BBC", "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml", "en", "Amériques", None),
    ("The Guardian", "https://www.theguardian.com/world/rss", "en", None, None),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", "en", None, None),
    ("DW", "https://rss.dw.com/rdf/rss-en-world", "en", None, None),
    ("El País", "https://feeds.elpais.com/mrss-s/pages/ep/site/english.elpais.com/portada", "en", None, None),
    ("The Hindu", "https://www.thehindu.com/news/international/feeder/default.rss", "en", None, None),
    # --- Anglais : régionaux ---
    ("Haaretz", "https://www.haaretz.com/srv/haaretz-latest-headlines", "en", "Moyen-Orient", None),
    ("Al-Monitor", "https://www.al-monitor.com/rss", "en", "Moyen-Orient", None),
    ("The Africa Report", "https://www.theafricareport.com/feed/", "en", "Afrique", None),
    ("SCMP", "https://www.scmp.com/rss/4/feed/", "en", "Asie-Pacifique", None),
    ("Asia Times", "https://asiatimes.com/feed/", "en", "Asie-Pacifique", None),
    ("The Diplomat", "https://thediplomat.com/feed/", "en", "Asie-Pacifique", None),
    ("Kyiv Independent", "https://kyivindependent.com/news-archive/rss/", "en", "Europe", None),
    ("Meduza", "https://meduza.io/rss/en/all", "en", "Europe", None),
    ("MercoPress", "https://en.mercopress.com/rss", "en", "Amériques", None),
    ("Buenos Aires Times", "https://www.batimes.com.ar/feed", "en", "Amériques", None),
    # --- Anglais : analyse, officiel, défense ---
    ("Foreign Policy", "https://foreignpolicy.com/feed/", "en", None, "Diplomatie"),
    ("Crisis Group", "https://www.crisisgroup.org/rss.xml", "en", None, "Conflits"),
    ("ECFR", "https://ecfr.eu/feed/", "en", None, None),
    ("Atlantic Council", "https://www.atlanticcouncil.org/feed/", "en", None, None),
    ("ONU (réunions et communiqués)", "https://press.un.org/en/rss.xml", "en", None, "Diplomatie"),
    ("Defense News", "https://www.defensenews.com/arc/outboundfeeds/rss/?outputType=xml", "en", None, "Défense"),
    ("Breaking Defense", "https://breakingdefense.com/feed/", "en", None, "Défense"),
    ("War on the Rocks", "https://warontherocks.com/feed/", "en", None, "Défense"),
    ("Naval News", "https://www.navalnews.com/feed/", "en", None, "Défense"),
]

# Politique intérieure (vue « Politique » de la page) : nom, URL, langue, thème implicite (ou None), pays.
# Un article de politique intérieure nomme rarement son pays : il est rattaché au pays du flux.
# Ces articles n'entrent pas dans la revue géopolitique (vues Liste et Carte).
# Flux généralistes (Mediapart, Public Sénat) : pas de thème implicite, tous leurs articles sont gardés.
# Le pays doit être un nom de classify.COUNTRIES.
POLITICS_FEEDS = [
    ("Le Monde", "https://www.lemonde.fr/politique/rss_full.xml", "fr", "Politique", "France"),
    ("Libération", "https://www.liberation.fr/arc/outboundfeeds/rss-all/category/politique/?outputType=xml", "fr", "Politique", "France"),
    ("Le Figaro", "https://www.lefigaro.fr/rss/figaro_politique.xml", "fr", "Politique", "France"),
    ("franceinfo", "https://www.francetvinfo.fr/politique.rss", "fr", "Politique", "France"),
    ("Mediapart", "https://www.mediapart.fr/articles/feed", "fr", None, "France"),
    ("Public Sénat", "https://www.publicsenat.fr/feed", "fr", None, "France"),
]

# Type de source : "info" (actualité), "analyse" (revues, think tanks), "officiel", "défense" (presse spécialisée).
# payant : True si une partie des articles est réservée aux abonnés (à vérifier à l'usage).
SOURCES = {
    "Le Monde": {"type": "info", "payant": True},
    "France 24": {"type": "info", "payant": False},
    "RFI": {"type": "info", "payant": False},
    "Le Figaro": {"type": "info", "payant": True},
    "Courrier international": {"type": "info", "payant": True},
    "TV5 Monde": {"type": "info", "payant": False},
    "Radio-Canada": {"type": "info", "payant": False},
    "Jeune Afrique": {"type": "info", "payant": True},
    "Africanews": {"type": "info", "payant": False},
    "Rapporteur (ex-Euractiv)": {"type": "info", "payant": False},
    "Le Grand Continent": {"type": "analyse", "payant": False},
    "IRIS": {"type": "analyse", "payant": False},
    "ONU Info": {"type": "officiel", "payant": False},
    "Opex360": {"type": "défense", "payant": False},
    "BBC": {"type": "info", "payant": False},
    "The Guardian": {"type": "info", "payant": False},
    "Al Jazeera": {"type": "info", "payant": False},
    "DW": {"type": "info", "payant": False},
    "El País": {"type": "info", "payant": False},
    "The Hindu": {"type": "info", "payant": False},
    "Haaretz": {"type": "info", "payant": True},
    "Al-Monitor": {"type": "info", "payant": False},
    "The Africa Report": {"type": "info", "payant": False},
    "SCMP": {"type": "info", "payant": True},
    "Asia Times": {"type": "info", "payant": False},
    "The Diplomat": {"type": "analyse", "payant": False},
    "Kyiv Independent": {"type": "info", "payant": False},
    "Meduza": {"type": "info", "payant": False},
    "MercoPress": {"type": "info", "payant": False},
    "Buenos Aires Times": {"type": "info", "payant": False},
    "Foreign Policy": {"type": "analyse", "payant": True},
    "Crisis Group": {"type": "analyse", "payant": False},
    "ECFR": {"type": "analyse", "payant": False},
    "Atlantic Council": {"type": "analyse", "payant": False},
    "ONU (réunions et communiqués)": {"type": "officiel", "payant": False},
    "Defense News": {"type": "défense", "payant": False},
    "Breaking Defense": {"type": "défense", "payant": False},
    "War on the Rocks": {"type": "défense", "payant": False},
    "Naval News": {"type": "défense", "payant": False},
    # politique intérieure
    "Libération": {"type": "info", "payant": True},
    "franceinfo": {"type": "info", "payant": False},
    "Mediapart": {"type": "info", "payant": True},
    "Public Sénat": {"type": "info", "payant": False},
}
