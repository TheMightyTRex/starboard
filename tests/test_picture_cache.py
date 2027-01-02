"""The picture cache (12 November 2026): counted, swept after four weeks unused, cleared on request."""
import os
import tempfile
import time
import unittest

from starboard import picture_cache as pc


class Cache(unittest.TestCase):
    def test_stats_sweep_clear(self):
        with tempfile.TemporaryDirectory() as d:
            lib = os.path.join(d, "posters", "library")
            os.makedirs(lib)
            for name, age_days in (("posters/a.jpg", 1), ("posters/library/b.img", 40), ("posters/library/c.img", 3)):
                p = os.path.join(d, name)
                open(p, "wb").write(b"x" * 10)
                t = time.time() - age_days * 86400
                os.utime(p, (t, t))
            open(os.path.join(d, "keep.json"), "w").write("{}")  # outside the cache: never touched
            self.assertEqual(pc.stats(d)["pictures"], 3)
            self.assertEqual(pc.sweep(d), 1)
            self.assertEqual(pc.clear(d), 2)
            self.assertEqual(pc.stats(d)["pictures"], 0)
            self.assertTrue(os.path.isdir(lib))
            self.assertTrue(os.path.exists(os.path.join(d, "keep.json")))

    def test_size_limit_removes_oldest_first(self):
        pc.configure({"cache_pictures": True, "picture_cache_mb": 50})
        try:
            with tempfile.TemporaryDirectory() as d:
                os.makedirs(os.path.join(d, "posters"))
                for i in range(5):  # five 12 MB pictures, oldest first: 60 MB is over the 50 MB limit
                    p = os.path.join(d, "posters", f"{i}.jpg")
                    with open(p, "wb") as f:
                        f.truncate(12 * 1048576)
                    os.utime(p, (1000 + i, 1000 + i))
                    pc.stored(d, 12 * 1048576)
                names = sorted(os.listdir(os.path.join(d, "posters")))
                self.assertNotIn("0.jpg", names)
                self.assertIn("4.jpg", names)
                self.assertLessEqual(pc.stats(d)["bytes"], 50 * 1048576)
        finally:
            pc.configure({})

    def test_options_and_headers(self):
        pc.configure({"cache_pictures": False, "picture_cache_mb": 7})
        try:
            self.assertFalse(pc.enabled())
            self.assertEqual(pc.stats("/nonexistent")["limit_mb"], 250)  # a size not in the list falls back to the default
            self.assertIn("max-age=300", pc.cache_control())
        finally:
            pc.configure({})
        self.assertTrue(pc.enabled())
        self.assertIn("max-age=2592000", pc.cache_control())

    def test_missing_answers(self):
        sent = []
        pc.missing(lambda *a: sent.append(a), True)
        pc.missing(lambda *a: sent.append(a), False)
        self.assertEqual([s[0] for s in sent], [503, 404])
        self.assertEqual(sent[0][3]["Cache-Control"], "no-store")  # never kept: the page asks again

    def test_poster_not_kept_when_off_and_busy_is_not_remembered(self):
        import urllib.error
        from unittest import mock
        from starboard import posters
        svc = {"id": "sonarr", "type": "sonarr", "url": "http://x", "api_key": "k"}
        with tempfile.TemporaryDirectory() as d:
            folder = os.path.join(d, "posters")
            with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("timeout")):
                self.assertIs(posters.get(svc, "series", "5", folder), posters.BUSY)
                self.assertEqual(posters._missing, {})  # a failed try is not "no picture"
            resp = mock.MagicMock()
            resp.__enter__.return_value = resp
            resp.headers = {"Content-Type": "image/jpeg"}
            resp.read.return_value = b"jpegdata"
            pc.configure({"cache_pictures": False})
            try:
                with mock.patch("urllib.request.urlopen", return_value=resp):
                    self.assertEqual(posters.get(svc, "series", "5", folder)[0], b"jpegdata")
                self.assertEqual(os.listdir(folder), [])  # nothing written with the cache off
            finally:
                pc.configure({})
            with mock.patch("urllib.request.urlopen", return_value=resp):
                posters.get(svc, "series", "5", folder)
            self.assertEqual(os.listdir(folder), ["sonarr-series-5.jpg"])


if __name__ == "__main__":
    unittest.main()
