"""Playback, devices, network, API keys, name and sign-in message, and backups in the media server's Administration (#299), against
recorded answers of Jellyfin's calls (nothing real is changed). A key is never shown, Starboard's own key is never revoked, a setting
that can cut people off needs confirming, each change is one line in the audit log, and a server that does not offer a part says why."""
import http.client
import json
import os
import tempfile
import threading
import unittest
from unittest import mock

from starboard import app_adapters, auth, mediaserver, services
from starboard.mediaservers import emby, plex

JF = {"id": "jellyfin", "name": "Jellyfin", "type": "jellyfin", "url": "http://127.0.0.1:8096", "api_key": "made-up-key-7731", "enabled": True}
OTHER_KEY = "other-secret-token-4412"


class Fake:
    def __init__(self):
        self.calls = []
        self.enc = {"HardwareAccelerationType": "none", "EnableHardwareEncoding": True, "EnableTonemapping": False, "EnableThrottling": False, "EncodingThreadCount": -1, "TranscodingTempPath": "/cache"}
        self.net = {"EnableRemoteAccess": True, "EnableUPnP": False, "InternalHttpPort": 8096, "RequireHttps": False, "BaseUrl": "/jf"}
        self.system = {"ServerName": "Harbour", "UICulture": "en-GB"}
        self.brand = {"LoginDisclaimer": "Welcome", "CustomCss": ".x{}"}
        self.devices = [{"Id": "d1", "Name": "Lounge TV", "AppName": "Jellyfin Android TV", "AppVersion": "0.18", "LastUserName": "Sam", "DateLastActivity": "2026-12-10T09:00:00Z"},
                        {"Id": "d2", "Name": "Phone", "AppName": "Jellyfin Mobile", "LastUserName": "Alex"}, {"Id": "bad/id", "Name": "x"}]
        self.keys = [{"AccessToken": JF["api_key"], "AppName": "Starboard", "DateCreated": "2026-11-01T00:00:00Z"},
                     {"AccessToken": OTHER_KEY, "AppName": "Old script", "DateCreated": "2026-10-01T00:00:00Z"}]
        self.backups = [{"Path": "/config/data/backups/jellyfin-backup-1.zip", "DateCreated": "2026-12-01T00:00:00Z", "ServerVersion": "10.11.0"},
                        {"Path": "/config/data/backups/jellyfin-backup-2.zip", "DateCreated": "2026-12-08T00:00:00Z", "ServerVersion": "10.11.1"}]

    def __call__(self, service, req, timeout):
        path = "/" + req.full_url.split("/", 3)[3]
        method, body = req.get_method(), (json.loads(req.data) if req.data else None)
        self.calls.append((method, path, body))
        tables = {"/System/Configuration/encoding": self.enc, "/System/Configuration/network": self.net, "/System/Configuration": self.system, "/Branding/Configuration": self.brand}
        if path in tables and method == "GET":
            return dict(tables[path])
        if method == "POST" and path in ("/System/Configuration/encoding", "/System/Configuration/network", "/System/Configuration"):
            tables[path].clear()
            tables[path].update(body)
            return ""
        if method == "POST" and path == "/System/Configuration/branding":
            self.brand.update(body)
            return ""
        if path == "/Devices" and method == "GET":
            return {"Items": self.devices}
        if path.startswith("/Devices?id=") and method == "DELETE":
            self.devices = [d for d in self.devices if d["Id"] != path.split("=", 1)[1]]
            return ""
        if path == "/Auth/Keys" and method == "GET":
            return {"Items": self.keys}
        if path.startswith("/Auth/Keys/") and method == "DELETE":
            self.keys = [k for k in self.keys if k["AccessToken"] != path.rsplit("/", 1)[1]]
            return ""
        if path == "/Backup" and method == "GET":
            return list(self.backups)
        if path == "/Backup/Create" and method == "POST":
            return ""
        raise AssertionError((method, path))

    def changes(self):
        return [c for c in self.calls if c[0] != "GET"]


