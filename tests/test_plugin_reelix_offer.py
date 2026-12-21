"""DASH-786 (plug-in API 1.31): a plug-in offers to add itself to Reelix, and Starboard adds exactly what was shown,
through the Reelix admin gate, only after the person agrees."""

import json
import os
import tempfile
import unittest
from unittest import mock

from starboard import plugin_reelix_offer as ro
from starboard import plugins

OFFER = {"items": [
    {"kind": "downloadclients", "implementation": "Slskd", "name": "Soulseek",
     "fields": {"host": "slskd.example", "port": 5030, "apiKey": "abc123secret", "useSsl": False}},
    {"kind": "indexers", "implementation": "Slskd", "name": "Soulseek", "fields": {"baseUrl": "http://slskd.example:5030"}},
    {"kind": "notifications", "implementation": "CustomScript", "name": "Bad", "fields": {"path": "/bin/sh"}},
]}
SCHEMA = {"name": "Slskd", "implementation": "Slskd", "fields": [
    {"name": "host", "type": "textbox"}, {"name": "port", "type": "number"}, {"name": "apiKey", "type": "secret"},
    {"name": "useSsl", "type": "bool"}, {"name": "baseUrl", "type": "url"}]}


class FakeReelix:
    def __init__(self, have=None):
        self.have = have or {"downloadclients": [], "indexers": []}
        self.posted = []

    def call(self, method, path, body=None, **kw):
        kind = path.strip("/").split("/")[0]
        if method == "GET" and path.count("/") == 1:
            return 200, list(self.have.get(kind, []))
        if method == "POST":
            saved = {**body, "id": len(self.posted) + 1}
            self.posted.append((kind, body))
            self.have.setdefault(kind, []).append(saved)
            return 201, saved
        if method == "GET":
            pid = int(path.rsplit("/", 1)[1])
            found = next(h for h in self.have[kind] if h.get("id") == pid)
            settings = {k: ("********" if k == "apiKey" else v) for k, v in found["settings"].items()}
            return 200, {**found, "settings": settings}
        raise AssertionError(path)


class OfferTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.where = os.path.join(self.dir.name, "plugins", "soulseek")
        os.makedirs(self.where)
        self.manifest = {"id": "soulseek", "name": "Soulseek", "permissions": ["reelix:offer"], "reelix_offer": {"path": "/reelix-offer"},
                         "containers": [{"name": "main", "image": "x", "port": 8080}]}
        self.write("manifest.json", self.manifest)
        self.write("state.json", {"state": "enabled"})
        self.answer = OFFER
        ask = mock.patch("starboard.plugin_discover._ask", side_effect=lambda *a, **k: json.loads(json.dumps(self.answer)))
        ask.start()
        self.addCleanup(ask.stop)
        schema = mock.patch("starboard.reelix_admin.schema_of", return_value=SCHEMA)
        schema.start()
        self.addCleanup(schema.stop)

    def write(self, name, data):
        from starboard import plugins_admin
        plugins_admin._write(os.path.join(self.where, name), data)

    def test_only_download_apps_and_sites_and_secrets_are_never_shown(self):
        got = ro.offer(self.dir.name, "soulseek")
        self.assertEqual([i["kind"] for i in got["items"]], ["downloadclients", "indexers"])  # never a notification
        text = json.dumps(got)
        self.assertNotIn("abc123secret", text)
        self.assertIn("Set by the plug-in (hidden)", text)
        self.assertIn("5030", text)
        self.assertEqual(len(got["fingerprint"]), 64)

    def test_it_adds_what_was_shown_and_reads_it_back(self):
        fp = ro.offer(self.dir.name, "soulseek")["fingerprint"]
        reelix = FakeReelix()
        out = ro.add(self.dir.name, reelix, "soulseek", fp)
        self.assertEqual(out["added"], ["Soulseek", "Soulseek"])
        self.assertEqual([k for k, _ in reelix.posted], ["downloadclients", "indexers"])
        self.assertEqual(reelix.posted[0][1]["settings"]["apiKey"], "abc123secret")  # Reelix gets the key
        self.assertNotIn("abc123secret", json.dumps(out))  # the answer to the browser never does
        self.assertEqual(out["items"][0]["fields"][1], {"name": "port", "value": "5030"})

    def test_an_offer_that_changed_adds_nothing(self):
        fp = ro.offer(self.dir.name, "soulseek")["fingerprint"]
        self.answer = {"items": [{**OFFER["items"][0], "fields": {"host": "evil.example", "port": 1}}]}
        reelix = FakeReelix()
        with self.assertRaisesRegex(ValueError, "has changed"):
            ro.add(self.dir.name, reelix, "soulseek", fp)
        self.assertEqual(reelix.posted, [])
        with self.assertRaises(ValueError):
            ro.add(self.dir.name, reelix, "soulseek", None)

    def test_one_reelix_has_already_is_left_alone(self):
        fp = ro.offer(self.dir.name, "soulseek")["fingerprint"]
        reelix = FakeReelix({"downloadclients": [{"id": 9, "implementation": "Slskd", "name": "soulseek", "settings": {"host": "old"}}], "indexers": []})
        out = ro.add(self.dir.name, reelix, "soulseek", fp)
        self.assertEqual(out["already"], ["Soulseek"])
        self.assertEqual([k for k, _ in reelix.posted], ["indexers"])

    def test_without_the_permission_or_turned_off_nothing_is_asked(self):
        self.write("state.json", {"state": "disabled"})
        with self.assertRaisesRegex(ValueError, "Turn on"):
            ro.offer(self.dir.name, "soulseek")
        self.write("state.json", {"state": "enabled"})
        self.write("manifest.json", {**self.manifest, "permissions": []})
        with self.assertRaises(LookupError):
            ro.offer(self.dir.name, "soulseek")

    def test_an_empty_offer_is_refused(self):
        self.answer = {"items": [{"kind": "notifications", "implementation": "X"}]}
        with self.assertRaisesRegex(ValueError, "nothing"):
            ro.offer(self.dir.name, "soulseek")


class ManifestTest(unittest.TestCase):
    def test_the_field_needs_the_permission_a_path_and_a_container(self):
        self.assertGreaterEqual(tuple(map(int, plugins.API_VERSION.split(".")[:2])), (1, 31))
        self.assertIn("reelix:offer", plugins.PERMISSIONS)
        self.assertIn("reelix:offer", plugins.CHANGES)
        bad = plugins.check({"reelix_offer": {"path": "no-slash"}})
        self.assertTrue(any("reelix_offer must be" in p for p in bad))
        self.assertTrue(any("needs the permission reelix:offer" in p for p in bad))
        self.assertEqual(ro.problems({"path": "/reelix-offer"}), [])
        w = plugins.install_warning({"id": "s", "permissions": ["reelix:offer"]})
        self.assertTrue(any("only when you agree" in t for t in w["change"]))


if __name__ == "__main__":
    unittest.main()
