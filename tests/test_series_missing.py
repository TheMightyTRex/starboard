"""Add the books a series is missing (DASH-788): Reelix's list first, Audible's for what Reelix does not know, this tab's format
only, books not out yet followed but not searched, searches in groups, an older Reelix said plainly."""
import time
import unittest
from unittest import mock

from starboard import find_wanted, series_missing as sm, services

RAW = {"series": [
    {"id": 1, "title": "Mistborn", "books": [
        {"book_id": 11, "title": "The Well of Ascension", "author_name": "A", "position": "2", "release_date": "2007-01-01", "not_released": False, "formats": ["ebook"]},
        {"book_id": 12, "title": "The Hero of Ages", "author_name": "A", "position": "3", "release_date": "2099-01-01", "not_released": True, "formats": ["ebook", "audiobook"]}]},
    {"id": 2, "title": "Audio only", "books": [
        {"book_id": 21, "title": "Heard", "author_name": "B", "position": "1", "release_date": None, "formats": ["audiobook"]}]}],
    "left_out": {"not_released": 0, "box_sets": 1, "no_position": 0, "duplicates": 0, "author_not_monitored": 0}}
DETAIL = {"items": [{"title": "Elsewhere", "when": "Book 4", "have": False, "wanted": False, "key": "audible:B4", "author": "A"},
                    {"title": "The Hero of Ages", "when": "Book 3", "have": False, "wanted": False, "key": "audible:B3", "author": "A"}]}


def _check(tab="books", group=""):
    with mock.patch.object(services, "_api", return_value=RAW), mock.patch.object(sm.gc, "detail", return_value=DETAIL), \
            mock.patch("starboard.library.load", return_value={"items": []}):
        return sm.check("/tmp", {}, [], tab, group)


class Missing(unittest.TestCase):
    def test_reelix_first_and_this_tabs_format(self):
        got = _check("books")
        reelix = [b["id"] for s in got["series"] for b in s["books"] if b["source"] == "reelix"]
        self.assertEqual(reelix, [11, 12])
        self.assertEqual([b["id"] for s in _check("audiobooks")["series"] for b in s["books"] if b["source"] == "reelix"], [21, 12])
        self.assertEqual([x["text"] for x in got["left_out"]], ["box sets or collections"])

    def test_unreleased_is_marked_and_audible_fills_gaps_only(self):
        with mock.patch.object(sm, "_series_id", return_value=1):
            got = _check("books", "Mistborn")
        books = got["series"][0]["books"]
        self.assertTrue(next(b for b in books if b["id"] == 12)["not_out"])
        self.assertEqual([b["id"] for b in books if b["source"] == "audible"], ["audible:B4"])  # B3 is the Reelix book 12
        self.assertEqual(got["from_audible"], 1)

    def test_an_older_reelix(self):
        err = services.ServiceError("not found")
        err.status = 404
        with mock.patch.object(services, "_api", side_effect=err):
            self.assertEqual(sm.check("/tmp", {}, [], "books"), {"supported": False})
            with self.assertRaises(ValueError):
                sm.start("/tmp", {}, [], "books", [11])

    def test_run_follows_adds_and_searches_in_groups_but_not_what_is_not_out(self):
        puts, searched = [], []

        def api(reelix, path, params=None, method="GET", body=None, **kw):
            if method == "PUT":
                puts.append(body)
            return [] if method == "PUT" else RAW
        with mock.patch.object(services, "_api", side_effect=api), mock.patch("starboard.library._background"), \
                mock.patch.object(sm.gc, "detail", return_value=DETAIL), mock.patch("starboard.library.load", return_value={"items": []}), \
                mock.patch.object(sm, "_add_from_audible", return_value=77), mock.patch.object(sm, "CHUNK", 1), \
                mock.patch.object(find_wanted, "GAP", 0), mock.patch.object(find_wanted, "GROUP", 1), \
                mock.patch.object(find_wanted, "_search", side_effect=lambda s, t, ids: searched.append(list(ids))), \
                mock.patch.object(find_wanted, "remember"), mock.patch.object(sm, "_series_id", return_value=1):
            sm._run.clear()
            sm._run["state"] = "idle"
            first = sm.start("/tmp", {}, [], "books", [11, 12, "audible:B4", 999], "Mistborn")
            self.assertEqual((first["total"], first["skipped"], first["not_out"]), (3, 1, 1))
            for _ in range(200):
                if sm.progress()["state"] != "working":
                    break
                time.sleep(0.02)
        self.assertEqual(sm.progress()["state"], "done")
        self.assertEqual(puts, [{"book_ids": [11], "format": "ebook", "monitored": True}, {"book_ids": [12], "format": "ebook", "monitored": True}])
        self.assertEqual(searched, [[11], [77]])  # book 12 is not out yet: followed, not searched


if __name__ == "__main__":
    unittest.main()
