"""Where the VPN connects to (DASH-678): the card's place and plain states, the location list from Gluetun's own
server list, the quickest place by ping, and changing the place. Nothing here starts a container or pings a server."""
import json
import os
import pathlib
import tempfile
import threading
import unittest
from unittest import mock

from starboard import auth, containers, services, stack, terminal_setup, vpn_location
from starboard.server import make_server

WORDS = "correct horse battery"
VPN = {"provider": "privado", "type": "openvpn", "openvpn_user": "made-up-user", "openvpn_password": "made-up-pass", "countries": "", "cities": "Amsterdam"}


def rec(vpn, country, city, ip, region=""):
    return {"vpn": vpn, "country": country, "region": region, "city": city, "hostname": f"{city}-1", "ips": ["2001:db8::1", ip]}


LIST = [rec("openvpn", "Netherlands", "Amsterdam", "8.8.8.8"), rec("openvpn", "Netherlands", "Rotterdam", "8.8.4.4"),
        rec("openvpn", "Germany", "Berlin", "1.1.1.1"), rec("wireguard", "France", "Paris", "1.0.0.1"),
        rec("openvpn", "Bad, Name", "X", "9.9.9.9"), rec("openvpn", "Spain", "Madrid", "10.0.0.1")]


class Place(unittest.TestCase):
    def test_the_place_is_read_from_gluetuns_log_and_the_address_is_dropped(self):
        log = (b"2026-11-22T14:20:58Z INFO [ip getter] Public IP address is 203.0.113.9 (Netherlands, North Holland, Amsterdam - source: cloudflare)\n")
        raw = b"\x01\x00\x00\x00" + len(log).to_bytes(4, "big") + log
        containers._where.update(key=None)
        with mock.patch.object(containers, "docker", return_value=raw):
            place = containers.vpn_place(now=1000.0)
        self.assertEqual(place, {"country": "Netherlands", "region": "North Holland", "city": "Amsterdam"})
        self.assertNotIn("203.0.113.9", json.dumps(place))

    def test_the_log_is_read_once_a_minute(self):
        containers._where.update(key=None)
        with mock.patch.object(containers, "docker", return_value=b"") as d:
            containers.vpn_place(now=5000.0)
            containers.vpn_place(now=5030.0)
            self.assertEqual(d.call_count, 1)
            containers.vpn_place(now=5061.0)
            self.assertEqual(d.call_count, 2)

    def test_states_from_the_container(self):
        def state(**s):
            return mock.patch.object(containers, "docker", return_value={"State": s})
        containers._where.update(key=None, at=0.0)
        with state(Running=True, Status="running", Health={"Status": "starting"}), mock.patch.object(containers, "vpn_place", return_value={}):
            self.assertEqual(containers.vpn_from_container()["state"], "connecting")
        with state(Running=False, Status="exited"):
            self.assertEqual(containers.vpn_from_container()["state"], "disconnected")
        with state(Running=True, Status="running", Health={"Status": "healthy"}), mock.patch.object(containers, "vpn_place", return_value={"country": "Spain"}):
            v = containers.vpn_from_container()
        self.assertEqual((v["state"], v["country"]), ("connected", "Spain"))

    def test_states_from_the_control_server(self):
        def one(status, ip=None):
            def fake(service, path):
                if "status" in path:
                    return {"status": status}
                if "publicip" in path:
                    if ip is None:
                        raise services.ServiceError("no")
                    return ip
                return {}
            with mock.patch.object(services, "_gluetun", side_effect=fake):
                return services.vpn_one({"name": "Gluetun", "url": "http://x"})
        v = one("running", {"public_ip": "203.0.113.9", "country": "Spain", "region": "Madrid", "city": "Madrid"})
        self.assertEqual((v["state"], v["country"], v["city"]), ("connected", "Spain", "Madrid"))
        self.assertEqual(one("running")["state"], "connected")  # connected, place not known
        self.assertEqual(one("starting")["state"], "connecting")
        stopped = one("stopped", {"public_ip": "198.51.100.1", "country": "Home"})
        self.assertEqual(stopped["state"], "disconnected")
        self.assertNotIn("country", stopped)  # the home address is not a VPN place
        self.assertEqual(one("")["state"], "unknown")


