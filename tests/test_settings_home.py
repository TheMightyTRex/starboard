"""The Settings home, its registry and the breadcrumbs (DASH-777, DASH-778)."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from starboard import shell  # noqa: E402

WEB = os.path.join(ROOT, "web")
REG = json.load(open(os.path.join(WEB, "settings-registry.json"), encoding="utf-8"))
HOME_PAGES = ("settings-home.html", "settings-group.html")


class Registry(unittest.TestCase):
    def test_eight_groups_in_the_wizards_order(self):
        self.assertEqual([g["id"] for g in REG["groups"]],
                         ["setup", "find", "watch", "apps", "people", "look", "health", "adv"])
        self.assertEqual(len({g["title"] for g in REG["groups"]}), 8)

    def test_every_item_has_a_group_a_page_that_exists_and_a_fixed_name(self):
        groups = {g["id"] for g in REG["groups"]}
        ids = [i["id"] for i in REG["items"]]
        self.assertEqual(len(ids), len(set(ids)), "item ids are unique")
        for i in REG["items"]:
            self.assertIn(i["group"], groups, i["id"])
            self.assertTrue(os.path.isfile(os.path.join(WEB, i["page"].split("#")[0])), i["page"])
            self.assertTrue(i["title"].strip() and not i["title"].endswith("."), i["id"])
            self.assertTrue(i["owner"], i["id"])

    def test_every_group_has_items_and_important_items_for_its_card(self):
        for g in REG["groups"]:
            mine = [i for i in REG["items"] if i["group"] == g["id"]]
            self.assertTrue(mine, g["id"])
        for g in REG["groups"][:-1]:
            self.assertTrue([i for i in REG["items"] if i["group"] == g["id"] and i["important"]], f"{g['id']} has no card items")

    def test_old_addresses_keep_working(self):
        # every earlier Settings page is still a page of the Settings section, or its address opens the new place
        from starboard import server
        self.assertEqual(server.MOVED_PAGES["/settings-general-hours.html"], "/settings-downloads-hours.html")
        # DASH-780: one Updates page with tabs, and Restore on Backups
        self.assertEqual(server.MOVED_PAGES["/apps-updates.html"], "/settings-updates.html#up-apps")
        self.assertEqual(server.MOVED_PAGES["/settings-updates-plugins.html"], "/settings-updates.html#up-plugins")
        self.assertEqual(server.MOVED_PAGES["/settings-restore.html"], "/settings-general-backup.html#rs-copies-h")
        for page in ("settings-general.html", "settings.html", "settings-reelix.html", "settings-jellyfin.html",
                     "settings-downloads-hours.html", "settings-security.html", "settings-updates.html",
                     "settings-plugins.html", "settings-radio.html", "settings-people.html", "setup-guide.html", "copy-settings.html"):
            self.assertEqual(shell.PAGES[page][0], "settings", page)

    def test_every_settings_page_has_a_group_for_its_breadcrumbs(self):
        groups = {g["id"] for g in REG["groups"]}
        for page, (key, _) in shell.PAGES.items():
            if key != "settings" or page in HOME_PAGES:
                continue
            self.assertIn(page, REG["pages"], f"{page} is not in the registry's pages")
            self.assertIn(REG["pages"][page][0], groups, page)
        for page in REG["pages"]:
            self.assertIn(page, shell.PAGES, page)


class Menu(unittest.TestCase):
    def test_settings_opens_the_home_and_level_2_is_the_eight_groups(self):
        settings = next(s for s in shell.MENU if s[0] == "settings")
        self.assertEqual(settings[3][0][2][0][0], "settings-home.html")
        self.assertEqual([lvl[0] for lvl in settings[3][1:]], [g["title"] for g in REG["groups"]])  # DASH-779
        for n, (_label, _icon, pages) in enumerate(settings[3][1:]):  # each page sits in its registry group
            for page, _l, _i in pages:
                self.assertEqual(REG["pages"][page][0], REG["groups"][n]["id"], page)
        self.assertIn('href="/settings-home.html" aria-current="page"', shell.shell("settings-home.html"))

    def test_the_group_page_shows_the_home_tab_as_current(self):
        self.assertEqual(shell.PAGES["settings-group.html"], shell.PAGES["settings-home.html"])
        for page in HOME_PAGES:
            self.assertIn(page, shell.HELP)


class Breadcrumbs(unittest.TestCase):
    def crumbs(self, page):
        html = shell.shell(page)
        m = re.search(r'<nav class="breadcrumbs crumbs" aria-label="Breadcrumb"><ol>(.*?)</ol></nav>', html)
        self.assertTrue(m, page)
        return re.findall(r"<li(?: aria-current=\"page\")?>(?:<a href=\"([^\"]*)\">)?([^<]*)", m.group(1))

    def test_three_levels_on_an_item_page(self):
        self.assertEqual(self.crumbs("settings-downloads.html"),
                         [("/settings-home.html", "Settings"), ("/settings-group.html?group=find", "Find and download"), ("", "VPN")])

    def test_the_home_and_group_page(self):
        self.assertEqual(self.crumbs("settings-home.html"), [("", "Settings")])
        self.assertEqual(self.crumbs("settings-group.html")[0], ("/settings-home.html", "Settings"))

    def test_only_settings_pages_have_them(self):
        for page in ("dashboard.html", "system.html", "library-tv.html"):
            self.assertNotIn("breadcrumbs", shell.shell(page), page)

    def test_the_last_crumb_is_the_current_page_and_not_a_link(self):
        for page in REG["pages"]:
            html = shell.shell(page)
            self.assertEqual(html.count('aria-current="page"></a>'), 0)
            self.assertRegex(html, r'<li aria-current="page">[^<]+</li></ol></nav>')


class Pages(unittest.TestCase):
    def test_the_trail_is_hidden_inside_a_slide_out(self):
        css = open(os.path.join(WEB, "css", "app.css"), encoding="utf-8").read()
        self.assertRegex(css, r"\.in-panel \.crumbs[^{]*\{ display: none; \}")

    def test_the_home_has_what_its_script_fills(self):
        js = open(os.path.join(WEB, "js", "settings-home.js"), encoding="utf-8").read()
        for name in HOME_PAGES:
            html = open(os.path.join(WEB, name), encoding="utf-8").read()
            for id_ in ("home-tree", "home-main", "home-q", "home-count", "home-search", "home-body"):
                self.assertIn(f'id="{id_}"', html, f"{name} {id_}")
                self.assertIn(id_, js)
            self.assertIn("settings-home.js", html)
            self.assertIn('role="search"', html)
            self.assertRegex(html, r'<p class="small muted" id="home-count" role="status" aria-live="polite">')

    def test_no_banned_words_in_the_text_it_adds(self):
        js = open(os.path.join(WEB, "js", "settings-home.js"), encoding="utf-8").read()
        text = " ".join(re.findall(r'"([^"]{12,})"', js)) + json.dumps(REG)
        for word in ("See ", "Look ", "—", "don't", "can't", "isn't"):
            self.assertNotIn(word, text, word)


if __name__ == "__main__":
    unittest.main()
