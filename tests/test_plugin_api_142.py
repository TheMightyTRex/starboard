"""Plug-in API 1.42 (2 January 2027, DASH-1041): a plug-in's setup wizard, and the setup results plug-ins share. The examples in
plugins/examples (setup-owner, setup-user) stand in for Radio and Create your own radio station."""
import http.client
import json
import os
import shutil
import tempfile
import threading
import unittest
from unittest import mock

from starboard import auth, plugin_setup as ps, plugins, plugins_admin as pa
from starboard.server import make_server

EX = os.path.join(os.path.dirname(__file__), "..", "plugins", "examples")


def example(name):
    with open(os.path.join(EX, name, "manifest.json"), encoding="utf-8") as f:
        return json.load(f)


OWNER, USER = example("setup-owner"), example("setup-user")


def add(data, m, settings=None, state="enabled"):
    where = pa.folder(data, m["id"])
    os.makedirs(where, exist_ok=True)
    pa._write(os.path.join(where, "manifest.json"), m)
    pa._write(os.path.join(where, "settings.json"), settings or {})
    pa._write(os.path.join(where, "state.json"), {"state": state, "ports": {"main": 8890}})


class Manifest(unittest.TestCase):
    def test_the_examples_pass_starboards_check(self):
        self.assertEqual(plugins.check(OWNER), [])
        self.assertEqual(plugins.check(USER), [])
        self.assertGreaterEqual(tuple(map(int, plugins.API_VERSION.split("."))), (1, 42, 0))

    def problems(self, **change):
        return plugins.check({**OWNER, **change})

    def test_a_wizard_needs_the_new_api(self):
        self.assertTrue(any("1.42" in p for p in self.problems(starboard_api=">=1.41 <2.0")))

    def test_each_mistake_is_said_in_words(self):
        w = OWNER["setup_wizard"]
        cases = [
            ({**w, "steps": []}, "steps"), ({**w, "colour": 1}, "unknown field colour"), ({**w, "apply": "setup"}, "apply"),
            ({**w, "checks": {"x": {"built_in": "nope"}}}, "built_in"), ({**w, "uses": ["radio.address"]}, "uses"),
            ({**w, "steps": [{**w["steps"][0], "detect": "guess"}]}, "detect"), ({**w, "steps": [{**w["steps"][0], "check": "nope"}]}, "check nope"),
            ({**w, "steps": [{**w["steps"][0], "saves": {"setting": "nothing"}}]}, "saves.setting"),
            ({**w, "steps": [{**w["steps"][0], "id": "a__b"}]}, "id"), ({**w, "steps": [{**w["steps"][0], "kind": "video"}]}, "kind"),
            ({**w, "steps": [{**w["steps"][0], "from": "radio.address"}]}, "from"),
            ({**w, "share": {"address": {"setting": "nothing"}}}, "setting"), ({**w, "share": {"address": {"write": "*"}}}, "write"),
        ]
        for wiz, word in cases:
            self.assertTrue(any(word in p for p in self.problems(setup_wizard=wiz)), word)

    def test_a_secret_is_never_shared_or_saved_as_plain_text(self):
        m = example("setup-user")
        w = m["setup_wizard"]
        w["steps"][1]["kind"] = "text"
        self.assertTrue(any("secret" in p for p in plugins.check(m)))
        m = example("setup-owner")
        m["settings"].append({"key": "token", "label": "Token", "type": "secret", "group": "General"})
        m["setup_wizard"]["share"]["token"] = {"setting": "token"}
        self.assertTrue(any("never a secret" in p for p in plugins.check(m)))

    def test_the_install_panel_says_what_a_plug_in_may_read_and_change(self):
        self.assertEqual(ps.uses_words(USER, {"example-owner": "Example owner"}), ["Can read Example owner's address", "Can change Example owner's lan stations"])
        self.assertEqual(plugins.install_warning(USER)["shares"], ["Can read Example owner's address", "Can change Example owner's lan stations"])


