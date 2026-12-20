"""A Discover page from a plug-in (DASH-840, 16 December 2026; plug-in API 1.29): the manifest field is checked, the page is listed only
while its plug-in is on, a plug-in's answer is reduced to what the page draws, covers come only from the hosts the manifest names,
and Add sends a magnet link to Reelix as an audiobook through a raw grab."""
import http.client
import json
import os
import tempfile
import threading
import unittest
from unittest import mock

from starboard import auth, plugin_discover as pd, plugins, plugins_admin as pa
from tests.test_plugins import ON_DEMAND

GOOD = {"label": "AudioBookBay", "icon": "headphones", "media_type": "audiobooks", "summary": "Audiobooks, kept on your server.", "path": "/discover",
        "add": "/item", "search": True, "image_hosts": ["m.media-amazon.com"],
        "views": [{"id": "newest", "label": "Newest", "kind": "items"}, {"id": "categories", "label": "Categories", "kind": "groups"}]}
HASH = "c0497cdd456da5c43b0a064e6b644e38e242b4e4"
MAGNET = f"magnet:?xt=urn:btih:{HASH}&dn=Mr%20Nightmare&tr=udp%3A%2F%2Ftracker.example.invalid%3A80%2Fannounce"


def put(data_dir, pid="abb-test", discover=GOOD, state="enabled"):
    where = pa.folder(data_dir, pid)
    os.makedirs(where, exist_ok=True)
    with open(os.path.join(where, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({**ON_DEMAND, "id": pid, "name": "AudioBookBay (cached)", "containers": [{"name": "main", "image": "ghcr.io/x/y:1.0.0", "port": 5050, "network": "vpn"}],
                   "discover": discover}, f)
    with open(os.path.join(where, "state.json"), "w", encoding="utf-8") as f:
        json.dump({"state": state}, f)


class Manifest(unittest.TestCase):
    def test_a_good_field_has_no_problems(self):
        self.assertEqual(pd.problems(GOOD, plugins.icon_names(), ["audiobooks"]), [])

    def test_each_wrong_part_is_said_in_words(self):
        icons = plugins.icon_names()
        for change, word in (({"label": "<b>x"}, "label"), ({"icon": "nonesuch"}, "icon"), ({"path": "discover"}, "path"), ({"add": "/a b"}, "add"),
                             ({"search": "yes"}, "search"), ({"views": []}, "views"), ({"views": [{"id": "A", "label": "x", "kind": "items"}]}, "id"),
                             ({"views": [{"id": "newest", "label": "x", "kind": "grid"}]}, "kind"), ({"image_hosts": ["http://x.com/"]}, "image_hosts"),
                             ({"image_hosts": [f"h{n}.example.com" for n in range(9)]}, "image_hosts"), ({"extra": 1}, "unknown field"),
                             ({"media_type": "nonesuch"}, "media_type"), ({"summary": "x" * 161}, "summary")):
            got = pd.problems({**GOOD, **change}, icons, ["audiobooks"])
            self.assertTrue(any(word in g for g in got), (change, got))

    def test_the_tester_checks_it_and_wants_a_container(self):
        m = {**ON_DEMAND, "starboard_api": ">=1.29 <2.0", "discover": {**GOOD, "views": []}}
        self.assertTrue(any("views" in p for p in plugins.check(m)))
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")[:2]), (1, 29))
        no_box = {**ON_DEMAND, "discover": GOOD}
        no_box.pop("containers", None)
        self.assertTrue(any("container" in p for p in plugins.check(no_box)))


class Pages(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_listed_only_while_the_plug_in_is_on(self):
        put(self.d)
        got = pd.pages(self.d)
        self.assertEqual([p["plugin"] for p in got], ["abb-test"])
        self.assertEqual((got[0]["label"], got[0]["search"], [v["id"] for v in got[0]["views"]]), ("AudioBookBay", True, ["newest", "categories"]))
        put(self.d, state="disabled")
        self.assertEqual(pd.pages(self.d), [])

    def test_a_bad_field_is_left_out_not_fatal(self):
        put(self.d, discover={**GOOD, "views": []})
        self.assertEqual(pd.pages(self.d), [])

    def test_the_menu_gets_its_label_and_icon(self):
        put(self.d)
        got = pa.added(self.d)
        self.assertEqual(got[0]["discover"]["label"], "AudioBookBay")


class Answers(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        put(self.d)

    def ask(self, answer, body=None):
        with mock.patch.object(pd, "_ask", return_value=answer) as m:
            out = pd.view(self.d, "abb-test", body or {"view": "newest"})
        return out, m

    def test_items_are_cut_and_covers_come_through_starboard_from_named_hosts_only(self):
        out, m = self.ask({"kind": "items", "page": 2, "pages": 9, "total": 200, "items": [
            {"id": "1", "title": "A" * 500, "detail": "Joe", "image": "https://m.media-amazon.com/images/I/a.jpg", "link": "https://audiobookbay.lu/abss/a/"},
            {"id": "2", "title": "B", "image": "https://evil.example/x.jpg", "link": "javascript:alert(1)"},
            {"id": "3", "title": "C", "image": "http://m.media-amazon.com/x.jpg"}, {"title": "no id"}, "junk"]})
        a, b, c = out["items"]
        self.assertEqual(len(a["title"]), 200)
        self.assertTrue(a["image"].startswith("/api/plugin-discover/abb-test/image?src="))
        self.assertEqual((b["image"], b["link"], c["image"]), ("", "", ""))
        self.assertEqual((out["page"], out["pages"], out["total"], len(out["items"])), (2, 9, 200, 3))
        self.assertEqual(m.call_args[0][3], "/discover")

    def test_groups_are_kept_as_keys_labels_and_counts(self):
        out, _ = self.ask({"kind": "entries", "entries": [{"key": "Sci-Fi", "label": "Sci-Fi", "count": 18}, {"label": "no key"}, 5]}, {"view": "categories"})
        self.assertEqual(out["entries"], [{"key": "Sci-Fi", "label": "Sci-Fi", "count": 18}])

    def test_the_plug_in_is_sent_only_what_it_needs(self):
        _, m = self.ask({"kind": "items", "items": []}, {"view": "search", "q": "star  trek", "key": "", "page": "3", "other": "x"})
        self.assertEqual(m.call_args[0][4], {"view": "search", "q": "star trek", "key": "", "page": 3})

    def test_an_unknown_view_or_a_page_with_no_search_is_refused(self):
        with self.assertRaises(ValueError):
            pd.view(self.d, "abb-test", {"view": "nonesuch"})
        put(self.d, discover={**GOOD, "search": False})
        with self.assertRaises(ValueError):
            pd.view(self.d, "abb-test", {"view": "search", "q": "x"})
        with self.assertRaises(LookupError):
            pd.view(self.d, "nobody", {"view": "newest"})

    def test_image_allowed(self):
        m = {"discover": GOOD}
        self.assertTrue(pd.image_allowed(m, "https://m.media-amazon.com/a.jpg"))
        for bad in ("https://m.media-amazon.com:8443/a.jpg", "https://user:pw@m.media-amazon.com/a.jpg", "https://other.example/a.jpg", "ftp://m.media-amazon.com/a"):
            self.assertFalse(pd.image_allowed(m, bad), bad)


class Add(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        put(self.d)

    def test_a_magnet_is_checked(self):
        for bad in ("http://x/y", "magnet:?xt=urn:btih:abc", MAGNET + "<script>", "magnet:?xt=urn:btih:" + "g" * 40):
            with mock.patch.object(pd, "_ask", return_value={"title": "T", "magnet": bad}):
                with self.assertRaises(ValueError):
                    pd.add_link(self.d, "abb-test", "1")

    def test_the_site_is_the_reelix_audiobookbay_one_when_it_has_it(self):
        sites = [{"id": 1, "name": "NZB", "protocol": "usenet"}, {"id": 2, "name": "Knaben", "protocol": "torrent"},
                 {"id": 3, "name": "AudioBookBay", "protocol": "torrent"}, {"id": 4, "name": "Off", "enabled": False}]
        self.assertEqual(pd.pick_site(sites)["id"], 3)
        self.assertEqual(pd.pick_site(sites[:2])["id"], 2)
        self.assertIsNone(pd.pick_site(sites[:1]))

    def test_add_sends_a_raw_grab_as_an_audiobook(self):
        sent = {}

        def api(reelix, path, params=None, method="GET", body=None, timeout=0):
            if path == "/indexers":
                return [{"id": 3, "name": "AudioBookBay", "protocol": "torrent"}]
            sent.update(path=path, method=method, body=body)
            return {"download_client": "qBittorrent", "queue_id": 7}
        answer = {"title": "Mr. Nightmare", "magnet": MAGNET, "categories": [3030], "content_kind": "audiobook"}
        from starboard import reelix_search
        with mock.patch.object(pd, "_ask", return_value=answer), mock.patch.object(reelix_search, "_reelix", return_value={"url": "x"}), \
                mock.patch.object(reelix_search.services, "_api", side_effect=api), mock.patch.object(reelix_search.services, "forget"):
            out = pd.add(self.d, [], "abb-test", "1")
        self.assertEqual(out["done"], "Sent to qBittorrent")
        b = sent["body"]
        self.assertEqual((sent["path"], sent["method"], b["indexer_id"], b["content_kind"], b["categories"]), ("/releases/grab", "POST", 3, "audiobook", [3030]))
        self.assertEqual(b["download_url"], MAGNET)

    def test_a_kind_starboard_does_not_know_is_left_out(self):
        with mock.patch.object(pd, "_ask", return_value={"title": "T", "magnet": MAGNET, "content_kind": "film", "categories": [True, 3030, "x"]}):
            got = pd.add_link(self.d, "abb-test", "1")
        self.assertEqual((got["content_kind"], got["categories"]), ("", [3030]))


class Route(unittest.TestCase):
    """The page's own calls reach plugin_discover over HTTP: /api/plugin-discover answered Not found on a live server
    because only paths that start with /api/plugins were sent to the plug-in routes."""

    @classmethod
    def setUpClass(cls):
        from starboard.server import make_server
        cls.tmp = tempfile.TemporaryDirectory()
        auth.ITERATIONS = 1000
        for k in ("STARBOARD_HISTORY", "STARBOARD_SCHEDULE", "STARBOARD_WATCH", "STARBOARD_JOBS"):
            os.environ[k] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp.name)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        _, _, headers = cls.call("POST", "/api/setup", {"token": cls.app.setup_token, "password": "correct horse battery"})
        cls.cookie = [v.split(";")[0] for k, v in headers if k.lower() == "set-cookie" and v.startswith("starboard_session=")][0]
        put(cls.app.data_dir)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.tmp.cleanup()

    @classmethod
    def call(cls, method, path, body=None, cookie=None):
        conn = http.client.HTTPConnection("127.0.0.1", cls.server.server_address[1], timeout=15)
        h = {"Content-Type": "application/json", "X-Starboard": "1", **({"Cookie": cookie} if cookie else {})}
        conn.request(method, path, json.dumps(body) if body is not None else None, h)
        r = conn.getresponse()
        raw = r.read()
        conn.close()
        return r.status, json.loads(raw or b"{}"), r.getheaders()

    def test_the_list_and_a_view_are_routed(self):
        status, out, _ = self.call("GET", "/api/plugin-discover", cookie=self.cookie)
        self.assertEqual(status, 200, out)
        self.assertEqual([p["plugin"] for p in out["pages"]], ["abb-test"])
        with mock.patch.object(pd, "_ask", return_value={"kind": "items", "items": []}):
            status, out, _ = self.call("POST", "/api/plugin-discover/abb-test/view", {"view": "newest"}, cookie=self.cookie)
        self.assertEqual(status, 200, out)
        status, out, _ = self.call("POST", "/api/plugin-discover/not-there/view", {"view": "newest"}, cookie=self.cookie)
        self.assertEqual((status, out.get("error", "")[:18]), (404, "That page is not t"))


if __name__ == "__main__":
    unittest.main()
