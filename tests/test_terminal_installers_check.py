"""Check your answers in the Run first script and the installer (DASH-630, docs/WIZARD.md section 10, TERMINAL.md section 4):
before anything changes, one numbered line for each answer; Enter names what it does; a number asks that question again
and then comes back to the answers; n changes nothing; a wrong answer starts "There is a problem". Answers are typed
through the scripts' IN, in plain mode; nothing is installed."""
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUN_FIRST = (ROOT / "run-first.sh").read_text(encoding="utf-8")
INSTALL = (ROOT / "install.sh").read_text(encoding="utf-8")

PRELUDE = """set -uo pipefail
IN=/dev/stdin; TTY=""; PLAIN=1; NO_COLOR=1; LOG=/dev/null; STOP_FILE=""
err() { echo "Error $1"; }
"""


def bash(body, answers):
    done = subprocess.run(["bash", "-c", body], input=answers, capture_output=True, text=True, timeout=30,
                          env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "TERM": "dumb", "LANG": "C.UTF-8"})
    return done.stdout + done.stderr


def loop(script, start):
    """The script's own step loop, cut from it."""
    i = script.index(start)
    return script[i:script.index("\ndone\n", i) + 6]


def run_first(call, answers, need=False):
    part = RUN_FIRST[RUN_FIRST.index("# terminal-frame: start"):RUN_FIRST.index("# Run it ---")]
    stub = 'check() { NEED=(); FIX=(); FIX_NAME=(); %s }\n' % ('NEED=(git);' if need else '')
    setup = ('STEPS=9\nTITLES=("" "Welcome" "Where you are" "Your keyboard" "Check this computer" "Check your answers" '
             '"Install what is missing" "Download Starboard" "Ready to install" "Install Starboard" "Done")\n'
             'DIR=/nonexistent/starboard; FINISH=browser; ASK=1\n')
    return bash(PRELUDE + setup + part + stub + 'CHOSEN_TZ=Europe/London; CHOSEN_KB=gb\n' + call, answers)


class RunFirstCheckYourAnswers(unittest.TestCase):
    def test_a_step_before_anything_changes_with_a_numbered_line_for_each_answer(self):
        titles = RUN_FIRST[RUN_FIRST.index("TITLES=("):RUN_FIRST.index(")", RUN_FIRST.index("TITLES=("))]
        self.assertLess(titles.index('"Check this computer" "Check your answers" "Install what is missing"'), len(titles))
        self.assertIn("STEPS=9", RUN_FIRST)
        out = run_first('step_5; echo "rc=$?"', "\n")
        self.assertIn("Check your answers", out)
        for line in ("1. Finish set-up: In a browser", "2. Where you are:", "(Europe/London)", "3. Your keyboard: "):
            self.assertIn(line, out)
        self.assertIn("Nothing has changed yet.", out)
        self.assertIn("Enter to download Starboard, or a number from 1 to 3 to change that answer:", out)
        self.assertIn("rc=0", out)

    def test_enter_names_the_install_when_something_is_missing(self):
        out = run_first('step_5; echo "rc=$?"', "\n", need=True)
        self.assertIn("Enter to install what is missing", out)

    def test_a_number_asks_that_question_again(self):
        out = run_first('step_5; echo "rc=$? goto=$GOTO back=$BACK_TO_CHECK"', "2\n")
        self.assertIn("rc=12 goto=2 back=1", out)

    def test_a_wrong_answer_says_there_is_a_problem_and_asks_again(self):
        out = run_first('step_5; echo "rc=$?"', "9\n\n")
        self.assertIn("There is a problem. Enter a number from 1 to 3, or press Enter to download Starboard.", out)
        self.assertIn("rc=0", out)

    def test_n_changes_nothing(self):
        out = run_first('step_5; echo "rc=$?"', "n\n")
        self.assertIn("Nothing was changed.", out)
        self.assertNotIn("rc=", out)

    def test_the_changed_answer_comes_back_to_the_answers(self):
        # The script's loop with steps that only say they ran: 5 sends the person to 2 once, then carries on.
        body = ('STEPS=9; n=1; CHECK_STEP=5; BACK_TO_CHECK=0; GOTO=0; went=0\n'
                'for i in 1 2 3 4 6 7 8; do eval "step_$i() { echo ran $i; }"; done\n'
                'step_5() { echo ran 5; if [ "$went" = 0 ]; then went=1; GOTO=2; BACK_TO_CHECK=1; return 12; fi; BACK_TO_CHECK=0; }\n'
                + loop(RUN_FIRST, 'while [ "$n" -lt "$STEPS" ]; do'))
        ran = [line.split()[1] for line in bash(body, "").splitlines() if line.startswith("ran ")]
        self.assertEqual(ran, ["1", "2", "3", "4", "5", "2", "5", "6", "7", "8"])

    def test_the_symbols_line_says_optional(self):
        self.assertIn('ask "Your symbols (optional):"', RUN_FIRST)


