"""A plug-in added from a zip file finds its updates in its GitHub repository (DASH-939): which plug-ins are looked at,
the 6-hour gap, a private repository, the release's zip checked against its .sha256, the holds, and the way it installs.
GitHub is a stand-in: nothing here goes to the network."""
import hashlib
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from starboard import plugin_life, plugin_repo_updates as pru, plugin_updates, plugin_zip, plugins_admin as pa, update_batch, update_runs
from tests.test_plugin_api_115 import DOCKERFILE, built, make_zip

REPO = "https://github.com/TheMightyTRex/starboard-on-demand"
B = 10 ** 7  # a clock well past the first look
DL = REPO + "/releases/download/v0.9.3/"


class Config:
    def __init__(self, **more):
        self.data = {"services": [], "plugins_auto_update": False, **more}


class App:
    def __init__(self, data_dir, **more):
        self.data_dir = data_dir
        self.config = Config(**more)


class Resp:
    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        out, self.raw = (self.raw, b"") if n < 0 else (self.raw[:n], self.raw[n:])
        return out


class GitHub:
    """Answers the release API, the sha256 file and the zip; counts what was asked and sends no header but the basics."""
    def __init__(self, release=None, status=200, sha=None, zip_bytes=b""):
        self.release, self.status, self.sha, self.zip_bytes, self.asked, self.headers = release, status, sha, zip_bytes, [], []

    def open(self, req, timeout=0):
        url = req.full_url
        self.asked.append(url)
        self.headers.append({k.lower() for k in req.headers})
        if url.endswith("/releases/latest"):
            if self.status != 200:
                raise urllib.error.HTTPError(url, self.status, "x", {}, None)
            return Resp(json.dumps(self.release).encode())
        if url.endswith(".sha256"):
            return Resp((self.sha or hashlib.sha256(self.zip_bytes).hexdigest() + "  on-demand.zip\n").encode())
        return Resp(self.zip_bytes)


def release(tag="v0.9.3", **more):
    a = lambda n: {"name": n, "browser_download_url": DL + n}  # noqa: E731
    return {"tag_name": tag, "body": "Faster start.\n\nFixes the Roku.", "published_at": "2026-12-29T10:00:00Z", "draft": False,
            "prerelease": False, "assets": [a("on-demand-0.9.3.zip"), a("on-demand-0.9.3.zip.sha256")], **more}


