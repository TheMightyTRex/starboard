"""Settings, Clean-up rules (DASH-867): Janitorr's settings file, the preview read from its dry run's log, and the gates
before it may remove files. Docker is faked: nothing here starts a container. The log lines are the ones a real
Janitorr 2.2.2 wrote against a throwaway Reelix and Jellyfin (A6 test, 22 December 2026)."""
import datetime
import json
import os
import tempfile
import types
import unittest
from unittest import mock

from starboard import containers, janitorr, settings_pages, settings_schema

LOG = """\
2026-12-22T17:05:01.100Z  INFO 1 --- [   scheduling-1] c.g.s.j.cleanup.AbstractCleanupSchedule  : Free disk space: 28.28372506706171%
2026-12-22T17:05:01.200Z  INFO 1 --- [   scheduling-1] c.g.s.j.s.sonarr.SonarrRestService       : Deleting /data/media/tv/The Twilight Zone (1959) - episode 1 (1) of season 1
2026-12-22T17:05:01.201Z  INFO 1 --- [   scheduling-1] c.g.s.j.s.sonarr.SonarrRestService       : Deleting /data/media/tv/The Twilight Zone (1959) - episode 2 (2) of season 1
2026-12-22T17:05:01.202Z  INFO 1 --- [   scheduling-1] c.g.s.j.s.sonarr.SonarrRestService       : Deleting /data/media/tv/The Twilight Zone (1959) - episode 1 (3) of season 2
2026-12-22T17:05:01.300Z  INFO 1 --- [   scheduling-1] c.g.s.j.s.radarr.RadarrRestService       : Deleting movie (/data/media/movies/Night of the Living Dead (1968)), id: 3, imdb: tt0063350
2026-12-22T17:05:01.301Z  INFO 1 --- [   scheduling-1] c.g.s.j.s.radarr.RadarrRestService       : Deleting movie (/data/media/movies/Nosferatu (1922)), id: 1, imdb: tt0013442
2026-12-22T17:05:01.302Z  INFO 1 --- [   scheduling-1] c.g.s.j.s.radarr.RadarrRestService       : Can't delete movie [still seeding - file exists] (/data/media/movies/Metropolis (1927)), id: 4, imdb: tt0017136
"""
KEYS = {"reelix": "rx-key-123", "jellyfin": "jf-key-456"}


def services():
    return [{"type": "link", "icon": "reelix", "url": "http://reelix.example:7700", "api_key": KEYS["reelix"]},
            {"type": "jellyfin", "url": "http://jellyfin.example:8096", "api_key": KEYS["jellyfin"]}]


class FakeDocker:
    """Janitorr's container and the throwaway preview copy, as Docker's API answers them."""

    def __init__(self, files=None, state="running", log=LOG):
        self.files = dict(files or {})  # container path -> bytes, for Janitorr's own container
        self.state, self.log, self.calls, self.puts, self.created = state, log, [], [], None

    def docker(self, method, path, body=None, raw=False, timeout=30, limit=None):
        self.calls.append((method, path.split("?")[0]))
        if path.startswith("/containers/json"):
            return [{"Id": "jan1", "Names": ["/janitorr"], "State": self.state, "ImageID": "sha256:img"}]
        if path.startswith("/images/"):
            return {"Config": {"User": "1002:1001"}}
        if path == "/containers/jan1/json":
            return {"Mounts": [{"Destination": "/config", "Source": "/srv/cfg/janitorr"}, {"Destination": "/data", "Source": "/srv/data"}],
                    "NetworkSettings": {"Networks": {"stack_default": {}}}}
        if path.startswith("/containers/create"):
            self.created = body
            return {"Id": "prev1"}
        if path.endswith("/logs?stdout=1&stderr=1&tail=5000"):
            data = self.log.encode()
            return b"\x01\x00\x00\x00" + len(data).to_bytes(4, "big") + data
        return {}

    def put_archive(self, container, dest, files, uid, gid):
        self.puts.append((container, dest, {k: v[0].decode() for k, v in files.items()}, uid, gid))
        if container == "jan1":
            for k, (data, _) in files.items():
                self.files[dest.rstrip("/") + "/" + k] = data

    def get_file(self, container, path, limit=None):
        return self.files.get(path)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.fake = FakeDocker()
        for name in ("docker", "put_archive", "get_file"):
            p = mock.patch.object(containers, name, getattr(self.fake, name))
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(containers, "restart", lambda name, wait=20: self.fake.calls.append(("RESTART", name)))
        p.start()
        self.addCleanup(p.stop)
        self.bin = {"path": "/data/recycle", "keep_days": 0}
        p = mock.patch.object(janitorr, "recycle_bin", lambda cfg: dict(self.bin))
        p.start()
        self.addCleanup(p.stop)
        self.cfg = types.SimpleNamespace(data={"services": services()})
        app = types.SimpleNamespace(data_dir=self.dir, config=self.cfg)

        def check_password(body):
            if body.get("password") != "pw":
                from starboard.server import PasswordProblem
                raise PasswordProblem(401, "That password is not right")
        self.h = types.SimpleNamespace(app=app, check_password=check_password)

    def act(self, page, action, **body):
        return settings_pages.act(self.h, janitorr.Settings, page, action, body)

    def written(self):
        return self.fake.files.get("/config/application.yml", b"").decode()


