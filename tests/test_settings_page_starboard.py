"""Starboard's own settings on the shared settings model (DASH-868, batch S1). For each page, a migration test: what a
person saved before opens with the same meaning, and saving the page unchanged leaves the saved file exactly as it was.
Then the checks each page made before still refuse the same things."""
import json
import os
import tempfile
import types
import unittest

from starboard import config, people, settings_pages, settings_schema


class Handler:
    def __init__(self, data_dir):
        self.app = types.SimpleNamespace(config=config.Config(data_dir), data_dir=data_dir, log=types.SimpleNamespace(prune=self._prune))
        self.pruned, self.asked = 0, 0

    def _prune(self):
        self.pruned += 1

    def check_password(self, body):
        self.asked += 1


def act(h, page, action, **body):
    return settings_pages.act(h, settings_pages.adapter("starboard", page), page, action, body)


class Base(unittest.TestCase):
    saved = {}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        first = Handler(self.dir)  # a settings file as an older Starboard saved it
        first.app.config.data.update(self.saved)
        first.app.config.save()
        self.h = Handler(self.dir)

    def file(self):
        with open(os.path.join(self.dir, "config.json")) as f:
            return json.load(f)

    def same_after_saving_unchanged(self, page):
        before = self.file()
        v = act(self.h, page, "open")
        for g in v["schema"]["groups"]:
            act(self.h, page, "save", values={f["key"]: v["values"][f["key"]] for f in g["fields"]})
        after = self.file()
        self.assertEqual({k: before.get(k) for k in before if k != "auth"}, {k: after.get(k) for k in before if k != "auth"})
        self.assertEqual(self.h.asked, 0)  # none of these settings asked for the password before, and none do now
        return v


class Names(Base):
    saved = {"site_name": "Home  dashboard", "server_name": ""}

    def test_migration(self):
        v = self.same_after_saving_unchanged("names")
        self.assertEqual(v["values"], {"server_name": "", "site_name": "Home  dashboard"})
        self.assertEqual(v["schema"]["groups"][0]["save"], "group")

    def test_saves_and_the_old_checks_still_apply(self):
        act(self.h, "names", "save", values={"server_name": "T-Rex", "site_name": "Den"})
        self.assertEqual((self.h.app.config.data["server_name"], self.h.app.config.data["site_name"]), ("T-Rex", "Den"))
        act(self.h, "names", "save", values={"server_name": ""})  # empty shows no name, as before, never the word None
        self.assertEqual(self.h.app.config.data["server_name"], "")
        for bad in ({"site_name": ""}, {"server_name": "Much too long"}, {"site_name": "x" * 61}, {"other": 1}):
            with self.assertRaises(settings_schema.Invalid):
                act(self.h, "names", "save", values=bad)
        self.assertEqual(self.h.app.config.data["site_name"], "Den")


class ComingUp(Base):
    saved = {"upcoming_view": "calendar", "upcoming_days": 60}

    def test_migration(self):
        v = self.same_after_saving_unchanged("coming-up")
        self.assertEqual(v["values"], {"upcoming_view": "calendar", "upcoming_days": "60"})
        self.assertEqual(v["schema"]["groups"][0]["save"], "now")

    def test_saves_a_number_and_refuses_others(self):
        act(self.h, "coming-up", "save", values={"upcoming_days": "7"})
        self.assertEqual(self.h.app.config.data["upcoming_days"], 7)
        with self.assertRaises(settings_schema.Invalid):
            act(self.h, "coming-up", "save", values={"upcoming_days": "8"})


class Logs(Base):
    saved = {"logs": {"keep_days": 180, "max_mb": 250, "detail": "day", "detail_until": 1999999999, "show_lines": 500, "alerts_only": True}}

    def test_migration_keeps_the_24_hour_end_and_the_other_log_settings(self):
        v = self.same_after_saving_unchanged("logs")
        self.assertEqual(v["values"], {"keep_days": "180", "max_mb": "250", "detail": "day"})
        self.assertEqual(self.h.app.config.data["logs"]["detail_until"], 1999999999)
        self.assertEqual(self.h.pruned, 0)

    def test_a_change_applies_at_once(self):
        act(self.h, "logs", "save", values={"keep_days": "7"})
        lg = self.h.app.config.data["logs"]
        self.assertEqual((lg["keep_days"], lg["max_mb"], lg["show_lines"], lg["alerts_only"]), (7, 250, 500, True))
        self.assertEqual(self.h.pruned, 1)
        with self.assertRaises(settings_schema.Invalid):
            act(self.h, "logs", "save", values={"max_mb": "1000"})


class Sessions(Base):
    saved = {"session_days": 45, "secure_cookies": True}

    def test_migration(self):
        v = self.same_after_saving_unchanged("sessions")
        self.assertEqual(v["values"], {"session_days": 45})
        f = v["schema"]["groups"][0]["fields"][0]
        self.assertEqual((f["min"], f["max"], f["gate"]), (1, 90, "none"))

    def test_the_old_limits(self):
        act(self.h, "sessions", "save", values={"session_days": "90"})
        self.assertEqual(self.h.app.config.data["session_days"], 90)
        for bad in ("0", "91", "2.5", "many", ""):
            with self.assertRaises(settings_schema.Invalid):
                act(self.h, "sessions", "save", values={"session_days": bad})
        self.assertEqual(self.h.app.config.data["session_days"], 90)
        self.assertTrue(self.h.app.config.data["secure_cookies"])


class Person(Base):
    def setUp(self):
        super().setUp()
        self.sam = people.add(self.dir, "Sam", "sam@example.com", "child")
        people.add(self.dir, "Alex", "", "household")

    def people_file(self):
        with open(os.path.join(self.dir, people.FILE)) as f:
            return json.load(f)

    def test_migration(self):
        before = self.people_file()
        v = act(self.h, "person", "open", person=self.sam["id"])
        self.assertEqual(v["values"], {"name": "Sam", "email": "sam@example.com", "role": "child"})
        act(self.h, "person", "save", person=self.sam["id"], values=v["values"])
        self.assertEqual(before, self.people_file())

    def test_add_change_and_the_old_checks(self):
        v = act(self.h, "person", "save", values={"name": "Jo", "email": "", "role": "guest"})
        self.assertEqual(v["values"], {"name": "Jo", "email": "", "role": "guest"})
        jo = next(p for p in self.people_file()["people"] if p["name"] == "Jo")
        self.assertEqual((jo["role"], jo["state"]), ("guest", "active"))
        act(self.h, "person", "save", person=jo["id"], values={"role": "household"})
        self.assertEqual(next(p for p in self.people_file()["people"] if p["id"] == jo["id"])["role"], "household")
        cases = [({"name": "alex", "email": "", "role": "guest"}, "name"), ({"name": "Kim", "email": "not an address", "role": "guest"}, "email"),
                 ({"name": "Kim", "email": "", "role": "owner"}, "role"), ({"name": "", "role": "guest"}, "name")]
        for values, key in cases:
            with self.assertRaises(settings_schema.Invalid) as e:
                act(self.h, "person", "save", values=values)
            self.assertEqual(e.exception.errors[0]["key"], key)
        people.set_state(self.dir, jo["id"], "remove")
        with self.assertRaises(settings_schema.Invalid):
            act(self.h, "person", "save", person=jo["id"], values={"name": "Joanne"})
        with self.assertRaises(LookupError):
            act(self.h, "person", "open", person="p-00000000")


if __name__ == "__main__":
    unittest.main()
