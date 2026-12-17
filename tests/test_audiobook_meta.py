"""Download-time metadata rules (DASH-837), checked with real examples from the 16 December 2026 audiobook library."""
import unittest

from starboard import audiobook_meta as m


class AudiobookMeta(unittest.TestCase):
    def test_clean_title_codes_and_noise(self):
        self.assertEqual(m.clean_title("Deluge [B0CYNPNVDC]"), "Deluge")
        self.assertEqual(m.clean_title("2018 - Blueshift"), "Blueshift")
        self.assertEqual(m.clean_title("Nemesis (Unabridged)"), "Nemesis")
        self.assertEqual(m.clean_title("Sphere - Michael Crichton - 1987", "Michael Crichton"), "Sphere")
        self.assertEqual(m.clean_title("Lockwood & Co: The Hollow Boy", series="Lockwood & Co", strip_series_prefix=True), "The Hollow Boy")
        self.assertEqual(m.clean_title("Lockwood & Co: The Hollow Boy", series="Lockwood & Co"), "Lockwood & Co: The Hollow Boy")

    def test_clean_subtitle(self):
        self.assertEqual(m.clean_subtitle("Rivers of London, Book 9", "Rivers of London"), "")
        self.assertEqual(m.clean_subtitle("Book 7 in the #1 bestselling Rivers of London series"), "")
        self.assertEqual(m.clean_subtitle("(Discworld Novel 31)"), "")
        self.assertEqual(m.clean_subtitle("A Space Odyssey"), "A Space Odyssey")

    def test_authors(self):
        self.assertEqual(m.split_author("Larry Niven, Jerry Pournelle"), ["Larry Niven", "Jerry Pournelle"])
        self.assertEqual(m.split_author("Top 100 Sci-Fi Books"), [])
        self.assertEqual(m.canonical_author("Arthur C Clark"), "Arthur C. Clarke")
        self.assertEqual(m.canonical_author("Ken Macleod"), "Ken MacLeod")
        self.assertEqual(m.canonical_author("Ken Macleod", ["Ken MacLeod"]), "Ken MacLeod")

    def test_series_and_number(self):
        self.assertEqual(m.series_and_number(["Rivers of London #9"], "Ben Aaronovitch"), ("Rivers of London", "9"))
        self.assertEqual(m.series_and_number(["Compactos", "Best seller"], "Agatha Christie"), ("", ""))
        self.assertEqual(m.series_and_number(["Fontana books -- 434", "Miss Marple"], "Agatha Christie")[0], "Miss Marple")
        self.assertEqual(m.series_and_number([], "Scott Medbury", title="Cold Comfort (America Falls 3)"), ("", "3"))
        self.assertEqual(m.series_and_number([], "x", subtitle="Space Team, Book 4")[1], "4")

    def test_language(self):
        self.assertEqual(m.detect_language("Deluge", "Richard Doyle", "en"), "English")
        self.assertEqual(m.detect_language("The Odyssey", "Homer"), "English")
        self.assertEqual(m.detect_language("Das Schloss", "Franz Kafka", ""), "")
        self.assertEqual(m.detect_language("Le Petit Prince", "Antoine de Saint-Exupery"), "")
        for title, author in (("A Wrinkle in Time", "Madeleine L'Engle"), ("Badge of Infamy", "Lester del Rey"), ("Dial D for Deadman", "Barry J. Hutchison")):
            self.assertEqual(m.detect_language(title, author), "English")
        self.assertEqual(m.detect_language("Bok", "X", "swedish"), "Swedish")

    def test_target_folder(self):
        self.assertEqual(m.target_folder("Ben Aaronovitch", "Rivers of London", "9", "Amongst Our Weapons"), "Ben Aaronovitch/Rivers of London/09 - Amongst Our Weapons")
        self.assertEqual(m.target_folder("Larry Niven, Jerry Pournelle", title="Footfall"), "Larry Niven/Footfall")
        self.assertEqual(m.target_folder("Arthur C Clark", "Space Odyssey", "1", "2001: A Space Odyssey"), "Arthur C. Clarke/Space Odyssey/01 - 2001 A Space Odyssey")
        self.assertTrue(m.target_folder("Peter F. Hamilton", "Commonwealth Saga", "0.5", "Misspent Youth").endswith("/00.5 - Misspent Youth"))


if __name__ == "__main__":
    unittest.main()