class SettingsFile(unittest.TestCase):
    def test_starts_safe_and_never_asks_jellyfin_to_delete(self):
        text = janitorr.settings_file(janitorr.RULES, KEYS)
        for line in ("dry-run: true", "run-once: false", "only-delete-files: true", "delete-empty-shows: false",
                     "    delete: false", "import-exclusions: false", "leaving-soon-type: NONE", "validate-seeding: true",
                     "exclude-favorited: true", "      100: 90d", "      100: 120d", '    - "janitorr_keep"',
                     'url: "http://reelix:7700/radarr"', 'url: "http://reelix:7700/sonarr"', 'url: "http://jellyfin:8096"'):
            self.assertIn(line, text)
        self.assertNotIn("jellyseerr:\n    enabled: true", text)
        self.assertEqual(janitorr.dry_run_of(text), True)
        self.assertTrue(text.startswith(janitorr.MARK))

    def test_rules_become_janitorrs_thresholds(self):
        rules = {**janitorr.RULES, "films_days": 0, "series_days": 30, "when": "low", "free_below": 15, "keep_favourites": False}
        text = janitorr.settings_file(rules, KEYS, dry_run=False)
        self.assertIn(f"      15: {janitorr.NEVER}d", text)  # 0 keeps every film
        self.assertIn("      15: 30d", text)
        self.assertIn("exclude-favorited: false", text)
        self.assertIs(janitorr.dry_run_of(text), False)

    def test_a_preview_runs_once(self):
        text = janitorr.settings_file(janitorr.RULES, KEYS, dry_run=True, preview=True)
        self.assertIn("run-once: true", text)
        self.assertIn("dry-run: true", text)

    def test_odd_keys_and_tags_cannot_break_the_file(self):
        text = janitorr.settings_file({**janitorr.RULES, "keep_tags": ['x"\n  dry-run: false'], "keep_people": ['a"\n  dry-run: false']},
                                      {"reelix": 'a"b\nc', "jellyfin": "k"})
        self.assertEqual(janitorr.dry_run_of(text), True)
        self.assertIn('    - "janitorr_keep"', text)  # a tag that is not small letters falls back
        self.assertIn('api-key: "a\\"b\\nc"', text)


class Protect(Base):
    """DASH-891: several keep tags, and whose Jellyfin favourites count. Janitorr has no folder rule."""

    def test_tags_and_people_reach_janitorr(self):
        with mock.patch("starboard.migrate.jellyfin_users", lambda jf: ["Ann", "Bo"]):
            view = self.act("rules", "open")
            people = next(f for g in view["schema"]["groups"] for f in g["fields"] if f["key"] == "keep_people")
            self.assertEqual([c["value"] for c in people["choices"]], ["Ann", "Bo"])
            self.act("rules", "save", values={"keep_tags": "janitorr_keep, kids", "keep_people": ["Ann"]})
        text = self.written()
        self.assertIn('    - "janitorr_keep"\n    - "kids"', text)
        self.assertIn('    exclude-favorited-allowlist:\n      - "Ann"', text)
        self.assertIn("dry-run: true", text)

    def test_someone_not_in_jellyfin_cannot_be_chosen(self):
        with mock.patch("starboard.migrate.jellyfin_users", lambda jf: ["Ann"]), self.assertRaises(settings_schema.Invalid):
            self.act("rules", "save", values={"keep_people": ["Mallory"]})

    def test_a_tag_must_be_there_and_plain(self):
        with mock.patch("starboard.migrate.jellyfin_users", lambda jf: []):
            for bad in ("", "Has Spaces"):
                with self.assertRaises(settings_schema.Invalid):
                    self.act("rules", "save", values={"keep_tags": bad})

    def test_one_tag_from_before_is_kept(self):
        janitorr.save(self.dir, {"rules": {"keep_tag": "old_keep"}})
        self.assertEqual(janitorr.load(self.dir)["rules"]["keep_tags"], ["old_keep"])


