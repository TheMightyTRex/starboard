"""Settings groups with their sections as level 2 pages (DASH-389 to 391, owner, 13 November 2026): each page lists the
parts it shows, each part is drawn by the page's script, every page has help, and every old anchor for a part that
moved goes to a page that holds that part."""
import importlib.util
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")


def load_shell():
    spec = importlib.util.spec_from_file_location("apply_shell", os.path.join(ROOT, "tools", "apply_shell.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


SHELL = load_shell()
TITLES = {"Logs": "Logs and feedback", "Who can open": "Who can open the dashboard", "Radio": "Sources", "Add a show": "Add a show from a link", "Podcasts": "Your podcast library", "Lists": "Lists and Discover rows", "Performance": "Performance and pictures", "Hours": "Download hours"}  # tab name: page heading (DASH-595)
SCRIPTS = "".join(read(WEB, "js", name) for name in (*sorted(n for n in os.listdir(os.path.join(WEB, "js")) if n.startswith("settings-")),  # settings.js, split by page
                                                     "radio-settings.js", "library-settings.js"))


def level2(group):
    section = next(s for s in SHELL.MENU if s[0] == "settings")
    return next(pages for label, _, pages in section[3] if label == group)


def parts_of(page):
    m = re.search(r'data-parts="([^"]+)"', read(WEB, page))
    return m.group(1).split() if m else []


class SettingsMenusTest(unittest.TestCase):
    # Level 2 is the eight groups of the Settings home since DASH-779 (owner, 15 December 2026).
    WANT = {
        "Set up your server": ["General", "Your install", "Media folders"],
        "Find and download": ["Indexers", "Download apps", "VPN", "Usenet", "Quality", "Hours", "Speed limits", "Comics"],
        "Watch and listen": ["Media server", "Audiobooks", "Radio", "Add a show", "Podcasts", "Station logos", "Live TV", "Lists"],
        "Apps and plug-ins": ["Your apps", "Reelix", "Plug-ins", "Catalogue"],
        "People and access": ["People", "Who can open", "Password", "Sign-in methods", "API keys", "Connect an AI tool", "Sign out everywhere"],
        "Display and alerts": ["Appearance", "Alerts"],
        "Keep it healthy": ["Updates", "Backups", "Logs", "Performance"],
        "More settings and about": ["About", "Releases", "Reelix extras", "Media server extras"],
    }

    # The parts the old General, Downloads, Radio and Security pages showed. The way in to Indexers from General
    # (gn-idx) went when Indexers got its own page, and General's copy of Download hours (gn-dh) with its page.
    BEFORE = ["gn-name", "gn-cat", "gn-card", "gn-up", "gn-guide", "gn-logs", "gn-design", "gn-style", "gn-test", "gn-scroll",
              "pf-now", "pf-preset", "pf-bg", "pf-pages", "pf-pictures", "pf-danger", "dl-vpn", "dl-usenet", "dl-hours",
              "radio-sources", "radio-link", "radio-library", "radio-logos", "sc-who", "sc-pw", "sc-ses", "sc-keys", "ai-keys", "sc-danger"]

    def test_each_group_has_its_pages_on_the_level_2_menu(self):
        for group, labels in self.WANT.items():
            self.assertEqual([label for _, label, _ in level2(group)], labels, group)

    def test_each_page_lists_its_parts_and_the_script_draws_them(self):
        for group in self.WANT:
            seen = []
            for page, label, _ in level2(group):
                if not parts_of(page):  # a page of Reelix's settings (data-reelix-sections) or an app's own page
                    continue
                if page in ("settings-general-backup.html", "settings-general-alerts.html"):  # backup and logs: one page of panels, with its own check below (DASH-595); alerts: one page, every part shown (DASH-584)
                    continue
                parts = parts_of(page)
                self.assertIn(f"<h1>{TITLES.get(label, label)}</h1>", read(WEB, page))  # the tab's name is short; the page's heading is in full
                for part in parts:
                    if part.startswith("dr-"):  # Discover rows: a section per area in DISCOVER_AREAS (DASH-396)
                        self.assertIn(f'["{part[3:]}", ', SCRIPTS.split("const DISCOVER_AREAS = ", 1)[1].split("\n", 1)[0], part)
                        continue
                    self.assertTrue(re.search(rf'(section|dangerSection|downloadHoursSection)\(\s*"{re.escape(part)}"', SCRIPTS)
                                    or f'"{part}"' in SCRIPTS, f"{page}: no part {part} in the scripts")
                seen += parts
            self.assertEqual(len(seen), len(set(seen)), f"{group}: a part is on two pages")

    def test_every_page_has_help(self):
        for group in self.WANT:
            for page, _, _ in level2(group):
                self.assertIn(page, SHELL.HELP)
                path = SHELL.HELP[page][0].split("#")[0]
                self.assertTrue(os.path.isfile(os.path.join(ROOT, "docs", "help", path)), path)

    def test_every_part_the_one_page_used_to_show_is_on_a_page_of_the_group(self):
        # Every part the old pages showed is on a Settings page now.
        now = [p for group in self.WANT for page, _, _ in level2(group) for p in parts_of(page)]
        self.assertEqual(sorted(set(self.BEFORE) - set(now)), [], "parts on no page")

    def test_download_hours_is_one_shared_field(self):
        self.assertEqual(len(re.findall(r"^function downloadHoursSection\(", SCRIPTS, re.M)), 1)
        self.assertIn('downloadHoursSection("dl-hours")', SCRIPTS)
        self.assertNotIn("Change download hours", SCRIPTS, "Downloads shows the field itself, not a link to General")
        self.assertEqual(SCRIPTS.count('"dh-on-l"'), 2, "one switch, defined once, labelled once")

    def test_appearance_replaces_style(self):
        labels = [label for _, label, _ in level2("Display and alerts")]
        self.assertIn("Appearance", labels)
        self.assertNotIn("Style", labels)
        self.assertIn('"gn-access", "Accessibility"', SCRIPTS)


class DiscoverRowsPageTest(unittest.TestCase):
    """DASH-396 (owner, 13 November 2026: "might need a separate section for each in the settings"): Discover rows is
    its own level 2 page under General with one section per area, in the Discover menu's order; each Discover page's
    Change these rows opens its own area's section; old addresses go there."""

    AREAS = ["films", "tv", "music", "radio", "books", "audiobooks"]

    def test_one_section_per_area_in_the_discover_menu_order(self):
        self.assertIn(" ".join(f"dr-{a}" for a in self.AREAS), read(WEB, "settings-general-lists.html"))
        order = [p[0][0].replace("discover-", "").replace(".html", "") for label, _, p in
                 next(s for s in SHELL.MENU if any(pg[0] == "discover-films.html" for _, _, pages in s[3] for pg in pages))[3]
                 if p[0][0].replace("discover-", "").replace(".html", "") in self.AREAS]
        self.assertEqual(order, self.AREAS)
        self.assertNotIn('id="discover-rows"', read(WEB, "settings-general-lists.html"))

    def test_each_discover_page_opens_its_own_section(self):
        for area in self.AREAS:
            self.assertIn(f'href="/settings-general-lists.html#dr-{area}">Change these rows', read(WEB, f"discover-{area}.html"))


if __name__ == "__main__":
    unittest.main()


class BackupLogsTabTest(unittest.TestCase):
    """DASH-595 (owner, 26 November 2026): Backup and restore and Logs and feedback are one tab, Settings, General,
    Backup/Logs. Nothing is lost, every old address answers 301, and the tab names stay short."""

    PAGE = "settings-general-backup.html"

    def test_backups_and_restore_on_one_page_logs_on_their_own(self):
        """DASH-780 (owner's decision 5, 15 December 2026): Restore is with Backups; Logs and feedback is its own page."""
        html = read(WEB, self.PAGE)
        for part in ("bk-when-h", "bk-full-h", "bk-copies-h", "bk-sb-h", "bk-server-h", "rs-copies-h", "rs-back-h"):
            self.assertIn(f'id="{part}"', html)
        self.assertEqual(parts_of(self.PAGE), [])
        self.assertEqual(parts_of("settings-logs.html"), ["gn-logs", "gn-test", "gn-logdel"])
        for script in ("settings-core.js", "system-backup.js", "backup-places.js", "cloud-wizard.js", "reelix-system.js"):
            self.assertIn(f'/js/{script}"', html)
        self.assertEqual(html.count("<h1>"), 1)
        self.assertIn("<h1>Backups</h1>", html)

    def test_the_topics_are_tabs_not_a_list_of_links(self):
        """DASH-635 (owner, 28 November 2026): 'The on this page should be separate tabs as standard.' The page has no
        On this page list; each topic is a section that the page topics script makes a tab, in the order people do
        things, and the old anchors still name something inside the right tab."""
        html = read(WEB, self.PAGE)
        self.assertNotIn("On this page", html)
        self.assertNotIn("page-links", html)
        headings = re.findall(r'<h2 id="(bk-[a-z]+-h)">([^<]+)</h2>', html)
        self.assertEqual([h for _, h in headings], ["When backups are made", "Where backups go", "Settings only", "The whole server"])
        self.assertRegex(html, r'(?s)id="bk-server-h".*id="rs-copies-h".*id="rs-back-h"')  # Restore after them (DASH-780)
        # Full without media sits inside The whole server, so its old address (bk-full-h) opens that tab.
        self.assertRegex(html, r'(?s)id="bk-server-h".*id="bk-full-h"')
        # Logs and Send feedback come after them, drawn by settings-general.js; Delete all logs is a card inside Logs.
        self.assertRegex(SCRIPTS, r'topicGroup\("gn-logs", "Logs"')
        self.assertRegex(SCRIPTS, r'dangerCard\("gn-logdel", "Delete all logs"')
        self.assertRegex(SCRIPTS, r'id: "logs"')
        self.assertRegex(SCRIPTS, r'id: "testing"')
        self.assertRegex(SCRIPTS, r'id: "delete-logs"')
        for old in ("backup-when", "bk-when-h", "bk-copies-h", "bk-sb-h", "bk-server-h", "bk-full-h"):
            self.assertIn(f'id="{old}"', html)

    def test_the_old_pages_are_gone_and_their_addresses_move(self):
        server = load_server()
        for old, new in (("system-backup.html", self.PAGE), ("settings-general-logs.html", "settings-logs.html")):  # Logs: DASH-780
            self.assertFalse(os.path.exists(os.path.join(WEB, old)), old)
            self.assertEqual(server.MOVED_PAGES.get("/" + old), "/" + new)
        # Every address that moved ends on a page that exists (no chain of moves, none to a missing page).
        for old, new in server.MOVED_PAGES.items():
            self.assertTrue(os.path.isfile(os.path.join(WEB, new.lstrip("/").split("?")[0].split("#")[0])), f"{old} moves to a missing page {new}")
            self.assertNotIn(new.split("?")[0].split("#")[0], server.MOVED_PAGES, f"{old} moves to {new}, which moved again")

    def test_pages_that_moved_in_earlier_work_answer_301_too(self):
        server = load_server()
        want = {"/settings-alerts.html": "/settings-general-alerts.html", "/settings-performance.html": "/settings-general-performance.html",
                "/settings-performance-pictures.html": "/settings-general-performance.html#pf-pictures-h", "/settings-media-server.html": "/settings-jellyfin.html",
                "/wanted.html": "/wanted-films.html", "/wanted-quality.html": "/wanted-films.html?list=cutoff", "/discover-trending.html": "/discover-films.html"}
        for old, new in want.items():
            self.assertEqual(server.MOVED_PAGES.get(old), new, old)
            self.assertFalse(os.path.exists(os.path.join(WEB, old.lstrip("/"))), old)

    def test_logs_and_delete_all_logs_are_not_hidden_under_more_settings(self):
        advanced = SCRIPTS.split("const ADVANCED_SECTIONS = new Set([", 1)[1].split("]);", 1)[0]
        self.assertNotIn('"gn-logs"', advanced)
        self.assertNotIn('"gn-logdel"', advanced)

    def test_the_busiest_groups_tab_names_are_short(self):
        for group in ("Find and download", "Watch and listen"):
            labels = [label for _, label, _ in level2(group)]
            self.assertLessEqual(sum(len(label) for label in labels), 75, labels)
            self.assertTrue(all(len(label) <= 15 for label in labels), labels)


def load_server():
    import sys
    sys.path.insert(0, ROOT)
    from starboard import server
    return server
