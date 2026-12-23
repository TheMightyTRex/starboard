"""Changes with a form on the shared pages (DASH-860, batch A1): a library added, renamed, given new folders and removed,
against a stand-in Jellyfin that keeps what it is told, so every change is read back from the server as it would be. The
form is checked against its own schema before any gate, the gates hold, and nothing is asked of the server for a value
that does not fit."""
import os
import unittest
from unittest import mock

from starboard import app_adapters, services, settings_schema, shared_pages
from tests import test_media_server_admin as msa
from tests.media_server_stand_in import MediaServerStandIn
from tests.test_media_servers_other import JF


class StandIn(MediaServerStandIn):
    def __init__(self, prefix=""):
        super().__init__(prefix)
        self.libs = self.libs[:1]  # Films only


class LibraryAdapter(unittest.TestCase):
    def setUp(self):
        self.server = StandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.server)
        p.start()
        self.addCleanup(p.stop)
        self.saved = [{**JF, "id": "j1"}]
        self.jf = app_adapters.load("jellyfin")

    def test_jellyfin_offers_the_library_changes_and_plex_does_not(self):
        self.assertEqual(self.jf.ideas()["libraries"], ["scan", "refresh", "add", "edit", "remove"])
        self.assertNotIn("add", app_adapters.load("plex").ideas()["libraries"])

    def test_every_form_is_a_well_formed_settings_schema(self):
        for got in (self.jf.libraries_add_form(self.saved, []), self.jf.libraries_edit_form(self.saved, ["libfilms"])):
            schema = settings_schema.check(got["schema"])
            self.assertEqual(settings_schema.clean(schema, got["values"]).keys(), got["values"].keys())

    def test_add_rename_folders_and_remove(self):
        got = self.jf.libraries_add(self.saved, [], {"name": "Children's series", "kind": "tvshows", "folder": "/data/media/kids/"})
        self.assertEqual(got["done"], [{"id": "libchildrensseries", "name": "Children's series"}])
        self.assertEqual(self.server.seen[-2][2], {"name": "Children's series", "paths": "/data/media/kids", "refreshLibrary": "true", "collectionType": "tvshows"})
        got = self.jf.libraries_edit(self.saved, ["libchildrensseries"], {"name": "Kids", "folders": ["/data/media/kids2", "/data/media/kids3"]})
        self.assertEqual(got["done"], [{"id": "libchildrensseries", "name": "Kids", "now": "libkids"}])
        self.assertEqual(self.server.libs[-1]["Locations"], ["/data/media/kids2", "/data/media/kids3"])
        # Folders are added before any is taken away, and the rename comes last, under the name the server holds then.
        self.assertEqual(self.server.changes()[-4:], [("POST", "/Library/VirtualFolders/Paths"), ("POST", "/Library/VirtualFolders/Paths"),
                                                      ("DELETE", "/Library/VirtualFolders/Paths"), ("POST", "/Library/VirtualFolders/Name")])
        got = self.jf.libraries_remove(self.saved, ["libkids", "gone-0000"])
        self.assertEqual((got["changed"], got["skipped"][0]["why"]), (1, "That library is not there any more"))
        self.assertEqual([x["Name"] for x in self.server.libs], ["Films"])

    def test_names_and_folders_that_cannot_be_used_are_refused_before_anything_is_sent(self):
        for how in ({"name": "films", "kind": "movies", "folder": "/x"}, {"name": "a/b", "kind": "movies", "folder": "/x"},
                    {"name": "New", "kind": "nonsense", "folder": "/x"}, {"name": "New", "kind": "movies", "folder": "relative"},
                    {"name": "New", "kind": "movies", "folder": "/data/../etc"}):
            with self.assertRaises(ValueError, msg=how):
                self.jf.libraries_add(self.saved, [], how)
        with self.assertRaises(ValueError):
            self.jf.libraries_edit(self.saved, ["libfilms"], {"name": "Films", "folders": []})
        with self.assertRaises(ValueError):
            self.jf.libraries_add(self.saved, [], "")
        self.assertEqual(self.server.changes(), [])


