"""The shared app adapter contract suite (DASH-857): what every app adapter must pass before its app joins the shared
pages. A test class mixes in AdapterContract, patches services._fetch with its recorded answers in setUp, and sets
`adapter` (an instance), `saved` (the services list) and `SECRET` (the app's key, which must never appear in an answer).
The suite checks shapes and safety, not any one app's data."""
import json
import re

from starboard import app_adapters

ID = re.compile(r"^[0-9A-Za-z._:-]{1,128}$")  # the shared pages refuse any other id (shared_pages.ID)


class AdapterContract:
    SECRET = ""
    adapter = None
    saved = []
    sent = None  # a callable giving the (method, path) pairs sent so far, to prove a change of nothing sends nothing

    def test_contract_ideas_and_actions_are_known(self):
        self.assertTrue(self.adapter.id and self.adapter.name and self.adapter.service_type)
        for idea, actions in self.adapter.ideas().items():
            self.assertIn(idea, app_adapters.IDEAS)
            self.assertEqual(set(actions) - set(app_adapters.IDEAS[idea][1]), set(), idea)

    def test_contract_every_row_has_the_shared_keys_and_a_safe_id(self):
        for idea in self.adapter.ideas():
            rows = getattr(self.adapter, idea)(self.saved)
            self.assertIsInstance(rows, list, idea)
            for r in rows:
                self.assertEqual(app_adapters.ROW_KEYS[idea] - set(r), set(), (idea, r))
                self.assertRegex(str(r["id"]), ID, idea)
            if self.SECRET:
                self.assertNotIn(self.SECRET, json.dumps(rows), idea)

    def test_contract_a_change_to_something_gone_changes_nothing(self):
        for idea, actions in self.adapter.ideas().items():
            for action in actions:
                if (idea, action) in (("backups", "make"),):  # makes something new: there is nothing to be gone
                    continue
                before = list(self.sent()) if self.sent else []
                try:
                    got = getattr(self.adapter, f"{idea}_{action}")(self.saved, ["gone-0000"], "")
                except ValueError as e:  # refused in words (an id that cannot be the app's) is as good as skipped
                    self.assertTrue(str(e), (idea, action))
                    got = {"changed": 0, "done": [], "skipped": []}
                self.assertEqual((got["changed"], got["done"]), (0, []), (idea, action))
                for s in got["skipped"]:
                    self.assertTrue({"id", "name", "why"} <= set(s) and s["why"], (idea, action, s))
                if self.sent:
                    self.assertEqual([x for x in self.sent()[len(before):] if x[0] != "GET"], [], (idea, action))
