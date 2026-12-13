"""People in the media server's Administration (#299): pause, resume, make or end an administrator, remove. Against recorded
answers of Jellyfin's and Emby's account calls (nothing real is changed). The server must never be left without an
administrator who can sign in, Remove must be confirmed, and each change is written to the audit log with no key in it."""
import http.client
import json
import os
import tempfile
import threading
import unittest
from unittest import mock

from starboard import auth, mediaserver, services
from starboard.mediaservers import emby, plex

JF = {"id": "jellyfin", "name": "Jellyfin", "type": "jellyfin", "url": "http://127.0.0.1:8096", "api_key": "made-up-key-9915", "enabled": True}
EMBY = {"id": "emby", "name": "Emby", "type": "emby", "url": "http://127.0.0.1:8097", "api_key": "made-up-emby-9915", "enabled": True}


class Fake:
    """Jellyfin's (or Emby's, under /emby) account calls: a list, one account's policy, a policy change and a removal."""

    def __init__(self, prefix=""):
        self.prefix, self.calls = prefix, []
        self.users = {
            "u1": {"Id": "u1", "Name": "Sam", "LastActivityDate": "2026-12-10T09:00:00Z", "Policy": {"IsAdministrator": True, "IsDisabled": False, "IsHidden": False, "EnableAllFolders": True}},
            "u2": {"Id": "u2", "Name": "Alex", "Policy": {"IsAdministrator": False, "IsDisabled": False, "IsHidden": True}},
            "u3": {"Id": "u3", "Name": "Kit", "Policy": {"IsAdministrator": False, "IsDisabled": True, "IsHidden": False}},
            "u4": {"Id": "u4", "Name": "Pat", "Policy": {"IsAdministrator": True, "IsDisabled": True}},
        }

    def __call__(self, service, req, timeout):
        path = "/" + req.full_url.split("/", 3)[3]
        path = path[len(self.prefix):] if path.startswith(self.prefix) else path
        body = json.loads(req.data) if req.data else None
        self.calls.append((req.get_method(), path, body))
        if path == "/Users" and req.get_method() == "GET":
            return [dict(u) for u in self.users.values()]
        parts = path.strip("/").split("/")
        if parts[:1] == ["Users"] and len(parts) >= 2 and parts[1] in self.users:
            u = self.users[parts[1]]
            if len(parts) == 2 and req.get_method() == "GET":
                return {k: (dict(v) if isinstance(v, dict) else v) for k, v in u.items()}
            if len(parts) == 2 and req.get_method() == "DELETE":
                del self.users[parts[1]]
                return ""
            if len(parts) == 3 and parts[2] == "Policy" and req.get_method() == "POST":
                u["Policy"] = body
                return ""
        raise AssertionError((req.get_method(), path))


class Server:
    cls, svc, prefix = mediaserver.Jellyfin, JF, ""

    def setUp(self):
        self.fake = Fake(self.prefix)
        p = mock.patch.object(services, "_fetch", side_effect=self.fake)
        p.start()
        self.addCleanup(p.stop)
        self.one, self.list = self.cls(), [self.svc]

    def changes(self):
        return [c for c in self.fake.calls if c[0] != "GET"]

    def test_the_people_are_listed_with_their_rights_and_state(self):
        got = {r["name"]: r for r in self.one.admin_users(self.list)}
        self.assertEqual((got["Sam"]["admin"], got["Sam"]["paused"], got["Sam"]["seen"]), (True, False, "2026-12-10T09:00:00Z"))
        self.assertEqual((got["Alex"]["hidden"], got["Alex"]["seen"]), (True, ""))
        self.assertTrue(got["Kit"]["paused"] and not got["Kit"]["admin"])
        self.assertEqual(set(got["Sam"]), {"id", "name", "admin", "paused", "hidden", "seen"})

    def test_pause_changes_only_that_one_flag_and_keeps_the_rest_of_the_policy(self):
        got = self.one.admin_users_change(self.list, ["u2"], "pause")
        self.assertEqual((got["changed"], got["skipped"]), (1, []))
        self.assertEqual(self.changes(), [("POST", "/Users/u2/Policy", {"IsAdministrator": False, "IsDisabled": True, "IsHidden": True})])

    def test_resume_admin_and_end_admin(self):
        self.one.admin_users_change(self.list, ["u3"], "resume")
        self.one.admin_users_change(self.list, ["u2"], "admin")
        self.one.admin_users_change(self.list, ["u4"], "not_admin")
        self.assertEqual(self.fake.users["u3"]["Policy"]["IsDisabled"], False)
        self.assertEqual(self.fake.users["u2"]["Policy"]["IsAdministrator"], True)
        self.assertEqual(self.fake.users["u4"]["Policy"]["IsAdministrator"], False)

    def test_remove_deletes_and_a_change_that_is_already_true_is_skipped_with_a_reason(self):
        got = self.one.admin_users_change(self.list, ["u3", "u2", "u2", "zzz"], "remove")
        self.assertEqual(got["changed"], 2)
        self.assertEqual([c[1] for c in self.changes()], ["/Users/u3", "/Users/u2"])
        got = self.one.admin_users_change(self.list, ["u4"], "pause")  # Pat is paused already
        self.assertEqual((got["changed"], [s["why"] for s in got["skipped"]]), (0, ["Already paused"]))

    def test_the_server_is_never_left_without_an_administrator_who_can_sign_in(self):
        for ids, what in ((["u1"], "pause"), (["u1"], "remove"), (["u1"], "not_admin")):
            with self.assertRaises(ValueError) as e:
                self.one.admin_users_change(self.list, ids, what)
            self.assertIn("no administrator who can sign in", str(e.exception))
        self.assertEqual(self.changes(), [], "nothing was sent")
        self.one.admin_users_change(self.list, ["u2"], "admin")  # a second one first, then the first may go
        self.assertEqual(self.one.admin_users_change(self.list, ["u1"], "pause")["changed"], 1)

    def test_bad_input_is_refused_before_anything_is_sent(self):
        for ids, what in (([], "pause"), (["u2"], "delete"), (["u2/../x"], "pause"), ([f"u{i}" for i in range(201)], "pause")):
            with self.assertRaises(ValueError):
                self.one.admin_users_change(self.list, ids, what)
        self.assertEqual(self.changes(), [])

    def test_an_account_that_has_gone_is_skipped_not_an_error(self):
        got = self.one.admin_users_change(self.list, ["gone", "u2"], "pause")
        self.assertEqual((got["changed"], [s["id"] for s in got["skipped"]]), (1, ["gone"]))


