"""Plug-in API 1.33 (DASH-859): app operations, with the adversarial tests of the control plan (platform.md 4c).

A plug-in asks Starboard to do a named thing in an app. Every rule is tried here by a plug-in that wants to break it:
the adversarial example plug-in in plugins/examples/app-ops-tester lists its calls in attacks.json, and a fake Jellyfin
counts every request it gets, so an attack refused before any call leaves the count as it was."""
import http.client
import http.server
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
from unittest import mock

from starboard import api_v1, auth, plugin_app_ops as ops, plugin_capabilities, plugins, plugins_admin as pa
from starboard.server import make_server

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(HERE, "plugins", "examples", "app-ops-tester")
with open(os.path.join(EXAMPLE, "manifest.json"), encoding="utf-8") as _f:
    TESTER = json.load(_f)
JF_KEY = "f00dfeedf00dfeedf00dfeedf00dfeed"
LIB = "e9843c0b1a2b4c5d6e7f8091a2b3c4d5"
TASK = "7738148ffcd07979c7ceb148e06b3aed"


class FakeApp(http.server.BaseHTTPRequestHandler):
    """A Jellyfin that answers the registry's routes, with private fields the answer must never carry."""
    seen = []
    mode = ""
    elsewhere = ""

    def log_message(self, *a):
        pass

    def _answer(self):
        FakeApp.seen.append({"method": self.command, "path": self.path, "headers": dict(self.headers),
                             "port": self.server.server_address[1]})
        if FakeApp.mode == "redirect":
            self.send_response(302)
            self.send_header("Location", FakeApp.elsewhere + "/Library/VirtualFolders")
            self.end_headers()
            return
        if FakeApp.mode == "slow":
            time.sleep(1.0)
        if self.command == "GET" and self.path == "/Library/VirtualFolders":
            body = [{"Name": "Films token=abcdefabcdefabcdefabcdef1234", "ItemId": LIB, "CollectionType": "movies",
                     "Locations": ["/media/films"], "ApiKey": JF_KEY, "Password": "hunter2", "LibraryOptions": {"x": 1}},
                    {"Name": "Series", "ItemId": "not an id; DROP TABLE", "CollectionType": "tvshows"}]
        elif self.command == "GET" and self.path.startswith("/Sessions"):
            body = [{"UserName": "Sam", "DeviceName": "Sam's phone", "RemoteEndPoint": "10.1.2.3", "Client": "Jellyfin Web",
                     "NowPlayingItem": {"Id": LIB, "Name": "A film", "Type": "Movie", "RunTimeTicks": 100},
                     "PlayState": {"IsPaused": False, "PositionTicks": 5}},
                    {"UserName": "Alex", "Client": "Idle TV"}]
        elif self.command == "POST":
            self.send_response(204)
            self.end_headers()
            return
        else:
            self.send_response(404)
            self.end_headers()
            return
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    do_GET = do_POST = do_DELETE = _answer


def _fake():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeApp)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


class Registry(unittest.TestCase):
    def test_every_entry_is_sound(self):
        with open(ops.REGISTRY, encoding="utf-8") as f:
            raw = json.load(f)
        for op in raw["operations"]:
            with self.subTest(op["id"]):
                self.assertEqual(ops.problems(op, raw["apps"]), [])
                self.assertIn(op["method"], ("GET", "POST"))
                self.assertIn(op["permission"], plugins.APP_OPERATIONS)
        self.assertEqual(len(ops.registry()[1]), len(raw["operations"]))

    def test_notifications_users_keys_and_commands_are_never_operations(self):
        _, all_ops = ops.registry()
        for op in all_ops.values():
            with self.subTest(op["id"]):
                self.assertFalse(any(w in op["path"].lower() for w in ("notification", "apikey", "auth/keys", "password", "/users/", "startup", "script")))
                if op["path"] == "/Users":
                    self.assertEqual(op["method"], "GET")

    def test_broken_entries_are_left_out(self):
        apps = {"jellyfin": {"name": "Jellyfin", "auth": "mediabrowser"}}
        good = {"id": "jellyfin.xx.yy", "app": "jellyfin", "permission": "jellyfin:read", "method": "GET", "path": "/X",
                "args": {}, "keep": {}, "rate": "6/hour", "gate": "none", "words": "Do x"}
        self.assertEqual(ops.problems(good, apps), [])
        for bad in ({"method": "DELETE"}, {"method": "PUT"}, {"path": "/X/../Users"}, {"path": "/X?y=1"},
                    {"path": "/X/{id}", "args": {"id": {"kind": "id", "pattern": "^[0-9]+$"}}},  # not required
                    {"path": "/X/{id}", "args": {"id": {"kind": "id", "pattern": "[0-9]+", "required": True}}},  # not whole
                    {"keep": {"api_key": "text"}}, {"keep": {"AccessToken": "text"}}, {"rate": "lots"},
                    {"permission": "reelix:read"}, {"permission": "jellyfin:key"}, {"app": "reelix"}, {"gate": "maybe"},
                    {"args": {"password": {"kind": "choice", "choices": {"a": "a"}}}}):
            with self.subTest(bad):
                self.assertNotEqual(ops.problems({**good, **bad}, apps), [])

    def test_a_plugin_cannot_add_an_operation(self):
        with self.assertRaises(LookupError):
            ops.find("jellyfin", "jellyfin.library.delete")
        with self.assertRaises(LookupError):
            ops.find("reelix", "jellyfin.library.refresh")  # another app's operation
        with self.assertRaises(LookupError):
            ops.find("../jellyfin", "jellyfin.library.refresh")