class LibraryRoutes(unittest.TestCase):
    setUpClass, tearDownClass, call = (msa.Routes.__dict__[k] for k in ("setUpClass", "tearDownClass", "call"))

    def setUp(self):
        msa.Routes.setUp(self)
        self.server = StandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.server)
        p.start()
        self.addCleanup(p.stop)

    def audit(self):
        with open(os.path.join(self.app.data_dir, "logs", "audit.jsonl")) as f:
            return f.read()

    def test_the_overview_says_which_changes_have_a_form(self):
        got = shared_pages.overview([{**JF, "id": "j1"}], "jellyfin")
        acts = {a["id"]: a for i in got["ideas"] if i["id"] == "libraries" for a in i["actions"]}
        self.assertEqual({k: (a["risk"], a["form"]) for k, a in acts.items()},
                         {"scan": ("none", False), "refresh": ("confirm", False), "add": ("confirm", True), "edit": ("confirm", True), "remove": ("password", False)})

    def test_the_form_comes_with_what_the_server_holds(self):
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/edit/form", {"ids": ["libfilms"]})
        self.assertEqual((r.status, got["values"]), (200, {"name": "Films", "folders": ["/data/media/movies"]}))
        self.assertEqual(got["schema"]["groups"][0]["fields"][1]["kind"], "list")
        self.assertEqual(self.call("POST", "/api/shared/jellyfin/libraries/edit/form", {"ids": ["gone"]})[0].status, 404)
        self.assertEqual(self.call("POST", "/api/shared/jellyfin/libraries/scan/form", {"ids": []})[0].status, 404)
        self.assertEqual(self.call("POST", "/api/shared/plex/libraries/add/form", {"ids": []})[0].status, 404)

    def test_a_value_that_does_not_fit_is_refused_with_its_field_and_nothing_is_sent(self):
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/add", {"ids": [], "values": {"name": "x" * 61, "kind": "movies", "folder": "/x"}, "confirmed": True})
        self.assertEqual((r.status, got["errors"][0]["key"]), (400, "name"))
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/add", {"ids": [], "values": {"name": "New", "kind": "movies", "folder": "/x", "sneaky": 1}, "confirmed": True})
        self.assertEqual((r.status, got["errors"][0]["key"]), (400, "sneaky"))
        self.assertEqual(self.server.changes(), [])

    def test_add_asks_first_and_is_read_back_and_audited(self):
        values = {"name": "Music", "kind": "music", "folder": "/data/media/music"}
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/add", {"ids": [], "values": values})
        self.assertEqual((r.status, got.get("reason")), (400, "confirm"))
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/add", {"ids": [], "values": values, "confirmed": True})
        self.assertEqual(r.status, 200, got)
        self.assertEqual(got["changes"], [{"id": "libmusic", "name": "Music", "before": "not there yet", "after": "named Music, folders /data/media/music"}])
        self.assertTrue(got["said"].startswith("Jellyfin: 1 library added (Music)"), got["said"])
        self.assertIn('"shared_libraries_add"', self.audit())

    def test_a_rename_is_read_back_under_its_new_id(self):
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/edit", {"ids": ["libfilms"], "values": {"name": "Movies"}, "confirmed": True})
        self.assertEqual(r.status, 200, got)
        self.assertEqual(got["changes"][0]["before"], "named Films")
        self.assertEqual(got["changes"][0]["after"], "named Movies")
        self.assertEqual(self.server.libs[0]["Locations"], ["/data/media/movies"])  # the folders it was not sent stay

    def test_remove_needs_the_password(self):
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/remove", {"ids": ["libfilms"], "confirmed": True})
        self.assertEqual((r.status, got.get("reason")), (401, "password"))
        self.assertEqual(self.server.changes(), [])
        r, got = self.call("POST", "/api/shared/jellyfin/libraries/remove", {"ids": ["libfilms"], "confirmed": True, "password": "correct horse battery"})
        self.assertEqual(r.status, 200, got)
        self.assertEqual(got["changes"][0]["after"], "no longer listed")
        self.assertEqual(self.server.libs, [])
        self.assertNotIn("correct horse", self.audit())


