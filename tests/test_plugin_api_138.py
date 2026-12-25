"""Plug-in API 1.38 (DASH-882): the built-in plug-ins off jellyfin:key.

Live TV, Library clean-up and On demand need no whole Jellyfin key: jellyfin:refresh also tells Jellyfin a path changed,
refreshes the Live TV guide and adds Live TV's own lists and guides, and jellyfin:read lists Live TV's lists and guides
and a library's items. Every new operation is tried here against a fake Jellyfin that records each request."""
import io
import json
import os
import tempfile
import unittest
import urllib.parse

from starboard import livetv_jellyfin, plugin_app_ops as ops, plugin_capabilities, plugins, plugins_admin as pa

JF = {"type": "jellyfin", "url": "http://jf.example:8096", "api_key": "f00dfeedf00dfeedf00dfeedf00dfeed"}
TASK = "7738148ffcd07979c7ceb148e06b3aed"
OTHER = "0a1b2c3d4e5f60718293a4b5c6d7e8f9"
TUNER = "1111aaaa2222bbbb3333cccc4444dddd"
GUIDE = "5555eeee6666ffff7777000088889999"


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _save(path, value):
    with open(path, "w", encoding="utf-8") as f:
        f.write(value if isinstance(value, str) else json.dumps(value))


class _Answer(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeJellyfin:
    """An opener that answers like Jellyfin and records each request."""

    def __init__(self, livetv=None):
        self.seen = []
        self.livetv = livetv or {"TunerHosts": [], "ListingProviders": []}

    def open(self, req, timeout=None):
        path = urllib.parse.urlsplit(req.full_url).path
        body = json.loads(req.data) if req.data else None
        self.seen.append((req.get_method(), req.full_url.split("8096", 1)[1], body))
        if path == "/ScheduledTasks":
            got = [{"Id": OTHER, "Key": "RefreshLibrary", "Name": "Scan media library"},
                   {"Id": TASK, "Key": "RefreshGuide", "Name": "Refresh guide"}]
        elif path == "/System/Configuration/livetv":
            got = self.livetv
        elif path == "/Items":
            got = {"Items": [{"Id": GUIDE, "Name": "A film", "Type": "Movie", "Path": "/data/media/Films/A film (2020)/a.mkv",
                              "ProductionYear": 2020, "ProviderIds": {"Tmdb": "123"}, "UserData": {"Played": True}}]}
        elif req.get_method() == "POST":
            return _Answer(b"")
        else:
            got = {}
        return _Answer(json.dumps(got).encode())


def _ask(op_id, args, fake):
    apps, all_ops = ops.registry()
    op = all_ops[op_id]
    cleaned = ops.clean_args(op, args)
    cleaned = ops._from_lists(apps["jellyfin"], op, cleaned, JF, fake)
    return ops.call(apps["jellyfin"], op, cleaned, JF, fake)


class Registry(unittest.TestCase):
    def test_the_new_operations_use_refresh_and_read_and_pass_every_check(self):
        apps, all_ops = ops.registry()
        raw = _load(ops.REGISTRY)
        self.assertEqual([p for o in raw["operations"] for p in ops.problems(o, raw["apps"])], [])
        want = {"jellyfin.media.updated": "jellyfin:refresh", "jellyfin.guide.refresh": "jellyfin:refresh",
                "jellyfin.livetv.tuner.add": "jellyfin:refresh", "jellyfin.livetv.guide.add": "jellyfin:refresh",
                "jellyfin.livetv.tuners.list": "jellyfin:read", "jellyfin.livetv.guides.list": "jellyfin:read",
                "jellyfin.items.list": "jellyfin:read"}
        for op_id, perm in want.items():
            self.assertEqual(all_ops[op_id]["permission"], perm, op_id)
            self.assertEqual(all_ops[op_id]["gate"], "none", op_id)
        self.assertIn("jellyfin-operations-more", plugin_capabilities.CAPABILITIES)
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")), (1, 38, 0))

    def test_from_a_saved_apps_list_needs_where(self):
        raw = _load(ops.REGISTRY)
        op = json.loads(json.dumps(next(o for o in raw["operations"] if o["id"] == "jellyfin.guide.refresh")))
        del op["args"]["task_id"]["where"]  # any task at all: refused
        self.assertTrue(any("own app's lists" in p for p in ops.problems(op, raw["apps"])))
        op["args"]["task_id"]["where"] = {"Key": 1}
        self.assertTrue(ops.problems(op, raw["apps"]))

    def test_a_text_pattern_must_be_whole(self):
        raw = _load(ops.REGISTRY)
        op = json.loads(json.dumps(next(o for o in raw["operations"] if o["id"] == "jellyfin.media.updated")))
        op["args"]["path"]["pattern"] = "/"
        self.assertTrue(any("whole pattern" in p for p in ops.problems(op, raw["apps"])))


class Operations(unittest.TestCase):
    def test_the_guide_refresh_runs_only_the_refresh_guide_task(self):
        fake = FakeJellyfin()
        self.assertEqual(_ask("jellyfin.guide.refresh", {}, fake), {"ok": True})
        self.assertEqual(fake.seen[-1][:2], ("POST", f"/ScheduledTasks/Running/{TASK}"))
        with self.assertRaises(ops.Refused):  # the plug-in cannot choose the task
            _ask("jellyfin.guide.refresh", {"task_id": OTHER}, fake)

    def test_media_updated_takes_only_a_plain_path(self):
        fake = FakeJellyfin()
        _ask("jellyfin.media.updated", {"path": "/data/media/Films/Été (2020)", "change": "deleted"}, fake)
        self.assertEqual(fake.seen[-1], ("POST", "/Library/Media/Updated",
                                         {"Updates": [{"Path": "/data/media/Films/Été (2020)", "UpdateType": "Deleted"}]}))
        for bad in ("/data/../etc", "/data/..", "relative/path", "/a\nb", "x" * 300, 5):
            with self.assertRaises(ops.Refused, msg=bad):
                _ask("jellyfin.media.updated", {"path": bad}, fake)

    def test_live_tv_may_add_only_its_own_files(self):
        fake = FakeJellyfin()
        _ask("jellyfin.livetv.tuner.add", {"path": "/config/iptv/samsung.m3u", "label": "samsung"}, fake)
        self.assertEqual(fake.seen[-1][2]["Url"], "/config/iptv/samsung.m3u")
        self.assertEqual(fake.seen[-1][2]["FriendlyName"], "Samsung TV Plus")
        for bad in ("/config/iptv/other.m3u", "/config/../etc/own.m3u", "http://elsewhere/own.m3u", "/own.m3u?x=1"):
            with self.assertRaises(ops.Refused, msg=bad):
                _ask("jellyfin.livetv.tuner.add", {"path": bad, "label": "own"}, fake)
        _ask("jellyfin.livetv.guide.add", {"path": "/config/iptv/guide-pluto.xml", "tuner_id": TUNER, "guide_id": GUIDE}, fake)
        method, path, body = fake.seen[-1]
        self.assertEqual(path, "/LiveTv/ListingProviders?validateListings=false&validateLogin=false")
        self.assertEqual(body, {"Id": GUIDE, "Type": "xmltv", "Path": "/config/iptv/guide-pluto.xml",
                                "EnableAllTuners": False, "EnabledTuners": [TUNER]})
        with self.assertRaises(ops.Refused):
            _ask("jellyfin.livetv.guide.add", {"path": "/config/iptv/guide.json"}, fake)

    def test_reads_keep_paths_whole_and_never_an_address(self):
        fake = FakeJellyfin({"TunerHosts": [{"Id": TUNER, "Type": "m3u", "Url": "/config/iptv/channels.m3u"},
                                            {"Id": OTHER, "Type": "m3u", "Url": "http://user:secret@iptv.example/list.m3u"}],
                             "ListingProviders": [{"Id": GUIDE, "Type": "xmltv", "Path": "/config/iptv/guide.xml",
                                                   "EnabledTuners": [TUNER.upper(), "not an id"], "Password": "x"}]})
        tuners = _ask("jellyfin.livetv.tuners.list", {}, fake)["items"]
        self.assertEqual(tuners[0]["Url"], "/config/iptv/channels.m3u")  # unmasked, so Live TV can match it
        self.assertNotIn("Url", tuners[1])
        self.assertNotIn("secret", json.dumps(tuners))
        guides = _ask("jellyfin.livetv.guides.list", {}, fake)["items"]
        self.assertEqual(guides, [{"Id": GUIDE, "Type": "xmltv", "Path": "/config/iptv/guide.xml", "EnabledTuners": [TUNER]}])
        items = _ask("jellyfin.items.list", {"library_id": TASK, "kind": "series", "start": 500}, fake)["items"]
        self.assertEqual(items[0]["Path"], "/data/media/Films/A film (2020)/a.mkv")
        self.assertNotIn("UserData", items[0])
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(fake.seen[-1][1]).query)
        self.assertEqual((query["ParentId"], query["IncludeItemTypes"], query["StartIndex"], query["Limit"]),
                         ([TASK], ["Series"], ["500"], ["500"]))