class List(unittest.TestCase):
    def setUp(self):
        vpn_location._cache.update(key=None)
        self.run_ = lambda container, cmd: "log line\n" + json.dumps(LIST)

    def test_places_for_the_connection_type_only_from_the_list(self):
        v = vpn_location.load("privado", "openvpn", run=self.run_)
        names = [(o["group"], o["city"]) for o in v["options"]]
        self.assertIn(("Netherlands", ""), names)
        self.assertIn(("Netherlands", "Amsterdam"), names)
        self.assertNotIn(("France", ""), names)  # WireGuard only
        self.assertFalse([n for n in names if "," in n[0]])  # a name with a comma would split in Gluetun
        self.assertEqual(v["groups"], "country")

    def test_the_list_is_asked_once_an_hour(self):
        run = mock.Mock(side_effect=self.run_)
        vpn_location.load("privado", "openvpn", now=10.0, run=run)
        vpn_location.load("privado", "openvpn", now=20.0, run=run)
        self.assertEqual(run.call_count, 1)
        vpn_location.load("privado", "openvpn", now=10.0 + 3601, run=run)
        self.assertEqual(run.call_count, 2)

    def test_reasons_when_there_is_no_list(self):
        for provider in ("custom", ""):
            with self.assertRaises(vpn_location.LocationError):
                vpn_location.load(provider, "openvpn", run=self.run_)
        with self.assertRaises(vpn_location.LocationError):
            vpn_location.load("privado", "openvpn", run=mock.Mock(side_effect=containers.DockerError("no")))
        with self.assertRaises(vpn_location.LocationError):
            vpn_location.load("privado", "openvpn", run=lambda *a: "not json")

    def test_a_provider_with_regions_and_no_countries(self):
        data = [{"vpn": "openvpn", "region": "US East", "city": "Dallas", "ips": ["8.8.8.8"]}, {"vpn": "openvpn", "region": "UK", "ips": ["1.1.1.1"]}]
        v = vpn_location._distil(data, "openvpn")
        self.assertEqual(v["groups"], "region")
        self.assertEqual(vpn_location.env_for(v, "US East", "Dallas"), {"countries": "", "regions": "US East", "cities": "Dallas"})

    def test_the_place_is_only_one_kind_so_nothing_old_stays(self):
        v = vpn_location._distil(LIST, "openvpn")
        self.assertEqual(vpn_location.env_for(v, "Germany", ""), {"countries": "Germany", "regions": "", "cities": ""})
        self.assertEqual(vpn_location.env_for(v, "Netherlands", "Rotterdam"), {"countries": "Netherlands", "regions": "", "cities": "Rotterdam"})
        self.assertIsNone(vpn_location.find(v, "Netherlands", "Paris"))
        self.assertTrue(vpn_location.find(v, "netherlands", "amsterdam"))  # Gluetun does not mind case

    def test_the_saved_place_in_words(self):
        self.assertEqual(vpn_location.current({"cities": "Amsterdam"}), {"group": "", "city": "Amsterdam"})
        self.assertIsNone(vpn_location.current({"countries": "Spain,France"}))
        self.assertEqual(vpn_location.describe({"countries": "Netherlands", "cities": "Amsterdam"}), "Amsterdam, Netherlands")


class Possible(unittest.TestCase):
    def test_only_a_provider_with_a_list_docker_and_a_running_gluetun(self):
        run = {"State": {"Running": True}}
        with mock.patch.object(containers, "available", return_value=True), mock.patch.object(containers, "docker", return_value=run):
            self.assertTrue(vpn_location.possible("privado"))
            self.assertFalse(vpn_location.possible("custom"))
            self.assertFalse(vpn_location.possible(""))
        with mock.patch.object(containers, "available", return_value=True), mock.patch.object(containers, "docker", return_value={"State": {"Running": False}}):
            self.assertFalse(vpn_location.possible("privado"))
        with mock.patch.object(containers, "available", return_value=True), mock.patch.object(containers, "docker", side_effect=containers.DockerError("no")):
            self.assertFalse(vpn_location.possible("privado"))
        with mock.patch.object(containers, "available", return_value=False):
            self.assertFalse(vpn_location.possible("privado"))


