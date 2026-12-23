"""Tdarr and Dispatcharr on the shared pages (DASH-864): against stand-ins that answer as Tdarr 3.08.00 and Dispatcharr
did on test servers on 23 December 2026."""
import json
import unittest
import urllib.parse
from unittest import mock

from starboard import app_adapters, services, shared_pages
from tests.app_adapter_contract import AdapterContract

TKEY = "tapi_standinkey0000000001"
DKEY = "dispatcharr-standin-key-000000000001"
TDARR = {"id": "tdarr", "name": "Tdarr", "type": "tdarr", "url": "http://tdarr.example:8265", "api_key": TKEY, "enabled": True}
DISP = {"id": "disp", "name": "Dispatcharr", "type": "link", "icon": "dispatcharr", "url": "http://disp.example:9191", "api_key": DKEY}


class StandIn:
    """Tdarr and Dispatcharr, enough for the adapters: what they hold, and every (method, path, body) asked."""

    def __init__(self):
        self.seen = []
        self.libs = [{"_id": "sb-films", "name": "Films", "folder": "/media/movies"}, {"_id": "sb-series", "name": "Series", "folder": "/media/tv"}]
        self.nodes = {"KvzRp03": {"nodeName": "starboard", "nodePaused": False}}
        self.files = {"/media/movies/a.mkv": {"TranscodeDecisionMaker": "Transcode error", "HealthCheck": "Success"},
                      "/media/tv/b.mkv": {"TranscodeDecisionMaker": "Queued", "HealthCheck": "Error"}}
        self.backups = [{"name": "dispatcharr-backup-2026.12.22.03.00.00.zip", "size": 49552, "created": "2026-12-22T03:00:01+00:00"}]
        self.schedule = {"enabled": True, "frequency": "daily", "time": "03:00", "day_of_week": 0, "retention_count": 3, "cron_expression": ""}

    def __call__(self, service, req, timeout):
        u = urllib.parse.urlsplit(req.full_url)
        body = json.loads(req.data) if req.data else None
        self.seen.append((req.get_method(), u.path, body))
        if u.netloc == "tdarr.example:8265":
            assert req.headers.get("X-api-key") == TKEY
            return self.tdarr(u.path[len("/api/v2/"):], (body or {}).get("data") or {})
        assert req.headers.get("X-api-key") == DKEY
        return self.disp(req.get_method(), u.path, body)

    def tdarr(self, path, d):
        if path == "cruddb" and d.get("collection") == "LibrarySettingsJSONDB":
            return self.libs
        if path == "scan-files":
            return "OK"
        if path == "get-nodes":
            return self.nodes
        if path == "update-node":
            self.nodes[d["nodeID"]].update(d["nodeUpdates"])
            return "OK"
        if path == "status":
            return {"status": "good", "version": "3.08.00"}
        if path == "client/status-tables":
            field, bad = {"table3": ("TranscodeDecisionMaker", "Transcode error"), "table6": ("HealthCheck", "Error")}[d["opts"]["table"]]
            rows = [{"_id": k} for k, f in self.files.items() if f[field] == bad]
            return {"array": rows[: d["pageSize"]], "totalCount": len(rows)}
        if path == "bulk-update-files":
            for f in d["fileIds"]:
                self.files[f].update(d["updatedObj"])
            return "OK"
        raise services.ServiceError(f"Tdarr answered with error 404 ({path})")

    def disp(self, method, path, body):
        if (method, path) == ("GET", "/api/backups/"):
            return self.backups
        if (method, path) == ("POST", "/api/backups/create/"):
            self.backups.append({"name": "dispatcharr-backup-2026.12.23.03.00.00.zip", "size": 50000, "created": "2026-12-23T03:00:01+00:00"})
            return {"detail": "Backup started", "task_id": "x"}
        if (method, path) == ("GET", "/api/backups/schedule/"):
            return dict(self.schedule)
        if (method, path) == ("PUT", "/api/backups/schedule/update/"):
            self.schedule.update(body)
            return dict(self.schedule)
        raise services.ServiceError(f"Dispatcharr answered with error 404 ({path})")


class Base(unittest.TestCase):
    app_id = "tdarr"

    def setUp(self):
        self.app = StandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.app)
        p.start()
        self.addCleanup(p.stop)
        self.adapter = app_adapters.load(self.app_id)
        self.saved = [TDARR, DISP]
        self.sent = lambda: [(m, path) for m, path, _ in self.app.seen if not path.endswith(("cruddb", "status-tables"))]


class TdarrContract(AdapterContract, Base):
    SECRET = TKEY


class DispatcharrContract(AdapterContract, Base):
    app_id = "dispatcharr"
    SECRET = DKEY


