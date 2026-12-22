"""Plug-in API 1.32 (DASH-858): settings-schema and task-progress, with the adversarial tests of the control plan
(platform.md 4a and 4b). A plug-in's schema and reports are input: every one is checked, cut, cleaned and masked."""
import http.client
import json
import os
import shutil
import tempfile
import threading
import unittest
from unittest import mock

from starboard import auth, plugin_capabilities, plugin_forms, plugin_tasks, plugins, plugins_admin as pa, settings_pages, settings_schema
from starboard.server import PasswordProblem, make_server
from tests.test_plugins import ON_DEMAND

SETTINGS = [
    {"key": "server", "label": "Server address", "type": "address", "help": "connect-a-server", "test": "check"},
    {"key": "token", "label": "Access token", "type": "secret", "gate": "none"},
    {"key": "sizes", "label": "Sizes", "type": "choices", "choices": ["small", "large"], "advanced": True},
    {"key": "quiet", "label": "Quiet hours", "type": "window", "group": "When"},
    {"key": "words", "label": "Words", "type": "text", "max_length": 20, "pattern": "[a-z]+", "group": "When"},
    {"key": "extra", "label": "Extra", "type": "text", "group": "When", "show_if": {"key": "words", "value": "more"}},
    {"key": "nightly", "label": "Nightly", "type": "schedule"},
]
MANIFEST = {**ON_DEMAND, "starboard_api": ">=1.32 <2.0", "settings": SETTINGS,
            "actions": [{"id": "check", "label": "Check the server", "path": "/check"},
                        {"id": "rebuild", "label": "Rebuild", "path": "/rebuild", "task": True, "time_limit_minutes": 5}],
            "capabilities": {"uses": ["settings-schema", "task-progress"]}}


class Handler:
    """What settings_pages needs from the request handler: the password check."""

    def check_password(self, body):
        if body.get("password") != "right":
            raise PasswordProblem(401, "Enter your Starboard password")


def problems(**change):
    return plugins.check({**MANIFEST, **change})


class ManifestCheck(unittest.TestCase):
    def test_the_manifest_with_the_new_properties_and_kinds_passes(self):
        self.assertEqual(plugins.check(MANIFEST), [])
        self.assertTrue(plugin_forms.uses_schema(MANIFEST))
        self.assertFalse(plugin_forms.uses_schema(ON_DEMAND))
        self.assertEqual(plugin_capabilities.CAPABILITIES["settings-schema"][1], "1.32")
        self.assertEqual(plugin_capabilities.CAPABILITIES["task-progress"][1], "1.32")
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")), (1, 32, 0))

    def test_a_label_holding_html_and_script_is_refused(self):
        bad = [{**SETTINGS[0], "label": "<script>alert(1)</script>"}]
        self.assertTrue(any("label" in p for p in problems(settings=bad)))

    def test_help_on_http_with_credentials_or_at_home_is_refused(self):
        for help_value in ("http://example.org/help", "https://me:pw@example.org/help", "https://nas.local/help",
                           "https://192.168.1.4/help", "https://example.org:8443/help", "javascript:alert(1)"):
            with self.subTest(help_value):
                self.assertTrue(any("help" in p for p in problems(settings=[{**SETTINGS[2], "help": help_value}])))
        self.assertEqual(problems(settings=[{**SETTINGS[2], "help": "https://docs.example.org/sizes"}]), [])

    def test_a_secret_marked_gate_none_is_still_gated(self):
        schema = plugin_forms.check(plugin_forms.manifest_schema(MANIFEST))
        gates = {f["key"]: f["gate"] for _, f in settings_schema.fields(schema)}
        self.assertEqual((gates["token"], gates["server"], gates["sizes"]), ("password", "password", "none"))
        self.assertTrue(any("app-admin" in p for p in problems(settings=[{**SETTINGS[1], "gate": "app-admin"}])))

    def test_a_slow_pattern_and_a_test_naming_no_action_are_refused(self):
        self.assertTrue(any("pattern" in p for p in problems(settings=[{**SETTINGS[4], "pattern": "(a+)+$"}])))
        self.assertTrue(any("pattern" in p for p in problems(settings=[{**SETTINGS[4], "pattern": "x" * 200}])))
        self.assertTrue(any("test must name" in p for p in problems(settings=[{**SETTINGS[0], "test": "nothing"}])))

    def test_a_schema_over_the_limits_is_refused_at_install(self):
        many = [{"key": f"k{i}", "label": f"Setting {i}", "type": "text", "advanced": True} for i in range(201)]
        self.assertTrue(any("200" in p for p in problems(settings=many)))
        groups = [{"key": f"k{i}", "label": f"Setting {i}", "type": "switch", "group": f"Group {i}", "advanced": True} for i in range(21)]
        self.assertTrue(any("20" in p for p in problems(settings=groups)))

    def test_task_actions_need_an_id_and_a_sane_time_limit(self):
        self.assertTrue(problems(actions=[{"label": "Go", "path": "/go", "task": True}]))
        self.assertTrue(problems(actions=[{"id": "go", "label": "Go", "path": "/go", "task": "yes"}]))
        self.assertTrue(problems(actions=[{"id": "go", "label": "Go", "path": "/go", "task": True, "time_limit_minutes": 500}]))
        self.assertTrue(problems(actions=[{"id": "go", "label": "Go", "path": "/go", "time_limit_minutes": 5}]))

    def test_schedule_and_switch_stay_on_the_older_route(self):
        schema = plugin_forms.manifest_schema(MANIFEST)
        keys = [f["key"] for _, f in plugin_forms._walk(schema)]
        self.assertNotIn("nightly", keys)
        self.assertEqual([g["title"] for g in schema["groups"]], ["Settings", "When"])


