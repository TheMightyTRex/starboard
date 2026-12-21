"""A plug-in's own screen, drawn by Starboard from data (11 November 2026)."""
import http.server
import json
import os
import tempfile
import threading
import unittest
from unittest import mock

from starboard import plugin_custom, plugin_cards, plugins_admin


class Plugin(http.server.BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def answer(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        Plugin.seen.append((self.command, self.headers.get("X-Api-Key"), (self.path, raw) if "/file?" in self.path else json.loads(raw) if raw else None))
        body = {"type": "list", "title": "Add-ons", "intro": "x" * 900, "evil": "<script>",
                "add": {"label": "Add an add-on", "placeholder": "https://…/manifest.json", "onclick": "alert(1)"},
                "items": [{"id": "streams|https://a.example/manifest.json", "title": "A", "state": "boom", "group": "Streams",
                           "actions": ["test", "remove", "rm -rf"]}], "said": "Done"}
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    do_GET = do_POST = answer


class PickerPlugin(http.server.BaseHTTPRequestHandler):
    """Answers like Create your own TV channel 0.2.0: a page of its library for browse, one channel for the rest."""
    seen = []

    def log_message(self, *a):
        pass

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        PickerPlugin.seen.append((self.headers.get("X-Starboard-Can"), body))
        if body.get("action") == "browse":
            out = {"type": "picker", "items": [{"id": "series:abc", "title": "Show", "detail": "Series, 2001", "on": True, "evil": 1},
                                               {"title": "no id"}], "total": 250, "start": 0, "more": True, "filter": "series"}
        else:
            out = {"type": "list", "title": "Channels", "partial": {"menus": ["c1"]}, "menus": [{"id": "c1", "title": "1 Comedy"}],
                   "items": [{"id": "c1:pick", "title": "Choose", "menu": "c1", "actions": ["pick"],
                              "picker": {"label": "Choose from your library", "title": "Add to Comedy", "filters": [["series", "Series"], ["x"]]}},
                             {"id": "c1:nopick", "title": "x", "menu": "c1", "actions": [], "picker": {"label": "Not drawn"}}],
                   "said": "Added 2 to Comedy"}
        raw = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class Api116(unittest.TestCase):
    """Plug-in API 1.16 (19 November 2026): answers for one menu, the picker slide-out, cards and pictures on rows."""

    def setUp(self):
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), PickerPlugin)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        self.d = tempfile.mkdtemp()
        folder = plugins_admin.folder(self.d, "tv-test")
        os.makedirs(folder)
        plugins_admin._write(f"{folder}/manifest.json", {"id": "tv-test", "name": "TV", "containers": [{"name": "main", "port": srv.server_address[1]}],
                                                       "settings": [{"key": "channels", "label": "Channels", "type": "custom", "choices": "/channels"}]})
        plugins_admin._write(f"{folder}/key", "k")

    def call(self, body):
        with mock.patch.object(plugin_cards, "_host", return_value="127.0.0.1"):
            return plugin_custom.call(self.d, "tv-test", "channels", body)

    def test_browse_and_pick_reach_the_plugin_and_are_cleaned(self):
        page = self.call({"action": "browse", "id": "c1:pick", "value": "sho", "filter": "series", "start": "40", "ids": ["dropped"]})
        self.assertEqual(PickerPlugin.seen[-1], ("partial,picker,cards,wizard,sentence,media,more,desktop,form", {"action": "browse", "id": "c1:pick", "value": "sho", "filter": "series", "start": 40}))
        self.assertEqual(page, {"type": "picker", "items": [{"id": "series:abc", "title": "Show", "detail": "Series, 2001", "on": True}],
                                "total": 250, "start": 0, "more": True, "filter": "series"})
        out = self.call({"action": "pick", "id": "c1:pick", "ids": ["series:abc", "film:def", 7]})
        self.assertEqual(PickerPlugin.seen[-1][1]["ids"], ["series:abc", "film:def"])
        self.assertEqual(out["partial"], {"menus": ["c1"]})
        self.assertEqual(out["items"][0]["picker"], {"label": "Choose from your library", "title": "Add to Comedy", "search": "Search",
                                                     "filters": [["series", "Series"]], "submit": "Add the ticked ones"})
        self.assertNotIn("picker", out["items"][1], "a picker needs pick in the row's actions")

    def test_cards_hints_and_pictures(self):
        png = "data:image/png;base64," + "iVBORw0KGgo" + "A" * 40
        out = plugin_custom.clean({"type": "list", "layout": "cards", "hints": {"Breaks": "What plays between programmes.", "": "dropped"},
                                   "items": [{"id": "a", "title": "Logo", "image": {"src": png, "alt": "Comedy's logo"}},
                                             {"id": "b", "title": "x", "image": {"src": "data:image/svg+xml;base64,PHN2Zz4=", "alt": "an SVG"}},
                                             {"id": "c", "title": "x", "image": {"src": png}},
                                             {"id": "d", "title": "x", "image": {"src": "http://192.0.2.1/a.png", "alt": "far"}},
                                             {"id": "e", "title": "x", "image": {"src": "data:image/png;base64," + "A" * 70000, "alt": "big"}}]})
        self.assertEqual(out["layout"], "cards")
        self.assertEqual(out["hints"], {"Breaks": "What plays between programmes."})
        self.assertEqual(out["items"][0]["image"], {"src": png, "alt": "Comedy's logo"})
        self.assertEqual([("image" in it) for it in out["items"]], [True, False, False, False, False], "PNG or JPEG data only, with words, small")
        self.assertNotIn("layout", plugin_custom.clean({"type": "list", "layout": "anything", "items": []}))
        self.assertNotIn("partial", plugin_custom.clean({"type": "list", "partial": "all", "items": []}))
        with self.assertRaises(ValueError):
            plugin_custom.clean_picker({"type": "list", "items": []})


