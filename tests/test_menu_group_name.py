"""A side menu group's spoken name counts its pages in plain English (DASH-833)."""

import unittest

from starboard import shell


class MenuGroupNameTest(unittest.TestCase):
    def test_one_page_is_singular_and_the_dot_holds_no_number(self):
        one = shell.side_group("home", "Home", "house", [("Dashboard", "house", [("dashboard.html", "Dashboard")])], "x", 0, "")
        self.assertIn('<span data-side-nav-pages>1</span> <span data-side-nav-unit>page</span>', one)
        self.assertIn('<span class="side-nav__count" aria-hidden="true"></span>', one)

    def test_several_pages_are_plural(self):
        items = [(n, "house", [(f"{n}.html", n)]) for n in ("A", "B")]
        two = shell.side_group("g", "Group", "house", items, "x", 0, "")
        self.assertIn('<span data-side-nav-pages>2</span> <span data-side-nav-unit>pages</span>', two)


if __name__ == "__main__":
    unittest.main()
