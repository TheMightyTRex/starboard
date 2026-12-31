"""Plug-in API 1.41 (31 December 2026, DASH-997): a plug-in that needs another plug-in. A needs_plugins entry may carry a version
range ("example-player >=0.2.0"). Installing shows what is installed first and installs it; an update keeps every requirement true;
a plug-in that another needs cannot be removed. The first real user is Create your own radio station, which needs Radio; the
examples in plugins/examples (needs-player, needs-station) stand in for them."""
import copy
import http.client
import json
import os
import shutil
import tempfile
import threading
import unittest
from unittest import mock

from starboard import auth, plugin_requires as pr, plugins, plugins_admin as pa
from starboard.server import make_server

HERE = os.path.dirname(__file__)
EX = os.path.join(HERE, "..", "plugins", "examples")


def example(name):
    with open(os.path.join(EX, name, "manifest.json"), encoding="utf-8") as f:
        return json.load(f)


PLAYER, STATION = example("needs-player"), example("needs-station")
LISTED = {"example-player": {"id": "example-player", "name": "Example player", "version": "0.3.0", "manifest": "https://x.invalid/p.json",
                             "sha256": "", "published": True}}


class Words(unittest.TestCase):
    def test_the_examples_pass_starboards_check(self):
        self.assertEqual(plugins.check(PLAYER), [])
        self.assertEqual(plugins.check(STATION), [])
        self.assertGreaterEqual(tuple(map(int, plugins.API_VERSION.split("."))), (1, 41, 0))

    def test_entries_are_an_id_with_an_optional_range(self):
        self.assertEqual(pr.split("radio >=0.3.0 <1.0.0"), ("radio", ">=0.3.0 <1.0.0"))
        self.assertEqual(pr.split("radio"), ("radio", ""))
        for good in ("radio", "radio >=0.3.0", "radio >=0.3 <1.0.0", "radio 0.3.0"):
            self.assertEqual(pr.check_entry(good), "", good)
        for bad in ("Radio", "radio >=x", "radio ~0.3", "", 5, "radio >="):
            self.assertTrue(pr.check_entry(bad), bad)
        self.assertTrue(any("needs_plugins" in p for p in plugins.check({**STATION, "needs_plugins": ["example-player >=nope"]})))
        self.assertTrue(any("itself" in p for p in plugins.check({**STATION, "needs_plugins": ["example-station >=0.1.0"]})))
        self.assertEqual(plugins.check({**STATION, "needs_plugins": ["example-player"]}), [])  # the 1.21 form still works

    def test_a_version_fits_its_range(self):
        self.assertTrue(pr.fits("0.3.0", ""))
        self.assertTrue(pr.fits("0.3.0", ">=0.2.0"))
        self.assertFalse(pr.fits("0.1.9", ">=0.2.0"))
        self.assertFalse(pr.fits("1.0.0", ">=0.2.0 <1.0.0"))
        self.assertFalse(pr.fits("", ">=0.2.0"))
        self.assertEqual(pr.words_for_range(">=0.2.0"), "version 0.2.0 or newer")


class Plan(unittest.TestCase):
    def test_a_missing_one_in_the_catalogue_is_installed_first_and_said_in_words(self):
        p = pr.plan(STATION, {}, LISTED)
        self.assertEqual(p["problems"], [])
        self.assertEqual([i["id"] for i in p["install"]], ["example-player"])
        self.assertEqual(pr.sentence(p), "This plug-in needs Example player. It will be installed too, first.")

    def test_one_that_is_added_and_fits_needs_nothing(self):
        p = pr.plan(STATION, {"example-player": {"name": "Example player", "version": "0.2.0"}}, {})
        self.assertEqual((p["install"], p["problems"]), ([], []))
        self.assertEqual(p["have"][0]["id"], "example-player")
        self.assertEqual(pr.sentence(p), "")

    def test_one_that_is_added_but_too_old_says_to_update_it_first(self):
        p = pr.plan(STATION, {"example-player": {"name": "Example player", "version": "0.1.0"}}, LISTED)
        self.assertEqual(p["install"], [])
        self.assertEqual(p["problems"], ["Example station needs Example player version 0.2.0 or newer, and Example player 0.1.0 is added. "
                                         "Update Example player first"])

    def test_one_missing_from_every_catalogue_is_said_in_words(self):
        p = pr.plan(STATION, {}, {})
        self.assertEqual(p["install"], [])
        self.assertIn("needs example-player, which is not added and is not in any catalogue you have", p["problems"][0])

    def test_a_catalogue_version_that_is_too_old_is_said_in_words(self):
        old = {"example-player": {**LISTED["example-player"], "version": "0.1.0"}}
        p = pr.plan(STATION, {}, old)
        self.assertEqual(p["install"], [])
        self.assertIn("the newest Example player in the catalogue is 0.1.0", p["problems"][0])

    def test_a_circle_is_refused_in_words(self):
        loop = {**PLAYER, "needs_plugins": ["example-station"]}
        p = pr.plan(STATION, {}, {**LISTED, "example-station": {"id": "example-station", "name": "Example station", "version": "0.1.0", "manifest": "https://x.invalid/s.json"}},
                    fetch=lambda pid: loop)
        self.assertEqual(p["install"], [])
        self.assertIn("need each other in a circle", p["problems"][0])

    def test_a_chain_installs_the_deepest_first(self):
        mid = {**PLAYER, "id": "example-mid", "name": "Example mid", "version": "0.2.0", "needs_plugins": ["example-player"]}
        top = {**STATION, "needs_plugins": ["example-mid"]}
        listed = {"example-mid": {"id": "example-mid", "name": "Example mid", "version": "0.2.0", "manifest": "https://x.invalid/m.json"}, **LISTED}
        p = pr.plan(top, {}, listed, fetch=lambda pid: mid if pid == "example-mid" else PLAYER)
        self.assertEqual([i["id"] for i in p["install"]], ["example-player", "example-mid"])
        self.assertIn("They will be installed too", pr.sentence(p))

    def test_a_fetched_version_that_is_too_old_is_refused(self):
        p = pr.plan(STATION, {}, LISTED, fetch=lambda pid: {**PLAYER, "version": "0.1.0"})
        self.assertIn("the newest Example player in the catalogue is 0.1.0", p["problems"][0])


