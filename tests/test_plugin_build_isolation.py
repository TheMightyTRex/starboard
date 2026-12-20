"""Security tests for a plug-in build from a zip: its hard disk limit and tidying (issue #558) and its network, none by
default and only Starboard's checked proxy when it asks for the internet (issue #559)."""
import json
import os
import socket
import tempfile
import unittest
import urllib.parse
from unittest import mock

from starboard import build_proxy, plugin_zip, plugins
from tests.test_plugin_api_115 import DOCKERFILE, built, make_zip


def asks_internet(version="0.9.2"):
    m = built(version)
    m["containers"][0]["build_network"] = "internet"
    return m


class FakeDocker:
    """Docker's API as the build sees it: the /build stream, and every other call recorded."""

    def __init__(self, stream, sizes=None, image_size=1000):
        self.stream, self.sizes, self.image_size = stream, dict(sizes or {}), image_size
        self.calls, self.sent = [], {}

    def conn(self):
        fake = self

        class Resp:
            status = 200

            def read(self, n=-1):
                return b""

            def readline(self, n=-1):
                return json.dumps(fake.stream.pop(0)).encode() + b"\n" if fake.stream else b""

        class Conn:
            def __init__(self, timeout):
                pass

            def request(self, method, path, body=None, headers=None):
                fake.sent.update(path=path)

            def getresponse(self):
                return Resp()

            def close(self):
                fake.sent["closed"] = True
        return Conn

    def __call__(self, method, path, body=None, raw=False, timeout=30, **kw):
        self.calls.append((method, path, body))
        if path.startswith("/containers/create"):
            return {"Id": "proxyid"}
        if method == "GET" and path.startswith("/networks/"):
            return {"IPAM": {"Config": [] if getattr(self, "no_subnet", False) else
                             [{"Subnet": "fd00:1::/64"}, {"Subnet": "172.30.0.0/16"}]}}
        if path == "/containers/proxyid/json":
            return {"NetworkSettings": {"Networks": {body_net: {"IPAddress": "172.30.0.2"} for body_net in self.nets()}}}
        if "/logs" in path:
            return b"ready on 3128\nallowed dl-cdn.alpinelinux.org:443\nrefused 192.168.1.10:80: it is private\n"
        if "json?size=1" in path:
            cid = path.split("/")[2]
            return {"SizeRw": self.sizes.get(cid, 0)}
        if path.startswith("/images/local"):
            return {"Size": self.image_size}
        return {}

    def nets(self):
        return [b["Name"] for m, p, b in self.calls if p == "/networks/create"]

    def query(self):
        return urllib.parse.parse_qs(urllib.parse.urlparse(self.sent["path"]).query)