class Installed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sb132")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.where = os.path.join(self.tmp, "plugins", "on-demand")
        os.makedirs(self.where)
        self.manifest = json.loads(json.dumps(MANIFEST))
        self.manifest["settings"].append({"key": "channels", "label": "Channels", "type": "custom", "choices": "/channels"})
        self.write("manifest.json", self.manifest)
        self.write("state.json", {"state": "enabled"})
        self.write("settings.json", {"token": "old-token-value"})

    def write(self, name, data):
        with open(os.path.join(self.where, name), "w") as f:
            json.dump(data, f)

    def saved(self):
        with open(os.path.join(self.where, "settings.json")) as f:
            return json.load(f)

    def act(self, page, action, body):
        return plugin_forms.act(Handler(), plugin_forms.adapter(self.tmp, "on-demand", page), page, action, body)


class TaskInJobs(Installed):
    """System, Jobs lists a plug-in's tasks with their last result (DASH-859, a leftover of DASH-858)."""

    def test_a_task_shows_its_last_result_and_no_run_now(self):
        from starboard import plugin_life
        plugin_tasks.reset()
        self.addCleanup(plugin_tasks.reset)
        row = next(j for j in plugin_life.jobs(self.tmp) if j.get("task"))
        self.assertEqual((row["key"], row["status"], row["summary"]), ("on-demand/task/rebuild", None, None))
        tid = plugin_tasks.reserve(self.tmp, "on-demand", "rebuild", "Rebuild")
        plugin_tasks.accept(tid)
        plugin_tasks.report("on-demand", tid, {"finished": True, "ok": False, "said": "Two channels had no guide"})
        row = next(j for j in plugin_life.jobs(self.tmp) if j.get("task"))
        self.assertEqual((row["status"], row["summary"]), ("failed", "Two channels had no guide"))
        self.assertIsInstance(row["finished"], int)
        self.assertEqual(len([j for j in plugin_life.jobs(self.tmp) if j.get("task")]), 1)  # check is not a task


