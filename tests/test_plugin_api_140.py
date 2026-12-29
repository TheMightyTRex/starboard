"""Plug-in API 1.40 (DASH-932, 28 December 2026): a Discover page may name ticks (discover.toggles) that combine with its views and
search, and an item may carry links (label, view, key or q) that open a view or a search, such as an author. Both are optional: a
manifest and an answer from before 1.40 work as they did."""
import json
import os
import tempfile
import unittest
from unittest import mock

from starboard import plugin_capabilities, plugin_discover as pd, plugins
from tests.test_plugin_discover import GOOD, put

TICK = {"id": "series", "label": "Only audiobooks in a series"}
WITH = {**GOOD, "toggles": [TICK],
        "views": [{"id": "newest", "label": "Newest", "kind": "items"}, {"id": "authors", "label": "Authors", "kind": "groups"}]}


class Manifest(unittest.TestCase):
    def bad(self, toggles):
        return pd.problems({**WITH, "toggles": toggles}, plugins.icon_names(), ["audiobooks"])

    def test_a_good_tick_has_no_problems_and_none_is_fine(self):
        self.assertEqual(pd.problems(WITH, plugins.icon_names(), ["audiobooks"]), [])
        self.assertEqual(pd.problems(GOOD, plugins.icon_names(), ["audiobooks"]), [])

    def test_each_wrong_tick_is_said_in_words(self):
        for toggles, word in (([], "toggles"), ([TICK] * 1 + [{"id": f"t{n}", "label": "x"} for n in range(3)], "toggles"), ("yes", "toggles"),
                              ([{"id": "Series", "label": "x"}], "id"), ([{"id": "series", "label": "x"}, {"id": "series", "label": "y"}], "id"),
                              ([{"id": "authors", "label": "x"}], "id"), ([{"id": "series", "label": "<b>"}], "label"),
                              ([{"id": "series", "label": "x" * 31}], "label"), ([{"id": "series", "label": "x", "url": "/"}], "unknown field"), (["series"], "object")):
            got = self.bad(toggles)
            self.assertTrue(any(word in g for g in got), (toggles, got))

    def test_the_schema_and_capability(self):
        with tempfile.TemporaryDirectory() as d:
            plugins.write_schema(os.path.join(d, "s.json"))
            with open(os.path.join(d, "s.json"), encoding="utf-8") as f:
                fresh = json.load(f)
        here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "starboard", "plugin-manifest.schema.json")
        with open(here, encoding="utf-8") as f:
            self.assertEqual(json.load(f), fresh)
        self.assertEqual(fresh["properties"]["discover"]["properties"]["toggles"]["maxItems"], 3)
        self.assertEqual(plugin_capabilities.CAPABILITIES["discover-links"][1], "1.40")
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")[:2]), (1, 40))


class Answers(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        put(self.d, discover=WITH)

    def ask(self, answer, body):
        with mock.patch.object(pd, "_ask", return_value=answer) as m:
            out = pd.view(self.d, "abb-test", body)
        return out, m

    def test_the_page_lists_its_ticks(self):
        self.assertEqual(pd.pages(self.d)[0]["toggles"], [TICK])
        put(self.d, discover=GOOD)
        self.assertEqual(pd.pages(self.d)[0]["toggles"], [])

    def test_only_named_ticks_are_sent_and_not_twice(self):
        _, m = self.ask({"kind": "items", "items": []}, {"view": "newest", "toggles": ["series", "series", "evil", 3, None]})
        self.assertEqual(m.call_args[0][4]["toggles"], ["series"])
        _, m = self.ask({"kind": "items", "items": []}, {"view": "newest"})
        self.assertEqual(m.call_args[0][4]["toggles"], [])
        _, m = self.ask({"kind": "items", "items": []}, {"view": "newest", "toggles": "series"})
        self.assertEqual(m.call_args[0][4]["toggles"], [])

    def test_a_page_with_no_ticks_is_asked_as_before(self):
        put(self.d, discover=GOOD)
        _, m = self.ask({"kind": "items", "items": []}, {"view": "newest", "toggles": ["series"]})
        self.assertNotIn("toggles", m.call_args[0][4])

    def test_links_are_kept_only_when_they_open_a_declared_view_or_the_search(self):
        item = {"id": "1", "title": "T", "links": [
            {"label": "Ada Marsh", "view": "authors", "key": "Ada Marsh"}, {"label": "Series", "view": "series", "key": "x"},
            {"label": "Find", "view": "search", "q": "Ada"}, {"label": "Short", "view": "search", "q": "A"},
            {"label": "", "view": "authors", "key": "x"}, {"label": "Url", "view": "authors", "key": "k", "href": "https://evil.example"}, "junk",
            {"label": "L" * 50, "view": "authors", "key": "K" * 300}, {"label": "Five", "view": "authors", "key": "5"}, {"label": "Six", "view": "authors", "key": "6"}]}
        out, _ = self.ask({"kind": "items", "items": [item, {"id": "2", "title": "U"}]}, {"view": "newest"})
        links = out["items"][0]["links"]
        self.assertEqual(len(links), 4)
        self.assertEqual(links[0], {"label": "Ada Marsh", "view": "authors", "key": "Ada Marsh"})
        self.assertEqual(links[1], {"label": "Find", "view": "search", "q": "Ada"})
        self.assertEqual(links[2], {"label": "Url", "view": "authors", "key": "k"})
        self.assertEqual((len(links[3]["label"]), len(links[3]["key"])), (30, 200))
        self.assertEqual(out["items"][1]["links"], [])

    def test_search_links_need_a_page_with_search(self):
        put(self.d, discover={**WITH, "search": False})
        out, _ = self.ask({"kind": "items", "items": [{"id": "1", "title": "T", "links": [{"label": "Find", "view": "search", "q": "Ada"}]}]}, {"view": "newest"})
        self.assertEqual(out["items"][0]["links"], [])


if __name__ == "__main__":
    unittest.main()
