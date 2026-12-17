"""Post-import audiobook tidy (DASH-837), with real cases from the 16 December 2026 library and a fake Audiobookshelf."""
import json
import os
import tempfile
import unittest

from starboard import audiobook_tidy as at

OLD = {"title": "Deluge [B0CYNPNVDC]", "subtitle": "Rivers of London, Book 9", "authors": [{"name": "Ken Macleod"}], "language": None,
       "narrators": [], "series": []}


class Tidy(unittest.TestCase):
    def test_plan_cleans_and_fills(self):
        ch = at.plan_item(OLD, ["Scott Fleming"], ["Ken MacLeod"])
        self.assertEqual(ch["title"]["new"], "Deluge")
        self.assertEqual(ch["authors"]["new"], ["Ken MacLeod"])
        self.assertEqual(ch["language"]["new"], "English")
        self.assertEqual(ch["narrators"]["new"], ["Scott Fleming"])
        self.assertEqual(ch["series"]["new"], [("Rivers of London", "9")])

    def test_clean_item_and_no_guessing(self):
        md = {"title": "Footfall", "subtitle": "", "authors": [{"name": "Larry Niven"}], "language": "English", "narrators": ["A B"], "series": []}
        self.assertEqual(at.plan_item(md), {})
        md["subtitle"] = "A Novel of the Commonwealth"
        self.assertNotIn("series", at.plan_item(md))

    def test_run_apply_and_undo(self):
        items = {"i1": {"media": {"metadata": dict(OLD), "audioFiles": []}}}
        sent = []

        def call(path, method="GET", body=None):
            if path == "/api/libraries":
                return {"libraries": [{"id": "L", "mediaType": "book"}]}
            if path.startswith("/api/libraries/L/items"):
                return {"results": [{"id": "i1", "addedAt": 2_000_000_000_000, "relPath": "a/b", "media": {"metadata": {"authorName": "Ken MacLeod"}}}]}
            if method == "PATCH":
                sent.append(body)
                return {}
            return items[path.rsplit("/", 1)[1]]
        led = os.path.join(tempfile.mkdtemp(), "l.json")
        self.assertEqual(len(at.run(call, 0, False, led)), 1)
        self.assertEqual(sent, [])  # a dry run writes nothing
        at.run(call, 0, True, led)
        self.assertEqual(sent[0]["metadata"]["title"], "Deluge")
        at.undo(call, led)
        self.assertEqual(sent[1]["metadata"]["title"], "Deluge [B0CYNPNVDC]")
        with open(led) as f:
            self.assertEqual(json.load(f)[0]["id"], "i1")


if __name__ == "__main__":
    unittest.main()
