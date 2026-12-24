"""Tests du regroupement des articles par événement (cluster.py), sur des titres réels."""
import unittest

from classify import detect_places
from cluster import assign


def article(i, title, source, lang, hours=0):
    return {"id": f"a{i}", "title": title, "summary": "", "source": source, "lang": lang,
            "published": 1_800_000_000 + hours * 3600, "countries": detect_places(title)[0]}


def corpus(*articles):
    """Ajoute des articles sans rapport : la rareté des mots (IDF) ressemble alors à celle d'un vrai passage."""
    filler = [article(100 + k, f"Rubrique{k} divers{k} chronique{k}", "Autre", "fr", k) for k in range(30)]
    return assign(list(articles) + filler)


class Regroupement(unittest.TestCase):
    def test_francais_et_anglais(self):
        # rapprochés grâce au lexique commun (enlevés / kidnapping) et aux pays cités
        items = corpus(
            article(1, "Six otages chinois enlevés au Mali ont été remis aux autorités algériennes", "Le Monde", "fr"),
            article(2, "Algeria says 6 Chinese nationals freed after kidnapping in Mali", "Reuters", "en", 3),
            article(3, "L’Ukraine a repris 100 km² sur le front est, dit un haut responsable militaire", "RFI", "fr", 1),
        )
        self.assertEqual(items[0]["cluster"], items[1]["cluster"])
        self.assertEqual(items[0]["cluster_sources"], 2)
        self.assertNotEqual(items[0]["cluster"], items[2]["cluster"])

    def test_trop_eloignes_dans_le_temps(self):
        # au-delà de MAX_GAP_HOURS, deux titres identiques restent séparés
        items = corpus(
            article(1, "Explosion au port de Beyrouth : arrestations de hauts responsables", "RFI", "fr"),
            article(2, "Explosion au port de Beyrouth : arrestations de hauts responsables", "Le Monde", "fr", 72),
        )
        self.assertNotEqual(items[0]["cluster"], items[1]["cluster"])

    def test_meme_evenement_meme_langue(self):
        items = corpus(
            article(1, "Explosion au port de Beyrouth : arrestations de hauts responsables", "RFI", "fr"),
            article(2, "Port de Beyrouth : arrestations de hauts responsables après l'explosion", "Le Monde", "fr", 5),
        )
        self.assertEqual(items[0]["cluster"], items[1]["cluster"])


if __name__ == "__main__":
    unittest.main()
