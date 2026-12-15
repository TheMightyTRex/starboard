"""Complete collections and series (12 November 2026): films from Reelix's collections, audiobook series from
Audiobookshelf with Audible's missing books, and Add the rest."""
import unittest
from unittest import mock

from starboard import group_complete as gc, services

COLS = [{"id": 1, "title": "Harbour Films", "quality_profile_id": 4, "root_folder_id": 2, "movies": [
    {"tmdb_id": 10, "title": "Harbour", "year": 2011, "movie_id": 5, "has_file": True},
    {"tmdb_id": 11, "title": "Harbour II", "year": 2014, "movie_id": 6, "has_file": False},
    {"tmdb_id": 12, "title": "Harbour III", "year": 2019, "movie_id": None, "has_file": False}]}]
SERIES = {"rivers": {"name": "Rivers", "books": [{"title": "One", "author": "A", "seq": "1", "key": "one|a"},
                                                 {"title": "Two", "author": "A", "seq": "2", "key": "two|a"}]}}
AUDIBLE = [{"title": "One", "seq": "1", "asin": "B1", "author": "A"}, {"title": "Two", "seq": "2", "asin": "B2", "author": "A"},
           {"title": "Three", "seq": "3", "asin": "B3", "author": "A"}]


@mock.patch.object(services, "cached", side_effect=lambda key, secs, fn: fn())
class Complete(unittest.TestCase):
    @mock.patch.object(services, "_api", return_value=COLS)
    def test_films(self, *_):
        d = gc.detail({}, [], "films", "harbour films")
        self.assertEqual((d["total"], d["have"], d["missing"]), (3, 1, 1))  # Harbour II is wanted, not missing
        with mock.patch("starboard.library.add") as add:
            out = gc.add_missing("/tmp", {}, [], "films", "Harbour Films")
        self.assertEqual(out["added"], ["Harbour III"])
        self.assertEqual(add.call_args[0][2:4], ("films", "tmdb:12"))
        self.assertEqual(add.call_args[0][4]["profile_id"], 4)

    @mock.patch.object(gc, "abs_series", return_value=SERIES)
    @mock.patch.object(gc, "audible_series", return_value=AUDIBLE)
    def test_audiobooks(self, *_):
        d = gc.detail({}, [], "audiobooks", "Rivers")
        self.assertEqual((d["total"], d["have"], d["missing"]), (3, 2, 1))
        self.assertEqual([i["title"] for i in d["items"]], ["One", "Two", "Three"])
        with mock.patch.object(services, "_api", return_value=[{"openlibrary_work_id": "OL9W", "title": "Three"}]), \
                mock.patch("starboard.library.add") as add:
            out = gc.add_missing("/tmp", {}, [], "audiobooks", "Rivers")
        self.assertEqual(out["added"], ["Three"])
        self.assertEqual(add.call_args[0][3], "olw:OL9W")
        self.assertEqual(add.call_args[0][4]["formats"], ["audiobook"])

    @mock.patch.object(gc, "abs_series", return_value=SERIES)
    @mock.patch.object(gc, "audible_series", return_value=AUDIBLE)
    def test_books_added_as_ebooks(self, *_):
        self.assertEqual(gc.detail({}, [], "books", "Rivers")["missing"], 1)
        with mock.patch.object(services, "_api", return_value=[{"openlibrary_work_id": "OL9W", "title": "Three"}]), \
                mock.patch("starboard.library.add") as add:
            gc.add_missing("/tmp", {}, [], "books", "Rivers")
        self.assertEqual(add.call_args[0][4]["formats"], ["ebook"])

    @mock.patch.object(gc, "abs_series", return_value=SERIES)
    def test_tagging(self, *_):
        idx = {"items": [{"t": "Two", "au": "A", "g": []}, {"t": "Other", "au": "B"}]}
        out = gc.tag_audiobooks(idx, [])
        self.assertEqual(out["items"][0]["g"], ["Rivers"])
        self.assertNotIn("g", out["items"][1])

    def test_unknown(self, *_):
        with mock.patch.object(services, "_api", return_value=[]):
            self.assertIsNone(gc.detail({}, [], "films", "Nope"))
            with self.assertRaises(LookupError):
                gc.add_missing("/tmp", {}, [], "films", "Nope")


if __name__ == "__main__":
    unittest.main()


