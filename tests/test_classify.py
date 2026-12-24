"""Tests de non-régression du classement par mots-clés (classify.py).

Chaque cas reprend une règle écrite dans classify.py ou dans le README. Après une modification
des listes de mots-clés ou des leurres, lancer : python -m unittest
"""
import unittest

from classify import detect_places, detect_themes, is_offtopic


def countries(title, summary=""):
    return detect_places(title, summary)[0]


def themes(title, summary="", lang="fr"):
    return detect_themes(title, summary, lang)[0]


class Pays(unittest.TestCase):
    def test_leurre_nom_propre(self):
        # « Jordan Bardella » n'est pas la Jordanie
        self.assertEqual(countries("Jordan Bardella en meeting à Lyon"), ["France"])

    def test_leurre_media(self):
        # « France 24 » n'est pas la France
        self.assertEqual(countries("Selon France 24, la Jordanie ferme sa frontière"), ["Jordanie"])

    def test_mot_cle_le_plus_long_d_abord(self):
        # « Corée du Nord » l'emporte sur « Corée »
        self.assertEqual(countries("Corée du Nord : nouveau tir"), ["Corée du Nord"])

    def test_pas_de_correspondance_apres_trait_d_union(self):
        # « latino-américain » ne désigne pas les États-Unis
        self.assertEqual(countries("Un débat latino-américain sur la dette"), [])

    def test_vienne_subjonctif(self):
        self.assertEqual(countries("Il faut qu'il vienne"), [])
        self.assertEqual(countries("Sommet à Vienne"), ["Autriche"])

    def test_sigle_sensible_a_la_casse(self):
        self.assertEqual(countries("Les US menacent"), ["États-Unis"])
        self.assertEqual(countries("Tell us more"), [])

    def test_congo_seul_rd_congo(self):
        self.assertEqual(countries("Violences au Congo"), ["RD Congo"])

    def test_pays_principal_et_secondaire(self):
        # cité dans le titre -> principal ; cité une fois dans le chapô -> secondaire
        main, minor, _ = detect_places("Le Japon et la Chine", "Le Japon a dit. L'Inde observe.")
        self.assertEqual(main, ["Japon", "Chine"])
        self.assertEqual(minor, ["Inde"])

    def test_principal_par_le_chapo(self):
        # absent du titre : principal s'il est cité deux fois dans le chapô
        main, minor, _ = detect_places("Accord signé", "Le Brésil a signé, le Brésil s'engage, le Chili approuve.")
        self.assertEqual(main, ["Brésil"])
        self.assertEqual(minor, ["Chili"])

    def test_region_sans_pays(self):
        self.assertEqual(detect_places("Tensions au Sahel", ""), ([], [], ["Afrique"]))


class Themes(unittest.TestCase):
    def test_leurre_guerre_commerciale(self):
        # « trade war » / « guerre commerciale » n'est pas une guerre
        self.assertEqual(themes("US-China trade war escalates", lang="en"), ["Économie"])
        self.assertEqual(themes("Guerre commerciale entre Pékin et Washington"), ["Économie"])

    def test_leurre_medical(self):
        self.assertEqual(themes("Heart attack kills senator", lang="en"), [])

    def test_mot_faible_seul_insuffisant(self):
        # « ~frappe » : même dans le titre (1 x 1,5), il ne suffit pas seul
        self.assertEqual(themes("Nouvelle frappe sur la ville"), [])

    def test_mot_fort_dans_le_titre(self):
        self.assertEqual(themes("Cessez-le-feu à Gaza"), ["Conflits"])

    def test_leurre_avocat_de_la_defense(self):
        self.assertEqual(themes("L'avocat de la défense plaide"), [])

    def test_politique(self):
        self.assertEqual(themes("Élection présidentielle au Chili"), ["Politique"])

    def test_catastrophes_naturelles(self):
        self.assertEqual(themes("Pérou : au moins 31 morts dans une nouvelle coulée de boue dans les Andes"), ["Humanitaire"])
        self.assertEqual(themes("Dozens killed in second deadly mudslide in Peru in a week", lang="en"), ["Humanitaire"])

    def test_leurre_landslide_electoral(self):
        self.assertNotIn("Humanitaire", themes("Ruling party wins by a landslide victory", lang="en"))


class HorsSujet(unittest.TestCase):
    def test_sport(self):
        t = "Ligue des champions : le PSG s'impose"
        _, geo = detect_themes(t, "", "fr")
        self.assertTrue(is_offtopic(t, "", "fr", geo))

    def off(self, title, lang="fr", summary=""):
        _, geo = detect_themes(title, summary, lang)
        return is_offtopic(title, summary, lang, geo)

    def test_noel_festif(self):
        self.assertTrue(self.off("Le père Noël part pour sa tournée mondiale de distribution de cadeaux !"))
        self.assertTrue(self.off("Low consumption dampens the holiday spirit at German Christmas markets", "en"))

    def test_noel_seul_ne_suffit_pas(self):
        # « Noël » / « Christmas » seuls ne rendent pas un article hors sujet
        self.assertFalse(self.off("Le plus vieil arbre de Noël à Bethléem"))
        self.assertFalse(self.off("A very frightening Christmas in Israel and Palestine", "en"))
        self.assertFalse(self.off("Hezbollah suspends Lebanon protests for Christmas amid sectarian tensions", "en"))

    def test_geopolitique_l_emporte(self):
        # un sujet sportif avec un score géopolitique plus fort n'est pas hors sujet
        t = "Coupe du monde : la guerre en Ukraine plane sur le match"
        _, geo = detect_themes(t, "", "fr")
        self.assertFalse(is_offtopic(t, "", "fr", geo))


if __name__ == "__main__":
    unittest.main()
