"""Downloads, Recently finished (DASH-676). It was a placeholder page that listed nothing ("Coming with Reelix") while
the Queue page held the finished items under "Finished this week". Now Recently finished lists them, with a type, and
Finished this week is gone."""
import datetime as dt
import json
import pathlib
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from starboard import services
from tests.test_download_file import OverHttp

WEB = pathlib.Path(__file__).resolve().parents[1] / "web"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(**ago):
    return (NOW - dt.timedelta(**ago)).isoformat().replace("+00:00", "Z")


class FakeApps(BaseHTTPRequestHandler):
    """A Sonarr and a Radarr that each answer /history with imports from today, this week and last month."""

    def log_message(self, *args):
        pass

    def do_GET(self):
        film = self.path.startswith("/radarr")
        if "/history" in self.path and "eventType=3" in self.path:
            records = ([{"date": iso(hours=3), "movie": {"title": "Harbour Lights"}, "quality": {"quality": {"name": "Bluray-1080p"}}},
                        {"date": iso(days=40), "movie": {"title": "Far Too Old"}}] if film else
                       [{"date": iso(hours=2), "series": {"title": "Example Show"}, "episode": {"seasonNumber": 2, "episodeNumber": 3, "title": "Tides"}},
                        {"date": iso(days=3), "series": {"title": "Another Show"}, "episode": {"seasonNumber": 1, "episodeNumber": 7, "title": "Home"}},
                        {"date": iso(days=20), "series": {"title": "Old Show"}, "episode": {"seasonNumber": 5, "episodeNumber": 1, "title": "Last"}}])
            body = json.dumps({"records": records}).encode()
        else:
            body = b"{}"
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class FinishedSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeApps)
        threading.Thread(target=cls.fake.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.fake.server_address[1]}"
        cls.apps = [{"id": "s", "type": "sonarr", "name": "Sonarr", "url": base + "/sonarr", "api_key": "k", "enabled": True},
                    {"id": "r", "type": "radarr", "name": "Radarr", "url": base + "/radarr", "api_key": "k", "enabled": True}]

    @classmethod
    def tearDownClass(cls):
        cls.fake.shutdown()
        cls.fake.server_close()

    def test_recently_finished_lists_what_finished_this_week_with_its_type(self):
        out = services.finished(self.apps)
        titles = [(i["title"], i["category"], i["service_name"]) for i in out["items"]]
        self.assertIn(("Example Show", "series", "Sonarr"), titles)
        self.assertIn(("Another Show", "series", "Sonarr"), titles)  # three days ago: this week
        self.assertIn(("Harbour Lights", "film", "Radarr"), titles)
        self.assertNotIn("Far Too Old", [t[0] for t in titles])  # forty days ago: outside the 31 days
        self.assertEqual([i["when"] for i in out["items"]], sorted((i["when"] for i in out["items"]), reverse=True))
        self.assertEqual(out["apps"], ["Radarr", "Sonarr"])
        self.assertEqual([c["name"] for c in out["categories"]], ["Films", "Series", "Music", "Books", "Audiobooks", "Radio series", "Other"])

    def test_the_dashboard_and_public_api_list_is_unchanged(self):
        out = services.recent(self.apps)
        self.assertTrue(out["items"])
        self.assertTrue(all("category" not in i for i in out["items"]))

    def test_an_app_that_does_not_answer_is_named_and_the_rest_still_list(self):
        down = [dict(self.apps[0], url="http://127.0.0.1:9/sonarr"), self.apps[1]]
        out = services.finished(down)
        self.assertEqual([i["title"] for i in out["items"]], ["Harbour Lights"])
        self.assertEqual(len(out["errors"]), 1)


class FinishedPages(unittest.TestCase):
    def test_the_queue_has_no_finished_this_week(self):
        for name in ("downloads.html", "js/downloads.js"):
            text = (WEB / name).read_text()
            self.assertNotIn("Finished this week", text, name)
            self.assertNotIn("recent-section", text, name)

    def test_recently_finished_is_a_real_page(self):
        text = (WEB / "downloads-finished.html").read_text()
        self.assertNotIn("Coming with Reelix", text)
        self.assertIn("/js/downloads-finished.js", text)
        script = (WEB / "js" / "downloads-finished.js").read_text()
        self.assertIn('api("/api/finished")', script)
        for words in ("Today", "Last 7 days", "Last 30 days", "All"):
            self.assertIn(words, script)
        self.assertNotIn("Type of download", script)  # one Category filter, from the shared list, here and on the Queue
        self.assertIn("queue-category", (WEB / "js" / "downloads.js").read_text())


class FinishedOverHttp(OverHttp):
    """Through the server: the list the page reads, from a made-up Sonarr."""
    test_the_whole_way = test_refusals = test_it_is_not_on_the_public_api = None  # the file tests run in their own file

    def test_the_page_reads_what_finished_this_week(self):
        fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeApps)
        threading.Thread(target=fake.serve_forever, daemon=True).start()
        self.addCleanup(fake.shutdown)
        self.call("POST", "/api/services", {"name": "Sonarr", "type": "sonarr", "group": "Find and organise",
                                            "url": f"http://127.0.0.1:{fake.server_address[1]}/sonarr", "api_key": "made-up-key"})
        resp, data = self.call("GET", "/api/finished?fresh=1")
        self.assertEqual(resp.status, 200)
        week = [i for i in data["items"] if i["when"] >= iso(days=7)]
        self.assertEqual(sorted(i["title"] for i in week), ["Another Show", "Example Show"])
        self.assertEqual({i["category"] for i in week}, {"series"})
        resp, data = self.call("GET", "/api/v1/recent")  # the public list keeps its fields
        self.assertNotIn("/api/finished", json.dumps(data))


del OverHttp  # not run again here

if __name__ == "__main__":
    unittest.main()
