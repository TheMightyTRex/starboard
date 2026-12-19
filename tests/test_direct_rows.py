"""Downloads, From a link (DASH-802): the links queue is the design system's rows with columns, as the download queue
is (DASH-793), so each row has the shared progress bar and every bar starts and ends in the same place."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "web/js/direct.js").read_text()


class DirectRows(unittest.TestCase):
    def test_the_queue_is_rows_with_columns(self):
        self.assertIn('list.className = "rows rows--grid"', JS)
        self.assertIn('list.setAttribute("role", "table")', JS)
        self.assertIn('"aria-labelledby", "dl-queue-h"', JS)
        self.assertIn('role: "columnheader"', JS)
        self.assertIn('class: "row row--grid", role: "row"', JS)
        for head in ("Link", "Progress", "Done", "State"):
            self.assertIn(f'"{head}"', JS)

    def test_each_row_uses_the_shared_bar(self):
        self.assertIn("SharedComponents.progress(", JS)
        self.assertIn("SharedComponents.setProgress(bar,", JS)
        self.assertNotIn('class: "progress"', JS)


if __name__ == "__main__":
    unittest.main()
