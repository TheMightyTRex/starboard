"""Plug-in API 1.34 (DASH-865): operations in the app an app plug-in runs, with Starboard keeping the app's key.

The app is a fake on 127.0.0.1 that records every request. Covers: the registry's own apps, only the plug-in that runs
the app may ask, each key source (file, SQLite with its write-ahead log, secret with a prefix, secret setting, none), a
key file that is a link or leaves the data folder, arguments Starboard fills from a list (never the caller), the
sentence an operation says, a button that names an operation, the manifest checks, and {setting:<key>} in env.
"""
import http.server
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import unittest
from unittest import mock

from starboard import plugin_app_ops as ops, plugin_capabilities, plugin_cards, plugins, plugins_admin as pa


class FakeApp(http.server.BaseHTTPRequestHandler):
    seen = []
    answers = {}

    def log_message(self, *a):
        pass

    def _answer(self):
        n = int(self.headers.get("Content-Length") or 0)
        FakeApp.seen.append({"method": self.command, "path": self.path, "headers": dict(self.headers),
                             "body": json.loads(self.rfile.read(n) or b"null") if n else None})
        got = FakeApp.answers.get(self.path.split("?")[0], {})
        raw = json.dumps(got).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    do_GET = do_POST = _answer


def _manifest(pid, container="app", port=5000, **more):
    m = {"manifest_version": 1, "id": pid, "name": pid.capitalize(), "version": "1.2.0", "description": "A test app plug-in.",
         "author": "TheMightyTRexUK", "starboard_api": ">=1.34 <2.0", "permissions": ["network:lan", "network:port", "app:own"],
         "containers": [{"name": container, "image": "docker.io/example/app:1", "port": port, "network": "lan", "publish": True,
                         "host_port": port, "volumes": ["data:/config"]}]}
    m.update(more)
    return m