class JellyfinUsers(Server, unittest.TestCase):
    pass


class EmbyUsers(Server, unittest.TestCase):
    cls, svc, prefix = emby.Emby, EMBY, "/emby"


class Offered(unittest.TestCase):
    def test_only_jellyfin_offers_it_and_the_others_say_why(self):
        self.assertIn("admin_users", mediaserver.Jellyfin.capabilities)
        for cls in (emby.Emby, plex.Plex):
            self.assertNotIn("admin_users", cls.capabilities)
            row = [r for r in cls().capability_rows() if r["id"] == "admin_users"][0]
            self.assertFalse(row["can"])
            self.assertTrue(len(row["why"]) > 20, cls.name)
        with self.assertRaises(services.ServiceError):
            plex.Plex().admin_users([])
        data = {"extras": {"media_server": "emby"}, "services": [EMBY]}
        with self.assertRaises(LookupError):
            mediaserver.admin_users_change(data, ["u2"], "pause")
        self.assertNotIn("users", mediaserver.admin_overview(data)["parts"])
        self.assertIn("users", mediaserver.admin_overview({"extras": {}, "services": [JF]})["parts"])

    def test_the_words_say_how_many(self):
        fake = Fake()
        with mock.patch.object(services, "_fetch", side_effect=fake):
            data = {"extras": {}, "services": [JF]}
            got = mediaserver.admin_users_change(data, ["u2", "u3"], "pause")
        self.assertEqual(got["said"], "1 person paused in Jellyfin. 1 left as they were")


class Route(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from starboard.server import make_server
        cls.tmp = tempfile.TemporaryDirectory()
        auth.ITERATIONS = 1000
        for k in ("STARBOARD_HISTORY", "STARBOARD_SCHEDULE", "STARBOARD_WATCH", "STARBOARD_JOBS"):
            os.environ[k] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp.name)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        conn.request("POST", "/api/setup", json.dumps({"token": cls.app.setup_token, "password": "correct horse battery"}), {"Content-Type": "application/json", "X-Starboard": "1"})
        r = conn.getresponse()
        r.read()
        conn.close()
        cls.cookie = r.getheader("Set-Cookie").split(";")[0]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def call(self, method, path, body=None, cookie=True):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Content-Type": "application/json", "X-Starboard": "1", **({"Cookie": self.cookie} if cookie else {})}
        conn.request(method, path, json.dumps(body) if body is not None else None, headers)
        r = conn.getresponse()
        raw = r.read()
        conn.close()
        return r.status, json.loads(raw) if raw[:1] in (b"{", b"[") else raw

    def setUp(self):
        self.app.config.data["services"] = [JF]
        self.app.config.data["extras"].pop("media_server", None)
        self.fake = Fake()
        p = mock.patch.object(services, "_fetch", side_effect=self.fake)
        p.start()
        self.addCleanup(p.stop)

    def test_it_needs_a_signed_in_person_and_remove_needs_confirming(self):
        self.assertIn(self.call("POST", "/api/media-server/admin/users", {"ids": ["u2"], "what": "pause"}, cookie=False)[0], (401, 403))
        status, got = self.call("POST", "/api/media-server/admin/users", {"ids": ["u2"], "what": "remove"})
        self.assertEqual(status, 400)
        self.assertIn("Confirm", got["error"])
        self.assertEqual([c for c in self.fake.calls if c[0] != "GET"], [])

    def test_the_list_and_a_change_and_the_audit_line(self):
        status, got = self.call("GET", "/api/media-server/admin/users")
        self.assertEqual((status, [r["name"] for r in got["rows"]]), (200, ["Sam", "Alex", "Kit", "Pat"]))
        status, got = self.call("POST", "/api/media-server/admin/users", {"ids": ["u2", "u3"], "what": "pause"})
        self.assertEqual((status, got["changed"], got["said"]), (200, 1, "1 person paused in Jellyfin. 1 left as they were"))
        self.assertNotIn("done", got)
        with open(os.path.join(self.tmp.name, "logs", "audit.jsonl")) as f:
            lines = [json.loads(x) for x in f if "media_server_user_" in x]
        self.assertEqual([(x["what"], x["target"]) for x in lines], [("media_server_user_pause", "u2")])
        self.assertNotIn(JF["api_key"], json.dumps(lines))

    def test_a_refused_change_is_a_400_in_words(self):
        status, got = self.call("POST", "/api/media-server/admin/users", {"ids": ["u1"], "what": "pause"})
        self.assertEqual(status, 400)
        self.assertIn("no administrator who can sign in", got["error"])


if __name__ == "__main__":
    unittest.main()
