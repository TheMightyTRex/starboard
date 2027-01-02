"""Search all (DASH-1050): every wanted item with no limit of 100, paced, backing off, results in memory only."""
import os
import tempfile
import time
import unittest
from unittest import mock

from starboard import find_wanted as fw, services


def listing(total):
    def fake(all_services, which, kind, page=1):
        start = (page - 1) * 50
        ids = list(range(start + 1, min(total, start + 50) + 1))
        return {"items": [{"id": i, "title": f"Title {i}", "detail": "d"} for i in ids], "total": total, "page": page, "page_size": 50}
    return fake


def wait_end(timeout=8):
    end = time.time() + timeout
    while time.time() < end:
        if fw.status().get("state") in ("done", "stopped", "failed", "cancelled"):
            return fw.status()
        time.sleep(0.01)
    raise AssertionError("the run did not end")


def busy(status, after=None):
    err = services.ServiceError("busy")
    err.status = status
    err.retry_after = after
    return err


class SearchAllTest(unittest.TestCase):
    def setUp(self):
        fw._reset_for_tests()
        self.dir = tempfile.TemporaryDirectory()
        self.data = self.dir.name
        self.patches = [mock.patch.object(fw, "GAP", 0), mock.patch.object(fw.wanted, "listing", side_effect=listing(340)),
                        mock.patch.object(fw, "_found", return_value=set())]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        fw._reset_for_tests()
        self.dir.cleanup()

    def test_it_searches_every_item_with_no_limit_of_a_hundred(self):
        plan = fw.preview({}, self.data, "films", everything=True)
        self.assertEqual((plan["to_search"], plan["more"], plan["max_run"]), (340, 0, None))
        with mock.patch.object(fw.wanted, "search") as search:
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual((done["state"], done["searched"], done["total"]), ("done", 340, 340))
        self.assertEqual(max(len(c.args[3]) for c in search.call_args_list), 10)  # still ten at a time
        self.assertEqual(len(done["results"]), 340)
        self.assertEqual(done["counts"], {"searched": 340})
        self.assertEqual(done["results"][0]["title"], "Title 1 · d")

    def test_everything_goes_across_types_without_a_share(self):
        plan = fw.preview({}, self.data, "all", everything=True)
        self.assertEqual(plan["to_search"], 340 * 5)  # five types of 340; radio has no service here

    def test_the_normal_run_keeps_its_limit_and_has_no_results(self):
        with mock.patch.object(fw.wanted, "search"):
            fw.start({}, self.data, "films")
            done = wait_end()
        self.assertEqual(done["total"], 100)
        self.assertNotIn("results", done)

    def test_a_busy_app_is_waited_for_by_its_retry_after_then_the_run_goes_on(self):
        calls, naps = [], []
        def search(all_services, which, kind, ids):
            calls.append(len(calls))
            if len(calls) == 2:
                raise busy(429, 7)
        with mock.patch.object(fw.wanted, "search", side_effect=search), mock.patch.object(fw, "_nap", side_effect=lambda s, sl: naps.append(s)):
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual(done["state"], "done")
        self.assertIn(7, naps)  # waited as long as it asked
        self.assertEqual(done["counts"], {"searched": 340})

    def test_it_stops_cleanly_and_says_why_when_the_limit_stays(self):
        calls = []
        def search(all_services, which, kind, ids):
            calls.append(1)
            if len(calls) > 2:
                raise busy(429, 999)
        with mock.patch.object(fw.wanted, "search", side_effect=search), mock.patch.object(fw, "_nap"):
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual(done["state"], "stopped")
        self.assertTrue(done["limit"])
        self.assertIn("request limit", done["said"])
        self.assertEqual(len(calls), 2 + fw.BACKOFF_TRIES + 1)  # no hammering: the tries are counted
        self.assertEqual(done["counts"], {"searched": 20, "skipped": 320})
        # the next run is not allowed at once after a limit
        with self.assertRaises(ValueError):
            fw.start({}, self.data, "films", everything=True)

    def test_already_searching_and_failures_are_marked_per_group(self):
        calls = []
        def search(all_services, which, kind, ids):
            calls.append(1)
            if len(calls) == 1:
                raise busy(409)
            if len(calls) == 2:
                raise busy(500)
        with mock.patch.object(fw.wanted, "search", side_effect=search):
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual(done["counts"], {"busy": 10, "failed": 10, "searched": 320})

    def test_three_failed_groups_in_a_row_end_the_run(self):
        with mock.patch.object(fw.wanted, "search", side_effect=busy(500)):
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual(done["state"], "failed")
        self.assertEqual(done["counts"]["failed"], 30)

    def test_what_reelix_sent_is_marked_found(self):
        with mock.patch.object(fw.wanted, "search"), mock.patch.object(fw, "_found", return_value={("films", 3)}):
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual(done["counts"]["found"], 1)
        self.assertEqual([r["id"] for r in done["results"] if r["outcome"] == "found"], [3])

    def test_discard_stops_and_frees_the_results(self):
        gate = []
        def search(all_services, which, kind, ids):
            gate.append(1)
            if len(gate) == 2:
                fw.discard()
        with mock.patch.object(fw.wanted, "search", side_effect=search):
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual(done["state"], "cancelled")
        self.assertEqual(done["results"], [])
        self.assertEqual(fw._results, [])
        self.assertEqual(len(gate), 2)
        # nothing of the results is on disk: only the search times
        files = [os.path.join(d, f) for d, _, fs in os.walk(self.data) for f in fs]
        self.assertEqual([os.path.basename(f) for f in files], ["find-wanted.json"])

    def test_a_run_nobody_watches_stops_and_results_are_freed_later(self):
        with mock.patch.object(fw, "WATCH_TIMEOUT", -1), mock.patch.object(fw.wanted, "search"):
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual(done["state"], "cancelled")
        with mock.patch.object(fw.wanted, "search"):
            fw._reset_for_tests()
            fw.start({}, self.data, "films", everything=True)
            wait_end()
        with mock.patch.object(fw, "KEEP_RESULTS", -1):
            self.assertEqual(fw.status(), {})
        self.assertEqual(fw._results, [])

    def test_stop_keeps_what_was_done_and_needs_no_rest(self):
        n = []
        def search(all_services, which, kind, ids):
            n.append(1)
            if len(n) == 3:
                fw.stop()
        with mock.patch.object(fw.wanted, "search", side_effect=search):
            fw.start({}, self.data, "films", everything=True)
            done = wait_end()
        self.assertEqual((done["state"], done["counts"]), ("stopped", {"searched": 30, "skipped": 310}))
        with mock.patch.object(fw.wanted, "search"):
            fw.start({}, self.data, "films", everything=True)  # not blocked by a rest
            wait_end()


if __name__ == "__main__":
    unittest.main()
