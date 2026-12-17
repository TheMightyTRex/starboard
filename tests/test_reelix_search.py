"""Search the sites directly (DASH-213): Reelix's free search with the manager key, results without their links, and Get
this one from a token, as Reelix's raw grab."""
import unittest
from unittest import mock

from starboard import reelix_search, services

REELIX = [{"id": "rx", "name": "Reelix", "type": "link", "icon": "reelix", "enabled": True, "url": "http://reelix:7700", "api_key": "made-up-key"}]
ANSWER = {"releases": [
    {"guid": "a", "title": "Example.2160p", "protocol": "torrent", "indexer_id": 4, "indexer": "Example", "size": 10, "seeders": 3,
     "publish_date": "2026-11-01T00:00:00Z", "download_url": "https://site.invalid/get?passkey=secret", "info_url": "javascript:alert(1)",
     "indexer_flags": ["freeleech", "made-up"]},
    {"guid": "b", "title": "Example.1080p", "protocol": "usenet", "indexer_id": 5, "indexer": "Usenet", "magnet_url": None, "download_url": None},
    {"title": "no guid, left out", "indexer_id": 5}],
    "indexers": [{"indexer_id": 4, "name": "Example", "count": 1, "elapsed_ms": 1500, "error": None},
                 {"indexer_id": 6, "name": "Slow", "count": 0, "elapsed_ms": 30000, "error": "timed out"}]}