if __name__ == "__main__":
    unittest.main()


class AccessAndSchedules(unittest.TestCase):
    """People's access and when a task runs (PR 2 of batch A1), against the stand-in with whole policies."""

    def setUp(self):
        self.server = MediaServerStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.server)
        p.start()
        self.addCleanup(p.stop)
        self.saved = [{**JF, "id": "j1"}]
        self.jf = app_adapters.load("jellyfin")

    def test_the_forms_are_well_formed_and_hold_what_the_server_has(self):
        got = self.jf.people_access_form(self.saved, ["u2"])
        schema = settings_schema.check(got["schema"])
        self.assertEqual(got["values"], {"every": True, "libraries": [], "rating": "", "download": True, "delete": False, "streams": 0})
        self.assertEqual([c["label"] for c in schema["groups"][0]["fields"][2]["choices"]][:3], ["No limit", "U", "PG"])
        got = self.jf.tasks_schedule_form(self.saved, ["t2"])
        settings_schema.check(got["schema"])
        self.assertEqual(got["values"], {"how": "time", "hours": 24, "day": "every", "at": "03:00"})
        self.assertIn("Saving keeps only the one time below", got["schema"]["about"])

    def test_access_changes_only_its_own_keys_and_is_read_back(self):
        how = {"every": False, "libraries": ["libfilms", "not-a-library"], "rating": "12", "download": False, "delete": False, "streams": 2}
        got = self.jf.people_access(self.saved, ["u2", "gone-0000"], how)
        self.assertEqual(got["changed"], 1)
        self.assertEqual(got["done"][0]["before"], "every library; any rating; can download; any number of streams")
        self.assertEqual(got["done"][0]["after"], "Films; rating up to 12; cannot download or delete; 2 streams at once")
        policy = self.server.users[1]["Policy"]
        self.assertEqual((policy["EnabledFolders"], policy["MaxParentalRating"], policy["MaxActiveSessions"]), (["libfilms"], 12, 2))
        self.assertTrue(policy["EnableRemoteAccess"])  # the rest of the account stays as it was
        self.assertIn("AuthenticationProviderId", policy)
        with self.assertRaises(ValueError):
            self.jf.people_access(self.saved, ["u3"], {**how, "libraries": []})

    def test_each_kind_of_schedule_is_sent_as_the_server_names_it(self):
        for how, trig, words in (
                ({"how": "time", "day": "every", "at": "04:15"}, [{"Type": "DailyTrigger", "TimeOfDayTicks": 4 * 36_000_000_000 + 15 * 600_000_000}], "every day at 04:15"),
                ({"how": "time", "day": "Sunday", "at": "23:00"}, [{"Type": "WeeklyTrigger", "DayOfWeek": "Sunday", "TimeOfDayTicks": 23 * 36_000_000_000}], "every Sunday at 23:00"),
                ({"how": "interval", "hours": 6}, [{"Type": "IntervalTrigger", "IntervalTicks": 6 * 36_000_000_000}], "every 6 hours"),
                ({"how": "startup"}, [{"Type": "StartupTrigger"}], "when the server starts"),
                ({"how": "manual"}, [], "only when you run it")):
            got = self.jf.tasks_schedule(self.saved, ["t1"], how)
            self.assertEqual(self.server.tasks[0]["Triggers"], trig)
            self.assertEqual(got["done"][0]["after"], words)
        for bad in ({"how": "interval", "hours": 0}, {"how": "time", "day": "Someday", "at": "04:00"}, {"how": "time", "day": "every", "at": "25:00"}, {"how": "weekly"}):
            with self.assertRaises(ValueError, msg=bad):
                self.jf.tasks_schedule(self.saved, ["t1"], bad)
        self.assertEqual(self.jf.tasks_schedule(self.saved, ["gone-0000"], "")["changed"], 0)


