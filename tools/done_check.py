#!/usr/bin/env python3
"""The done gate: every check a change needs before anyone says it is done (tools/done-check.sh runs this).

Run it once, on the final tip, through the shared heavy-run wrapper:

    /mnt/pool/build-cache/heavy-run-wt2 tools/done-check.sh

It runs each step in order, keeps going after a failure so one run reports everything (FAIL_FAST=1 stops at the first
new failure), prints a short table (step, result, seconds, log) and ends with DONE-CHECK PASSED or
DONE-CHECK FAILED: <steps>. The same table is written to done-check-out/summary.md for the pull request, and each
step's full output to done-check-out/logs/.

Known failures already on main do not hide new ones. tools/done-check-baseline.json lists them by name and count for
each step; a step whose only failures are listed there ends as "known on main" and does not fail the gate. Anything
not listed, or listed with a smaller count, is new and fails. Fix a known item and remove it from the file in the same
change; never add an item to hide a failure the change caused.

Environment:
  BASE=origin/main    what the change is compared with
  ONLY=a,b            run only these steps (a partial run, labelled as one in the summary)
  SKIP=a,b            leave these steps out (also labelled as partial)
  FAIL_FAST=1         stop at the first new failure
  CHANGED_ONLY=1      with a shared script or style file changed, check the fixed sample of pages, not every page
  FULL=1              run every step, and the accessibility steps on every page, whatever changed (before a release)
  PARALLEL=3          how many slow browser steps run side by side (1 to 3; the other lanes wait for a heavy-job slot)
  HEAVY_RUN=PATH      the slot wrapper for the other lanes (default /mnt/pool/build-cache/heavy-run-wt2; without it, 1 lane)
Without FULL=1 the slow steps run only when a changed file needs them: the table STEP_TABLE below says which, and the
summary names each step left out and why. Unit, help, verbose, words, private and the other quick checks always run.
  DONE_CHECK_OUT=DIR  where the summary and logs go (default done-check-out in the repository)
Ports for the example servers are picked when the run starts (free blocks of four, locked in STARBOARD_PORT_LOCKS), so
runs at the same time do not clash; A11Y_PORT, JOURNEYS_PORT, HIDDEN_POLLS_PORT and CARDS_PORT set them by hand.
The step "contract" (tools/reelix-contract.sh) runs the Reelix fork's bench, `run_bench.py contract`, when a file that
talks to Reelix changed or with FULL=1; REELIX_SRC and BENCH_TARGET say where the fork and its bench binary are.
"""
import atexit
import fcntl
import fnmatch
import json
import os
import pathlib
import re
import signal
import socket
import subprocess
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASELINE = ROOT / "tools" / "done-check-baseline.json"
LIBRARY = pathlib.Path(os.environ.get("STARBOARD_DESIGN_SYSTEM") or os.path.expanduser("~/src/design-system"))
OUT = pathlib.Path(os.environ.get("DONE_CHECK_OUT") or ROOT / "done-check-out")
BASE = os.environ.get("BASE", "origin/main")

# Known flaky checks (B8): named in the summary so a failure of one is recognised at once. They are never skipped and
# never hidden: a failure still fails the gate. (step, how its failures start, the name used in the summary)
FLAKY = [
    ("journeys", "CLD-17", "CLD-17, the Dropbox sign-in finishing after a paste"),
    ("journeys", "BAND-08", "BAND-08, the app logos on the home page bands"),
    ("tasks", "T-WSTEPS", "T-WSTEPS, the wizard steps walked by keyboard"),
    ("tasks", "T-ADD", "T-ADD, the Shift+Tab walk of the Add slide-out"),
    ("hidden", "HID-0", "the hidden-tab timer (HID-02 and HID-03)"),
]

