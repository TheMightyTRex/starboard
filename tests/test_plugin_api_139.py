"""Plug-in API 1.39 (DASH-781): settings_group puts a plug-in's settings in the Settings group of the job they do.

The field names one of the eight groups in web/settings-registry.json. With no field, as in every manifest before 1.39,
the settings show in Apps and plug-ins. Plug-ins have no tabs of their own in the Plug-ins menu; Settings by plug-in on
the Plug-ins page lists them all."""
import json
import os
import tempfile
import unittest

from starboard import plugin_capabilities, plugins, plugins_admin as pa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def example():
    return json.loads(read("tests", "compat", "examples", "hello-card@api-1.0.json"))


def add(d, pid, manifest):
    os.makedirs(pa.folder(d, pid))
    with open(os.path.join(pa.folder(d, pid), "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)


class TheField(unittest.TestCase):
    def test_the_groups_are_those_of_the_registry_in_order(self):
        reg = json.loads(read("web", "settings-registry.json"))
        self.assertEqual(list(plugins.SETTINGS_GROUPS), [g["id"] for g in reg["groups"]])
        self.assertIn(plugins.DEFAULT_SETTINGS_GROUP, plugins.SETTINGS_GROUPS)

    def test_each_group_passes_the_check(self):
        for g in plugins.SETTINGS_GROUPS:
            m = dict(example(), settings_group=g, starboard_api=">=1.39 <2.0")
            self.assertEqual(plugins.check(m, dev=True), [], g)

    def test_anything_else_is_refused_in_words(self):
        for bad in ("Find and download", "plugins", "", 3, None, ["find"]):
            problems = plugins.check(dict(example(), settings_group=bad), dev=True)
            self.assertTrue(any(p.startswith("settings_group must be one of the Settings groups") for p in problems), bad)

    def test_the_schema_knows_it(self):
        with tempfile.TemporaryDirectory() as d:
            plugins.write_schema(os.path.join(d, "s.json"))
            fresh = json.loads(read(d, "s.json"))
        self.assertEqual(fresh["properties"]["settings_group"]["enum"], list(plugins.SETTINGS_GROUPS))
        self.assertEqual(json.loads(read("starboard", "plugin-manifest.schema.json")), fresh)

    def test_the_capability_and_version(self):
        self.assertEqual(plugin_capabilities.CAPABILITIES["settings-group"][1], "1.39")
        self.assertGreaterEqual(tuple(int(x) for x in plugins.API_VERSION.split(".")), (1, 39, 0))


class WhereTheSettingsShow(unittest.TestCase):
    def test_the_session_list_carries_the_group_and_apps_without_one(self):
        with tempfile.TemporaryDirectory() as d:
            add(d, "alpha", {"id": "alpha", "name": "Alpha", "settings_group": "find"})
            add(d, "beta", {"id": "beta", "name": "Beta"})
            add(d, "gamma", {"id": "gamma", "name": "Gamma", "settings_group": "nowhere"})
            got = {p["id"]: p["group"] for p in pa.added(d)}
        self.assertEqual(got, {"alpha": "find", "beta": "apps", "gamma": "apps"})

    def test_the_home_and_search_use_the_group(self):
        js = read("web", "js", "settings-home.js")
        self.assertIn('group: p.group || "apps"', js)
        self.assertIn("pluginSettingItems(plugins)", js)
        self.assertNotIn('group: "apps", page: `settings-plugin.html', js)

    def test_settings_by_plug_in_is_on_the_plug_ins_page(self):
        self.assertIn('text: "Settings by plug-in"', read("web", "js", "settings-home.js"))
        self.assertIn("pluginSettingsList(bySettings)", read("web", "js", "plugins.js"))
        page = read("web", "settings-plugins.html")
        self.assertLess(page.index("/js/settings-home.js"), page.index("/js/plugins.js"))

    def test_no_tabs_of_their_own(self):
        js = read("web", "js", "common.js")
        self.assertNotIn("function pluginTabs", js)
        self.assertIn("pluginCrumbs(session.plugins", js)

    def test_live_tv_declares_its_group(self):
        m = json.loads(read("plugins", "livetv", "starboard-plugin.json"))
        self.assertEqual(m["settings_group"], "watch")
        self.assertEqual(plugins.check(m, dev=True, builtin=True), [])


class TheRuleIsWritten(unittest.TestCase):
    def test_the_developer_help_has_the_rule(self):
        for page in ("plugin-manifest-reference.md", "make-a-plugin.md"):
            text = read("docs", "help", "developers", page)
            self.assertIn("settings_group", text, page)
            self.assertIn("never a new tab", text, page)


if __name__ == "__main__":
    unittest.main()