class Rules(unittest.TestCase):
    def setUp(self):
        self.added = [{"id": "example-player", "name": "Example player", "version": "0.3.0"},
                      {"id": "example-station", "name": "Example station", "version": "0.1.0"}]
        self.manifests = {"example-player": PLAYER, "example-station": STATION}
        self.read = lambda pid: self.manifests.get(pid, {})
        self.have = {p["id"]: p for p in self.added}

    def test_removal_names_who_needs_it(self):
        b = pr.removal_blockers("", "example-player", self.read, self.added)
        self.assertEqual([x["id"] for x in b], ["example-station"])
        self.assertEqual(pr.removal_words("Example player", b), "Example station needs Example player, so Example player cannot be removed. Remove Example station first.")
        self.assertEqual(pr.removal_blockers("", "example-station", self.read, self.added), [])
        two = [{"name": "A"}, {"name": "B"}]
        self.assertEqual(pr.removal_words("Radio", two), "A and B need Radio, so Radio cannot be removed. Remove them first.")

    def test_an_update_that_leaves_the_range_is_refused(self):
        self.assertEqual(pr.update_problems({**PLAYER, "version": "0.4.0"}, self.have, self.read, self.added), [])
        self.assertEqual(pr.update_problems({**PLAYER, "version": "0.1.0"}, self.have, self.read, self.added),
                         ["Example station needs Example player version 0.2.0 or newer, so Example player cannot go to 0.1.0"])

    def test_an_update_that_needs_something_new_is_refused_until_it_is_there(self):
        new = {**STATION, "version": "0.2.0", "needs_plugins": ["example-player >=0.9.0"]}
        self.assertIn("Update Example player first", pr.update_problems(new, self.have, self.read, self.added)[0])
        new = {**STATION, "version": "0.2.0", "needs_plugins": ["example-player", "example-other"]}
        self.assertIn("needs example-other, which is not added", pr.update_problems(new, self.have, self.read, self.added)[0])


