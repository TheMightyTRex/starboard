"""Poster pictures are fetched only from public image sites (CodeQL #91, full server-side request forgery)."""

import socket
import tempfile
import unittest
from unittest import mock

from starboard import library, plugin_fetch


def answers(*ips):
    return lambda host, port, type=0: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port)) for ip in ips]


class Destination(unittest.TestCase):
    def test_an_image_site_with_public_addresses_is_fetched_with_the_listed_name(self):
        with mock.patch("socket.getaddrinfo", answers("151.101.0.1")):
            self.assertEqual(library.image_url("https://IMAGE.tmdb.org/t/p/w342/a.jpg?x=1"),
                             "https://image.tmdb.org/t/p/w342/a.jpg?x=1")
            self.assertEqual(library.image_url("https://covers.example.org/a.jpg", ("covers.example.org",)),
                             "https://covers.example.org/a.jpg")

    def test_hostile_addresses_are_refused(self):
        hosts = ("169.254.169.254", "localhost", "metadata.google.internal", "nas.local", "10.0.0.5", "[::1]")
        with mock.patch("socket.getaddrinfo", answers("151.101.0.1")):
            for url in ("http://image.tmdb.org/a.jpg", "https://image.tmdb.org:8080/a.jpg",
                        "https://user:pw@image.tmdb.org/a.jpg", "https://image.tmdb.org/../admin",
                        "https://169.254.169.254/latest/meta-data/", "https://localhost/a.jpg",
                        "https://metadata.google.internal/computeMetadata/v1/", "https://nas.local/a.jpg",
                        "https://10.0.0.5/a.jpg", "https://[::1]/a.jpg", "https://evil.example.com/a.jpg",
                        "file:///etc/passwd", "gopher://image.tmdb.org/a.jpg"):
                self.assertIsNone(library.image_url(url, hosts), url)

    def test_a_listed_name_that_points_inside_is_refused(self):
        for ips in (("169.254.169.254",), ("127.0.0.1",), ("192.168.1.10",), ("151.101.0.1", "10.0.0.1"),
                    ("::ffff:169.254.169.254",), ("fd00::1",)):
            with mock.patch("socket.getaddrinfo", answers(*ips)):
                self.assertIsNone(library.image_url("https://image.tmdb.org/a.jpg"), ips)
                self.assertIsNone(library.image_url("https://covers.example.org/a.jpg", ("covers.example.org",)), ips)

    def test_a_name_that_does_not_look_up_is_busy_not_missing(self):
        def gone(*a, **k):
            raise socket.gaierror("no name")
        with mock.patch("socket.getaddrinfo", gone), self.assertRaises(plugin_fetch.Failed):
            library.image_url("https://image.tmdb.org/a.jpg")

    def test_poster_never_opens_a_hostile_address(self):
        opened = []
        with tempfile.TemporaryDirectory() as d, mock.patch("socket.getaddrinfo", answers("169.254.169.254")), \
                mock.patch.object(library._image_opener, "open", lambda req, timeout=0: opened.append(req.full_url)):
            self.assertIsNone(library.poster(d, "https://image.tmdb.org/t/p/w500/a.jpg"))
            self.assertIsNone(library.poster(d, "https://169.254.169.254/latest/meta-data/", hosts=("169.254.169.254",)))
            self.assertIsNone(library.poster(d, "https://localhost/a.jpg", hosts=("localhost",)))
        self.assertEqual(opened, [])

    def test_a_redirect_to_an_inside_address_is_not_followed(self):
        h = library._ImagesOnly()
        with mock.patch("socket.getaddrinfo", answers("10.0.0.1")):
            self.assertIsNone(h.redirect_request(mock.Mock(), None, 302, "", {}, "https://ia800.archive.org/a.jpg"))


if __name__ == "__main__":
    unittest.main()