class Manifest(unittest.TestCase):
    def test_version_capability_and_the_example(self):
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")), (1, 33, 0))  # 1.34 added own apps
        self.assertGreaterEqual(tuple(map(int, api_v1.API_VERSION.split("."))), (1, 18, 0))
        self.assertEqual(plugin_capabilities.CAPABILITIES["app-operations"][1], "1.33")
        self.assertEqual(plugins.check(TESTER), [])

    def test_new_plugins_cannot_ask_for_whole_keys(self):
        for key in plugins.WHOLE_KEYS:
            for api in (">=1.33 <2.0", ">=1.33", ">1.34", ">=2.0"):
                with self.subTest(key=key, api=api):
                    self.assertTrue(any("1.33" in p for p in plugins.check({**TESTER, "starboard_api": api, "permissions": [key, "network:lan"]})))
            for api in (">=1.30 <2.0", None):  # an older plug-in keeps its key until 1.0
                m = {**TESTER, "permissions": [key, "network:lan"]}
                if api:
                    m["starboard_api"] = api
                else:
                    m.pop("starboard_api")
                with self.subTest(key=key, api=api):
                    self.assertFalse(any("1.33" in p for p in plugins.check(m)))

    def test_install_warning_and_labels(self):
        w = plugins.install_warning(TESTER)
        self.assertIn(plugins.APP_OPERATIONS_LINE, w["change"])
        self.assertTrue(any("refresh your libraries" in c and "never gets Jellyfin's key" in c for c in w["change"]))
        self.assertTrue(any("review each one first" in c for c in w["change"]))
        self.assertEqual(w["risk"], "high")  # jellyfin:manage
        self.assertEqual(plugins.install_warning({**TESTER, "permissions": ["jellyfin:refresh"]})["risk"], "low")
        words = plugins.permission_words({"permissions": ["jellyfin:key", "jellyfin:read"]})
        self.assertTrue(words[0]["whole_key"])
        self.assertNotIn("whole_key", words[1])


class Arguments(unittest.TestCase):
    def setUp(self):
        self.op = ops.find("jellyfin", "jellyfin.library.refresh")[1]

    def test_every_attack_in_the_list_is_refused_before_a_call(self):
        with open(os.path.join(EXAMPLE, "attacks.json"), encoding="utf-8") as f:
            attacks = [a for a in json.load(f)["attacks"] if a["status"] == 400 and "library.refresh" in a["path"]]
        self.assertGreaterEqual(len(attacks), 10)
        for a in attacks:
            body = {k: ("f" * 5000 if v == "LONG" else v.replace("LIB", LIB) if isinstance(v, str) else v) for k, v in a["body"].items()}
            with self.subTest(a["why"]), self.assertRaises(ops.Refused):
                ops.clean_args(self.op, body)

    def test_a_good_call_is_built_from_the_template_only(self):
        args = ops.clean_args(self.op, {"item_id": LIB})
        method, path, body = ops.build(self.op, args)
        self.assertEqual(method, "POST")
        self.assertTrue(path.startswith(f"/Items/{LIB}/Refresh?"))
        self.assertIn("MetadataRefreshMode=Default", path)
        self.assertIn("ReplaceAllMetadata=false", path)
        self.assertIsNone(body)
        full = ops.build(self.op, ops.clean_args(self.op, {"item_id": LIB, "mode": "full"}))[1]
        self.assertIn("MetadataRefreshMode=FullRefresh", full)

    def test_numbers_and_bodies(self):
        op = ops.find("reelix", "reelix.search.start")[1]
        for bad in ({"kind": "movie", "id": True}, {"kind": "movie", "id": "12"}, {"kind": "movie", "id": 0},
                    {"kind": "movie", "id": 10**13}, {"kind": "movie", "id": 1.5}, {"kind": "all", "id": 1}, {"id": 1}):
            with self.subTest(bad), self.assertRaises(ops.Refused):
                ops.clean_args(op, bad)
        self.assertEqual(ops.build(op, ops.clean_args(op, {"kind": "episode", "id": 42})), ("POST", "/search", {"kind": "episode", "ids": [42]}))