class AccessRoutes(unittest.TestCase):
    setUpClass, tearDownClass, call = (msa.Routes.__dict__[k] for k in ("setUpClass", "tearDownClass", "call"))

    def setUp(self):
        msa.Routes.setUp(self)
        self.server = MediaServerStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.server)
        p.start()
        self.addCleanup(p.stop)

    def test_access_asks_first_and_says_what_changed(self):
        values = {"every": False, "libraries": ["libseries"], "rating": "", "download": True, "delete": False, "streams": 0}
        r, got = self.call("POST", "/api/shared/jellyfin/people/access", {"ids": ["u2", "u3"], "values": values})
        self.assertEqual((r.status, got.get("reason")), (400, "confirm"))
        self.assertEqual(self.server.changes(), [])
        r, got = self.call("POST", "/api/shared/jellyfin/people/access", {"ids": ["u2", "u3"], "values": values, "confirmed": True})
        self.assertEqual(r.status, 200, got)
        self.assertTrue(got["said"].startswith("Jellyfin: 2 people given new access. Alex: every library"), got["said"])
        r, got = self.call("POST", "/api/shared/jellyfin/people/access", {"ids": ["u2"], "values": {**values, "rating": "999"}, "confirmed": True})
        self.assertEqual((r.status, got["errors"][0]["key"]), (400, "rating"))

    def test_a_schedule_needs_no_confirmation_and_is_read_back(self):
        r, got = self.call("POST", "/api/shared/jellyfin/tasks/schedule", {"ids": ["t1"], "values": {"how": "time", "day": "Monday", "at": "02:00"}})
        self.assertEqual(r.status, 200, got)
        self.assertEqual(got["changes"][0], {"id": "t1", "name": "Scan media library", "before": "every 12 hours", "after": "every Monday at 02:00"})
        self.assertEqual(self.call("POST", "/api/shared/jellyfin/tasks/schedule", {"ids": ["t1", "t2"], "values": {"how": "manual"}})[0].status, 400)


class PlexMaintenanceAndStop(unittest.TestCase):
    """Plex (PR 3 of batch A1): Now playing with Stop, the trash emptied, and maintenance at once, from recorded answers."""

    SESSIONS = {"MediaContainer": {"Metadata": [
        {"title": "Pilot", "grandparentTitle": "Harbour", "duration": 200, "viewOffset": 50, "Session": {"id": "abc123"}, "User": {"title": "Alex"},
         "Player": {"title": "Lounge TV", "product": "Plex for Android", "state": "paused"}, "TranscodeSession": {"videoDecision": "transcode"}},
        {"title": "No session", "Session": {"id": "bad id!"}}]}}

    def setUp(self):
        from tests.test_media_server_admin import PLEX_ADMIN
        from tests.test_media_servers_other import PLEX, Fetch
        self.fetch = Fetch({**PLEX_ADMIN, "/status/sessions": self.SESSIONS, "/status/sessions/terminate": "", "/library/sections/1/emptyTrash": "",
                            "/library/clean/bundles": "", "/library/optimize": ""})
        p = mock.patch.object(services, "_fetch", side_effect=self.fetch)
        p.start()
        self.addCleanup(p.stop)
        self.saved, self.plex = [PLEX], app_adapters.load("plex")

    def sent(self):
        return [(m, u.split("/", 3)[3]) for m, _p, _h, u in self.fetch.seen if m != "GET" or "terminate" in u]

    def test_now_playing_and_stop(self):
        self.assertEqual(self.plex.playing(self.saved), [{"id": "abc123", "user": "Alex", "title": "Harbour: Pilot", "device": "Lounge TV",
                                                          "app": "Plex for Android", "paused": True, "progress": 25, "converting": True}])
        got = self.plex.playing_stop(self.saved, ["abc123", "gone-0000"])
        self.assertEqual((got["changed"], got["skipped"][0]["why"]), (1, "It is not playing any more"))
        self.assertEqual(self.sent(), [("GET", "status/sessions/terminate?sessionId=abc123&reason=The+server%27s+owner+stopped+this+stream")])

    def test_without_plex_pass_the_words_say_so(self):
        self.fetch.table["/status/sessions/terminate"] = services.ServiceError("Plex refused the token")
        with self.assertRaisesRegex(services.ServiceError, "needs Plex Pass"):
            self.plex.playing_stop(self.saved, ["abc123"])

    def test_the_trash_and_maintenance_at_once(self):
        self.assertEqual(self.plex.libraries_empty_trash(self.saved, ["1", "gone-0000"])["changed"], 1)
        rows = {r["id"]: r for r in self.plex.tasks(self.saved)}
        self.assertEqual(rows["now-optimise"]["when"], "only when you run it")
        self.assertEqual(self.plex.tasks_run(self.saved, ["now-bundles", "now-optimise"])["changed"], 2)
        self.assertEqual(self.sent(), [("PUT", "library/sections/1/emptyTrash"), ("PUT", "library/clean/bundles"), ("PUT", "library/optimize?async=1")])
        with self.assertRaises(ValueError):
            self.plex.ms.admin_run_task(self.saved, "now-../x")

    def test_the_route_asks_first_for_the_trash_and_a_stop(self):
        for idea, action in (("libraries", "empty_trash"), ("playing", "stop")):
            self.assertEqual(app_adapters.RISK[(idea, action)], "confirm")