def install(call, answers, ask=("network", "docker", "livetv")):
    part = INSTALL[INSTALL.index("yes_no_words() {"):INSTALL.index("step_install() {")]
    setup = ('APP_NAME=Starboard; STEPS=5; TITLES=("" a b c d e Done); STEP=4; FIRST=1\n'
             'NETWORK=1; DOCKER=0; APPUSE=0; LIVETV=/srv/iptv; DISKS=(); HEALTH=0; POOL=0\n'
             'LIST=(%s check install)\n' % " ".join(ask))
    return bash(PRELUDE + f'. {ROOT}/lib/terminal-frame.sh\n' + setup + part + call, answers)


class InstallerCheckYourAnswers(unittest.TestCase):
    def test_check_your_answers_comes_after_the_questions_and_before_the_install(self):
        self.assertIn("LIST+=(check); CHECK_STEP=${#LIST[@]}", INSTALL)
        self.assertLess(INSTALL.index("LIST+=(check)"), INSTALL.index("LIST+=(install)"))
        self.assertIn('check) TITLES+=("Check your answers")', INSTALL)

    def test_one_numbered_line_for_each_question_asked(self):
        out = install('step_check; echo "rc=$?"', "\n")
        for line in ("Check your answers", "1. Home network: Yes, with your password", "2. Docker access: No",
                     "3. Live TV: /srv/iptv", "Nothing has been written yet."):
            self.assertIn(line, out)
        self.assertNotIn("4. ", out)
        self.assertIn("Enter to install Starboard, or a number from 1 to 3 to change that answer:", out)
        self.assertIn("rc=0", out)

    def test_a_number_goes_to_its_own_step(self):
        out = install('step_check; echo "rc=$? goto=$GOTO back=$BACK_TO_CHECK"', "3\n", ask=("welcome", "network", "docker", "livetv"))
        self.assertIn("rc=12 goto=4 back=1", out, "3 is Live TV, the fourth step after the welcome")

    def test_a_wrong_answer_says_there_is_a_problem_and_n_writes_nothing(self):
        out = install('step_check; echo "rc=$?"', "7\nn\n")
        self.assertIn("There is a problem. Enter a number from 1 to 3, or press Enter to install Starboard.", out)
        self.assertIn("Nothing was written.", out)
        self.assertNotIn("rc=", out)

    def test_the_changed_answer_comes_back_to_the_answers(self):
        body = ('LIST=(welcome network docker check install); STEPS=5; STEP=1; CHECK_STEP=4; BACK_TO_CHECK=0; GOTO=0; went=0\n'
                'for s in welcome network docker install; do eval "step_$s() { echo ran $s; }"; done\n'
                'step_check() { echo ran check; if [ "$went" = 0 ]; then went=1; GOTO=2; BACK_TO_CHECK=1; return 12; fi; BACK_TO_CHECK=0; }\n'
                + loop(INSTALL, 'while [ "$STEP" -le "$STEPS" ]; do'))
        ran = [line.split()[1] for line in bash(body, "").splitlines() if line.startswith("ran ")]
        self.assertEqual(ran, ["welcome", "network", "docker", "check", "network", "check", "install"])

    def test_the_docker_question_has_the_browser_words(self):
        import json
        steps = {s["id"]: s for s in json.loads((ROOT / "web/setup-steps.json").read_text(encoding="utf-8"))["steps"]}
        self.assertIn(f'yes_no_step "{steps["docker"]["question"]}"', INSTALL)

    def test_refusals_start_there_is_a_problem(self):
        for words in ("No folder is called $folder", "You cannot write in $folder", "Write it as Name=/path",
                      "No folder is called ${line#*=}"):
            self.assertIn(f'para "There is a problem. {words}', INSTALL)


class TerminalSetUpOptional(unittest.TestCase):
    def test_the_skip_lines_say_optional(self):
        code = (ROOT / "starboard/terminal_setup.py").read_text(encoding="utf-8")
        self.assertIn('question("bring-sources") + " (optional)"', code)
        self.assertEqual(code.count("(optional). Press Enter to skip."), 2)


if __name__ == "__main__":
    unittest.main()
