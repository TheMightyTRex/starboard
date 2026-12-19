"""S-SECRETS: keys, passwords, cookies and secret headers never reach a log line, a debug export or an error answer."""

import io
import json
import unittest
from unittest import mock

from starboard import logs


class RemoveSecretsTest(unittest.TestCase):
    def tearDown(self):
        logs.keys_from(None)

    def test_secret_headers_lose_their_whole_value(self):
        cases = {
            "Cookie: SID=abc123; other=def456": ("abc123", "def456"),
            "Set-Cookie: session=qwerty99; Path=/": ("qwerty99",),
            'X-Emby-Authorization: MediaBrowser Client="Starboard", Token="jf-key-1"': ("jf-key-1",),
            "X-Emby-Token: jf-key-2": ("jf-key-2",),
            "X-MediaBrowser-Token: jf-key-3": ("jf-key-3",),
            "X-Api-Key: arr-key-1": ("arr-key-1",),
            "Proxy-Authorization: Basic dXNlcjpwYXNz": ("dXNlcjpwYXNz",),
            "Authorization: Digest username=sam": ("username=sam",),
        }
        for text, secrets in cases.items():
            out = logs.remove_secrets(text)
            for s in secrets:
                self.assertNotIn(s, out, text)
            self.assertIn("[removed]", out)

    def test_pairs_and_addresses_with_a_password(self):
        cases = {
            "GET http://admin:hunter22@qbit:8080/api/v2/auth/login failed": "hunter22",
            '{"passphrase": "open sesame"}': "open",
            "credentials=letmein1": "letmein1",
            'token="short1"': "short1",
            "session_id=s3ss10n": "s3ss10n",
            "sid=abcabc": "abcabc",
        }
        for text, secret in cases.items():
            self.assertNotIn(secret, logs.remove_secrets(text), text)

    def test_addresses_and_ordinary_words_stay(self):
        text = "Cannot reach http://192.168.1.5:8096: the sidebar said Author: Sam, Session ended"
        self.assertEqual(logs.remove_secrets("Cannot reach http://192.168.1.5:8096"), "Cannot reach http://192.168.1.5:8096")
        out = logs.remove_secrets(text)
        self.assertIn("192.168.1.5", out)
        self.assertIn("sidebar", out)

    def test_a_saved_app_key_is_removed_wherever_it_turns_up(self):
        logs.keys_from(lambda: ["0123456789abcdef", "nzbuser:nzbpass9", "", None, "abc"])
        out = logs.remove_secrets("Sonarr said: key 0123456789abcdef refused; NZBGet nzbpass9 wrong; abc fine")
        self.assertNotIn("0123456789abcdef", out)
        self.assertNotIn("nzbpass9", out)
        self.assertIn("abc fine", out)  # too short to remove safely

    def test_a_settings_source_that_fails_never_loses_the_line(self):
        logs.keys_from(lambda: 1 / 0)
        self.assertEqual(logs.remove_secrets("plain words"), "plain words")

    def test_redact_removes_secrets_first(self):
        logs.keys_from(lambda: ["key-key-key-1"])
        self.assertNotIn("key-key-key-1", logs.redact("Cookie: a=key-key-key-1"))
        self.assertNotIn("key-key-key-1", logs.redact("said key-key-key-1"))


class ErrorAnswerTest(unittest.TestCase):
    def test_an_error_answer_keeps_no_header_or_key(self):
        from starboard.server import Handler
        h = Handler.__new__(Handler)
        sent = {}
        h.json = lambda status, payload, extra=None: sent.update(status=status, payload=payload)
        h.error(502, "Jellyfin said 401 for X-Emby-Token: abcdef12 at http://jf:8096", reason="x")
        self.assertEqual(sent["status"], 502)
        self.assertNotIn("abcdef12", json.dumps(sent["payload"]))
        self.assertIn("http://jf:8096", sent["payload"]["error"])
        self.assertEqual(sent["payload"]["reason"], "x")


class ReportTest(unittest.TestCase):
    def test_the_problem_report_has_no_saved_key(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            log = logs.Log(d, lambda: {"keep_days": 30, "max_mb": 50, "detail": "off", "detail_until": 0}, lambda: [])
            logs.keys_from(lambda: ["9f8e7d6c5b4a"])
            self.addCleanup(logs.keys_from, None)
            log.write("error", "apps", "Radarr said 9f8e7d6c5b4a is wrong")
            app = mock.Mock(version="1.0", config=mock.Mock(data={"services": [{"type": "radarr", "api_key": "9f8e7d6c5b4a"}]}))
            with mock.patch("sys.stdout", io.StringIO()):
                text = logs.report(app, log)
        self.assertNotIn("9f8e7d6c5b4a", text)


if __name__ == "__main__":
    unittest.main()