class Tdarr(Base):
    def test_it_offers_scan_pause_and_try_again_and_the_overview_asks_nothing(self):
        self.assertEqual(self.adapter.ideas(), {"libraries": ["scan"], "tasks": ["run", "pause", "resume"]})
        self.assertTrue(shared_pages.overview(self.saved, "tdarr")["ready"])
        self.assertEqual(self.app.seen, [])

    def test_scan_one_library_or_every_one(self):
        self.adapter.libraries_scan(self.saved, ["sb-series"])
        got = self.adapter.libraries_scan(self.saved, [])
        self.assertEqual(got["changed"], 2)
        scans = [b["data"]["scanConfig"] for m, p, b in self.app.seen if p.endswith("scan-files")]
        self.assertEqual([(s["dbID"], s["arrayOrPath"], s["mode"]) for s in scans],
                         [("sb-series", "/media/tv", "scanFindNew"), ("sb-films", "/media/movies", "scanFindNew"), ("sb-series", "/media/tv", "scanFindNew")])

    def test_pause_and_resume_offer_only_the_button_that_fits(self):
        work = self.adapter.tasks(self.saved)[0]
        self.assertEqual((work["state"], work["can"]), ("running", ["pause"]))
        self.adapter.tasks_pause(self.saved, ["work"])
        self.assertTrue(self.app.nodes["KvzRp03"]["nodePaused"])
        work = self.adapter.tasks(self.saved)[0]
        self.assertEqual((work["state"], work["can"]), ("paused", ["resume"]))
        self.adapter.tasks_resume(self.saved, ["work"])
        self.assertFalse(self.app.nodes["KvzRp03"]["nodePaused"])

    def test_failed_files_go_back_in_the_queue(self):
        row = self.adapter.tasks(self.saved)[1]
        self.assertEqual((row["when"], row["can"]), ("2 failed, only when you run it", ["run"]))
        got = self.adapter.tasks_run(self.saved, ["requeue"])
        self.assertEqual(got["changed"], 1)
        self.assertEqual(self.app.files["/media/movies/a.mkv"]["TranscodeDecisionMaker"], "Queued")
        self.assertEqual(self.app.files["/media/tv/b.mkv"]["HealthCheck"], "Queued")
        self.assertEqual(self.adapter.tasks(self.saved)[1]["can"], [])
        again = self.adapter.tasks_run(self.saved, ["requeue"])
        self.assertEqual((again["changed"], again["skipped"][0]["why"]), (0, "Nothing has failed"))

    def test_shared_page_says_what_changed(self):
        handler = mock.Mock()
        handler.app.data_dir = "/nonexistent"
        with mock.patch("starboard.api_v1.audit"):
            r = shared_pages.act(handler, self.saved, "tdarr", "tasks", "pause", {"ids": ["work"]})
        self.assertIn("running before, paused now", r["said"])


class Dispatcharr(Base):
    app_id = "dispatcharr"

    def test_backups_are_listed_and_made(self):
        self.assertEqual(self.adapter.ideas(), {"tasks": ["run", "schedule"], "backups": ["make"]})
        rows = self.adapter.backups(self.saved)
        self.assertEqual((rows[0]["name"], rows[0]["what"]), ("dispatcharr-backup-2026.12.22.03.00.00.zip", "48 KB"))
        self.adapter.backups_make(self.saved, [])
        self.assertEqual(len(self.adapter.backups(self.saved)), 2)

    def test_when_the_backup_runs_and_how_many_are_kept(self):
        self.assertEqual(self.adapter.tasks(self.saved)[0]["when"], "Every day at 03:00, keeps 3")
        form = self.adapter.tasks_schedule_form(self.saved, ["backup"])
        self.assertEqual(form["values"], {"how": "time", "day": "every", "at": "03:00", "keep": 3})
        got = self.adapter.tasks_schedule(self.saved, ["backup"], {"how": "time", "day": "Sunday", "at": "02:30", "keep": 5})
        self.assertEqual(got["done"][0]["after"], "Every Sunday at 02:30, keeps 5")
        self.assertEqual(self.app.schedule["day_of_week"], 6)
        got = self.adapter.tasks_schedule(self.saved, ["backup"], {"how": "manual", "keep": 2})
        self.assertEqual(got["done"][0]["after"], "Only when you run it")

    def test_a_bad_time_is_refused_before_any_change(self):
        with self.assertRaises(ValueError):
            self.adapter.tasks_schedule(self.saved, ["backup"], {"how": "time", "day": "every", "at": "25:00", "keep": 3})
        self.assertNotIn("PUT", [m for m, _, _ in self.app.seen])


if __name__ == "__main__":
    unittest.main()
