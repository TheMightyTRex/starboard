"""S-PERM: every permission a plug-in can ask for is said in plain words on the install and Turn on confirmation."""

import unittest

from starboard import plugins

# Said through another part of the warning: the folders it mounts, its library words or the named sites.
SAID_ELSEWHERE = {"jellyfin:libraries", "fetch", "handoff:send", "handoff:receive"}


class PermissionWordsTest(unittest.TestCase):
    def test_every_permission_is_in_a_group(self):
        groups = set(plugins.SEES) | set(plugins.CHANGES) | set(plugins.REACHES) | SAID_ELSEWHERE
        self.assertEqual(sorted(set(plugins.PERMISSIONS) - groups), [])

    def test_network_files_jobs_and_jellyfin_are_all_said(self):
        m = {"id": "demo", "permissions": ["jellyfin:key", "network:lan", "apps:read"],
             "containers": [{"name": "main", "image": "demo:1", "volumes": ["media/films:ro", "media/books"]}],
             "jobs": [{"id": "tidy", "label": "Tidy up", "daily": "03:00"}]}
        w = plugins.install_warning(m)
        self.assertTrue(any("Jellyfin" in t for t in w["see"]))
        self.assertTrue(any("Jellyfin" in t for t in w["change"]))
        self.assertTrue(any("home network" in t for t in w["reach"]))
        self.assertTrue(any("films" in t and "read only" in t for t in w["see"]))
        self.assertTrue(any("books" in t for t in w["change"]))
        self.assertTrue(any("Tidy up" in t and "03:00" in t for t in w["runs"]))
        self.assertEqual(w["risk"], "high")

    def test_a_plugin_without_containers_reaches_nothing(self):
        w = plugins.install_warning({"id": "look", "permissions": ["appearance:styles"]})
        self.assertEqual(w["reach"], [])
        self.assertEqual(w["runs"], [])


if __name__ == "__main__":
    unittest.main()