class PluginCustomTest(unittest.TestCase):
    def setUp(self):
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Plugin)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        self.port = srv.server_address[1]
        self.d = tempfile.mkdtemp()
        folder = plugins_admin.folder(self.d, "made-up")
        os.makedirs(folder)
        plugins_admin._write(f"{folder}/manifest.json", {"id": "made-up", "name": "Made-up", "containers": [{"name": "main", "port": self.port}],
                                                       "settings": [{"key": "sources", "label": "Add-ons", "type": "custom", "choices": "/api/sources"}]})
        plugins_admin._write(f"{folder}/key", "plugin-key")

    def call(self, body=None):
        with mock.patch.object(plugin_cards, "_host", return_value="127.0.0.1"):
            return plugin_custom.call(self.d, "made-up", "sources", body)

    def test_the_list_is_cleaned_and_the_plugin_called_with_its_own_key(self):
        out = self.call()
        self.assertNotIn("evil", out)
        self.assertEqual(len(out["intro"]), 400)
        self.assertEqual(out["add"], {"label": "Add an add-on", "hint": "", "placeholder": "https://…/manifest.json", "file": None})
        self.assertEqual((out["items"][0]["state"], out["items"][0]["actions"]), ("unknown", ["test", "remove"]))
        self.assertEqual(Plugin.seen[-1][:2], ("GET", "plugin-key"))
        out = self.call({"action": "remove", "id": "streams|https://a.example/manifest.json", "extra": "dropped"})
        self.assertEqual(out["said"], "Done")
        self.assertEqual(Plugin.seen[-1], ("POST", "plugin-key", {"action": "remove", "id": "streams|https://a.example/manifest.json", "value": ""}))

    def test_a_chosen_file_is_streamed_to_the_plugin(self):
        # DASH-359 (owner, 12 November 2026): a file picker beside Add a list or guide.
        import io
        data = b"#EXTM3U\n" + b"x" * 3_000_000
        with mock.patch.object(plugin_cards, "_host", return_value="127.0.0.1"):
            out = plugin_custom.upload(self.d, "made-up", "sources", "my list.m3u", len(data), io.BytesIO(data))
            self.assertEqual(out["said"], "Done")
            self.assertEqual(Plugin.seen[-1], ("POST", "plugin-key", ("/api/sources/file?name=my%20list.m3u", data)))
            with self.assertRaisesRegex(ValueError, "100 MB"):  # 100 MB from 0.24.1 (a TV channel's 90 MB holding slide)
                plugin_custom.upload(self.d, "made-up", "sources", "big.xml", 101 * 1024 * 1024, io.BytesIO(b""))
            with self.assertRaisesRegex(ValueError, "stopped before the end"):
                plugin_custom.upload(self.d, "made-up", "sources", "short.m3u", 100, io.BytesIO(b"only this"))
        self.assertEqual(plugin_custom._file({"label": "Or choose a file", "accept": ".m3u,.json,evil;js,.xml.gz,.gz", "hint": "Up to 60 MB"}),
                         {"label": "Or choose a file", "hint": "Up to 60 MB", "accept": ".m3u,.json,.gz"})
        self.assertIsNone(plugin_custom._file("nope"))

    def test_unknown_actions_and_screens_are_refused(self):
        with self.assertRaises(ValueError):
            self.call({"action": "format-disk"})
        with self.assertRaises(LookupError):
            plugin_custom.call(self.d, "made-up", "nothing")


