"""Kavita on the shared pages (DASH-863): libraries and tasks through the plug-in API 1.34 way in, against a stand-in
that answers as Kavita 0.9.1.4 did on a test server (22 December 2026). Nothing real is asked."""
import io
import json
import os
import tempfile
import unittest
import urllib.error
import urllib.parse
from unittest import mock

from starboard import app_adapters, plugin_app_ops, shared_pages
from tests.app_adapter_contract import AdapterContract

KEY = "sVPDVPLozkOTzxtxHEm2O820EG5a4zSM"


class KavitaStandIn:
    def __init__(self):
        self.seen = []
        self.libs = [{"id": 2, "name": "Manga", "type": 0, "folders": ["/media/books/manga"], "lastScanned": "2026-12-22T18:56:47",
                      "libraryFileTypes": [1, 2, 3, 4], "excludePatterns": [], "metadataProvider": 3, "folderWatching": True}]
        self.settings = {"taskScan": "daily", "taskBackup": "weekly", "taskCleanup": "daily", "totalBackups": 30}
        self.folders = ["/media/books/manga", "/media/books/comics"]

    def open(self, req, timeout=None):
        assert req.get_header("X-api-key") == KEY and KEY not in req.full_url
        u = urllib.parse.urlsplit(req.full_url)
        q = dict(urllib.parse.parse_qsl(u.query))
        body = json.loads(req.data) if req.data else None
        method, path = req.get_method(), u.path
        self.seen.append((method, path, body))
        out = self.answer(method, path, q, body)
        if out is None:
            raise urllib.error.HTTPError(req.full_url, 400, "no", {}, io.BytesIO(b"{}"))
        r = io.BytesIO(json.dumps(out).encode() if not isinstance(out, str) else out.encode())
        r.__enter__ = lambda *a: r
        r.__exit__ = lambda *a: None
        return r

    def answer(self, method, path, q, body):
        if path == "/api/Library/libraries":
            return [dict(x) for x in self.libs]
        if path == "/api/Library/list":
            return [{"name": f.rsplit("/", 1)[1], "fullPath": f} for f in self.folders if f.rsplit("/", 1)[0] == q.get("path")]
        if path == "/api/Library/metadata-providers":
            return [3]
        if path == "/api/Library/create":
            if not {"fileGroupTypes", "excludePatterns", "metadataProvider"} <= set(body):
                return None
            self.libs.append({**body, "id": max(x["id"] for x in self.libs) + 1, "libraryFileTypes": body["fileGroupTypes"]})
            return ""
        if path == "/api/Library/update":
            if "fileGroupTypes" not in body:
                return None
            x = next(x for x in self.libs if x["id"] == body["id"])
            x.update(name=body["name"], folders=body["folders"])
            return x
        if path == "/api/Library/delete":
            self.libs = [x for x in self.libs if x["id"] != int(q["libraryId"])]
            return True
        if path in ("/api/Library/scan", "/api/Library/scan-all") or path.startswith("/api/Server/") and method == "POST":
            return ""
        if path == "/api/Settings":
            if method == "POST":
                self.settings = dict(body)
            return dict(self.settings)
        if path == "/api/Server/jobs":
            return [{"id": "backup", "title": "Backup", "cron": "0 0 * * 1", "lastExecutionUtc": "2026-12-22T18:56:47Z"}]
        if path == "/api/Server/server-info-slim":
            return {"kavitaVersion": "0.9.1.4"}
        return None

    def changes(self):
        return [(m, p) for m, p, _ in self.seen if m != "GET"]


class Base(unittest.TestCase):
    def setUp(self):
        self.k = KavitaStandIn()
        for name, value in (("service_for", {"url": "http://plugin-kavita-app:5000", "api_key": KEY}), ("_opener", self.k)):
            p = mock.patch.object(plugin_app_ops, name, return_value=value)
            p.start()
            self.addCleanup(p.stop)
        self.adapter = app_adapters.load("kavita")
        self.saved = []
        self.sent = lambda: [(m, p) for m, p, _ in self.k.seen]


class KavitaContract(AdapterContract, Base):
    SECRET = KEY


class Kavita(Base):
    def test_offered_only_when_its_plug_in_is_installed(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(app_adapters, "DATA_DIR", d):
            self.assertFalse(shared_pages.overview([], "kavita")["ready"])
            from starboard import plugins_admin
            os.makedirs(plugins_admin.folder(d, "kavita"))
            with open(os.path.join(plugins_admin.folder(d, "kavita"), "manifest.json"), "w") as f:
                f.write("{}")
            self.assertTrue(shared_pages.overview([], "kavita")["ready"])
        self.assertEqual(self.k.seen, [], "the overview asks Kavita nothing")

    def test_add_checks_the_folder_and_sends_what_kavita_needs(self):
        with self.assertRaisesRegex(ValueError, "cannot find /media/books/nope"):
            self.adapter.libraries_add(self.saved, [], {"name": "Comics", "kind": "5", "folder": "/media/books/nope"})
        self.assertEqual(self.k.changes(), [])
        got = self.adapter.libraries_add(self.saved, [], {"name": "Comics", "kind": "5", "folder": "/media/books/comics"})
        self.assertEqual(got["done"][0]["name"], "Comics")
        self.assertEqual(self.k.libs[-1]["type"], 5)

    def test_change_keeps_what_starboard_does_not_show_then_scans(self):
        self.adapter.libraries_edit(self.saved, ["2"], {"name": "Manga and more", "folders": ["/media/books/manga", "/media/books/comics"]})
        self.assertEqual(self.k.libs[0]["name"], "Manga and more")
        sent = next(b for m, p, b in self.k.seen if p == "/api/Library/update")
        self.assertEqual((sent["metadataProvider"], sent["folderWatching"], sent["fileGroupTypes"]), (3, True, [1, 2, 3, 4]))
        self.assertEqual(self.k.changes()[-1], ("POST", "/api/Library/scan"))

    def test_tasks_and_how_often(self):
        rows = {r["id"]: r for r in self.adapter.tasks(self.saved)}
        self.assertEqual((rows["backup"]["when"], rows["backup"]["last"]), ("Every week", "2026-12-22 18:56"))
        got = self.adapter.tasks_schedule(self.saved, ["scan"], {"how": "disabled"})
        self.assertEqual((got["done"][0]["before"], got["done"][0]["after"]), ("Every day", "Only when you run it"))
        self.assertEqual(self.k.settings["totalBackups"], 30, "the rest of Kavita's settings are sent back as they were")
        with self.assertRaises(ValueError):
            self.adapter.tasks_schedule_form(self.saved, ["clear-cache"])

    def test_remove_needs_the_password(self):
        self.assertEqual(app_adapters.RISK[("libraries", "remove")], "password")
        self.adapter.libraries_remove(self.saved, ["2"])
        self.assertEqual(self.k.libs, [])

    def test_the_version(self):
        self.assertEqual(self.adapter.version(self.saved), {"version": "0.9.1.4"})


if __name__ == "__main__":
    unittest.main()
