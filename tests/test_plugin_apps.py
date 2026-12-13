"""DASH-771: the home-network pages of enabled plug-ins are listed with the apps, and never saved in config.json."""
import json
import os
import tempfile
import unittest

from starboard import config as cfgmod, plugins_admin as pa


def put(base, pid, manifest, state):
    where = os.path.join(base, "plugins", pid)
    os.makedirs(where)
    with open(os.path.join(where, "manifest.json"), "w") as f:
        json.dump(manifest, f)
    with open(os.path.join(where, "state.json"), "w") as f:
        json.dump(state, f)


def manifest(pid, name, containers, description="A reader. It reads books."):
    return {"manifest_version": 1, "id": pid, "name": name, "version": "1.0.0", "description": description, "containers": containers}


WEB = {"name": "app", "port": 5000, "network": "lan", "publish": True, "host_port": 5000}


class PluginAppsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name

    def test_an_enabled_plugin_with_a_port_is_listed(self):
        put(self.dir, "kavita", manifest("kavita", "Kavita", [WEB]), {"state": "enabled", "ports": {"app": 5000}})
        (app,) = pa.plugin_apps(self.dir, [])
        self.assertEqual((app["id"], app["name"], app["group"], app["plugin"]), ("plugin-kavita", "Kavita", "Plug-ins", "kavita"))
        self.assertEqual((app["url"], app["link"]), ("http://127.0.0.1:5000", "http://127.0.0.1:5000"))
        self.assertEqual(app["description"], "A reader.")

    def test_the_chosen_port_is_used_not_the_preferred_one(self):
        put(self.dir, "kavita", manifest("kavita", "Kavita", [WEB]), {"state": "enabled", "ports": {"app": 5001}})
        self.assertEqual(pa.plugin_apps(self.dir, [])[0]["link"], "http://127.0.0.1:5001")

    def test_not_listed_when_disabled_unpublished_or_without_a_port(self):
        put(self.dir, "a", manifest("a", "A", [WEB]), {"state": "disabled", "ports": {"app": 5000}})
        put(self.dir, "b", manifest("b", "B", [dict(WEB, publish=False)]), {"state": "enabled", "ports": {"app": 5000}})
        put(self.dir, "c", manifest("c", "C", [WEB]), {"state": "enabled"})
        put(self.dir, "d", manifest("d", "D", [dict(WEB, network="vpn")]), {"state": "enabled", "ports": {"app": 5000}})
        self.assertEqual(pa.plugin_apps(self.dir, []), [])

    def test_an_app_the_owner_added_on_the_same_port_is_not_doubled(self):
        put(self.dir, "kavita", manifest("kavita", "Kavita", [WEB]), {"state": "enabled", "ports": {"app": 5000}})
        mine = [{"id": "kavita", "name": "Kavita", "url": "http://127.0.0.1:5000", "link": "http://192.168.1.20:5000"}]
        self.assertEqual(pa.plugin_apps(self.dir, mine), [])

    def test_two_pages_each_get_a_row(self):
        two = [WEB, dict(WEB, name="admin", port=6000, host_port=6000)]
        put(self.dir, "twin", manifest("twin", "Twin", two), {"state": "enabled", "ports": {"app": 5000, "admin": 6000}})
        self.assertEqual([a["id"] for a in pa.plugin_apps(self.dir, [])], ["plugin-twin-app", "plugin-twin-admin"])

    def test_missing_folder_and_stray_files_are_fine(self):
        self.assertEqual(pa.plugin_apps(self.dir, []), [])
        os.makedirs(os.path.join(self.dir, "plugins"))
        open(os.path.join(self.dir, "plugins", "jobs.json"), "w").close()
        self.assertEqual(pa.plugin_apps(self.dir, []), [])

    def test_the_public_config_lists_them_and_the_saved_file_does_not(self):
        put(self.dir, "kavita", manifest("kavita", "Kavita", [WEB]), {"state": "enabled", "ports": {"app": 5000}})
        c = cfgmod.Config(self.dir)
        pub = c.public()
        self.assertEqual([a["id"] for a in pub["plugin_apps"]], ["plugin-kavita"])
        self.assertEqual(pub["services"], [])
        self.assertNotIn("plugin", json.dumps(c.data["services"]))
        self.assertIsNone(c.service("plugin-kavita"))


if __name__ == "__main__":
    unittest.main()
