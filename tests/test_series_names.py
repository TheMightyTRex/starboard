"""One real series for each book (DASH-838), checked with labels from the owner's real library (16 December 2026)."""
import unittest

from starboard import series_names as sn

HITCH = ["Compactos", "Compactos 50", "Compactos Anagrama", "Contraseñas", "Da shi ming zuo fang -- 93", "Penguin Galaxy",
         "SF Masterworks", "Hitchhikers Guide", "H2G2, III", "Autostopem przez galatykę", "O Mochileiro das Galáxias"]
CHRISTIE = ["Fontana books -- 434", "Le livre de poche -- 5957", "Scherz Krimi 665", "G.K. Hall large print book series",
            "Ulverscroft large print series", "Miss Marple", "Miss Marple collection", "Agatha Christie collection",
            "Kelisidi tan an -- 33", "[Red badge detective]", "Agatha Christie -- 2", "Agatha Christie Audio CD ( CD"]
MARKETING = ["Best seller -- 342/22", "Bestseller -- 342/21", "Oscar Bestsellers", "The best of Roald Dahl",
             "G.K. Hall large print perennial bestseller collection", "New York Times bestseller", "Hugo Award Winner",
             "award:hugo_award=1973", "Carnegie medalist"]


class Series(unittest.TestCase):
    def test_hitchhikers_is_one_name_not_a_publisher(self):
        self.assertEqual(sn.canonical(HITCH, "Douglas Adams"), "The Hitchhiker's Guide to the Galaxy")
        for label in HITCH[:7]:
            if label not in ("Hitchhikers Guide", "H2G2, III"):
                self.assertTrue(sn.junk(label, "Douglas Adams"), label)

    def test_christie_keeps_miss_marple_and_drops_imprints(self):
        self.assertEqual(sn.canonical(CHRISTIE, "Agatha Christie"), "Miss Marple")
        self.assertEqual(sn.canonical(["Hercule Poirot: Book Thirty-Eight", "Fontana -- 3950"], "Agatha Christie"), "Hercule Poirot")
        for label in CHRISTIE:
            if "Marple" not in label:
                self.assertTrue(sn.junk(label, "Agatha Christie"), label)

    def test_marketing_awards_and_lists_are_not_series(self):
        for label in MARKETING:
            self.assertTrue(sn.junk(label, "Roald Dahl"), label)
        self.assertEqual(sn.canonical(["Best seller -- 342/22", "Bestseller -- 342/21"], "Terry Pratchett"), "")
        self.assertEqual(sn.tidy_genres(["Fiction", "New York Times bestseller", "Hugo Award Winner", "award:hugo_award=novel"]),
                         ["Fiction"])

    def test_translations_fold_onto_one_english_name(self):
        for label in ("Scheibenwelt", "Świat Dysku / Terry Pratchett -- t. 10", "Les annales du Disque-Monde", "Mundodisco",
                      "The Discworld series", "DISCWORLD -- 1", "Ploskiǐ mir", "Schijfwereld-romanserie -- dl. 8"):
            self.assertEqual(sn.canonical([label], "Terry Pratchett"), "Discworld", label)

    def test_volume_numbers_are_removed_and_real_series_stay(self):
        self.assertEqual(sn.canonical(["Rivers of London -- 03"], "Ben Aaronovitch"), "Rivers of London")
        self.assertEqual(sn.canonical(["Void trilogy -- pt. 2"], "Peter F. Hamilton"), "The Void Trilogy")
        self.assertEqual(sn.canonical(["Magic 2.0"], "Scott Meyer"), "Magic 2.0")
        self.assertEqual(sn.canonical(["The Gam3", "Science fiction"], "Michael Chatfield"), "The Gam3")
        self.assertEqual(sn.canonical(["Dungeon Crawler Carl"], "Matt Dinniman"), "Dungeon Crawler Carl")

    def test_other_scripts_and_brackets_are_dropped(self):
        for label in ("Дневниците на един бот убиец 2", "ロアルド・ダールコレクション 2", "ادیسهٔ زمان ۲", "(Gollancz SF)", "[Doubleday science fiction]"):
            self.assertTrue(sn.junk(label, "X"), label)

    def test_a_book_in_another_language_keeps_only_english_looking_series(self):
        self.assertEqual(sn.canonical(["Diários de um Robô-Assassino", "The Murderbot Diaries"], "Martha Wells", english=False),
                         "The Murderbot Diaries")
        self.assertEqual(sn.canonical(["Journal d'un Assassynth"], "Martha Wells", english=False), "")

    def test_tidy_gives_each_book_one_name_and_cleans_genres(self):
        items = [{"au": "Agatha Christie", "g": CHRISTIE, "la": "en", "ge": ["Crime", "New York Times bestseller"]},
                 {"au": "Agatha Christie", "g": ["Agatha Christie collection"], "ge": ["Hugo Award Winner"]},
                 {"au": "Douglas Adams", "g": HITCH, "la": "pl"}]
        out = sn.tidy(items)
        self.assertEqual(out[0]["g"], ["Miss Marple"])
        self.assertEqual(out[0]["ge"], ["Crime"])
        self.assertEqual(out[1]["g"], [])
        self.assertNotIn("ge", out[1])
        self.assertEqual(out[2]["g"], ["The Hitchhiker's Guide to the Galaxy"])


if __name__ == "__main__":
    unittest.main()

    def test_asimov_foundation_labels_are_one_series(self):
        for label in ("The Foundation Series", "Foundation, Part II", "Fundação", "Foundation"):
            self.assertEqual(sn.canonical([label], "Isaac Asimov"), "Foundation", label)
        self.assertEqual(sn.canonical(["Galactic Empire"], "Isaac Asimov"), "Galactic Empire")

    def test_publisher_imprint_is_never_a_series(self):
        self.assertEqual(sn.canonical(["A Fawcett Crest book"], "Joe Haldeman"), "")
        self.assertEqual(sn.canonical(["The Forever War #1", "A Fawcett Crest book"], "Joe Haldeman"), "The Forever War")
        self.assertEqual(sn.canonical(["Forever War, Part 2"], "Joe Haldeman"), "The Forever War")

    def test_space_odyssey_is_kept(self):
        self.assertFalse(sn.junk("Space Odyssey #1", "Arthur C. Clarke"))
        self.assertEqual(sn.canonical(["Space Odyssey #1"], "Arthur C. Clarke"), "Space Odyssey")
