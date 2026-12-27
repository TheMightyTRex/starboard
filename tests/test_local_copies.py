"""No new local copy of a design system part (DASH-703; design system DESIGN-SYSTEM.md, "Use the part").
tools/check_local_copies.py comes from the design system with sync.py. It compares Starboard's own style sheets and
scripts with the library copies here, against the ratchet baseline tools/local-copies-baseline.txt: a new finding
fails, and so does a baseline line that no longer matches (remove it with the fix: check_local_copies.py --shrink)."""
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class LocalCopiesTest(unittest.TestCase):
    def test_no_new_local_copies(self):
        done = subprocess.run([sys.executable, str(ROOT / "tools" / "check_local_copies.py"), "--root", str(ROOT)],
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stdout)
