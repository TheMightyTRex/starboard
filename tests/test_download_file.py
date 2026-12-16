"""A torrent file or a newsgroup file sent to a download app from Downloads, From a link (DASH-677)."""
import http.client
import json
import os
import tempfile
import threading
import unittest
import unittest.mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from starboard import auth, download_file, services
from starboard.server import make_server



def bencode(v):
    if isinstance(v, int):
        return b"i%de" % v
    if isinstance(v, bytes):
        return b"%d:%s" % (len(v), v)
    if isinstance(v, list):
        return b"l" + b"".join(bencode(x) for x in v) + b"e"
    return b"d" + b"".join(bencode(k) + bencode(v[k]) for k in sorted(v)) + b"e"


TORRENT = bencode({b"announce": b"http://tracker.test/a", b"info": {b"length": 1024, b"name": b"movie.mkv", b"piece length": 16384, b"pieces": b"x" * 20}})
MANY = bencode({b"info": {b"files": [{b"length": 5, b"path": [b"a"]}, {b"length": 6, b"path": [b"b"]}], b"name": b"pack", b"piece length": 16384, b"pieces": b"x" * 20}})
NZB = (b'<?xml version="1.0" encoding="UTF-8"?><nzb xmlns="http://www.newzbin.com/DTD/2003/nzb"><head><meta type="title">Harbour Lights</meta></head>'
       b'<file poster="a@b" date="1" subject="Harbour Lights [1/1]"><groups><group>alt.binaries.test</group></groups>'
       b'<segments><segment bytes="100" number="1">id1@example</segment></segments></file></nzb>')


class CheckTorrent(unittest.TestCase):
    def test_a_real_torrent_is_read(self):
        self.assertEqual(download_file.check("torrent", TORRENT), {"title": "movie.mkv", "files": 1})
        self.assertEqual(download_file.check("torrent", MANY), {"title": "pack", "files": 2})

    def test_anything_else_is_refused(self):
        for data in (b"", b"hello", b"<nzb/>", TORRENT + b"junk", TORRENT[:-3], b"d4:infod4:name3:abcee", b"de", b"d4:infoi3ee",
                     b"d4:infod4:name3:abc6:lengthi0eee", b"l" * 40 + b"e" * 40, b"d3:fooi99999999999999999999ee",
                     b"d4:infod4:name3:abc5:filesli1eeee"):
            with self.assertRaises(download_file.FileProblem, msg=data[:30]):
                download_file.check("torrent", data)

    def test_a_deeply_nested_file_is_refused_without_crashing(self):
        with self.assertRaises(download_file.FileProblem):
            download_file.check("torrent", b"d4:infod" + b"l" * 5000 + b"e" * 5000 + b"ee")


class CheckNzb(unittest.TestCase):
    def test_a_real_nzb_is_read(self):
        self.assertEqual(download_file.check("nzb", NZB), {"title": "Harbour Lights", "files": 1})

    def test_anything_else_is_refused(self):
        for data in (b"", b"just words", TORRENT, b"\x1f\x8b\x08rest", b"<html><body/></html>", b"<nzb></nzb>",
                     b'<nzb><file subject="x"><segments/></file></nzb>', NZB[:-10],
                     b'<?xml version="1.0"?><!DOCTYPE nzb [<!ENTITY a "aaaa">]><nzb><file><segments><segment>&a;</segment></segments></file></nzb>'):
            with self.assertRaises(download_file.FileProblem, msg=data[:30]):
                download_file.check("nzb", data)

    def test_billion_laughs_and_external_entities_are_refused_plainly(self):
        laughs = (b'<?xml version="1.0"?><!DOCTYPE nzb [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">'
                  b'<!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;">]><nzb><file subject="x"><segments><segment>&c;</segment></segments></file></nzb>')
        external = (b'<?xml version="1.0"?><!DOCTYPE nzb [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
                    b'<nzb><file subject="&x;"><segments><segment>1</segment></segments></file></nzb>')
        for data in (laughs, external, b"<!DOCTYPE nzb>" + NZB, NZB.replace(b"<nzb", b"<!DOCTYPE nzb SYSTEM 'x.dtd'><nzb", 1)):
            with self.assertRaises(download_file.FileProblem) as e:
                download_file.check("nzb", data)
            self.assertEqual(str(e.exception), "That newsgroup file uses features that are not allowed")

    def test_too_many_elements_are_refused(self):
        with unittest.mock.patch.object(download_file, "MAX_NZB_ELEMENTS", 5):
            with self.assertRaises(download_file.FileProblem):
                download_file.check("nzb", b"<nzb><file subject='x'>" + b"<segment/>" * 6 + b"</file></nzb>")

    def test_size_caps(self):
        with self.assertRaises(download_file.FileProblem) as e:
            download_file.check("torrent", TORRENT + b"0" * download_file.MAX_TORRENT)
        self.assertIn("up to 5 MB", str(e.exception))
        with self.assertRaises(download_file.FileProblem):
            download_file.check("nzb", NZB + b" " * download_file.MAX_NZB)


