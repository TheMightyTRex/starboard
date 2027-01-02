"""Search lookups (DASH-1033): music and radio give up sooner, and a rate limit is said in plain words."""
import unittest
from unittest import mock

from starboard import library, services

REELIX = {"id": "reelix", "name": "Reelix", "type": "link", "url": "http://reelix:7700/api/v1", "api_key": "k"}


class LookupWaits(unittest.TestCase):
    def setUp(self):
        services._cache.clear()

    def test_music_and_radio_wait_six_seconds_the_rest_fifteen(self):
        seen = {}

        def fake(service, path, params=None, method="GET", body=None, timeout=None):
            seen[path] = timeout
            return []
        with mock.patch.object(services, "_api", fake):
            library.lookup(REELIX, "wait test")
        self.assertEqual((seen["/artists/lookup"], seen["/radio/search"], seen["/movies/lookup"], seen["/books/lookup"]), (6, 6, 15, 15))

    def test_a_rate_limit_is_said_in_plain_words_and_not_kept(self):
        def fake(service, path, params=None, method="GET", body=None, timeout=None):
            raise services.ServiceError("metadata provider: rate limited by provider")
        with mock.patch.object(services, "_api", fake):
            out = library.lookup(REELIX, "rate test", "music")
        self.assertEqual(out["errors"], [{"kind": "music", "message": "The music search is busy. Try again in a minute."}])
        calls = []
        with mock.patch.object(services, "_api", lambda *a, **k: calls.append(1) or []):
            library.lookup(REELIX, "rate test", "music")
        self.assertEqual(calls, [1])  # the failure was not cached


if __name__ == "__main__":
    unittest.main()
