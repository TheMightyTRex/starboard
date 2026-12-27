"""Signed webhooks (DASH-768, 18 December 2026): the signature a receiver can check, and the headers send() adds."""
import hashlib
import hmac
import json
import unittest
from unittest import mock

from starboard import watch


class WebhookSignature(unittest.TestCase):
    def test_signature_matches_a_receiver_recomputing_it(self):
        body = json.dumps({"title": "Disk", "message": "Nearly full"}).encode()
        header = watch.webhook_signature("s3cret", body, 1700000000)
        self.assertEqual(header.split(",")[0], "t=1700000000")
        expected = hmac.new(b"s3cret", b"1700000000." + body, hashlib.sha256).hexdigest()
        self.assertEqual(header, f"t=1700000000,v1={expected}")

    def test_a_changed_body_or_timestamp_gives_another_signature(self):
        a = watch.webhook_signature("k", b"{}", 100)
        self.assertNotEqual(a, watch.webhook_signature("k", b"{ }", 100))
        self.assertNotEqual(a, watch.webhook_signature("k", b"{}", 101))

    def test_replay_window_is_five_minutes(self):
        self.assertEqual(watch.WEBHOOK_REPLAY_SECONDS, 300)

    def test_send_signs_a_webhook_with_a_token_and_not_without(self):
        seen = []

        class Resp:
            def read(self, n=0):
                return b""

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_open(req, timeout=0):
            seen.append(req)
            return Resp()

        with mock.patch.object(watch.urllib.request, "urlopen", fake_open):
            watch.send({"kind": "webhook", "url": "https://example.test/hook", "token": "tok"}, "T", "M")
            watch.send({"kind": "webhook", "url": "https://example.test/hook"}, "T", "M")
        signed, plain = seen
        headers = {k.lower(): v for k, v in signed.headers.items()}
        self.assertTrue(headers["x-starboard-signature"].startswith("t=" + headers["x-starboard-timestamp"] + ",v1="))
        self.assertNotIn("x-starboard-signature", {k.lower() for k in plain.headers})


if __name__ == "__main__":
    unittest.main()