class SettingsPage(Installed):
    def test_open_never_contains_a_secret_value(self):
        out = self.act("settings", "open", {})
        self.assertEqual(out["values"]["token"], {"set": True})
        self.assertNotIn("old-token-value", json.dumps(out))

    def test_a_secret_needs_the_password_and_a_plain_choice_does_not(self):
        out = self.act("settings", "save", {"values": {"sizes": ["large"]}})
        self.assertEqual(out["values"]["sizes"], ["large"])
        with self.assertRaises(PasswordProblem):
            self.act("settings", "save", {"values": {"token": {"value": "new"}}})
        self.assertEqual(self.saved()["token"], "old-token-value")
        self.act("settings", "save", {"values": {"token": {"value": "new"}}, "password": "right"})
        self.assertEqual(self.saved()["token"], "new")

    def test_bad_saves_are_refused_with_the_fields_own_error(self):
        for values in ({"unknown": 1}, {"sizes": "large"}, {"sizes": ["huge"]}, {"words": "x" * 50},
                       {"words": "ABC"}, {"quiet": {"from": "25:00", "to": "06:00"}}, {"nightly": {"every": "day"}},
                       {"channels": "x"}):
            with self.subTest(values):
                with self.assertRaises(settings_schema.Invalid) as e:
                    self.act("settings", "save", {"values": values})
                self.assertEqual(e.exception.errors[0]["key"], next(iter(values)))

    def test_a_hidden_show_if_field_with_a_bad_value_is_refused(self):
        with self.assertRaises(settings_schema.Invalid):
            self.act("settings", "save", {"values": {"words": "less", "extra": "x" * 400}})

    def test_an_address_at_a_cloud_metadata_service_is_refused(self):
        with self.assertRaises(ValueError):
            self.act("settings", "save", {"values": {"server": "http://169.254.169.254/latest"}, "password": "right"})

    def test_the_older_route_cannot_save_what_is_on_the_form(self):
        with self.assertRaises(ValueError):
            pa.old_route_only(self.tmp, "on-demand", {"token": "x"})
        pa.old_route_only(self.tmp, "on-demand", {"nightly": {"every": "day", "time": "03:00"}})

    def test_test_runs_the_named_action_with_the_values(self):
        with mock.patch("starboard.plugin_cards.test", return_value={"ok": True, "message": "Reached it"}) as t:
            out = self.act("settings", "test", {"values": {"server": "http://media.example.org"}})
        self.assertEqual(out, {"ok": True, "message": "Reached it"})
        self.assertEqual(t.call_args[0][2], "check")


FORM = {"type": "form", "title": "Connection", "schema": {
    "schema": 1, "id": "plugin.connection", "title": "Connection", "groups": [{"id": "main", "title": "Main", "fields": [
        {"key": "name", "kind": "text", "label": "Name", "max_length": 30},
        {"key": "port", "kind": "number", "label": "Port", "min": 1, "max": 65535},
        {"key": "password", "kind": "secret", "label": "Password", "gate": "none"}]}]},
    "values": {"name": "Home", "port": 8080, "password": "leaked-by-the-plugin"}}


class FormPages(Installed):
    def setUp(self):
        super().setUp()
        self.form = json.loads(json.dumps(FORM))
        self.sent = []

        def ask(data_dir, pid, m, s, body=None, opener=None):
            if body is not None:
                self.sent.append(body)
                return {"said": "Saved the connection"}
            return json.loads(json.dumps(self.form))
        p = mock.patch("starboard.plugin_custom.ask", side_effect=ask)
        p.start()
        self.addCleanup(p.stop)

    def test_open_gives_a_fingerprint_and_never_the_plugins_secret(self):
        out = self.act("channels", "open", {})
        self.assertEqual(len(out["fingerprint"]), 64)
        self.assertEqual(out["values"]["password"], {"set": False})
        self.assertNotIn("leaked-by-the-plugin", json.dumps(out))

    def test_a_save_goes_to_the_plugin_only_after_it_is_checked(self):
        fp = self.act("channels", "open", {})["fingerprint"]
        with self.assertRaises(settings_schema.Invalid):
            self.act("channels", "save", {"values": {"port": 70000}, "fingerprint": fp})
        with self.assertRaises(settings_schema.Invalid):
            self.act("channels", "save", {"values": {"admin": True}, "fingerprint": fp})
        self.assertEqual(self.sent, [])
        self.act("channels", "save", {"values": {"port": 9090}, "fingerprint": fp})
        self.assertEqual(self.sent, [{"action": "save", "values": {"port": 9090}}])

    def test_a_secret_on_a_form_is_kept_by_starboard_and_needs_the_password(self):
        fp = self.act("channels", "open", {})["fingerprint"]
        with self.assertRaises(PasswordProblem):
            self.act("channels", "save", {"values": {"password": {"value": "s3cret"}}, "fingerprint": fp})
        self.act("channels", "save", {"values": {"password": {"value": "s3cret"}}, "fingerprint": fp, "password": "right"})
        self.assertEqual(self.saved()["channels"], {"password": "s3cret"})
        self.assertEqual(self.sent, [])  # never sent to the plug-in's page
        self.assertEqual(self.act("channels", "open", {})["values"]["password"], {"set": True})

    def test_a_schema_changed_between_draw_and_save_is_refused(self):
        fp = self.act("channels", "open", {})["fingerprint"]
        self.form["schema"]["groups"][0]["fields"][1]["max"] = 70000
        with self.assertRaises(settings_pages.Refused) as e:
            self.act("channels", "save", {"values": {"port": 69999}, "fingerprint": fp})
        self.assertEqual(e.exception.status, 409)
        with self.assertRaises(settings_pages.Refused):
            self.act("channels", "save", {"values": {"port": 2}})
        self.assertEqual(self.sent, [])

    def test_a_form_over_the_limits_or_with_bad_help_is_refused(self):
        self.form["schema"]["help"] = "http://nas.lan/help"
        with self.assertRaises(ValueError):
            self.act("channels", "open", {})
        self.form = json.loads(json.dumps(FORM))
        self.form["schema"]["groups"][0]["fields"] += [{"key": f"f{i}", "kind": "switch", "label": f"F {i}"} for i in range(200)]
        with self.assertRaises(ValueError):
            self.act("channels", "open", {})


