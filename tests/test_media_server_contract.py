"""The shared media server contract suite (#296, API 1.27) run for every media server: Jellyfin, Emby and Plex (recorded answers,
nothing real is asked) and a plug-in with its own container (a stand-in container). A new media server passes this or is not one."""
import contextlib
import json
import os
import tempfile
import unittest
from unittest import mock

from starboard import config, mediaserver, plugin_cards, plugin_tester, plugins, plugins_admin as pa, services
from starboard.mediaservers import container, emby, plex
from tests.media_server_container_stand_in import KEY, StandIn
from tests.media_server_contract import ContractSuite
from tests.test_media_servers_other import EMBY, EMBY_ANSWERS, JF, PLEX, PLEX_ANSWERS, Fetch
from tests.test_mediaserver import fake as jellyfin_fake

MANIFEST = {
    "manifest_version": 1, "id": "cinema", "name": "Cinema", "version": "1.0.0", "description": "A made-up media server for tests.",
    "author": "Test", "licence": "MIT", "homepage": "https://example.invalid/cinema", "support_url": "https://example.invalid/cinema/help", "starboard_api": ">=1.27 <2.0", "provides": "media-server", "permissions": ["slot:media-server"],
    "containers": [{"name": "app", "image": "example.invalid/cinema@sha256:0000000000000000000000000000000000000000000000000000000000000000", "port": 8080}],
    "media_server": {"capabilities": ["admin_libraries"], "keys": [{"what": "Sign-in", "where": "Cinema's own settings", "kept": "The plug-in's settings"}]},
}


class Jellyfin(ContractSuite, unittest.TestCase):
    SECRET = JF["api_key"]

    def setUp(self):
        p = mock.patch.object(services, "_fetch", side_effect=jellyfin_fake)
        self.fetch = p.start()
        self.addCleanup(p.stop)
        self.adapter, self.saved = mediaserver.Jellyfin(), [{**JF, "url": "http://127.0.0.1:8096"}]

    @contextlib.contextmanager
    def take_down(self):
        with mock.patch.object(services, "_fetch", side_effect=services.ServiceError("Cannot reach Jellyfin")):
            yield


class RecordedAnswers(ContractSuite):
    answers = {}

    def setUp(self):
        self.table = dict(self.answers)
        p = mock.patch.object(services, "_fetch", side_effect=Fetch(self.table))
        p.start()
        self.addCleanup(p.stop)

    @contextlib.contextmanager
    def take_down(self):
        old = dict(self.table)
        self.table.update({k: services.ServiceError("Cannot reach it") for k in old})
        try:
            yield
        finally:
            self.table.update(old)


class EmbyServer(RecordedAnswers, unittest.TestCase):
    answers, SECRET = EMBY_ANSWERS, EMBY["api_key"]
    adapter, saved = emby.Emby(), [EMBY]


class PlexServer(RecordedAnswers, unittest.TestCase):
    answers, SECRET = PLEX_ANSWERS, PLEX["api_key"]
    adapter, saved = plex.Plex(), [PLEX]


class InContainer(unittest.TestCase):
    """The container form: a plug-in the person added, answering at /media-server/ on its own port."""

    @classmethod
    def setUpClass(cls):
        cls.stand = StandIn().start()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = cls.tmp.name
        cls.manifest = json.loads(json.dumps(MANIFEST))
        cls.manifest["containers"][0]["port"] = cls.stand.port

    @classmethod
    def tearDownClass(cls):
        cls.stand.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.stand.mode, self.stand.down, self.stand.seen[:] = "good", False, []
        where = pa.folder(self.d, "cinema")
        os.makedirs(where, exist_ok=True)
        for name, text in (("manifest.json", json.dumps(self.manifest)), ("state.json", json.dumps({"state": "enabled"})), ("key", KEY)):
            with open(os.path.join(where, name), "w") as f:
                f.write(text)
        for p in (mock.patch.object(plugin_cards, "_host", return_value="127.0.0.1"), mock.patch.object(config, "RUNNING_DATA_DIR", self.d)):
            p.start()
            self.addCleanup(p.stop)
        mediaserver._CONTAINER.clear()


class ContainerContract(ContractSuite, InContainer):
    SECRET = KEY

    def setUp(self):
        super().setUp()
        self.adapter = container.make(self.d, self.manifest)()
        self.saved = []  # a plug-in holds its own address and key: nothing is kept in Settings, Apps

    @contextlib.contextmanager
    def take_down(self):
        self.stand.down = True
        try:
            yield
        finally:
            self.stand.down = False


