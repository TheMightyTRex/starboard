"""Jellystat version 2 and the move from version 1 (DASH-870): new installs get the maintained image with its own new
database; an install that has version 1 sees no change until it accepts; the move keeps a backup, starts version 2
beside version 1 and stops version 1 only when the person says version 2 works. Never deletes anything."""
import json
import os
import re
import tempfile
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from starboard import app_setup, jellystat_move, stack

BASE = {"config_dir": "/srv/config", "data_dir": "/srv/media"}


def install(tmp, apps):
    stack.write(tmp, stack.build({"apps": apps, **BASE}))
    return tmp


class NewInstalls(unittest.TestCase):
    def test_new_installs_are_offered_version_2_only(self):
        self.assertIn("jellystat2", stack.offered())
        self.assertNotIn("jellystat", stack.offered())
        self.assertIn("jellystat2", stack.install_choice("full")["apps"])
        self.assertNotIn("jellystat", stack.install_choice("full")["apps"])
        self.assertEqual(stack.APPS["jellystat2"]["name"], "Jellystat")

    def test_version_2_is_pinned_and_set_up_with_its_own_names_and_database(self):
        built = stack.build({"apps": ["jellystat2"], **BASE})
        compose, env = built["compose"], built["env"]
        self.assertIn("ghcr.io/jellystat/jellystat-api-core@sha256:", compose)
        self.assertIn("postgres@sha256:", compose)
        self.assertNotIn("cyfershepard", compose)
        for name in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USERNAME", "DB_PASSWORD", "JWT_KEY"):
            self.assertIn(f"      {name}:", compose)
        self.assertNotIn("POSTGRES_IP", compose)
        self.assertIn('- "3000:8080"', compose)
        self.assertIn("/app/backups", compose)
        self.assertIn("shm_size: 1g", compose)
        self.assertIn("container_name: jellystat2-db", compose)
        jwt = re.search(r"(?m)^JELLYSTAT2_JWT_KEY=(\S+)$", env).group(1)
        self.assertGreaterEqual(len(jwt), 32)
        self.assertGreaterEqual(len(re.search(r"(?m)^JELLYSTAT2_DB_PASSWORD=(\S+)$", env).group(1)), 24)


class ExistingInstalls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))
        install(self.tmp, ["jellyfin", "jellystat"])
        with mock.patch.object(stack, "_port_free", return_value=True):
            self.before = open(os.path.join(self.tmp, "stack", "compose.yaml")).read()

    def test_it_sees_no_change_until_it_accepts(self):
        with mock.patch.object(stack, "_port_free", return_value=True):
            plan = stack.plan_change(self.tmp)
            again = stack.build(plan["choice"])["compose"]
        self.assertEqual(plan["add"] + plan["remove"], [])
        self.assertIn("image: cyfershepard/jellystat:latest", again)
        self.assertNotIn("jellystat2", again)
        self.assertIn('- "3000:3000"', again)
        offer = jellystat_move.offer(self.tmp)
        self.assertEqual(offer["state"], "offer")
        self.assertTrue(offer["kept"] and offer["lost"])
        self.assertIn("watch history", " ".join(offer["kept"]))
        self.assertIn("accounts", " ".join(offer["lost"]))

    def test_accepting_starts_version_2_beside_version_1_on_the_next_port(self):
        with mock.patch.object(stack, "_port_free", return_value=True):
            plan = stack.plan_change(self.tmp, add=["jellystat2"])
            compose = stack.build(plan["choice"])["compose"]
        self.assertEqual(plan["add"], ["jellystat2"])
        self.assertIn("image: cyfershepard/jellystat:latest", compose)  # version 1 is untouched
        self.assertIn('- "3000:3000"', compose)
        self.assertIn('- "3001:8080"', compose)
        self.assertIn("container_name: jellystat-db", compose)
        self.assertIn("container_name: jellystat2-db", compose)

    def test_finishing_takes_version_1_out_of_the_stack_and_keeps_version_2(self):
        with mock.patch.object(stack, "_port_free", return_value=True):
            install_both = stack.build(stack.plan_change(self.tmp, add=["jellystat2"])["choice"])
            stack.write(self.tmp, install_both)
            plan = stack.plan_change(self.tmp, drop=["jellystat"])
            compose = stack.build(plan["choice"])["compose"]
        self.assertEqual(plan["remove"], ["jellystat"])
        self.assertNotIn("container_name: jellystat\n", compose)
        self.assertNotIn("cyfershepard", compose)
        self.assertIn("container_name: jellystat2\n", compose)
        self.assertIn('- "3001:8080"', compose)  # its port is kept, so its address does not move


class V1(BaseHTTPRequestHandler):
    state = None

    def log_message(self, *a):
        pass

    def do_GET(self):
        s = self.state
        if self.headers.get("x-api-token") != "v1-key":
            self.send_response(401); self.end_headers(); return
        if self.path == "/backup/beginBackup":
            s["made"] = True
            body = b"Backup completed successfully"
        elif self.path == "/backup/files":
            body = json.dumps([{"name": "backup_old.json", "datecreated": "2026-01-01"}] + (
                [{"name": "backup_new.json", "datecreated": "2026-12-19"}] if s.get("made") else [])).encode()
        elif self.path == "/backup/files/backup_new.json":
            body = b'[{"Name": "Activity"}]'
        else:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)


def serve(handler, state):
    handler.state = state
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