# Which steps a change needs (DASH-899). The cheap steps always run; the slow ones below run only when a changed file
# needs them. Each changed file takes the first row whose pattern it matches (fnmatch: * also matches /). A file no row
# matches needs every slow step, and so does any change with FULL=1, so the table leans towards running a step.
# The contract step keeps its own rule (a file that talks to Reelix), and axe, order and layout still check only the
# pages a change touches (tools/changed-pages.py).
SLOW = ["api", "journeys", "hidden", "axe", "order", "tasks", "layout", "cards"]
BROWSER = {"journeys", "hidden", "axe", "order", "tasks", "layout", "cards"}
A11Y = {"axe", "order", "tasks", "layout"}
API = {"api"}
NONE = set()
STEP_TABLE = [
    # pattern                          slow steps it needs  what it is
    ("docs/help/developers/*",          API,                 "developer help (the API checks read it)"),
    ("docs/api/*",                      API,                 "developer help (the API checks read it)"),
    ("docs/*",                          NONE,                "help or docs"),
    ("changelog.d/*",                   NONE,                "a changelog fragment"),
    ("*.md",                            NONE,                "a Markdown file"),
    ("help-centre.json",                NONE,                "the help site's settings"),
    (".github/*",                       NONE,                "GitHub workflows and templates (the checks step reads them)"),
    ("tests/test_*.py",                 NONE,                "a unit test (the unit step runs it)"),
    ("tools/journeys.sh",               {"journeys"},        "the journeys"),
    ("tools/journeys/*",                {"journeys"},        "the journeys"),
    ("tools/a11y.sh",                   A11Y,                "the accessibility checks"),
    ("tools/a11y/*",                    A11Y,                "the accessibility checks"),
    ("tools/hidden-polls.sh",           {"hidden"},          "the hidden tab check"),
    ("tools/card-align.sh",             {"cards"},           "the card rows check"),
    ("tools/check-api.sh",              API,                 "the API checks"),
    ("tools/api_compat.py",             API,                 "the API checks"),
    ("tools/oasdiff-check.sh",          API,                 "the API checks"),
    ("tools/make_openapi.py",           API,                 "the API checks"),
    ("tools/make_api_reference.py",     API,                 "the API checks"),
    ("tools/make_llms_full.py",         API,                 "the API checks"),
    ("tools/update_smoke.py",           API,                 "the API checks"),
    ("tools/checks.sh",                 NONE,                "a cheap check (always runs)"),
    ("tools/checks/*",                  NONE,                "a cheap check (always runs)"),
    ("tools/check_*.py",                NONE,                "a cheap check (always runs)"),
    ("tools/check-help*.py",            NONE,                "a cheap check (always runs)"),
    ("tools/check-private.sh",          NONE,                "a cheap check (always runs)"),
    ("tools/verbose-check.py",          NONE,                "a cheap check (always runs)"),
    ("tools/changelog.py",              NONE,                "a cheap check (always runs)"),
    ("tools/ds_pinned.py",              NONE,                "a cheap check (always runs)"),
    ("tools/*-allowed.txt",             NONE,                "a cheap check's list (always runs)"),
    ("tools/done-check-baseline.json",  NONE,                "the done-check's known failures"),
    ("tools/release_notes.py",          NONE,                "a release tool"),
    ("tools/bench/*",                   NONE,                "the benchmarks (not part of the done-check)"),
    ("tools/vm/*",                      NONE,                "the virtual machine tests (not part of the done-check)"),
    ("_typos.toml",                     NONE,                "a cheap check's settings"),
    ("ruff.toml",                       NONE,                "a cheap check's settings"),
    ("biome.jsonc",                     NONE,                "a cheap check's settings"),
    # Everything else, web/ and starboard/ included, needs every slow step.
]


def choose_steps(files, full=False):
    """(the slow steps the change needs, {step: why it is left out}, [one line for each table row used])."""
    if full or not files:
        why = "FULL=1" if full else "no changed file found against BASE"
        return set(SLOW), {}, [f"every step ({why})"]
    need, used = set(), {}
    for f in files:
        row = next((r for r in STEP_TABLE if fnmatch.fnmatch(f, r[0])), None)
        pattern, steps, what = row if row else ("(no row)", set(SLOW), "not in the table, so every step")
        need |= steps
        used.setdefault((pattern, what), []).append(f)
    rows = [f"{pattern}: {what} ({len(fs)} file{'s' if len(fs) != 1 else ''}, for example {fs[0]})"
            for (pattern, what), fs in used.items()]
    kinds = sorted({what for (_, what) in used})
    skipped = {s: "only " + "; ".join(kinds) + " changed, and none of it needs this step" for s in SLOW if s not in need}
    return need, skipped, rows


