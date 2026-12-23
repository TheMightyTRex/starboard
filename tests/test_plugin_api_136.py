"""Plug-in API 1.36 (DASH-886): an own app with a password, kept sealed. Navidrome's Scan now.

Navidrome has no API key; its Subsonic API signs in with a user name and password. Covers: the sealed value (bound to
the plug-in and setting, refused when changed, the key file owner-only and never a link), the form save that seals it,
the older route that refuses it, the call (a salted token in the address, never the password), Navidrome's 200 that
refuses, no password yet, and the registry checks. Test values only.
"""
import hashlib
import json
import os
import shutil
import stat
import tempfile
import unittest
import urllib.parse

from starboard import plugin_app_ops as ops, plugin_capabilities, plugin_forms, plugins, plugins_admin as pa, sealed
from tests.test_plugin_api_134 import FakeApp, OwnApps

try:
    import cryptography  # noqa: F401
    HAVE = True
except ImportError:  # the image has it; a bare test machine may not
    HAVE = False

TEST_PASSWORD = "test-only-Pa55 word"


def _navidrome():
    return {"manifest_version": 1, "id": "navidrome", "name": "Navidrome", "version": "1.3.0", "description": "Music.",
            "author": "TheMightyTRexUK", "starboard_api": ">=1.36 <2.0", "permissions": ["network:lan", "network:port", "app:own"],
            "capabilities": {"uses": ["settings-schema"]},
            "containers": [{"name": "app", "image": "docker.io/deluan/navidrome:0.64.2", "port": 4533, "network": "lan",
                            "publish": True, "host_port": 4533, "volumes": ["data:/data"]}],
            "settings": [{"key": "admin_user", "label": "Admin user name", "type": "text", "default": "admin"},
                         {"key": "admin_password", "label": "Admin password", "type": "secret"}],
            "actions": [{"id": "scan", "label": "Scan now", "operation": "navidrome.library.scan"}]}


