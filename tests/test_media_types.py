"""The media types registry (DASH-836, 16 December 2026; plug-in API 1.28, Starboard API 1.15.0): one list of Films, TV, Music,
Radio, Books and Audiobooks for the server and the pages, and the room for a plug-in to add a type."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

from starboard import library, media_types, plugins, plugins_admin as pa
from tests.test_plugins import ON_DEMAND

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIX = ["films", "tv", "music", "radio", "books", "audiobooks"]
GOOD = {"id": "comics", "label": "Comic", "plural": "Comics", "icon": "book-open", "capabilities": ["library", "search"]}


def put(data_dir, pid, types, state="enabled"):
    where = pa.folder(data_dir, pid)
    os.makedirs(where, exist_ok=True)
    with open(os.path.join(where, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({**ON_DEMAND, "id": pid, "media_types": types}, f)
    with open(os.path.join(where, "state.json"), "w", encoding="utf-8") as f:
        json.dump({"state": state}, f)


class Core(unittest.TestCase):
    def test_the_six_types_in_order(self):
        self.assertEqual(list(media_types.core_ids()), SIX)
        self.assertEqual(list(library.TABS), SIX)
        self.assertEqual(library.LABELS, media_types.labels())

    def test_every_type_has_its_words_icon_and_pages(self):
        icons = plugins.icon_names()
        for t in media_types.core():
            for key in ("label", "plural", "area", "icon", "page", "one", "many", "group", "note", "finds", "wants", "arrives"):
                self.assertTrue(t[key], f"{t['id']} {key}")
            self.assertIn(t["icon"], icons)
            self.assertTrue(set(t["capabilities"]) <= set(media_types.CAPABILITIES))
            self.assertTrue(os.path.exists(os.path.join(ROOT, "web", t["page"])), t["page"])
            if "wanted" in t["capabilities"]:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "web", t["wanted"])), t["wanted"])

    def test_the_pages_copy_is_the_same(self):
        r = subprocess.run([sys.executable, "tools/media_types_sync.py", "--check"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_every_place_with_a_choice_offers_the_types_that_can_apply(self):
        from starboard import shell
        menu = json.dumps(shell.MENU)
        for t in media_types.core():
            if "discover" in t["capabilities"]:
                self.assertIn(f"discover-{t['id']}.html", menu)
            if "wanted" in t["capabilities"]:
                self.assertIn(t["wanted"], menu)
        for kind in library.LOOKUPS:  # a lookup is a search the type can take part in (audiobooks are found with books)
            self.assertIn("search", next(t for t in media_types.core() if t["id"] == kind)["capabilities"])


class Manifest(unittest.TestCase):
    def test_a_good_block_passes(self):
        self.assertEqual(plugins.check({**ON_DEMAND, "media_types": [GOOD]}), [])

    def test_core_and_borrowed_ids_are_refused(self):
        for bad in SIX + ["film", "series", "book", "audiobook", "all", "other", "movies"]:
            self.assertTrue(any("own media types" in p for p in plugins.check({**ON_DEMAND, "media_types": [{**GOOD, "id": bad}]})), bad)

    def test_bad_shapes_are_refused_in_words(self):
        icons = plugins.icon_names()
        for bad in ("x", [], [GOOD] * 5, [5], [{**GOOD, "id": "Comics"}], [{**GOOD, "label": ""}], [{**GOOD, "plural": "<b>"}],
                    [{**GOOD, "icon": "nope"}], [{**GOOD, "capabilities": ["fly"]}], [{**GOOD, "capabilities": ["library", "library"]}],
                    [{**GOOD, "evil": 1}], [GOOD, GOOD]):
            self.assertTrue(media_types.problems(bad, icons), repr(bad))
            self.assertTrue(any("media_types" in p for p in plugins.check({**ON_DEMAND, "media_types": bad})), repr(bad))

    def test_the_schema_and_tester_know_it(self):
        with open(os.path.join(ROOT, "starboard", "plugin-manifest.schema.json"), encoding="utf-8") as f:
            props = json.load(f)["properties"]
        self.assertEqual(props["media_types"]["maxItems"], 4)
        self.assertEqual(props["media_types"]["items"]["properties"]["capabilities"]["items"]["enum"], list(media_types.CAPABILITIES))
        from starboard import plugin_tester
        self.assertEqual(plugin_tester.FIELD_SINCE["media_types"], "1.28")
        self.assertEqual(plugins.API_VERSION, "1.28.0")

    def test_a_plugin_without_the_block_works_as_before(self):
        self.assertEqual(plugins.check(ON_DEMAND), [])


class Registry(unittest.TestCase):
    def setUp(self):
        media_types.forget()
        self.addCleanup(media_types.forget)

    def test_core_only_when_no_plugin_adds_one(self):
        with tempfile.TemporaryDirectory() as d:
            got = media_types.registry(d)
        self.assertEqual([t["id"] for t in got["items"]], SIX)
        self.assertTrue(all(t["core"] and t["plugin"] == "" for t in got["items"]))
        self.assertEqual(got["generic_icon"], "puzzle")

    def test_a_plugin_adds_after_the_core_and_cannot_override(self):
        with tempfile.TemporaryDirectory() as d:
            put(d, "comics-plugin", [GOOD, {**GOOD, "id": "films", "label": "Mine"}])
            got = media_types.registry(d)["items"]
        self.assertEqual([t["id"] for t in got], SIX + ["comics"])
        self.assertEqual(got[0]["label"], "Film")
        self.assertEqual(got[-1]["plugin"], "comics-plugin")
        self.assertFalse(got[-1]["core"])

    def test_off_plugins_add_nothing_and_the_first_wins(self):
        with tempfile.TemporaryDirectory() as d:
            put(d, "aaa-plugin", [GOOD])
            put(d, "bbb-plugin", [{**GOOD, "label": "Other comic"}])
            put(d, "ccc-plugin", [{**GOOD, "id": "zines", "label": "Zine", "plural": "Zines"}], state="installed")
            got = media_types.registry(d)["items"][6:]
        self.assertEqual([(t["id"], t["label"]) for t in got], [("comics", "Comic")])

    def test_an_unusable_icon_is_drawn_generic_and_a_broken_entry_is_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(media_types.clean("p", {**GOOD, "icon": "nope"}, plugins.icon_names())["icon"], "puzzle")
            put(d, "odd-plugin", [GOOD, {"id": "x"}, "text", {**GOOD, "id": "zines", "capabilities": ["fly"]}])
            self.assertEqual([t["id"] for t in media_types.registry(d)["items"][6:]], ["comics"])


if __name__ == "__main__":
    unittest.main()
