"""Kapowarr from Starboard (DASH-863): its Comic Vine key and download app, against a stand-in that answers as
Kapowarr V1.3.2 did on a test server (22 December 2026). Nothing real is asked."""
import io
import json
import tempfile
import unittest
import urllib.error
import urllib.parse
from unittest import mock

from starboard import config, kapowarr, settings_page_apps, settings_schema

KEY = "0123456789abcdef0123456789abcdef"  # gitleaks:allow (made up: Kapowarr keys are 32 hex characters)
QBIT = {"base_url": "http://qbittorrent:8080", "username": "admin", "password": "made-up-qbit-pass"}


class KapowarrStandIn:
    def __init__(self, password=False, folders=("/app/temp_downloads", "/data/downloads/comics")):
        self.settings = {"comicvine_api_key": "", "download_folder": "/app/temp_downloads", "api_key": KEY, "auth_password": ""}
        self.clients, self.seen, self.password, self.folders = [], [], password, folders

    def __call__(self, url, method, body, timeout=None):
        u = urllib.parse.urlsplit(url)
        q = dict(urllib.parse.parse_qsl(u.query))
        path = u.path[len("/api"):]
        self.seen.append((method, path, body))
        if path == "/auth" and method == "POST":
            if self.password:
                return self.fail(401, "PasswordInvalid")
            return 200, {"error": None, "result": {"api_key": KEY}}
        if q.get("api_key") != KEY:
            return self.fail(401, "ApiKeyInvalid")
        if path == "/settings" and method == "GET":
            return 200, {"error": None, "result": dict(self.settings)}
        if path == "/settings" and method == "PUT":
            if "comicvine_api_key" in body and body["comicvine_api_key"] not in ("", "a" * 40):
                return self.fail(400, "InvalidKeyValue")
            if "download_folder" in body and body["download_folder"] not in self.folders:
                return self.fail(404, "FolderNotFound")
            self.settings.update(body)
            return 200, {"error": None, "result": dict(self.settings)}
        if path == "/externalclients" and method == "GET":
            return 200, {"error": None, "result": [dict(c) for c in self.clients]}
        if path == "/externalclients/test":
            ok = body.get("password") == QBIT["password"]
            return 200, {"error": None, "result": {"success": ok, "description": None if ok else "not_client_instance"}}
        if path == "/externalclients" and method == "POST":
            self.clients.append({"id": len(self.clients) + 1, "client_type": body["client_type"], "title": body["title"],
                                 "base_url": body["base_url"], "username": body["username"], "password": body["password"]})
            return 201, {"error": None, "result": self.clients[-1]}
        if path.startswith("/externalclients/") and method == "DELETE":
            self.clients = [c for c in self.clients if c["id"] != int(path.rsplit("/", 1)[1])]
            return 200, {"error": None, "result": {}}
        if path == "/system/about":
            return 200, {"error": None, "result": {"version": "V1.3.2"}}
        return self.fail(404, "NotFound")

    @staticmethod
    def fail(code, name):
        raise urllib.error.HTTPError("http://kapowarr", code, name, {}, io.BytesIO(json.dumps({"error": name, "result": {}}).encode()))

    def changes(self):
        return [(m, p) for m, p, _ in self.seen if m != "GET" and p != "/auth"]


class App:
    def __init__(self, services_list):
        self.data_dir = tempfile.mkdtemp()
        self.config = config.Config(self.data_dir)
        for s in services_list:
            self.config.upsert_service(s)


class Base(unittest.TestCase):
    def setUp(self):
        self.k = KapowarrStandIn()
        p = mock.patch.object(kapowarr, "_send", side_effect=self.k)
        p.start()
        self.addCleanup(p.stop)
        q = mock.patch.object(kapowarr, "qbit_target", return_value=(dict(QBIT), ""))
        q.start()
        self.addCleanup(q.stop)
        self.app = App([{"name": "Kapowarr", "type": "link", "icon": "kapowarr", "url": "http://127.0.0.1:5656"}])
        self.page = settings_page_apps.Kapowarr

    def save(self, values):
        current, _ = self.page.read(self.app, "comics")
        schema = settings_schema.check(self.page.schema("comics", current))
        return self.page.write(self.app, "comics", settings_schema.clean(schema, values, current), current)