class Names(unittest.TestCase):
    def test_kind_comes_from_the_name_and_nothing_else_passes(self):
        self.assertEqual(download_file.kind_of("A.TORRENT"), "torrent")
        self.assertEqual(download_file.kind_of("x.nzb"), "nzb")
        for bad in ("x.zip", "x.nzb.exe", "", "torrent", None):
            with self.assertRaises(download_file.FileProblem):
                download_file.kind_of(bad)

    def test_the_name_has_no_folder_or_quote(self):
        self.assertEqual(download_file.clean_name('../../etc/pass"wd.nzb'), "passwd.nzb")
        self.assertEqual(download_file.clean_name("C:\\Users\\me\\a.torrent"), "a.torrent")
        self.assertEqual(download_file.clean_name("\x00\x01"), "download")
        self.assertLessEqual(len(download_file.clean_name("a" * 500 + ".nzb")), 120)


SERVICES = [{"id": "q", "type": "qbittorrent", "name": "qBittorrent", "url": "http://qb", "api_key": "k", "enabled": True},
            {"id": "s", "type": "sabnzbd", "name": "SABnzbd", "url": "http://sab", "api_key": "k", "enabled": True},
            {"id": "n", "type": "nzbget", "name": "NZBGet", "url": "http://nz", "api_key": "u:p", "enabled": True}]


class HandOver(unittest.TestCase):
    def test_a_torrent_goes_to_qbittorrent_as_a_file(self):
        seen = []
        with mock.patch("starboard.services._fetch", side_effect=lambda svc, req, t: seen.append(req) or "Ok."):
            out = download_file.hand_over("torrent", "movie.torrent", TORRENT, SERVICES)
        self.assertEqual(out["app"], "qBittorrent")
        self.assertIn("Sent", out["said"])
        req = seen[0]
        self.assertTrue(req.full_url.endswith("/api/v2/torrents/add"))
        self.assertIn(TORRENT, req.data)
        self.assertIn(b'name="torrents"; filename="movie.torrent"', req.data)
        self.assertEqual(req.get_header("Authorization"), "Bearer k")

    def test_an_nzb_goes_to_nzbget_first_then_sabnzbd(self):
        with mock.patch("starboard.services.nzbget", return_value=5) as nz:
            out = download_file.hand_over("nzb", "h.nzb", NZB, SERVICES)
        self.assertEqual(out["app"], "NZBGet")
        self.assertEqual(nz.call_args[0][1], "append")
        self.assertEqual(nz.call_args[0][2][0], "h.nzb")
        seen = []
        with mock.patch("starboard.services._fetch", side_effect=lambda svc, req, t: seen.append(req) or {"status": True, "nzo_ids": ["x"]}):
            out = download_file.hand_over("nzb", "h.nzb", NZB, [s for s in SERVICES if s["type"] != "nzbget"])
        self.assertEqual(out["app"], "SABnzbd")
        self.assertIn("mode=addfile", seen[0].full_url)
        self.assertIn(NZB, seen[0].data)

    def test_no_app_for_that_kind_is_said_plainly(self):
        with self.assertRaises(LookupError) as e:
            download_file.hand_over("torrent", "m.torrent", TORRENT, [s for s in SERVICES if s["type"] != "qbittorrent"])
        self.assertIn("No download app is installed for a torrent file", str(e.exception))
        with self.assertRaises(LookupError):
            download_file.hand_over("nzb", "m.nzb", NZB, SERVICES[:1])
        off = [dict(SERVICES[0], enabled=False)]
        self.assertEqual(download_file.status(off)["torrent"]["app"], "")

    def test_an_app_that_says_no_is_reported(self):
        with mock.patch("starboard.services._fetch", return_value="Fails."), self.assertRaises(services.ServiceError):
            download_file.hand_over("torrent", "m.torrent", TORRENT, SERVICES)
        with mock.patch("starboard.services.nzbget", return_value=0), self.assertRaises(services.ServiceError):
            download_file.hand_over("nzb", "m.nzb", NZB, SERVICES)

    def test_a_bad_file_is_never_sent(self):
        with mock.patch("starboard.services._fetch") as f, self.assertRaises(download_file.FileProblem):
            download_file.hand_over("torrent", "m.torrent", b"nope", SERVICES)
        f.assert_not_called()