class Tasks(unittest.TestCase):
    def setUp(self):
        plugin_tasks.reset()
        self.addCleanup(plugin_tasks.reset)
        self.tmp = tempfile.mkdtemp(prefix="sbtask")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.now = 1000.0

    def start(self, pid="on-demand", limit=10):
        tid = plugin_tasks.reserve(self.tmp, pid, "rebuild", "Rebuild", limit, now=self.now)
        plugin_tasks.accept(tid)
        return tid

    def report(self, tid, body, pid="on-demand"):
        self.now += 1.5
        return plugin_tasks.report(pid, tid, body, now=self.now)

    def test_a_report_for_another_plugin_an_unknown_id_or_after_the_end_is_refused(self):
        tid = self.start()
        with self.assertRaises(LookupError):
            self.report(tid, {"done": 1}, pid="someone-else")
        with self.assertRaises(LookupError):
            self.report("0" * 32, {"done": 1})
        self.report(tid, {"finished": True, "ok": True, "said": "Rebuilt"})
        with self.assertRaises(plugin_tasks.Finished):
            self.report(tid, {"done": 2})
        with open(os.path.join(self.tmp, "logs", "audit.jsonl")) as f:
            lines = [json.loads(x) for x in f]
        self.assertEqual([x.get("step") for x in lines if "plugin_task" in json.dumps(x)], ["started", "ended"])

    def test_a_flood_of_reports_is_limited(self):
        tid = self.start()
        plugin_tasks.report("on-demand", tid, {"done": 1}, now=self.now + 2)
        with self.assertRaises(plugin_tasks.TooSoon) as e:
            plugin_tasks.report("on-demand", tid, {"done": 2}, now=self.now + 2.2)
        self.assertGreaterEqual(e.exception.wait, 1)

    def test_at_most_two_running_tasks_for_each_plugin(self):
        self.start()
        self.start()
        with self.assertRaises(plugin_tasks.Busy):
            self.start()
        self.start(pid="another")

    def test_log_lines_are_cut_cleaned_and_masked(self):
        tid = self.start()
        key = "sb_" + "A1b2C3d4" * 6
        self.report(tid, {"log": ["<b>bold</b> <script>x()</script>done", "\x1b[31mred\x1b[0m", "x" * 1000, f"key {key}"],
                          "steps": [{"id": "one", "label": "<i>Fetch</i>", "state": "running", "detail": "y" * 400}]})
        out = plugin_tasks.view("on-demand", tid, now=self.now)
        self.assertEqual(out["log"][0], "bold x()done")
        self.assertEqual(out["log"][1], "red")
        self.assertLessEqual(len(out["log"][2]), plugin_tasks.LOG_LINE)
        self.assertNotIn(key, json.dumps(out))
        self.assertEqual(out["steps"][0]["label"], "Fetch")
        self.assertLessEqual(len(out["steps"][0]["detail"]), plugin_tasks.DETAIL)
        self.report(tid, {"log": [f"line {i}" for i in range(100)]})
        for _ in range(5):
            self.report(tid, {"log": [f"more {i}" for i in range(100)]})
        self.assertEqual(len(plugin_tasks.view("on-demand", tid, now=self.now)["log"]), plugin_tasks.KEEP_LOG)

    def test_bad_counts_and_unknown_states_are_refused(self):
        tid = self.start()
        for body in ({"done": 5, "total": 3}, {"done": -1}, {"total": True}, {"steps": [{"id": "a", "label": "A", "state": "exploded"}]},
                     {"finished": "yes"}, {"log": "one line"}, {"html": "<b>"}, {"steps": [{"id": "a b", "label": "A", "state": "done"}]}):
            with self.subTest(body):
                with self.assertRaises(ValueError):
                    self.report(tid, body)

    def test_a_plugin_that_never_reports_is_stopped_after_its_time_limit(self):
        tid = self.start(limit=5)
        self.assertEqual(plugin_tasks.view("on-demand", tid, now=self.now + 299)["state"], "running")
        out = plugin_tasks.view("on-demand", tid, now=self.now + 301)
        self.assertEqual((out["state"], out["said"]), ("stopped", "Stopped: it did not report for 5 minutes"))
        self.assertEqual(plugin_tasks.running("on-demand", now=self.now + 301), 0)

    def test_a_finished_task_stays_ten_minutes_then_only_its_result(self):
        tid = self.start()
        self.report(tid, {"finished": True, "ok": False, "said": "Two files failed"})
        plugin_tasks.view("on-demand", tid, now=self.now + 500)
        with self.assertRaises(LookupError):
            plugin_tasks.view("on-demand", tid, now=self.now + 700)
        self.assertEqual(plugin_tasks.last("on-demand")["rebuild"]["said"], "Two files failed")


