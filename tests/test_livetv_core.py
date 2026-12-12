"""Live TV lives in its plug-in (DASH-752): a Starboard without Live TV loads none of its code, lists no Live TV job,
and Run Live TV now goes to the plug-in, or answers 404 when Live TV is not added."""
import os
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from starboard import jobs, livetv_move  # noqa: E402


def _app(extras, data_dir):
    cfg = types.SimpleNamespace(data={"extras": extras, "services": []}, data_dir=data_dir)
    app = types.SimpleNamespace(config=cfg, data_dir=data_dir, port=8095, network_info=lambda _ip: {"addresses": []})
    app.jobs = mock.Mock()
    return app


class NoLiveTvCode(unittest.TestCase):
    def test_jobs_and_server_do_not_load_live_tv(self):
        code = ("import sys; import starboard.jobs, starboard.server; "
                "print(sorted(m for m in sys.modules if m.startswith('starboard.livetv')))")
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr[-500:])
        self.assertEqual(out.stdout.strip(), "[]")


class JobList(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def keys(self, extras):
        with mock.patch("starboard.power_hold.on_change"):
            j = jobs.Jobs(_app(extras, self.tmp.name))
        return [row["key"] for row in j.status()["jobs"]]

    def test_no_live_tv_job_when_live_tv_does_not_run_here(self):
        self.assertNotIn("livetv", self.keys({"livetv": False}))

    def test_live_tv_job_while_it_still_runs_inside_starboard(self):
        self.assertIn("livetv", self.keys({"livetv": True}))


class RunNow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        livetv_move._active.clear()

    def test_plugin_runs_its_own_action(self):
        app = _app({"livetv": False}, self.tmp.name)
        with mock.patch.object(livetv_move, "plugin_state", return_value="enabled"), \
                mock.patch("starboard.plugin_cards.action") as action:
            self.assertEqual(livetv_move.run_now(app), "plugin")
        action.assert_called_once_with(self.tmp.name, "livetv", "run")
        app.jobs.run_soon.assert_not_called()

    def test_inside_starboard_runs_the_job(self):
        app = _app({"livetv": True}, self.tmp.name)
        with mock.patch.object(livetv_move, "plugin_state", return_value=None):
            self.assertEqual(livetv_move.run_now(app), "starboard")
        app.jobs.run_soon.assert_called_once_with("livetv", force=True)

    def test_not_added_is_not_found(self):
        app = _app({"livetv": False}, self.tmp.name)
        with mock.patch.object(livetv_move, "plugin_state", return_value=None), self.assertRaises(LookupError):
            livetv_move.run_now(app)


if __name__ == "__main__":
    unittest.main()
