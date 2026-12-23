"""Liste des flux RSS.

Chaque flux : nom affiché, URL, langue ("fr"/"en"),
région implicite (ou None) et thème implicite (ou None).
Les régions valides : Europe, Moyen-Orient, Afrique, Asie-Pacifique, Amériques, Monde.
Les thèmes valides : Diplomatie, Défense, Conflits.
"""

FEEDS = [
    # --- Français ---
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
    ("Le Figaro", "https://www.lefigaro.fr/rss/figaro_international.xml", "fr", None, None),
    ("Courrier international", "https://www.courrierinternational.com/feed/all/rss.xml", "fr", None, None),
    ("Le Grand Continent", "https://legrandcontinent.eu/fr/feed/", "fr", None, None),
    ("ONU Info", "https://news.un.org/feed/subscribe/fr/news/all/rss.xml", "fr", None, "Diplomatie"),
    ("Opex360", "https://www.opex360.com/feed/", "fr", None, "Défense"),
    # --- Anglais ---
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
    ("Foreign Policy", "https://foreignpolicy.com/feed/", "en", None, "Diplomatie"),
    ("The Diplomat", "https://thediplomat.com/feed/", "en", "Asie-Pacifique", None),
    ("Defense News", "https://www.defensenews.com/arc/outboundfeeds/rss/?outputType=xml", "en", None, "Défense"),
    ("Breaking Defense", "https://breakingdefense.com/feed/", "en", None, "Défense"),
    ("War on the Rocks", "https://warontherocks.com/feed/", "en", None, "Défense"),
]
