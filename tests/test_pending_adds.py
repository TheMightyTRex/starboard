"""Just added (DASH-1030): an added item shows as Waiting for Reelix until the index holds it."""
import json
import os
import tempfile
import unittest
from unittest import mock

from starboard import library, services

REELIX = {"id": "reelix", "name": "Reelix", "type": "link", "url": "http://reelix:7700/api/v1", "api_key": "k"}
POSTER = "/api/library/lookup-poster?src=x"


def write_index(data_dir, tab, items):
    os.makedirs(os.path.join(data_dir, "library"), exist_ok=True)
    with open(library._path(data_dir, tab), "w", encoding="utf-8") as f:
        json.dump({"built": 1, "v": library.INDEX_VERSION, "items": items}, f)


def entry(i, title):
    return library._entry(i, title, "", 2000, "", "wanted", "", 5, ["wanted"])


class Pending(unittest.TestCase):
    def test_an_added_item_is_shown_until_the_index_holds_it(self):
        with tempfile.TemporaryDirectory() as d:
            write_index(d, "audiobooks", [entry(1, "Old one")])
            library.note_added(d, "audiobooks", 7, "True Confessions", 1989, POSTER, "Sue Townsend")
            path = library._path(d, "audiobooks")
            got = library._read_index(path)["items"]
            self.assertEqual([(e["i"], e["w"]) for e in got if e["i"] == 7], [(7, "pending")])
            card = library._card("audiobooks", next(e for e in got if e["i"] == 7))
            self.assertEqual((card["status"], card["have"], card["poster"]), ("Waiting for Reelix", False, POSTER))
            self.assertEqual(len(library._read_index(library._path(d, "books"))["items"]) if os.path.exists(library._path(d, "books")) else 0, 0)
            write_index(d, "audiobooks", [entry(1, "Old one"), entry(7, "True Confessions")])  # the next build has it
            library._drop_kept(path)
            again = library._read_index(path)["items"]
            self.assertEqual([e["w"] for e in again if e["i"] == 7], ["wanted"])
            self.assertEqual(library._pending_read(d), [])  # and the record is gone

    def test_search_finds_a_pending_item(self):
        with tempfile.TemporaryDirectory() as d:
            for tab in library.TABS:
                write_index(d, tab, [])
            library.note_added(d, "films", 3, "Some Film", 2026, "", "")
            found = library.search_library(d, "some film")
            self.assertEqual([(g["tab"], g["items"][0]["status"]) for g in found], [("films", "Waiting for Reelix")])

    def test_only_a_local_poster_address_is_kept_and_the_file_is_bounded(self):
        with tempfile.TemporaryDirectory() as d:
            library.note_added(d, "films", 1, "A", 2000, "http://evil.example/x.jpg", "")
            self.assertEqual(library._pending_read(d)[0]["image"], "")
            for n in range(2, 80):
                library.note_added(d, "films", n, f"T{n}", None, "", "")
            self.assertEqual(len(library._pending_read(d)), library.PENDING_MAX)

    def test_add_records_it_with_reelix_id_and_each_format(self):
        def fake(service, path, params=None, method="GET", body=None, timeout=None):
            if method == "POST":
                return {"id": 42, "title": "Mole"}
            return [{"id": 1, "name": "x", "path": "/b", "kind": ""}, {"id": 2, "name": "y", "path": "/a", "kind": "audiobook"}]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(services, "_api", fake), mock.patch.object(library, "_background"):
            library.add(d, REELIX, "books", "olw:OL1W", {"formats": ["audiobook"], "image": POSTER})
            self.assertEqual([(r["tab"], r["id"]) for r in library._pending_read(d)], [("audiobooks", 42)])
            library.add(d, REELIX, "books", "olw:OL2W", {"formats": ["ebook", "audiobook"]})
            self.assertEqual(sorted((r["tab"], r["id"]) for r in library._pending_read(d)), [("audiobooks", 42), ("books", 42)])


if __name__ == "__main__":
    unittest.main()
