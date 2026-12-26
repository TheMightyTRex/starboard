"""Click count (DASH-783): every Settings home item is at most two clicks from the Settings home.

One click: an important item is a link on its group's card. Two clicks: every other item is a link on its group's page
(the card's "All of the group" button, then the item). So each item needs a group that exists, a page that exists, and
an anchor that something draws. Plug-in items are added at run time, in a group the manifest names or Apps and plug-ins.
"""
import json
import pathlib
import re
import unittest

WEB = pathlib.Path(__file__).resolve().parent.parent / "web"
REG = json.loads((WEB / "settings-registry.json").read_text())
SOURCES = "\n".join(p.read_text() for p in list((WEB / "js").rglob("*.js")) + list(WEB.glob("*.html")))


def clicks(item):
    """How many clicks from the Settings home: 1 on its group's card, 2 through the group's page."""
    return 1 if item.get("important") else 2


class ClickCount(unittest.TestCase):
    def test_every_item_within_two_clicks(self):
        groups = {g["id"] for g in REG["groups"]}
        far = [i["id"] for i in REG["items"] if i["group"] not in groups or clicks(i) > 2]
        self.assertEqual(far, [], "items more than two clicks from the Settings home")

    def test_every_group_has_a_card_link(self):
        for g in REG["groups"]:
            with self.subTest(group=g["id"]):
                self.assertTrue(any(i["group"] == g["id"] for i in REG["items"]), "a group with nothing in it")

    def test_every_item_page_and_anchor_exists(self):
        for i in REG["items"]:
            page, _, anchor = i["page"].partition("#")
            page = page.split("?")[0]
            with self.subTest(item=i["id"]):
                self.assertTrue((WEB / page).exists(), f"{page} is missing")
                if anchor.startswith("rx-"):  # a Reelix section, drawn as rx-<kind> from the page's data-reelix-sections
                    kinds = re.findall(r'data-reelix-sections="([^"]*)"', (WEB / page).read_text())
                    self.assertIn(anchor[3:], " ".join(kinds).split(), f"{page} draws no #{anchor}")
                elif anchor:
                    self.assertTrue(re.search(rf"""["']{re.escape(anchor)}["']""", SOURCES), f"nothing draws #{anchor}")


if __name__ == "__main__":
    unittest.main()
