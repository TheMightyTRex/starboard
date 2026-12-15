"""Find all wanted (26 November 2026): the count, the limits and the run."""
import tempfile
import time
import unittest
from unittest import mock

from starboard import find_wanted as fw


def listing(total):
    def fake(all_services, which, kind, page=1):
        start = (page - 1) * 50
        ids = list(range(start + 1, min(total, start + 50) + 1))
        return {"items": [{"id": i} for i in ids], "total": total, "page": page, "page_size": 50}
    return fake


def wait_done(timeout=5):
    end = time.time() + timeout
    while time.time() < end:
        if fw.status().get("state") in ("done", "stopped", "failed"):
            return fw.status()
        time.sleep(0.01)
    raise AssertionError("the run did not end")


class FindWantedTest(unittest.TestCase):
    def setUp(self):
        fw._reset_for_tests()
        self.dir = tempfile.TemporaryDirectory()
        self.data = self.dir.name
        self.patches = [mock.patch.object(fw, "GAP", 0), mock.patch.object(fw.wanted, "listing", side_effect=listing(35))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        fw._reset_for_tests()
        self.dir.cleanup()

    def test_the_count_comes_first(self):
        plan = fw.preview({}, self.data, "tv")
        self.assertEqual((plan["wanted"], plan["to_search"], plan["left_out"], plan["more"]), (35, 35, 0, 0))
        self.assertEqual(plan["group"], 10)

    def test_a_run_is_ten_at_a_time_and_remembers_what_it_searched(self):
        with mock.patch.object(fw.wanted, "search") as search:
            fw.start({}, self.data, "tv")
            done = wait_done()
        self.assertEqual([len(c.args[3]) for c in search.call_args_list], [10, 10, 10, 5])
        self.assertEqual((done["state"], done["searched"], done["total"]), ("done", 35, 35))
        again = fw.preview({}, self.data, "tv")
        self.assertEqual((again["to_search"], again["left_out"]), (0, 35))  # nothing is searched twice in a day

    def test_at_most_a_hundred_in_a_run(self):
        with mock.patch.object(fw.wanted, "listing", side_effect=listing(340)):
            plan = fw.preview({}, self.data, "films")
        self.assertEqual((plan["to_search"], plan["more"], plan["wanted"]), (100, 240, 340))

    def test_one_run_at_a_time_and_a_rest_after_it(self):
        gate = mock.Mock(side_effect=lambda *a: time.sleep(0.2))
        with mock.patch.object(fw.wanted, "search", gate):
            fw.start({}, self.data, "tv")
            with self.assertRaisesRegex(ValueError, "running already"):
                fw.start({}, self.data, "films")
            wait_done()
        with self.assertRaisesRegex(ValueError, "Try again in"):
            fw.start({}, self.data, "films")

    def test_stop_ends_it_after_the_group_that_is_going(self):
        def slow(*a):
            time.sleep(0.05)
        with mock.patch.object(fw.wanted, "search", side_effect=slow), mock.patch.object(fw, "GAP", 30):
            fw.start({}, self.data, "tv")
            time.sleep(0.1)
            fw.stop()
            done = wait_done()
        self.assertEqual(done["state"], "stopped")
        self.assertLess(done["searched"], 35)

    def test_it_searches_while_download_hours_pause_downloads(self):
        # DASH-787: a search costs almost nothing, and any grab waits in the download app, so the run never waits.
        with mock.patch.object(fw.wanted, "search") as search:
            fw.start({}, self.data, "tv")
            self.assertFalse(fw.status()["waiting_for_hours"])
            done = wait_done(8)
        self.assertEqual(done["state"], "done")
        self.assertEqual(search.call_count, 4)
        self.assertFalse(done["waiting_for_hours"])
        self.assertFalse(hasattr(fw, "HOURS_POLL"))

    def test_a_failure_says_so_and_leaves_the_rest(self):
        with mock.patch.object(fw.wanted, "search", side_effect=fw.services.ServiceError("Reelix is down")):
            fw.start({}, self.data, "tv")
            done = wait_done()
        self.assertEqual((done["state"], done["said"]), ("failed", "Reelix is down"))

    def test_radio_searches_each_show_that_has_wanted_episodes(self):
        shows = [[{"id": 1, "statistics": {"wanted_count": 2}}, {"id": 2, "statistics": {"wanted_count": 0}},
                  {"id": 3, "statistics": {"wanted_count": 4}, "follow": "none"}, {"id": 4, "statistics": {"wanted_count": 1}}]]
        calls = []
        with mock.patch.object(fw.library, "reelix_of", return_value={"name": "r"}), \
                mock.patch.object(fw.library, "_pages", return_value=iter(shows)), \
                mock.patch.object(fw.services, "_api", side_effect=lambda r, path, params=None, method="GET", body=None, **k: calls.append((method, path))):
            plan = fw.preview({}, self.data, "radio")
            self.assertEqual((plan["wanted"], plan["to_search"]), (3, 2))
        with mock.patch.object(fw.library, "reelix_of", return_value={"name": "r"}), \
                mock.patch.object(fw.library, "_pages", side_effect=lambda *a, **k: iter(shows)), \
                mock.patch.object(fw.services, "_api", side_effect=lambda r, path, params=None, method="GET", body=None, **k: calls.append((method, path))):
            fw.start({}, self.data, "radio")
            wait_done()
        self.assertEqual([c for c in calls if c[0] == "POST"], [("POST", "/radio/shows/1/search"), ("POST", "/radio/shows/4/search")])


class EveryTypeTest(unittest.TestCase):
    """Search again for everything (DASH-758): the 100 shared fairly, the last run kept per type, 30 days of times."""

    def setUp(self):
        fw._reset_for_tests()
        self.dir = tempfile.TemporaryDirectory()
        self.data = self.dir.name
        sizes = {"movie": 0, "episode": 38, "album": 300, "ebook": 112, "audiobook": 23}

        def fake(all_services, which, kind, page=1):
            total, start = sizes[kind], (page - 1) * 50
            ids = list(range(start + 1, min(total, start + 50) + 1))
            return {"items": [{"id": i, "who": "Various Artists" if i % 10 else "Someone", "who_id": 7 if i % 10 else 8} for i in ids],
                    "total": total, "page": page, "page_size": 50}
        self.patches = [mock.patch.object(fw, "GAP", 0), mock.patch.object(fw.wanted, "listing", side_effect=fake),
                        mock.patch.object(fw.library, "reelix_of", return_value=None)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        fw._reset_for_tests()
        self.dir.cleanup()

    def test_the_hundred_is_shared_fairly(self):
        share = fw.fair_shares({"films": 0, "tv": 38, "music": 4271, "books": 112, "audiobooks": 23, "radio": 3})
        self.assertEqual(sum(share.values()), 100)
        self.assertEqual((share["films"], share["radio"], share["audiobooks"]), (0, 3, 23))
        self.assertTrue(all(24 <= share[t] <= 25 for t in ("tv", "music", "books")), share)
        self.assertEqual(fw.fair_shares({"tv": 5, "music": 7}), {"tv": 5, "music": 7})

    def test_one_run_covers_every_type_and_keeps_the_last_run_per_type(self):
        plan = fw.preview({}, self.data, "all")
        self.assertEqual(plan["to_search"], 100)
        self.assertEqual({t["tab"]: t["to_search"] for t in plan["types"]}, {"films": 0, "tv": 26, "music": 26, "books": 25, "audiobooks": 23, "radio": 0})
        with mock.patch.object(fw.wanted, "search") as search:
            fw.start({}, self.data, "all")
            done = wait_done()
        self.assertEqual((done["state"], done["searched"]), ("done", 100))
        self.assertEqual({c.args[2] for c in search.call_args_list}, {"episode", "album", "ebook", "audiobook"})
        self.assertTrue(all(len(c.args[3]) <= 10 for c in search.call_args_list))  # each group is one type, ten at most
        runs = fw.last_runs(self.data)
        self.assertEqual(sorted(runs), ["audiobooks", "books", "music", "tv"])
        self.assertEqual((runs["tv"]["searched"], runs["tv"]["state"], runs["tv"]["still_wanted"]), (26, "done", 38))
        self.assertIsNone(runs["tv"]["sent"])  # no Reelix to ask its history: said as unknown, not as none

    def test_search_times_are_kept_thirty_days_and_the_oldest_go_first(self):
        now = time.time()
        fw.remember(self.data, "tv", [1, 2])
        seen = fw.searched(self.data)
        seen.update({"tv:3": now - 2 * 86400, "tv:4": now - 40 * 86400})
        fw._write(fw._file(self.data), seen)
        kept = fw.searched(self.data)
        self.assertIn("tv:3", kept)
        self.assertNotIn("tv:4", kept)  # older than 30 days is dropped
        per, take = fw._plan({}, self.data, "tv")
        self.assertNotIn(1, per["tv"][2])  # searched today: waits a day
        self.assertEqual(per["tv"][2][-1], 3)  # searched two days ago: after the ones never searched

    def test_one_artist_who_makes_up_most_of_a_list_is_named(self):
        got = fw.wanted.listing({}, "missing", "album", 1)
        most = fw.most_by(got["items"], got["total"])
        self.assertEqual((most["who"], most["who_id"], most["about"]), ("Various Artists", 7, 270))
        self.assertIsNone(fw.most_by(got["items"][:5], 5))  # too short a list to say

    def test_the_summary_gives_each_type(self):
        fw.remember(self.data, "music", [3])
        s = fw.summary({}, self.data)
        music = next(t for t in s["types"] if t["tab"] == "music")
        self.assertEqual((music["wanted"], len(music["oldest"])), (300, 3))
        self.assertNotIn(3, [w["id"] for w in music["oldest"]])  # the one searched just now is not among the oldest
        self.assertIsNotNone(music["last_searched"])
        radio = next(t for t in s["types"] if t["tab"] == "radio")
        self.assertTrue(radio["error"])  # no Reelix for radio: said, and the rest still answer


if __name__ == "__main__":
    unittest.main()
