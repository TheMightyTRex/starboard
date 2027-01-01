"""DASH-1027: Films > Coming up and TV > Coming up were one shared page, so Films showed TV shows and TV opened the Films menu.
Each now has its own page, filtered to its own app type, and sits in its own menu group."""
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("shell", os.path.join(ROOT, "starboard", "shell.py"))
shell = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shell)


def coming_up_page(group):
    items = next(i for k, _, _, its in shell.MENU if k == "library" for i in its if i[0] == group)
    return [p for p, label, _ in items[2] if label == "Coming up"]


class ComingUpMenu(unittest.TestCase):
    def test_each_group_has_its_own_coming_up_page(self):
        self.assertEqual(coming_up_page("Films"), ["upcoming-films.html"])
        self.assertEqual(coming_up_page("TV"), ["upcoming-tv.html"])

    def test_each_page_belongs_to_its_group_and_is_filtered_to_it(self):
        groups = [it[0] for k, _, _, its in shell.MENU if k == "library" for it in its]
        for group, page, kind in (("Films", "upcoming-films.html", "films"), ("TV", "upcoming-tv.html", "tv")):
            key, at = shell.PAGES[page]
            self.assertEqual((key, groups[at]), ("library", group))
            with open(os.path.join(ROOT, "web", page), encoding="utf-8") as f:
                self.assertIn(f'data-kind="{kind}"', f.read())

    def test_no_menu_page_is_shared_by_two_groups(self):
        seen = {}
        for k, _, _, its in shell.MENU:
            for label, _, pages in its:
                for p, _, _ in pages:
                    self.assertNotIn(p, seen, f"{p} is in {seen.get(p)} and {k}/{label}")
                    seen[p] = f"{k}/{label}"

    def test_the_page_script_filters_by_kind(self):
        with open(os.path.join(ROOT, "web", "js", "upcoming.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('films: "radarr", tv: "sonarr"', js)


if __name__ == "__main__":
    unittest.main()