class Container(InContainer):
    def one(self):
        return mediaserver.all_adapters()["cinema"]()

    def test_it_is_found_from_the_added_plug_in_and_is_chosen_like_any_other(self):
        self.assertEqual(sorted(mediaserver.all_adapters()), ["cinema", "emby", "jellyfin", "plex"])
        self.assertEqual(list(mediaserver.ADAPTERS), ["jellyfin", "emby", "plex"], "the built-in list does not change")
        data = {"extras": {"media_server": "cinema"}, "services": []}
        self.assertEqual(mediaserver.active_id(data), "cinema")
        self.assertEqual(mediaserver.active(data).name, "Cinema")
        st = mediaserver.state(data, ["cinema"])
        self.assertEqual((st["active"], st["configured"], st["capabilities"]), ("cinema", True, ["admin_libraries"]))
        self.assertIn("cinema", [a["id"] for a in st["available"]])
        self.assertEqual(mediaserver.status_for_pages(data)["name"], "Cinema")

    def test_it_is_not_there_while_not_added_or_turned_off(self):
        data = {"extras": {"media_server": "cinema"}, "services": []}
        with open(os.path.join(pa.folder(self.d, "cinema"), "state.json"), "w") as f:
            json.dump({"state": "disabled"}, f)
        self.assertIsNone(mediaserver.active(data).find_service([]))
        os.remove(os.path.join(pa.folder(self.d, "cinema"), "manifest.json"))
        self.assertEqual(sorted(mediaserver.all_adapters()), ["emby", "jellyfin", "plex"])
        self.assertEqual(mediaserver.active_id(data), "")

    def test_a_plug_in_that_fails_the_checks_is_not_a_media_server(self):
        bad = {**self.manifest, "permissions": []}
        with open(os.path.join(pa.folder(self.d, "cinema"), "manifest.json"), "w") as f:
            json.dump(bad, f)
        self.assertNotIn("cinema", mediaserver.all_adapters())

    def test_the_key_goes_in_a_header_to_the_plug_in_only(self):
        self.one().status([])
        self.assertTrue(self.stand.seen)
        for _m, path, key, _b in self.stand.seen:
            self.assertEqual(key, KEY)
            self.assertNotIn(KEY, path)

    def test_a_scan_is_offered_only_when_the_manifest_says_so(self):
        one = self.one()
        self.assertEqual(one.admin_scan([], "l1", "all"), {"asked": True})
        method, path, _k, body = self.stand.seen[-1]
        self.assertEqual((method, path, json.loads(body)), ("POST", "/media-server/scan", {"id": "l1", "how": "all"}))
        self.assertEqual(one.admin_libraries([])[0]["folders"], [])
        plain = container.make(self.d, {**self.manifest, "media_server": {}})()
        with self.assertRaises(services.ServiceError):
            plain.admin_scan([], "l1")
        self.assertFalse([r for r in plain.capability_rows() if r["id"] == "admin_libraries"][0]["can"])

    def test_answers_are_cleaned(self):
        self.stand.mode = "rude"
        one = self.one()
        libs = one.libraries([])
        self.assertEqual(len(libs), 200)
        self.assertEqual((len(libs[0]["name"]), len(libs[0]["type"]), libs[0]["count"]), (80, 20, None))
        self.assertNotIn("token", libs[0])
        self.assertEqual(one.users([])[0], {"id": "", "name": "A" * 60, "admin": False})
        self.assertEqual(len(one.users([])), 1)
        self.assertEqual(one.status([])["playing"], 0)
        self.assertEqual(len(one.sign_in_check([])["name"]), 60)

    def test_a_too_large_or_wrong_answer_is_an_error_in_words(self):
        for mode, said in (("huge", "larger answer"), ("wrong", "shape")):
            self.stand.mode = mode
            with self.assertRaises(services.ServiceError) as e:
                self.one().libraries([])
            self.assertIn(said, str(e.exception))

    def test_a_link_in_recent_is_never_passed_on(self):
        self.assertTrue(all(r["link"] is None for r in self.one().recent([])))

    def test_the_plug_in_must_say_it_provides_a_media_server(self):
        self.assertEqual(plugins.check(self.manifest), [])
        for change, word in (({"provides": "tv-guide"}, "provides must be"), ({"permissions": []}, "together"), ({"media_server": None}, "needs a media_server"),
                             ({"media_server": {"capabilities": ["play"]}}, "capabilities must list only"),
                             ({"media_server": {"limits": {"admin_libraries": "Not yet"}, "capabilities": ["admin_libraries"]}}, "capabilities offers"),
                             ({"media_server": {"keys": [{"what": "x"}]}}, "keys must list"), ({"media_server": {"colour": 1}}, "unknown field"),
                             ({"containers": [{"name": "app", "image": "example.invalid/cinema@sha256:0000000000000000000000000000000000000000000000000000000000000000"}]}, "port it answers on")):
            m = {**self.manifest, **change}
            if m.get("media_server") is None:
                m.pop("media_server")
            self.assertTrue(any(word in p for p in plugins.check(m)), (change, plugins.check(m)))
        no_slot = {k: v for k, v in self.manifest.items() if k != "provides"}
        self.assertTrue(any("together" in p for p in plugins.check(no_slot)))
        self.assertTrue(any("built-in" in p for p in plugins.check({**self.manifest, "containers": []}, builtin=True)))

    def test_the_tester_and_the_schema_know_the_new_fields(self):
        self.assertEqual((plugin_tester.FIELD_SINCE["provides"], plugin_tester.FIELD_SINCE["media_server"]), ("1.27", "1.27"))
        self.assertGreaterEqual(tuple(map(int, plugins.API_VERSION.split("."))), (1, 27, 0))
        schema = json.load(open(os.path.join(os.path.dirname(plugins.__file__), "plugin-manifest.schema.json")))
        self.assertEqual(schema["properties"]["provides"], {"enum": ["media-server"]})
        self.assertIn("media_server", schema["properties"])

    def test_the_switch_wizard_names_it_and_offers_start_fresh_only(self):
        from starboard import mediaserver_switch as sw
        data = {"extras": {}, "services": []}
        got = sw.plan(data, "cinema", "fresh")
        self.assertEqual((got["to_name"], got["check"]["ok"]), ("Cinema", True))
        with self.assertRaises(ValueError):
            sw.plan(data, "cinema", "migrate")


if __name__ == "__main__":
    unittest.main()
