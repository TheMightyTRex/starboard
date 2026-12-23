"""Every app adapter Starboard ships passes the shared contract suite (DASH-857), from recorded answers."""
import unittest
from unittest import mock

from starboard import app_adapters, services
from tests.app_adapter_contract import AdapterContract
from tests.test_media_server_admin import PLEX_ADMIN
from tests.media_server_stand_in import EmbyStandIn
from tests.test_media_servers_other import EMBY, JF, PLEX, Fetch
from tests.test_shared_pages import TABLE


class Recorded(AdapterContract):
    table = {}

    def setUp(self):
        self.fetch = Fetch(self.table)
        p = mock.patch.object(services, "_fetch", side_effect=self.fetch)
        p.start()
        self.addCleanup(p.stop)
        self.sent = lambda: [(m, path) for m, path, *_ in self.fetch.seen]


class JellyfinContract(Recorded, unittest.TestCase):
    table = {**TABLE, "/Devices": {"Items": [{"Id": "d1", "Name": "Lounge TV", "AppName": "Jellyfin Android TV"}]},
             "/Auth/Keys": {"Items": [{"AccessToken": JF["api_key"], "AppName": "Starboard"}, {"AccessToken": "other-made-up-key", "AppName": "Old script"}]}}
    SECRET = JF["api_key"]
    adapter = app_adapters.load("jellyfin")
    saved = [{**JF, "id": "j1"}]

    def test_it_offers_every_idea(self):
        self.assertEqual(set(self.adapter.ideas()), set(app_adapters.IDEAS) - {"categories", "news_servers", "invitations", "notifications"})  # the download apps' (DASH-861), Wizarr's and Seerr's (DASH-864)


class PlexContract(Recorded, unittest.TestCase):
    table = {**PLEX_ADMIN, "/status/sessions": {"MediaContainer": {"Metadata": [
        {"title": "Pilot", "grandparentTitle": "Harbour", "duration": 100, "viewOffset": 50, "Session": {"id": "abc123"},
         "User": {"title": "Alex"}, "Player": {"title": "Lounge TV", "product": "Plex for Android", "state": "playing"}}]}},
        "/status/sessions/terminate": "", "/library/sections/1/emptyTrash": "", "/library/clean/bundles": "", "/library/optimize": ""}
    SECRET = PLEX["api_key"]
    adapter = app_adapters.load("plex")
    saved = [PLEX]


class EmbySwitchedOnContract(AdapterContract, unittest.TestCase):
    """Emby's parts, switched on after a real test (DASH-887), pass the contract against a stand-in that answers as Emby 4.10 did."""
    SECRET = EMBY["api_key"]

    def setUp(self):
        from starboard.app_adapters.media import MediaServerAdapter
        from starboard.mediaservers import emby
        self.server = EmbyStandIn()
        p = mock.patch.object(services, "_fetch", side_effect=self.server)
        p.start()
        self.addCleanup(p.stop)
        self.adapter = MediaServerAdapter(emby.Emby)
        self.saved = [EMBY]
        self.sent = lambda: [(m, path) for m, path, *_ in self.server.seen]


if __name__ == "__main__":
    unittest.main()
