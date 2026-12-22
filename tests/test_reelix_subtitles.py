"""Settings, Reelix, Subtitles (DASH-862): Reelix's and Bazarr's subtitle settings on one schema, through the one settings
route, against tests/reelix_stand_in.py and tests/bazarr_stand_in.py."""
import json
import types
import unittest
from unittest import mock

from starboard import reelix_admin, reelix_subtitles, settings_pages, settings_schema
from tests.bazarr_stand_in import BazarrStandIn
from tests.bazarr_stand_in import serve as serve_bazarr
from tests.reelix_stand_in import StandIn, serve

PASSWORD = "reelix-admin-password"


class SubtitlesTest(unittest.TestCase):
    def setUp(self):
        self.reelix = StandIn(password=PASSWORD)
        self.server, self.base = serve(self.reelix)
        self.bazarr = BazarrStandIn()
        self.bserver, self.bbase = serve_bazarr(self.bazarr)
        self.services = [{"type": "bazarr", "url": self.bbase, "api_key": self.bazarr.key}]
        app = types.SimpleNamespace(data_dir="/nowhere", config=types.SimpleNamespace(data={"services": self.services}),
                                    limits=types.SimpleNamespace(attempt=lambda a: True, clear=lambda a: None))
        self.h = types.SimpleNamespace(app=app, client_address_text=lambda: "127.0.0.1")
        p = mock.patch.object(reelix_admin, "base_url", return_value=self.base)
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        for s in (self.server, self.bserver):
            s.shutdown()
            s.server_close()

    def act(self, action, **body):
        return settings_pages.act(self.h, reelix_subtitles, "settings", action, {"password": PASSWORD, **body})

    def test_registered_on_the_one_route(self):
        self.assertIs(settings_pages.adapter("subtitles", "settings"), reelix_subtitles)
        with self.assertRaises(LookupError):
            settings_pages.adapter("subtitles", "other")

    def test_open_shows_both_apps_and_never_a_secret(self):
        self.reelix.subtitles["opensubtitles"].update(api_key="key-1", password="pw-1", username="sam")
        form = self.act("open")
        self.assertEqual([g["id"] for g in form["schema"]["groups"]],
                         ["reelix", "languages", "opensubtitles", "addons", "bazarr-sources"])
        self.assertEqual(form["schema"]["gate"], "app-admin")
        v = form["values"]
        self.assertEqual(v["os_api_key"], {"set": True})
        self.assertEqual(v["os_password"], {"set": True})
        self.assertEqual((v["os_username"], v["bazarr_providers"], v["bazarr_default"]), ("sam", ["embeddedsubtitles"], False))
        self.assertNotIn("key-1", json.dumps(form))
        self.assertNotIn("pw-1", json.dumps(form))

    def test_without_bazarr_only_reelix_shows(self):
        self.services.clear()
        with mock.patch("starboard.stack.app_url", return_value=None):
            form = self.act("open")
        self.assertNotIn("bazarr-sources", [g["id"] for g in form["schema"]["groups"]])
        self.act("save", values={"languages": ["en"], "sdh": True})
        self.assertEqual(self.reelix.subtitles["languages"], [{"code": "en", "normal": True, "sdh": True, "forced": False}])
        self.assertEqual(self.bazarr.posts, [])

    def test_languages_go_to_reelix_and_to_bazarr_profile_keeping_others(self):
        with self.assertRaisesRegex(ValueError, "Choose at least one language first"):
            self.act("save", values={"bazarr_default": True})
        self.act("save", values={"languages": ["en"]})
        self.act("save", values={"bazarr_default": True})
        self.act("save", values={"languages": ["en", "pt-BR"], "sdh": True})
        self.assertEqual([lang["code"] for lang in self.reelix.subtitles["languages"]], ["en", "pt-BR"])
        names = [p["name"] for p in self.bazarr.profiles]
        self.assertEqual(names, ["Anime", "Starboard"])  # the person's own profile is kept
        mine = self.bazarr.profiles[1]
        self.assertEqual([(i["language"], i["hi"]) for i in mine["items"]], [("en", "False"), ("en", "True"), ("pb", "False"), ("pb", "True")])
        self.assertEqual(self.bazarr.enabled, {"en", "pb", "fr"})  # fr is still used by Anime
        g = self.bazarr.settings["general"]
        self.assertEqual((g["serie_default_enabled"], g["movie_default_enabled"], g["movie_default_profile"]), (True, True, str(mine["profileId"])))
        self.assertTrue(self.act("open")["values"]["bazarr_default"])
        out = self.act("save", values={"bazarr_default": False})
        self.assertFalse(self.bazarr.settings["general"]["serie_default_enabled"])
        self.assertEqual(out["done"], ["Bazarr's subtitle settings saved"])

    def test_the_account_goes_to_both_and_a_kept_secret_stays(self):
        self.reelix.subtitles["opensubtitles"].update(api_key="key-1", password="old")
        out = self.act("save", values={"os_enabled": True, "os_username": "sam", "os_password": {"value": "new-pw"}, "languages": ["en"]})
        self.assertEqual(out["done"], ["Reelix's subtitle settings saved", "Bazarr's subtitle settings saved"])
        os_ = self.reelix.subtitles["opensubtitles"]
        self.assertEqual((os_["enabled"], os_["username"], os_["password"], os_["api_key"]), (True, "sam", "new-pw", "key-1"))
        self.assertEqual(self.bazarr.settings["opensubtitlescom"]["password"], "new-pw")
        sent = len(self.bazarr.posts)
        out = self.act("save", values={"upgrade": False})  # the API key and password left as they were are kept
        self.assertEqual((self.reelix.subtitles["opensubtitles"]["api_key"], self.reelix.subtitles["opensubtitles"]["password"]), ("key-1", "new-pw"))
        self.assertEqual((len(self.bazarr.posts), out["done"]), (sent, ["Reelix's subtitle settings saved"]))  # nothing of Bazarr's changed

    def test_reelix_refusal_said_in_words_and_values_checked(self):
        with self.assertRaisesRegex(ValueError, "Reelix did not save the subtitles: subtitles need at least one language"):
            self.act("save", values={"enabled": True})
        self.assertFalse(self.reelix.subtitles["enabled"])
        with self.assertRaises(settings_schema.Invalid):
            self.act("save", values={"languages": ["xx"]})
        with self.assertRaises(settings_schema.Invalid):
            self.act("save", values={"bazarr_providers": []})
        with self.assertRaises(settings_schema.Invalid):
            self.act("save", values={"stremio_addons": ["not an address"]})
        self.assertEqual(self.bazarr.posts, [])

    def test_providers_and_a_bazarr_with_a_wrong_key(self):
        self.act("save", values={"bazarr_providers": ["opensubtitlescom", "yifysubtitles"]})
        self.assertEqual(self.bazarr.settings["general"]["enabled_providers"], ["opensubtitlescom", "yifysubtitles"])
        self.services[0]["api_key"] = "wrong"
        with self.assertRaisesRegex(settings_pages.AppProblem, "did not accept the key"):
            self.act("open")

    def test_a_provider_bazarr_already_has_stays_a_choice(self):
        self.bazarr.settings["general"]["enabled_providers"] = ["embeddedsubtitles", "subdl"]
        form = self.act("open")
        field = next(f for g in form["schema"]["groups"] for f in g["fields"] if f["key"] == "bazarr_providers")
        self.assertIn("subdl", [c["value"] for c in field["choices"]])

    def test_a_wrong_reelix_password_is_refused(self):
        with self.assertRaises(settings_pages.AppProblem) as e:
            settings_pages.act(self.h, reelix_subtitles, "settings", "open", {"password": "not it"})
        self.assertEqual((e.exception.status, e.exception.reason), (401, "password"))


if __name__ == "__main__":
    unittest.main()
