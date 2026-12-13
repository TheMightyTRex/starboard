"""Jellyfin's own parts live in starboard/mediaservers/jellyfin/ (DASH-565) and load only when something asks (no memory cost)."""
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOVED = ("jellyfin_plugins", "jellyfin_metadata", "jellyfin_play", "transcode_check", "watched")


class JellyfinPackageTest(unittest.TestCase):
    def test_the_old_modules_are_gone_and_the_new_ones_are_there(self):
        for name in MOVED:
            self.assertFalse((ROOT / "starboard" / f"{name}.py").exists(), name)
        for name in ("plugins", "metadata", "play", "transcode_check", "watched"):
            self.assertTrue((ROOT / "starboard" / "mediaservers" / "jellyfin" / f"{name}.py").exists(), name)

    def test_starting_the_server_loads_none_of_them(self):
        code = ("import sys; import starboard.server, starboard.library, starboard.auto_updates; "
                "print(sorted(m for m in sys.modules if m.startswith('starboard.mediaservers.jellyfin.')))")
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, "[]")


if __name__ == "__main__":
    unittest.main()