class LiveTv(unittest.TestCase):
    def test_live_tv_adds_and_links_through_starboard(self):
        asked = []
        state = {"TunerHosts": [], "ListingProviders": [{"Id": GUIDE, "Type": "xmltv", "Path": "/config/iptv/guide.xml",
                                                         "EnableAllTuners": True}]}

        def ask(op, args):
            asked.append((op, args))
            if op == "jellyfin.livetv.tuner.add":
                state["TunerHosts"].append({"Id": TUNER, "Url": args["path"]})
            if op.endswith(".list"):
                return {"ok": True, "items": state["TunerHosts" if "tuners" in op else "ListingProviders"]}
            return {"ok": True}
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "channels.m3u"), "w").write("#EXTM3U")
            _save(os.path.join(d, "guide.xml"), "<tv/>")
            said = livetv_jellyfin.connect([livetv_jellyfin.Through(ask)], {"livetv_jellyfin_folder": "/config/iptv"}, "",
                                           local_folder=d, host_path="", env={})
        self.assertIn("added 1 channel list", said)
        self.assertIn(("jellyfin.livetv.tuner.add", {"path": "/config/iptv/channels.m3u", "label": "free-tv"}), asked)
        self.assertIn(("jellyfin.livetv.guide.add", {"path": "/config/iptv/guide.xml", "all_tuners": False,
                                                     "tuner_id": TUNER, "guide_id": GUIDE}), asked)
        self.assertEqual(asked[-1], ("jellyfin.guide.refresh", {}))
        for op, _ in asked:
            self.assertIn(ops.registry()[1][op]["permission"], ("jellyfin:refresh", "jellyfin:read"))

    def test_no_built_in_plug_in_asks_for_jellyfins_key(self):
        for pid, m in pa.builtins().items():
            self.assertNotIn("jellyfin:key", m.get("permissions") or [], pid)