def _many(folder, n, publisher=""):
    return {gc.fold(f"{folder} {k}"): {"name": f"{folder} {k}", "books": [], "f": folder, "p": publisher} for k in range(n)}


class SeriesGroups(unittest.TestCase):
    """Big Finish on the Series page (DASH-824, 826, 827): a folder with enough series is one group."""

    def test_folder_with_enough_series_is_a_group(self):
        series = {**_many("Big Finish", 9), **_many("Terry Pratchett", 3), "loose": {"name": "Loose", "books": [], "f": "", "p": ""}}
        got = gc.series_groups(series)
        self.assertEqual({v for v in got.values()}, {"Big Finish"})
        self.assertEqual(len(got), 9)  # a folder under the threshold and a series in no folder stay plain series

    def test_threshold_name_and_off(self):
        series = {**_many("Big Finish", 9), **_many("Terry Pratchett", 3)}
        self.assertEqual(len(gc.series_groups(series, {"min": 3})), 12)
        self.assertEqual(set(gc.series_groups(series, {"names": {"Big Finish": "BF"}}).values()), {"BF"})
        self.assertEqual(gc.series_groups(series, {"on": False}), {})
        self.assertEqual([f["folder"] for f in gc.group_folders(series, {})], ["Big Finish"])

    def test_later_series_join_by_publisher_then_by_name(self):
        series = {**_many("Big Finish", 8),
                  "tlv": {"name": "Time Lord Victorious", "books": [], "f": "Alan Barnes", "p": "Big Finish Productions"},
                  "named": {"name": "Named", "books": [], "f": "Someone", "p": ""},
                  "other": {"name": "Other", "books": [], "f": "Someone", "p": "SPV"}}
        got = gc.series_groups(series, {"also": {"Big Finish": ["Named"]}})
        self.assertEqual(got["tlv"], "Big Finish")  # the publisher names the group
        self.assertEqual(got["named"], "Big Finish")  # the name list
        self.assertNotIn("other", got)

    def test_majority_folder_from_the_series_answer(self):
        def book(rel, publisher=""):
            return {"relPath": rel, "media": {"metadata": {"title": rel, "authorName": "A", "publisher": publisher}}}
        answer = {"results": [{"name": "Mixed", "books": [book("Big Finish/Range/One", "Big Finish Productions"), book("Big Finish/Range/Two"),
                                                          book("Author/Three")]}], "total": 1}
        with mock.patch.object(gc, "_abs", return_value={"url": "http://x", "api_key": "k"}), \
                mock.patch.object(gc, "_abs_get", side_effect=[{"libraries": [{"id": "l", "mediaType": "book"}]}, answer]), \
                mock.patch.object(services, "cached", side_effect=lambda key, secs, fn: fn()):
            got = gc.abs_series([{"type": "audiobookshelf"}])["mixed"]
        self.assertEqual((got["f"], got["p"]), ("Big Finish", "Big Finish Productions"))

    @mock.patch.object(services, "cached", side_effect=lambda key, secs, fn: fn())
    @mock.patch.object(gc, "audible_known", return_value=[])
    def test_banners_mark_the_group(self, *_):
        series = _many("Big Finish", 8)
        found = [{"name": "Big Finish 1", "count": 1, "have": 1}, {"name": "Elsewhere", "count": 1, "have": 1}]
        with mock.patch.object(gc, "abs_series", return_value=series):
            out = gc.banners("audiobooks", found, {}, [], {"min": 8})
        self.assertEqual(out[0]["grp"], "Big Finish")
        self.assertNotIn("grp", out[1])


class SeriesGroupSettings(unittest.TestCase):
    def test_clean(self):
        from starboard import config
        cur = {"on": True, "min": 8, "names": {}, "also": {}}
        out = config.clean_series_groups({"min": 5, "also": {"Big Finish": [" A ", "", "B"]}, "names": {"Big Finish": "BF "}}, cur)
        self.assertEqual((out["min"], out["also"], out["names"]), (5, {"Big Finish": ["A", "B"]}, {"Big Finish": "BF"}))
        with self.assertRaises(config.ConfigError):
            config.clean_series_groups({"min": 1}, cur)
        with self.assertRaises(config.ConfigError):
            config.clean_series_groups({"also": {"x": "not a list"}}, cur)