class Base(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        p = mock.patch.object(services, "_fetch", side_effect=self.fake)
        p.start()
        self.addCleanup(p.stop)
        self.one, self.list = mediaserver.Jellyfin(), [JF]


class Settings(Base):
    def test_playback_lists_its_settings_with_their_kinds(self):
        rows = {r["key"]: r for r in self.one.admin_playback(self.list)}
        self.assertEqual(rows["hardware"]["kind"], "choice")
        self.assertEqual(rows["hardware"]["value"], "none")
        self.assertTrue(rows["hardware_encoding"]["value"] is True and rows["tone_mapping"]["value"] is False)
        self.assertNotIn("EncodingThreadCount", json.dumps(rows))

    def test_one_change_sends_the_whole_object_back_with_only_that_one_changed(self):
        got = self.one.admin_setting_set(self.list, "playback", "hardware", "vaapi")
        self.assertEqual(got["value"], "vaapi")
        self.assertEqual(self.fake.changes(), [("POST", "/System/Configuration/encoding", {**Fake().enc, "HardwareAccelerationType": "vaapi"})])
        self.one.admin_setting_set(self.list, "playback", "throttling", True)
        self.assertTrue(self.fake.enc["EnableThrottling"])
        self.assertEqual(self.fake.enc["TranscodingTempPath"], "/cache")

    def test_bad_values_and_facts_are_refused_before_anything_is_sent(self):
        for part, key, value in (("playback", "hardware", "magic"), ("playback", "tone_mapping", "yes"), ("playback", "nothing", True), ("network", "http_port", 80),
                                 ("branding", "name", ""), ("branding", "name", "a\nb"), ("branding", "message", "x" * 301), ("nowhere", "x", True)):
            with self.assertRaises(ValueError, msg=(part, key)):
                self.one.admin_setting_set(self.list, part, key, value)
        self.assertEqual(self.fake.changes(), [])

    def test_network_shows_ports_as_facts_and_changes_remote_access(self):
        rows = {r["key"]: r for r in self.one.admin_network(self.list)}
        self.assertEqual((rows["http_port"]["kind"], rows["http_port"]["value"]), ("fact", "8096"))
        self.assertEqual(rows["https"]["value"], "no")
        self.one.admin_setting_set(self.list, "network", "remote", False)
        self.assertFalse(self.fake.net["EnableRemoteAccess"])

    def test_name_goes_to_the_system_object_and_the_message_to_the_branding_call(self):
        self.one.admin_setting_set(self.list, "branding", "name", "  Den  ")
        self.one.admin_setting_set(self.list, "branding", "message", "")
        self.assertEqual((self.fake.system["ServerName"], self.fake.system["UICulture"]), ("Den", "en-GB"))
        self.assertEqual((self.fake.brand["LoginDisclaimer"], self.fake.brand["CustomCss"]), ("", ".x{}"))

    def test_the_words_and_the_confirm_rule(self):
        data = {"extras": {}, "services": [JF]}
        with self.assertRaises(ValueError) as e:
            mediaserver.admin_setting(data, "network", "remote", False)
        self.assertIn("Confirm", str(e.exception))
        self.assertEqual(self.fake.changes(), [])
        got = mediaserver.admin_setting(data, "network", "remote", False, True)
        self.assertEqual(got["said"], "Allow remote access is now off in Jellyfin")
        got = mediaserver.admin_setting(data, "playback", "hardware", "qsv")
        self.assertEqual(got["said"], "Hardware that converts video is now Intel Quick Sync in Jellyfin")


class Items(Base):
    def test_devices_are_listed_and_a_bad_id_is_left_out(self):
        got = self.one.admin_devices(self.list)
        self.assertEqual([d["id"] for d in got], ["d1", "d2"])
        self.assertEqual((got[0]["app"], got[0]["user"]), ("Jellyfin Android TV", "Sam"))

    def test_signing_out_deletes_each_and_skips_what_has_gone(self):
        got = self.one.admin_devices_change(self.list, ["d2", "zz"], "remove")
        self.assertEqual((got["changed"], [s["id"] for s in got["skipped"]]), (1, ["zz"]))
        self.assertEqual(self.fake.changes(), [("DELETE", "/Devices?id=d2", None)])
        for ids, what in (([], "remove"), (["d1"], "pause"), (["a/b"], "remove")):
            with self.assertRaises(ValueError):
                self.one.admin_devices_change(self.list, ids, what)

    def test_a_key_is_never_shown_and_starboards_own_is_marked(self):
        rows = self.one.admin_keys(self.list)
        blob = json.dumps(rows)
        self.assertNotIn(OTHER_KEY, blob)
        self.assertNotIn(JF["api_key"], blob)
        self.assertEqual([(r["app"], r["own"]) for r in rows], [("Starboard", True), ("Old script", False)])
        self.assertTrue(all(len(r["id"]) == 12 for r in rows))

    def test_revoking_goes_by_the_handle_and_never_touches_starboards_own_key(self):
        rows = {r["app"]: r["id"] for r in self.one.admin_keys(self.list)}
        got = self.one.admin_keys_change(self.list, [rows["Starboard"], rows["Old script"], "0" * 12], "revoke")
        self.assertEqual(got["changed"], 1)
        self.assertEqual(sorted(s["why"] for s in got["skipped"]), ["That is the key Starboard uses, so it stays", "That key is not there any more"])
        self.assertEqual(self.fake.changes(), [("DELETE", f"/Auth/Keys/{OTHER_KEY}", None)])
        self.assertEqual([k["AppName"] for k in self.fake.keys], ["Starboard"])
        with self.assertRaises(ValueError):
            self.one.admin_keys_change(self.list, [OTHER_KEY], "revoke")  # a key itself is not a handle

    def test_backups_are_listed_newest_first_and_one_is_asked_for(self):
        got = self.one.admin_backups(self.list)
        self.assertEqual([b["name"] for b in got], ["jellyfin-backup-2.zip", "jellyfin-backup-1.zip"])
        self.assertEqual(got[0]["what"], "Server 10.11.1")
        self.assertEqual(self.one.admin_backup_create(self.list), {"asked": True})
        self.assertEqual(self.fake.changes()[0][:2], ("POST", "/Backup/Create"))

    def test_an_old_jellyfin_without_backups_says_so(self):
        with mock.patch.object(services, "_fetch", side_effect=services.ServiceError("answered 404")):
            with self.assertRaises(services.ServiceError) as e:
                self.one.admin_backups(self.list)
        self.assertIn("10.11 or later", str(e.exception))


class Offered(unittest.TestCase):
    NEW = ("admin_playback", "admin_devices", "admin_network", "admin_keys", "admin_branding", "admin_backups")

    def test_jellyfin_offers_all_and_the_others_say_why_not(self):
        for c in self.NEW:
            self.assertIn(c, mediaserver.Jellyfin.capabilities)
            for cls in (emby.Emby, plex.Plex):
                if cls is emby.Emby and c == "admin_devices":  # tried on a real Emby (DASH-887)
                    continue
                self.assertNotIn(c, cls.capabilities)
                row = [r for r in cls().capability_rows() if r["id"] == c][0]
                self.assertFalse(row["can"])
                self.assertGreater(len(row["why"]), 30, (cls.name, c))
        data = {"extras": {"media_server": "plex"}, "services": [{"id": "plex", "type": "plex", "url": "http://x", "api_key": "k", "enabled": True}]}
        with self.assertRaises(LookupError):
            mediaserver.admin_setting(data, "playback", "hardware", "vaapi")
        for idea in ("devices", "keys", "backups"):  # the shared pages offer only what the capabilities say (DASH-857)
            self.assertNotIn(idea, app_adapters.load("plex").ideas())

    def test_coverage_says_where_each_part_is_done(self):
        by = {r["job"]: r for r in mediaserver.Jellyfin().admin_coverage()}
        for job in ("Devices: list and sign out", "API keys: list and revoke (a key is never shown)", "Remote access and UPnP", "Server name and the sign-in message"):
            self.assertEqual(by[job]["who"], "starboard", job)
        self.assertEqual(by["Backup of the server's own data: restore one"]["who"], "server")  # decided at G1 (MAYBES.md)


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
        c = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        c.request("POST", "/api/setup", json.dumps({"token": cls.app.setup_token, "password": "correct horse battery"}), {"Content-Type": "application/json", "X-Starboard": "1"})
        r = c.getresponse()
        r.read()
        c.close()
        cls.cookie = r.getheader("Set-Cookie").split(";")[0]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def call(self, method, path, body=None, cookie=True):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(method, path, json.dumps(body) if body is not None else None, {"Content-Type": "application/json", "X-Starboard": "1", **({"Cookie": self.cookie} if cookie else {})})
        r = c.getresponse()
        raw = r.read()
        c.close()
        return r.status, json.loads(raw) if raw[:1] in (b"{", b"[") else raw

    def setUp(self):
        self.app.config.data["services"] = [JF]
        self.app.config.data["extras"].pop("media_server", None)
        self.fake = Fake()
        p = mock.patch.object(services, "_fetch", side_effect=self.fake)
        p.start()
        self.addCleanup(p.stop)

    def audit(self):
        try:
            with open(os.path.join(self.tmp.name, "logs", "audit.jsonl")) as f:
                return [json.loads(x) for x in f if "media_server_" in x or "shared_" in x]
        except OSError:
            return []

    def test_every_post_needs_a_signed_in_person(self):
        self.assertIn(self.call("POST", "/api/media-server/admin/setting", {}, cookie=False)[0], (401, 403))
        for part in ("devices/sign_out", "keys/revoke", "backups/make"):
            self.assertIn(self.call("POST", f"/api/shared/jellyfin/{part}", {}, cookie=False)[0], (401, 403))

    def test_the_parts_are_read_and_no_key_is_in_any_answer(self):
        for part in ("media-server/admin/playback", "shared/jellyfin/devices", "media-server/admin/network", "shared/jellyfin/keys", "media-server/admin/branding", "shared/jellyfin/backups"):
            status, got = self.call("GET", f"/api/{part}")
            self.assertEqual(status, 200, part)
            self.assertNotIn(OTHER_KEY, json.dumps(got))
            self.assertNotIn(JF["api_key"], json.dumps(got))

    def test_a_setting_is_applied_audited_without_its_value_and_remote_access_asks_first(self):
        before = len(self.audit())
        status, got = self.call("POST", "/api/media-server/admin/setting", {"part": "branding", "key": "message", "value": "Private words"})
        self.assertEqual((status, got["said"]), (200, "Message on the sign-in page is now Private words in Jellyfin"))
        lines = self.audit()[before:]
        self.assertEqual([(x["what"], x["target"]) for x in lines], [("media_server_setting", "branding.message")])
        self.assertNotIn("Private words", json.dumps(lines))
        status, got = self.call("POST", "/api/media-server/admin/setting", {"part": "network", "key": "remote", "value": False})
        self.assertEqual(status, 400)
        self.assertTrue(self.fake.net["EnableRemoteAccess"])
        status, got = self.call("POST", "/api/media-server/admin/setting", {"part": "network", "key": "remote", "value": False, "confirm": True})
        self.assertEqual(status, 200)

    def test_devices_and_keys_need_confirming_and_are_audited_one_by_one(self):
        status, got = self.call("POST", "/api/shared/jellyfin/devices/sign_out", {"ids": ["d1"]})
        self.assertEqual(status, 400)
        before = len(self.audit())
        status, got = self.call("POST", "/api/shared/jellyfin/devices/sign_out", {"ids": ["d1", "d2"], "confirmed": True})
        self.assertEqual(status, 200)
        self.assertTrue(got["said"].startswith("Jellyfin: 2 devices signed out"), got["said"])
        self.assertNotIn("done", got)
        self.assertEqual([x["target"] for x in self.audit()[before:]], ["d1", "d2"])
        handle = [r["id"] for r in self.call("GET", "/api/shared/jellyfin/keys")[1]["rows"] if not r["own"]][0]
        self.assertEqual(self.call("POST", "/api/shared/jellyfin/keys/revoke", {"ids": [handle], "confirmed": True})[0], 401)  # a delete: the password too
        status, got = self.call("POST", "/api/shared/jellyfin/keys/revoke", {"ids": [handle], "confirmed": True, "password": "correct horse battery"})
        self.assertEqual(status, 200)
        self.assertTrue(got["said"].startswith("Jellyfin: 1 key revoked"), got["said"])
        self.assertNotIn(OTHER_KEY, json.dumps(self.audit()))

    def test_a_backup_is_asked_for(self):
        status, got = self.call("POST", "/api/shared/jellyfin/backups/make", {})
        self.assertEqual(status, 200)
        self.assertIn("asked to make a backup", got["said"])
        self.assertEqual(self.fake.changes()[-1][1], "/Backup/Create")


if __name__ == "__main__":
    unittest.main()
