"""The app adapter interface and the shared pages (DASH-857): which ideas an adapter offers, the Jellyfin adapter's reads
and changes from recorded answers, the gates (confirmation and password), the read back in words, the audit log, and
the Version row for an app with no adapter."""
import os
import unittest
from unittest import mock

from starboard import app_adapters, services, shared_pages
from tests import test_media_server_admin as msa
from tests.test_media_server_admin import MB_TABLE
from tests.test_media_servers_other import JF, Fetch

USERS = [{"Id": "u1", "Name": "Sam", "Policy": {"IsAdministrator": True}}, {"Id": "u2", "Name": "Alex", "Policy": {"IsAdministrator": False}},
         {"Id": "u3", "Name": "Kim", "Policy": {"IsAdministrator": True}}]
SESSIONS = [{"Id": "s1", "UserName": "Alex", "DeviceName": "Television", "Client": "Jellyfin Android TV",
             "NowPlayingItem": {"Name": "Pilot", "SeriesName": "Harbour", "RunTimeTicks": 100}, "PlayState": {"PositionTicks": 25, "IsPaused": False},
             "TranscodingInfo": {"IsVideoDirect": False}},
            {"Id": "s2", "UserName": "Sam", "DeviceName": "Phone"},  # nothing on screen
            {"Id": "bad id!", "NowPlayingItem": {"Name": "x"}}]
TABLE = {**MB_TABLE, "/Users": USERS, "/Users/u2": USERS[1], "/Users/u2/Policy": "", "/Users/u3": "", "/Sessions": SESSIONS,
         "/Sessions/s1/Playing/Stop": "", "/System/Info": {"Version": "10.11.4", "ServerName": "Home"},
         "/Backup": [{"Path": "/config/backups/jellyfin-backup-1.zip", "DateCreated": "2026-12-20T03:00:00Z", "ServerVersion": "10.11.4"}],
         "/Backup/Create": ""}


class Adapter(unittest.TestCase):
    def setUp(self):
        self.fetch = Fetch(TABLE)
        p = mock.patch.object(services, "_fetch", side_effect=self.fetch)
        p.start()
        self.addCleanup(p.stop)
        self.saved = [{**JF, "id": "j1"}]
        self.jf = app_adapters.load("jellyfin")

    def test_an_idea_is_offered_only_with_the_code_behind_it(self):
        self.assertEqual(list(self.jf.ideas()), ["playing", "people", "libraries", "tasks", "backups", "devices", "keys"])
        self.assertEqual(self.jf.ideas()["people"], ["pause", "resume", "admin", "not_admin", "remove", "access"])

        class Half(app_adapters.AppAdapter):
            def libraries(self, s):
                return []
        self.assertEqual(Half().ideas(), {"libraries": []})
        self.assertIsNone(app_adapters.load("nonsense"))

    def test_another_media_server_offers_only_what_its_capabilities_say(self):
        self.assertEqual(app_adapters.load("plex").ideas(), {"playing": ["stop"], "libraries": ["scan", "refresh", "empty_trash"], "tasks": ["run"]})
        self.assertEqual(list(app_adapters.load("emby").ideas()), ["people", "libraries", "tasks", "devices"])  # DASH-887: tried on a real Emby

    def test_every_risky_change_is_a_known_idea_and_action(self):
        for idea, action in app_adapters.RISK:
            self.assertIn(action, app_adapters.IDEAS[idea][1])

    def test_now_playing_reads_only_what_is_on_screen(self):
        rows = self.jf.playing(self.saved)
        self.assertEqual(rows, [{"id": "s1", "user": "Alex", "title": "Harbour: Pilot", "device": "Television", "app": "Jellyfin Android TV",
                                 "paused": False, "progress": 25, "converting": True}])

    def test_stop_asks_only_for_a_session_that_is_playing(self):
        got = self.jf.playing_stop(self.saved, ["s1", "s2"])
        self.assertEqual((got["changed"], got["skipped"][0]["id"]), (1, "s2"))
        self.assertIn(("POST", "/Sessions/s1/Playing/Stop"), [(m, p) for m, p, *_ in self.fetch.seen])

    def test_a_task_already_running_is_not_started_again(self):
        got = self.jf.tasks_run(self.saved, ["t1", "t2", "gone"])
        self.assertEqual(got["changed"], 1)
        self.assertEqual([s["why"] for s in got["skipped"]], ["It is running already", "That task is not there any more"])

    def test_the_version_is_what_jellyfin_says(self):
        self.assertEqual(self.jf.version(self.saved)["version"], "10.11.4")

    def test_the_overview_asks_nothing(self):
        with mock.patch.object(services, "_fetch", side_effect=AssertionError("nothing is asked")):
            got = shared_pages.overview(self.saved, "jellyfin")
        self.assertTrue(got["ready"])
        risks = {(i["id"], a["id"]): a["risk"] for i in got["ideas"] for a in i["actions"]}
        self.assertEqual((risks[("people", "remove")], risks[("keys", "revoke")], risks[("tasks", "run")]), ("password", "password", "none"))
        self.assertFalse(shared_pages.overview([], "jellyfin")["ready"])
        self.assertEqual(shared_pages.overview([], "nonsense")["ideas"], [])