class Moving(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))
        install(self.tmp, ["jellyfin", "jellystat"])

    def test_the_backup_is_made_by_version_1_and_a_copy_is_kept_in_the_holding_folder(self):
        state = {}
        srv, base = serve(V1, state)
        self.addCleanup(srv.shutdown)
        path = jellystat_move.start_backup(self.tmp, base, "v1-key")
        self.assertTrue(state["made"])
        self.assertTrue(path.startswith(os.path.join(self.tmp, "holding", "jellystat-v1")))
        self.assertEqual(open(path, "rb").read(), b'[{"Name": "Activity"}]')
        self.assertEqual(oct(os.stat(path).st_mode & 0o777), "0o600")
        self.assertEqual(jellystat_move.read(self.tmp)["state"], "backing")

    def test_no_backup_means_nothing_changes(self):
        srv, base = serve(V1, {})
        self.addCleanup(srv.shutdown)
        with self.assertRaises(jellystat_move.MoveError):
            jellystat_move.start_backup(self.tmp, base, "wrong-key")
        with self.assertRaisesRegex(jellystat_move.MoveError, "no key"):
            jellystat_move.start_backup(self.tmp, base, "")
        self.assertEqual(jellystat_move.read(self.tmp), {})
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "holding")))

    def test_finish_waits_for_version_2(self):
        with self.assertRaises(jellystat_move.MoveError):
            jellystat_move.finish(self.tmp)
        jellystat_move._save(self.tmp, {"state": "started", "v2_url": "http://x"})
        self.assertEqual(jellystat_move.finish(self.tmp)["state"], "done")
        self.assertEqual(jellystat_move.offer(self.tmp)["state"], "done")


class V2(BaseHTTPRequestHandler):
    """Answers like Jellystat 2.0.3 (AuthController, ApiController, ApiKeysController, TasksController)."""
    state = None

    def log_message(self, *a):
        pass

    def answer(self, code, body=None):
        raw = json.dumps(body).encode() if body is not None else b""
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

    def route(self, method):
        s, path = self.state, self.path.split("?")[0]
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        body = json.loads(raw) if raw[:1] in (b"{", b"[") else None
        if path == "/System/Info":
            return self.answer(200, {"state": "Configured" if s.get("jf") else "Unconfigured", "version": "2.0.3.0"})
        if path == "/auth/CreateUser":
            if s.get("user"):
                return self.answer(401)
            s["user"] = (body["username"], body["password"])
            return self.answer(200, {"token": "t2"})
        if path == "/auth/Login":
            return self.answer(200, {"token": "t2"}) if s.get("user") == (body["username"], body["password"]) else self.answer(401)
        if self.headers.get("Authorization") != "Bearer t2":
            return self.answer(401)
        if path == "/api/UpdateConfig":
            s["jf"] = (body["URL"], body["APIKey"])
            return self.answer(200, {"id": "srv"})
        if path == "/ApiKeys/List":
            return self.answer(200, [{"name": n} for n in s.get("keys", [])])
        if path == "/ApiKeys/Create":
            s.setdefault("keys", []).append(body["name"])
            return self.answer(200, {"key": "js_made", "name": body["name"]})
        if path == "/Tasks/UploadBackup":
            s["upload"] = raw
            return self.answer(200)
        if path == "/Tasks/RestoreTask":
            s["restore"] = self.path
            return self.answer(200)
        return self.answer(404)

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")


class VersionTwoSetUp(unittest.TestCase):
    def test_admin_jellyfin_and_a_key_and_again_changes_nothing(self):
        state = {}
        srv, base = serve(V2, state)
        self.addCleanup(srv.shutdown)
        key, done, _ = app_setup.jellystat2_first_run(base, "pw-for-test-42", "jf-key")
        self.assertEqual(key, "js_made")
        self.assertEqual(state["user"], ("admin", "pw-for-test-42"))
        self.assertEqual(state["jf"], ("http://jellyfin:8096", "jf-key"))
        self.assertEqual(len(done), 2)
        again, lines, _ = app_setup.jellystat2_first_run(base, "pw-for-test-42", "jf-key", have_key="js_made")
        self.assertEqual((again, lines, len(state["keys"])), ("js_made", [], 1))
        with self.assertRaisesRegex(app_setup.AppSetupError, "did not keep"):
            app_setup.jellystat2_first_run(base, "pw-for-test-42", "jf-key")

    def test_set_up_uploads_the_backup_and_starts_its_restore(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, ignore_errors=True))
        install(tmp, ["jellyfin", "jellystat"])
        backup = os.path.join(tmp, "old backup.json")
        with open(backup, "w") as f:
            f.write('[{"Name": "Activity"}]')
        jellystat_move._save(tmp, {"state": "backing", "backup": backup})
        state = {}
        srv, base = serve(V2, state)
        self.addCleanup(srv.shutdown)
        out = jellystat_move.set_up_v2(tmp, base, "pw-for-test-42", "jf-key")
        self.assertEqual(out["state"], "started")
        self.assertIn(b'"Activity"', state["upload"])
        self.assertIn("FileName=old_backup.json", state["restore"])
        self.assertEqual(jellystat_move.read(tmp)["v2_key"], "js_made")
        self.assertEqual(oct(os.stat(os.path.join(tmp, "stack", jellystat_move.STATE_FILE)).st_mode & 0o777), "0o600")
        self.assertTrue(os.path.exists(backup))  # the copy is kept


if __name__ == "__main__":
    unittest.main()
