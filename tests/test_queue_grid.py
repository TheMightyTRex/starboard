"""The download queue is the design system's Rows with columns (DASH-793, the owner's choice D, 15 December 2026): the
bar is a column of the row, not a line under it. Checks the part is in the shared CSS, that the page builds the
table semantics and every column, and that the old rule that dropped the bar under the row is gone."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSS = (ROOT / "web/css/components.css").read_text()
JS = (ROOT / "web/js/downloads.js").read_text()
COMMON = (ROOT / "web/js/common.js").read_text()


class QueueGrid(unittest.TestCase):
    def test_part_is_in_the_shared_css(self):
        for cls in (".rows--grid", ".rows__head", ".row--grid", ".row__bar", ".row__done", ".row__state", ".row__facts"):
            self.assertIn(cls, CSS)
        self.assertIn("subgrid", CSS)

    def test_bar_is_not_dropped_under_the_row(self):
        self.assertIsNone(re.search(r"\.row \.progress\s*\{\s*grid-column:\s*1 / -1", CSS))

    def test_queue_builds_a_table_with_every_column(self):
        self.assertIn('class: "rows rows--grid", role: "table"', JS)
        self.assertIn('role: "columnheader"', JS)
        self.assertIn('class: "row row--grid row--opens dl-row", role: "row"', JS)
        for head in ("Name", "Progress", "Done", "Size", "Time left", "State"):
            self.assertIn(f'"{head}"', JS)

    def test_the_bar_is_still_updated_in_place(self):
        self.assertIn("setProgress(p.bar, item,", JS)
        self.assertIn("renderKeyed(", JS)

    def test_a_heading_row_survives_a_redraw(self):
        self.assertIn("a heading row (no key) stays first", COMMON)


if __name__ == "__main__":
    unittest.main()