class Categories(unittest.TestCase):
    ARR = [{"id": "a", "type": "sonarr", "name": "Sonarr", "url": "http://s", "api_key": "k", "enabled": True},
           {"id": "b", "type": "radarr", "name": "Radarr", "url": "http://r", "api_key": "k", "enabled": True},
           {"id": "c", "type": "lidarr", "name": "Lidarr", "url": "http://l", "api_key": "k", "enabled": True}]

    @staticmethod
    def answer(service, path, *a, **k):
        field = {"sonarr": "tvCategory", "radarr": "movieCategory", "lidarr": "category"}[service["type"]]
        return [{"implementation": "QBittorrent", "fields": [{"name": field, "value": service["type"] + "-cat"}]},
                {"implementation": "Sabnzbd", "fields": [{"name": "tvCategory", "value": "sab-tv"}]},
                {"implementation": "Nzbget", "fields": [{"name": "tvCategory", "value": "sab-tv"}]}]

    def test_categories_come_from_the_apps_for_that_download_app(self):
        with mock.patch("starboard.services._api", side_effect=self.answer):
            got = download_file.categories("torrent", SERVICES + self.ARR)
            mapped = download_file.category_map("nzb", [s for s in SERVICES if s["type"] != "nzbget"] + self.ARR)
        self.assertEqual([(c["name"], c["kind"]) for c in got["categories"]], [("sonarr-cat", "series"), ("radarr-cat", "film"), ("lidarr-cat", "music")])
        self.assertEqual(mapped, {"series": "sab-tv"})

    def test_none_set_up_and_reelix_settings(self):
        with mock.patch("starboard.services._api", return_value=[]):
            self.assertEqual(download_file.categories("torrent", SERVICES + self.ARR), {"categories": []})
        reelix = [{"implementation": "qbittorrent", "settings": {"tv_category": "rx-tv", "music_category": "", "host": "x"}}]
        with mock.patch("starboard.services._api", return_value=reelix):
            got = download_file.categories("torrent", SERVICES + self.ARR[:1])
        self.assertEqual(got["categories"], [{"name": "rx-tv", "kind": "series"}])

    def test_the_page_gets_the_general_set_and_what_each_maps_to(self):
        with mock.patch("starboard.services._api", side_effect=self.answer):
            st = download_file.status(SERVICES + self.ARR)
        self.assertEqual([c["name"] for c in st["categories"]], ["Films", "Series", "Music", "Books", "Audiobooks", "Radio series", "Other"])
        self.assertEqual(st["torrent"]["map"], {"series": "sonarr-cat", "film": "radarr-cat", "music": "lidarr-cat"})

    def test_audiobooks_have_their_own_category_or_use_the_books_one(self):
        def client(*fields):
            return lambda service, path, *a, **k: [{"implementation": "QBittorrent", "fields": [{"name": n, "value": v} for n, v in fields]}]
        both = client(("bookCategory", "books"), ("audiobookCategory", "audio"))
        with mock.patch("starboard.services._api", side_effect=both):
            cmap = download_file.category_map("torrent", SERVICES + self.ARR[:1])
        self.assertEqual(cmap, {"book": "books", "audiobook": "audio"})
        self.assertEqual(download_file.category_for(cmap, "audiobook"), "audio")
        with mock.patch("starboard.services._api", side_effect=client(("bookCategory", "books"))):
            cmap = download_file.category_map("torrent", SERVICES + self.ARR[:1])
        self.assertEqual((download_file.category_for(cmap, "audiobook"), download_file.category_for(cmap, "book")), ("books", "books"))
        self.assertEqual(download_file.category_for({"film": "m"}, "audiobook"), "")
        with mock.patch("starboard.services._api", side_effect=client(("bookCategory", "books"), ("radioCategory", "radio"))):
            cmap = download_file.category_map("torrent", SERVICES + self.ARR[:1])
        self.assertEqual((download_file.category_for(cmap, "radio"), cmap["book"]), ("radio", "books"))
        self.assertEqual(download_file.category_for({"book": "books"}, "radio"), "")  # no fall back: sent with none

    def test_a_general_category_is_mapped_and_nothing_else_is_sent(self):
        seen = []
        fetch = mock.patch("starboard.services._fetch", side_effect=lambda svc, req, t: seen.append(req) or "Ok.")
        with mock.patch("starboard.services._api", side_effect=self.answer), fetch:
            out = download_file.hand_over("torrent", "m.torrent", TORRENT, SERVICES + self.ARR, "film")
            self.assertIn('name="category"\r\n\r\nradarr-cat', seen[0].data.decode("latin-1"))
            self.assertEqual((out["category"], out["sent_category"]), ("film", "radarr-cat"))
            self.assertIn("in the category radarr-cat", out["said"])
            for bad in ("radarr-cat", "made-up", "FILM"):  # free text, or a name from an app, is refused
                with self.assertRaises(download_file.FileProblem):
                    download_file.hand_over("torrent", "m.torrent", TORRENT, SERVICES + self.ARR, bad)
            seen.clear()
            other = download_file.hand_over("torrent", "m.torrent", TORRENT, SERVICES + self.ARR, "other")
            self.assertNotIn(b'name="category"', seen[0].data)
            self.assertIn("with no category", other["said"])
            books = download_file.hand_over("torrent", "m.torrent", TORRENT, SERVICES + self.ARR, "book")  # nothing set up for books
            self.assertIn("none set up for books".replace("none set up", "have none set up"), books["said"])
        with mock.patch("starboard.services._api", side_effect=self.answer), mock.patch("starboard.services.nzbget", return_value=3) as nz:
            download_file.hand_over("nzb", "h.nzb", NZB, SERVICES + self.ARR, "series")
        self.assertEqual(nz.call_args[0][2][2], "sab-tv")
        seen.clear()
        with mock.patch("starboard.services._api", side_effect=self.answer), \
                mock.patch("starboard.services._fetch", side_effect=lambda svc, req, t: seen.append(req) or {"status": True}):
            download_file.hand_over("nzb", "h.nzb", NZB, [s for s in SERVICES if s["type"] != "nzbget"] + self.ARR, "series")
        self.assertIn("cat=sab-tv", seen[0].full_url)


