"""The shared settings model (DASH-856): one checker for every settings schema and the one validator for values."""
import json
import pathlib
import unittest

from starboard import settings_schema as ss

ROOT = pathlib.Path(__file__).resolve().parent.parent


def page(*groups, **extra):
    return {"schema": 1, "id": "example.page", "title": "Example", "groups": list(groups), **extra}


def group(gid, *fields, **extra):
    return {"id": gid, "title": gid.title(), "fields": list(fields), **extra}


EVERY = page(
    group("choices",
          {"key": "on", "kind": "bool", "label": "Turned on"},
          {"key": "mode", "kind": "select", "label": "Mode", "choices": ["a", {"value": "b", "label": "Bee", "hint": "The second"}]},
          {"key": "codecs", "kind": "multi_select", "label": "Codecs", "choices": ["h264", "hevc"], "show_if": {"key": "on", "value": True}},
          {"key": "folder", "kind": "path", "label": "Folder"},
          {"key": "at", "kind": "time", "label": "Start at"},
          {"key": "hours", "kind": "window", "label": "Quiet hours"},
          {"key": "when", "kind": "schedule", "label": "When"},
          {"key": "order", "kind": "order", "label": "Order", "choices": ["x", "y"]}),
    group("address",
          {"key": "server", "kind": "url", "label": "Server", "required": True, "test": "connection"},
          {"key": "port", "kind": "number", "label": "Port", "min": 1, "max": 65535, "risky": True,
           "confirm": {"message": "Devices that use the old port stop connecting.", "button": "Change the port"}},
          {"key": "limit", "kind": "optional_number", "label": "Limit", "min": 1, "max": 10},
          {"key": "words", "kind": "list", "label": "Words", "max_items": 3, "max_length": 10},
          {"key": "headers", "kind": "pairs", "label": "Headers", "columns": ["Name", "Value"]},
          {"key": "who", "kind": "people", "label": "People", "rights": [{"id": "download", "label": "Can download"}]},
          {"key": "https", "kind": "switch", "label": "Use HTTPS", "needs_restart": True},
          {"key": "name", "kind": "text", "label": "Name", "pattern": "[a-z]+", "max_length": 20}),
    group("keys", {"key": "api_key", "kind": "secret", "label": "API key", "gate": "none"},
          {"key": "pin", "kind": "secret", "label": "PIN", "required": True}),
    group("more", {"key": "page", "kind": "custom", "label": "Its own page"}, advanced=True))


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.s = ss.check(EVERY)
        self.by = {f["key"]: f for _, f in ss.fields(self.s)}

    def test_old_kind_names_are_read_as_the_new_ones(self):
        kinds = {k: self.by[k]["kind"] for k in ("on", "mode", "codecs", "folder", "server", "limit")}
        self.assertEqual(kinds, {"on": "switch", "mode": "choice", "codecs": "choices", "folder": "folder", "server": "address", "limit": "number"})
        self.assertFalse(self.by["limit"]["required"])
        self.assertEqual(self.by["mode"]["choices"][0], {"value": "a", "label": "a"})

    def test_the_save_mode_comes_from_the_kinds_of_each_group(self):
        self.assertEqual([g["save"] for g in self.s["groups"]], ["now", "group", "now", "now"])
        with self.assertRaises(ss.SchemaError) as e:
            ss.check(page(group("g", {"key": "a", "kind": "text", "label": "A"}, save="now")))
        self.assertIn("cannot be now", str(e.exception))
        self.assertEqual(ss.check(page(group("g", {"key": "a", "kind": "switch", "label": "A"}, save="group")))["groups"][0]["save"], "group")

    def test_secrets_addresses_and_risky_fields_ask_for_the_password_whatever_the_schema_says(self):
        self.assertEqual({k: self.by[k]["gate"] for k in ("api_key", "pin", "server", "port", "on", "name")},
                         {"api_key": "password", "pin": "password", "server": "password", "port": "password", "on": "none", "name": "none"})
        self.assertEqual(ss.gate_for(self.s, ["on", "name"]), "none")
        self.assertEqual(ss.gate_for(self.s, ["on", "port"]), "password")

    def test_a_confirm_raises_the_gate_and_is_given_for_the_dialog(self):
        s = ss.check(page(group("g", {"key": "a", "kind": "choice", "label": "A", "choices": ["x"], "confirm": {"message": "It stops.", "button": "Change it"}})))
        self.assertEqual(ss.fields(s)[0][1]["gate"], "password")
        self.assertEqual(ss.confirms(s, ["a"]), [{"message": "It stops.", "button": "Change it", "key": "a"}])

    def test_an_app_admin_page_keeps_its_gate_on_every_field(self):
        s = ss.check(page(group("g", {"key": "a", "kind": "switch", "label": "A"}, {"key": "k", "kind": "secret", "label": "K"}), gate="app-admin"))
        self.assertEqual([f["gate"] for _, f in ss.fields(s)], ["app-admin", "app-admin"])
        self.assertEqual(ss.gate_for(s, ["a"]), "app-admin")

    def test_needs_restart_is_app_or_none(self):
        self.assertEqual((self.by["https"]["needs_restart"], self.by["on"]["needs_restart"]), ("app", "none"))
        self.assertTrue(ss.restart_needed(self.s, ["https"]))
        self.assertFalse(ss.restart_needed(self.s, ["on"]))

    def test_problems_are_all_listed(self):
        bad = page(group("g", {"key": "a", "kind": "dial", "label": "A"}, {"key": "a", "kind": "text", "label": "B"},
                         {"key": "n", "kind": "number", "label": "N", "min": 5, "max": 1},
                         {"key": "c", "kind": "text", "label": "C", "show_if": {"key": "later", "value": 1}},
                         {"key": "later", "kind": "switch", "label": "L", "inherits": True},
                         {"key": "d", "kind": "number", "label": "D", "default": "x", "colour": "red"}), id="Not An Id")
        with self.assertRaises(ss.SchemaError) as e:
            ss.check(bad)
        words = " | ".join(e.exception.problems)
        for part in ("id must be", "kind must be one of", "used twice", "min is more than max", "show_if must name a field before it",
                     "inherits needs levels", "default is not a value", "colour is not part of a field"):
            self.assertIn(part, words)

    def test_levels_scope_and_preview(self):
        s = ss.check(page(group("g", {"key": "size", "kind": "choice", "label": "Size", "choices": ["s", "m"], "inherits": True},
                                preview={"kind": "stage", "fields": ["size"]}),
                          levels=[{"id": "network", "label": "Network default"}, {"id": "channel", "label": "Channel override", "label_one": "Station default", "min_members": 2}],
                          scope="channel", preview={"kind": "text"}))
        self.assertEqual(s["scope"], "channel")
        for bad in ({"levels": [{"id": "a", "label": "A"}], "scope": "b"}, {"scope": "a"}, {"preview": {"kind": "video"}}):
            with self.assertRaises(ss.SchemaError):
                ss.check(page(group("g", {"key": "a", "kind": "switch", "label": "A"}), **bad))

    def test_every_schema_file_starboard_ships_is_well_formed(self):
        for path in sorted((ROOT / "starboard" / "settings_schemas").glob("*.json")):
            with self.subTest(path.name):
                s = ss.check(json.loads(path.read_text()))
                self.assertEqual(f"{s['id']}.json", path.name)