class EmbySwitchedOn(unittest.TestCase):
    """Emby (DASH-887): libraries, people with access and devices, each tried on a real Emby 4.10.3 and switched on. The
    stand-in answers as that Emby did: libraries changed by id, a person's libraries held by Guid, its stream limit's name."""

    def setUp(self):
        from starboard import mediaserver  # noqa: F401 (loads the media servers in their order)
        from starboard.mediaservers import emby
        from tests.media_server_stand_in import EmbyStandIn
        from tests.test_media_servers_other import EMBY
        self.emby_mod = emby
        self.server = EmbyStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.server)
        p.start()
        self.addCleanup(p.stop)
        self.saved = [EMBY]
        self.on = app_adapters.load("emby")

    def test_every_tried_part_is_on(self):
        self.assertEqual(self.emby_mod.TRIED, ("libraries", "people", "devices", "tasks"))
        self.assertEqual(self.on.ideas(), {"people": ["pause", "resume", "admin", "not_admin", "remove", "access"],
                                           "libraries": ["scan", "refresh", "add", "edit", "remove"], "tasks": ["run", "schedule"], "devices": ["sign_out"]})

    def test_change_when_a_task_runs(self):
        """DASH-888: as on the real Emby 4.10.3, the triggers are the same as Jellyfin's, and a run's longest time stays."""
        self.server.tasks[0]["Triggers"][0]["MaxRuntimeTicks"] = 4 * 36_000_000_000
        form = self.on.tasks_schedule_form(self.saved, ["t1"])
        self.assertEqual(form["values"], {"how": "interval", "hours": 12, "day": "every", "at": "03:00"})
        got = self.on.tasks_schedule(self.saved, ["t1"], {"how": "time", "day": "Sunday", "at": "02:15"})
        self.assertEqual(got["done"], [{"id": "t1", "name": "Scan media library", "before": "every 12 hours", "after": "every Sunday at 02:15"}])
        self.assertEqual(self.server.tasks[0]["Triggers"], [{"Type": "WeeklyTrigger", "DayOfWeek": "Sunday", "TimeOfDayTicks": 135 * 600_000_000,
                                                            "MaxRuntimeTicks": 4 * 36_000_000_000}])
        self.on.tasks_schedule(self.saved, ["t1"], {"how": "manual"})
        self.assertEqual(self.server.tasks[0]["Triggers"], [])
        self.assertEqual(self.on.tasks_schedule(self.saved, ["gone"], {"how": "manual"})["skipped"][0]["why"], "That task is not there any more")

    def test_libraries_are_changed_by_id(self):
        got = self.on.libraries_add(self.saved, [], {"name": "Children's series", "kind": "tvshows", "folder": "/data/media/kids/"})
        new = got["done"][0]["id"]
        self.assertEqual(self.server.libs[-1]["Locations"], ["/data/media/kids"], "the folder is added once")
        got = self.on.libraries_edit(self.saved, [new], {"name": "Kids", "folders": ["/data/media/kids2", "/data/media/kids3"]})
        self.assertEqual(got["done"], [{"id": new, "name": "Kids", "now": new}], "Emby keeps the id through a rename")
        self.assertEqual((self.server.libs[-1]["Name"], self.server.libs[-1]["Locations"]), ("Kids", ["/data/media/kids2", "/data/media/kids3"]))
        self.assertEqual(self.server.changes()[-4:], [("POST", "/Library/VirtualFolders/Paths"), ("POST", "/Library/VirtualFolders/Paths"),
                                                      ("POST", "/Library/VirtualFolders/Paths/Delete"), ("POST", "/Library/VirtualFolders/Name")])
        self.assertIn(("POST", "/Library/VirtualFolders/Name", {}, {"Id": new, "NewName": "Kids"}), self.server.seen)
        self.assertEqual(self.on.libraries_remove(self.saved, [new])["changed"], 1)
        self.assertEqual([x["Name"] for x in self.server.libs], ["Films", "Series"])
        self.assertIn(("POST", "/Library/VirtualFolders/Delete", {}, {"Id": new}), self.server.seen)

    def test_access_holds_guids_and_the_stream_limit_and_keeps_the_rest(self):
        before = dict(self.server.users[1]["Policy"])
        how = {"every": False, "libraries": ["3"], "rating": "15", "download": False, "delete": False, "streams": 3}
        got = self.on.people_access(self.saved, ["u2"], how)
        pol = self.server.users[1]["Policy"]
        self.assertEqual((pol["EnabledFolders"], pol["SimultaneousStreamLimit"]), ([f"{3:032x}"], 3))
        self.assertNotIn("MaxActiveSessions", pol)
        self.assertEqual((pol["EnableRemoteAccess"], pol["AuthenticationProviderId"]), (before["EnableRemoteAccess"], before["AuthenticationProviderId"]))
        self.assertTrue(got["done"][0]["after"].startswith("Films;"), got)
        self.assertEqual(self.on.ms.admin_user_access(self.saved, "u2")["libraries"], ["3"], "read back as Starboard's library id")

    def test_people_and_devices(self):
        self.assertEqual(self.on.people_pause(self.saved, ["u3"])["changed"], 1)
        self.assertTrue(self.server.users[2]["Policy"]["IsDisabled"])
        self.assertEqual(self.on.devices_sign_out(self.saved, ["d2", "gone-0000"])["changed"], 1)
        self.assertEqual([d["Id"] for d in self.server.devices], ["d1"])

    def test_the_key_goes_in_the_header_only(self):
        from tests.test_media_servers_other import EMBY
        seen = []
        real = self.server

        def spy(service, req, timeout):
            seen.append((req.full_url, req.get_header("X-emby-token")))
            return real(service, req, timeout)
        with mock.patch.object(services, "_fetch", side_effect=spy):
            self.on.libraries_add(self.saved, [], {"name": "Music", "kind": "music", "folder": "/data/media/music"})
            self.on.people_access(self.saved, ["u2"], {"every": True, "libraries": [], "rating": "", "download": True, "delete": False, "streams": 0})
            self.on.devices_sign_out(self.saved, ["d1"])
        self.assertTrue(seen)
        self.assertTrue(all(EMBY["api_key"] not in u and h == EMBY["api_key"] for u, h in seen))