class Follow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.shipped = pa.builtins()["livetv"]

    def _added(self, permissions):
        where = pa.folder(self.tmp.name, "livetv")
        os.makedirs(where, exist_ok=True)
        old = {**self.shipped, "version": "1.0.0", "permissions": permissions}
        _save(os.path.join(where, "manifest.json"), old)
        _save(os.path.join(where, "state.json"), {"state": "enabled", "builtin": True})
        _save(os.path.join(where, "jellyfin.json"), {"url": "http://x", "api_key": "made-up"})
        return where

    def test_an_added_live_tv_moves_off_the_whole_key_and_loses_the_key_file(self):
        where = self._added(["network:lan", "jellyfin:key"])
        self.assertIn("livetv", pa.follow_builtins(self.tmp.name))
        self.assertEqual(_load(os.path.join(where, "manifest.json"))["permissions"], self.shipped["permissions"])
        self.assertFalse(pa.write_jellyfin(self.tmp.name, "livetv", [JF]))
        self.assertFalse(os.path.exists(os.path.join(where, "jellyfin.json")))
        self.assertEqual(pa.follow_builtins(self.tmp.name), [])  # once

    def test_a_manifest_asking_for_more_waits_for_the_person(self):
        where = self._added(["network:lan"])
        self.assertEqual(pa.follow_builtins(self.tmp.name), [])
        self.assertEqual(_load(os.path.join(where, "manifest.json"))["version"], "1.0.0")


if __name__ == "__main__":
    unittest.main()
