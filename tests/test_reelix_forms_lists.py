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


class WhereLists(FakeReelix):
    """Reelix with its quality profiles and folders for each kind (DASH-892); an older one has no music lists."""
    LISTS = {"/qualityprofiles": [{"id": 1, "name": "HD"}, {"id": 2, "name": "4K"}],
             "/qualityprofiles?kind=ebook": [{"id": 7, "name": "EPUB"}],
             "/qualityprofiles?kind=audiobook": [{"id": 8, "name": "M4B"}],
             "/rootfolders": [{"id": 3, "path": "/data/media/movies", "media_kind": "movie"},
                              {"id": 4, "path": "/data/media/tv", "media_kind": "series"},
                              {"id": 5, "path": "/data/media/films-4k", "media_kind": "movie"}],
             "/bookrootfolders": {"items": [{"id": 1, "path": "/data/media/books", "kind": "ebook"},
                                            {"id": 2, "path": "/data/media/audiobooks", "kind": "audiobook"}]}}

    def call(self, method, path, body=None):
        from starboard import reelix_setup
        if method == "GET" and path in self.LISTS:
            return 200, self.LISTS[path]
        if method == "GET" and path != "/settings/requests":
            raise reelix_setup.ReelixError(f"Reelix said 404 for {path}")
        return super().call(method, path, body)


class RequestDefaultsTest(unittest.TestCase):
    """Requests, Where requests go (DASH-892): the folder and quality profile for each kind, from Reelix's own lists."""

    def held(self):
        return {"movie": {"profile_id": 1, "root_folder_id": 3, "tags": [9]}, "movie_4k": {"profile_id": None, "root_folder_id": None, "tags": []},
                "series": {"profile_id": 6, "root_folder_id": None, "tags": []}, "book_ebook": {}, "search_on_approve": True}

    def test_the_choices_come_from_reelix_for_each_kind(self):
        r = WhereLists(self.held())
        current, _ = rf.read(r, "requests")
        s = ss.check(rf.schema("requests", current))
        f = {x["key"]: x for _, x in ss.fields(s)}
        self.assertEqual([c["value"] for c in f["movie_folder"]["choices"]], ["", "3", "5"], "films' folders only")
        self.assertEqual([c["label"] for c in f["series_folder"]["choices"]], ["Reelix's first one", "/data/media/tv"])
        self.assertEqual([c["value"] for c in f["book_audiobook_profile"]["choices"]], ["", "8"])
        self.assertEqual(f["music_folder"]["choices"], [{"value": "", "label": "Reelix's first one"}], "an older Reelix: its first only")
        self.assertEqual(f["series_profile"]["choices"][1]["label"], "One Reelix no longer has (number 6)")
        shown = ss.view(s, current)["values"]
        self.assertEqual((shown["movie_profile"], shown["movie_folder"], shown["movie_4k_folder"]), ("1", "3", ""))
        self.assertNotIn(rf._LISTS, shown)
        self.assertEqual({f["gate"] for _, f in ss.fields(s)}, {"app-admin"})

    def test_a_save_puts_each_choice_under_its_kind_and_keeps_the_rest(self):
        r = WhereLists(self.held())
        save(r, "requests", {"movie_folder": "5", "movie_4k_profile": "2", "movie_profile": ""})
        self.assertEqual(r.put["movie"], {"profile_id": None, "root_folder_id": 5, "tags": [9]})
        self.assertEqual(r.put["movie_4k"], {"profile_id": 2, "root_folder_id": None, "tags": []})
        self.assertEqual(r.put["series"], {"profile_id": 6, "root_folder_id": None, "tags": []}, "unchanged, even one Reelix no longer has")
        self.assertTrue(r.put["search_on_approve"])
        self.assertFalse([k for k in r.put if k.endswith(("_profile", "_folder")) or k == rf._LISTS], "nothing of the page's own is sent")

    def test_a_choice_that_is_not_on_the_list_is_refused(self):
        r = WhereLists(self.held())
        current, _ = rf.read(r, "requests")
        with self.assertRaises(ss.Invalid):
            ss.clean(ss.check(rf.schema("requests", current)), {"movie_folder": "4"}, current)


if __name__ == "__main__":
    unittest.main()