class Search(unittest.TestCase):
    def setUp(self):
        reelix_search._kept.clear()
        self.calls = []

        def fake(service, path, params=None, method="GET", body=None, timeout=None):
            self.calls.append((method, path, params, body))
            if path == "/indexers/search":
                return ANSWER
            return {"queue_id": 9, "download_client": "qBittorrent", "download_id": "x"}
        self.patch = mock.patch.object(services, "_api", side_effect=fake)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def test_search_asks_reelix_with_the_kind_and_keeps_links_on_the_server(self):
        out = reelix_search.search(REELIX, "  Blue   Planet ", "films")
        self.assertEqual(self.calls[0][2], {"q": "Blue Planet", "kind": "movie", "limit": 100})
        self.assertEqual([r["title"] for r in out["results"]], ["Example.2160p", "Example.1080p"])
        self.assertNotIn("secret", str(out))
        first = out["results"][0]
        self.assertEqual(first["flags"], ["Free to download"])
        self.assertEqual(first["info_url"], "", "only http and https links are passed on")
        self.assertTrue(first["can_get"])
        self.assertFalse(out["results"][1]["can_get"])
        self.assertEqual(out["sites"][1], {"id": 6, "name": "Slow", "count": 0, "seconds": 30.0, "error": "timed out"})

    def test_audiobooks_is_the_book_kind_with_the_audiobook_format(self):
        reelix_search.search(REELIX, "Dune", "audiobooks")
        self.assertEqual(self.calls[0][2], {"q": "Dune", "kind": "book", "format": "audiobook", "limit": 100})
        reelix_search.search(REELIX, "Dune", "books")
        self.assertNotIn("format", self.calls[1][2], "Books still searches ebooks and audiobooks")

    def test_audiobooks_hide_ebooks_and_titles_without_every_word(self):
        rel = lambda g, title, cats, seeders=None: {"guid": g, "title": title, "categories": cats, "seeders": seeders,
                                                     "indexer_id": 1, "indexer": "S", "download_url": "https://x.invalid/" + g}
        answer = {"releases": [
            rel("a", "Udemy.Cyber.Security.Ethical.Hacking", [7020]),
            rel("b", "Star Trek Picard No Man's Land", [7020]),
            rel("c", "Star Trek Discovery Drastic Measures (Unabridged) M4B AudioBook", [3000, 3030], 4),
            rel("d", "Star Trek Titan Folge 01", [3000], 9),
            rel("e", "Star.Trek.Voyager.Unabridged", [7020]),
            rel("f", "Dune", [3030])], "indexers": []}
        with mock.patch.object(services, "_api", return_value=answer):
            out = reelix_search.search(REELIX, "Star Trek", "audiobooks")
        why = {r["title"][:12]: r["hidden"] for r in out["results"]}
        self.assertEqual(why, {"Udemy.Cyber.": "kind", "Star Trek Pi": "kind", "Star Trek Di": "", "Star Trek Ti": "",
                               "Star.Trek.Vo": "", "Dune": "words"})
        self.assertEqual(out["hidden"], {"words": 1, "kind": 2})
        with mock.patch.object(services, "_api", return_value=answer):
            books = reelix_search.search(REELIX, "the star trek", "books")
        self.assertEqual([r["hidden"] for r in books["results"]], ["words", ""] + [""] * 3 + ["words"])
        self.assertTrue(all(r["full"] for r in books["results"] if not r["hidden"]))

    def test_films_hide_a_title_that_shares_no_word_and_keep_part_matches(self):
        answer = {"releases": [{"guid": "a", "title": "Blue.Whale.2020", "indexer_id": 1}, {"guid": "b", "title": "Cats.2019", "indexer_id": 1}],
                  "indexers": []}
        with mock.patch.object(services, "_api", return_value=answer):
            out = reelix_search.search(REELIX, "Blue Planet", "films")
        self.assertEqual([(r["hidden"], r["full"]) for r in out["results"]], [("", False), ("words", False)])

    def test_words_and_kinds_are_checked_first(self):
        for q, kind in (("a", "all"), ("x" * 201, "all"), ("dune", "games")):
            with self.assertRaises(ValueError):
                reelix_search.search(REELIX, q, kind)
        with self.assertRaises(ValueError):
            reelix_search.search([], "dune")
        self.assertEqual(self.calls, [])

    def test_get_this_one_sends_the_kept_link_as_a_raw_grab(self):
        out = reelix_search.search(REELIX, "dune")
        got = reelix_search.grab(REELIX, out["token"], 0)
        self.assertEqual(got["done"], "Sent to qBittorrent")
        method, path, _, body = self.calls[-1]
        self.assertEqual((method, path), ("POST", "/releases/grab"))
        self.assertEqual(body, {"guid": "a", "indexer_id": 4, "download_url": "https://site.invalid/get?passkey=secret", "title": "Example.2160p"})

    def test_a_raw_grab_says_what_a_book_or_album_is(self):
        """DASH-812: content_kind (and the site's categories) so Reelix files it in the audiobook, book or music category."""
        what = reelix_search._what_it_is
        self.assertEqual(what({"categories": [3000, 3030]}, "all"), {"categories": [3000, 3030], "content_kind": "audiobook"})
        self.assertEqual(what({"categories": [7020]}, "all"), {"categories": [7020], "content_kind": "ebook"})
        self.assertEqual(what({"categories": [8000]}, "books"), {"categories": [8000], "content_kind": "ebook"})
        self.assertEqual(what({}, "music"), {"content_kind": "music"})
        self.assertEqual(what({"categories": [3000]}, "all"), {"categories": [3000]})  # ambiguous: Reelix is not told a kind
        self.assertEqual(what({"categories": [2000]}, "films"), {"categories": [2000]})  # never a kind for films or series
        self.assertEqual(what({}, "audiobooks"), {"content_kind": "audiobook"})  # DASH-835
        self.assertEqual(what({"categories": ["x", True, -1, 99999999]}, "all"), {})

    def test_the_kind_searched_for_is_sent_with_the_grab(self):
        answer = {"releases": [{"guid": "g", "title": "A Book", "indexer_id": 4, "download_url": "https://s.invalid/x", "categories": [3030]}]}
        with mock.patch.object(services, "_api", side_effect=lambda s, path, *a, **k: answer if path == "/indexers/search" else {"download_client": "q"}) as api:
            out = reelix_search.search(REELIX, "a book", "books")
            reelix_search.grab(REELIX, out["token"], 0)
        body = api.call_args.kwargs["body"]
        self.assertEqual((body["content_kind"], body["categories"]), ("audiobook", [3030]))

    def test_get_this_one_needs_a_live_token_and_a_link(self):
        out = reelix_search.search(REELIX, "dune")
        with self.assertRaises(ValueError):
            reelix_search.grab(REELIX, "not-a-token", 0)
        with self.assertRaises(ValueError):
            reelix_search.grab(REELIX, out["token"], 1)  # the site gave no link
        with self.assertRaises(ValueError):
            reelix_search.grab(REELIX, out["token"], 7)

    def test_only_a_few_searches_are_kept(self):
        tokens = [reelix_search.search(REELIX, f"dune {i}")["token"] for i in range(reelix_search.KEEP_AT_MOST + 2)]
        self.assertLessEqual(len(reelix_search._kept), reelix_search.KEEP_AT_MOST)
        with self.assertRaises(ValueError):
            reelix_search.grab(REELIX, tokens[0], 0)
        reelix_search.grab(REELIX, tokens[-1], 0)


if __name__ == "__main__":
    unittest.main()