class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        self.app = App(self.dir)
        update_runs._runs.clear()
        pa._catalogues.clear()
        self.addCleanup(pa._catalogues.clear)

    def install(self, version="0.9.2", homepage=REPO, pid="on-demand"):
        m = {**built(version), "homepage": homepage, "id": pid}
        os.makedirs(pa.folder(self.dir, pid), exist_ok=True)
        pa._write(os.path.join(pa.folder(self.dir, pid), "manifest.json"), m)
        pa._write(os.path.join(pa.folder(self.dir, pid), "state.json"), {"state": "installed"})
        return m

    def zip_of(self, version="0.9.3", **more):
        m = {**built(version), "homepage": REPO, **more}
        path = make_zip(os.path.join(self.dir, f"r{version}{len(os.listdir(self.dir))}.zip"),
                        {"starboard-plugin.json": json.dumps(m), "Dockerfile": DOCKERFILE, "ondemand/__main__.py": "print(1)\n"})
        with open(path, "rb") as f:
            return f.read()

    def check(self, gh, **kw):
        return pru.check(self.app, opener=gh, **kw)

    def test_which_repository(self):
        for ok in (REPO, REPO + "/", REPO + ".git"):
            self.assertEqual(pru.repository_of({"homepage": ok}), "TheMightyTRex/starboard-on-demand")
        for bad in ("", "http://github.com/a/b", "https://example.com/a/b", "https://github.com/a", "https://github.com/a/b/issues",
                    "https://github.com.evil.test/a/b", "https://github.com/a/b?x=1"):
            self.assertEqual(pru.repository_of({"homepage": bad}), "", bad)

    def test_a_newer_release_is_found_kept_and_listed_like_any_update(self):
        self.install()
        z = self.zip_of()
        gh = GitHub(release(), zip_bytes=z)
        self.assertEqual(len(self.check(gh)), 1)
        k = plugin_life.updates_known(self.dir)["on-demand"]
        self.assertEqual((k["version"], k["source"], k["released"], k["sha256"]), ("0.9.3", "repo", "2026-12-29", hashlib.sha256(z).hexdigest()))
        self.assertIn("Faster start.", k["changelog"])
        got = plugin_updates.listing(self.app)
        row = got["items"][0]
        self.assertEqual((row["latest"], row["update_available"], row["source"]), ("0.9.3", True, "repo"))
        self.assertEqual(got["counts"]["total"], 1)
        self.assertEqual(got["repo"]["watching"][0]["repository"], "TheMightyTRex/starboard-on-demand")
        self.assertFalse(any({"authorization", "cookie"} & h for h in gh.headers), "no token or cookie is ever sent")

    def test_new_permissions_and_a_big_change_hold_it(self):
        self.install()
        self.check(GitHub(release("v1.0.0"), zip_bytes=self.zip_of("1.0.0", permissions=["media:read", "network:vpn", "jellyfin:key", "apps:read"])))
        row = plugin_updates.listing(self.app)["items"][0]
        self.assertEqual([p["permission"] for p in row["new_permissions"]], ["apps:read"])
        self.assertTrue(row["held"])
        # in the batch it always waits for its own page
        self.assertIn("GitHub repository", update_batch._plugin_hold(self.app, {"id": "plugin:on-demand", "current": "0.9.2"}, plugin_life.updates_known(self.dir)))

    def test_nothing_is_asked_without_a_repository_or_when_off_or_in_a_catalogue(self):
        self.install(homepage="https://example.invalid/on-demand")
        gh = GitHub(release())
        self.assertEqual(self.check(gh), [])
        self.assertEqual(gh.asked, [])
        self.install()
        self.app.config.data["plugin_repo_updates"] = False
        self.check(gh)
        self.assertEqual(gh.asked, [])
        self.app.config.data["plugin_repo_updates"] = True
        pa._catalogues["x"] = {"items": [{"id": "on-demand"}], "at": 0}
        self.check(gh)
        self.assertEqual(gh.asked, [])

    def test_a_look_is_every_6_hours_and_check_now_every_10_minutes(self):
        self.install()
        gh = GitHub(release("v0.9.2"))
        self.check(gh, now=B)
        self.check(gh, now=B + 5 * 3600)
        self.assertEqual(len(gh.asked), 1)
        self.check(gh, now=B + 5 * 3600, force=True)
        self.assertEqual(len(gh.asked), 2)
        self.check(gh, now=B + 5 * 3600 + 60, force=True)
        self.assertEqual(len(gh.asked), 2)
        self.check(gh, now=B + 12 * 3600)
        self.assertEqual(len(gh.asked), 3)

    def test_a_private_repository_is_not_checked_and_not_an_error(self):
        self.install()
        self.check(GitHub(status=404))
        self.assertEqual(plugin_life.updates_known(self.dir), {})
        self.assertEqual(plugin_updates.listing(self.app)["repo"]["watching"][0]["error"], "")

    def test_a_zip_that_does_not_match_its_sha256_is_not_kept(self):
        self.install()
        self.check(GitHub(release(), zip_bytes=self.zip_of(), sha="0" * 64 + "  x.zip"))
        self.assertEqual(plugin_life.updates_known(self.dir), {})
        self.assertIn("sha256", plugin_updates.listing(self.app)["repo"]["watching"][0]["error"])
        self.assertFalse(os.path.exists(pru._zip_path(self.dir, "on-demand")))

    def test_a_zip_for_another_plug_in_or_an_older_one_is_refused(self):
        self.install()
        self.check(GitHub(release(), zip_bytes=self.zip_of("0.9.2")))
        self.assertEqual(plugin_life.updates_known(self.dir), {})

    def test_a_release_without_its_sha256_or_a_draft_is_ignored(self):
        self.install()
        r = release()
        r["assets"] = r["assets"][:1]
        self.check(GitHub(r, zip_bytes=self.zip_of()), now=B)
        self.check(GitHub(release(draft=True), zip_bytes=self.zip_of()), now=B + 10 ** 6)
        self.check(GitHub(release(prerelease=True), zip_bytes=self.zip_of()), now=B + 2 * 10 ** 6)
        self.assertEqual(plugin_life.updates_known(self.dir), {})

    def test_a_failed_look_keeps_what_the_last_found(self):
        self.install()
        self.check(GitHub(release(), zip_bytes=self.zip_of()), now=B)
        self.check(GitHub(status=500), now=B + 10 ** 6)
        self.assertIn("on-demand", plugin_life.updates_known(self.dir))

    def test_an_installed_update_leaves_the_list(self):
        self.install()
        self.check(GitHub(release(), zip_bytes=self.zip_of()))
        self.install("0.9.3")
        self.assertEqual(plugin_life.updates_known(self.dir), {})

    def test_it_installs_through_the_zip_update_with_the_kept_zip(self):
        self.install()
        z = self.zip_of()
        self.check(GitHub(release(), zip_bytes=z))
        seen = {}

        def fake(app, pid, token):
            with open(plugin_zip.path_of(app.data_dir, token), "rb") as f:
                seen["zip"], seen["pid"] = f.read(), pid
            return {"id": "run"}
        with mock.patch.object(plugin_zip, "start_update", fake):
            run = update_runs._start_plugin(self.app, "on-demand", "you", "")
        self.assertEqual((run, seen["pid"], seen["zip"]), ({"id": "run"}, "on-demand", z))

    def test_a_kept_zip_that_changed_is_not_used(self):
        self.install()
        self.check(GitHub(release(), zip_bytes=self.zip_of()))
        with open(pru._zip_path(self.dir, "on-demand"), "ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(ValueError, "changed"):
            pru.token_for(self.dir, "on-demand")

    def test_the_automatic_update_leaves_it_to_you(self):
        from starboard import auto_updates
        self.install()
        self.check(GitHub(release(), zip_bytes=self.zip_of()))
        with mock.patch.object(pa, "refresh"):
            found, waiting = auto_updates._plugin_candidates(App(self.dir, plugin_repo_updates=False))
        self.assertEqual(found, [])
        self.assertIn("waits for you", waiting[0])


if __name__ == "__main__":
    unittest.main()
