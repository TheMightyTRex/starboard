"""Reelix's admin settings from Starboard (DASH-154 to 156 with DASH-133), against tests/reelix_stand_in.py: sign in for
one change and out again, nothing kept, forms checked against the schema, sites to search added only when chosen,
searches through the VPN, and Jellyfin and Audiobookshelf connected with the keys Starboard has."""
import http.client
import json
import os
import tempfile
import threading
import time
import unittest
from unittest import mock

from starboard import auth, reelix_admin, reelix_sites, reelix_setup, stack
from starboard.server import make_server
from tests.reelix_stand_in import StandIn, serve

PASSWORD = "reelix-admin-password"


class StandInTest(unittest.TestCase):
    def setUp(self):
        self.state = StandIn(password=PASSWORD)
        self.server, self.base = serve(self.state)
        reelix_admin.forget_catalogues()
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def stack_with(self, *apps):
        os.makedirs(stack.folder(self.tmp.name), exist_ok=True)
        with open(os.path.join(stack.folder(self.tmp.name), "compose.yaml"), "w") as f:
            f.write("services:\n" + "".join(f"  {a}:\n    container_name: {a}\n" for a in apps))


class VisitTest(StandInTest):
    def test_signs_in_for_one_change_then_out_and_keeps_nothing(self):
        visit = reelix_admin.Visit(self.base, PASSWORD)
        with visit as reelix:
            self.assertEqual(reelix.call("GET", "/settings/indexers")[0], 200)
            self.assertIsNone(visit.password)  # used once, then gone
        self.assertEqual((self.state.logins, self.state.logouts), (1, 1))
        self.assertEqual(self.state.sessions, set())
        self.assertIsNone(visit.session)

    def test_signs_out_even_when_the_change_fails(self):
        with self.assertRaises(ValueError):
            with reelix_admin.Visit(self.base, PASSWORD):
                raise ValueError("a change that failed")
        self.assertEqual(self.state.logouts, 1)

    def test_a_wrong_password_is_said_in_words(self):
        with self.assertRaises(reelix_admin.WrongPassword) as e:
            with reelix_admin.Visit(self.base, "not it"):
                pass
        self.assertIn("did not accept that password for its user admin", str(e.exception))
        with self.assertRaises(reelix_admin.WrongPassword):
            reelix_admin.Visit(self.base, "")

    def test_cookie_changes_carry_the_cross_site_header(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            reelix.call("PUT", "/settings/indexers", {"rss_interval_minutes": 30})  # the stand-in refuses one without it
        self.assertEqual(self.state.search["rss_interval_minutes"], 30)


class FormsTest(StandInTest):
    FIELDS = [{"name": "url", "label": "URL", "type": "url", "required": True},
              {"name": "api_key", "label": "API key", "type": "secret", "required": True},
              {"name": "on", "label": "On", "type": "bool"}, {"name": "n", "label": "Seeders", "type": "number"},
              {"name": "cats", "label": "Categories", "type": "list"},
              {"name": "sort", "label": "Sort", "type": "select", "options": [{"value": "time"}, {"value": "seeders"}]}]

    def test_only_schema_fields_each_as_its_kind(self):
        out = reelix_admin.clean_settings(self.FIELDS, {"url": "https://a.example/", "api_key": "k", "on": "true", "n": "3",
                                                        "cats": "2000, 5000", "sort": "seeders", "command": "rm -rf /"})
        self.assertEqual(out, {"url": "https://a.example/", "api_key": "k", "on": True, "n": 3, "cats": [2000, 5000], "sort": "seeders"})

    def test_problems_are_said_together(self):
        with self.assertRaises(ValueError) as e:
            reelix_admin.clean_settings(self.FIELDS, {"url": "ftp://x", "api_key": "", "n": "many", "sort": "size"})
        for words in ("enter an address starting http://", "API key is needed", "enter a number", "choose one of the choices"):
            self.assertIn(words, str(e.exception))

    def test_a_masked_or_empty_secret_keeps_the_saved_one_when_changing(self):
        out = reelix_admin.clean_settings(self.FIELDS, {"url": "https://a.example/", "api_key": "********"}, editing=True)
        self.assertNotIn("api_key", out)
        out = reelix_admin.clean_settings(self.FIELDS, {"url": "https://a.example/", "api_key": ""}, editing=True)
        self.assertNotIn("api_key", out)

    def test_catalogue_is_slim_kept_a_while_and_one_schema_has_its_fields(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            first = reelix_admin.catalogue(reelix, "indexers", self.base)
            reelix_admin.catalogue(reelix, "indexers", self.base)
            self.assertEqual(self.state.calls.count(("GET", "/indexers/schema")), 1)  # the second came from the cache
            self.assertNotIn("fields", first[0])
            self.assertEqual(first[0]["source"], "builtin")  # Torznab and Newznab first
            one = reelix_admin.schema_of(reelix, "indexers", "definition:1337x")
            self.assertEqual(one["fields"][0]["name"], "base_url")
            with self.assertRaises(ValueError):
                reelix_admin.schema_of(reelix, "indexers", "definition:nothing")
            media = reelix_admin.catalogue(reelix, "mediaservers", self.base)
            self.assertIn("fields", media[0])  # short lists come with their fields

    def test_turn_off_a_dead_indexer_keeps_its_secret(self):
        # Turn off on a Not working indexer (DASH-780) saves the list's own masked settings with enabled false.
        site = self.state.add("indexers", "torznab", "Dead", {"base_url": "https://dead.example/api", "api_key": "abc"})
        site["status"]["failure_count"] = 412
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            listed = reelix_admin.listing(reelix, "indexers")["items"][0]
            self.assertEqual(listed["status"]["failure_count"], 412)
            reelix_admin.save(reelix, "indexers", {"id": listed["id"], "implementation": listed["implementation"], "name": listed["name"],
                                                   "enabled": False, "priority": listed["priority"], "settings": listed["settings"]})
        self.assertFalse(self.state.items["indexers"][0]["enabled"])
        self.assertEqual(self.state.items["indexers"][0]["settings"]["api_key"], "abc")

    def test_test_save_change_and_remove(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            item = {"implementation": "torznab", "name": "Mine", "settings": {"base_url": "https://mine.example/api", "api_key": "abc"}}
            self.assertTrue(reelix_admin.test(reelix, "indexers", item)["ok"])
            self.assertFalse(reelix_admin.test(reelix, "indexers", {**item, "settings": {"base_url": "https://fails.example/"}})["ok"])
            saved = reelix_admin.save(reelix, "indexers", item)
            self.assertEqual(saved["settings"]["api_key"], "********")
            changed = reelix_admin.save(reelix, "indexers", {**item, "id": saved["id"], "name": "Mine again",
                                                             "settings": {**saved["settings"], "categories": "2000"}})
            self.assertEqual(changed["name"], "Mine again")
            self.assertEqual(self.state.items["indexers"][0]["settings"]["api_key"], "abc")  # the saved secret stayed
            reelix_admin.remove(reelix, "indexers", saved["id"])
            self.assertEqual(self.state.items["indexers"], [])

    def test_listing_brings_each_sites_state_and_results(self):
        self.state.add("indexers", "definition:yts", "YTS", {"base_url": "https://yts.example/"})
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            out = reelix_admin.listing(reelix, "indexers")
        self.assertEqual(out["items"][0]["stats"]["queries"], 13)
        self.assertEqual(out["definitions"]["loaded"], len(self.state.items) and out["definitions"]["loaded"])


class SitesTest(StandInTest):
    def test_nothing_is_added_unless_chosen(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertEqual(reelix_sites.add_sites(reelix, reelix_sites.clean_choice({})), [])
        self.assertNotIn(("GET", "/indexers/schema"), self.state.calls)

    def test_chosen_sites_and_your_own_address_are_added_once(self):
        choice = reelix_sites.clean_choice({"builtin": ["definition:1337x", "definition:eztv", "definition:1337x"],
                                            "own": [{"kind": "newznab", "url": "https://usenet.example/api", "api_key": "k1"}]})
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            done = reelix_sites.add_sites(reelix, choice)
            again = reelix_sites.add_sites(reelix, choice)
        self.assertEqual(done, ["Added 1337x", "Added EZTV", "Added usenet.example"])
        self.assertEqual(again, [])
        added = {i["implementation"]: i for i in self.state.items["indexers"]}
        self.assertEqual(added["definition:1337x"]["settings"]["sort"], "time")  # the schema's defaults
        self.assertLessEqual({"base_url": "https://usenet.example/api", "api_key": "k1"}.items(), added["newznab"]["settings"].items())

    def test_a_site_reelix_no_longer_has_or_refuses_is_said(self):
        choice = reelix_sites.clean_choice({"builtin": ["definition:gone"], "own": [{"url": "http://blocked.example/"}]})
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            done = reelix_sites.add_sites(reelix, choice)
        self.assertIn("gone is not in this Reelix's list of sites", done[0])
        self.assertIn("Turn on Addresses on your network in Settings, Reelix, Indexers (sites to search)", done[1])

    def test_choices_are_checked(self):
        for bad in ({"builtin": ["rm -rf /"]}, {"own": [{"url": "file:///etc/passwd"}]}, {"own": [{"kind": "ftp", "url": "http://a/"}]}):
            with self.assertRaises(ValueError):
                reelix_sites.clean_choice(bad)
        self.assertEqual(reelix_sites.describe(reelix_sites.clean_choice({"builtin": ["definition:yts"],
                                                                          "own": [{"url": "https://idx.example/"}]})),
                         "YTS, idx.example (Torznab)")
        self.assertIn("None yet", reelix_sites.describe({}))

    def test_searches_through_the_vpn_and_back(self):
        self.stack_with("reelix", "gluetun", "flaresolverr")
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertFalse(reelix_sites.search_state(reelix, self.tmp.name)["through_vpn"])
            reelix_sites.set_vpn(reelix, self.tmp.name, True)
            state = reelix_sites.search_state(reelix, self.tmp.name)
            self.assertTrue(state["through_vpn"] and state["vpn_available"] and state["allow_private"])
            self.assertEqual(state["proxy"], "http://gluetun:8888")
            self.assertEqual(state["flaresolverr"], "http://gluetun:8191")
            reelix_sites.set_vpn(reelix, self.tmp.name, False)
            self.assertFalse(reelix_sites.search_state(reelix, self.tmp.name)["through_vpn"])

    def test_gluetun_runs_its_proxy_for_reelix(self):
        built = stack.build({"apps": ["reelix", "gluetun", "qbittorrent"], "config_dir": "/srv/c", "data_dir": "/srv/m",
                             "vpn": {"provider": "mullvad", "type": "wireguard", "wireguard_private_key": "x",
                                     "wireguard_addresses": "10.0.0.2/32"}})
        self.assertIn("HTTPPROXY: \"on\"", built["compose"].replace("HTTPPROXY: on", "HTTPPROXY: \"on\""))

    def test_the_set_ups_choice_is_kept_for_reelix_and_checked_first(self):
        choice = {"apps": ["reelix", "gluetun", "qbittorrent"], "config_dir": "/srv/c", "data_dir": "/srv/m",
                  "vpn": {"provider": "mullvad", "type": "wireguard", "wireguard_private_key": "x", "wireguard_addresses": "10.0.0.2/32"},
                  "sites": {"builtin": ["definition:yts"], "own": [{"url": "https://idx.example/", "api_key": "k"}]}}
        built = stack.build(choice)
        os.makedirs(stack.folder(self.tmp.name), exist_ok=True)
        stack.note_reelix(self.tmp.name, choice, built)
        info = reelix_setup.read_setup(self.tmp.name)
        self.assertTrue(info["vpn"])
        self.assertEqual(info["sites"]["builtin"], ["definition:yts"])
        self.assertEqual(oct(os.stat(reelix_setup.setup_file(self.tmp.name)).st_mode & 0o777), "0o600")  # it holds a key
        with self.assertRaises(ValueError):
            stack.build({**choice, "sites": {"own": [{"url": "not an address"}]}})


class MediaServersTest(StandInTest):
    SERVICES = [{"type": "jellyfin", "api_key": "jf-key", "url": "http://127.0.0.1:8096"},
                {"type": "audiobookshelf", "api_key": "abs-key", "url": "http://192.168.1.5:13378"}]

    def test_connected_with_the_keys_starboard_has(self):
        self.stack_with("reelix", "jellyfin")
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            done = reelix_sites.connect_media_servers(reelix, self.SERVICES, self.tmp.name)
            again = reelix_sites.connect_media_servers(reelix, self.SERVICES, self.tmp.name)
        self.assertEqual(done, ["Connected Reelix to Jellyfin", "Connected Reelix to Audiobookshelf"])
        self.assertEqual(again, [])
        got = {i["implementation"]: i["settings"] for i in self.state.items["mediaservers"]}
        self.assertEqual(got["jellyfin"], {"url": "http://jellyfin:8096", "api_key": "jf-key"})  # by name inside the stack
        self.assertEqual(got["audiobookshelf"]["url"], "http://192.168.1.5:13378")  # not Starboard's: its own address

    def test_no_keys_no_call(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertEqual(reelix_sites.connect_media_servers(reelix, [{"type": "jellyfin", "url": "http://x"}], self.tmp.name), [])
        self.assertNotIn(("GET", "/mediaservers"), self.state.calls)

    def test_offers_say_what_is_connected_and_what_could_be(self):
        self.state.add("mediaservers", "jellyfin", "Jellyfin", {"url": "http://jellyfin:8096", "api_key": "x"})
        offers = reelix_sites.media_server_offers(self.SERVICES[:1], self.tmp.name, self.state.items["mediaservers"], active="jellyfin")
        self.assertEqual([(o["app"], o["connected"], o["has_key"]) for o in offers],
                         [("jellyfin", True, True), ("audiobookshelf", False, False)])


class VideoServersTest(StandInTest):
    """Emby and Plex join Jellyfin (#297): the one in use is linked on its own, the others when asked, Plex by its token."""
    SERVICES = [{"type": "jellyfin", "api_key": "jf-key", "url": "http://192.168.1.4:8096"}, {"type": "emby", "api_key": "emby-key", "url": "http://192.168.1.4:8097"},
                {"type": "plex", "api_key": "plex-token", "url": "http://192.168.1.4:32400"}]

    def got(self):
        return {i["implementation"]: i["settings"] for i in self.state.items["mediaservers"]}

    def test_only_the_server_in_use_is_connected_on_its_own(self):
        for active, name in (("plex", "Plex"), ("emby", "Emby"), ("jellyfin", "Jellyfin")):
            self.state.items["mediaservers"].clear()
            with reelix_admin.Visit(self.base, PASSWORD) as reelix:
                done = reelix_sites.connect_media_servers(reelix, self.SERVICES, self.tmp.name, active=active)
            self.assertEqual(done, [f"Connected Reelix to {name}"])
            self.assertEqual(list(self.got()), [active])

    def test_none_in_use_connects_no_video_server_and_none_given_connects_every_one_with_a_key(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertEqual(reelix_sites.connect_media_servers(reelix, self.SERVICES, self.tmp.name, active=""), [])
            reelix_sites.connect_media_servers(reelix, self.SERVICES, self.tmp.name)
        self.assertEqual(sorted(self.got()), ["emby", "jellyfin", "plex"])

    def test_plex_gets_its_token_in_the_field_reelix_names_and_the_others_their_key(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            reelix_sites.connect_media_servers(reelix, self.SERVICES, self.tmp.name)
        got = self.got()
        self.assertEqual(got["plex"], {"url": "http://192.168.1.4:32400", "token": "plex-token"})
        self.assertEqual(got["emby"], {"url": "http://192.168.1.4:8097", "api_key": "emby-key"})

    def test_asking_for_one_connects_it_even_when_it_is_not_in_use(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertEqual(reelix_sites.connect_media_servers(reelix, self.SERVICES, self.tmp.name, only="emby", active="plex"), ["Connected Reelix to Emby"])
        self.assertEqual(list(self.got()), ["emby"])

    def test_inside_the_stack_they_are_reached_by_name_and_their_own_port(self):
        self.stack_with("reelix", "plex", "emby")
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            reelix_sites.connect_media_servers(reelix, self.SERVICES, self.tmp.name)
        self.assertEqual((self.got()["plex"]["url"], self.got()["emby"]["url"]), ("http://plex:32400", "http://emby:8096"))

    def test_the_page_lists_a_video_server_nobody_uses_only_when_it_has_a_key_or_is_connected(self):
        offers = reelix_sites.media_server_offers([self.SERVICES[0]], self.tmp.name, [], active="jellyfin")
        self.assertEqual([o["app"] for o in offers], ["jellyfin", "audiobookshelf"])
        offers = reelix_sites.media_server_offers(self.SERVICES, self.tmp.name, [], active="jellyfin")
        self.assertEqual([o["app"] for o in offers], ["jellyfin", "emby", "plex", "audiobookshelf"])
        self.assertEqual([o["app"] for o in reelix_sites.media_server_offers([], self.tmp.name, [], active="plex")], ["plex", "audiobookshelf"])

    def test_the_plex_watchlist_is_added_once_with_the_token_and_never_says_it(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            done = reelix_sites.add_plex_watchlist(reelix, self.SERVICES)
            again = reelix_sites.add_plex_watchlist(reelix, self.SERVICES)
            none = reelix_sites.add_plex_watchlist(reelix, [])
        self.assertEqual((done, again), (["Added the Plex watchlist to Reelix's import lists"], []))
        self.assertNotIn("plex-token", " ".join(done + again + none))
        self.assertIn("Plex's token", none[0])
        lists = self.state.items["importlists"]
        self.assertEqual((len(lists), lists[0]["implementation"]), (1, "plex_watchlist"))
        offers = reelix_sites.watchlist_offers(self.SERVICES, lists, active="plex")
        self.assertEqual((offers[0]["connected"], offers[0]["has_key"]), (True, True))
        self.assertEqual(reelix_sites.watchlist_offers([], [], active="jellyfin"), [])
        self.assertEqual(reelix_sites.watchlist_offers([], [], active="plex")[0]["has_key"], False)


class AfterInstallTest(StandInTest):
    """Install apps run again with a Reelix set up before: Jellyfin and Audiobookshelf are connected with the
    keys Starboard has, signing in with the password just checked."""

    class App:
        def __init__(self, data_dir, services):
            self.data_dir = data_dir
            self.config = type("Config", (), {"data": {"services": services}})()

    def test_connects_with_the_password_just_checked(self):
        port = self.base.rsplit(":", 1)[1]
        os.makedirs(stack.folder(self.tmp.name), exist_ok=True)
        with open(os.path.join(stack.folder(self.tmp.name), "compose.yaml"), "w") as f:
            f.write(f'services:\n  reelix:\n    container_name: reelix\n    ports:\n      - "{port}:7700"\n')
        self.state.handle = self._healthy(self.state.handle)
        app = self.App(self.tmp.name, MediaServersTest.SERVICES)
        reelix_sites.after_install(app, PASSWORD, wait=False).join(20)
        self.assertEqual(sorted(i["implementation"] for i in self.state.items["mediaservers"]), ["audiobookshelf", "jellyfin"])
        self.assertEqual(self.state.logins, self.state.logouts)

    def test_nothing_without_keys_or_reelix(self):
        self.assertIsNone(reelix_sites.after_install(self.App(self.tmp.name, MediaServersTest.SERVICES), PASSWORD, wait=False))
        self.assertIsNone(reelix_sites.after_install(self.App(self.tmp.name, []), PASSWORD, wait=False))

    @staticmethod
    def _healthy(handle):
        def wrapped(method, path, body=None, headers=None):
            if path == "/system/health":
                return 200, {"status": "ok"}, None
            return handle(method, path, body, headers)
        return wrapped


class RouteTest(StandInTest):
    """Through Starboard: signed in to Starboard, the Reelix password in the body, never kept."""

    def setUp(self):
        super().setUp()
        reelix_admin.forget(None)  # no sign-in kept from another test (DASH-779)
        auth.ITERATIONS = 1000
        for k in ("STARBOARD_HISTORY", "STARBOARD_SCHEDULE", "STARBOARD_WATCH", "STARBOARD_JOBS"):
            os.environ[k] = "0"
        os.environ["STARBOARD_DOCKER"] = "/nonexistent/docker.sock"
        self.sb, self.app = make_server("127.0.0.1", 0, self.tmp.name)
        threading.Thread(target=self.sb.serve_forever, daemon=True).start()
        self.cookie = None
        resp, _ = self.request("POST", "/api/setup", {"token": self.app.setup_token, "password": "correct horse battery"})
        self.cookie = resp.getheader("Set-Cookie").split(";")[0]
        self.request("POST", "/api/services", {"name": "Reelix", "type": "link", "icon": "reelix", "url": self.base, "api_key": "manager"})
        self.request("POST", "/api/services", {"name": "Jellyfin", "type": "jellyfin", "url": "http://127.0.0.1:8096", "api_key": "jf-key"})

    def tearDown(self):
        self.sb.shutdown()
        self.sb.server_close()
        super().tearDown()

    def request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.sb.server_address[1], timeout=10)
        h = {"Content-Type": "application/json", "X-Starboard": "1"}
        if self.cookie:
            h["Cookie"] = self.cookie
        conn.request(method, path, json.dumps(body) if body is not None else None, h)
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        return resp, json.loads(raw or b"null")

    def test_backups_name_the_reelix_to_restart(self):
        """Restart Reelix beside a restore that waits (DASH-470) restarts the Reelix app in Manage apps."""
        resp, out = self.request("POST", "/api/reelix/admin/system/backups", {"password": PASSWORD})
        self.assertEqual(resp.status, 200)
        self.assertIn("restore_waiting", out)
        reelix = next(s for s in self.app.config.data["services"] if s.get("icon") == "reelix")
        self.assertEqual(out["service"], reelix["id"])

    def test_about_needs_no_password(self):
        resp, about = self.request("GET", "/api/reelix/admin/about")
        self.assertEqual(resp.status, 200)
        self.assertEqual(about["media_keys"], ["jellyfin"])
        self.assertTrue(about["address"].startswith("127.0.0.1:"))

    def test_open_add_and_connect(self):
        resp, out = self.request("POST", "/api/reelix/admin/indexers/open", {"password": PASSWORD})
        self.assertEqual(resp.status, 200)
        self.assertEqual(out["items"], [])
        self.assertIn("definition:1337x", out["suggested"])
        resp, out = self.request("POST", "/api/reelix/admin/indexers/save", {"password": PASSWORD, "item": {
            "implementation": "definition:eztv", "name": "EZTV", "settings": {"base_url": "https://eztv.example/"}}})
        self.assertEqual((resp.status, out["items"][0]["name"]), (200, "EZTV"))
        resp, out = self.request("POST", "/api/reelix/admin/mediaservers/connect", {"password": PASSWORD})
        self.assertEqual(out["done"], ["Connected Reelix to Jellyfin"])
        self.request("POST", "/api/logout")
        self.until(lambda: self.state.logins == self.state.logouts)  # every sign-in ends with Starboard's
        with open(os.path.join(self.tmp.name, "config.json")) as f:
            self.assertNotIn(PASSWORD, f.read())  # never kept

    def until(self, ok, seconds=3):
        end = time.time() + seconds
        while not ok() and time.time() < end:
            time.sleep(0.05)
        self.assertTrue(ok())

    def test_the_sign_in_is_kept_for_the_visit_never_the_password(self):
        """DASH-779 (owner's decision 4): the password once for each visit. The Reelix sign-in is kept in Starboard's
        memory for this Starboard session; the password is not kept anywhere, and signing out ends it."""
        resp, _ = self.request("POST", "/api/reelix/admin/indexers/open", {})
        self.assertEqual(resp.status, 401)  # nothing kept yet
        self.assertFalse(self.request("GET", "/api/reelix/admin/about")[1]["held"])
        resp, _ = self.request("POST", "/api/reelix/admin/indexers/open", {"password": PASSWORD})
        self.assertEqual(resp.status, 200)
        self.assertTrue(self.request("GET", "/api/reelix/admin/about")[1]["held"])
        resp, out = self.request("POST", "/api/reelix/admin/indexers/open", {})
        self.assertEqual((resp.status, out["items"]), (200, []))
        self.assertEqual(self.state.logins, 1)  # asked once
        self.assertFalse(any(PASSWORD in repr(v) for v in reelix_admin._held.values()))
        # Lock Reelix's settings ends it, and so does signing out of Starboard
        self.assertEqual(self.request("POST", "/api/reelix/admin/visit/forget", {})[0].status, 200)
        self.until(lambda: self.state.logouts == 1)
        self.assertEqual(self.request("POST", "/api/reelix/admin/indexers/open", {})[0].status, 401)
        self.request("POST", "/api/reelix/admin/indexers/open", {"password": PASSWORD})
        self.request("POST", "/api/logout")
        self.until(lambda: self.state.logouts == 2)
        self.assertEqual(reelix_admin._held, {})

    def test_a_kept_sign_in_runs_out_and_is_for_one_session_only(self):
        self.request("POST", "/api/reelix/admin/indexers/open", {"password": PASSWORD})
        hold = next(iter(reelix_admin._held.values()))
        hold["idle"] = 0  # 15 minutes unused
        self.assertEqual(self.request("POST", "/api/reelix/admin/indexers/open", {})[0].status, 401)
        self.request("POST", "/api/reelix/admin/indexers/open", {"password": PASSWORD})
        mine = self.cookie
        self.cookie = None
        resp, _ = self.request("POST", "/api/login", {"password": "correct horse battery"})
        self.cookie = resp.getheader("Set-Cookie").split(";")[0]
        self.assertNotEqual(mine, self.cookie)
        self.assertEqual(self.request("POST", "/api/reelix/admin/indexers/open", {})[0].status, 401)  # another browser asks

    def test_a_wrong_password_stays_on_the_page_and_counts(self):
        resp, out = self.request("POST", "/api/reelix/admin/indexers/open", {"password": "wrong"})
        self.assertEqual((resp.status, out["reason"]), (401, "password"))
        for _ in range(12):
            resp, out = self.request("POST", "/api/reelix/admin/indexers/open", {"password": "wrong"})
        self.assertEqual(resp.status, 429)
        self.app.limits.clear("127.0.0.1")

    def test_other_kinds_and_actions_are_refused(self):
        resp, _ = self.request("POST", "/api/reelix/admin/users/open", {"password": PASSWORD})
        self.assertEqual(resp.status, 404)
        resp, _ = self.request("POST", "/api/reelix/admin/indexers/delete-everything", {"password": PASSWORD})
        self.assertEqual(resp.status, 400)
        resp, _ = self.request("GET", "/api/reelix/admin/indexers/open")
        self.assertEqual(resp.status, 404)  # the password goes in a body, never an address


if __name__ == "__main__":
    unittest.main()


class LibraryTest(StandInTest):
    """Naming and background pace (DASH-188, DASH-200)."""

    def test_the_set_up_makes_season_6_and_light_on_a_small_server(self):
        from starboard import reelix_library
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            lines = reelix_library.set_up(reelix, "small")
            self.assertEqual(self.state.naming["season_folder_format"], "Season {season}")
            self.assertEqual(self.state.pace, "light")
            self.assertEqual(len(lines), 2)
            self.assertEqual(reelix_library.set_up(reelix, "small"), [])  # nothing twice
            self.assertEqual(reelix_library.state(reelix)["preview"]["season_folder"], "Season 6")

    def test_settings_saves_only_names_reelix_can_use(self):
        from starboard import reelix_library
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            with self.assertRaisesRegex(ValueError, "unbalanced"):
                reelix_library.save(reelix, {"movie_folder_format": "{Movie CleanTitle"})
            self.assertEqual(self.state.naming["movie_folder_format"], "{Movie CleanTitle} ({Release Year})")
            out = reelix_library.save(reelix, {"movie_folder_format": "{Movie CleanTitle}", "rename_files": False}, "relaxed")
            self.assertEqual(out["preview"]["movie_folder"], "The Zone of Interest")
            self.assertTrue(self.state.naming["rename_files"])  # only the formats Settings shows
            self.assertEqual(self.state.pace, "relaxed")
            with self.assertRaises(ValueError):
                reelix_library.save(reelix, {}, "flat-out")


class RepairTest(StandInTest):
    """Reelix's download apps checked against Starboard's set-up, and repaired (DASH-257)."""

    def test_a_wrong_address_is_found_and_repaired(self):
        from starboard import download_repair
        self.stack_with("gluetun", "nzbget")
        with open(os.path.join(stack.folder(self.tmp.name), ".env"), "a") as f:
            f.write("NZBGET_PASS=made-up-pass\n")
        self.state.add("downloadclients", "nzbget", "NZBGet", {"host": "nzbget", "port": 6789, "username": "nzbget", "password": "x"})
        with mock.patch.object(stack, "nzbget_key", return_value="starboard:made-up-pass"):
            with reelix_admin.Visit(self.base, PASSWORD) as reelix:
                items = reelix_admin.listing(reelix, "downloadclients")["items"]
                self.assertEqual(download_repair.needs(self.tmp.name, items), ["NZBGet"])
                self.assertEqual(download_repair.repair(reelix, self.tmp.name), ["Repaired NZBGet in Reelix"])
                items = reelix_admin.listing(reelix, "downloadclients")["items"]
                self.assertEqual(download_repair.needs(self.tmp.name, items), [])
        saved = self.state.items["downloadclients"][0]["settings"]
        self.assertEqual((saved["host"], saved["username"], saved["password"]), ("gluetun", "starboard", "made-up-pass"))


class BasicsTest(StandInTest):
    """The basic Reelix settings (DASH-226)."""

    def test_open_and_save(self):
        from starboard import reelix_basics
        tok = "eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiJtYWRlLXVwIn0.c2lnbmF0dXJl"
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            now = reelix_basics.state(reelix)
            self.assertEqual((now["tmdb"], now["profile"], now["who"], now["language"]), (False, 1, "approve", "English"))
            self.assertEqual([p["name"] for p in now["profiles"]], ["HD-1080p", "Ultra-HD"])
            out = reelix_basics.save(reelix, {"tmdb": tok, "profile": "2", "who": "auto", "language": "Original"})
        self.assertTrue(out["tmdb"])
        self.assertEqual(self.state.metadata["tmdb_read_token"], tok)
        self.assertEqual(self.state.request_settings["series"]["profile_id"], 2)
        self.assertTrue(self.state.request_settings["auto_approve_movie"])
        self.assertEqual(out["who"], "auto")
        self.assertEqual([p["language"] for p in self.state.profiles], ["Original", "Original", None])
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertEqual(reelix_basics.save(reelix, {"who": "me"})["who"], "me")


class SectionsTest(StandInTest):
    """Information, Files, Requests, Books, Music, Folders and People in Settings, Reelix (DASH-193 to 199)."""

    def test_forms_keep_what_they_do_not_show(self):
        # Drawn from the shared settings model now (DASH-856): the schema files, settings_schema.clean and one route.
        import types
        from unittest import mock

        from starboard import reelix_forms, settings_pages, settings_schema
        app = types.SimpleNamespace(data_dir="/nowhere", config=types.SimpleNamespace(data={"services": []}),
                                    limits=types.SimpleNamespace(attempt=lambda a: True, clear=lambda a: None))
        h = types.SimpleNamespace(app=app, client_address_text=lambda: "127.0.0.1")
        act = lambda page, action, **body: settings_pages.act(h, reelix_forms, page, action, {"password": PASSWORD, **body})  # noqa: E731
        with mock.patch.object(reelix_admin, "base_url", return_value=self.base):
            form = act("files", "open")
            self.assertEqual(form["values"]["extra_file_extensions"], ["srt"])
            self.assertEqual([g["save"] for g in form["schema"]["groups"]], ["now", "group"])
            act("files", "save", values={"minimum_free_space_mb": "500", "extra_file_extensions": ["srt", "nfo"], "delete_empty_folders": True})
            with self.assertRaises(settings_schema.Invalid) as e:
                act("files", "save", values={"minimum_free_space_mb": "lots"})
            self.assertEqual(e.exception.errors, [{"key": "minimum_free_space_mb", "message": "Enter space to keep free as a whole number"}])
            with self.assertRaises(settings_schema.Invalid):
                act("files", "save", values={"import_mode": "hardlink_or_copy", "rename_episodes": True})  # not on the page
            out = act("information", "save", values={"tvdb_api_key": {"set": True}, "region": "GB"})
            self.assertEqual(out["values"]["tvdb_api_key"], {"set": False})
            with self.assertRaises(settings_pages.AppProblem) as e:
                settings_pages.act(h, reelix_forms, "files", "open", {"password": "wrong"})
            self.assertEqual((e.exception.status, e.exception.reason), (401, "password"))
        saved = self.state.other["/settings/mediamanagement"]
        self.assertEqual((saved["minimum_free_space_mb"], saved["extra_file_extensions"], saved["import_mode"]), (500, ["srt", "nfo"], "hardlink_or_copy"))
        self.assertNotIn("tvdb_api_key", {k for k, v in self.state.metadata.items() if v})  # nothing sent keeps Reelix's own

    def test_folders_and_people(self):
        from starboard import reelix_folders, reelix_people
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            out = reelix_folders.change(reelix, "add", {"kind": "movies", "path": "/data/media/films-4k"})
            self.assertIn("/data/media/films-4k", [f["path"] for f in out["folders"]])
            with self.assertRaises(ValueError):
                reelix_folders.change(reelix, "add", {"kind": "movies", "path": "../etc"})
            people = reelix_people.listing(reelix)["people"]
            self.assertEqual([(p["name"], p["role"]) for p in people], [("admin", "admin"), ("Sam", "user")])
            reelix_people.set_role(reelix, 2, "power")
            with self.assertRaisesRegex(ValueError, "admin"):
                reelix_people.set_role(reelix, 1, "user")
        self.assertEqual(reelix_people.role_of(self.state.users[1]["permissions"]), "power")


class SystemTest(StandInTest):
    """Reelix's backups, log and tasks in System (DASH-201, 202, 203)."""

    def test_backups_log_and_tasks(self):
        from starboard import reelix_system as rs
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertEqual(len(rs.backup_now(reelix)["backups"]), 2)
            self.assertEqual(rs.backup_settings(reelix, "0", "3")["every"], 0)
            with self.assertRaises(ValueError):
                rs.backup_settings(reelix, "-1", "3")
            self.assertEqual(rs.logs(reelix, "warn")["lines"][0]["message"], "A made-up warning")
            rs.run_task(reelix, "refresh_library")
            with self.assertRaises(ValueError):
                rs.restore(reelix, "../x")
        self.assertEqual(self.state.tasks_run, ["refresh_library"])


class RestartTargetTest(unittest.TestCase):
    """The Reelix app Restart Reelix restarts: its web page entry first, as base_url chooses (DASH-470)."""

    def test_service_id(self):
        services = [{"id": "jf", "type": "jellyfin"}, {"id": "rx-tv", "type": "sonarr", "icon": "reelix"},
                    {"id": "rx", "type": "link", "icon": "reelix"}, {"id": "old", "type": "link", "icon": "reelix", "enabled": False}]
        self.assertEqual(reelix_admin.service_id(services), "rx")
        self.assertEqual(reelix_admin.service_id(services[:2]), "rx-tv")
        self.assertEqual(reelix_admin.service_id(services[:1]), "")


class DirectTest(StandInTest):
    """YouTube and Spotify in the full version (DASH-216, 217, 126)."""

    def test_only_the_exact_hosts_are_taken(self):
        from starboard import reelix_direct as rd
        for bad in ("https://open.spotify.com.example.net/album/x", "https://youtube.com.evil.test/watch?v=1",
                    "https://evilyoutube.com/watch", "http://youtube.com/watch?v=1", "https://example.com/open.spotify.com/x"):
            with self.assertRaises(ValueError, msg=bad):
                rd._request({"url": bad})
        self.assertEqual(rd._request({"url": "https://www.youtube.com/watch?v=spotify.com"})["source"], "youtube")
        self.assertEqual(rd._request({"url": "https://open.spotify.com/album/x"})["source"], "spotify")
        self.assertEqual(rd._request({"url": "https://youtu.be/abc", "mode": "video"})["mode"], "video")

    def test_set_up_spotify_and_a_link(self):
        from starboard import reelix_direct as rd
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertTrue(rd.state(reelix)["folder_warning"])  # Reelix's own default is its settings folder
            self.assertEqual(rd.set_up(reelix), ["YouTube and Spotify downloads are on, into /data/downloads/direct"])
            self.assertEqual(rd.set_up(reelix), [])
            self.assertTrue(rd.spotify_start(reelix)["url"].startswith("https://accounts.spotify.com/"))
            with self.assertRaises(ValueError):
                rd.spotify_finish(reelix, "not an address")
            self.assertTrue(rd.spotify_finish(reelix, "http://127.0.0.1/callback?code=made-up")["spotify"]["connected"])
            with self.assertRaisesRegex(ValueError, "YouTube or Spotify"):
                rd.start(reelix, {"url": "https://example.com/x"})
            out = rd.start(reelix, {"url": "https://open.spotify.com/album/x", "mode": "video"})
            with self.assertRaises(ValueError):
                rd.save(reelix, True, "/config/elsewhere")
        self.assertEqual(self.state.direct_queue[0]["request"]["mode"], "audio")  # Spotify is sound only
        self.assertEqual(len(out["items"]), 1)