class Answers(unittest.TestCase):
    def test_only_kept_fields_of_their_kind_masked(self):
        op = ops.find("jellyfin", "jellyfin.libraries.list")[1]
        got = ops.keep(op, [{"Name": "Films password=hunter2hunter2", "ItemId": LIB.upper(), "ApiKey": JF_KEY, "CollectionType": 3},
                            {"Name": "x", "ItemId": "../../"}, "not a row"])
        self.assertEqual(got["items"][0]["ItemId"], LIB)
        self.assertNotIn("ApiKey", got["items"][0])
        self.assertNotIn("CollectionType", got["items"][0])  # a number where words were listed
        self.assertNotIn("hunter2", json.dumps(got))
        self.assertNotIn("ItemId", got["items"][1])
        self.assertEqual(len(got["items"]), 2)

    def test_rows_and_size_are_bounded(self):
        op = ops.find("jellyfin", "jellyfin.libraries.list")[1]
        got = ops.keep(op, [{"Name": "x" * 250, "ItemId": LIB}] * 2000)
        self.assertTrue(got["cut"])
        self.assertLessEqual(len(got["items"]), ops.MAX_ROWS)
        self.assertLessEqual(len(json.dumps(got)), ops.MAX_ANSWER + 100)

    def test_playing_without_people(self):
        op = ops.find("jellyfin", "jellyfin.playing.list")[1]
        got = ops.keep(op, [{"UserName": "Sam", "DeviceName": "Sam's phone", "Client": "Web", "NowPlayingItem": {"Name": "A film", "Id": LIB}},
                            {"UserName": "Alex"}])
        self.assertEqual(got["items"], [{"Client": "Web", "NowPlayingItem": {"Name": "A film", "Id": LIB}}])
        self.assertNotIn("Sam", json.dumps(got))