if __name__ == "__main__":
    unittest.main()


class Choice(unittest.TestCase):
    """A small choice on a row, such as a catalogue's share (12 November 2026)."""
    def test_choice_cleaned(self):
        from starboard import plugin_custom
        out = plugin_custom.clean({"type": "list", "items": [
            {"id": "a", "title": "A", "choice": {"label": "Share", "value": "9", "options": [["1", "Less"], ["3", "Normal"], "bad"]}},
            {"id": "b", "title": "B", "choice": {"options": "nope"}}]})
        self.assertEqual(out["items"][0]["choice"], {"label": "Share", "value": "1", "options": [["1", "Less"], ["3", "Normal"]]})
        self.assertIsNone(out["items"][1]["choice"])
        self.assertIn("choose", plugin_custom.ACTIONS)

    def test_bulk_switches_cleaned(self):
        # DASH-359 (owner, 12 November 2026): switches for whole sets, such as Live TV's sources and sections.
        out = plugin_custom.clean({"type": "list", "items": [], "bulk": [
            {"id": "all", "label": "Every channel", "kind": "", "on": 3, "total": 5},
            {"id": "lists:pluto", "label": "Pluto TV", "kind": "Lists", "on": 99, "total": "4", "onclick": "x", "active": "yes", "hint": "h" * 300},
            {"id": "no-label"}, "bad", {"id": "x", "label": "X", "on": "many", "total": None}]})
        self.assertEqual(out["bulk"], [
            {"id": "all", "label": "Every channel", "kind": "", "on": 3, "total": 5, "active": None, "hint": ""},
            {"id": "lists:pluto", "label": "Pluto TV", "kind": "Lists", "on": 4, "total": 4, "active": None, "hint": "h" * 160},
            {"id": "x", "label": "X", "kind": "", "on": 0, "total": 0, "active": None, "hint": ""}])
        self.assertIs(plugin_custom.clean({"type": "list", "items": [], "bulk": [{"id": "a", "label": "A", "active": False}]})["bulk"][0]["active"], False)
        self.assertEqual(plugin_custom.clean({"type": "list", "items": [], "bulk": "nope"})["bulk"], [])
        self.assertIn("bulk", plugin_custom.ACTIONS)

    def test_sub_menus_cleaned(self):
        # Plug-in API 1.7 (DASH-361): sub menus, each after its parent, at most four deep; items and switches placed in them.
        out = plugin_custom.clean({"type": "list", "items": [
            {"id": "a", "title": "A", "menu": "news"}, {"id": "b", "title": "B", "menu": "nowhere"}, {"id": "c", "title": "C"}],
            "bulk": [{"id": "news", "label": "Every news channel", "menu": "news", "on": 1, "total": 1}, {"id": "all", "label": "All", "menu": "gone"}],
            "menus": [{"id": "uk", "title": "UK", "group": "Regions", "onclick": "x"}, {"id": "news", "title": "News", "parent": "uk", "active": False},
                      {"id": "orphan", "title": "Orphan", "parent": "later"}, {"id": "later", "title": "Later"}, {"id": "uk", "title": "Again"},
                      {"id": "no-title"}, "bad", {"id": "d3", "title": "3", "parent": "news"}, {"id": "d4", "title": "4", "parent": "d3"},
                      {"id": "d5", "title": "5", "parent": "d4"}]})
        self.assertEqual(out["menus"], [
            {"id": "uk", "title": "UK", "detail": "", "group": "Regions", "parent": "", "active": None},
            {"id": "news", "title": "News", "detail": "", "group": "", "parent": "uk", "active": False},
            {"id": "later", "title": "Later", "detail": "", "group": "", "parent": "", "active": None},
            {"id": "d3", "title": "3", "detail": "", "group": "", "parent": "news", "active": None},
            {"id": "d4", "title": "4", "detail": "", "group": "", "parent": "d3", "active": None}])
        self.assertEqual([it.get("menu") for it in out["items"]], ["news", None, None])
        self.assertEqual([b.get("menu") for b in out["bulk"]], ["news", None])
        # A screen without menus is the same as before: no menus, and nothing placed
        old = plugin_custom.clean({"type": "list", "items": [{"id": "a", "title": "A", "menu": "x"}], "bulk": [{"id": "s", "label": "S", "menu": "x"}]})
        self.assertNotIn("menus", old)
        self.assertNotIn("menu", old["items"][0])
        self.assertNotIn("menu", old["bulk"][0])
        # Up to 400 switches with menus, 60 without
        many = [{"id": f"s{i}", "label": "S"} for i in range(500)]
        self.assertEqual(len(plugin_custom.clean({"type": "list", "items": [], "bulk": many})["bulk"]), 60)
        self.assertEqual(len(plugin_custom.clean({"type": "list", "items": [], "bulk": many, "menus": [{"id": "m", "title": "M"}]})["bulk"]), 400)