class ReelixCategories(unittest.TestCase):
    """DASH-812: Reelix says its own audiobook and radio categories, so From a link works with Reelix alone."""
    REELIX = {"id": "rx", "name": "Reelix", "type": "link", "icon": "reelix", "enabled": True, "url": "http://rx:7700", "api_key": "k"}
    ANSWER = [{"id": 1, "name": "qBittorrent", "protocol": "torrent",
               "categories": {"movie": "", "tv": "", "book": "books", "audiobook": "audiobooks", "music": "", "radio": "radio"},
               "effective": {"movie": "movies-reelix", "tv": "tv-reelix", "book": "books", "audiobook": "audiobooks", "music": "books", "radio": "radio"}},
              {"id": 2, "name": "NZBGet", "protocol": "usenet",
               "categories": {"movie": "", "tv": "", "book": "", "audiobook": "", "music": "", "radio": ""},
               "effective": {"movie": "movies", "tv": "tv", "book": "movies", "audiobook": "movies", "music": "movies", "radio": "movies"}},
              {"id": 3, "name": "Soulseek", "protocol": "soulseek", "categories": {}, "effective": {"radio": "no"}}]

    def run_with(self, answer, kind="torrent", services_=None):
        calls = []

        def fake(service, path, *a, **k):
            calls.append(path)
            if isinstance(answer, Exception):
                raise answer
            return answer
        with mock.patch("starboard.services._api", side_effect=fake):
            return download_file.category_map(kind, services_ or SERVICES + [self.REELIX]), calls

    def test_audiobooks_and_radio_use_what_reelix_sends(self):
        cmap, calls = self.run_with(self.ANSWER)
        self.assertEqual(cmap, {"film": "movies-reelix", "series": "tv-reelix", "book": "books", "audiobook": "audiobooks",
                                "music": "books", "radio": "radio"})
        self.assertEqual(calls, ["/downloadclients/categories"])  # one small request, and /downloadclient is not asked of a Reelix

    def test_each_kind_of_file_uses_that_protocol(self):
        cmap, _ = self.run_with(self.ANSWER, "nzb")
        self.assertEqual((cmap["film"], cmap["radio"]), ("movies", "movies"))
        self.assertNotIn("audiobook", cmap)  # no category of its own: the page says the books one is used
        self.assertEqual(download_file.category_for(cmap, "audiobook"), "movies")

    def test_an_older_reelix_or_one_that_does_not_answer_gives_nothing_and_keeps_the_fall_back(self):
        err = services.ServiceError("not found")
        for answer in (err, {"not": "a list"}, []):
            cmap, _ = self.run_with(answer)
            self.assertEqual(cmap, {})
        arr = [{"id": "b", "type": "readarr", "name": "Readarr", "url": "http://r", "api_key": "k", "enabled": True}]
        seen = lambda s, path, *a, **k: [{"implementation": "QBittorrent", "fields": [{"name": "category", "value": "books"}]}]
        with mock.patch("starboard.services._api", side_effect=seen):
            cmap = download_file.category_map("torrent", SERVICES + arr)
        self.assertEqual(download_file.category_for(cmap, "audiobook"), "books")  # as in 0.45.0 (#515)

    def test_nothing_is_asked_without_a_download_app_and_no_key_no_request(self):
        cmap, calls = self.run_with(self.ANSWER, services_=[self.REELIX])
        self.assertEqual((cmap, calls), ({}, []))
        cmap, calls = self.run_with(self.ANSWER, services_=SERVICES + [dict(self.REELIX, api_key="")])
        self.assertEqual(calls, [])

    def test_a_reelix_icon_app_in_the_arr_list_is_not_asked_for_its_download_apps(self):
        compat = {"id": "c", "type": "sonarr", "name": "Reelix series", "icon": "reelix", "url": "http://rx:7700/sonarr", "api_key": "k", "enabled": True}
        _, calls = self.run_with([], services_=SERVICES + [compat])
        self.assertEqual(calls, ["/downloadclients/categories"])  # Reelix's own list, never the missing /downloadclient