class Preview(Base):
    def test_lists_exactly_what_the_dry_run_would_remove(self):
        out = janitorr.parse(LOG)
        self.assertEqual([f["name"] for f in out["films"]], ["Night of the Living Dead (1968)", "Nosferatu (1922)"])
        self.assertEqual([(s["name"], s["season"], s["episodes"]) for s in out["seasons"]],
                         [("The Twilight Zone (1959)", 1, 2), ("The Twilight Zone (1959)", 2, 1)])
        self.assertEqual(out["kept"], ["Metropolis (1927)"])
        self.assertEqual(out["free"], 28.3)
        self.assertIsNone(out["problem"])

    def test_one_preview_at_a_time(self):
        with janitorr._RUNNING, self.assertRaises(janitorr.Problem):
            janitorr.preview(self.cfg, self.dir)

    def test_an_error_is_said_without_the_keys(self):
        out = janitorr.parse("x ERROR 1 --- [main] o.s.boot.SpringApplication : 401 Unauthorized for key rx-key-123\n", KEYS.values())
        self.assertIn("[key]", out["problem"])
        self.assertNotIn("rx-key-123", out["problem"])

    def test_the_copy_reads_media_only_and_is_removed(self):
        out = janitorr.preview(self.cfg, self.dir)
        body = self.fake.created
        self.assertEqual(body["HostConfig"]["Binds"], ["/srv/data:/data:ro"])  # no settings folder, media read only
        self.assertEqual(body["HostConfig"]["NetworkMode"], "stack_default")
        self.assertEqual(body["HostConfig"]["CapDrop"], ["ALL"])
        self.assertEqual(body["Image"], "sha256:img")
        put = next(p for p in self.fake.puts if p[0] == "prev1")
        self.assertEqual((put[1], put[3], put[4]), ("/", 1002, 1001))
        text = put[2]["config/application.yml"]
        self.assertIn("dry-run: true", text)
        self.assertIn("run-once: true", text)
        self.assertIn(("DELETE", "/containers/prev1"), self.fake.calls)
        self.assertNotIn(("RESTART", "janitorr"), self.fake.calls)
        self.assertEqual(self.fake.files, {})  # Janitorr's own file untouched
        self.assertTrue(out["complete"])
        self.assertEqual(len(out["films"]), 2)
        saved = janitorr.load(self.dir)["preview"]
        self.assertEqual(saved["fingerprint"], janitorr.fingerprint(janitorr.RULES))


