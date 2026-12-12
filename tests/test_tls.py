"""One SSL context shared by every https opener, made on first use (DASH-748)."""
import ssl
import unittest
import urllib.request
from unittest import mock

from starboard import library, outside, services, tls


def https_handlers(opener):
    return [h for h in opener.handlers if isinstance(h, urllib.request.HTTPSHandler)]


class Shared(unittest.TestCase):
    def test_openers_share_one_context(self):
        a, b = tls.opener(), tls.opener(urllib.request.HTTPCookieProcessor())
        (ha,), (hb,) = https_handlers(a), https_handlers(b)
        self.assertIs(ha._context, hb._context)
        self.assertIs(ha._context, tls.context())

    def test_context_is_urllibs_default(self):
        ctx = tls.context()
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)

    def test_no_context_is_made_when_an_opener_is_built(self):
        with mock.patch.object(tls, "_context", None), \
             mock.patch("http.client._create_https_context", side_effect=AssertionError("made too soon")):
            tls.opener()
            outside.guarded_opener()

    def test_made_once_on_first_use(self):
        made = []

        def make(version):
            made.append(version)
            return object()
        with mock.patch.object(tls, "_context", None), mock.patch("http.client._create_https_context", make):
            first = tls.context()
            self.assertIs(tls.context(), first)
        self.assertEqual(len(made), 1)

    def test_own_https_handler_is_kept(self):
        o = outside.guarded_opener()
        handlers = https_handlers(o)
        self.assertEqual(len(handlers), 1)
        self.assertIsInstance(handlers[0], outside._GuardedHTTPS)
        self.assertIs(handlers[0]._context, tls.context())

    def test_start_up_openers_use_it(self):
        for o in (urllib.request._opener, library._image_opener):
            self.assertTrue(any(isinstance(h, tls.Handler) for h in o.handlers))
        self.assertIsNotNone(services)


if __name__ == "__main__":
    unittest.main()
