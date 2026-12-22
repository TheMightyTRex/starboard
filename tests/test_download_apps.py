"""The download apps on the shared pages (DASH-861, batch A2): categories and their folders, and each app's own settings
page, against stand-ins shaped as the real apps answered on test containers. Every change is read back, checked against
its schema before anything is sent, gated by its risk, and never puts a key in the audit or the answer."""
import json
import os
import unittest
from unittest import mock

from starboard import app_adapters, services, settings_pages, settings_schema, shared_pages
from tests import test_media_server_admin as msa
from tests.app_adapter_contract import AdapterContract
from tests.download_apps_stand_in import KEY, QBittorrentStandIn

QB = {"id": "qb", "type": "qbittorrent", "name": "qBittorrent", "url": "http://qbittorrent.example:8080", "api_key": KEY, "enabled": True}


class QBittorrentContract(AdapterContract, unittest.TestCase):
    SECRET = KEY
    adapter = app_adapters.load("qbittorrent")
    saved = [QB]

    def setUp(self):
        self.app_ = QBittorrentStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.app_)
        p.start()
        self.addCleanup(p.stop)
        self.sent = lambda: [(m, r) for m, r, _ in self.app_.seen]


class QBittorrentCategories(unittest.TestCase):
    def setUp(self):
        self.app_ = QBittorrentStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.app_)
        p.start()
        self.addCleanup(p.stop)
        self.qb = app_adapters.load("qbittorrent")

    def test_it_offers_categories_with_forms(self):
        self.assertEqual(self.qb.ideas(), {"categories": ["add", "edit", "remove"]})
        for got in (self.qb.categories_add_form([QB], []), self.qb.categories_edit_form([QB], [self.qb.categories([QB])[0]["id"]])):
            schema = settings_schema.check(got["schema"])
            self.assertEqual(set(settings_schema.clean(schema, got["values"])) - set(got["values"]), set())

    def test_add_change_and_remove_are_kept_by_the_app(self):
        self.qb.categories_add([QB], [], {"name": "TV shows", "folder": "/data/downloads/tv/"})
        rows = {r["name"]: r for r in self.qb.categories([QB])}
        self.assertEqual(rows["TV shows"]["folder"], "/data/downloads/tv")
        self.qb.categories_edit([QB], [rows["series"]["id"]], {"folder": "/data/downloads/series"})
        self.assertEqual(self.app_.cats["series"], "/data/downloads/series")
        got = self.qb.categories_remove([QB], [rows["films"]["id"], rows["TV shows"]["id"]])
        self.assertEqual(got["changed"], 2)
        self.assertEqual(self.app_.seen[-1][2], {"categories": "films\nTV shows"})
        self.assertEqual(list(self.app_.cats), ["series"])

    def test_names_and_folders_that_cannot_be_used_are_refused_before_anything_is_sent(self):
        for how in ({"name": "films"}, {"name": "/films"}, {"name": "a//b"}, {"name": "x" * 61}, {"name": "New", "folder": "relative"},
                    {"name": "New", "folder": "/data/../etc"}, {"name": "New\nline"}):
            with self.assertRaises(ValueError, msg=how):
                self.qb.categories_add([QB], [], how)
        self.assertEqual(self.app_.changes(), [])


class QBittorrentPage(unittest.TestCase):
    def setUp(self):
        self.app_ = QBittorrentStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.app_)
        p.start()
        self.addCleanup(p.stop)
        self.mod = settings_pages.adapter("qbittorrent", "downloads")

        class App:
            class config:
                data = {"services": [QB]}
        self.host = App

    def test_the_schema_is_well_formed_and_reads_what_the_app_holds(self):
        schema = settings_schema.check(self.mod.schema("downloads", {}))
        now, _ = self.mod.read(self.host, "downloads")
        self.assertEqual(set(settings_schema.clean(schema, now, now)), {f["key"] for g in schema["groups"] for f in g["fields"]})
        self.assertEqual((now["ratio_on"], now["ratio"], now["max_downloads"], now["when_reached"]), (False, 2.0, 3, "stop"))

    def test_a_change_is_written_read_back_and_said(self):
        now, _ = self.mod.read(self.host, "downloads")
        done = self.mod.write(self.host, "downloads", {"ratio_on": True, "ratio": 1.5, "max_downloads": 0}, now)
        self.assertEqual(self.app_.prefs["max_active_downloads"], -1)  # 0 on the page is qBittorrent's "no limit"
        self.assertEqual((self.app_.prefs["max_ratio_enabled"], self.app_.prefs["max_ratio"]), (True, 1.5))
        self.assertIn("qBittorrent, downloads at once: 3 before, no limit now", done)

    def test_a_folder_the_app_did_not_take_is_said(self):
        self.app_.refuse.add("/nowhere")
        now, _ = self.mod.read(self.host, "downloads")
        done = self.mod.write(self.host, "downloads", {"save_path": "/nowhere"}, now)
        self.assertEqual(done, ["qBittorrent kept downloads folder as /data/downloads. It did not take /nowhere"])

    def test_a_folder_in_progress_is_needed_when_it_is_turned_on(self):
        now, _ = self.mod.read(self.host, "downloads")
        with self.assertRaises(settings_schema.Invalid):
            self.mod.write(self.host, "downloads", {"temp_on": True, "temp_path": None}, {**now, "temp_path": ""})