class Base(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.mkdtemp()
        self.zip = make_zip(os.path.join(self.data, "p.zip"), {"starboard-plugin.json": json.dumps(built()), "Dockerfile": DOCKERFILE})

    def run_build(self, fake, manifest=None, own="starboard:local"):
        with mock.patch("starboard.containers._UnixConnection", fake.conn()), mock.patch("starboard.containers.docker", fake), \
                mock.patch("starboard.plugins_admin.own_image", return_value=own), mock.patch("starboard.logs.event") as ev:
            try:
                return plugin_zip.build(self.data, "on-demand", manifest or built(), self.zip), ev
            finally:
                self.events = ev


class DiskLimit(Base):
    """Issue #558: a build cannot write past its limit, and what a failed build made is removed."""

    def test_a_runaway_step_is_killed_and_tidied(self):
        big = plugin_zip.BUILD_DISK_MB * 1024 * 1024 + 1
        fake = FakeDocker([{"stream": "Step 1/3 : FROM alpine\n"}, {"stream": " ---> aaaaaaaaaaaa\n"},
                           {"stream": "Step 2/3 : RUN dd if=/dev/zero of=/big\n"}, {"stream": " ---> Running in bbbbbbbbbbbb\n"},
                           {"stream": "still writing\n"}], sizes={"bbbbbbbbbbbb": big})
        with self.assertRaisesRegex(plugin_zip.BuildFailed, "more than 6 GB"):
            self.run_build(fake)
        calls = [(m, p) for m, p, _ in fake.calls]
        self.assertIn(("POST", "/containers/bbbbbbbbbbbb/kill"), calls)
        self.assertIn(("DELETE", "/containers/bbbbbbbbbbbb?force=1"), calls)
        self.assertIn(("DELETE", "/images/aaaaaaaaaaaa"), calls)
        self.assertEqual(os.listdir(plugin_zip.uploads(self.data)), [])

    def test_finished_steps_count_towards_the_limit(self):
        half = plugin_zip.BUILD_DISK_MB * 1024 * 1024 // 2 + 10
        fake = FakeDocker([{"stream": " ---> Running in cccccccccccc\n"}, {"stream": "Removing intermediate container cccccccccccc\n"},
                           {"stream": " ---> dddddddddddd\n"}, {"stream": " ---> Running in eeeeeeeeeeee\n"},
                           {"stream": "writing\n"}], sizes={"cccccccccccc": half, "eeeeeeeeeeee": half})
        with self.assertRaisesRegex(plugin_zip.BuildFailed, "more than 6 GB"):
            self.run_build(fake)

    def test_a_failed_build_removes_its_layers_but_a_good_one_keeps_them(self):
        fake = FakeDocker([{"stream": " ---> ffffffffffff\n"}, {"error": "The command returned a non-zero code: 1"}])
        with self.assertRaisesRegex(plugin_zip.BuildFailed, "non-zero"):
            self.run_build(fake)
        self.assertIn(("DELETE", "/images/ffffffffffff", None), fake.calls)
        good = FakeDocker([{"stream": " ---> ffffffffffff\n"}, {"stream": "Successfully built ffffffffffff\n"}])
        self.run_build(good)
        self.assertNotIn(("DELETE", "/images/ffffffffffff", None), good.calls)

    def test_a_full_disk_says_so_in_plain_words(self):
        fake = FakeDocker([{"error": "write /big: no space left on device"}])
        with self.assertRaisesRegex(plugin_zip.BuildFailed, "ran out of disk space"):
            self.run_build(fake)

    def test_a_build_out_of_time_is_tidied(self):
        fake = FakeDocker([{"stream": " ---> 111111111111\n"}] * 3)
        with mock.patch("starboard.containers._UnixConnection", fake.conn()), mock.patch("starboard.containers.docker", fake):
            with self.assertRaisesRegex(plugin_zip.BuildFailed, "took longer"):
                plugin_zip.build(self.data, "on-demand", built(), self.zip, deadline_seconds=-1)
        self.assertTrue(fake.sent["closed"])


class Network(Base):
    """Issue #559: no network by default; the internet only through the checked proxy, and only when asked."""

    def test_by_default_the_build_has_no_network(self):
        fake = FakeDocker([{"stream": "Successfully built 1\n"}])
        self.run_build(fake)
        q = fake.query()
        self.assertEqual(q["networkmode"], ["none"])
        self.assertNotIn("buildargs", q)
        self.assertEqual(fake.nets(), [])  # no network or proxy made

    def test_asking_for_the_internet_uses_an_internal_network_and_the_proxy(self):
        fake = FakeDocker([{"stream": "Successfully built 1\n"}])
        self.run_build(fake, asks_internet())
        net = fake.nets()[0]
        create = next(b for m, p, b in fake.calls if p == "/networks/create")
        self.assertTrue(create["Internal"])  # no route out
        self.assertEqual(create["Options"], {"com.docker.network.bridge.inhibit_ipv4": "true"})  # no way to this computer
        q = fake.query()
        self.assertEqual(q["networkmode"], [net])
        args = json.loads(q["buildargs"][0])
        self.assertEqual(args["HTTPS_PROXY"], "http://172.30.0.2:3128")
        self.assertEqual(set(args), {"HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "NO_PROXY", "no_proxy"})
        proxy = next(b for m, p, b in fake.calls if p.startswith("/containers/create"))
        host = proxy["HostConfig"]
        self.assertEqual(host["CapDrop"], ["ALL"])
        self.assertTrue(host["ReadonlyRootfs"])
        self.assertNotIn("Binds", host)  # no socket, no folders
        self.assertEqual(proxy["Entrypoint"], ["python", "-m", "starboard.build_proxy"])
        self.assertEqual(proxy["Cmd"], ["3128", "172.30.0.0/16"])  # listens only on the build network (CodeQL #93)
        calls = [(m, p) for m, p, _ in fake.calls]
        self.assertIn(("DELETE", "/containers/proxyid?force=1"), calls)  # removed after
        self.assertIn(("DELETE", f"/networks/{net}"), calls)
        logged = " ".join(str(c) for c in self.events.call_args_list)
        self.assertIn("dl-cdn.alpinelinux.org:443", logged)
        self.assertIn("refused 192.168.1.10", logged)

    def test_a_build_network_without_an_address_range_starts_no_proxy(self):
        fake = FakeDocker([{"stream": "Successfully built 1\n"}])
        fake.no_subnet = True
        with self.assertRaises(plugin_zip.BuildFailed):
            self.run_build(fake, asks_internet())
        self.assertFalse([p for m, p, b in fake.calls if p.startswith("/containers/create")])
        self.assertIn(("DELETE", f"/networks/{fake.nets()[0]}"), [(m, p) for m, p, _ in fake.calls])

    def test_the_proxy_and_network_go_when_the_build_fails(self):
        fake = FakeDocker([{"error": "boom"}])
        with self.assertRaises(plugin_zip.BuildFailed):
            self.run_build(fake, asks_internet())
        calls = [(m, p) for m, p, _ in fake.calls]
        self.assertIn(("DELETE", "/containers/proxyid?force=1"), calls)
        self.assertIn(("DELETE", f"/networks/{fake.nets()[0]}"), calls)

    def test_without_its_own_image_the_internet_build_stops_before_it_starts(self):
        fake = FakeDocker([{"stream": "Successfully built 1\n"}])
        with self.assertRaisesRegex(plugin_zip.BuildFailed, "checked proxy"):
            self.run_build(fake, asks_internet(), own=None)
        self.assertNotIn("path", fake.sent)

    def test_the_field_is_checked_and_the_warning_says_which(self):
        self.assertEqual(plugins.check(asks_internet(), dev=True), [])
        bad = asks_internet()
        bad["containers"][0]["build_network"] = "host"
        self.assertTrue(any("build_network" in p for p in plugins.check(bad, dev=True)))
        not_built = plugins.check({**built(), "containers": [{**built()["containers"][0], "build": None, "build_network": "internet"}]}, dev=True)
        self.assertTrue(any("build_network" in p for p in not_built))
        self.assertIn("has no network at all", plugin_zip.build_words(built()))
        words = plugin_zip.build_words(asks_internet())
        self.assertIn("checked proxy", words)
        self.assertIn("home network", words)


class Proxy(unittest.TestCase):
    """The checked proxy refuses everything but public addresses on ports 80 and 443."""

    def lookup(self, *answers):
        return lambda host, port, type=None: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, port)) for a in answers]

    def test_only_public_addresses(self):
        for bad in ("127.0.0.1", "10.0.0.5", "192.168.1.1", "172.17.0.1", "169.254.169.254", "100.64.0.1", "::1",
                    "fe80::1", "fd00::1", "0.0.0.0", "224.0.0.1", "::ffff:192.168.1.1"):
            self.assertFalse(build_proxy.public(bad), bad)
        for good in ("151.101.2.132", "2a04:4e42::644"):
            self.assertTrue(build_proxy.public(good), good)

    def test_a_name_with_one_inside_answer_is_refused(self):
        self.assertEqual(build_proxy.resolve("x.example", 443, self.lookup("151.101.2.132", "192.168.1.5"))[0], None)
        self.assertEqual(build_proxy.resolve("x.example", 443, self.lookup("151.101.2.132"))[0], ["151.101.2.132"])
        self.assertIn("80 or 443", build_proxy.resolve("x.example", 22, self.lookup("151.101.2.132"))[1])

    def test_the_proxy_listens_only_on_the_build_network(self):
        self.assertEqual(build_proxy.own_address("172.30.0.0/16", lambda d: "172.30.0.2"), "172.30.0.2")
        # hostile or broken cases: never fall back to every network
        for subnet, mine in (("", "172.30.0.2"), ("0.0.0.0/0", "172.17.0.5"), ("172.30.0.0/16", "172.17.0.5"),
                             ("172.30.0.0/16", "0.0.0.0"), ("8.8.8.0/24", "8.8.8.2"), ("fd00::/64", "fd00::2"),
                             ("junk", "172.30.0.2"), ("172.30.0.0/16", "172.30.0.0")):
            self.assertIsNone(build_proxy.own_address(subnet, lambda d, m=mine: m), (subnet, mine))

        def gone(d):
            raise OSError("no route")
        self.assertIsNone(build_proxy.own_address("172.30.0.0/16", gone))
        with mock.patch("socket.socket") as sock, mock.patch("builtins.print"), self.assertRaises(SystemExit):
            build_proxy.serve(3128, "")
        sock.assert_not_called()  # no socket at all, so nothing listens on 0.0.0.0

    def test_the_real_address_lookup_finds_loopback_inside_its_range(self):
        self.assertEqual(build_proxy.own_address("127.0.0.0/8"), None)  # loopback is not private build space
        self.assertEqual(build_proxy.own_address("10.255.255.0/24"), None)  # a network this computer is not on

    def test_requests_are_read_carefully(self):
        self.assertEqual(build_proxy.target("CONNECT pypi.org:443 HTTP/1.1"), ("CONNECT", "pypi.org", 443, None))
        self.assertEqual(build_proxy.target("GET http://deb.debian.org/debian/x?y=1 HTTP/1.1"),
                         ("GET", "deb.debian.org", 80, "GET /debian/x?y=1 HTTP/1.1"))
        for junk in ("GET /local HTTP/1.1", "GET http://user:pw@x/ HTTP/1.1", "CONNECT nohost HTTP/1.1", "rubbish",
                     "GET ftp://x/ HTTP/1.1"):
            self.assertIsNone(build_proxy.target(junk), junk)

    def test_a_refused_host_gets_403_and_a_line(self):
        a, b = socket.socketpair()
        said = []
        a.sendall(b"CONNECT 169.254.169.254:80 HTTP/1.1\r\nHost: x\r\n\r\n")
        build_proxy.handle(b, said.append, lookup=self.lookup("169.254.169.254"))
        self.assertIn(b"403", a.recv(100))
        self.assertTrue(said[0].startswith("refused 169.254.169.254:80"))
        a.close()

    def test_an_allowed_host_connects_to_the_checked_address(self):
        a, b = socket.socketpair()
        up_a, up_b = socket.socketpair()
        got = {}

        def connect(addr, timeout=None):
            got["addr"] = addr
            return up_a
        a.sendall(b"CONNECT pypi.org:443 HTTP/1.1\r\n\r\n")
        a.shutdown(socket.SHUT_WR)
        build_proxy.handle(b, lambda m: None, connect=connect, lookup=self.lookup("151.101.0.223"))
        self.assertEqual(got["addr"], ("151.101.0.223", 443))
        self.assertIn(b"200 Connection established", a.recv(100))
        up_b.close()
        a.close()


if __name__ == "__main__":
    unittest.main()
