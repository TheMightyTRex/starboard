"""Bazarr's tasks on the shared pages (DASH-890, MAYBES.md M72): read and Run now, as a throwaway Bazarr 1.6.3 answered.
Its schedule, options and wanted lists stay in Bazarr, so nothing else is offered."""
import json
import unittest
from unittest import mock

from starboard import app_adapters, services, shared_pages

BAZARR = {"id": "bazarr", "name": "Bazarr", "type": "bazarr", "url": "http://192.168.1.9:6767", "api_key": "made-up-bazarr-key", "enabled": True}


class BazarrStandIn:
    def __init__(self):
        self.seen = []
        self.tasks = [{"interval": "every 6 hours", "job_id": "wanted_search_missing_subtitles_movies", "job_running": False,
                       "name": "Search for Missing Movies Subtitles", "next_run_in": "in 5 hours", "next_run_time": "in 5 hours"},
                      {"interval": "every 60 minutes", "job_id": "update_series", "job_running": True, "name": "Sync with Sonarr",
                       "next_run_in": "in 59 minutes", "next_run_time": "in 59 minutes"},
                      {"interval": "every 24 hours", "job_id": "cache_cleanup", "job_running": False, "name": "Cache Maintenance"},
                      {"job_id": "../bad", "name": "Not a task"}, "junk"]

    def __call__(self, url, method, body, headers, timeout, **kw):
        """jsonhttp.request for services._api: (status, answer)."""
        self.seen.append((method, url, body, headers.get("X-Api-Key")))
        if url.endswith("/api/system/tasks") and method == "GET":
            return 200, {"data": self.tasks}
        if url.endswith("/api/system/tasks") and method == "POST":
            return 204, None
        raise OSError("The stand-in has no answer")


class BazarrTasks(unittest.TestCase):
    def setUp(self):
        self.server = BazarrStandIn()
        p = mock.patch.object(services.jsonhttp, "request", side_effect=self.server)
        p.start()
        self.addCleanup(p.stop)
        self.on = app_adapters.load("bazarr")

    def test_only_tasks_with_run_now_are_offered(self):
        self.assertEqual(self.on.ideas(), {"tasks": ["run"]})
        ov = shared_pages.overview([BAZARR], "bazarr")
        self.assertEqual((ov["ready"], [i["id"] for i in ov["ideas"]]), (True, ["tasks"]))
        self.assertFalse(shared_pages.overview([], "bazarr")["ready"])

    def test_the_rows_say_when_each_runs_next(self):
        rows = self.on.tasks([BAZARR])
        self.assertEqual([r["id"] for r in rows], ["wanted_search_missing_subtitles_movies", "update_series", "cache_cleanup"])
        self.assertEqual(rows[0], {"id": "wanted_search_missing_subtitles_movies", "name": "Search for Missing Movies Subtitles",
                                   "group": "Subtitles", "state": "idle", "when": "every 6 hours, next in 5 hours", "last": ""})
        self.assertEqual((rows[1]["group"], rows[1]["state"], rows[2]["group"], rows[2]["when"]), ("Reelix", "running", "Upkeep", "every 24 hours"))
        self.assertEqual(self.server.seen[0][3], "made-up-bazarr-key")
        self.assertNotIn("made-up", self.server.seen[0][1], "the key is never in the address")

    def test_run_now_starts_the_idle_ones_and_says_why_not_for_the_rest(self):
        got = self.on.tasks_run([BAZARR], ["wanted_search_missing_subtitles_movies", "update_series", "gone"])
        self.assertEqual(got["done"], [{"id": "wanted_search_missing_subtitles_movies", "name": "Search for Missing Movies Subtitles"}])
        self.assertEqual([s["why"] for s in got["skipped"]], ["It is running already", "That task is not there any more"])
        posts = [x for x in self.server.seen if x[0] == "POST"]
        self.assertEqual([(x[1], x[2]) for x in posts], [("http://192.168.1.9:6767/api/system/tasks", {"taskid": "wanted_search_missing_subtitles_movies"})])

    def test_no_change_needs_more_than_run_now(self):
        self.assertEqual(app_adapters.RISK.get(("tasks", "run"), "none"), "none")
        self.assertFalse(callable(getattr(self.on, "tasks_schedule", None)), "Bazarr's schedule stays in Bazarr")


if __name__ == "__main__":
    unittest.main()