class Routes(unittest.TestCase):
    setUpClass, tearDownClass, call = (msa.Routes.__dict__[k] for k in ("setUpClass", "tearDownClass", "call"))

    def setUp(self):
        self.app.config.data["services"] = [QB]
        services.forget()
        self.qb = QBittorrentStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.qb)
        p.start()
        self.addCleanup(p.stop)

    def audit(self):
        try:
            with open(os.path.join(self.app.data_dir, "logs", "audit.jsonl")) as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def test_the_overview_asks_nothing_and_says_the_risks(self):
        with mock.patch.object(services, "_fetch", side_effect=AssertionError("nothing is asked")):
            got = shared_pages.overview([QB], "qbittorrent")
        self.assertEqual({a["id"]: (a["risk"], a["form"]) for a in got["ideas"][0]["actions"]},
                         {"add": ("none", True), "edit": ("none", True), "remove": ("password", False)})

    def test_add_is_read_back_and_audited_without_the_key(self):
        r, got = self.call("POST", "/api/shared/qbittorrent/categories/add", {"ids": [], "values": {"name": "Music", "folder": "/data/downloads/music"}})
        self.assertEqual(r.status, 200, got)
        self.assertEqual(got["changes"][0]["after"], "named Music, folder /data/downloads/music")
        self.assertTrue(got["said"].startswith("qBittorrent: 1 category added (Music)"), got["said"])
        self.assertIn('"shared_categories_add"', self.audit())
        self.assertNotIn(KEY, self.audit() + json.dumps(got))

    def test_a_name_that_does_not_fit_is_refused_with_its_field_and_nothing_is_sent(self):
        r, got = self.call("POST", "/api/shared/qbittorrent/categories/add", {"ids": [], "values": {"name": "bad/", "folder": ""}})
        self.assertEqual((r.status, got["errors"][0]["key"]), (400, "name"))
        self.assertEqual(self.qb.changes(), [])

    def test_remove_needs_the_password(self):
        cid = next(r["id"] for r in app_adapters.load("qbittorrent").categories([QB]) if r["name"] == "films")
        r, got = self.call("POST", "/api/shared/qbittorrent/categories/remove", {"ids": [cid], "confirmed": True})
        self.assertEqual((r.status, got.get("reason")), (401, "password"))
        self.assertEqual(self.qb.changes(), [])
        r, got = self.call("POST", "/api/shared/qbittorrent/categories/remove", {"ids": [cid], "confirmed": True, "password": "correct horse battery"})
        self.assertEqual((r.status, got["changes"][0]["after"]), (200, "no longer listed"))

    def test_the_settings_page_opens_and_saves_through_the_one_route(self):
        r, got = self.call("POST", "/api/settings/qbittorrent/downloads/open", {})
        self.assertEqual((r.status, got["values"]["save_path"]), (200, "/data/downloads"))
        r, got = self.call("POST", "/api/settings/qbittorrent/downloads/save", {"values": {"max_uploads": 7}})
        self.assertEqual((r.status, got["values"]["max_uploads"]), (200, 7), got)
        self.assertEqual(got["done"], ["qBittorrent, uploads at once: 3 before, 7 now"])
        r, got = self.call("POST", "/api/settings/qbittorrent/downloads/save", {"values": {"when_reached": "remove_files"}, "confirmed": True})
        self.assertEqual((r.status, got.get("reason")), (401, "password"))  # a change that can delete files needs the password
        r, got = self.call("POST", "/api/settings/qbittorrent/downloads/save", {"values": {"when_reached": "remove_files"}, "password": "correct horse battery"})
        self.assertEqual((r.status, self.qb.prefs["max_ratio_act"]), (409, 0))  # and the confirm words
        r, got = self.call("POST", "/api/settings/qbittorrent/downloads/save", {"values": {"when_reached": "remove_files"}, "password": "correct horse battery", "confirmed": True})
        self.assertEqual((r.status, self.qb.prefs["max_ratio_act"]), (200, 3), got)

    def test_without_qbittorrent_the_page_says_so(self):
        self.app.config.data["services"] = []
        r, got = self.call("POST", "/api/settings/qbittorrent/downloads/open", {})
        self.assertEqual(r.status, 404)
        self.assertIn("not set up", got["error"])


if __name__ == "__main__":
    unittest.main()