class Sealed(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    @unittest.skipUnless(HAVE, "cryptography is not installed here")
    def test_round_trip_bound_and_owner_only(self):
        box = sealed.seal(self.dir, "navidrome", "admin_password", TEST_PASSWORD)
        self.assertTrue(box.startswith(sealed.PREFIX))
        self.assertNotIn(TEST_PASSWORD, box)
        self.assertEqual(sealed.unseal(self.dir, "navidrome", "admin_password", box), TEST_PASSWORD)
        self.assertEqual(sealed.unseal(self.dir, "kavita", "admin_password", box), "", "bound to the plug-in")
        self.assertEqual(sealed.unseal(self.dir, "navidrome", "other", box), "", "bound to the setting")
        self.assertEqual(sealed.unseal(self.dir, "navidrome", "admin_password", box[:-4] + "AAA="), "")
        self.assertEqual(sealed.unseal(self.dir, "navidrome", "admin_password", TEST_PASSWORD), "", "plain text is not opened")
        mode = stat.S_IMODE(os.stat(os.path.join(self.dir, sealed.KEY_FILE)).st_mode)
        self.assertEqual(mode, 0o600)
        self.assertNotEqual(box, sealed.seal(self.dir, "navidrome", "admin_password", TEST_PASSWORD), "a fresh nonce each time")

    def test_a_key_file_that_is_a_link_is_refused(self):
        target = os.path.join(self.dir, "elsewhere")
        with open(target, "wb") as f:
            f.write(b"x" * 32)
        os.symlink(target, os.path.join(self.dir, sealed.KEY_FILE))
        with self.assertRaises(sealed.SealError):
            sealed.seal(self.dir, "navidrome", "admin_password", TEST_PASSWORD)


@unittest.skipUnless(HAVE, "cryptography is not installed here")
class NavidromeScan(OwnApps):
    def setUp(self):
        super().setUp()
        self.where = pa.folder(self.data, "navidrome")
        os.makedirs(os.path.join(self.where, "data", "app"), exist_ok=True)
        with open(os.path.join(self.where, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(_navidrome(), f)

    def _save_on_form(self, values):
        return plugin_forms.ManifestSettings(self.data, "navidrome").write(None, "settings", dict(values), {})

    def _settings(self):
        with open(os.path.join(self.where, "settings.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_version_capability_and_registry(self):
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")), (1, 36, 0))
        self.assertIn("own-app-password", plugin_capabilities.CAPABILITIES)
        apps, got = ops.registry()
        self.assertEqual((apps["navidrome"]["auth"], apps["navidrome"]["key"]), ("subsonic", {"setting": "admin_password", "sealed": True}))
        self.assertEqual(got["navidrome.library.scan"]["path"], "/rest/startScan")
        self.assertEqual(ops.sealed_settings("navidrome"), {"admin_password": "Navidrome"})
        self.assertEqual(ops.sealed_settings("wizarr"), {})
        nd = apps["navidrome"]
        self.assertTrue(ops.app_problems("navidrome", {**nd, "key": {"setting": "admin_password"}}), "a password is kept sealed")
        self.assertTrue(ops.app_problems("navidrome", {**nd, "user": {"file": "x"}}))
        self.assertTrue(ops.app_problems("wizarr", {**apps["wizarr"], "user": {"setting": "u"}}), "user only for subsonic")
        self.assertTrue(ops.app_problems("x", {**apps["kavita"], "key": {"sqlite": "k.db", "query": "SELECT a FROM b", "sealed": True}}))
        m = {**_navidrome(), "homepage": "https://www.navidrome.org", "licence": "GPL-3.0", "support_url": "https://github.com/navidrome/navidrome"}
        self.assertEqual(plugins.check(m, dev=True), [])

    def test_the_form_seals_it_and_the_old_route_refuses_it(self):
        self._save_on_form({"admin_password": TEST_PASSWORD})
        kept = self._settings()["admin_password"]
        self.assertTrue(sealed.is_sealed(kept))
        raw = open(os.path.join(self.where, "settings.json"), encoding="utf-8").read()
        self.assertNotIn(TEST_PASSWORD, raw)
        self._save_on_form({"admin_password": ""})
        self.assertEqual(self._settings()["admin_password"], kept, "empty keeps the one there is")
        with self.assertRaises(ValueError):
            pa.save_settings(self.data, "navidrome", {"admin_password": TEST_PASSWORD})
        self.assertEqual(self._settings()["admin_password"], kept)

    def test_scan_now_sends_a_token_never_the_password(self):
        self._save_on_form({"admin_password": TEST_PASSWORD})
        FakeApp.answers["/rest/startScan"] = {"subsonic-response": {"status": "ok", "version": "1.16.1"}}
        self.assertEqual(self._ask("navidrome", "navidrome", "navidrome.library.scan"), {"ok": True})
        seen = FakeApp.seen[-1]
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(seen["path"]).query))
        self.assertEqual((seen["method"], urllib.parse.urlsplit(seen["path"]).path), ("GET", "/rest/startScan"))
        self.assertEqual((q["u"], q["v"], q["c"], q["f"]), ("admin", "1.16.1", "Starboard", "json"))
        self.assertEqual(q["t"], hashlib.md5((TEST_PASSWORD + q["s"]).encode()).hexdigest())
        self.assertNotIn("p", q)
        self.assertNotIn(urllib.parse.quote(TEST_PASSWORD), seen["path"])
        self.assertNotIn("X-Api-Key", seen["headers"])

    def test_the_action_on_its_page(self):
        self._save_on_form({"admin_password": TEST_PASSWORD})
        FakeApp.answers["/rest/startScan"] = {"subsonic-response": {"status": "ok"}}
        act = _navidrome()["actions"][0]
        got = ops.run_action(self.data, "navidrome", _navidrome(), act, registry_path=self.reg)
        self.assertTrue(got)
        self.assertEqual(urllib.parse.urlsplit(FakeApp.seen[-1]["path"]).path, "/rest/startScan")

    def test_a_refusal_answered_with_200(self):
        self._save_on_form({"admin_password": TEST_PASSWORD})
        FakeApp.answers["/rest/startScan"] = {"subsonic-response": {"status": "failed", "error": {"code": 40, "message": "Wrong username or password"}}}
        with self.assertRaises(ops.Failed) as e:
            self._ask("navidrome", "navidrome", "navidrome.library.scan")
        self.assertIn("refused the user name or password", str(e.exception))
        self.assertNotIn(TEST_PASSWORD, str(e.exception))

    def test_no_password_yet_calls_nothing(self):
        with self.assertRaises(ops.NotSetUp) as e:
            self._ask("navidrome", "navidrome", "navidrome.library.scan")
        self.assertIn("Starboard password", str(e.exception))
        with open(os.path.join(self.where, "settings.json"), "w", encoding="utf-8") as f:
            json.dump({"admin_password": TEST_PASSWORD}, f)  # put there in plain text by hand: not opened
        with self.assertRaises(ops.NotSetUp):
            self._ask("navidrome", "navidrome", "navidrome.library.scan")
        self.assertEqual(FakeApp.seen, [])

    def test_a_bad_user_name_is_refused(self):
        self._save_on_form({"admin_password": TEST_PASSWORD, "admin_user": "admin&p=x"})
        with self.assertRaises(ops.NotSetUp):
            self._ask("navidrome", "navidrome", "navidrome.library.scan")
        self.assertEqual(FakeApp.seen, [])


del OwnApps  # its tests run from their own file

if __name__ == "__main__":
    unittest.main()