class ViewTest(unittest.TestCase):
    def test_a_secret_is_never_sent_only_whether_one_is_saved(self):
        s = ss.check(EVERY)
        v = ss.view(s, {"api_key": "abc123", "pin": "", "on": True})
        self.assertEqual((v["values"]["api_key"], v["values"]["pin"], v["values"]["on"]), ({"set": True}, {"set": False}, True))
        self.assertNotIn("abc123", json.dumps(v))
        self.assertNotIn("page", v["values"])

    def test_origin_inherited_unavailable_and_elsewhere(self):
        s = ss.check(page(group("g", {"key": "size", "kind": "choice", "label": "Size", "choices": ["s", "m"], "default": "m"},
                                {"key": "port", "kind": "number", "label": "Port"}, {"key": "k", "kind": "secret", "label": "K"}),
                          levels=[{"id": "network", "label": "Network default"}, {"id": "channel", "label": "Channel override"}], scope="channel"))
        v = ss.view(s, {}, {"size": {"origin": "network", "inherited": "s", "inherited_label": "Small"},
                            "port": {"elsewhere": "Jellyfin", "value": 8096, "link": "/settings-jellyfin.html"},
                            "k": {"unavailable": "Connect the app first", "link": "/settings.html", "elsewhere": "Jellyfin", "value": "secret"}})
        self.assertEqual(v["values"]["size"], "m")
        self.assertEqual(v["about"]["size"], {"origin": {"level": "network", "label": "Network default"}, "inherited": {"value": "s", "label": "Small"}})
        self.assertEqual(v["about"]["port"]["elsewhere"], {"app": "Jellyfin", "value": 8096, "link": "/settings-jellyfin.html"})
        self.assertEqual(v["about"]["k"]["unavailable"]["reason"], "Connect the app first")
        self.assertEqual(v["about"]["k"]["elsewhere"]["value"], "")


