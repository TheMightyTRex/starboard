"""Recently finished with a Reelix that has no history for books and music (DASH-820): its web page came back instead of
the list, and the page said "sent something that is not JSON". Now it says what is wrong and what to do, the other
apps still list, and a Reelix needing an update is a notice, not a fault."""
import datetime as dt
import json
import pathlib
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from starboard import services

WEB = pathlib.Path(__file__).resolve().parents[1] / "web"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


class Apps(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.startswith("/radarr") and "/history" in self.path:
            body, kind = json.dumps({"records": [{"date": (NOW - dt.timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
                                                  "movie": {"title": "Harbour Lights"}}]}).encode(), "application/json"
        else:  # Reelix's web page, answered with 200 for a route it does not have
            body, kind = b"<!doctype html><html><body>Reelix</body></html>", "text/html"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class TooOldReelix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = ThreadingHTTPServer(("127.0.0.1", 0), Apps)
        threading.Thread(target=cls.fake.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.fake.server_address[1]}"
        cls.books = {"id": "b", "type": "readarr", "name": "Reelix books", "url": base + "/readarr", "api_key": "k", "enabled": True, "icon": "reelix"}
        cls.music = {"id": "m", "type": "lidarr", "name": "Reelix music", "url": base + "/lidarr", "api_key": "k", "enabled": True, "icon": "reelix"}
        cls.film = {"id": "r", "type": "radarr", "name": "Radarr", "url": base + "/radarr", "api_key": "k", "enabled": True}
        cls.other = dict(cls.books, id="o", name="Books app", icon="readarr")

    @classmethod
    def tearDownClass(cls):
        cls.fake.shutdown()
        cls.fake.server_close()

    def test_a_reelix_without_history_says_to_update_and_the_rest_still_list(self):
        out = services.finished([self.books, self.music, self.film])
        self.assertEqual([i["title"] for i in out["items"]], ["Harbour Lights"])
        said = {e["service"]: e for e in out["errors"]}
        self.assertEqual(said["b"]["message"], "Reelix books has no finished list in this version of Reelix. Update Reelix.")
        self.assertEqual(said["m"]["message"], "Reelix music has no finished list in this version of Reelix. Update Reelix.")
        self.assertEqual({e["kind"] for e in out["errors"]}, {"update_reelix"})
        self.assertNotIn("not JSON", json.dumps(out))

    def test_another_app_that_answers_a_web_page_is_told_to_check_its_address(self):
        out = services.finished([self.other])
        self.assertEqual(out["errors"][0]["message"],
                         "Books app answered with a web page instead of its history. Check its address in Settings.")
        self.assertEqual(out["errors"][0]["kind"], "not_an_app")

    def test_other_places_keep_the_plain_error(self):
        with self.assertRaises(services.ServiceError) as c:
            services._api(self.books, "/history")
        self.assertIn("answered with a web page", str(c.exception))

    def test_the_page_words_it_as_a_notice_with_a_title_not_as_a_fault(self):
        js = (WEB / "js" / "downloads-finished.js").read_text()
        self.assertIn('e.kind === "update_reelix"', js)
        self.assertIn('notice("info", "Reelix needs an update", e.message)', js)
        html = (WEB / "downloads-finished.html").read_text()
        self.assertIn('id="finished-errors"', html)  # notices are role="status": announced, with an icon and a title


if __name__ == "__main__":
    unittest.main()
