"""Changelog fragments (DASH-897): tools/changelog.py checks the files in changelog.d/ and joins them at release."""
import importlib.util
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("changelog_tool", ROOT / "tools" / "changelog.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

LOG = """# Changelog

## [Unreleased]

### Fixed
- **Old fix (DASH-1):** a line already here.

## [0.2.0] (1 December 2026)

### Added
- **Thing:** a line.

[Unreleased]: https://github.com/TheMightyTRex/starboard/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/TheMightyTRex/starboard/compare/v0.1.0...v0.2.0
"""


class FragmentsTest(unittest.TestCase):
    def test_the_fragments_in_this_checkout_are_well_formed(self):
        self.assertEqual(tool.read_fragments()[1], [])

    def test_a_wrong_type_or_a_loose_line_is_refused(self):
        for text in ("### Improved\n- **x:** y.\n", "- **x:** y.\n", "### Added\nplain text\n", "### Added\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                tool.parse_sections(text, "f")

    def test_release_joins_the_fragments_and_removes_them(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "changelog.d").mkdir()
            (root / "CHANGELOG.md").write_text(LOG)
            (root / "changelog.d" / "DASH-5.md").write_text("### Fixed\n- **Five (DASH-5):** five.\n")
            (root / "changelog.d" / "DASH-9.md").write_text("### Added\n- **Nine (DASH-9):** nine.\n  - a detail.\n")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t"], cwd=root, check=True)
            saved = tool.ROOT, tool.CHANGELOG, tool.FRAGMENTS
            tool.ROOT, tool.CHANGELOG, tool.FRAGMENTS = root, root / "CHANGELOG.md", root / "changelog.d"
            try:
                self.assertEqual(tool.release("0.3.0", "2 December 2026"), 0)
            finally:
                tool.ROOT, tool.CHANGELOG, tool.FRAGMENTS = saved
            text = (root / "CHANGELOG.md").read_text()
            self.assertIn("## [Unreleased]\n\n## [0.3.0] (2 December 2026)\n\n### Added\n- **Nine (DASH-9):** nine.\n  - a detail.\n\n"
                          "### Fixed\n- **Five (DASH-5):** five.\n- **Old fix (DASH-1):** a line already here.\n\n## [0.2.0]", text)
            self.assertIn("[Unreleased]: https://github.com/TheMightyTRex/starboard/compare/v0.3.0...HEAD\n"
                          "[0.3.0]: https://github.com/TheMightyTRex/starboard/compare/v0.2.0...v0.3.0\n", text)
            self.assertEqual(list((root / "changelog.d").glob("*.md")), [])


if __name__ == "__main__":
    unittest.main()