class Routes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="sbreq")
        auth.ITERATIONS = 1000
        for k in ("STARBOARD_HISTORY", "STARBOARD_SCHEDULE", "STARBOARD_WATCH", "STARBOARD_JOBS"):
            os.environ[k] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]
        cls.patches = [mock.patch.object(pa, "host_path", side_effect=lambda d, pid: f"/srv/sb/plugins/{pid}"),
                       mock.patch.object(pa, "_compose_run", return_value=(True, "")),
                       mock.patch.object(pa, "fetch_logo", return_value=(None, "")),
                       mock.patch.object(pa, "catalogue", side_effect=lambda cfg=None, **k: ([], [dict(LISTED["example-player"])])),
                       mock.patch.object(pa, "fetch_manifest", side_effect=lambda address, opener=None, sha256="": copy.deepcopy(PLAYER))]
        for p in cls.patches:
            p.start()
        _, _, headers = cls.call("POST", "/api/setup", {"token": cls.app.setup_token, "password": "correct horse battery"})
        cls.cookie = [v.split(";")[0] for k, v in headers if k.lower() == "set-cookie" and v.startswith("starboard_session=")][0]

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        cls.server.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def call(cls, method, path, body=None, cookie=None):
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=30)
        h = {"Content-Type": "application/json", "X-Starboard": "1"}
        if cookie:
            h["Cookie"] = cookie
        conn.request(method, path, json.dumps(body) if body is not None else None, h)
        r = conn.getresponse()
        out = (r.status, json.loads(r.read() or b"{}"), r.getheaders())
        conn.close()
        return out

    def api(self, method, path, body=None):
        return self.call(method, path, body, self.cookie)[:2]

    def ids(self):
        return [p["id"] for p in pa.basics(self.tmp)]

    def clean(self):
        shutil.rmtree(os.path.join(self.tmp, "plugins", ".removed"), ignore_errors=True)  # a name has the second in it: two in one second would clash
        for pid in ("example-station", "example-player"):
            if pid in self.ids():
                pa.uninstall(self.tmp, pid)
                shutil.rmtree(os.path.join(self.tmp, "plugins", ".removed"), ignore_errors=True)

    def setUp(self):
        self.clean()

    def test_the_preview_says_what_will_be_installed_too(self):
        status, out = self.api("POST", "/api/plugins/preview", {"manifest": json.dumps(STATION)})
        self.assertEqual(status, 200)
        self.assertEqual([i["id"] for i in out["requires"]["install"]], ["example-player"])
        self.assertEqual(out["requires"]["sentence"], "This plug-in needs Example player. It will be installed too, first.")

    def test_installing_installs_the_required_one_first_and_records_it(self):
        status, out = self.api("POST", "/api/plugins/add", {"manifest": json.dumps(STATION), "password": "correct horse battery"})
        self.assertEqual(status, 200, out)
        self.assertEqual(sorted(self.ids()), ["example-player", "example-station"])
        st = lambda pid: pa._read(os.path.join(pa.folder(self.tmp, pid), "state.json"))["installed_at"]
        self.assertLessEqual(st("example-player"), st("example-station"))
        mine = next(p for p in out["plugins"] if p["id"] == "example-station")
        self.assertEqual(mine["needs_plugins"][0]["id"], "example-player")
        self.assertTrue(mine["needs_plugins"][0]["ok"])

    def test_a_missing_required_plug_in_stops_the_install_and_installs_nothing(self):
        with mock.patch.object(pa, "catalogue", return_value=([], [])):
            status, out = self.api("POST", "/api/plugins/add", {"manifest": json.dumps(STATION), "password": "correct horse battery"})
        self.assertEqual(status, 400)
        self.assertIn("not added and is not in any catalogue", out["error"])
        self.assertEqual(self.ids(), [])

    def test_a_catalogue_version_that_is_too_old_stops_the_install(self):
        with mock.patch.object(pa, "fetch_manifest", side_effect=lambda *a, **k: {**copy.deepcopy(PLAYER), "version": "0.1.0"}):
            status, out = self.api("POST", "/api/plugins/add", {"manifest": json.dumps(STATION), "password": "correct horse battery"})
        self.assertEqual(status, 400)
        self.assertIn("version 0.2.0 or newer", out["error"])
        self.assertEqual(self.ids(), [])

    def test_removing_what_another_needs_is_refused_naming_it(self):
        self.api("POST", "/api/plugins/add", {"manifest": json.dumps(STATION), "password": "correct horse battery"})
        status, out = self.api("POST", "/api/plugins/example-player/remove", {"password": "correct horse battery"})
        self.assertEqual(status, 409)
        self.assertEqual(out["error"], "Example station needs Example player, so Example player cannot be removed. Remove Example station first.")
        self.assertIn("example-player", self.ids())
        pa.set_state(self.tmp, "example-station", "disabled")  # off or not, it still needs it
        self.assertEqual(self.api("POST", "/api/plugins/example-player/remove", {"password": "correct horse battery"})[0], 409)
        self.assertEqual(self.api("POST", "/api/plugins/example-station/remove", {"password": "correct horse battery"})[0], 200)
        shutil.rmtree(os.path.join(self.tmp, "plugins", ".removed"), ignore_errors=True)
        self.assertEqual(self.api("POST", "/api/plugins/example-player/remove", {"password": "correct horse battery"})[0], 200)

    def test_an_update_that_breaks_a_requirement_is_refused(self):
        self.api("POST", "/api/plugins/add", {"manifest": json.dumps(STATION), "password": "correct horse battery"})
        with mock.patch.object(pa, "fetch_manifest", side_effect=lambda *a, **k: {**copy.deepcopy(PLAYER), "version": "0.1.0"}):
            status, out = self.api("POST", "/api/plugins/example-player/update", {"address": "https://x.invalid/p.json", "password": "correct horse battery"})
        self.assertEqual(status, 409, out)
        self.assertEqual(out["error"], "Example station needs Example player version 0.2.0 or newer, so Example player cannot go to 0.1.0")
        self.assertEqual(pa._read(os.path.join(pa.folder(self.tmp, "example-player"), "manifest.json"))["version"], "0.3.0")
        with mock.patch.object(pa, "fetch_manifest", side_effect=lambda *a, **k: {**copy.deepcopy(PLAYER), "version": "0.1.0"}):
            status, out = self.api("POST", "/api/plugins/example-player/update", {"address": "https://x.invalid/p.json", "preview": True})
        self.assertEqual(out["requires"]["problems"], ["Example station needs Example player version 0.2.0 or newer, so Example player cannot go to 0.1.0"])


if __name__ == "__main__":
    unittest.main()
