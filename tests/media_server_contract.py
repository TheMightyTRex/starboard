"""The shared media server contract suite (#296, API 1.27): what every media server must pass, whether it runs inside Starboard
(Jellyfin, Emby, Plex) or is a plug-in with its own container. A test class mixes in ContractSuite and says how to reach its
server (`setup_server`), what a down server looks like (`take_down`) and its secret (`SECRET`, which must never appear in an
answer). The suite checks shapes, words and safety, not any one server's data."""
import json

from starboard import mediaserver, services

REQUIRED_CALLS = mediaserver.REQUIRED
STATUS_KEYS = {"configured", "up", "name", "version", "update_available", "restart_needed", "playing", "why"}
LEGACY_KEYS = {"configured", "name", "version", "update", "restart", "can_restart", "playing", "added", "channels", "guide"}
PLAYING_KEYS = {"user", "title", "kind", "device", "converting", "progress"}
LEGACY_PLAYING_KEYS = {"user", "device", "client", "title", "series", "type", "paused", "progress", "transcoding", "reason"}
RECENT_KEYS = {"title", "kind", "added", "link"}
LEGACY_ADDED_KEYS = {"title", "series", "type", "when", "year"}


class ContractSuite:
    SECRET = ""
    adapter = None  # an instance
    saved = []  # the services list to pass

    def setup_server(self):  # pragma: no cover - supplied by the class
        raise NotImplementedError

    def take_down(self):  # a context manager during which the server does not answer
        raise NotImplementedError

    def test_contract_every_call_exists_and_capabilities_are_known(self):
        for call in REQUIRED_CALLS:
            self.assertTrue(callable(getattr(self.adapter, call)), call)
        self.assertEqual(set(self.adapter.capabilities) - set(mediaserver.CAPABILITIES), set())
        d = self.adapter.describe()
        self.assertEqual((d["id"], d["kind"]), (self.adapter.id, "media-server"))
        self.assertTrue(self.adapter.name)

    def test_contract_every_capability_is_listed_and_every_no_says_why(self):
        rows = self.adapter.describe()["capability_rows"]
        self.assertEqual([r["id"] for r in rows], list(mediaserver.CAPABILITIES))
        for r in rows:
            self.assertEqual(r["can"], r["id"] in self.adapter.capabilities)
            self.assertTrue(r["can"] or len(r["why"]) > 8, r["id"])
            self.assertTrue(r["can"] == (r["why"] == ""), r["id"])
        for job in self.adapter.admin_coverage():
            self.assertIn(job["who"], ("starboard", "server", "no", "later"))
            self.assertTrue(job["job"] and job["says"])

    def test_contract_status_has_one_shape(self):
        got = self.adapter.status(self.saved)
        self.assertEqual(set(got), STATUS_KEYS)
        self.assertIs(got["configured"], True)
        self.assertIs(got["up"], True)
        self.assertIsInstance(got["playing"], int)
        for k in ("name", "version", "why"):
            self.assertIsInstance(got[k], str)

    def test_contract_lists_have_their_shapes(self):
        for row in self.adapter.libraries(self.saved):
            self.assertTrue({"id", "name", "type", "count"} <= set(row))
            self.assertTrue(isinstance(row["name"], str) and row["name"])
        for row in self.adapter.users(self.saved):
            self.assertEqual(set(row), {"id", "name", "admin"})
            self.assertIsInstance(row["admin"], bool)
        for row in self.adapter.playing(self.saved):
            self.assertEqual(set(row), PLAYING_KEYS)
            self.assertTrue(row["progress"] is None or 0 <= row["progress"] <= 100)
        for row in self.adapter.recent(self.saved):
            self.assertEqual(set(row), RECENT_KEYS)
        self.assertEqual(self.adapter.recent(self.saved, 0), [])
        self.assertLessEqual(len(self.adapter.recent(self.saved, 1)), 1)

    def test_contract_refresh_and_sign_in_check(self):
        self.assertEqual(self.adapter.refresh(self.saved), {"asked": True})
        got = self.adapter.sign_in_check(self.saved)
        self.assertIs(got["ok"], True)
        self.assertEqual(set(got), {"ok", "why", "name", "version"})

    def test_contract_the_pages_old_status_shape(self):
        got = self.adapter.legacy_status(self.saved)
        self.assertEqual(set(got), LEGACY_KEYS)
        for p in got["playing"]:
            self.assertEqual(set(p), LEGACY_PLAYING_KEYS)
        for a in got["added"]:
            self.assertEqual(set(a), LEGACY_ADDED_KEYS)

    def test_contract_keys_are_asked_for_in_words(self):
        for k in self.adapter.keys_needed():
            self.assertEqual(set(k), {"what", "where", "kept"})
            self.assertTrue(all(isinstance(v, str) and v for v in k.values()))

    def test_contract_a_server_that_is_down_is_a_down_status_in_words(self):
        with self.take_down():
            got = self.adapter.status(self.saved)
            self.assertEqual((got["configured"], got["up"]), (True, False))
            self.assertTrue(got["why"])
            check = self.adapter.sign_in_check(self.saved)
            self.assertIs(check["ok"], False)
            self.assertTrue(check["why"])
            with self.assertRaises(services.ServiceError):
                self.adapter.libraries(self.saved)

    def test_contract_the_secret_is_in_no_answer(self):
        if not self.SECRET:
            self.skipTest("no secret to hide")
        blob = json.dumps([self.adapter.status(self.saved), self.adapter.libraries(self.saved), self.adapter.users(self.saved),
                           self.adapter.playing(self.saved), self.adapter.recent(self.saved), self.adapter.sign_in_check(self.saved),
                           self.adapter.describe(), self.adapter.keys_needed(), self.adapter.legacy_status(self.saved)])
        self.assertNotIn(self.SECRET, blob)
