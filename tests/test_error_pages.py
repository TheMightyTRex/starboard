"""Error pages for signed-in people (DASH-715): a real page with the right status code for a browser, the old plain
answer for everything else, and the API keeps its JSON errors."""
import http.client
import json
import os
import re
import tempfile
import threading
import unittest
from unittest import mock

from starboard import auth, error_pages, server
from starboard.server import make_server

HTML = {"Accept": "text/html,application/xhtml+xml"}


class ErrorPagesTest(unittest.TestCase):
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
        resp, _ = cls.get("POST", "/api/setup", {"token": cls.app.setup_token, "password": "correct horse battery"}, signed=False)
        cls.cookie = resp.getheader("Set-Cookie").split(";")[0]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.tmp.cleanup()

    @classmethod
    def get(cls, method, path, body=None, headers=None, signed=True):
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        h = {"Content-Type": "application/json", "X-Starboard": "1"}
        if signed and getattr(cls, "cookie", None):
            h["Cookie"] = cls.cookie
        h.update(headers or {})
        conn.request(method, path, json.dumps(body) if body is not None else None, h)
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        return resp, raw

    def test_a_missing_page_is_a_404_page(self):
        resp, raw = self.get("GET", "/no-such-page.html", headers=HTML)
        text = raw.decode()
        self.assertEqual(resp.status, 404)
        self.assertIn("text/html", resp.getheader("Content-Type"))
        self.assertEqual(resp.getheader("Cache-Control"), "no-store")
        self.assertEqual(text.count("<h1>"), 1)
        self.assertEqual(text.count("<main"), 1)
        for part in ("Error 404", "Page not found", "noindex", "data-history-back", 'href="#main"', 'lang="en-GB"', "Go to the dashboard"):
            self.assertIn(part, text)
        self.assertNotIn("no-such-page", text)  # the address is never repeated back
        self.assertEqual(len(re.findall(r'<(?:link|script)\b', text)), 6)  # only files every page already loads

    def test_an_address_without_html_is_the_same_page(self):
        resp, raw = self.get("GET", "/nothing-here", headers=HTML)
        self.assertEqual(resp.status, 404)
        self.assertIn(b"Page not found", raw)

    def test_other_requests_keep_the_plain_answer(self):
        resp, raw = self.get("GET", "/no-such-page.html")  # no Accept: text/html
        self.assertEqual((resp.status, raw), (404, b"Not found"))
        resp, raw = self.get("GET", "/js/no-such.js", headers=HTML)  # a file a page loads
        self.assertEqual((resp.status, raw), (404, b"Not found"))

    def test_the_api_keeps_json_errors(self):
        resp, raw = self.get("GET", "/api/no-such-route", headers=HTML)
        self.assertEqual(resp.status, 404)
        self.assertIn("application/json", resp.getheader("Content-Type"))
        self.assertIn("error", json.loads(raw))
        resp, raw = self.get("GET", "/api/no-such-route")
        self.assertEqual(resp.status, 404)
        resp, raw = self.get("GET", "/api/v1/no-such-route", headers=HTML)
        self.assertIn("json", resp.getheader("Content-Type"))

    def test_signed_out_visitors_still_get_the_sign_in_page(self):
        resp, _ = self.get("GET", "/no-such-page.html", headers=HTML, signed=False)
        self.assertEqual(resp.status, 303)
        self.assertTrue(resp.getheader("Location").startswith("/login.html"))

    def test_a_page_that_fails_is_a_500_page_without_the_cause(self):
        with mock.patch.object(server.Handler, "static", side_effect=RuntimeError("secret /srv/path detail")):
            resp, raw = self.get("GET", "/dashboard.html", headers=HTML)
            self.assertEqual(resp.status, 500)
            self.assertIn(b"Error 500", raw)
            self.assertNotIn(b"secret", raw)
            self.assertNotIn(b"/srv/path", raw)

    def test_a_page_that_cannot_be_read_is_a_503_page(self):
        with mock.patch.object(server, "static_file", side_effect=OSError("disk detail")):
            resp, raw = self.get("GET", "/dashboard.html", headers=HTML)
            self.assertEqual(resp.status, 503)
            self.assertIn(b"Error 503", raw)
            self.assertNotIn(b"disk detail", raw)
            resp, raw = self.get("GET", "/dashboard.html")
            self.assertEqual((resp.status, raw), (503, b"Not ready"))

    def test_a_refused_connection_is_a_403_page(self):
        self.app.config.data["network_access"] = False
        try:
            with mock.patch.object(server, "is_loopback", return_value=False):
                resp, raw = self.get("GET", "/dashboard.html", headers=HTML)
                self.assertEqual(resp.status, 403)
                self.assertIn(b"Error 403", raw)
                resp, raw = self.get("GET", "/api/status", headers=HTML)
                self.assertEqual(resp.status, 403)
                self.assertNotIn(b"<h1>", raw)
        finally:
            self.app.config.data["network_access"] = True

    def test_every_page_has_plain_words(self):
        for code in error_pages.PAGES:
            status, body = error_pages.render(code)
            text = body.decode()
            self.assertEqual(status, code)
            self.assertNotRegex(text, r"(?i)traceback|exception|\.py\b")
            self.assertNotRegex(text, r"\b(?:see|look)\b|—|\b\w+n't\b")


if __name__ == "__main__":
    unittest.main()