class Running(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data = self.tmp
        os.makedirs(pa.root(self.data))
        add(self.data, OWNER)
        add(self.data, USER)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        p = mock.patch.object(pa, "home_ip", return_value="192.168.1.20")
        p.start()
        self.addCleanup(p.stop)
        r = mock.patch.object(ps, "check_reach", return_value=(True, "It answered"))
        r.start()
        self.addCleanup(r.stop)

    def settings(self, pid):
        return pa._read(os.path.join(pa.folder(self.data, pid), "settings.json"), {})

    def test_a_needed_plug_in_that_was_never_set_up_is_asked_first_and_saved_for_it(self):
        v = ps.view(self.data, "example-user")
        owners = [s["owner"] for s in v["steps"]]
        self.assertEqual(owners[:2], ["example-owner", "example-owner"])  # address (for everyone) and lan (for example-user)
        self.assertEqual(owners[2:], ["example-user", "example-user"])
        self.assertNotIn("example-owner__notes", [s["id"] for s in v["steps"]])  # not essential, so not asked here
        addr = v["steps"][0]
        self.assertEqual((addr["value"], addr["source"]), ("http://192.168.1.20:8890", "detected"))
        got = ps.answer_step(self.data, "example-user", "example-owner__address", addr["value"])
        self.assertTrue(got["ok"])
        self.assertEqual(self.settings("example-owner")["address"], "http://192.168.1.20:8890")  # saved for the owner
        self.assertEqual(ps.read_state(self.data, "example-owner")["state"], "in_progress")
        ps.answer_step(self.data, "example-user", "example-owner__lan", "yes")
        self.assertIs(self.settings("example-owner")["lan_stations"], True)
        nxt = ps.view(self.data, "example-user")["steps"][2]
        self.assertEqual((nxt["value"], nxt["source"]), ("http://192.168.1.20:8890", "shared"))  # the owner's address, not asked twice

    def test_a_failed_check_explains_and_keeps_nothing_unless_told(self):
        with mock.patch.object(ps, "check_reach", return_value=(False, "Nothing answered there")):
            got = ps.answer_step(self.data, "example-owner", "example-owner__address", "http://192.168.1.20:1")
            self.assertEqual((got["ok"], got["saved"], got["said"]), (False, False, "Nothing answered there"))
            self.assertNotIn("address", self.settings("example-owner"))
            kept = ps.answer_step(self.data, "example-owner", "example-owner__address", "http://192.168.1.20:1", anyway=True)
            self.assertTrue(kept["saved"])
        self.assertEqual(self.settings("example-owner")["address"], "http://192.168.1.20:1")

    def test_a_secret_is_saved_to_its_setting_only(self):
        ps.answer_step(self.data, "example-user", "example-user__key", "s3cret-value")
        self.assertEqual(self.settings("example-user")["api_key"], "s3cret-value")
        self.assertNotIn("s3cret-value", json.dumps(pa._read(os.path.join(pa.folder(self.data, "example-user"), "setup.json"), {})))
        self.assertNotIn("s3cret-value", json.dumps(ps.view(self.data, "example-user")))

    def test_answers_are_checked(self):
        with self.assertRaises(ValueError):
            ps.answer_step(self.data, "example-owner", "example-owner__lan", "maybe")
        with self.assertRaises(ValueError):
            ps.answer_step(self.data, "example-owner", "example-owner__address", "")  # required
        with self.assertRaises(LookupError):
            ps.answer_step(self.data, "example-owner", "example-user__key", "x")  # not part of this wizard

    def test_finish_calls_apply_marks_done_and_run_again_keeps_the_answers(self):
        ps.answer_step(self.data, "example-user", "example-owner__address", "http://192.168.1.20:8890")
        ps.answer_step(self.data, "example-user", "example-user__owner", "http://192.168.1.20:8890")
        with mock.patch("starboard.plugin_custom.ask", return_value={"said": "Made the folders", "checks": [{"name": "Folder", "ok": True, "message": "There"}]}) as ask:
            out = ps.finish(self.data, "example-user")
        self.assertEqual(ask.call_args[0][3], {"choices": "/setup/apply"})
        self.assertEqual(ask.call_args[0][4]["answers"], {"owner": "http://192.168.1.20:8890"})
        self.assertEqual([c["ok"] for c in out["checks"]], [True, True])
        self.assertEqual(ps.read_state(self.data, "example-user")["state"], "done")
        ps.reset(self.data, "example-user")
        self.assertEqual(ps.read_state(self.data, "example-user")["state"], "not_started")
        self.assertEqual(ps.view(self.data, "example-user")["steps"][-2]["value"], "http://192.168.1.20:8890")  # Current

    def test_a_required_step_must_be_answered_before_finish(self):
        with self.assertRaises(ValueError):
            ps.finish(self.data, "example-owner")

    def test_skip_is_kept_and_a_done_owner_is_not_asked_again(self):
        ps.skip(self.data, "example-user")
        self.assertEqual(ps.status(self.data, "example-user")["state"], "skipped")
        ps.write_state(self.data, "example-owner", {"state": "done", "answers": {}, "hash": ""})
        self.assertEqual({s["owner"] for s in ps.view(self.data, "example-user")["steps"]}, {"example-user"})

    def test_a_changed_wizard_is_noticed(self):
        ps.answer_step(self.data, "example-owner", "example-owner__address", "http://192.168.1.20:8890")
        st = ps.read_state(self.data, "example-owner")
        ps.write_state(self.data, "example-owner", {**st, "hash": "old"})
        self.assertTrue(ps.view(self.data, "example-owner")["stale"])



class Reach(unittest.TestCase):
    def test_only_http_and_not_a_metadata_or_link_local_address(self):
        import importlib
        real = importlib.reload(ps).check_reach
        for bad in ("ftp://x", "", "http://169.254.169.254/x", "http://metadata.google.internal"):
            self.assertFalse(real(bad)[0], bad)
        self.assertFalse(real("http://127.0.0.1:1")[0])  # nothing there: says so in words
        self.assertIn("Nothing answered", real("http://127.0.0.1:1")[1])


class Sharing(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data = self.tmp
        os.makedirs(pa.root(self.data))
        add(self.data, OWNER, {"address": "http://h:1"})
        add(self.data, USER)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_read_needs_the_owner_to_share_it_and_the_reader_to_use_it(self):
        self.assertEqual(ps.readable(self.data, "example-user"), {"example-owner.address": "http://h:1"})
        other = {**USER, "id": "example-other", "setup_wizard": {**USER["setup_wizard"], "uses": []}}
        add(self.data, other)
        self.assertEqual(ps.readable(self.data, "example-other"), {})
        self.assertIsNone(ps.read_share(self.data, "example-owner", "address", "example-other"))

    def test_write_needs_both_sides_and_is_saved_for_the_owner(self):
        ps.write_share(self.data, "example-owner", "lan_stations", "yes", "example-user")
        self.assertIs(pa._read(os.path.join(pa.folder(self.data, "example-owner"), "settings.json"))["lan_stations"], True)
        other = {**USER, "id": "example-other", "setup_wizard": {**USER["setup_wizard"], "uses": ["example-owner.address:write"]}}
        add(self.data, other)
        with self.assertRaises(PermissionError):  # it asked, but the owner does not list it
            ps.write_share(self.data, "example-owner", "address", "http://h:3", "example-other")
        with self.assertRaises(PermissionError):  # the owner lists it, but it did not ask
            ps.write_share(self.data, "example-owner", "lan_stations", "yes", "example-other")
        with self.assertRaises(LookupError):
            ps.write_share(self.data, "example-owner", "nothing", "x", "example-user")
        with self.assertRaises(ValueError):
            ps.write_share(self.data, "example-owner", "lan_stations", "x" * 600, "example-user")

    def test_a_removed_owner_returns_nothing(self):
        self.assertEqual(ps.read_share(self.data, "example-gone", "address", "example-user"), None)


class Routes(unittest.TestCase):
    """The REST routes through the real server: a person's (session) and a plug-in's own key."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="sbsetup")
        auth.ITERATIONS = 1000
        for k in ("STARBOARD_HISTORY", "STARBOARD_SCHEDULE", "STARBOARD_WATCH", "STARBOARD_JOBS"):
            os.environ[k] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]
        cls.patches = [mock.patch.object(pa, "host_path", side_effect=lambda d, pid: f"/srv/sb/plugins/{pid}"),
                       mock.patch.object(pa, "home_ip", return_value="192.168.1.20"),
                       mock.patch.object(ps, "check_reach", return_value=(True, "It answered"))]
        for p in cls.patches:
            p.start()
        cls.keys = {}
        for m in (OWNER, USER):
            pa.install(cls.tmp, m, "/srv/media")
            pa.set_state(cls.tmp, m["id"], "enabled")
            with open(os.path.join(pa.folder(cls.tmp, m["id"]), "key")) as f:
                cls.keys[m["id"]] = f.read().strip()
        _, _, headers = cls.call("POST", "/api/setup", {"token": cls.app.setup_token, "password": "correct horse battery"})
        cls.cookie = [v.split(";")[0] for k, v in headers if k.lower() == "set-cookie" and v.startswith("starboard_session=")][0]

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        cls.server.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def call(cls, method, path, body=None, cookie=None, key=None):
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=30)
        h = {"Content-Type": "application/json", "X-Starboard": "1"}
        if cookie:
            h["Cookie"] = cookie
        if key:
            h["Authorization"] = f"Bearer {key}"
        conn.request(method, path, json.dumps(body) if body is not None else None, h)
        r = conn.getresponse()
        out = (r.status, json.loads(r.read() or b"{}"), r.getheaders())
        conn.close()
        return out

    def api(self, method, path, body=None):
        return self.call(method, path, body, self.cookie)[:2]

    def test_read_the_wizard_answer_a_step_and_finish(self):
        self.assertEqual(self.api("GET", "/api/plugins/example-user/setup")[0], 200)
        code, v = self.api("GET", "/api/plugins/example-user/setup")
        self.assertEqual((v["type"], v["state"]), ("wizard", "not_started"))
        self.assertEqual(v["groups"][0]["plugin"], "example-owner")
        code, got = self.api("POST", "/api/plugins/example-user/setup/step", {"step": "example-owner__address", "answer": "http://192.168.1.20:8890"})
        self.assertEqual((code, got["ok"]), (200, True))
        self.assertEqual(self.api("POST", "/api/plugins/example-user/setup/step", {"step": "example-owner__lan", "answer": "maybe"})[0], 400)
        self.assertEqual(self.api("POST", "/api/plugins/example-user/setup/step", {"step": "nobody__x", "answer": "a"})[0], 404)
        self.assertEqual(self.api("GET", "/api/plugins/nothing-here/setup")[0], 404)
        code, lst = self.api("GET", "/api/plugins/setup")
        self.assertEqual({w["id"] for w in lst["wizards"]}, {"example-owner", "example-user"})
        self.assertEqual(self.api("POST", "/api/plugins/example-owner/setup/skip", {})[0], 200)
        self.assertEqual(self.api("POST", "/api/plugins/example-owner/setup/reset", {})[0], 200)
        self.assertEqual(self.call("GET", "/api/plugins/example-user/setup")[0], 401)  # signed in only

    def test_a_plug_in_reads_and_writes_only_what_it_may_with_its_own_key(self):
        read = self.call("POST", "/api/v1/plugin/setup/read", {}, key=self.keys["example-user"])
        self.assertEqual(read[0], 200)
        self.assertTrue(read[1]["ok"])
        self.assertNotIn("example-owner.lan_stations", read[1]["shared"])  # write only, and empty
        ok = self.call("POST", "/api/v1/plugin/setup/write", {"owner": "example-owner", "name": "lan_stations", "value": "yes"}, key=self.keys["example-user"])
        self.assertEqual((ok[0], ok[1]["ok"]), (200, True))
        self.assertIs(pa._read(os.path.join(pa.folder(self.tmp, "example-owner"), "settings.json"))["lan_stations"], True)
        no = self.call("POST", "/api/v1/plugin/setup/write", {"owner": "example-owner", "name": "address", "value": "http://x:1"}, key=self.keys["example-user"])
        self.assertEqual(no[0], 403)  # the owner allows it, but this plug-in did not ask to write the address
        self.assertEqual(self.call("POST", "/api/v1/plugin/setup/write", {"owner": "example-owner", "name": "nothing", "value": "x"}, key=self.keys["example-user"])[0], 404)
        self.assertEqual(self.call("POST", "/api/v1/plugin/setup/read", {})[0], 401)
        # the owner itself may always read and write its own
        self.assertEqual(self.call("POST", "/api/v1/plugin/setup/write", {"owner": "example-owner", "name": "address", "value": "http://h:9"}, key=self.keys["example-owner"])[0], 200)

    def test_a_plug_in_without_a_wizard_has_none_to_read(self):
        plain = {k: v for k, v in OWNER.items() if k != "setup_wizard"}
        add(self.tmp, {**plain, "id": "example-plain"})
        self.assertEqual(self.api("GET", "/api/plugins/example-plain/setup")[0], 404)
        self.assertFalse(ps.status(self.tmp, "example-plain")["has"])


class Tweaks(unittest.TestCase):
    """A step may write another plug-in's result; a folder check reads a list; a plug-in that rests is woken for its own address."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(pa.root(self.tmp))
        add(self.tmp, OWNER)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_a_step_can_save_to_another_plug_ins_result_it_may_write(self):
        user = json.loads(json.dumps(USER))
        user["setup_wizard"]["steps"].append({"id": "lan", "title": "Home network", "question": "Accept stations on your home network?", "kind": "choice",
                                               "options": [{"id": "yes", "label": "Yes"}, {"id": "no", "label": "No"}], "saves": {"share": "example-owner.lan_stations"}})
        self.assertEqual(plugins.check(user), [])
        add(self.tmp, user)
        with mock.patch.object(ps, "check_reach", return_value=(True, "")):
            ps.answer_step(self.tmp, "example-user", "example-user__lan", "yes")
        self.assertIs(pa._read(os.path.join(pa.folder(self.tmp, "example-owner"), "settings.json"))["lan_stations"], True)
        user["setup_wizard"]["uses"].remove("example-owner.lan_stations:write")
        self.assertTrue(any("uses with :write" in p for p in plugins.check(user)))
        user["setup_wizard"]["steps"][-1]["saves"] = {"share": "example-owner.address"}
        user["setup_wizard"]["uses"].append("example-owner.address:read")
        self.assertTrue(any("uses with :write" in p for p in plugins.check(user)))

    def test_the_folder_check_reads_a_list_and_a_reach_check_wakes_the_plug_in_it_asks_for(self):
        base = os.path.join(self.tmp, "media", "music")
        os.makedirs(os.path.join(base, "Big Cheese"))
        with mock.patch.object(pa, "_media_dir_from", return_value=os.path.join(self.tmp, "media")):
            self.assertEqual(ps.check_folder(self.tmp, "example-owner", "music", "music:Big Cheese"), (True, "The folder is there"))
            self.assertFalse(ps.check_folder(self.tmp, "example-owner", "music", "music:Nope")[0])
            self.assertFalse(ps.check_folder(self.tmp, "example-owner", "music", "music:../x")[0])
            step = {"id": "m", "check": "folder", "detect": "media_folders:music"}
            good = ps.run_check(self.tmp, "example-owner", {"checks": {}}, step, ["music:Big Cheese", "music:"], {})
            bad = ps.run_check(self.tmp, "example-owner", {"checks": {}}, step, ["music:Big Cheese", "music:Nope"], {})
        self.assertEqual((good["ok"], bad["ok"]), (True, False))
        with mock.patch.object(pa, "home_ip", return_value="192.168.1.20"), mock.patch("starboard.plugin_cards._host") as host, \
                mock.patch.object(ps, "check_reach", side_effect=[(False, "no"), (True, "It answered")]), mock.patch("time.sleep"):
            self.assertEqual(ps._wake_and_retry(self.tmp, "http://192.168.1.20:8890", (False, "no")), (True, "It answered"))
            self.assertTrue(host.called)
        with mock.patch("starboard.plugin_cards._host") as host:
            self.assertEqual(ps._wake_and_retry(self.tmp, "http://elsewhere:1", (False, "no")), (False, "no"))
            self.assertFalse(host.called)  # nothing Starboard was not asked about is woken

    def test_a_multi_step_may_take_its_options_from_a_media_folder(self):
        user = json.loads(json.dumps(USER))
        user["permissions"] = ["network:lan"]
        user["setup_wizard"]["steps"].append({"id": "music", "title": "Music", "question": "Which music?", "kind": "multi", "required": True,
                                               "detect": "media_folders:music", "option_prefix": "music:", "all_label": "All my music", "check": "folder"})
        self.assertEqual(plugins.check(user), [])
        add(self.tmp, user)
        os.makedirs(os.path.join(self.tmp, "media", "music", "Big Cheese"))
        os.makedirs(os.path.join(self.tmp, "media", "music", "Jazz"))
        with mock.patch.object(pa, "_media_dir_from", return_value=os.path.join(self.tmp, "media")):
            step = [s for s in ps.view(self.tmp, "example-user")["steps"] if s["id"] == "example-user__music"][0]
            self.assertEqual([o["id"] for o in step["options"]], ["music:", "music:Big Cheese", "music:Jazz"])
            got = ps.answer_step(self.tmp, "example-user", "example-user__music", ["music:Jazz"])
            self.assertTrue(got["ok"])
            self.assertFalse(ps.answer_step(self.tmp, "example-user", "example-user__music", ["music:Gone"])["ok"])
        self.assertEqual(ps.read_state(self.tmp, "example-user")["answers"]["music"], ["music:Jazz"])


if __name__ == "__main__":
    unittest.main()
