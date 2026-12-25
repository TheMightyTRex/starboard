"""Starboard's copies of the shared design system files must match the library (suggestion of 10 November 2026: 0.15.4
and 0.15.5 had changed the copies directly, and the next sync would have undone it). Change the library, then sync.
The copies are compared with the library at the commit in design-system.pin (DASH-898, tools/ds_pinned.py), not at
its main, so a design-system merge does not fail an open pull request. The library is found at STARBOARD_DESIGN_SYSTEM
or next to this checkout; without it (on GitHub) the check is skipped."""
import os
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
LIBRARY = pathlib.Path(os.environ.get("STARBOARD_DESIGN_SYSTEM") or os.path.expanduser("~/src/design-system"))


@unittest.skipUnless((LIBRARY / "tools" / "sync.py").exists(), "the design system library is not on this computer")
class CopiesMatchTest(unittest.TestCase):
    def test_every_copy_matches_the_library(self):
        done = subprocess.run(["python3", str(ROOT / "tools" / "ds_pinned.py")], capture_output=True, text=True, timeout=180)
        self.assertNotEqual(done.returncode, 2, done.stdout)
        differs = [line for line in done.stdout.splitlines() if line.startswith("differs") and str(ROOT) in line]
        self.assertEqual(differs, [], "Change these in the design system, then run its tools/sync.py: " + "; ".join(differs))

    def test_the_pin_names_a_whole_commit(self):
        commit = (ROOT / "design-system.pin").read_text().split()[0]
        self.assertRegex(commit, r"^[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