# Side by side (DASH-899): the slow browser steps run in up to PARALLEL lanes (default 3, the machine's heavy-job
# slots). Lane 1 runs in the slot this done-check already holds; each other lane takes a slot of its own through
# HEAVY_RUN (default /mnt/pool/build-cache/heavy-run-wt2) for each command, so the machine never runs more than three
# heavy jobs. Without HEAVY_RUN, or with PARALLEL=1, they run one after another. The longest go first.
HEAVY_RUN = os.environ.get("HEAVY_RUN", "/mnt/pool/build-cache/heavy-run-wt2")
LONGEST_FIRST = ["journeys", "axe", "tasks", "order", "hidden", "layout", "cards"]


def lanes():
    try:
        n = max(1, min(3, int(os.environ.get("PARALLEL", "3"))))
    except ValueError:
        n = 3
    return n if os.access(HEAVY_RUN, os.X_OK) else 1


# Ports (B8): each step that starts an example server gets its own block of four free ports (the server, its made-up
# apps, the sign-in stand-in and rclone's listener stand-in), reserved when the run starts and held by a lock file in
# STARBOARD_PORT_LOCKS until it ends, as tools/ports.sh does, so runs at the same time never share a port. A port a
# person set (A11Y_PORT, JOURNEYS_PORT, HIDDEN_POLLS_PORT, CARDS_PORT) is used as it is.
PORT_VARS = ["JOURNEYS_PORT", "HIDDEN_POLLS_PORT", "A11Y_PORT", "CARDS_PORT"]
_held = []  # the open lock files: closing them (when this process ends) frees the ports


def _port_lock_dir():
    d = pathlib.Path(os.environ.get("STARBOARD_PORT_LOCKS") or "/mnt/pool/build-cache/port-locks")
    try:
        d.mkdir(parents=True, exist_ok=True)
        if os.access(d, os.W_OK):
            return d
    except OSError:
        pass
    d = pathlib.Path(os.environ.get("TMPDIR") or "/tmp") / "starboard-port-locks"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _block_free(base):
    socks = []
    try:
        for p in range(base, base + 4):
            s = socket.socket()
            socks.append(s)
            s.bind(("127.0.0.1", p))
        return True
    except OSError:
        return False
    finally:
        for s in socks:
            s.close()


def reserve_ports():
    """{VAR: port} for every port variable a person did not set, each the first of four free ports in a row."""
    want = [v for v in PORT_VARS if not os.environ.get(v)]
    got, d = {}, _port_lock_dir()
    for base in range(19000, 20000, 4):
        if len(got) == len(want):
            break
        f = open(d / f"{base}.lock", "a")
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            continue
        if not _block_free(base):
            f.close()
            continue
        _held.append(f)
        got[want[len(got)]] = base
    if len(got) < len(want):
        sys.exit("No free ports between 19000 and 19999 for the example servers; set " + ", ".join(want) + " by hand")
    return got


# Clean-up (B8): each command runs in its own process group, and only that group is stopped when the run ends or is
# stopped, so its example servers and browsers go with it and nothing of another run is touched.
_running = []


def _stop_running(signum=None, frame=None):
    for proc in list(_running):
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
    for proc in list(_running):
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
    if signum is not None:
        sys.exit(128 + signum)


# ---------------------------------------------------------------------------------------------------------------------
# Reading what a step printed. Each parser returns ({name: count} of what failed, [notes to print]).

def parse_unit(log, ctx):
    found = {}
    for _kind, _, where in re.findall(r"^(FAIL|ERROR): (\S+) \(([\w.]+)\)", log, re.M):
        found[where] = found.get(where, 0) + 1
    ran = re.search(r"^Ran (\d+) tests", log, re.M)
    return found, [f"{ran.group(1)} tests ran"] if ran else []


def parse_checks(log, ctx):
    """tools/checks.sh prints PASS or FAIL for each tool, then the tool's findings indented. Count them by file."""
    found, tool = {}, None
    for line in log.splitlines():
        m = re.match(r"^(PASS|FAIL) (.+)$", line)
        if m:
            tool = m.group(2) if m.group(1) == "FAIL" else None
            continue
        if tool is None or not line.startswith("     "):
            continue
        body = line.strip()
        f = re.match(r"-->\s+(\S+?):\d+:\d+", body) or re.match(r"(?:\./)?(\S+?):\d+(?::\d+)?[:\s]", body)
        if f:
            key = f"{tool}|{f.group(1)}"
            found[key] = found.get(key, 0) + 1
    for m in re.finditer(r"^FAIL (.+)$", log, re.M):  # a tool failed in a way this reader does not know: still a failure
        if not any(k.startswith(m.group(1) + "|") for k in found):
            found[f"{m.group(1)}|(output not recognised)"] = 1
    return found, []


