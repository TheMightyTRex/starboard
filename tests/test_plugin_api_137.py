"""Plug-in API 1.37 (DASH-883): download apps and Jellyfin settings through app operations.

Covers: downloads:control for qBittorrent (its API key, or a cookie sign-in with the password Install apps made up),
SABnzbd (the key in a form, never in the address) and NZBGet (its control user and password); each one's 200 that
refuses; jellyfin:manage changing a library's options and one setting of a Jellyfin plug-in by merging over what
Jellyfin has now, after a person reviews it; a setting that looks like a key or password, or a value of the wrong kind,
is refused; and the registry checks. Fake apps on this computer only, with test values.
"""
import http.server
import json
import os
import shutil
import tempfile
import threading
import unittest
import urllib.parse
from unittest import mock

from starboard import plugin_app_ops as ops, plugin_capabilities, plugin_systems, plugins, stack

QB_KEY = "qbt_testonly0123456789"
SAB_KEY = "0123456789abcdef0123456789abcdef"
NZB_KEY = "nzbget:test-only-word"
QB_PASSWORD = "test-only-qb-word"
HASH = "a" * 40
LIB = "b" * 32
JPLUG = "c" * 32


class Fake(http.server.BaseHTTPRequestHandler):
    seen = []
    answers = {}
    qb_login = b"Ok."

    def log_message(self, *a):
        pass

    def _answer(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        path = self.path.split("?")[0]
        Fake.seen.append({"method": self.command, "path": self.path, "headers": dict(self.headers), "raw": raw})
        if path == "/api/v2/auth/login":
            self.send_response(200)
            if Fake.qb_login == b"Ok.":
                self.send_header("Set-Cookie", "SID=testonlysid0123; HttpOnly; path=/")
            out = Fake.qb_login
        else:
            got = Fake.answers.get(path, {})
            out = got if isinstance(got, bytes) else json.dumps(got).encode()
            self.send_response(200)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = _answer


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        ops.reset()
        self.addCleanup(ops.reset)
        Fake.seen, Fake.answers, Fake.qb_login = [], {}, b"Ok."
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.services = [{"type": "qbittorrent", "name": "qBittorrent", "url": self.url, "api_key": QB_KEY},
                         {"type": "sabnzbd", "name": "SABnzbd", "url": self.url, "api_key": SAB_KEY},
                         {"type": "nzbget", "name": "NZBGet", "url": self.url, "api_key": NZB_KEY},
                         {"type": "jellyfin", "name": "Jellyfin", "url": self.url, "api_key": "j" * 32}]

    def ask(self, op_id, body=None, perms=("downloads:control", "jellyfin:manage")):
        return ops.ask(self.dir, {"id": "tester"}, list(perms), self.services, op_id.split(".")[0], op_id, body or {})

    def form(self, i=-1):
        return dict(urllib.parse.parse_qsl(Fake.seen[i]["raw"].decode()))


class Registry(Base):
    def test_version_permission_capability_and_registry(self):
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")), (1, 37, 0))
        self.assertIn("download-operations", plugin_capabilities.CAPABILITIES)
        self.assertIn("downloads:control", plugins.PERMISSIONS)
        self.assertIn("downloads:control", plugins.APP_OPERATIONS)
        self.assertEqual(plugin_systems.FROM_PERMISSIONS["downloads:control"], ("qbittorrent", "sabnzbd", "nzbget"))
        with open(ops.REGISTRY, encoding="utf-8") as f:
            raw = json.load(f)
        apps, got = ops.registry()
        self.assertEqual(len(got), len(raw["operations"]), "every operation passes its checks")
        for name in ("qbittorrent", "sabnzbd", "nzbget"):
            self.assertTrue(all(o["permission"] == "downloads:control" for o in got.values() if o["app"] == name))
        self.assertEqual(got["jellyfin.library.options.set"]["gate"], "person")
        self.assertEqual(got["jellyfin.plugin.setting.set"]["gate"], "person")

    def test_registry_refuses_the_unsafe(self):
        apps, got = ops.registry()
        qb = got["qbittorrent.torrents.stop"]
        self.assertTrue(ops.problems({**qb, "permission": "jellyfin:manage"}, apps), "another app's permission")
        self.assertTrue(ops.problems({**got["jellyfin.task.run"], "permission": "downloads:control"}, apps))
        self.assertTrue(ops.problems({**qb, "method": "GET"}, apps), "a form is a POST")
        lo = got["jellyfin.library.options.set"]
        self.assertTrue(ops.problems({**lo, "gate": "none"}, apps), "a merge waits for a person")
        self.assertTrue(ops.problems({**lo, "merge": {**lo["merge"], "read": "/../x"}}, apps))
        ps = got["jellyfin.plugin.settings.get"]
        self.assertTrue(ops.problems({**ps, "keep": {"*": "any", "Name": "text"}}, apps), "keep * stands alone")
        self.assertTrue(ops.problems({**ps, "path": "/Plugins/{value}/Configuration",
                                      "args": {"value": {"kind": "text", "required": True}}}, apps), "no words in a path")

    def test_needs_a_permission(self):
        with self.assertRaises(LookupError):
            self.ask("qbittorrent.torrents.stop", {"torrent": HASH}, perms=("jellyfin:manage",))
        with self.assertRaises(LookupError):
            self.ask("jellyfin.plugin.setting.set", {"plugin_id": JPLUG, "setting": "A", "value": "1"}, perms=("downloads:control",))
        self.assertEqual(Fake.seen, [])


class Downloads(Base):
    def test_qbittorrent_with_its_key(self):
        Fake.answers["/api/v2/torrents/stop"] = b""
        self.assertEqual(self.ask("qbittorrent.torrents.stop", {"torrent": HASH}), {"ok": True})
        seen = Fake.seen[-1]
        self.assertEqual((seen["method"], seen["path"]), ("POST", "/api/v2/torrents/stop"))
        self.assertEqual(self.form(), {"hashes": HASH})
        self.assertEqual(seen["headers"]["Authorization"], f"Bearer {QB_KEY}")
        self.assertEqual(len(Fake.seen), 1, "no sign-in with a key")
        with self.assertRaises(ops.Refused):
            self.ask("qbittorrent.torrents.start", {"torrent": HASH + "|" + HASH})

    def test_qbittorrent_cookie_sign_in(self):
        self.services[0]["api_key"] = ""
        Fake.answers["/api/v2/torrents/start"] = b""
        with mock.patch.object(stack, "qbittorrent_password", lambda d: QB_PASSWORD):
            self.assertEqual(self.ask("qbittorrent.torrents.start", {"torrent": "all"}), {"ok": True})
            login, call = Fake.seen[-2], Fake.seen[-1]
            self.assertEqual(login["path"], "/api/v2/auth/login")
            self.assertEqual(self.form(-2), {"username": "admin", "password": QB_PASSWORD})
            self.assertEqual(call["headers"]["Cookie"], "SID=testonlysid0123")
            self.assertNotIn("Authorization", call["headers"])
            self.assertNotIn(QB_PASSWORD.encode(), call["raw"])
            Fake.qb_login = b"Fails."
            with self.assertRaises(ops.Failed) as e:
                self.ask("qbittorrent.torrents.recheck", {"torrent": HASH})
            self.assertNotIn(QB_PASSWORD, str(e.exception))
        with mock.patch.object(stack, "qbittorrent_password", lambda d: None):
            with self.assertRaises(ops.NotSetUp):
                self.ask("qbittorrent.torrents.stop", {"torrent": HASH})

    def test_sabnzbd_key_in_a_form_never_the_address(self):
        Fake.answers["/api"] = {"status": True}
        self.assertEqual(self.ask("sabnzbd.queue.pause-for", {"minutes": 30}), {"ok": True})
        seen = Fake.seen[-1]
        self.assertEqual((seen["method"], seen["path"]), ("POST", "/api"))
        self.assertEqual(self.form(), {"mode": "config", "name": "set_pause", "value": "30", "apikey": SAB_KEY, "output": "json"})
        self.ask("sabnzbd.item.resume", {"item": "SABnzbd_nzo_abc123"})
        self.assertEqual(self.form()["value"], "SABnzbd_nzo_abc123")
        with self.assertRaises(ops.Refused):
            self.ask("sabnzbd.item.pause", {"item": "SABnzbd_nzo_x&mode=shutdown"})

    def test_sabnzbd_refusal_answered_with_200(self):
        Fake.answers["/api"] = {"status": False, "error": "API Key Incorrect"}
        with self.assertRaises(ops.Failed) as e:
            self.ask("sabnzbd.queue.pause")
        self.assertIn("refused Starboard's key", str(e.exception))
        self.assertNotIn(SAB_KEY, str(e.exception))

    def test_nzbget(self):
        Fake.answers["/jsonrpc"] = {"result": True}
        self.assertEqual(self.ask("nzbget.item.pause", {"item": 42}), {"ok": True})
        seen = Fake.seen[-1]
        self.assertEqual(json.loads(seen["raw"]), {"method": "editqueue", "params": ["GroupPause", "", [42]]})
        import base64
        self.assertEqual(seen["headers"]["Authorization"], "Basic " + base64.b64encode(NZB_KEY.encode()).decode())
        Fake.answers["/jsonrpc"] = {"result": False}
        with self.assertRaises(ops.Failed):
            self.ask("nzbget.queue.resume")
        self.services[2]["api_key"] = "no-colon-here"
        with self.assertRaises(ops.NotSetUp):
            self.ask("nzbget.queue.pause")

    def test_not_set_up(self):
        self.services = [s for s in self.services if s["type"] != "sabnzbd"]
        with self.assertRaises(ops.NotSetUp) as e:
            self.ask("sabnzbd.queue.resume")
        self.assertIn("SABnzbd", str(e.exception))


class JellyfinSettings(Base):
    def _review_and_run(self, op_id, body):
        Fake.seen = []
        got = self.ask(op_id, body)
        rid = got["waiting"]
        self.assertEqual([s for s in Fake.seen if s["method"] == "POST"], [], "nothing changes before the review")
        fp = ops.waiting("tester", self.services, data_dir=self.dir)[0]["fingerprint"]
        return ops.decide(self.dir, "tester", rid, "run", fp, self.services)

    def test_library_options_merge(self):
        current = {"EnableRealtimeMonitor": False, "SaveLocalMetadata": False, "PathInfos": [{"Path": "/media/films"}],
                   "AutomaticRefreshIntervalDays": 0, "TypeOptions": [{"Type": "Movie"}]}
        Fake.answers["/Library/VirtualFolders"] = [{"Name": "Other", "ItemId": "d" * 32, "LibraryOptions": {}},
                                                   {"Name": "Films", "ItemId": LIB, "LibraryOptions": current}]
        listed = self.ask("jellyfin.library.options.list")["items"]
        self.assertEqual(listed[1]["LibraryOptions"], {"EnableRealtimeMonitor": False, "SaveLocalMetadata": False,
                                                       "AutomaticRefreshIntervalDays": 0})
        with self.assertRaises(ops.Refused):
            self.ask("jellyfin.library.options.set", {"item_id": LIB})  # no change
        self.assertTrue(self._review_and_run("jellyfin.library.options.set",
                                             {"item_id": LIB, "realtime_monitor": True, "refresh_days": 30, "language": "en-GB"})["ok"])
        sent = Fake.seen[-1]
        self.assertEqual((sent["method"], sent["path"]), ("POST", "/Library/VirtualFolders/LibraryOptions"))
        body = json.loads(sent["raw"])
        self.assertEqual(body["Id"], LIB)
        self.assertEqual(body["LibraryOptions"], {**current, "EnableRealtimeMonitor": True, "AutomaticRefreshIntervalDays": 30,
                                                  "PreferredMetadataLanguage": "en-GB"}, "the rest is kept as it was")

    def test_library_not_there(self):
        Fake.answers["/Library/VirtualFolders"] = []
        rid = self.ask("jellyfin.library.options.set", {"item_id": LIB, "trickplay": False})["waiting"]
        fp = ops.waiting("tester", self.services)[0]["fingerprint"]
        with self.assertRaises(ops.Failed):
            ops.decide(self.dir, "tester", rid, "run", fp, self.services)
        self.assertEqual([s for s in Fake.seen if s["method"] == "POST"], [])

    def test_plugin_settings_read_without_secrets(self):
        Fake.answers[f"/Plugins/{JPLUG}/Configuration"] = {"Enabled": True, "Limit": 5, "ApiKey": "test-only-key", "Password": "x",
                                                             "ServerUrl": "http://example.test", "Items": [1, 2]}
        got = self.ask("jellyfin.plugin.settings.get", {"plugin_id": JPLUG})["item"]
        self.assertEqual(set(got), {"Enabled", "Limit", "ServerUrl"}, "never a key or password, never a list")
        self.assertEqual((got["Enabled"], got["Limit"]), (True, 5))
        self.assertNotIn("example.test", got["ServerUrl"], "words go through the masker")

    def test_plugin_setting_merge_keeps_kind_and_the_rest(self):
        current = {"Enabled": False, "Limit": 5, "ApiKey": "test-only-key", "Name": "old", "Items": [1]}
        Fake.answers[f"/Plugins/{JPLUG}/Configuration"] = current
        self._review_and_run("jellyfin.plugin.setting.set", {"plugin_id": JPLUG, "setting": "Limit", "value": "12"})
        self.assertEqual(json.loads(Fake.seen[-1]["raw"]), {**current, "Limit": 12})
        self._review_and_run("jellyfin.plugin.setting.set", {"plugin_id": JPLUG, "setting": "Enabled", "value": "true"})
        self.assertIs(json.loads(Fake.seen[-1]["raw"])["Enabled"], True)
        for setting, value in (("Limit", "many"), ("Items", "2"), ("Missing", "1")):
            Fake.seen = []
            rid = self.ask("jellyfin.plugin.setting.set", {"plugin_id": JPLUG, "setting": setting, "value": value})["waiting"]
            fp = ops.waiting("tester", self.services)[0]["fingerprint"]
            with self.assertRaises(ops.Failed):
                ops.decide(self.dir, "tester", rid, "run", fp, self.services)
            self.assertEqual([s for s in Fake.seen if s["method"] == "POST"], [], setting)

    def test_a_secret_setting_is_never_changed(self):
        for name in ("ApiKey", "AdminPassword", "AuthToken"):
            with self.assertRaises(ops.Refused):
                self.ask("jellyfin.plugin.setting.set", {"plugin_id": JPLUG, "setting": name, "value": "x"})
        with self.assertRaises(ops.Refused):
            self.ask("jellyfin.plugin.setting.set", {"plugin_id": JPLUG, "setting": "Name", "value": "two\nlines"})
        self.assertEqual(Fake.seen, [])


if __name__ == "__main__":
    unittest.main()
