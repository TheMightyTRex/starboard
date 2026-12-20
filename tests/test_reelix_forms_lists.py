"""Settings, Reelix, Information: Language of details and Region are lists with plain names (owner, 10 November
2026), and an empty Region (Reelix's default) saves instead of failing 'not in the form it needs'. Drawn from the
shared settings model since DASH-856."""
import unittest

from starboard import reelix_forms as rf
from starboard import settings_schema as ss


class FakeReelix:
    def __init__(self, current):
        self.current, self.put = current, None

    def call(self, method, path, body=None):
        if method == "PUT":
            self.put = body
            self.current = {**self.current, **body}
        return 200, self.current


def save(reelix, page, values):
    current, _ = rf.read(reelix, page)
    return rf.write(reelix, page, ss.clean(ss.check(rf.schema(page, current)), values, current), current)


class InformationListsTest(unittest.TestCase):
    def test_an_empty_region_saves(self):
        r = FakeReelix({"language": "en-US", "region": None})
        save(r, "information", {"language": "en-GB", "region": ""})
        self.assertEqual((r.put["language"], r.put["region"]), ("en-GB", None))

    def test_the_lists_have_plain_names_and_keep_reelixs_own_value(self):
        r = FakeReelix({"language": "eo", "region": None})
        current, _ = rf.read(r, "information")
        s = ss.check(rf.schema("information", current))
        lang, region = s["groups"][0]["fields"]
        self.assertIn({"value": "en-GB", "label": "English (United Kingdom), en-GB"}, lang["choices"])
        self.assertEqual(lang["choices"][0]["label"], "eo (as Reelix has it now)")
        self.assertEqual((ss.view(s, current)["values"]["region"], region["choices"][0]["value"]), ("", ""))
        save(r, "information", {"language": "eo"})  # Reelix's own value can be kept
        self.assertEqual(r.put["language"], "eo")

    def test_every_reelix_page_has_a_schema_and_saves_behind_its_admin_password(self):
        for page in rf.PAGES:
            s = ss.check(rf.schema(page, {}))
            self.assertEqual({f["gate"] for _, f in ss.fields(s)}, {"app-admin"}, page)


if __name__ == "__main__":
    unittest.main()
