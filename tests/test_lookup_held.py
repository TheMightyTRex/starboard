"""Search shows what Reelix already has (DASH-1031): never Not in your library with Add."""
import json
import os
import tempfile
import unittest
from unittest import mock

from starboard import library, services

REELIX = {"id": "reelix", "name": "Reelix", "type": "link", "url": "http://reelix:7700/api/v1", "api_key": "k"}


def fake(service, path, params=None, method="GET", body=None, timeout=None):
    if path == "/movies/lookup":
        return [{"tmdb_id": 1, "title": "In list", "in_library": True, "library_id": 10},
                {"tmdb_id": 2, "title": "Not in list yet", "in_library": True, "library_id": 11},
                {"tmdb_id": 3, "title": "New", "in_library": False}]
    return []


class Held(unittest.TestCase):
    def setUp(self):
        services._cache.clear()

    def test_a_film_reelix_has_but_the_index_lacks_is_waiting_for_reelix(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "library"))
            with open(library._path(d, "films"), "w", encoding="utf-8") as f:
                json.dump({"built": 1, "v": library.INDEX_VERSION, "items": [library._entry(10, "In list", "", 2000, "", "wanted", "", 1, ["missing"])]}, f)
            with mock.patch.object(services, "_api", fake):
                out = library.lookup(REELIX, "film test", "films", d)
        rows = out["groups"][0]["items"]
        self.assertEqual([r["title"] for r in rows], ["Not in list yet", "New"])  # the one in the index shows in the Library's results
        self.assertEqual(rows[0]["held"]["word"], "Waiting for Reelix")
        self.assertEqual(rows[0]["held"]["href"], "/library-film.html?id=11")
        self.assertNotIn("held", rows[1])

    def test_an_add_clears_that_kinds_kept_lookups(self):
        with mock.patch.object(services, "_api", fake):
            library.lookup(REELIX, "film test", "films")
            library.lookup(REELIX, "tv test", "tv")
        library.forget_lookups("films")
        self.assertFalse([k for k in services._cache if k.startswith("library-lookup-films-")])
        self.assertTrue([k for k in services._cache if k.startswith("library-lookup-tv-")])


if __name__ == "__main__":
    unittest.main()


class OtherFormat(unittest.TestCase):
    """DASH-1032: a book held in one format can still be added in the other."""

    def setUp(self):
        services._cache.clear()

    def index(self, d, tab, ident):
        os.makedirs(os.path.join(d, "library"), exist_ok=True)
        with open(library._path(d, tab), "w", encoding="utf-8") as f:
            json.dump({"built": 1, "v": library.INDEX_VERSION, "items": [library._entry(ident, "Consider Phlebas", "", 1987, "", "wanted", "", 1, ["wanted"])]}, f)

    def test_a_book_held_as_an_audiobook_is_offered_as_an_ebook(self):
        def api(service, path, params=None, method="GET", body=None, timeout=None):
            return [{"openlibrary_work_id": "OL1W", "title": "Consider Phlebas", "book_id": 5}] if path == "/books/lookup" else []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(services, "_api", api):
            self.index(d, "audiobooks", 5)
            row = library.lookup(REELIX, "consider phlebas", "books", d)["groups"][0]["items"][0]
            self.assertEqual(row["have"], "audiobook")
            self.index(d, "books", 5)  # held as both: only the Library shows it
            services._cache.clear()
            self.assertEqual(library.lookup(REELIX, "consider phlebas", "books", d)["groups"], [])

    def test_add_monitors_and_searches_the_missing_format_of_the_book_reelix_has(self):
        calls = []

        def api(service, path, params=None, method="GET", body=None, timeout=None):
            calls.append((method, path, body))
            return {"id": 5, "title": "Consider Phlebas"}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(services, "_api", api), mock.patch.object(library, "_background"):
            out = library.add(d, REELIX, "books", "olw:OL1W", {"book_id": 5, "formats": ["ebook"], "search": True})
        self.assertEqual(out["title"], "Consider Phlebas")
        self.assertEqual(calls[0], ("PUT", "/books/monitor", {"book_ids": [5], "format": "ebook", "monitored": True}))
        self.assertEqual(calls[1][:2], ("POST", "/books/search"))
        self.assertNotIn("/books", [c[1] for c in calls if c[0] == "POST" and c[1] == "/books"])
