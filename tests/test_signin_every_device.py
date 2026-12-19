"""Sign-in for every device (S-EXPOSE, owner, 19 December 2026): a new install opens on the home network, and every
device needs the password, the server itself too. Nothing is trusted for being on the home network or on the server.
An existing install keeps the choice it has. The few addresses open before sign-in are listed here, so a new one
cannot be added without this test changing too."""
import http.client
import json
import os
import re
import tempfile
import threading
import unittest
from unittest import mock

from starboard import auth, config, server
from starboard.server import make_server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")

# The API routes answered before the sign-in check, each with its own guard (help: choose-who-can-open-starboard.md).
OPEN_API = {"/api/session", "/api/feedback", "/api/jellyfin/detect", "/api/setup", "/api/login", "/api/login/code",
            "/api/oidc/start", "/api/oidc/callback", "/api/logout"}


class NewAndExistingInstalls(unittest.TestCase):
    def test_a_new_install_opens_on_the_home_network(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("STARBOARD_NETWORK", None)
            self.assertTrue(config.Config(tmp).data["network_access"])

    def test_the_installer_this_computer_only_answer_is_kept(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"STARBOARD_NETWORK": "0"}):
            self.assertFalse(config.Config(tmp).data["network_access"])

    def test_an_existing_install_keeps_its_choice(self):
        for saved in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                first = config.Config(tmp)
                first.data["network_access"] = saved
                first.save()
                with mock.patch.dict(os.environ, {"STARBOARD_NETWORK": "1" if not saved else "0"}):
                    self.assertEqual(config.Config(tmp).data["network_access"], saved)


class EveryDeviceSignsIn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        auth.ITERATIONS = 1000
        for k in ("HISTORY", "SCHEDULE", "WATCH", "JOBS"):
            os.environ[f"STARBOARD_{k}"] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp.name)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        conn.request("POST", "/api/setup", json.dumps({"token": cls.app.setup_token, "password": "correct horse battery"}),
                     {"Content-Type": "application/json", "X-Starboard": "1"})
        conn.getresponse().read()
        conn.close()
        cls.app.config.data["network_access"] = True

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.tmp.cleanup()

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request("GET", path, headers={"X-Starboard": "1"})
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp

    def pages(self):
        return sorted(f for f in os.listdir(WEB) if f.endswith(".html") and "/" + f not in server.PUBLIC_PAGES)

    def check_signed_out(self, who):
        for page in self.pages():
            resp = self.get("/" + page)
            self.assertIn(resp.status, (301, 303), f"{who}: /{page} opened without signing in")
            if resp.status == 303:
                self.assertTrue(resp.getheader("Location").startswith("/login.html"), f"{who}: /{page}")
        for path in ("/api/status", "/api/config", "/api/network", "/api/plugins", "/api/services"):
            self.assertEqual(self.get(path).status, 401, f"{who}: {path} answered without signing in")

    def test_the_server_itself_needs_the_password(self):
        self.check_signed_out("the server")

    def test_a_device_on_the_home_network_needs_the_password(self):
        with mock.patch.object(server, "is_loopback", return_value=False):
            self.check_signed_out("a home network device")

    def test_only_the_known_routes_answer_before_sign_in(self):
        with open(os.path.join(ROOT, "starboard", "server.py"), encoding="utf-8") as f:
            source = f.read()
        start = source.index("# Open routes")
        end = source.index("if not self.signed_in():\n                return self.error(401", start)
        found = set(re.findall(r'path == "(/api/[^"]+)"', source[start:end]))
        self.assertEqual(found, OPEN_API)
        self.assertEqual(server.PUBLIC_PAGES, {"/login.html", "/setup.html"})

    def test_the_sign_in_check_never_reads_the_address(self):
        with open(os.path.join(ROOT, "starboard", "server.py"), encoding="utf-8") as f:
            source = f.read()
        body = source[source.index("    def signed_in(self):"):source.index("    def session_label(self):")]
        self.assertNotRegex(body, r"client_address|is_loopback|X-Forwarded")


if __name__ == "__main__":
    unittest.main()
