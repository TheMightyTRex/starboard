"""Parts of the design system load only where they are used (DASH-507). A page that loads a script which uses a part must
load that part's styles and script, in order after components.js; a page may not load a part nothing on it uses."""
import json
import pathlib
import re
import unittest

WEB = pathlib.Path(__file__).resolve().parents[1] / "web"
# page script -> the parts it needs on the page (what it draws or calls from the design system)
NEEDS = {"app-logs.js": ["log-view"], "library-item.js": ["tabs"], "system.js": ["charts"], "dashboard.js": ["charts", "dashboard"],
         "settings-apps.js": ["error-summary"], "dispatcharr-settings.js": ["error-summary"],
         "settings-security.js": ["error-summary", "secret-field"], "settings-people.js": ["secret-field"], "reelix-settings.js": ["tag-input", "site-checks"],
         # the wizards show the error summary "There is a problem" on a step with errors (wizardProblem, 28 November 2026)
         "settings-ai.js": ["error-summary", "secret-field", "wizard-steps"], "install.js": ["error-summary"], "list-table.js": ["data-list"],
         "settings-setup.js": ["error-summary"], "bring-in.js": ["error-summary", "slide-out-wizard"], "backup-places.js": ["error-summary", "wizard-steps", "slide-out-wizard"],
         # Switch media server on the shared wizard part (DASH-630)
         "media-server-wizard.js": ["error-summary", "wizard-steps", "slide-out-wizard"],
         # the topic tabs on long settings pages and the list switch on Wanted (page-topics, DASH-734)
         "settings-core.js": ["page-topics"], "library-settings.js": ["page-topics"], "wanted.js": ["page-topics"], "plugins.js": ["page-topics", "settings-patterns"],
         # Restore, Backup and Tdarr draw their sections in the page-topics layout (settings.css keeps no copy of it, DASH-741)
         "system-backup.js": ["page-topics", "wizard-steps", "error-summary"], "tdarr-settings.js": ["page-topics"],
         "charts.js": ["bar-list"], "storage-charts.js": ["bar-list"],
         # media type tags and groups on Search, Discover and All wanted (DASH-755)
         "add-panel.js": ["media-types"], "wanted-all.js": ["media-types"],
         # the shared settings renderer (DASH-856): the design system's settings form and the parts it draws with
         "settings-schema.js": ["settings-form"],
         # Settings, Updates is one page with tabs Starboard, Apps and Plug-ins; the Apps tab is app-updates.js (DASH-780)
         "app-updates.js": ["tabs"], "settings-releases.js": ["tabs"],
         # Add a site step by step (DASH-936): the shared wizard, its error summary and the site checks
         "site-wizard.js": ["error-summary", "wizard-steps", "site-checks"]}
# Loaded by plugin-pages.js only when a plug-in answers with them (plug-in API 1.26), and picture-viewer by common.js only when
# a help article has pictures (DASH-715), never by a page's own tags
LAZY = {"wizard-steps", "wizard-preview", "option-media", "sentence", "more-rows", "desktop-notice", "picture-viewer"}
CSS_ONLY = {"site-checks", "media-types", "desktop-notice", "media-library", "page-topics", "dashboard", "bar-list", "slide-out-wizard", "folds", "places"}
# A styles-only part a page loads in front of the stylesheet that was cut down to what the part does not have (DASH-722)
STYLE_PARTS = {"library.css": ["media-library"], "settings.css": ["folds", "places"]}
NEEDS_PART = {"secret-field": ["error-summary"], "wizard-steps": ["error-summary"], "settings-fields": ["error-summary"],
              "settings-form": ["error-summary", "secret-field", "schedule", "settings-fields", "people-grid"]}


def loaded(text):
    return re.findall(r'<script src="/js/parts/([a-z-]+)\.js">', text), re.findall(r'<link rel="stylesheet" href="/css/parts/([a-z-]+)\.css">', text)


class PartsLoaded(unittest.TestCase):
    def test_every_page_loads_what_its_scripts_use_and_nothing_else(self):
        for page in sorted(WEB.glob("*.html")):
            text = page.read_text()
            scripts = set(re.findall(r'<script src="/js/([a-z-]+\.js)"', text))
            want = {part for s in scripts for part in NEEDS.get(s, [])}
            for part in list(want):
                want.update(NEEDS_PART.get(part, []))
            js, css = loaded(text)
            styles = {part for sheet, names in STYLE_PARTS.items() if f'href="/css/{sheet}"' in text for part in names}
            self.assertEqual(set(js), want - CSS_ONLY, f"{page.name}: parts loaded as scripts")
            self.assertEqual(set(css), want | styles, f"{page.name}: parts loaded as styles")
            for sheet, names in STYLE_PARTS.items():
                for part in [n for n in names if n in styles]:
                    self.assertLess(text.index(f"/css/parts/{part}.css"), text.index(f"/css/{sheet}"), f"{page.name}: {part} before {sheet}")
            self.assertEqual(len(js), len(set(js)), f"{page.name}: a part loaded twice")
            if js:
                self.assertLess(text.index("/js/components.js"), text.index(f"/js/parts/{js[0]}.js"), page.name)
                self.assertLess(text.index(f"/js/parts/{js[-1]}.js"), text.index("/js/common.js"), page.name)
                for part in js:  # a part comes after the parts it needs
                    for need in NEEDS_PART.get(part, []):
                        self.assertLess(js.index(need), js.index(part), f"{page.name}: {need} before {part}")

    def test_part_files_exist_and_the_core_has_none_of_them(self):
        for part in json.loads((WEB / "parts-used.json").read_text())["use"]:
            self.assertTrue(((WEB / "js/parts" / f"{part}.js").exists() or part in CSS_ONLY) and (WEB / "css/parts" / f"{part}.css").exists(), part)
        core = (WEB / "js/components.js").read_text()
        self.assertNotIn("function logView", core)
        self.assertIn("addSetup", core)
        self.assertNotIn(".log-view", (WEB / "css/components.css").read_text())


if __name__ == "__main__":
    unittest.main()