class OwnApps(unittest.TestCase):
    def setUp(self):
        FakeApp.seen, FakeApp.answers = [], {}
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeApp)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.port = self.srv.server_address[1]
        self.dir = tempfile.mkdtemp()
        self.data = os.path.join(self.dir, "data")
        with open(ops.REGISTRY, encoding="utf-8") as f:
            raw = json.load(f)
        for a in raw["apps"].values():
            if "plugin" in a:
                a["port"] = self.port
        self.reg = os.path.join(self.dir, "registry.json")
        with open(self.reg, "w", encoding="utf-8") as f:
            json.dump(raw, f)
        self.host = mock.patch.object(plugin_cards, "_host", lambda pid, box, wake=True: "127.0.0.1")
        self.host.start()
        ops.reset()

    def tearDown(self):
        self.host.stop()
        self.srv.shutdown()
        self.srv.server_close()
        shutil.rmtree(self.dir, ignore_errors=True)
        ops.reset()

    def _add(self, pid, container="app", **more):
        where = pa.folder(self.data, pid)
        os.makedirs(os.path.join(where, "data", container), exist_ok=True)
        with open(os.path.join(where, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(_manifest(pid, container, **more), f)
        return where

    def _ask(self, pid, app, op, body=None):
        return ops.ask(self.data, {"id": pid}, ["app:own"], [], app, op, body or {}, registry_path=self.reg)

    def test_registry_own_apps_are_checked(self):
        apps, got = ops.registry()
        for name in ("kavita", "seerr", "maintainerr", "tdarr", "wizarr"):
            self.assertEqual(apps[name]["plugin"], name)
        self.assertTrue(all(o["permission"] == "app:own" for o in got.values() if "plugin" in apps[o["app"]]))
        self.assertIn("own-app-operations", plugin_capabilities.CAPABILITIES)
        self.assertIn("app:own", plugins.PERMISSIONS)
        bad = {"name": "X", "auth": "x-api-key", "plugin": "x", "container": "app", "port": 1, "key": {"file": "../config.json", "pattern": "(.*)"}}
        self.assertTrue(ops.app_problems("x", bad))
        bad["key"] = {"sqlite": "a.db", "query": "DELETE FROM users"}
        self.assertTrue(ops.app_problems("x", bad))
        self.assertTrue(ops.app_problems("x", {**bad, "auth": "basic"}))
        # an own app's operation never takes a Jellyfin or Reelix permission, and the reverse
        self.assertTrue(ops.problems({**got["kavita.libraries.scan"], "permission": "jellyfin:refresh"}, apps))
        self.assertTrue(ops.problems({**got["jellyfin.libraries.scan"], "permission": "app:own"}, apps))

    def test_only_the_plugin_that_runs_the_app(self):
        self._add("kavita")
        self._add("seerr")
        with self.assertRaises(LookupError):
            self._ask("seerr", "kavita", "kavita.libraries.scan")
        with self.assertRaises(LookupError):  # without app:own
            ops.ask(self.data, {"id": "kavita"}, ["jellyfin:refresh"], [], "kavita", "kavita.libraries.scan", {}, registry_path=self.reg)
        self.assertEqual(FakeApp.seen, [])

    def test_key_from_sqlite_with_its_log(self):
        where = self._add("kavita")
        db = os.path.join(where, "data", "app", "kavita.db")
        con = sqlite3.connect(db)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("CREATE TABLE AppUserAuthKey (Id INTEGER PRIMARY KEY, Key TEXT, Name TEXT)")
        con.execute("INSERT INTO AppUserAuthKey (Key, Name) VALUES ('kavitakey0123456789abcdef', 'opds')")
        con.commit()  # left in the write-ahead log: the connection stays open
        try:
            self.assertEqual(self._ask("kavita", "kavita", "kavita.libraries.scan"), {"ok": True})
        finally:
            con.close()
        self.assertEqual(FakeApp.seen[-1]["path"], "/api/Library/scan-all")
        self.assertEqual(FakeApp.seen[-1]["headers"].get("X-Api-Key"), "kavitakey0123456789abcdef")
        self.assertEqual([n for n in os.listdir(where) if n.startswith(".key-")], [])  # the copy is gone

    def test_no_key_yet_says_so_and_calls_nothing(self):
        self._add("kavita")
        with self.assertRaises(ops.NotSetUp):
            self._ask("kavita", "kavita", "kavita.libraries.scan")
        with self.assertRaises(ops.NotSetUp):
            self._ask("wizarr", "wizarr", "wizarr.servers.list")  # not added at all
        self.assertEqual(FakeApp.seen, [])

    def test_key_file_must_be_a_plain_file_in_the_data_folder(self):
        where = self._add("seerr")
        outside = os.path.join(self.dir, "config.json")
        with open(outside, "w", encoding="utf-8") as f:
            f.write('{"apiKey": "STARBOARDSECRETSTARBOARDSECRET"}')
        os.symlink(outside, os.path.join(where, "data", "app", "settings.json"))
        with self.assertRaises(ops.NotSetUp):
            self._ask("seerr", "seerr", "seerr.job.run", {"job": "full-scan"})
        os.remove(os.path.join(where, "data", "app", "settings.json"))
        os.symlink(self.dir, os.path.join(where, "data", "app", "sub"))  # a link on the way is refused too
        self.assertIsNone(ops._plain_file(os.path.join(where, "data", "app"), "sub/config.json"))
        with open(os.path.join(where, "data", "app", "settings.json"), "w", encoding="utf-8") as f:
            f.write('{"main": {"apiKey": "seerrkey0123456789abcdef0123"}}')
        self._ask("seerr", "seerr", "seerr.job.run", {"job": "full-scan"})
        self.assertEqual(FakeApp.seen[-1]["path"], "/api/v1/settings/jobs/jellyfin-full-scan/run")
        self.assertEqual(FakeApp.seen[-1]["headers"].get("X-Api-Key"), "seerrkey0123456789abcdef0123")

    def test_secret_with_prefix_list_of_values_and_from_arguments(self):
        where = self._add("tdarr", container="server")
        with open(os.path.join(where, "secrets.json"), "w", encoding="utf-8") as f:
            json.dump({"api_key": "0123456789abcdef0123"}, f)
        FakeApp.answers["/api/v2/get-nodes"] = {"node1abc": {"nodeName": "starboard", "nodePaused": False, "apiKey": "x"}}
        got = self._ask("tdarr", "tdarr", "tdarr.nodes.list")
        self.assertEqual(got["items"], [{"_key": "node1abc", "nodeName": "starboard", "nodePaused": False}])
        with self.assertRaises(ops.Refused):  # Starboard fills the node, never the caller
            self._ask("tdarr", "tdarr", "tdarr.node.pause", {"node": "../other"})
        self._ask("tdarr", "tdarr", "tdarr.node.pause")
        self.assertEqual(FakeApp.seen[-1]["body"], {"data": {"nodeID": "node1abc", "nodeUpdates": {"nodePaused": True}}})
        self.assertEqual(FakeApp.seen[-1]["headers"].get("X-Api-Key"), "tapi_0123456789abcdef0123")
        FakeApp.answers["/api/v2/get-nodes"] = {"../../x": {"nodeName": "bad"}}
        with self.assertRaises(ops.Failed):  # a value the app gives that does not match the pattern is never used
            self._ask("tdarr", "tdarr", "tdarr.node.resume")

    def test_button_runs_an_operation_with_a_setting_and_says_what_happened(self):
        where = self._add("wizarr", settings=[{"key": "invite_days", "label": "Days an invitation lasts", "type": "choice",
                                               "choices": ["1", "7", "30"], "default": "7"},
                                              {"key": "wizarr_api_key", "label": "Wizarr API key", "type": "secret"}],
                          actions=[{"id": "invite", "label": "Make an invitation", "operation": "wizarr.invitation.create",
                                    "args": {"days": "{setting:invite_days}"}}])
        with self.assertRaises(ops.NotSetUp):  # no key given yet
            ops.run_action(self.data, "wizarr", _manifest("wizarr", permissions=["app:own"], settings=[{"key": "invite_days", "default": "7"}]),
                           {"operation": "wizarr.invitation.create", "args": {"days": "{setting:invite_days}"}}, registry_path=self.reg)
        with open(os.path.join(where, "settings.json"), "w", encoding="utf-8") as f:
            json.dump({"invite_days": "30", "wizarr_api_key": "wizarrkey0123456789abcdef"}, f)
        FakeApp.answers["/api/servers"] = {"servers": [{"id": 1, "name": "Jellyfin"}, {"id": 2, "name": "Other"}]}
        FakeApp.answers["/api/invitations"] = {"invitation": {"code": "ABCD1234", "url": "/j/ABCD1234", "token": "secret"}}
        out = ops.run_action(self.data, "wizarr", _manifest("wizarr", permissions=["app:own"]),
                             {"label": "Make an invitation", "operation": "wizarr.invitation.create", "args": {"days": "{setting:invite_days}"}},
                             registry_path=self.reg)
        self.assertEqual(out["said"], "Invitation made. Its code is ABCD1234. Open Wizarr, Invitations, to copy its link")
        self.assertEqual(FakeApp.seen[-1]["body"], {"server_ids": [1, 2], "expires_in_days": 30, "unlimited": False})
        self.assertEqual(FakeApp.seen[-1]["headers"].get("X-Api-Key"), "wizarrkey0123456789abcdef")
        calls = ops.record_of(self.data, "wizarr")
        self.assertTrue(calls and "wizarrkey" not in json.dumps(calls))

    def test_no_sign_in_sends_no_key_and_a_risky_one_waits(self):
        self._add("maintainerr", port=6246)
        self._ask("maintainerr", "maintainerr", "maintainerr.rules.run")
        self.assertEqual(FakeApp.seen[-1]["path"], "/api/rules/execute")
        self.assertNotIn("X-Api-Key", FakeApp.seen[-1]["headers"])
        got = self._ask("maintainerr", "maintainerr", "maintainerr.collections.handle")
        self.assertTrue(got.get("waiting"))
        self.assertEqual(len(FakeApp.seen), 1)  # nothing ran
        rows = ops.waiting("maintainerr", [], registry_path=self.reg, data_dir=self.data)
        self.assertTrue(rows[0]["fingerprint"])
        ops.decide(self.data, "maintainerr", rows[0]["id"], "run", rows[0]["fingerprint"], [], registry_path=self.reg)
        self.assertEqual(FakeApp.seen[-1]["path"], "/api/collections/handle")


class Manifests(unittest.TestCase):
    def _check(self, **more):
        return [p for p in plugins.check(_manifest("kavita", **more)) if "action" in p or "env" in p]

    def test_action_with_an_operation(self):
        ok = {"label": "Scan the libraries", "operation": "kavita.libraries.scan", "confirm": "Scan now?"}
        self.assertEqual(self._check(actions=[ok]), [])
        self.assertTrue(self._check(actions=[{**ok, "path": "/scan"}]))
        self.assertTrue(self._check(actions=[{**ok, "operation": "seerr.job.run"}]))  # another plug-in's app
        self.assertTrue(self._check(actions=[{**ok, "operation": "jellyfin.libraries.scan"}]))
        self.assertTrue(self._check(actions=[{**ok, "args": {"job": "x"}}]))  # an argument it does not take
        self.assertTrue([p for p in plugins.check(_manifest("kavita", permissions=["network:lan"], actions=[ok])) if "app:own" in p])
        self.assertTrue(self._check(actions=[{"label": "Run", "path": "/run", "args": {"a": 1}}]))

    def test_setting_in_env(self):
        st = [{"key": "scan_every", "label": "Scan every", "type": "choice", "choices": ["1h", "6h"]},
              {"key": "token", "label": "Token", "type": "secret"}]
        m = _manifest("navidrome", settings=st)
        m["containers"][0]["env"] = {"ND_SCANNER_SCHEDULE": "@every {setting:scan_every}"}
        self.assertEqual([p for p in plugins.check(m) if "env" in p], [])
        m["containers"][0]["env"] = {"ND_X": "{setting:token}"}
        self.assertTrue([p for p in plugins.check(m) if "env" in p])
        m["containers"][0]["env"] = {"ND_X": "{setting:missing}"}
        self.assertTrue([p for p in plugins.check(m) if "env" in p])
        self.assertEqual(plugins._fill("@every {setting:scan_every}", {"settings": {"scan_every": "6h"}}), "@every 6h")
        self.assertEqual(plugins._fill("{setting:on}", {"settings": {"on": True}}), "true")
        self.assertEqual(plugins._fill("{setting:gone}", {"settings": {}}), "")


if __name__ == "__main__":
    unittest.main()
