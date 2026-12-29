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
        self.assertEqual(self.states(said("unsupported: the login page shows a image captcha, which Reelix cannot solve")), ["passed", "failed", "not-run"])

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


FUTURE = "2999-01-01T10:03:00Z"


class StateTest(unittest.TestCase):
    def state(self, **status):
        return wiz.state_of({"enabled": True, "status": {"failure_count": 3, **status}})

    def test_reelix_says_the_state(self):
        s = self.state(state="paused", paused_until=FUTURE, failure_kind="network", failure_message="Reelix could not reach the site.")
        self.assertEqual((s["state"], s["until"], s["message"]), ("paused", FUTURE, "Reelix could not reach the site."))
        self.assertEqual(self.state(state="needs_attention", failure_kind="cookie_missing")["state"], "needs_attention")
        self.assertEqual(self.state(state="working")["state"], "working")

    def test_an_older_reelix_gets_the_same_words_from_its_last_failure(self):
        old = self.state(last_failure_reason="a cookie is required", disabled_until=FUTURE)
        self.assertEqual((old["state"], old["kind"]), ("needs_attention", "cookie_missing"))
        self.assertIn("cookie", old["message"])
        paused = self.state(last_failure_reason="could not reach the site", disabled_until=FUTURE)
        self.assertEqual((paused["state"], paused["until"]), ("paused", FUTURE))
        self.assertEqual(self.state(last_failure_reason="could not reach the site", disabled_until="2001-01-01T00:00:00Z")["state"], "working")

    def test_off_and_broken_sites(self):
        self.assertEqual(wiz.state_of({"enabled": False})["state"], "off")
        self.assertEqual(wiz.state_of({"enabled": True, "error": "no such definition"})["state"], "needs_attention")


class ResetTest(StandInTest):
    def add_paused(self):
        item = self.state.add("indexers", "definition:examplecookie", "Example Cookie", {"cookie": "examplecookie=x"})
        item["status"] = {"failure_count": 5, "disabled_until": FUTURE, "last_failure_reason": "could not reach the site"}
        return item

    def test_reset_clears_the_pause_and_the_list_says_working(self):
        item = self.add_paused()
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            self.assertEqual(reelix_admin.listing(reelix, "indexers")["items"][0]["site_state"]["state"], "paused")
            wiz.reset(reelix, reelix_admin, item["id"])
            self.assertEqual(reelix_admin.listing(reelix, "indexers")["items"][0]["site_state"]["state"], "working")
        self.assertIn(("POST", f"/indexers/{item['id']}/reset"), self.state.calls)

    def test_a_reelix_without_the_route_says_to_update(self):
        item = self.add_paused()
        self.state.has_reset = False
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            with self.assertRaises(ValueError) as e:
                wiz.reset(reelix, reelix_admin, item["id"])
        self.assertIn("Update Reelix", str(e.exception))

    def test_a_site_that_is_gone_says_so(self):
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            with self.assertRaises(ValueError) as e:
                wiz.reset(reelix, reelix_admin, 999)
        self.assertIn("no longer has that site", str(e.exception))

    def test_testing_a_saved_site_does_not_ask_for_its_cookie_again(self):
        item = self.add_paused()
        with reelix_admin.Visit(self.base, PASSWORD) as reelix:
            out = wiz.test(reelix, reelix_admin, {"id": item["id"], "implementation": item["implementation"], "name": "Example Cookie",
                                                  "settings": {"cookie": "********"}})
        self.assertTrue(out["ok"])


if __name__ == "__main__":
    unittest.main()