def parse_words(log, ctx):
    found = {}
    for path in re.findall(r'^(\S+?):\d+: "', log, re.M):
        found[path] = found.get(path, 0) + 1
    return found, []


def parse_help(log, ctx):
    found = {}
    for line in log.splitlines():
        m = re.match(r"^(?:docs/help/)?(\S+\.md)(?::\d+)?: (.+)$", line)
        if m:
            found[f"{m.group(1)}: {m.group(2)}"] = 1
        m = re.match(r"^(\d+) topics have fewer than 3 screenshots", line)
        if m:
            found["topics have fewer than 3 screenshots"] = int(m.group(1))
    return found, []


def parse_verbose(log, ctx):
    found = {}
    for path in re.findall(r"::warning file=([^,]+),line=\d+,title=(?:Sentence over|Paragraph over)", log):
        found[path] = found.get(path, 0) + 1
    other = len(re.findall(r"^::warning ", log, re.M)) - sum(found.values())
    return found, [f"{other} other suggestions on added lines (not failures)"] if other > 0 else []


def parse_ds(log, ctx):
    """Which file differs is named in the log and counted once here (DASH-609). The copies are compared with the library at
    the commit in design-system.pin (DASH-898); a note, never a failure, says when the library's main is ahead of it."""
    found = {}
    if any(path.startswith(str(ROOT)) for path in re.findall(r"^differs\s+(\S+)", log, re.M)):
        found["a copy of a design system file differs from the library"] = 1
    found.update(parse_unit(log, ctx)[0])
    return found, re.findall(r"^note: (design-system main is \d+ commits ahead of the pin \w+)", log, re.M)


def parse_named_lines(log, ctx):
    """Journeys and keyboard tasks: 'FAIL ID what: detail'."""
    found = {}
    for line in re.findall(r"^FAIL (.+)$", log, re.M):
        name = line.split(": ")[0][:140]
        found[name] = found.get(name, 0) + 1
    ran = re.search(r"== (\d+) passed, (\d+) failed", log)
    return found, [f"{ran.group(1)} passed"] if ran else []


def parse_layout(log, ctx):
    found = {}
    for key in re.findall(r"^FAIL (\S+) \(", log, re.M):
        found[key] = 1
    return found, []


def parse_axe(log, ctx):
    return findings_from_json(ctx["json"], lambda f: f"{f['page']}|{f['area']}|{f['rule']}"), []


def parse_order(log, ctx):
    return findings_from_json(ctx["json"], lambda f: f"{f['page']}|{f['rule']}"), []


def findings_from_json(path, key):
    found = {}
    try:
        data = json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError):
        return {"(the result file was not written)": 1}
    for f in data:
        k = key(f)
        found[k] = found.get(k, 0) + int(f.get("count", 1))
    return found


def parse_api(log, ctx):
    found = {}
    for plugin, check in re.findall(r"^  (\S+) (\S+(?: \S+)?): FAILED", log, re.M):  # the example plug-ins' smoke test
        found[f"smoke {plugin} {check}"] = found.get(f"smoke {plugin} {check}", 0) + 1
    notes = []
    if re.search(r"^Not run: it needs Docker", log, re.M):  # not the oasdiff line (DASH-685)
        notes.append("plug-in smoke test not run (needs Docker and starboard-plugins)")
    elif "Example plug-ins smoke test" in log:
        notes.append("plug-in smoke test ran")
    return found, notes


def parse_polls(log, ctx):
    found = {}
    for path in re.findall(r"^(\S+?):\d+: ", log, re.M):
        found[path] = found.get(path, 0) + 1
    return found, []


def parse_contract(log, ctx):
    """tools/reelix-contract.sh: 'FAIL  check  (detail)' for each broken route, or 'Not run: why'."""
    found = {}
    for name in re.findall(r"^FAIL  (.+?)(?:  \(|$)", log, re.M):
        found[f"contract {name}"] = found.get(f"contract {name}", 0) + 1
    notes = [m for m in re.findall(r"^(Not run: .+)$", log, re.M)]
    ran = re.search(r"^(\d+) of (\d+) checks passed", log, re.M)
    return found, notes + ([f"{ran.group(1)} of {ran.group(2)} Reelix routes"] if ran else [])