class Kapowarr(Base):
    def test_an_older_install_gets_its_key_once_and_becomes_a_kapowarr(self):
        values, about = self.page.read(self.app, "comics")
        self.assertEqual(values["comicvine_key"], {"set": False})
        s = kapowarr.find(self.app.config.data["services"])
        self.assertEqual((s["type"], s["api_key"]), ("kapowarr", KEY))
        self.page.read(self.app, "comics")
        self.assertEqual(sum(1 for m, p, _ in self.k.seen if p == "/auth"), 1)

    def test_a_kapowarr_with_a_password_needs_its_key_in_manage_apps(self):
        self.k.password = True
        with self.assertRaisesRegex(LookupError, "Manage apps"):
            self.page.read(self.app, "comics")

    def test_nothing_secret_reaches_the_page(self):
        self.k.settings["comicvine_api_key"] = "a" * 40
        self.k.clients.append({"id": 9, "client_type": "Transmission", "title": "Old", "base_url": "http://t:9091", "username": "u", "password": "secret-pass"})
        values, about = self.page.read(self.app, "comics")
        view = json.dumps(settings_schema.view(settings_schema.check(self.page.schema("comics", values)), values, about))
        for secret in ("a" * 40, KEY, "secret-pass"):
            self.assertNotIn(secret, view)
        self.assertIn("Old (Transmission)", view)
        self.assertEqual(values["comicvine_key"], {"set": True})

    def test_a_comic_vine_key_comic_vine_refuses_is_said_beside_the_field(self):
        with self.assertRaises(settings_schema.Invalid) as e:
            self.save({"comicvine_key": "not-a-real-key"})
        self.assertEqual(e.exception.errors[0]["key"], "comicvine_key")
        done = self.save({"comicvine_key": "a" * 40})
        self.assertEqual(done, ["Kapowarr has your Comic Vine API key"])

    def test_qbittorrent_is_tested_added_with_the_shared_folder_and_removed(self):
        done = self.save({"qbittorrent": True})
        self.assertEqual(self.k.clients[0]["base_url"], QBIT["base_url"])
        self.assertEqual(self.k.settings["download_folder"], kapowarr.SHARED_DOWNLOADS)
        self.assertEqual(len(done), 2)
        self.assertTrue(self.page.read(self.app, "comics")[0]["qbittorrent"])
        self.save({"qbittorrent": False})
        self.assertEqual(self.k.clients, [])

    def test_a_kapowarr_without_the_shared_folder_says_what_to_do(self):
        self.k.folders = ("/app/temp_downloads",)
        done = self.save({"qbittorrent": True})
        self.assertIn("Your install", done[1])
        self.assertEqual(self.k.settings["download_folder"], "/app/temp_downloads")

    def test_a_wrong_qbittorrent_sign_in_adds_nothing(self):
        with mock.patch.object(kapowarr, "qbit_target", return_value=({**QBIT, "password": "wrong"}, "")):
            with self.assertRaises(settings_schema.Invalid):
                self.save({"qbittorrent": True})
        self.assertEqual([c for c in self.k.changes() if c[1] != "/externalclients/test"], [])

    def test_the_one_starboard_added_can_be_removed_when_qbittorrent_has_gone(self):
        self.save({"qbittorrent": True})
        with mock.patch.object(kapowarr, "qbit_target", return_value=(None, "Starboard did not install qBittorrent")):
            self.assertTrue(self.page.read(self.app, "comics")[0]["qbittorrent"])
            self.save({"qbittorrent": False})
        self.assertEqual(self.k.clients, [])

    def test_without_starboard_s_qbittorrent_the_switch_says_why(self):
        with mock.patch.object(kapowarr, "qbit_target", return_value=(None, "Starboard did not install qBittorrent")):
            values, about = self.page.read(self.app, "comics")
            self.assertEqual(about["qbittorrent"]["unavailable"], "Starboard did not install qBittorrent")

    def test_the_key_never_reaches_a_log(self):
        with mock.patch.object(kapowarr.logs, "detail") as detail:
            self.k.password = True
            kapowarr.key_from({"url": "http://127.0.0.1:5656"})
            with self.assertRaises(kapowarr.KapowarrError):
                kapowarr.call({"url": "http://127.0.0.1:5656", "api_key": "wrong-key-123"}, "GET", "/settings")
        self.assertNotIn("wrong-key-123", json.dumps([c.args for c in detail.call_args_list]))

    def test_the_version(self):
        self.assertEqual(kapowarr.version({"url": "http://127.0.0.1:5656", "api_key": KEY}), "1.3.2")


if __name__ == "__main__":
    unittest.main()
