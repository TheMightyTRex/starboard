"""The dashboard's saved layout and cards (DASH-239)."""
import unittest

from starboard import config


class Dashboard(unittest.TestCase):
    def test_layouts_and_cards_are_checked(self):
        self.assertEqual(config.clean_dashboard({"layout": "watch", "cards": None}), {"layout": "watch", "cards": None})
        out = config.clean_dashboard({"layout": "compact", "cards": [{"id": "vpn", "size": "small", "extra": 1}]})
        self.assertEqual(out["cards"], [{"id": "vpn", "size": "small"}])
        for bad in ({"layout": "grid"}, {"layout": "glance", "cards": [{"id": "weather", "size": "small"}]},
                    {"layout": "glance", "cards": [{"id": "vpn", "size": "small"}, {"id": "vpn", "size": "half"}]},
                    {"layout": "glance", "cards": [{"id": "vpn", "size": "huge"}]}):
            with self.assertRaises(config.ConfigError):
                config.clean_dashboard(bad)

    def test_the_dashboard_list_matches_the_page(self):
        import pathlib
        import re
        js = (pathlib.Path(__file__).resolve().parent.parent / "web" / "js" / "dashboard.js").read_text(encoding="utf-8")
        titles = set(re.findall(r"(\w+): \"", js.split("const CARD_TITLES = {")[1].split("};")[0]))
        self.assertEqual(titles, set(config.DASHBOARD_CARDS))

    def test_every_built_in_card_has_its_band(self):
        """DASH-442: one table gives every built-in card its logo; the own icons are in the design system's sprite."""
        import pathlib
        import re
        root = pathlib.Path(__file__).resolve().parent.parent
        js = (root / "web" / "js" / "dashboard.js").read_text(encoding="utf-8")
        table = js.split("const CARD_BAND = {")[1].split("};")[0]
        rows = dict(re.findall(r"^\s*(\w+): (\{.*\}),$", table, re.M))
        self.assertEqual(set(rows), set(config.DASHBOARD_CARDS))
        sprite = (root / "web" / "icons" / "sprite.svg").read_text(encoding="utf-8")
        apps = set(config.SERVICE_TYPES) | {"reelix"}
        for card, row in rows.items():
            own = re.search(r'own: "([a-z0-9-]+)"', row)
            self.assertTrue(own and f'id="i-{own.group(1)}"' in sprite, card)
            for app in re.findall(r'"([a-z]+)"', (re.search(r"apps: (\[[^\]]*\]|ARR_APPS)", row) or [None, "[]"])[1]):
                self.assertIn(app, apps, card)
        self.assertNotIn("headChip(", js)  # every state chip is in the band now


    def test_system_load_uses_the_figures_the_server_gives(self):
        """DASH-679: the card said "0 B of 31.0 GB" for memory. /api/system gives the memory total and what is available
        (MemTotal and MemAvailable), never what is used, and the card read `memory.used`, so it formatted undefined.
        The used figure has to be worked out from the two the server gives, in both cards."""
        import pathlib
        import re
        from starboard import sysinfo
        memory = sysinfo.snapshot([])["memory"]
        self.assertEqual(set(memory), {"total", "available"})  # no "used": if the server adds it, this test says so
        js = (pathlib.Path(__file__).resolve().parent.parent / "web" / "js" / "dashboard.js").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\b(mem|memory)\??\.used\b", js), "a card reads a memory.used the server never sends")
        used = js.split("function memoryUsed(mem) {")[1].split("\n}")[0]
        self.assertIn("mem.total - mem.available", used)
        self.assertIn("return null", used)  # unreadable memory says "Not reported", never "0 B"

    def test_the_graphs_card_is_the_default_and_the_text_card_stays(self):
        """DASH-679: System load as graphs is the layouts' own card; System load as text is a separate card; saved
        layouts that hold the text card (id "load") still save and load, so nobody loses a card."""
        import pathlib
        import re
        js = (pathlib.Path(__file__).resolve().parent.parent / "web" / "js" / "dashboard.js").read_text(encoding="utf-8")
        own = js.split("const LAYOUTS = {")[1].split("};\nconst SIZES")[0]
        self.assertIn('"loadgraphs"', own)
        self.assertNotIn('"load"', own)  # no layout's own cards hold the text card
        self.assertIn("loadgraphs", config.DASHBOARD_CARDS)
        self.assertIn("load", config.DASHBOARD_CARDS)
        saved = [{"id": "disk", "size": "small"}, {"id": "load", "size": "small"}]
        self.assertEqual(config.clean_dashboard({"layout": "glance", "cards": saved})["cards"], saved)
        both = saved + [{"id": "loadgraphs", "size": "half"}]
        self.assertEqual(config.clean_dashboard({"layout": "glance", "cards": both})["cards"], both)
        titles = dict(re.findall(r"(\w+): \"([^\"]+)\"", js.split("const CARD_TITLES = {")[1].split("};")[0]))
        self.assertNotEqual(titles["load"], titles["loadgraphs"])  # two cards, two names in Add a card

    def test_a_saved_text_system_load_becomes_the_graphs_card_once(self):
        """DASH-679 (owner, 30 November 2026): saved layouts with the text card get the graphs card in its place, once;
        a layout with both is left alone; the text card is still a card people can add afterwards."""
        import json
        import os
        import tempfile
        from starboard.config import Config, move_load_to_graphs
        data = {"dashboard": {"layout": "glance", "cards": [{"id": "disk", "size": "small"}, {"id": "load", "size": "half"}]}}
        out = move_load_to_graphs(data)
        self.assertEqual(out["dashboard"]["cards"], [{"id": "disk", "size": "small"}, {"id": "loadgraphs", "size": "half"}])
        both = {"dashboard": {"cards": [{"id": "load", "size": "small"}, {"id": "loadgraphs", "size": "small"}]}}
        self.assertEqual([c["id"] for c in move_load_to_graphs(both)["dashboard"]["cards"]], ["load", "loadgraphs"])
        self.assertEqual(move_load_to_graphs({"dashboard": {"layout": "glance", "cards": None}})["dashboard"]["cards"], None)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "config.json")
            Config(d)  # a new install
            with open(path, encoding="utf-8") as f:
                saved = json.load(f)
            self.assertTrue(saved["dashboard_load_graphs"])
            saved["dashboard"] = {"layout": "glance", "cards": [{"id": "load", "size": "small"}]}
            del saved["dashboard_load_graphs"]  # a settings file from before this change
            with open(path, "w", encoding="utf-8") as f:
                json.dump(saved, f)
            self.assertEqual(Config(d).data["dashboard"]["cards"], [{"id": "loadgraphs", "size": "small"}])
            with open(path, encoding="utf-8") as f:
                saved = json.load(f)
            saved["dashboard"]["cards"] = [{"id": "load", "size": "small"}]  # added again by hand afterwards
            with open(path, "w", encoding="utf-8") as f:
                json.dump(saved, f)
            self.assertEqual(Config(d).data["dashboard"]["cards"], [{"id": "load", "size": "small"}])

    def test_network_and_disk_graph_cards_are_optional(self):
        import pathlib
        js = (pathlib.Path(__file__).resolve().parent.parent / "web" / "js" / "dashboard.js").read_text(encoding="utf-8")
        own = js.split("const LAYOUTS = {")[1].split("};\nconst SIZES")[0]
        for card in ("loadnetwork", "loaddisk"):
            self.assertIn(card, config.DASHBOARD_CARDS)
            self.assertNotIn(f'"{card}"', own)  # off by default


if __name__ == "__main__":
    unittest.main()