class CleanTest(unittest.TestCase):
    def setUp(self):
        self.s = ss.check(EVERY)

    def errors(self, values, current=None):
        with self.assertRaises(ss.Invalid) as e:
            ss.clean(self.s, values, current)
        return {x["key"]: x["message"] for x in e.exception.errors}

    def test_good_values_come_back_checked(self):
        out = ss.clean(self.s, {"on": "on", "mode": "b", "codecs": ["hevc", "h264"], "folder": "/media/tv", "at": "22:00",
                                "hours": {"from": "01:00", "to": "06:00", "days": [6, 0, 6]}, "when": {"every": "week", "at": "03:00", "day": 1},
                                "order": ["y", "x"], "server": "http://jellyfin:8096", "port": "8097", "limit": "", "words": "srt, nfo",
                                "headers": [{"key": "X-A", "value": "1"}, {"key": "", "value": ""}], "who": {"sam": ["download"]},
                                "https": False, "name": "abc"})
        self.assertEqual(out["codecs"], ["h264", "hevc"])
        self.assertEqual((out["port"], out["limit"], out["words"]), (8097, None, ["srt", "nfo"]))
        self.assertEqual(out["hours"]["days"], [0, 6])
        self.assertEqual(out["headers"], [{"key": "X-A", "value": "1"}])
        self.assertIs(out["on"], True)

    def test_one_set_of_error_words(self):
        e = self.errors({"port": "70000", "limit": "two", "server": "not an address", "name": "ABC", "mode": "c", "words": "a,b,c,d",
                         "headers": [{"key": "A", "value": "1"}, {"key": "A", "value": "2"}], "at": "25:00", "on": "maybe", "nope": 1, "page": 1})
        self.assertEqual(e["port"], "Enter port from 1 to 65535")
        self.assertEqual(e["limit"], "Enter limit as a whole number")
        self.assertEqual(e["server"], "Enter server as an address, such as http://jellyfin:8096")
        self.assertEqual(e["name"], "Enter name in the form the hint gives")
        self.assertEqual(e["mode"], "Choose one of the choices for mode")
        self.assertIn("up to 3", e["words"])
        self.assertIn("A is there twice", e["headers"])
        self.assertEqual(e["at"], "Enter start at as a time, such as 22:00")
        self.assertEqual(e["on"], "Choose on or off for turned on")
        self.assertEqual(e["nope"], "nope is not a setting on this page")
        self.assertEqual(e["page"], "Its own page is saved on its own page")
        self.assertEqual(self.errors({"server": ""})["server"], "Enter server")

    def test_a_secret_is_kept_set_or_removed(self):
        for keep in (None, "", "********", {"set": True}):
            self.assertEqual(ss.clean(self.s, {"api_key": keep}), {})
        self.assertEqual(ss.clean(self.s, {"api_key": {"value": " new-key "}}), {"api_key": "new-key"})
        self.assertEqual(ss.clean(self.s, {"api_key": {"clear": True}}), {"api_key": None})
        self.assertIn("not removed", self.errors({"pin": {"clear": True}})["pin"])
        self.assertEqual(self.errors({"pin": {"value": "  "}})["pin"], "Enter PIN")

    def test_a_field_hidden_by_show_if_is_still_checked(self):
        self.assertIn("codecs", self.errors({"on": False, "codecs": ["vp9"]}))

    def test_a_choice_can_keep_the_value_the_app_holds(self):
        s = ss.check(page(group("g", {"key": "lang", "kind": "choice", "label": "Language", "choices": ["en-GB"], "keep_current": True})))
        self.assertEqual(ss.clean(s, {"lang": "eo"}, {"lang": "eo"}), {"lang": "eo"})
        with self.assertRaises(ss.Invalid):
            ss.clean(s, {"lang": "eo"}, {"lang": "en-GB"})

    def test_a_long_hostile_address_is_refused_quickly(self):
        # CodeQL py/redos (alert 94): the address pattern must not backtrack on a long string that almost matches.
        import time
        for hostile in ("a." * 900 + "!", "a" * 1990 + ":", "http://" + "a." * 990 + " ", "a" * 50_000):
            began = time.perf_counter()
            self.assertIn("server", self.errors({"server": hostile}))
            began_raw = time.perf_counter()
            ss.ADDRESS.match(hostile)
            self.assertLess(time.perf_counter() - began_raw, 0.05)
            self.assertLess(time.perf_counter() - began, 0.5)
        ok = ss.clean(self.s, {"server": "https://jellyfin.example:8096/web/index.html"})
        self.assertEqual(ok["server"], "https://jellyfin.example:8096/web/index.html")

    def test_values_must_be_an_object(self):
        with self.assertRaises(ss.Invalid):
            ss.clean(self.s, ["on"])


if __name__ == "__main__":
    unittest.main()