class FoldsAndNotices(unittest.TestCase):
    """Plug-in API 1.8 (DASH-359): sections that fold with a table each, ticked items, a guide per item, notices."""

    def test_the_new_fields_are_cleaned(self):
        out = plugin_custom.clean({"type": "list", "layout": "folds",
                                   "columns": [{"key": "number", "label": "No.", "type": "number"}, {"key": "Bad Key", "label": "x"}, {"key": "name", "label": "Channel"}],
                                   "filters": [{"key": "name", "label": "Name"}, {"key": "missing", "label": "x"}],
                                   "notices": [{"id": "a", "title": "Adding", "tone": "evil", "progress": 140}, {"text": "no title"}],
                                   "bulk": [{"id": "sections:Sport", "label": "Sport", "fold": "Sport", "on": 1, "total": 2}],
                                   "items": [{"id": "1", "title": "601 Kestrel", "cells": {"number": "601", "name": "Kestrel", "evil": "x"},
                                              "attach": {"label": "Add guide", "accept": ".xml,.exe;rm"}}]})
        self.assertEqual([c["key"] for c in out["columns"]], ["number", "name"])
        self.assertEqual(out["filters"], [{"key": "name", "label": "Name"}])
        self.assertEqual(out["items"][0]["cells"], {"number": "601", "name": "Kestrel"})
        self.assertEqual(out["items"][0]["attach"]["accept"], ".xml")
        self.assertEqual(out["notices"], [{"id": "a", "tone": "info", "title": "Adding", "text": "", "progress": 100, "dismiss": False}])
        self.assertEqual(out["bulk"][0]["fold"], "Sport")
        plain = plugin_custom.clean({"type": "list", "columns": [{"key": "a", "label": "A"}], "items": [{"id": "1", "cells": {"a": "x"}}]})
        self.assertNotIn("layout", plain)  # columns only with the folds layout
        self.assertNotIn("cells", plain["items"][0])
        self.assertIn("bulk_ids", plugin_custom.ACTIONS)


