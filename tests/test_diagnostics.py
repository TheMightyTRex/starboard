"""S-DIAG: the diagnostics bundle holds versions, reachability, the last error and plug-in state, and nothing private."""

import json
import os
import tempfile
import unittest
from unittest import mock

from starboard import diagnostics, logs


class BundleTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        d = self.dir.name
        self.log = logs.Log(d, lambda: {"keep_days": 30, "max_mb": 50, "detail": "off", "detail_until": 0}, lambda: ["Sam's server"])
        services = [{"id": "a1", "name": "Sam's Sonarr", "type": "sonarr", "url": "http://192.168.1.9:8989", "api_key": "k" * 32},
                    {"id": "a2", "name": "Films", "type": "radarr", "url": "http://radarr.home:7878", "api_key": "secretkey99"},
                    {"id": "a3", "name": "Off", "type": "lidarr", "enabled": False}]
        self.app = mock.Mock(version="0.47.0", data_dir=d, log=self.log,
                             config=mock.Mock(data={"site_name": "Sam's server", "services": services, "logs": {}}))
        logs.keys_from(lambda: [s.get("api_key") for s in services])
        self.addCleanup(logs.keys_from, None)
        p = os.path.join(d, "plugins", "vpn-check")
        os.makedirs(p)
        with open(os.path.join(p, "manifest.json"), "w") as f:
            json.dump({"id": "vpn-check", "name": "VPN check", "version": "1.2.0"}, f)
        with open(os.path.join(p, "state.json"), "w") as f:
            json.dump({"state": "failed", "message": "Cookie: SID=zzz9; Radarr at http://10.0.0.4 said secretkey99"}, f)
        self.status = [{"id": "a1", "state": "up", "ms": 42, "version": "4.0.1"},
                       {"id": "a2", "state": "down", "message": "Cannot reach http://radarr.home:7878 with apikey=secretkey99"}]

    def make(self):
        from starboard import services
        with mock.patch.object(services, "cached", lambda key, ttl, fn, fresh=False: self.status):
            return diagnostics.bundle(self.app)

    def test_what_it_holds(self):
        self.log.write("error", "apps", "Sonarr failed")
        b = self.make()
        self.assertEqual(b["versions"]["starboard"], "0.47.0")
        self.assertTrue(b["versions"]["plugin_api"])
        self.assertEqual([a["app"] for a in b["apps"]], ["sonarr 1", "radarr 1"])  # the app that is off is left out
        self.assertEqual(b["apps"][0]["ms"], 42)
        self.assertEqual(b["apps"][0]["version"], "4.0.1")
        self.assertEqual(b["last_error"]["message"], "Sonarr failed")
        self.assertEqual(b["plugins"][0]["id"], "vpn-check")
        self.assertEqual(b["plugins"][0]["state"], "failed")
        md = diagnostics.text(b)
        for words in ("Starboard 0.47.0", "sonarr 1: answered; 42 ms; version 4.0.1", "radarr 1: did not answer", "vpn-check 1.2.0: failed"):
            self.assertIn(words, md)

    def test_nothing_private(self):
        self.log.write("error", "apps", "X-Api-Key: secretkey99 refused by 192.168.1.9")
        out = json.dumps(self.make()) + diagnostics.text(self.make())
        for private in ("secretkey99", "k" * 32, "zzz9", "192.168.1.9", "10.0.0.4", "radarr.home", "Sam's", "Films"):
            self.assertNotIn(private, out, private)

    def test_no_apps_and_no_plugins(self):
        self.app.config.data["services"] = []
        self.status = []
        with mock.patch.object(diagnostics, "_plugins", lambda d: []):
            md = diagnostics.text(self.make())
        self.assertIn("No apps added", md)
        self.assertIn("No plug-ins added", md)
        self.assertIn("None logged", md)

    def test_apps_that_cannot_be_asked_still_make_a_bundle(self):
        from starboard import services
        with mock.patch.object(services, "cached", side_effect=OSError("x")):
            b = diagnostics.bundle(self.app)
        self.assertEqual(b["apps_not_asked"], "OSError")
        self.assertIn("could not be asked", diagnostics.text(b))

    def test_the_report_starts_with_the_diagnostics(self):
        from starboard import services
        with mock.patch.object(services, "cached", lambda key, ttl, fn, fresh=False: self.status):
            text = logs.report(self.app, self.log)
        self.assertIn("## Diagnostics", text)
        self.assertLess(text.index("## Diagnostics"), text.index("## Recent problems"))
        self.assertNotIn("secretkey99", text)

    def test_a_bundle_that_fails_never_stops_the_report(self):
        with mock.patch.object(diagnostics, "bundle", side_effect=RuntimeError("x")):
            text = logs.report(self.app, self.log)
        self.assertIn("could not be made (RuntimeError)", text)


if __name__ == "__main__":
    unittest.main()
