"""What Starboard controls (DASH-869): the help topic is made from Starboard's own lists, so it cannot drift.

Fails when an app in stack.APPS, an app adapter, a settings page, an app operation or a plug-in has no place on the
page, or when docs/help/topics/what-starboard-controls.md is not what tools/controls_page.py makes. To put it right,
add the entry to tools/controls.json and run `python3 tools/controls_page.py`.
"""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("controls_page", ROOT / "tools" / "controls_page.py")
controls_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controls_page)


class ControlsPage(unittest.TestCase):
    def test_every_registry_entry_has_a_place(self):
        self.assertEqual(controls_page.missing(), [])

    def test_the_page_is_up_to_date(self):
        self.assertEqual(controls_page.PAGE.read_text(), controls_page.markdown(),
                         "run python3 tools/controls_page.py")

    def test_a_new_app_is_found(self):
        from starboard import stack
        stack.APPS["made-up-app"] = {"name": "Made up"}
        try:
            self.assertIn("stack.APPS has made-up-app, missing from tools/controls.json apps", controls_page.missing())
        finally:
            del stack.APPS["made-up-app"]

    def test_a_new_plugin_is_found(self):
        import json
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            json.dump({"plugins": [{"id": "made-up-plugin"}]}, f)
            f.flush()
            self.assertIn("the plug-in made-up-plugin is missing from tools/controls.json plugins", controls_page.missing(f.name))

    def test_every_media_server_row_is_on_the_page(self):
        page = controls_page.PAGE.read_text()
        for server in controls_page.media_servers().values():
            for job, *_ in server.admin_coverage_rows:
                self.assertIn(job.rstrip("."), page, (server.name, job))

    def test_every_operation_is_on_the_page(self):
        page = controls_page.PAGE.read_text()
        for op in controls_page.operations()["operations"]:
            self.assertIn(op["words"], page, op["id"])


if __name__ == "__main__":
    unittest.main()