def parse_changelog(log, ctx):
    """tools/changelog.py check: one line for each problem, then 'N fragments, M problems'."""
    found = {}
    for line in log.splitlines():
        if line and not line.startswith(("$ ", "[exit")) and not re.match(r"^\d+ fragments, \d+ problems$", line):
            found[line[:160]] = 1
    return found, []


def parse_none(log, ctx):
    return {}, []


# ---------------------------------------------------------------------------------------------------------------------
# What the change touches decides which accessibility steps run.

def changes():
    sys.path.insert(0, str(ROOT / "tools"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("changed_pages", ROOT / "tools" / "changed-pages.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    files = mod.changed_files(BASE)
    sample = bool(os.environ.get("CHANGED_ONLY"))
    pages, reasons, kinds, shared = mod.pages_for(files, sample)
    if os.environ.get("FULL"):
        pages, shared = mod.all_pages(), True
        kinds = {k: True for k in kinds}  # every step runs, whatever changed (a change to the tools themselves included)
    need, skipped, rows = choose_steps(files, bool(os.environ.get("FULL")))
    return {"files": files, "pages": pages, "reasons": reasons, "kinds": kinds, "shared": shared,
            "all": shared and not sample or bool(os.environ.get("FULL")), "ok": True,
            "need": need, "skipped": skipped, "rows": rows}


def page_arg(ch):
    """PAGES for the accessibility scripts: nothing means every page."""
    return "" if ch["all"] else ",".join(ch["pages"])


def a11y_run(ch, env_extra):
    pages = page_arg(ch)
    return {"cmds": [["bash", "tools/a11y.sh"]], "env": {"ORDER": "", "TASKS": "", "LAYOUT": "", **env_extra, "PAGES": pages}}


def docker_ready():
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def steps(ch):
    """The steps in order: (name, title, what to run or why to skip, parser). A skip reason is a string."""
    k = ch["kinds"]
    web = k["web"] or k["checks"]
    pages_ok = bool(ch["pages"]) or ch["all"]
    no_pages = "no page, script or style file in web/ changed"
    docker = docker_ready()
    nodocker = "Docker is not available here (the check cannot run, so it cannot pass)"
    reelix = bool(os.environ.get("FULL")) or "tools/reelix-contract.sh" in ch["files"] or any(
        "reelix" in f for f in ch["files"] if f.startswith(("starboard/", "web/js/")))
    clean_json = [ROOT / "tools/a11y/a11y.json", ROOT / "tools/a11y/order.json", ROOT / "tools/a11y/layout.json"]
    steps = [
        ("unit", "Unit tests", {"cmds": [[sys.executable, "tools/run-tests.py", "-j", "4"]]}, parse_unit),
        ("api", "API and plug-in checks", {"cmds": [["bash", "tools/check-api.sh"]]}, parse_api),
        ("contract", "Reelix API contract (the fork's bench, run_bench.py contract)",
         ({"cmds": [["bash", "tools/reelix-contract.sh"]]} if docker else nodocker) if reelix
         else "no file that talks to Reelix changed", parse_contract),
        ("journeys", "Journeys", {"cmds": [["bash", "tools/journeys.sh"]]} if docker else nodocker, parse_named_lines),
        ("hidden", "Hidden tab: no timer or request while the tab is hidden",
         {"cmds": [["bash", "tools/hidden-polls.sh"]]} if docker else nodocker, parse_named_lines),
        ("axe", "Accessibility: axe, WCAG 2.2 AA",
         {**a11y_run(ch, {}), "json": ROOT / "tools/a11y/a11y.json", "clean": clean_json[:1]} if docker and web and pages_ok
         else (nodocker if not docker else no_pages), parse_axe),
        ("order", "Accessibility: reading and Tab order",
         {**a11y_run(ch, {"ORDER": "1"}), "json": ROOT / "tools/a11y/order.json", "clean": clean_json[1:2]} if docker and web and pages_ok
         else (nodocker if not docker else no_pages), parse_order),
        ("tasks", "Accessibility: keyboard tasks",
         {"cmds": [["bash", "tools/a11y.sh"]], "env": {"TASKS": "1", "ORDER": "", "LAYOUT": ""}} if docker and (web or k["server"]) else
         (nodocker if not docker else "no page, script, style or server file changed"), parse_named_lines),
        ("layout", "Layout at large text, wide spacing and short windows",
         {"cmds": [["bash", "tools/a11y.sh"]], "env": {"LAYOUT": "1", "TASKS": "", "ORDER": "", "PAGES": "" if ch["all"] or not ch["pages"] else ",".join(ch["pages"])},
          "clean": clean_json[2:]} if docker and k["css"] else (nodocker if not docker and k["css"] else "no style file in web/css changed"), parse_layout),
        ("cards", "Rows of cards line up (buttons, bands, titles, descriptions)",
         {"cmds": [["bash", "tools/card-align.sh"]], "env": {"STARBOARD_DESIGN_SYSTEM": str(LIBRARY)}}
         if docker and (LIBRARY / "tools/check_card_align.mjs").exists() and k["css"]
         else (nodocker if not docker and k["css"] else "no style file in web/css changed, or the design system has no tools/check_card_align.mjs"), parse_named_lines),
        ("ds", "Design system copies",
         {"cmds": [[sys.executable, "-m", "unittest", "tests.test_parts_loaded", "tests.test_design_system_copies", "tests.test_reelix_parts_once"],
                   [sys.executable, "tools/ds_pinned.py"]], "env": {"STARBOARD_WEB": str(ROOT / "web")}}
         if (LIBRARY / "tools/sync.py").exists() else "the design system is not on this computer (STARBOARD_DESIGN_SYSTEM)", parse_ds),
    ]
    if (ROOT / "tools/check-wizard-coverage.py").exists():
        steps.append(("wizards", "Every wizard has a keyboard task", {"cmds": [[sys.executable, "tools/check-wizard-coverage.py"]]}, parse_none))
    steps += [
        ("lists", "Tables and lists use the data list (no own row colours, no table class outside the standard)", {"cmds": [[sys.executable, "tools/check_lists.py", "web"]]}, parse_none),
        ("polls", "Every timer in web/js stops while the tab is hidden", {"cmds": [[sys.executable, "tools/check_polls.py"]]}, parse_polls),
        ("changelog", "Changelog fragments (changelog.d/, and CHANGELOG.md only at release)",
         {"cmds": [[sys.executable, "tools/changelog.py", "check", "--base", BASE]]}, parse_changelog),
        ("words", "Banned words", {"cmds": [[sys.executable, "tools/check_words.py"]]}, parse_words),
        ("verbose", "Long sentences on the lines this change adds", {"cmds": [[sys.executable, "tools/verbose-check.py", "ci", "--base", BASE, "--fail"]]}, parse_verbose),
        ("help", "Help centre", {"cmds": [[sys.executable, "tools/check-help.py"]]}, parse_help),
        ("private", "No private details", {"cmds": [["bash", "tools/check-private.sh"]]}, parse_none),
        ("checks", "Code and writing checks (Ruff, Biome, Vale, typos, workflows)",
         {"cmds": [["bash", "tools/checks.sh"]]} if docker else nodocker, parse_checks),
    ]
    # The table (DASH-899): a slow step the change does not need is left out, with the reason in the summary.
    return [(name, title, ch["skipped"][name] if name in ch.get("skipped", {}) else spec, parser)
            for name, title, spec, parser in steps]


# ---------------------------------------------------------------------------------------------------------------------

def run_step(spec, log_path, lane=0):
    """Lane 0 runs in this done-check's own slot; another lane runs each command through HEAVY_RUN, which waits for a
    free heavy-job slot. Steps side by side each pick their own example-server ports (tools/ports.sh)."""
    env = {**os.environ, **{k: str(v) for k, v in spec.get("env", {}).items()}}
    if spec.get("side_by_side"):
        env["A11Y_PORT"] = ""  # the four tools/a11y.sh steps would share it
    for stale in spec.get("clean", []):
        stale.unlink(missing_ok=True)  # an old result file must never stand in for this run
    out, rc = [], 0
    for cmd in spec.get("cmds") or [spec["cmd"]]:
        if lane:
            cmd = [HEAVY_RUN, *cmd]
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                errors="replace", start_new_session=True)
        _running.append(proc)
        try:
            stdout, stderr = proc.communicate()
        finally:
            _running.remove(proc)
            try:
                os.killpg(proc.pid, signal.SIGTERM)  # anything the step left running in its own group (never another run's)
            except (ProcessLookupError, PermissionError):
                pass
        out.append(f"$ {' '.join(cmd)}\n{stdout}{stderr}\n[exit {proc.returncode}]\n")
        rc = rc or proc.returncode
    text = "\n".join(out)
    log_path.write_text(text)
    return rc, text


def judge(name, rc, found, baseline):
    """pass, known (only what main already has) or fail, with the new and the known items."""
    known_map = baseline.get("steps", {}).get(name, {}).get("known", {})
    new = {k: n for k, n in found.items() if n > known_map.get(k, 0)}
    old = {k: min(n, known_map[k]) for k, n in found.items() if k in known_map and n > 0}
    if new:
        return "fail", new, old
    if rc != 0 and not found:
        return "fail", {"(exit code %d and no failure recognised: read the log)" % rc: 1}, {}
    return ("known" if old else "pass"), {}, old


def owed(name, found, baseline):
    """Findings the baseline says are owed at release (the help pictures wait until the release batch)."""
    patterns = baseline.get("steps", {}).get(name, {}).get("owed_at_release", [])
    mine = {k: found[k] for k in list(found) if any(re.search(p, k) for p in patterns)}
    for k in mine:
        del found[k]
    return mine


def git_line(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def run_side_by_side(browser):
    """Runs the slow browser steps in lanes (DASH-899) before the others: {name: (exit code, log, seconds)}."""
    n = lanes()
    if n < 2 or len(browser) < 2:
        return {}
    order = sorted(browser, key=lambda s: LONGEST_FIRST.index(s[0]) if s[0] in LONGEST_FIRST else 99)
    queue, results, lock = list(order), {}, threading.Lock()
    print(f"side by side: {', '.join(s[0] for s in order)} in {min(n, len(order))} lanes", flush=True)

    def lane(i):
        while True:
            with lock:
                if not queue:
                    return
                name, _title, spec, _parser = queue.pop(0)
            began = time.time()
            print(f"run   {name} (lane {i + 1}) ...", flush=True)
            rc, log = run_step({**spec, "side_by_side": True}, OUT / "logs" / f"{name}.log", lane=i)
            results[name] = (rc, log, time.time() - began)

    threads = [threading.Thread(target=lane, args=(i,), daemon=True) for i in range(min(n, len(order)))]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return results


def main():
    only = [s for s in os.environ.get("ONLY", "").split(",") if s]
    skip = [s for s in os.environ.get("SKIP", "").split(",") if s]
    baseline = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    atexit.register(_stop_running)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, _stop_running)
    ports = reserve_ports()
    os.environ.update({k: str(v) for k, v in ports.items()})
    if ports:
        print("ports " + ", ".join(f"{k}={v}" for k, v in ports.items()), flush=True)
    (OUT / "logs").mkdir(parents=True, exist_ok=True)
    ch = changes()
    sha = git_line("rev-parse", "--short", "HEAD")
    dirty = bool(git_line("status", "--porcelain", "--untracked-files=no"))
    started = time.time()
    rows, failed_steps, notes_all, flaky_seen = [], [], [], {}
    chosen = [s for s in steps(ch) if not ((only and s[0] not in only) or s[0] in skip)]
    early = run_side_by_side([s for s in chosen if s[0] in BROWSER and not isinstance(s[2], str)])
    for name, title, spec, parser in chosen:
        t = time.time()
        if isinstance(spec, str):
            # A step that cannot run for want of Docker cannot pass; one with nothing to check is just left out.
            fails = spec.startswith("Docker")
            rows.append((name, title, "FAIL" if fails else "skipped", 0, "-", spec))
            if fails:
                failed_steps.append(name)
            print(f"{'FAIL' if fails else 'skip'}  {name}: {spec}", flush=True)
            continue
        log_path = OUT / "logs" / f"{name}.log"
        print(f"run   {name} ...", flush=True)
        if name in early:
            rc, log, ran_for = early[name]
            t = time.time() - ran_for
        else:
            rc, log = run_step(spec, log_path)
        ctx = {"json": spec.get("json")}
        found, notes = parser(log, ctx)
        found = {k: v for k, v in found.items() if v > 0}
        if name == "ds":
            rc = 0  # the pinned sync.py --check also reports other repositories' copies; only this checkout's lines count (parse_ds)
        late = owed(name, found, baseline)
        result, new, old = judge(name, rc, found, baseline)
        secs = round(time.time() - t)
        detail = []
        if new:
            detail += [f"NEW {k} ({n})" if n > 1 else f"NEW {k}" for k, n in list(new.items())[:12]]
            if len(new) > 12:
                detail.append(f"and {len(new) - 12} more new")
        if old:
            detail.append(f"known on main: {sum(old.values())} ({len(old)} item{'s' if len(old) != 1 else ''})")
        if late:
            detail.append(f"owed at release: {sum(late.values())}")
        detail += notes
        if re.search(r"The example server did not start|Address already in use", log):
            detail.append("the example server did not start: a port was in use")
        flaky_hit = [label for step, prefix, label in FLAKY if step == name and any(k.startswith(prefix) for k in new)]
        if flaky_hit:
            detail.append("known flaky: " + "; ".join(flaky_hit))
        flaky_seen.update({(name, prefix): ("FAILED" if any(k.startswith(prefix) for k in new) else "passed")
                           for step, prefix, _ in FLAKY if step == name})
        label = {"pass": "PASS", "known": "PASS (known on main)", "fail": "FAIL"}[result]
        rows.append((name, title, label, secs, str(log_path.relative_to(ROOT)) if log_path.is_relative_to(ROOT) else str(log_path), "; ".join(detail)))
        notes_all.append((name, new, old, late))
        if result == "fail":
            failed_steps.append(name)
            print(f"FAIL  {name} ({secs} s)", flush=True)
            if os.environ.get("FAIL_FAST"):
                break
        else:
            print(f"{label.lower()[:4]}  {name} ({secs} s)", flush=True)
    total = round(time.time() - started)
    partial = bool(only or skip)
    lines = [f"Done check on `{sha}`{' (uncommitted changes in the working tree: not the final tip)' if dirty else ''}, "
             f"against `{BASE}`, {time.strftime('%d %B %Y %H:%M')}, {total} s" + (f", partial run ({','.join(only) or 'skipping ' + ','.join(skip)})" if partial else ""),
             "", "| Step | Result | Seconds | Notes | Log |", "|---|---|---|---|---|"]
    for name, title, label, secs, log_path, detail in rows:
        lines.append(f"| {title} (`{name}`) | {label} | {secs} | {detail or '-'} | `{log_path}` |")
    lines += ["", "Steps chosen by the files changed (the table in tools/done_check.py; FULL=1 runs every step):"]
    lines += [f"- {r}" for r in ch["rows"]]
    left = [n for n in SLOW if n in ch["skipped"] and not ((only and n not in only) or n in skip)]
    lines += [f"- Left out: {', '.join(left)}. {ch['skipped'][left[0]].capitalize()}." if left else "- Left out: none."]
    if early:
        lines += [f"- Side by side, in up to {lanes()} heavy-job slots: {', '.join(n for n in LONGEST_FIRST if n in early)}."]
    lines += ["", f"Pages checked for accessibility: {'every page' if ch['all'] else (', '.join(ch['pages']) or 'none')}."]
    shown = [f"- {n}: {k}" for n, _, old, _ in notes_all for k in list(old)[:6]]
    if shown:
        lines += ["", "Known on main (listed in tools/done-check-baseline.json; not caused by this change):"] + shown
    lines += ["", "Known flaky checks (named so a failure is recognised; never skipped, and a failure still fails the gate):"]
    lines += [f"- {label} (`{step}`): {flaky_seen.get((step, prefix), 'not run')}" for step, prefix, label in FLAKY]
    verdict = "DONE-CHECK PASSED" if not failed_steps else "DONE-CHECK FAILED: " + ", ".join(failed_steps)
    if partial and not failed_steps:
        verdict += " (partial run: not enough to call the change done)"
    lines += ["", verdict]
    summary = "\n".join(lines) + "\n"
    (OUT / "summary.md").write_text(summary)
    print("\n" + summary)
    return 1 if failed_steps else 0


if __name__ == "__main__":
    sys.exit(main())