class ReadOnly(unittest.TestCase):
    """Plug-in API 1.11 (DASH-402): a table of figures, such as watch statistics, is read only."""

    def test_readonly_is_kept_only_with_folds_and_only_when_true(self):
        base = {"type": "list", "layout": "folds", "columns": [{"key": "title", "label": "Title"}], "items": [{"id": "1", "cells": {"title": "Dune"}}]}
        self.assertIs(plugin_custom.clean({**base, "readonly": True})["readonly"], True)
        self.assertNotIn("readonly", plugin_custom.clean({**base, "readonly": "yes"}))
        self.assertNotIn("readonly", plugin_custom.clean({**base, "layout": "rows", "readonly": True}))


class BigLists(unittest.TestCase):
    def test_a_list_of_thousands_is_kept_whole(self):
        # The owner's server had 1,616 Live TV channels on 13 November 2026; the old cap of 1000 hid 616 of them.
        out = plugin_custom.clean({"type": "list", "items": [{"id": str(i), "title": f"{i} Channel"} for i in range(1616)]})
        self.assertEqual(len(out["items"]), 1616)
        self.assertGreaterEqual(plugin_custom.MAX_BYTES, 1024 * 1024)


class LinksAndFiles(unittest.TestCase):
    """Plug-in API 1.12 (DASH-410): a link on an item, and an add box that takes only a file."""

    def test_only_web_links_are_kept(self):
        out = plugin_custom.clean({"type": "list", "items": [
            {"id": "1", "title": "Dune", "link": {"url": "https://audiovault.example/movies?search=Dune", "label": "Search AudioVault for Dune"}},
            {"id": "2", "title": "Bad", "link": {"url": "javascript:alert(1)", "label": "x"}},
            {"id": "3", "title": "No label", "link": {"url": "http://example.invalid/x"}},
            {"id": "4", "title": "Not a link", "link": "https://example.invalid"}]})
        links = [it.get("link") for it in out["items"]]
        self.assertEqual(links[0], {"url": "https://audiovault.example/movies?search=Dune", "label": "Search AudioVault for Dune"})
        self.assertIsNone(links[1])
        self.assertEqual(links[2]["label"], "Open")
        self.assertIsNone(links[3])

    def test_file_only_needs_a_file_picker_and_true(self):
        f = {"label": "Choose a description track", "accept": ".mp3,.m4a"}
        self.assertIs(plugin_custom.clean({"type": "list", "items": [], "add": {"label": "Add", "file": f, "file_only": True}})["add"]["file_only"], True)
        self.assertNotIn("file_only", plugin_custom.clean({"type": "list", "items": [], "add": {"label": "Add", "file_only": True}})["add"])
        self.assertNotIn("file_only", plugin_custom.clean({"type": "list", "items": [], "add": {"label": "Add", "file": f, "file_only": "yes"}})["add"])

    def test_a_state_may_have_the_plugins_own_words(self):
        out = plugin_custom.clean({"type": "list", "items": [{"id": "1", "state": "warning", "state_label": "Lengths differ by more than they may"},
                                                             {"id": "2", "state": "ok"}]})
        self.assertEqual(out["items"][0]["state_label"], "Lengths differ by more than th")  # cut to 30
        self.assertNotIn("state_label", out["items"][1])
