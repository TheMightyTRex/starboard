"""What is new on Settings, Updates after an update (DASH-1039) opens the installed version's notes in a slide-out.
It used to be a link to upgrade.html, which showed nothing of what changed."""
import pathlib
import unittest

from starboard import releases

ROOT = pathlib.Path(__file__).resolve().parents[1]


class WhatsNewAfterUpdateTest(unittest.TestCase):
    def setUp(self):
        self.js = (ROOT / "web/js/settings-setup.js").read_text(encoding="utf-8")
        self.common = (ROOT / "web/js/common.js").read_text(encoding="utf-8")

    def test_the_result_button_is_not_a_link_to_the_upgrade_guide(self):
        self.assertNotIn('href: "/upgrade.html" }, "What is new"', self.js)
        self.assertIn('openReleaseNotes(e.currentTarget, { installed: true })', self.js)

    def test_the_button_announces_a_dialog(self):
        self.assertIn('"aria-haspopup": "dialog"', self.js.split("DASH-1039")[1][:400])

    def test_the_slide_out_puts_the_installed_release_first(self):
        self.assertIn("async function openReleaseNotes(opener, { installed = false } = {})", self.common)
        self.assertIn("rel.version === r.current", self.common)

    def test_the_notes_exist_for_the_newest_release(self):
        newest = releases.RELEASES[-1]
        self.assertTrue(any(newest.get(k) for k in ("added", "changed", "fixed", "security")))
        self.assertTrue(newest["settings"])


if __name__ == "__main__":
    unittest.main()
