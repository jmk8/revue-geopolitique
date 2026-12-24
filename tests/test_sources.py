"""Cohérence de sources.py : une erreur ici ferait disparaître des articles sans message."""
import unittest

from classify import COUNTRIES, REGIONS, THEMES
from sources import FEEDS, POLITICS_FEEDS, SOURCES


class Sources(unittest.TestCase):
    def test_chaque_source_est_decrite(self):
        for feed in FEEDS + POLITICS_FEEDS:
            self.assertIn(feed[0], SOURCES, feed)

    def test_regions_et_themes_valides(self):
        for name, url, lang, region, theme in FEEDS:
            self.assertIn(region, REGIONS + [None], url)
            self.assertIn(theme, THEMES + [None], url)

    def test_politique_interieure(self):
        for name, url, lang, theme, country in POLITICS_FEEDS:
            self.assertIn(country, COUNTRIES, url)
            self.assertIn(theme, THEMES + [None], url)
            self.assertIn(lang, ("fr", "en"), url)

    def test_pas_de_doublon_d_adresse(self):
        urls = [f[1] for f in FEEDS + POLITICS_FEEDS]
        self.assertEqual(len(urls), len(set(urls)))


if __name__ == "__main__":
    unittest.main()