class TaskRoute(unittest.TestCase):
    """The report route takes the plug-in's own key, with no new permission, and only its own task ids."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="sbtaskroute")
        auth.ITERATIONS = 1000
        for k in ("STARBOARD_HISTORY", "STARBOARD_SCHEDULE", "STARBOARD_WATCH", "STARBOARD_JOBS"):
            os.environ[k] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]
        cls.host_path = mock.patch.object(pa, "host_path", side_effect=lambda d, pid: f"/srv/sb/plugins/{pid}")
        cls.host_path.start()
        cls.keys = {}
        lan = {**MANIFEST, "permissions": [*MANIFEST["permissions"], "network:lan"],  # a key that works on the TCP port
               "containers": [{**MANIFEST["containers"][0], "network": "lan"}], "resources": {"main": {"memory": 40}}}
        for m in (lan, {**lan, "id": "other-one", "name": "Other one"}):
            pa.install(cls.tmp, m, "/srv/media")
            pa.set_state(cls.tmp, m["id"], "enabled")
            with open(os.path.join(pa.folder(cls.tmp, m["id"]), "key")) as f:
                cls.keys[m["id"]] = f.read().strip()

    @classmethod
    def tearDownClass(cls):
        cls.host_path.stop()
        cls.server.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        plugin_tasks.reset()
        self.addCleanup(plugin_tasks.reset)

    def post(self, tid, body, pid="on-demand"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        conn.request("POST", f"/api/v1/plugin/tasks/{tid}", body=json.dumps(body).encode(),
                     headers={"Authorization": f"Bearer {self.keys[pid]}", "Content-Type": "application/json"})
        r = conn.getresponse()
        out = json.loads(r.read() or b"null")
        conn.close()
        return r, out

    def test_own_task_only_then_rate_limited_then_finished(self):
        tid = plugin_tasks.reserve(self.tmp, "on-demand", "rebuild", "Rebuild")
        plugin_tasks.accept(tid)
        self.assertEqual(self.post(tid, {"done": 1}, pid="other-one")[0].status, 404)
        r, out = self.post(tid, {"done": 1, "total": 4, "now": "Reading the list"})
        self.assertEqual((r.status, out["ok"]), (200, True))
        r, _ = self.post(tid, {"done": 2})
        self.assertEqual((r.status, r.getheader("Retry-After")), (429, "1"))
        self.assertEqual(self.post("f" * 32, {"done": 1})[0].status, 404)
        self.assertEqual(self.post(tid, {"done": 9, "total": 4})[0].status in (400, 429), True)

    def test_an_action_marked_task_hands_out_the_id_and_keeps_it_when_the_plugin_takes_it(self):
        from starboard import plugin_cards
        seen = {}

        class Opener:
            def open(self, req, timeout=None):
                seen["body"] = json.loads(req.data)
                seen["header"] = req.get_header("X-starboard-task")
                answer = json.dumps({"task": seen["body"]["task"], "said": "Rebuilding"}).encode()

                class R:
                    def __enter__(self):
                        return self

                    def __exit__(self, *a):
                        return False

                    def read(self, n=None):
                        return answer
                return R()
        out = plugin_cards.action(self.tmp, "on-demand", "rebuild", opener=Opener())
        self.assertEqual((out["task"], seen["header"]), (seen["body"]["task"], seen["body"]["task"]))
        self.assertEqual(plugin_tasks.view("on-demand", out["task"])["state"], "running")