class Best(unittest.TestCase):
    def test_the_quickest_cities_of_the_quickest_countries(self):
        v = vpn_location._distil(LIST, "openvpn")
        times = {"8.8.8.8": 12.0, "8.8.4.4": 9.0, "1.1.1.1": 30.0}
        ask = []

        def ping(ip):
            ask.append(ip)
            return times.get(ip)
        out = vpn_location.best(v, ping=ping)
        self.assertEqual((out["best"][0]["city"], out["best"][0]["ms"]), ("Rotterdam", 9.0))
        self.assertEqual(out["best"][-1]["group"], "Germany")
        self.assertEqual([o["city"] for o in out["best"]], ["Rotterdam", "Amsterdam", "Berlin"])  # no whole country beside its cities
        self.assertNotIn("10.0.0.1", ask)  # a private address is never asked
        self.assertLessEqual(len(set(ask)), len(v["ips"]))

    def test_nothing_answers(self):
        v = vpn_location._distil(LIST, "openvpn")
        out = vpn_location.best(v, ping=lambda ip: None)
        self.assertEqual((out["answered"], out["best"]), (0, []))

    def test_only_global_addresses_are_kept(self):
        self.assertEqual(vpn_location._public_v4("10.0.0.1"), "")
        self.assertEqual(vpn_location._public_v4("127.0.0.1"), "")
        self.assertEqual(vpn_location._public_v4("2001:db8::1"), "")
        self.assertEqual(vpn_location._public_v4("8.8.8.8"), "8.8.8.8")