class SharedRoutes(unittest.TestCase):
    setUpClass, tearDownClass, call = (msa.Routes.__dict__[k] for k in ("setUpClass", "tearDownClass", "call"))

    def setUp(self):
        msa.Routes.setUp(self)
        self.fetch = Fetch(TABLE)
        p = mock.patch.object(services, "_fetch", side_effect=self.fetch)
        p.start()
        self.addCleanup(p.stop)

    def audit(self):
        with open(os.path.join(self.app.data_dir, "logs", "audit.jsonl")) as f:
            return f.read()

    def test_every_route_needs_a_signed_in_person(self):
        for method, path in (("GET", "/api/shared/jellyfin"), ("GET", "/api/shared/jellyfin/people"), ("POST", "/api/shared/jellyfin/tasks/run"),
                             ("GET", "/api/shared/j1/version")):
            self.assertIn(self.call(method, path, {}, cookie=False)[0].status, (401, 403), path)

    def test_a_read_and_an_unknown_idea(self):
        r, got = self.call("GET", "/api/shared/jellyfin/libraries")
        self.assertEqual((r.status, got["rows"][0]["name"]), (200, "Films"))
        self.assertEqual(self.call("GET", "/api/shared/jellyfin/nonsense")[0].status, 404)
        self.assertEqual(self.call("GET", "/api/shared/plex/people")[0].status, 404)
        self.assertEqual(self.call("GET", "/api/shared/nonsense/people")[0].status, 404)
        self.assertEqual(self.call("POST", "/api/shared/jellyfin/libraries/delete", {})[0].status, 404)
        self.assertEqual(self.call("DELETE", "/api/shared/jellyfin/libraries")[0].status, 405)

    def test_a_change_is_read_back_in_words_and_audited(self):
        r, got = self.call("POST", "/api/shared/jellyfin/tasks/run", {"ids": ["t1"]})
        self.assertEqual(r.status, 200, got)
        self.assertEqual(got["changes"], [{"id": "t1", "name": "Scan media library", "before": "not running", "after": "not running"}])
        self.assertTrue(got["said"].startswith("Jellyfin: 1 task started"))
        self.assertEqual(shared_pages._moved("people", {"admin": True, "paused": False}, {"admin": True, "paused": True}), ("active", "paused"))
        self.assertEqual(shared_pages._moved("people", {"admin": True, "paused": False}, None), ("administrator, active", "no longer listed"))
        self.assertIn('"shared_tasks_run"', self.audit())
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/scan", {"ids": []})
        self.assertEqual(got["said"], "Jellyfin was asked to scan every library for new and changed files")

    def test_a_risky_change_needs_a_confirmation_and_a_delete_the_password(self):
        r, got = self.call("POST", "/api/shared/jellyfin/playing/stop", {"ids": ["s1"]})
        self.assertEqual((r.status, got.get("reason")), (400, "confirm"))
        r, got = self.call("POST", "/api/shared/jellyfin/playing/stop", {"ids": ["s1"], "confirmed": True})
        self.assertEqual((r.status, got["changed"]), (200, 1))
        r, got = self.call("POST", "/api/shared/jellyfin/people/remove", {"ids": ["u3"], "confirmed": True})
        self.assertEqual((r.status, got.get("reason")), (401, "password"))
        r, got = self.call("POST", "/api/shared/jellyfin/people/remove", {"ids": ["u3"], "confirmed": True, "password": "wrong"})
        self.assertEqual(r.status, 401)
        self.assertNotIn(("DELETE", "/Users/u3"), [(m, p) for m, p, *_ in self.fetch.seen])
        r, got = self.call("POST", "/api/shared/jellyfin/people/remove", {"ids": ["u3"], "confirmed": True, "password": "correct horse battery"})
        self.assertEqual(r.status, 200, got)
        self.assertIn(("DELETE", "/Users/u3"), [(m, p) for m, p, *_ in self.fetch.seen])
        self.assertNotIn("correct horse", self.audit())

    def test_names_are_checked_before_anything_is_asked(self):
        r, got = self.call("POST", "/api/shared/jellyfin/tasks/run", {"ids": ["../x"]})
        self.assertEqual(r.status, 400)
        self.assertEqual(self.call("POST", "/api/shared/jellyfin/tasks/run", {"ids": []})[0].status, 400)

    def test_the_version_row_for_an_app_with_no_adapter(self):
        self.app.config.data["services"] = [{**JF, "id": "j1"}, {"id": "kav", "name": "Kavita", "type": "kavita", "url": "http://k:5000"}]
        r, got = self.call("GET", "/api/shared/kav/version")
        self.assertEqual((r.status, got["name"], got["said"]), (200, "Kavita", "Kavita does not report its version to Starboard"))
        r, got = self.call("GET", "/api/shared/j1/version")
        self.assertEqual((r.status, got["version"]), (200, "10.11.4"))
        self.assertEqual(self.call("GET", "/api/shared/nobody/version")[0].status, 404)


if __name__ == "__main__":
    unittest.main()
