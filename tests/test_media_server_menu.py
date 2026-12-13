"""A media server's menu entry, panel, Play and Watched show only while its plug-in is added (#296, DASH-565). Existing
installs keep working: nothing is written, the Jellyfin settings stay where they were, and removing the plug-in never
touches the media server's own container or data."""
import json
import os
import shutil
import tempfile
import unittest

from starboard import config, mediaserver, plugins_admin as pa

JF = {"id": "jellyfin", "name": "Jellyfin", "type": "jellyfin", "url": "http://127.0.0.1:8096", "api_key": "made-up-key-7731", "enabled": True}


class Menu(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.before = config.RUNNING_DATA_DIR
        config.RUNNING_DATA_DIR = self.dir
        self.addCleanup(setattr, config, "RUNNING_DATA_DIR", self.before)
        pa._default_seen.discard(self.dir)

    def data(self, extras=None, services=(JF,)):
        return {"extras": dict(extras or {}), "services": list(services)}

    def test_an_existing_install_keeps_jellyfin_with_nothing_written_to_its_settings(self):
        data = self.data()
        saved = json.dumps(data, sort_keys=True)
        self.assertEqual(mediaserver.active_id(data), "jellyfin")  # its record is made by the first page; until then it counts as added
        self.assertTrue(mediaserver.any_added(data))
        self.assertFalse(os.path.exists(pa.folder(self.dir, "jellyfin")))  # asking writes nothing
        self.assertEqual(json.dumps(data, sort_keys=True), saved)  # extras, services and keys as they were

    def test_without_a_jellyfin_server_set_up_it_is_still_the_default_and_keeps_its_tab(self):
        data = self.data(services=())
        self.assertEqual(mediaserver.active_id(data), "jellyfin")
        self.assertTrue(mediaserver.any_added(data))

    def test_removed_on_purpose_hides_it_and_the_settings_stay(self):
        data = self.data()
        pa.ensure_default_once(self.dir, data["services"])  # the first page makes its record
        self.assertEqual(mediaserver.active_id(data), "jellyfin")
        # the plug-in is removed: its folder is set aside, as Remove does
        aside = os.path.join(pa.root(self.dir), ".removed")
        os.makedirs(aside)
        shutil.move(pa.folder(self.dir, "jellyfin"), os.path.join(aside, "jellyfin-1"))
        self.assertEqual(mediaserver.active_id(data), "")
        self.assertFalse(mediaserver.any_added(data))
        self.assertIsNone(mediaserver.active(data))  # no Play, no Watched, no panel
        self.assertEqual(mediaserver.status_for_pages(data), {"configured": False})
        self.assertEqual(data["services"], [JF])  # Jellyfin's address and key are untouched
        self.assertNotIn("media_server", data["extras"])  # nothing written

    def test_adding_it_again_brings_everything_back(self):
        data = self.data()
        pa.ensure_default_once(self.dir, data["services"])
        aside = os.path.join(pa.root(self.dir), ".removed")
        os.makedirs(aside)
        shutil.move(pa.folder(self.dir, "jellyfin"), os.path.join(aside, "jellyfin-1"))
        self.assertEqual(mediaserver.active_id(data), "")
        pa.install(self.dir, pa.builtins()["jellyfin"], "", builtin=True, listed=False)
        self.assertEqual(mediaserver.active_id(data), "jellyfin")

    def test_another_media_server_chosen_but_not_added_is_none(self):
        self.assertEqual(mediaserver.active_id(self.data({"media_server": "plex"})), "")

    def test_none_chosen_keeps_the_tab_while_a_plug_in_is_added(self):
        data = self.data({"media_server": ""})
        self.assertEqual(mediaserver.active_id(data), "")
        self.assertTrue(mediaserver.any_added(data))

    def test_state_says_whether_any_is_added(self):
        got = mediaserver.state(self.data())
        self.assertTrue(got["any_added"])
        self.assertEqual(got["active"], "jellyfin")

    def test_without_a_running_server_the_settings_alone_decide(self):
        config.RUNNING_DATA_DIR = None
        self.assertEqual(mediaserver.active_id({"extras": {"media_server": "plex"}}), "plex")


if __name__ == "__main__":
    unittest.main()