class Gates(Base):
    def test_rules_save_puts_janitorr_on_preview_only(self):
        out = self.act("rules", "save", values={"films_days": 30})
        self.assertIn("Clean-up rules saved", out["done"])
        self.assertIn("dry-run: true", self.written())
        self.assertIn("      100: 30d", self.written())
        self.assertIn(("RESTART", "janitorr"), self.fake.calls)

    def test_removing_needs_a_fresh_preview_of_these_rules(self):
        with self.assertRaises(settings_pages.Refused) as e:
            self.act("mode", "save", values={"mode": "act"}, password="pw", confirmed=True)
        self.assertEqual(e.exception.status, 409)
        self.assertIn("Make a preview", e.exception.message)
        janitorr.preview(self.cfg, self.dir)
        self.act("rules", "save", values={"films_days": 45})  # the rules changed: the preview no longer counts
        with self.assertRaises(settings_pages.Refused):
            self.act("mode", "save", values={"mode": "act"}, password="pw", confirmed=True)

    def test_removing_needs_the_words_and_the_password(self):
        janitorr.preview(self.cfg, self.dir)
        with self.assertRaises(settings_pages.Refused) as e:  # the words first
            self.act("mode", "save", values={"mode": "act"}, password="pw")
        self.assertIn("2 films and 2 seasons", e.exception.extra["confirm"][0]["message"])
        self.assertIn("recycle bin", e.exception.extra["confirm"][0]["message"])
        from starboard.server import PasswordProblem
        with self.assertRaises(PasswordProblem):
            self.act("mode", "save", values={"mode": "act"}, confirmed=True, password="wrong")
        self.assertEqual(self.written(), "")
        out = self.act("mode", "save", values={"mode": "act"}, confirmed=True, password="pw")
        self.assertIn("dry-run: false", self.written())
        self.assertEqual(out["values"]["mode"], "act")
        self.assertIn(("RESTART", "janitorr"), self.fake.calls)

    def test_no_recycle_bin_no_removing(self):
        janitorr.preview(self.cfg, self.dir)
        self.bin = {"path": None, "keep_days": 0}
        with self.assertRaises(settings_pages.Refused) as e:
            self.act("mode", "save", values={"mode": "act"}, confirmed=True, password="pw")
        self.assertIn("recycle bin", e.exception.message)

    def test_back_to_preview_needs_nothing_and_a_rule_change_goes_back_too(self):
        janitorr.preview(self.cfg, self.dir)
        self.act("mode", "save", values={"mode": "act"}, confirmed=True, password="pw")
        self.act("mode", "save", values={"mode": "preview"})  # no password, no words
        self.assertIn("dry-run: true", self.written())
        janitorr.preview(self.cfg, self.dir)
        self.act("mode", "save", values={"mode": "act"}, confirmed=True, password="pw")
        out = self.act("rules", "save", values={"series_days": 60})
        self.assertTrue(any("back to preview only" in d for d in out["done"]))
        self.assertIn("dry-run: true", self.written())
        self.assertEqual(janitorr.load(self.dir)["mode"], "preview")

    def test_a_stale_preview_does_not_count(self):
        janitorr.preview(self.cfg, self.dir)
        state = janitorr.load(self.dir)
        state["preview"]["at"] = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=2)).isoformat()
        janitorr.save(self.dir, state)
        self.assertIsNone(janitorr.fresh_preview(janitorr.load(self.dir)))

    def test_someone_elses_file_is_kept_once(self):
        self.fake.files["/config/application.yml"] = b"application:\n  dry-run: false\n"
        page = janitorr.state_for_page(self.cfg, self.dir)
        self.assertEqual(page["file"], "other")
        self.assertTrue(any("removes files now" in p for p in page["problems"]))
        self.act("rules", "save", values={"films_days": 60})
        self.assertEqual(self.fake.files["/config/application.yml.before-starboard"], b"application:\n  dry-run: false\n")
        self.assertIn("dry-run: true", self.written())

    def test_the_store_is_private(self):
        self.act("rules", "save", values={"films_days": 60})
        self.assertEqual(os.stat(os.path.join(self.dir, janitorr.STORE)).st_mode & 0o777, 0o600)
        with open(os.path.join(self.dir, janitorr.STORE), encoding="utf-8") as f:
            self.assertNotIn(KEYS["reelix"], f.read())

    def test_registered_on_the_one_route(self):
        self.assertIs(settings_pages.adapter("janitorr", "rules"), janitorr.Settings)
        for page in ("rules", "mode"):
            settings_schema.check(janitorr.Settings.schema(page, {}))


class NotInstalled(unittest.TestCase):
    def test_says_so(self):
        with mock.patch.object(containers, "docker", lambda *a, **k: []):
            page = janitorr.state_for_page(types.SimpleNamespace(data={"services": []}), tempfile.mkdtemp())
        self.assertFalse(page["installed"])
        with mock.patch.object(containers, "docker", lambda *a, **k: []), self.assertRaises(janitorr.Problem):
            janitorr.preview(types.SimpleNamespace(data={"services": services()}), tempfile.mkdtemp())


if __name__ == "__main__":
    unittest.main()