class Routes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        auth.ITERATIONS = 1000
        for k, v in {"STARBOARD_HISTORY": "0", "STARBOARD_SCHEDULE": "0", "STARBOARD_WATCH": "0", "STARBOARD_JOBS": "0",
                     "STARBOARD_DOCKER": "/nonexistent/docker.sock"}.items():
            os.environ[k] = v
        vpn_location._cache.update(key=None)
        for p in (mock.patch("starboard.server.discovery.search", return_value={"items": []}),
                  mock.patch("starboard.stack.can_download", return_value=True),
                  mock.patch("starboard.stack._port_free", return_value=True),
                  mock.patch("starboard.server.containers.available", return_value=True),
                  mock.patch("starboard.vpn_location.containers.exec_output", side_effect=lambda c, cmd, **k: json.dumps(LIST)),
                  mock.patch("starboard.server.Handler.start_stack", side_effect=ValueError("no docker in tests"))):
            p.start()
            self.addCleanup(p.stop)
        self.server, self.app = make_server("127.0.0.1", 0, self.tmp.name)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.api = terminal_setup.Api(self.server.server_address[1])
        self.api.call("POST", "/api/setup", {"token": self.app.setup_token, "password": WORDS})
        stack._job.clear()
        basics = {"apps": ["qbittorrent", "gluetun"], "config_dir": "/srv/c", "data_dir": "/srv/m", "puid": 1000, "pgid": 1000,
                  "tz": "Europe/London", "vpn": VPN}
        stack.write(self.tmp.name, stack.build(basics))

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def env(self):
        return (pathlib.Path(stack.folder(self.tmp.name)) / ".env").read_text()

    def test_the_list_and_the_place_now(self):
        r = self.api.call("GET", "/api/downloads/vpn/locations")
        self.assertTrue(r["supported"])
        self.assertEqual((r["provider"], r["now"], r["groups"]), ("privado", "Amsterdam", "country"))
        self.assertEqual(r["selected"], {"group": "Netherlands", "city": "Amsterdam"})  # an older set-up saved the city alone
        self.assertNotIn("openvpn_password", json.dumps(r))
        self.assertNotIn("made-up-pass", json.dumps(r))
        self.assertIn("SERVER_CITIES=Amsterdam", self.env())

    def test_the_settings_say_whether_to_draw_the_block(self):
        with mock.patch("starboard.vpn_location.possible", return_value=True):
            self.assertTrue(self.api.call("GET", "/api/downloads/settings")["vpn"]["location"])
        with mock.patch("starboard.vpn_location.possible", return_value=False):
            self.assertFalse(self.api.call("GET", "/api/downloads/settings")["vpn"]["location"])

    def test_without_docker_the_reason_is_said(self):
        with mock.patch("starboard.server.containers.available", return_value=False):
            r = self.api.call("GET", "/api/downloads/vpn/locations")
        self.assertFalse(r["supported"])
        self.assertIn("Docker", r["reason"])

    def test_changing_the_place_needs_the_password_and_the_warning_understood(self):
        for body in ({"password": WORDS, "group": "Germany", "city": ""}, {"password": "wrong", "understood": True, "group": "Germany", "city": ""}):
            with self.assertRaises(terminal_setup.Problem):
                self.api.call("POST", "/api/downloads/vpn/location", body)
        self.assertIn("SERVER_CITIES=Amsterdam", self.env())  # nothing written

    def test_only_a_place_from_the_list(self):
        with self.assertRaises(terminal_setup.Problem) as e:
            self.api.call("POST", "/api/downloads/vpn/location", {"password": WORDS, "understood": True, "group": "Atlantis", "city": ""})
        self.assertIn("from the list", str(e.exception))
        with self.assertRaises(terminal_setup.Problem):
            self.api.call("POST", "/api/downloads/vpn/location", {"password": WORDS, "understood": True, "group": "Germany", "city": "Paris"})

    def test_changing_the_place_writes_one_kind_and_keeps_the_secrets(self):
        r = self.api.call("POST", "/api/downloads/vpn/location", {"password": WORDS, "understood": True, "group": "Netherlands", "city": "Rotterdam"})
        self.assertIn("--start-apps", r["command"])
        env = self.env()
        self.assertIn("SERVER_COUNTRIES=Netherlands", env)
        self.assertIn("SERVER_CITIES=Rotterdam", env)
        self.assertIn("OPENVPN_PASSWORD=made-up-pass", env)
        self.assertIn("SERVER_CITIES", (pathlib.Path(stack.folder(self.tmp.name)) / "compose.yaml").read_text())
        r = self.api.call("GET", "/api/downloads/vpn/locations")
        self.assertEqual((r["now"], r["selected"]), ("Rotterdam, Netherlands", {"group": "Netherlands", "city": "Rotterdam"}))
        self.api.call("POST", "/api/downloads/vpn/location", {"password": WORDS, "understood": True, "group": "Germany", "city": ""})
        self.assertNotIn("Rotterdam", self.env())

    def test_the_old_form_keeps_the_city_unless_the_country_changes(self):
        self.api.call("POST", "/api/downloads/vpn", {"password": WORDS, "vpn": {"countries": ""}})
        self.assertIn("SERVER_CITIES=Amsterdam", self.env())
        self.api.call("POST", "/api/downloads/vpn", {"password": WORDS, "vpn": {"countries": "Spain"}})
        self.assertIn("SERVER_COUNTRIES=Spain", self.env())
        self.assertNotIn("Amsterdam", self.env())

    def test_the_best_search(self):
        with mock.patch("starboard.vpn_location.rtt", side_effect=lambda ip, timeout=1.0: {"8.8.8.8": 20.0}.get(ip)):
            r = self.api.call("POST", "/api/downloads/vpn/best", {})
        self.assertTrue(r["measured"])
        self.assertEqual(r["best"][0]["group"], "Netherlands")

    def test_the_best_search_when_this_computer_cannot_ping(self):
        with mock.patch("starboard.vpn_location.rtt", side_effect=PermissionError("no")):
            r = self.api.call("POST", "/api/downloads/vpn/best", {})
        self.assertFalse(r["measured"])
        self.assertIn("does not let Starboard", r["reason"])


if __name__ == "__main__":
    unittest.main()
