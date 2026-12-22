"""Start and stop the VPN from Starboard (DASH-861): Gluetun's PUT /v1/vpn/status with its key, stopping gated by a
confirmation and the password, every change read back from Gluetun, said in words and audited without a key."""
import json
import os
import unittest
import urllib.parse
from unittest import mock

from starboard import services
from tests import test_media_server_admin as msa

KEY = "made-up-gluetun-key-0123456789"
GLUETUN = {"id": "gluetun", "type": "gluetun", "name": "Gluetun (VPN)", "url": "http://gluetun.example:8000", "api_key": KEY, "enabled": True}


class GluetunStandIn:
    def __init__(self, heals=False):
        self.status, self.heals, self.puts = "running", heals, []

    def __call__(self, service, req, timeout):
        assert req.get_header("X-api-key") == KEY
        path = urllib.parse.urlsplit(req.full_url).path
        if req.get_method() == "PUT" and path == "/v1/vpn/status":
            want = json.loads(req.data)["status"]
            self.puts.append(want)
            self.status = "running" if self.heals else want
            return {"outcome": want}
        if path == "/v1/vpn/status":
            return {"status": self.status}
        if path == "/v1/publicip/ip":
            return {"public_ip": "203.0.113.24", "country": "Netherlands"}
        if path == "/v1/portforward":
            return {"port": 0}
        raise services.ServiceError("not in the stand-in")


class Routes(unittest.TestCase):
    setUpClass, tearDownClass, call = (msa.Routes.__dict__[k] for k in ("setUpClass", "tearDownClass", "call"))

    def setUp(self):
        self.app.config.data["services"] = [GLUETUN]
        services.forget()
        self.g = GluetunStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.g)
        p.start()
        self.addCleanup(p.stop)

    def audit(self):
        try:
            with open(os.path.join(self.app.data_dir, "logs", "audit.jsonl")) as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def test_the_state_is_read_in_words(self):
        r, got = self.call("GET", "/api/downloads/vpn/run")
        self.assertEqual((r.status, got["status"], got["words"]), (200, "running", "The VPN is running"))

    def test_stopping_asks_first_then_needs_the_password(self):
        r, got = self.call("POST", "/api/downloads/vpn/run", {"run": False})
        self.assertEqual(r.status, 400)
        r, got = self.call("POST", "/api/downloads/vpn/run", {"run": False, "confirmed": True})
        self.assertEqual(r.status, 401)
        self.assertEqual(self.g.puts, [])
        r, got = self.call("POST", "/api/downloads/vpn/run", {"run": False, "confirmed": True, "password": "correct horse battery"})
        self.assertEqual((r.status, got["status"]), (200, "stopped"), got)
        self.assertTrue(got["said"].startswith("The VPN is stopped"), got["said"])
        self.assertIn("Before: running. Now: stopped", got["said"])
        self.assertIn('"vpn_stop"', self.audit())
        self.assertNotIn(KEY, self.audit())

    def test_starting_needs_nothing_and_is_read_back(self):
        self.g.status = "stopped"
        r, got = self.call("POST", "/api/downloads/vpn/run", {"run": True})
        self.assertEqual((r.status, got["status"], self.g.puts), (200, "running", ["running"]), got)

    def test_a_vpn_gluetun_starts_again_by_itself_is_said(self):
        self.g.heals = True
        r, got = self.call("POST", "/api/downloads/vpn/run", {"run": False, "confirmed": True, "password": "correct horse battery"})
        self.assertTrue(got["said"].startswith("Gluetun started the VPN again by itself"), got["said"])

    def test_without_gluetun_it_says_so(self):
        self.app.config.data["services"] = []
        r, got = self.call("GET", "/api/downloads/vpn/run")
        self.assertEqual(r.status, 404)
        self.assertIn("no VPN", got["error"])

    def test_a_person_must_be_signed_in(self):
        self.assertIn(self.call("POST", "/api/downloads/vpn/run", {"run": True}, cookie=False)[0].status, (401, 403))


if __name__ == "__main__":
    unittest.main()
