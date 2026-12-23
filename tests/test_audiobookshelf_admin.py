"""Audiobookshelf on the shared pages (DASH-863): libraries, backups and what it does by itself, against a stand-in that
answers as Audiobookshelf 3.0.0 did on a test server."""
import unittest
from unittest import mock

from starboard import app_adapters, services, shared_pages
from tests.abs_stand_in import KEY, AbsStandIn
from tests.app_adapter_contract import AdapterContract

ABS = {"id": "abs", "name": "Audiobookshelf", "type": "audiobookshelf", "url": "http://abs.example:13378", "api_key": KEY, "enabled": True}


class Base(unittest.TestCase):
    def setUp(self):
        self.app = AbsStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.app)
        p.start()
        self.addCleanup(p.stop)
        self.adapter = app_adapters.load("audiobookshelf")
        self.saved = [ABS]
        self.sent = lambda: [(m, path) for m, path, *_ in self.app.seen if path != "/api/authorize"]


class AudiobookshelfContract(AdapterContract, Base):
    SECRET = KEY


class Audiobookshelf(Base):
    def test_it_offers_libraries_backups_and_tasks_and_nothing_untried(self):
        self.assertEqual(self.adapter.ideas(), {"libraries": ["scan", "add", "edit", "remove"], "tasks": ["run", "schedule"], "backups": ["make"]})
        ov = shared_pages.overview(self.saved, "audiobookshelf")
        self.assertTrue(ov["ready"])
        self.assertEqual(self.app.seen, [], "the overview asks the app nothing")

    def test_libraries_are_read_with_their_kind_folders_and_count(self):
        rows = self.adapter.libraries(self.saved)
        self.assertEqual([(r["name"], r["type"], r["folders"], r["count"]) for r in rows],
                         [("Audiobooks", "audiobooks", ["/media/audiobooks"], 48), ("Radio", "podcasts", ["/media/radio"], 12)])

    def test_scan_one_or_every_library(self):
        self.adapter.libraries_scan(self.saved, ["lib-radio"])
        self.assertEqual(self.app.changes(), [("POST", "/api/libraries/lib-radio/scan")])
        got = self.adapter.libraries_scan(self.saved, [])
        self.assertEqual(got["done"], [{"id": "", "name": "every library"}])
        self.assertEqual(len(self.app.changes()), 3)

    def test_add_checks_the_folder_with_audiobookshelf_first(self):
        with self.assertRaisesRegex(ValueError, "cannot find /media/nowhere"):
            self.adapter.libraries_add(self.saved, [], {"name": "Kids", "kind": "book", "folder": "/media/nowhere"})
        with self.assertRaisesRegex(ValueError, "not a folder"):
            self.adapter.libraries_add(self.saved, [], {"name": "Kids", "kind": "book", "folder": "/media/../etc"})
        with self.assertRaisesRegex(ValueError, "named Audiobooks already"):
            self.adapter.libraries_add(self.saved, [], {"name": "audiobooks", "kind": "book", "folder": "/media/books"})
        self.assertEqual(self.app.changes(), [])
        got = self.adapter.libraries_add(self.saved, [], {"name": "Books", "kind": "book", "folder": "/media/books/"})
        self.assertEqual(got["changed"], 1)
        self.assertEqual(self.app.libs[-1]["folders"], [{"fullPath": "/media/books"}])

    def test_change_sets_name_and_folders_then_scans(self):
        self.adapter.libraries_edit(self.saved, ["lib-audiobooks"], {"name": "Listening", "folders": ["/media/audiobooks", "/media/podcasts"]})
        x = self.app.libs[0]
        self.assertEqual((x["name"], [f["fullPath"] for f in x["folders"]]), ("Listening", ["/media/audiobooks", "/media/podcasts"]))
        self.assertEqual(self.app.changes()[-1], ("POST", "/api/libraries/lib-audiobooks/scan"))

    def test_remove_needs_the_password_and_is_read_back(self):
        handler = mock.Mock()
        handler.app.data_dir = "/nonexistent"
        handler.session_label.return_value = "s"
        with self.assertRaises(shared_pages.Refused):
            shared_pages.act(handler, self.saved, "audiobookshelf", "libraries", "remove", {"ids": ["lib-radio"]})
        with mock.patch("starboard.api_v1.audit"):
            got = shared_pages.act(handler, self.saved, "audiobookshelf", "libraries", "remove", {"ids": ["lib-radio"], "confirmed": True, "password": "x"})
        handler.check_password.assert_called_once()
        self.assertEqual(got["changes"][0]["after"], "no longer listed")
        self.assertEqual([x["id"] for x in self.app.libs], ["lib-audiobooks"])

    def test_backups_newest_first_and_make_one(self):
        self.adapter.backups_make(self.saved, [])
        rows = self.adapter.backups(self.saved)
        self.assertEqual(len(rows), 2)
        self.assertGreater(rows[0]["made"], rows[1]["made"])
        self.assertIn("Audiobookshelf 3.0.0", rows[1]["what"])

    def test_tasks_say_when_in_words(self):
        rows = {r["id"]: r for r in self.adapter.tasks(self.saved)}
        self.assertEqual(rows["backup"]["when"], "Every day at 01:30, keeps 2")
        self.assertEqual(rows["scan.lib-radio"]["when"], "Every day at 04:00")
        self.assertEqual(rows["scan.lib-audiobooks"]["when"], "Only when you run it")

    def test_backup_time_and_how_many_are_kept(self):
        form = self.adapter.tasks_schedule_form(self.saved, ["backup"])
        self.assertEqual(form["values"], {"how": "time", "day": "every", "at": "01:30", "keep": 2})
        got = self.adapter.tasks_schedule(self.saved, ["backup"], {"how": "time", "day": "Sunday", "at": "02:05", "keep": 5})
        self.assertEqual(self.app.settings, {"backupSchedule": "5 2 * * 0", "backupsToKeep": 5, "maxBackupSize": 1})
        self.assertEqual((got["done"][0]["before"], got["done"][0]["after"]), ("Every day at 01:30, keeps 2", "Every Sunday at 02:05, keeps 5"))
        self.adapter.tasks_schedule(self.saved, ["backup"], {"how": "manual"})
        self.assertIs(self.app.settings["backupSchedule"], False)

    def test_a_library_scan_time(self):
        self.adapter.tasks_schedule(self.saved, ["scan.lib-audiobooks"], {"how": "time", "day": "every", "at": "23:45"})
        self.assertEqual(self.app.libs[0]["settings"]["autoScanCronExpression"], "45 23 * * *")
        self.adapter.tasks_run(self.saved, ["scan.lib-audiobooks", "backup"])
        self.assertEqual(self.app.changes()[-2:], [("POST", "/api/libraries/lib-audiobooks/scan"), ("POST", "/api/backups")])

    def test_a_timetable_starboard_did_not_set_is_said_and_replaced_only_on_save(self):
        self.app.libs[1]["settings"]["autoScanCronExpression"] = "*/15 * * * *"
        form = self.adapter.tasks_schedule_form(self.saved, ["scan.lib-radio"])
        self.assertIn("On its own timetable (*/15 * * * *)", form["schema"]["about"])
        self.assertIn("Saving replaces", form["schema"]["about"])
        self.assertNotIn("other", form["values"])

    def test_the_version_is_what_audiobookshelf_says(self):
        self.assertEqual(self.adapter.version(self.saved), {"version": "3.0.0"})


if __name__ == "__main__":
    unittest.main()
