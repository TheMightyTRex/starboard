"""Store links (DASH-761): a plug-in's page in the Stallboard store, and no link at all when it has no listing."""
import json
import os
import unittest

from starboard import plugins_admin as pa

HOME = "https://themightytrex.github.io/stallboard/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class StoreLinks(unittest.TestCase):
    def setUp(self):
        self._kept = dict(pa._catalogues)

    def tearDown(self):
        pa._catalogues.clear()
        pa._catalogues.update(self._kept)

    def test_listed_plugin_links_to_its_page(self):
        self.assertEqual(pa.store_url("tdarr", "TheMightyTRexUK"), f"{HOME}plugins/tdarr.html")
        self.assertEqual(pa.store_url("tdarr"), f"{HOME}plugins/tdarr.html")  # no maker known: still its own listing

    def test_unlisted_plugin_has_no_link(self):
        self.assertEqual(pa.store_url("network-check", "TheMightyTRexUK"), "")
        self.assertEqual(pa.store_url("../etc", ""), "")

    def test_another_makers_plugin_with_a_listed_id_has_no_link(self):
        self.assertEqual(pa.store_url("tdarr", "Someone Else"), "")

    def test_every_plugin_in_the_shipped_catalogue_is_listed(self):
        with open(os.path.join(ROOT, "plugins", "catalogue.json"), encoding="utf-8") as f:
            ids = [p["id"] for p in json.load(f)["plugins"]]
        self.assertEqual([i for i in ids if not pa.store_url(i, "TheMightyTRexUK")], [])

    def test_the_listed_ids_match_the_recorded_store_catalogue(self):
        with open(os.path.join(ROOT, "tests", "fixtures", "stallboard-catalogue.json"), encoding="utf-8") as f:
            ids = {p["id"] for p in json.load(f)["plugins"]}
        self.assertTrue(ids <= pa.STORE_LISTED, ids - pa.STORE_LISTED)

    def test_a_newer_listing_in_a_catalogue_already_read_gets_a_link(self):
        self.assertEqual(pa.store_url("brand-new", "Jo Maker"), "")
        pa._catalogues[pa.BUILTIN_SOURCES[0]["url"]] = {"items": [{"id": "brand-new", "author": "Jo Maker"}], "at": 0, "name": "Stallboard", "error": ""}
        self.assertEqual(pa.store_url("brand-new", "Jo Maker"), f"{HOME}plugins/brand-new.html")
        self.assertEqual(pa.store_url("brand-new", "Another"), "")

    def test_the_pages_carry_the_links(self):
        def read(name):
            with open(os.path.join(ROOT, "web", "js", name), encoding="utf-8") as f:
                return f.read()
        self.assertIn('"Store page"', read("plugins.js"))
        self.assertIn("storeLink(p)", read("plugin-updates.js"))
        self.assertIn('"Plug-in store"', read("common.js"))
        self.assertIn(HOME, read("common.js"))


if __name__ == "__main__":
    unittest.main()
