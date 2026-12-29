"""Downloads, Queue: the Category filter tells audiobooks from ebooks (DASH-937)."""

import unittest
from unittest import mock

from starboard import services

LINK = {"id": "reelix", "name": "Reelix", "type": "link", "url": "http://reelix:7979", "icon": "reelix", "api_key": "k1", "enabled": True}
BOOKS = {"id": "reelix-books", "name": "Reelix books", "type": "readarr", "url": "http://reelix:7979/readarr",
         "icon": "reelix", "api_key": "k1", "enabled": True}


def fake(service, path, params=None, method="GET", body=None, timeout=None):
    if path == "/queue" and service["type"] == "link":
        def row(i, did, kind, fmt=None):
            return {"id": i, "title": f"t{i}", "download_client": "NZBGet", "download_id": did, "state": "downloading",
                    "client_state": "downloading", "progress": 0.1, "media": {"kind": kind, "book_format": fmt, "title": f"t{i}"}}
        return {"items": [row(1, "a", "book", "audiobook"), row(2, "b", "book", "ebook"), row(3, "r", "radio_episode")]}
    if path == "/queue":
        return {"records": [{"id": 1, "title": "An audiobook", "downloadId": "a", "downloadClient": "NZBGet", "status": "downloading"},
                            {"id": 2, "title": "An ebook", "downloadId": "b", "downloadClient": "NZBGet", "status": "downloading"},
                            {"id": 3, "title": "Unknown to Reelix", "downloadId": "z", "downloadClient": "NZBGet", "status": "downloading"}]}
    raise AssertionError(path)


class QueueCategoryTest(unittest.TestCase):
    def setUp(self):
        services.forget()

    def test_audiobooks_ebooks_and_radio_are_told_apart(self):
        with mock.patch.object(services, "_api", fake):
            out = services.queue([LINK, BOOKS])
        by = {r["title"]: r.get("_category") for r in out["items"]}
        self.assertEqual(by["An audiobook"], "audiobook")
        self.assertEqual(by["An ebook"], "book")
        self.assertIsNone(by["Unknown to Reelix"])  # the page then uses the app's own category
        self.assertEqual([r["_category"] for r in out["items"] if r["service"] == "reelix"], ["radio"])
        self.assertFalse([r for r in out["items"] if "_categories" in r])

    def test_the_category_set_has_audiobooks(self):
        self.assertIn("audiobook", [c["id"] for c in services.category_list()])


if __name__ == "__main__":
    unittest.main()