class FakeQbit(BaseHTTPRequestHandler):
    got = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        FakeQbit.got.append((self.path, self.headers.get("Authorization"), self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.send_header("Content-Length", "3")
        self.end_headers()
        self.wfile.write(b"Ok.")


class OverHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeQbit)
        threading.Thread(target=cls.fake.serve_forever, daemon=True).start()
        cls.tmp = tempfile.TemporaryDirectory()
        auth.ITERATIONS = 1000
        for k in ("HISTORY", "SCHEDULE", "WATCH", "JOBS"):
            os.environ[f"STARBOARD_{k}"] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        cls.server, cls.app = make_server("127.0.0.1", 0, cls.tmp.name)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]
        resp, _ = cls.call("POST", "/api/setup", {"token": cls.app.setup_token, "password": "correct horse battery"}, cookie="")
        cls.cookie = resp.getheader("Set-Cookie").split(";")[0]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.fake.shutdown()
        cls.tmp.cleanup()

    @classmethod
    def call(cls, method, path, body=None, cookie=None, raw=None, length=None):
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        h = {"Content-Type": "application/octet-stream" if raw is not None else "application/json", "X-Starboard": "1"}
        if cookie is None:
            cookie = cls.cookie
        if cookie:
            h["Cookie"] = cookie
        data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
        if length is not None:
            h["Content-Length"] = str(length)
        conn.request(method, path, data, h)
        resp = conn.getresponse()
        text = resp.read()
        conn.close()
        try:
            return resp, json.loads(text)
        except ValueError:
            return resp, text

    def files_in_data(self):
        return sorted(os.path.join(d, f) for d, _, fs in os.walk(self.tmp.name) for f in fs)

    def test_the_whole_way(self):
        resp, said = self.call("POST", "/api/downloads/file?name=a.torrent", raw=TORRENT, cookie="")
        self.assertIn(resp.status, (303, 401, 403))  # signed in only
        resp, said = self.call("GET", "/api/downloads/file")
        self.assertEqual(said["torrent"]["app"], "")
        resp, said = self.call("POST", "/api/downloads/file?name=a.torrent", raw=TORRENT)
        self.assertEqual(resp.status, 404)
        self.assertIn("No download app is installed for a torrent file", said["error"])
        self.assertTrue(said["missing"])
        self.call("POST", "/api/services", {"name": "qBittorrent", "type": "qbittorrent", "group": "Search and download",
                                            "url": f"http://127.0.0.1:{self.fake.server_address[1]}", "api_key": "made-up-key"})
        before = self.files_in_data()
        resp, said = self.call("GET", "/api/downloads/file")
        self.assertEqual(said["torrent"]["app"], "qBittorrent")
        resp, said = self.call("POST", "/api/downloads/file?name=movie.torrent", raw=TORRENT)
        self.assertEqual(resp.status, 200, said)
        self.assertEqual(said["app"], "qBittorrent")
        path, auth_header, body = FakeQbit.got[-1]
        self.assertTrue(path.endswith("/api/v2/torrents/add"))
        self.assertEqual(auth_header, "Bearer made-up-key")
        self.assertIn(TORRENT, body)
        self.assertEqual([f for f in self.files_in_data() if f not in before and "log" not in os.path.basename(f)], [], "the file was written somewhere")

    def test_refusals(self):
        for name, raw, words in (("x.zip", b"abc", "Choose a torrent file"), ("x.torrent", b"", "empty"),
                                 ("x.torrent", b"this is not bencode", "not a real torrent file"), ("x.nzb", TORRENT, "not a real newsgroup file")):
            resp, said = self.call("POST", f"/api/downloads/file?name={name}", raw=raw, length=len(raw) or None)
            self.assertEqual(resp.status, 400, (name, said))
            self.assertIn(words, said["error"])
        # too large: refused from the declared size, before the file is read
        resp, said = self.call("POST", "/api/downloads/file?name=big.torrent", raw=b"d", length=download_file.MAX_TORRENT + 1)
        self.assertEqual(resp.status, 400)
        self.assertIn("up to 5 MB", said["error"])

    def test_it_is_not_on_the_public_api(self):
        here = os.path.join(os.path.dirname(__file__), "..")
        for path in ("starboard/api_v1.py", "tools/make_openapi.py"):
            with open(os.path.join(here, path)) as f:
                self.assertNotIn("downloads/file", f.read())


if __name__ == "__main__":
    unittest.main()
