"""Older plug-ins keep working inside plug-in API version 1 (DASH-603, the policy in design/api-compatibility.md).

- The example plug-in from the first Make a plug-in page (12 November 2026, `starboard_api` ">=1.0 <2.0", no
  `starboard_tested`, no `capabilities`) still passes the manifest check and the tester, and Starboard still runs it.
- Every frozen manifest (tests/compat/frozen: one per shape from the plug-in collection's history, API 1.0 to 1.36)
  is still runnable, not only valid.
- A manifest without `settings_group` (API 1.39) shows its settings in Apps and plug-ins, as before.
- A part of the manifest that is going is listed with its dates and is never removed inside version 1, unless it is
  a security fix.
"""
import datetime as dt
import glob
import json
import os
import tempfile
import unittest

from starboard import deprecations, plugin_life, plugin_tester, plugins, plugins_admin

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLE = os.path.join(HERE, "compat", "examples", "hello-card@api-1.0.json")
FROZEN = sorted(glob.glob(os.path.join(HERE, "compat", "frozen", "*.json")))
COMPAT_DEPRECATIONS = os.path.join(HERE, "compat", "deprecations.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class OldExampleManifest(unittest.TestCase):
    def setUp(self):
        self.m = load(EXAMPLE)

    def test_it_is_the_old_shape(self):
        self.assertEqual(self.m["starboard_api"], ">=1.0 <2.0")
        self.assertNotIn("starboard_tested", self.m)
        self.assertNotIn("capabilities", self.m)

    def test_it_passes_the_manifest_check(self):
        # Development mode: before the digest rule (API 1.4), examples named their image by tag.
        self.assertEqual(plugins.check(self.m, dev=True), [])

    def test_the_tester_finds_no_error(self):
        errors = [i["what"] for i in plugin_tester.run(self.m, dev=True) if i["severity"] == "error"]
        self.assertEqual(errors, [])

    def test_this_starboard_is_inside_its_range(self):
        self.assertTrue(plugins._range_ok(self.m["starboard_api"]))

    def test_starboard_runs_it(self):
        self.assertFalse(plugin_life.does_not_fit(self.m))

    def test_nothing_it_uses_is_going(self):
        self.assertEqual(deprecations.for_manifest(self.m), [])

    def test_without_settings_group_its_settings_stay_in_apps_and_plug_ins(self):
        """API 1.39 (DASH-781): a manifest from before settings_group still passes, and its settings show in Apps and
        plug-ins, where every plug-in's settings were before."""
        self.assertNotIn("settings_group", self.m)
        self.assertEqual(plugins_admin.settings_group(self.m), "apps")
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(plugins_admin.folder(d, self.m["id"]))
            with open(os.path.join(plugins_admin.folder(d, self.m["id"]), "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(self.m, f)
            self.assertEqual([p["group"] for p in plugins_admin.added(d)], ["apps"])


class FrozenManifestsRun(unittest.TestCase):
    def test_there_are_frozen_manifests_up_to_recent_api_levels(self):
        minors = {int(load(f)["starboard_api"].split()[0].split(".")[1]) for f in FROZEN}
        self.assertIn(0, minors)
        self.assertGreaterEqual(max(minors), 36)

    def test_every_frozen_manifest_is_runnable(self):
        stopped = {os.path.basename(f): plugin_life.does_not_fit(load(f)) for f in FROZEN}
        self.assertEqual({k: v for k, v in stopped.items() if v}, {})

    def test_no_frozen_manifest_needs_a_settings_group(self):
        """None of them names settings_group (API 1.39), and each one's settings show in Apps and plug-ins."""
        for f in FROZEN:
            m = load(f)
            self.assertNotIn("settings_group", m, f)
            self.assertEqual(plugins_admin.settings_group(m), "apps", f)


class GoingParts(unittest.TestCase):
    def test_whole_keys_are_listed_as_going_not_removed(self):
        going = {e["manifest"]: e for e in deprecations.items() if "manifest" in e}
        for part in ("permission:jellyfin:key", "permission:reelix:key"):
            self.assertIn(part, going)
            self.assertFalse(going[part]["removed"])

    def test_an_old_plugin_with_a_whole_key_still_runs_and_is_told(self):
        m = dict(load(EXAMPLE), permissions=["jellyfin:key"], starboard_api=">=1.14 <2.0")
        self.assertEqual([p for p in plugins.check(m, dev=True) if "jellyfin:key" in p], [])
        self.assertFalse(plugin_life.does_not_fit(m))
        self.assertEqual(len(deprecations.for_manifest(m)), 1)

    def test_notice_is_long_enough(self):
        # The promise: at least 12 months for a part of the plug-in API, at least 6 months for a public API route.
        for e in deprecations.items():
            start = dt.date.fromisoformat(e["deprecated"])
            end = dt.date.fromisoformat(e["sunset"])
            self.assertGreaterEqual((end - start).days, 365 if "manifest" in e else 182, e)

    def test_nothing_is_removed_inside_version_1_without_a_security_reason(self):
        major = int(plugins.API_VERSION.split(".")[0])
        for e in deprecations.items():
            if e["removed"] and major < 2:
                found = [c for c in load(COMPAT_DEPRECATIONS)["items"] if c["item"] == e.get("manifest")]
                self.assertTrue(found and found[0].get("security"), e)

    def test_both_lists_name_the_same_parts(self):
        runtime = {e["manifest"] for e in deprecations.items() if "manifest" in e}
        listed = {c["item"] for c in load(COMPAT_DEPRECATIONS)["items"] if c["item"].split(":")[0] in deprecations.MANIFEST_KINDS}
        self.assertEqual(runtime, listed)


if __name__ == "__main__":
    unittest.main()
