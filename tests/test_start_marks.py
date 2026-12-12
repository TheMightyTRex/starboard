"""Start-up jobs load their module only when they left a file to carry on from (DASH-749)."""
import os
import subprocess
import sys
import tempfile
import unittest

from starboard import bring_in, full_backup, self_update, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Marks(unittest.TestCase):
    def test_names_match_the_modules(self):
        self.assertEqual(server.START_MARKS["bring_in"], (f"{bring_in.STATE}/job.json",))
        self.assertEqual(server.START_MARKS["self_update"], (self_update.STATE,))
        self.assertEqual(server.START_MARKS["full_backup"], (full_backup.STATUS, full_backup.RESTORE_STATUS))

    def test_a_file_left_is_found(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(any(server._left(d, job) for job in server.START_MARKS))
            bring_in._say(d, state="running")
            self.assertTrue(server._left(d, "bring_in"))
            with open(os.path.join(d, self_update.STATE), "w") as f:
                f.write("{}")
            self.assertTrue(server._left(d, "self_update"))
            with open(os.path.join(d, full_backup.RESTORE_STATUS), "w") as f:
                f.write("{}")
            self.assertTrue(server._left(d, "full_backup"))

    def test_bare_start_does_not_load_them(self):
        code = ("import sys, tempfile; from starboard import server; d = tempfile.mkdtemp(); "
                "names = ('bring_in', 'self_update', 'full_backup', 'cloud_connect', 'livetv_move'); "
                "print(','.join(n for n in names if 'starboard.' + n in sys.modules))")
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(out.stdout.strip(), "", out.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