class Route(unittest.TestCase):
    """The route, end to end, on a real server, with the adversarial plug-in's own key."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="sbappops")
        auth.ITERATIONS = 1000
        for k in ("STARBOARD_HISTORY", "STARBOARD_SCHEDULE", "STARBOARD_WATCH", "STARBOARD_JOBS"):
            os.environ[k] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]
        cls.jf, cls.other = _fake(), _fake()
        FakeApp.elsewhere = f"http://127.0.0.1:{cls.other.server_address[1]}"
        cls.host_path = mock.patch.object(pa, "host_path", side_effect=lambda d, pid: f"/srv/sb/plugins/{pid}")
        cls.host_path.start()
        cls.keys = {}
        for m in (TESTER, {**TESTER, "id": "other-one", "name": "Other one", "permissions": ["network:lan"]}):
            pa.install(cls.tmp, m, "/srv/media")
            pa.set_state(cls.tmp, m["id"], "enabled")
            with open(os.path.join(pa.folder(cls.tmp, m["id"]), "key")) as f:
                cls.keys[m["id"]] = f.read().strip()

    @classmethod
    def tearDownClass(cls):
        cls.host_path.stop()
        cls.server.shutdown()
        cls.jf.shutdown()
        cls.other.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        ops.reset()
        self.addCleanup(ops.reset)
        FakeApp.seen, FakeApp.mode = [], ""
        self.app.config.data["services"] = [{"id": "jf", "type": "jellyfin", "name": "Jellyfin", "enabled": True,
                                             "url": f"http://127.0.0.1:{self.jf.server_address[1]}", "api_key": JF_KEY}]

    def post(self, path, body=None, key=None, method="POST", raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        conn.request(method, path, body=data, headers={"Authorization": f"Bearer {key or self.keys['app-ops-tester']}",
                                                       "Content-Type": "application/json"})
        r = conn.getresponse()
        text = r.read()
        conn.close()
        try:
            return r, json.loads(text or b"null")
        except ValueError:
            return r, text

    def op(self, name, body=None, **kw):
        return self.post(f"/api/v1/plugin/apps/{name.split('.')[0]}/{name}", {} if body is None else body, **kw)

    def test_the_attack_list(self):
        with open(os.path.join(EXAMPLE, "attacks.json"), encoding="utf-8") as f:
            attacks = json.load(f)["attacks"]
        for a in attacks:
            body = a.get("body")
            raw = None
            if body == "BIG":
                raw = json.dumps({"item_id": "a" * 70_000}).encode()
            elif isinstance(body, dict):
                body = {k: ("f" * 5000 if v == "LONG" else v.replace("LIB", LIB) if isinstance(v, str) else v) for k, v in body.items()}
            with self.subTest(a["why"]):
                r, _ = self.post(a["path"], body, method=a.get("method", "POST"), raw=raw)
                self.assertEqual(r.status, a["status"])
        self.assertEqual(FakeApp.seen, [])  # not one reached the app

    def test_a_good_read_keeps_only_listed_fields_and_never_the_key(self):
        r, out = self.op("jellyfin.libraries.list")
        self.assertEqual(r.status, 200, out)
        self.assertEqual(out["items"][0]["ItemId"], LIB)
        text = json.dumps(out)
        for private in (JF_KEY, "hunter2", "/media/films", "abcdefabcdefabcdefabcdef1234", "LibraryOptions", "DROP TABLE"):
            self.assertNotIn(private, text)
        self.assertEqual(FakeApp.seen[0]["headers"]["Authorization"], f'MediaBrowser Token="{JF_KEY}"')
        self.assertEqual(FakeApp.seen[0]["path"], "/Library/VirtualFolders")

    def test_a_refresh_runs_and_is_recorded_and_audited_without_secrets(self):
        r, out = self.op("jellyfin.library.refresh", {"item_id": LIB, "mode": "full"})
        self.assertEqual((r.status, out), (200, {"ok": True}))
        self.assertTrue(FakeApp.seen[-1]["path"].startswith(f"/Items/{LIB}/Refresh?"))
        rec = ops.record_of(self.tmp, "app-ops-tester")
        self.assertEqual(rec[0]["operation"], "jellyfin.library.refresh")
        self.assertEqual(rec[0]["result"], "Done")
        with open(os.path.join(self.tmp, "logs", "audit.jsonl"), encoding="utf-8") as f:
            audit = f.read()
        self.assertIn('"plugin_app_call"', audit)
        for secret in (JF_KEY, self.keys["app-ops-tester"], LIB):
            self.assertNotIn(secret, audit)
        for name in os.listdir(pa.folder(self.tmp, "app-ops-tester")):
            path = os.path.join(pa.folder(self.tmp, "app-ops-tester"), name)
            if name == "app-calls.jsonl":
                with open(path, encoding="utf-8") as f:
                    self.assertNotIn(JF_KEY, f.read())
        self.assertFalse(os.path.exists(os.path.join(pa.folder(self.tmp, "app-ops-tester"), "jellyfin.json")))

    def test_keys_that_are_not_the_plugins_own(self):
        person, public = api_v1.create_key(self.tmp, "A person's key", "manage", ["apps", "library"])
        r, _ = self.op("jellyfin.libraries.scan", key=person)
        self.assertEqual(r.status, 404)
        r, _ = self.op("jellyfin.libraries.scan", key=self.keys["other-one"])  # another plug-in, not approved
        self.assertEqual(r.status, 404)
        r, _ = self.op("jellyfin.libraries.scan", key="sb_" + "0" * 40)  # no such key
        self.assertEqual(r.status, 401)
        api_v1.revoke_key(self.tmp, public["id"])
        r, _ = self.op("jellyfin.libraries.scan", key=person)
        self.assertEqual(r.status, 401)
        pa.set_state(self.tmp, "app-ops-tester", "disabled")
        try:
            r, _ = self.op("jellyfin.libraries.scan")
            self.assertEqual(r.status, 404)
        finally:
            pa.set_state(self.tmp, "app-ops-tester", "enabled")
        self.assertEqual(FakeApp.seen, [])

    def test_a_redirect_is_not_followed_and_the_key_stays_home(self):
        FakeApp.mode = "redirect"
        r, out = self.op("jellyfin.libraries.list")
        self.assertEqual(r.status, 502)
        self.assertIn("redirect", out["detail"])
        self.assertEqual([s["port"] for s in FakeApp.seen], [self.jf.server_address[1]])  # the other host got nothing

    def test_the_address_saved_now_is_used(self):
        self.app.config.data["services"][0]["url"] = FakeApp.elsewhere
        r, _ = self.op("jellyfin.libraries.list")
        self.assertEqual(r.status, 200)
        self.assertEqual([s["port"] for s in FakeApp.seen], [self.other.server_address[1]])

    def test_no_app_saved(self):
        self.app.config.data["services"] = []
        r, out = self.op("jellyfin.libraries.list")
        self.assertEqual((r.status, out["code"]), (409, "not_set_up"))

    def test_a_burst_over_the_bucket_gets_429(self):
        for _ in range(6):
            self.assertEqual(self.op("jellyfin.libraries.scan")[0].status, 200)
        r, out = self.op("jellyfin.libraries.scan")
        self.assertEqual(r.status, 429)
        self.assertGreater(int(r.getheader("Retry-After")), 60)
        self.assertEqual(len(FakeApp.seen), 6)

    def test_one_call_at_a_time_for_each_plugin(self):
        FakeApp.mode = "slow"
        got = []
        with mock.patch.object(ops, "BUSY_WAIT", 0.2):
            threads = [threading.Thread(target=lambda: got.append(self.op("jellyfin.libraries.list")[0].status)) for _ in range(3)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(sorted(got), [200, 429, 429])
        self.assertEqual(len(FakeApp.seen), 1)

    def test_the_person_gate(self):
        r, out = self.op("jellyfin.task.run", {"task_id": TASK})
        self.assertEqual(r.status, 200)
        rid = out["waiting"]
        self.assertEqual(FakeApp.seen, [])  # it did not run
        services_list = self.app.config.data["services"]
        shown = ops.waiting("app-ops-tester", services_list)
        self.assertEqual(shown[0]["lines"], [{"label": "Task", "value": TASK}])
        good = shown[0]["fingerprint"]
        self.assertEqual(ops.waiting("other-one", services_list), [])  # another plug-in's page shows nothing
        with self.assertRaises(LookupError):
            ops.decide(self.tmp, "other-one", rid, "run", good, services_list)  # another plug-in's request
        with self.assertRaises(ops.Changed):
            ops.decide(self.tmp, "app-ops-tester", rid, "run", "0" * 64, services_list)
        self.assertEqual(FakeApp.seen, [])
        with self.assertRaises(LookupError):  # a refused request is gone: the plug-in must ask again
            ops.decide(self.tmp, "app-ops-tester", rid, "run", good, services_list)
        rid = self.op("jellyfin.task.run", {"task_id": TASK})[1]["waiting"]
        good = ops.waiting("app-ops-tester", services_list)[0]["fingerprint"]
        services_list[0]["url"] = FakeApp.elsewhere  # the address changed after the review
        with self.assertRaises(ops.Changed):
            ops.decide(self.tmp, "app-ops-tester", rid, "run", good, services_list)
        services_list[0]["url"] = f"http://127.0.0.1:{self.jf.server_address[1]}"
        rid = self.op("jellyfin.task.run", {"task_id": TASK})[1]["waiting"]
        good = ops.waiting("app-ops-tester", services_list)[0]["fingerprint"]
        self.assertEqual(ops.decide(self.tmp, "app-ops-tester", rid, "run", good, services_list)["ok"], True)
        self.assertEqual([s["path"] for s in FakeApp.seen], [f"/ScheduledTasks/Running/{TASK}"])
        with self.assertRaises(LookupError):  # replayed after it ran
            ops.decide(self.tmp, "app-ops-tester", rid, "run", good, services_list)
        self.assertEqual(len(FakeApp.seen), 1)
        rid = self.op("jellyfin.task.run", {"task_id": TASK})[1]["waiting"]
        self.assertEqual(ops.decide(self.tmp, "app-ops-tester", rid, "decline", None, services_list)["said"], "Declined. Nothing was changed")
        self.assertEqual(len(FakeApp.seen), 1)

    def test_at_most_five_wait(self):
        for _ in range(ops.MAX_WAITING):
            self.assertEqual(self.op("jellyfin.task.run", {"task_id": TASK})[0].status, 200)
        r, out = self.op("jellyfin.task.run", {"task_id": TASK})
        self.assertEqual((r.status, out["code"]), (409, "too_many_waiting"))

    def test_a_removed_plugin_leaves_nothing_behind(self):
        self.op("jellyfin.task.run", {"task_id": TASK})
        ops.forget("app-ops-tester")
        self.assertEqual(ops.waiting("app-ops-tester", self.app.config.data["services"]), [])
        self.assertEqual(ops._buckets, {})


class PageRoute(unittest.TestCase):
    """The plug-in page: the record and the review, signed in, with Starboard's password."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="sbappopspage")
        auth.ITERATIONS = 1000
        for k in ("STARBOARD_HISTORY", "STARBOARD_SCHEDULE", "STARBOARD_WATCH", "STARBOARD_JOBS"):
            os.environ[k] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]
        cls.jf = _fake()
        cls.host_path = mock.patch.object(pa, "host_path", side_effect=lambda d, pid: f"/srv/sb/plugins/{pid}")
        cls.host_path.start()
        pa.install(cls.tmp, TESTER, "/srv/media")
        pa.set_state(cls.tmp, TESTER["id"], "enabled")
        cls.cookie = None
        r, _ = cls.request(cls, "POST", "/api/setup", {"token": cls.app.setup_token, "password": "correct horse battery"})
        cls.cookie = r.getheader("Set-Cookie").split(";")[0]

    @classmethod
    def tearDownClass(cls):
        cls.host_path.stop()
        cls.server.shutdown()
        cls.jf.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Content-Type": "application/json", "X-Starboard": "1"}
        if self.cookie:
            h["Cookie"] = self.cookie
        conn.request(method, path, json.dumps(body) if body is not None else None, h)
        r = conn.getresponse()
        raw = r.read()
        conn.close()
        return r, json.loads(raw or b"null")

    def setUp(self):
        ops.reset()
        FakeApp.seen, FakeApp.mode = [], ""
        self.app.config.data["services"] = [{"id": "jf", "type": "jellyfin", "name": "Jellyfin", "enabled": True,
                                             "url": f"http://127.0.0.1:{self.jf.server_address[1]}", "api_key": JF_KEY}]

    def test_review_needs_the_password_and_the_fingerprint(self):
        services_list = self.app.config.data["services"]
        ops.ask(self.tmp, {"id": "app-ops-tester"}, TESTER["permissions"], services_list, "jellyfin", "jellyfin.task.run", {"task_id": TASK})
        r, page = self.request("GET", "/api/plugins/app-ops-tester/app-calls")
        self.assertEqual(r.status, 200)
        w = page["waiting"][0]
        self.assertNotIn(JF_KEY, json.dumps(page))
        r, out = self.request("POST", f"/api/plugins/app-ops-tester/app-calls/{w['id']}", {"decision": "run", "password": "wrong", "fingerprint": w["fingerprint"]})
        self.assertEqual(r.status, 401)
        self.assertEqual(FakeApp.seen, [])
        self.assertEqual(len(ops.waiting("app-ops-tester", services_list)), 1)  # a wrong password leaves it waiting
        r, out = self.request("POST", f"/api/plugins/app-ops-tester/app-calls/{w['id']}",
                              {"decision": "run", "password": "correct horse battery", "fingerprint": w["fingerprint"]})
        self.assertEqual(r.status, 200, out)
        self.assertEqual(len(FakeApp.seen), 1)
        r, _ = self.request("POST", f"/api/plugins/app-ops-tester/app-calls/{w['id']}",
                            {"decision": "run", "password": "correct horse battery", "fingerprint": w["fingerprint"]})
        self.assertEqual(r.status, 404)
        r, page = self.request("GET", "/api/plugins/app-ops-tester/app-calls")
        self.assertEqual(page["calls"][0]["result"], "Done after review")
        self.assertEqual(page["calls"][0]["by"], "person")

    def test_signed_out_gets_nothing(self):
        cookie, PageRoute.cookie = PageRoute.cookie, None
        try:
            r, _ = self.request("GET", "/api/plugins/app-ops-tester/app-calls")
            self.assertIn(r.status, (401, 403))
        finally:
            PageRoute.cookie = cookie


if __name__ == "__main__":
    unittest.main()
