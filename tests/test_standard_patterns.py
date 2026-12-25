"""One standard for each common pattern (DASH-601, Starboard patterns audit, 25 December 2026).

Each pattern below has one shared builder; a page script never builds its own copy. The library's (components.js,
synced from the design system) and Starboard's (common.js) builders are the only places the markup is written."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
LIBRARY = {"components.js", "snaglist.js"}


def scripts(skip=()):
    for p in sorted((WEB / "js").glob("*.js")):
        if p.name not in LIBRARY and p.name not in skip:
            yield p.name, p.read_text()


def found(pattern, skip=()):
    rx = re.compile(pattern)
    return sorted(f"{name}:{n}" for name, text in scripts(skip) for n, line in enumerate(text.splitlines(), 1) if rx.search(line))


class OneStandard(unittest.TestCase):
    def test_dates_and_times_through_format_when(self):
        # Any toLocaleDateString or toLocaleTimeString, and toLocaleString with date or time options.
        self.assertEqual(found(r"toLocale(Date|Time)String\(|toLocaleString\([^)]*(hour|day|month|weekday|year|dateStyle|timeStyle)"), [])

    def test_no_plain_loading_text(self):
        self.assertEqual(found(r"Loading(…|\.\.\.)"), [])
        pages = sorted(p.name for p in WEB.glob("*.html") if re.search(r">Loading(…|\.\.\.)<", p.read_text()))
        self.assertEqual(pages, [])

    def test_progress_bars_through_the_builder(self):
        self.assertEqual(found(r'class: `?"?progress\b|"progressbar"'), [])

    def test_empty_states_through_empty_state(self):
        self.assertEqual(found(r'class: "empty"', skip={"common.js"}), [])

    def test_filters_through_segmented_filter(self):
        self.assertEqual(found(r'class: "segmented"', skip={"common.js"}), [])

    def test_check_now_through_the_builder(self):
        self.assertEqual(found(r'text: "Check now"|"refresh-cw"\), "Check now"|"Check now"\)'), [])
        self.assertEqual(found(r"checked at \$\{"), [])

    def test_one_display_template(self):
        from starboard import shell
        for page in ("login.html", "setup.html"):
            text = (WEB / page).read_text()
            self.assertNotIn('id="display-panel"', text, page)
            self.assertIn(shell.DISPLAY_MARKER, text, page)
        self.assertIn('<template id="display-panel">', shell.DISPLAY_PANEL)

    def test_library_builders_are_synced(self):
        text = (WEB / "js/components.js").read_text()
        for name in ("function formatWhen(", "function checkNow(", "const checkedLine", "function progress(", "function wait("):
            self.assertIn(name, text)


if __name__ == "__main__":
    unittest.main()
