"""Plug-in API 1.35 (DASH-885): resources:more, the app ceiling for a plug-in without its own page.

Convert turns films into HEVC or AV1 on the home server. It has no web page of its own, so it has no network:port, and
before 1.35 it could ask for 1 core and 512 MB at most. With resources:more it may ask for up to the app ceiling
(4 cores and 2048 MB), shown before install like any limit. Without the permission the old ceiling still holds.
"""
import unittest

from starboard import plugin_capabilities, plugins


def _manifest(perms, memory=2048, cpus=4.0):
    return {"manifest_version": 1, "id": "convert", "name": "Convert", "version": "0.2.0", "description": "Converts films.",
            "author": "TheMightyTRexUK", "starboard_api": ">=1.35 <2.0", "permissions": perms,
            "containers": [{"name": "convert", "image": "ghcr.io/themightytrex/starboard-convert:0.2.0"}],
            "resources": {"convert": {"memory": memory, "cpus": cpus, "pids": 128}}}


def _ceiling(problems):
    return [p for p in problems if p.startswith("resources.")]


class MoreResources(unittest.TestCase):
    def test_version_and_capability(self):
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")), (1, 35, 0))
        self.assertIn("more-resources", plugin_capabilities.CAPABILITIES)
        words, risk, scope = plugins.PERMISSIONS["resources:more"]
        self.assertEqual((risk, scope), ("medium", None))
        self.assertIn("4 processor cores", words)

    def test_without_the_permission_the_small_ceiling_holds(self):
        problems = _ceiling(plugins.check(_manifest(["media:read"])))
        self.assertEqual(len(problems), 1)
        self.assertIn("at most 512 MB and 1 processor", problems[0])
        self.assertIn("resources:more", problems[0])
        self.assertEqual(_ceiling(plugins.check(_manifest(["media:read"], memory=512, cpus=1.0))), [])

    def test_with_the_permission_up_to_the_app_ceiling(self):
        self.assertEqual(_ceiling(plugins.check(_manifest(["media:read", "resources:more"]))), [])
        self.assertEqual(_ceiling(plugins.check(_manifest(["media:read", "resources:more"], cpus=2.0, memory=1024))), [])

    def test_never_past_the_app_ceiling(self):
        for memory, cpus in ((4096, 4.0), (2048, 6.0)):
            problems = _ceiling(plugins.check(_manifest(["media:read", "resources:more"], memory=memory, cpus=cpus)))
            self.assertEqual(len(problems), 1, (memory, cpus))
            self.assertIn("at most 2048 MB and 4 processor", problems[0])

    def test_schema_knows_the_permission(self):
        import json, os
        path = os.path.join(os.path.dirname(plugins.__file__), "plugin-manifest.schema.json")
        with open(path) as f:
            enum = json.load(f)["properties"]["permissions"]["items"]["enum"]
        self.assertIn("resources:more", enum)


if __name__ == "__main__":
    unittest.main()
