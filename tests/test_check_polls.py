"""Tests for tools/check_polls.py (DASH-694): every timer in web/js stops while the tab is hidden, or is allowed with a reason."""
import importlib.util
import pathlib
import re
import tempfile
import unittest

TOOL = pathlib.Path(__file__).resolve().parent.parent / "tools" / "check_polls.py"
spec = importlib.util.spec_from_file_location("check_polls", TOOL)
polls = importlib.util.module_from_spec(spec)
spec.loader.exec_module(polls)


def states(js, allowed=()):
    """The state of each timer in one made-up script: guarded, allowed, short or unguarded."""
    with tempfile.TemporaryDirectory() as d:
        base = pathlib.Path(d)
        (base / "web" / "js").mkdir(parents=True)
        f = base / "web" / "js" / "page.js"
        f.write_text(js)
        rules = [(p, re.compile(rx), why) for p, rx, why in allowed]
        return [x[3] for x in polls.audit([f], base, rules)]


class PollAuditTest(unittest.TestCase):
    def test_interval_without_a_guard_fails(self):
        self.assertEqual(states("setInterval(() => load(), 5000);"), ["unguarded"])

    def test_interval_that_checks_the_tab_passes(self):
        self.assertEqual(states("setInterval(() => { if (!document.hidden) load(); }, 5000);"), ["guarded"])

    def test_named_tick_that_checks_the_tab_passes(self):
        self.assertEqual(states("const tick = () => {\n  if (document.hidden) return;\n  load();\n};\nsetInterval(tick, 3000);"), ["guarded"])

    def test_recursive_timeout_poll_needs_when_visible(self):
        self.assertEqual(states("function look() { api('/x'); setTimeout(look, 2000); }"), ["unguarded"])
        self.assertEqual(states("function look() { api('/x'); setTimeout(() => whenVisible(look), 2000); }"), ["guarded"])

    def test_sleeping_loop_needs_visible_after_the_sleep(self):
        bad = "for (;;) {\n  await new Promise((r) => setTimeout(r, 3000));\n  await api('/x');\n}"
        good = "for (;;) {\n  await new Promise((r) => setTimeout(r, 3000));\n  await visible();\n  await api('/x');\n}"
        self.assertEqual(states(bad), ["unguarded"])
        self.assertEqual(states(good), ["guarded"])

    def test_short_waits_are_not_polls(self):
        self.assertEqual(states("setTimeout(() => input.focus(), 50);\nsetTimeout(save, 600);"), ["short", "short"])

    def test_a_guard_word_in_a_comment_or_string_does_not_count(self):
        self.assertEqual(states("setInterval(() => load(), 5000); // document.hidden"), ["unguarded"])
        self.assertEqual(states("setInterval(() => say('document.hidden'), 5000);"), ["unguarded"])

    def test_the_allow_list_names_a_line_and_a_reason(self):
        js = "setTimeout(() => URL.revokeObjectURL(u), 1000);"
        self.assertEqual(states(js, [("web/js/*", "revokeObjectURL", "frees a link")]), ["allowed"])
        self.assertEqual(states(js, [("web/js/other.js", "revokeObjectURL", "frees a link")]), ["unguarded"])

    def test_event_source_and_a_looping_animation_frame_are_caught(self):
        self.assertEqual(states("const s = new EventSource('/x');"), ["unguarded"])
        self.assertEqual(states("function draw() { paint(); requestAnimationFrame(draw); }\nrequestAnimationFrame(draw);"), ["unguarded"])
        self.assertEqual(states("function draw() { paint(); }\nrequestAnimationFrame(draw);"), [])

    def test_every_allow_list_line_has_a_reason(self):
        for line in polls.ALLOWED.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                self.assertEqual(len(line.split("\t")), 3, line)

    def test_every_timer_in_the_app_stops_in_a_hidden_tab(self):
        root = TOOL.parent.parent / "web" / "js"
        bad = [f"{r}:{n}" for r, n, _k, s, _t in polls.audit(polls.js_files(root), root.parent.parent, polls.load_allowed()) if s == "unguarded"]
        self.assertEqual(bad, [], "these timers keep running in a hidden tab: guard them or allow them in tools/polls-allowed.txt")

    def test_the_helpers_exist_in_common_js(self):
        text = (TOOL.parent.parent / "web" / "js" / "common.js").read_text()
        self.assertIn("function visible()", text)
        self.assertIn("function whenVisible(", text)


if __name__ == "__main__":
    unittest.main()
