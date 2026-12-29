"""The add a site wizard (DASH-936, DASH-934) against tests/reelix_stand_in.py: the login kinds, the cookie guide built from the
definition, the three plain-word checks for each way a test can fail, and that a site is saved only after a passing test."""
import unittest

from starboard import reelix_admin, reelix_site_wizard as wiz
from tests.test_reelix_admin import PASSWORD, StandInTest

ITEM = {"implementation": "definition:examplecookie", "name": "Example Cookie", "enabled": True, "settings": {}}


def with_cookie(cookie):
    return {**ITEM, "settings": {"cookie": cookie}}


class CatalogueTest(StandInTest):
    def test_each_site_says_how_it_is_signed_in_to(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            sites = {c["implementation"]: c for c in reelix_admin.catalogue(reelix, "indexers")}
        self.assertEqual(sites["definition:examplecookie"]["login"], "cookie")
        self.assertEqual(sites["definition:examplehd"]["login"], "account")
        self.assertEqual(sites["definition:yts"]["login"], "public")
        self.assertEqual(sites["torznab"]["login"], "address")

    def test_the_cookie_guide_comes_from_the_definition(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            sites = {c["implementation"]: c for c in reelix_admin.catalogue(reelix, "indexers")}
        guide = sites["definition:examplecookie"]["cookie"]
        self.assertEqual(guide["names"], ["examplecookie", "remember"])
        self.assertTrue(guide["site_url"].startswith("https://"))
        self.assertNotIn("cookie", sites["definition:yts"])


class ChecksTest(unittest.TestCase):
    def states(self, result, login="cookie"):
        return [c["state"] for c in wiz.checks_of(result, login)]

    def test_a_pass_passes_all_three(self):
        self.assertEqual(self.states({"ok": True}), ["passed"] * 3)

    def test_each_failure_names_the_check_that_failed(self):
        said = lambda m: {"ok": False, "message": m}
        self.assertEqual(self.states(said("a cookie is required")), ["not-run", "failed", "not-run"])
        self.assertEqual(self.states(said("the site redirected to its login page")), ["passed", "failed", "not-run"])
        self.assertEqual(self.states(said("you have unread messages")), ["passed", "failed", "not-run"])
        self.assertEqual(self.states(said("HTTP 429 too many requests")), ["failed", "not-run", "not-run"])
        self.assertEqual(self.states(said("could not reach the site")), ["failed", "not-run", "not-run"])
        self.assertEqual(self.states(said("the search returned no results")), ["passed", "passed", "failed"])

    def test_every_failure_says_why_in_words(self):
        for kind in wiz.WORDS:
            for row in wiz.checks_of({"ok": False, "message": "x"}, "cookie", kind):
                self.assertTrue(row["detail"], (kind, row))


class TestAndSaveTest(StandInTest):
    def run_one(self, fn, item):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            return fn(reelix, reelix_admin, item)

    def test_an_empty_cookie_is_not_even_sent_and_nothing_is_saved(self):
        out = self.run_one(wiz.save, with_cookie("  "))
        self.assertFalse(out["ok"])
        self.assertEqual(out["kind"], "cookie_missing")
        self.assertIsNone(out["saved"])
        self.assertEqual(self.state.items["indexers"], [])
        self.assertNotIn(("POST", "/indexers/test"), self.state.calls)

    def test_a_failing_test_saves_nothing_for_each_kind(self):
        for cookie, kind in (("examplecookie=expired", "login_redirect"), ("examplecookie=limited", "rate_limit"),
                             ("examplecookie=empty", "no_results"), ("fails", "network")):
            out = self.run_one(wiz.save, with_cookie(cookie))
            self.assertEqual((out["ok"], out["kind"], out["saved"]), (False, kind, None), cookie)
        self.assertEqual(self.state.items["indexers"], [])

    def test_a_passing_test_saves_the_site(self):
        out = self.run_one(wiz.save, with_cookie("examplecookie=made-up; remember=made-up"))
        self.assertTrue(out["ok"])
        self.assertEqual([c["state"] for c in out["checks"]], ["passed"] * 3)
        self.assertEqual(out["saved"]["name"], "Example Cookie")
        self.assertEqual(len(self.state.items["indexers"]), 1)

    def test_the_test_alone_never_saves(self):
        out = self.run_one(wiz.test, with_cookie("examplecookie=made-up"))
        self.assertTrue(out["ok"])
        self.assertEqual(self.state.items["indexers"], [])

    def test_the_cookie_is_never_in_the_answer(self):
        out = self.run_one(wiz.save, with_cookie("examplecookie=very-private-value"))
        self.assertNotIn("very-private-value", str(out))


if __name__ == "__main__":
    unittest.main()
