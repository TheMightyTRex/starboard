"""Adding a book whose Open Library record has no author (DASH-1036): a clear message, not a bare 502."""
import unittest
from unittest import mock

from starboard import library, services

REELIX = {"id": "reelix", "name": "Reelix", "type": "link", "url": "http://reelix:7700/api/v1", "api_key": "k"}


class NoAuthor(unittest.TestCase):
    def test_the_refusal_says_what_to_do(self):
        def fake(service, path, params=None, method="GET", body=None, timeout=None):
            if method == "POST":
                raise services.ServiceError("OL44190243W has no author on Open Library")
            return [{"id": 1, "name": "x", "path": "/b", "kind": ""}]
        with mock.patch.object(services, "_api", fake):
            with self.assertRaises(services.ServiceError) as caught:
                library.add("d", REELIX, "books", "olw:OL44190243W", {"formats": ["ebook"]})
        self.assertIn("another edition", str(caught.exception))
        self.assertNotIn("OL44190243W", str(caught.exception))

    def test_other_refusals_pass_through(self):
        def fake(service, path, params=None, method="GET", body=None, timeout=None):
            if method == "POST":
                raise services.ServiceError("book OL1W is already in the library")
            return [{"id": 1, "name": "x", "path": "/b", "kind": ""}]
        with mock.patch.object(services, "_api", fake):
            with self.assertRaises(services.ServiceError) as caught:
                library.add("d", REELIX, "books", "olw:OL1W", {"formats": ["ebook"]})
        self.assertIn("already in the library", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
