"""Tasks with progress (plug-in API 1.32, capability task-progress, DASH-858).

An action marked "task": true in the manifest gets a task id that Starboard makes, sent to the plug-in in the action's
body ({"task": "<id>"}) and in the X-Starboard-Task header. The plug-in answers {"task": "<the same id>", "said": "..."}
at once to say it reports, then sends its progress with its own key:

    POST /api/v1/plugin/tasks/<id>
    {"steps": [{"id", "label", "state", "detail"}], "now": "...", "done": 3, "total": 7, "log": ["new lines"],
     "finished": false, "ok": true, "said": "the result, when finished"}

The page asks Starboard (never the plug-in) every 2 seconds, only while the task's slide-out is open.

Security (control plan, platform.md 4b):
- No new permission: only the person pressing the plug-in's own button starts a task, and the route answers only for an
  id Starboard handed out to that plug-in; any other id is 404. A report after the task finished is refused.
- Words only: labels 80 characters, details and the line now 160, log lines 300. ANSI escapes, control characters and
  markup are taken out, and each line goes through masker.py, so a key, token or address printed by mistake never
  reaches the page.
- Limits: 2 running tasks for each plug-in, 1 report a second for each task (429 with Retry-After), 50 steps, 100 log
  lines a report and the newest 500 kept. A task that has not reported for its action's time limit is marked Stopped.
  A finished task is kept 10 minutes for the page; then only its result line stays, as a job's does.
- Audit: one line when a task starts and one when it ends, with the plug-in, the action and the result, never the log.

Nothing is kept at rest: the store is empty unless a task ran, and it is tidied on every call.
"""
import collections
import re
import secrets
import threading
import time

MAX_RUNNING = 2
LABEL, DETAIL, LOG_LINE = 80, 160, 300
MAX_STEPS, MAX_LOG_REPORT, KEEP_LOG = 50, 100, 500
KEEP_FINISHED = 600  # seconds a finished task stays for the page
EVERY = 1.0  # seconds between reports
MAX_COUNT = 10**9
STATES = ("waiting", "running", "done", "failed", "skipped")
BODY = {"steps", "now", "done", "total", "log", "finished", "ok", "said"}
ID = re.compile(r"^[a-f0-9]{32}$")
STEP_ID = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]")
TAG = re.compile(r"<[^<>]{0,300}>")
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")

_lock = threading.Lock()
_tasks = {}  # id -> the task
_last = {}  # plug-in id -> {action id: its last result}


class Busy(ValueError):
    """The plug-in already runs as many tasks as it may (409)."""


class Finished(ValueError):
    """A report for a task that has finished (409)."""


class TooSoon(ValueError):
    def __init__(self, wait):
        super().__init__("One report a second for each task")
        self.wait = wait


def words(text, most):
    """One line of plain words: escapes, control characters and markup out, private things masked, cut to `most`."""
    from . import masker
    if text is None:
        return ""
    if not isinstance(text, str):
        raise ValueError("Send words, not numbers or lists, for labels, details and log lines")
    text = ANSI.sub("", text[: most * 4])
    text = TAG.sub("", CONTROL.sub(" ", text))
    text = masker.mask(text)[0]
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= most else text[: most - 1].rstrip() + "…"


def _audit(t, what):
    from . import api_v1
    try:
        api_v1.audit(t["data_dir"], "plugin_task", plugin=t["plugin"], action=t["action"], step=what,
                     result=("ok" if t.get("ok") else "stopped" if t.get("stopped") else "failed") if what == "ended" else None)
    except OSError:
        pass


def _end(t, now, ok, said):
    t.update(finished=True, ok=ok, ended=now, said=said)
    _last.setdefault(t["plugin"], {})[t["action"]] = {"label": t["label"], "ok": ok, "said": said, "ended": now}
    _audit(t, "ended")


def _tidy(now):
    for tid, t in list(_tasks.items()):
        if not t["finished"] and now - t["reported"] > t["limit"]:
            t["stopped"] = True
            _end(t, now, False, f"Stopped: it did not report for {t['limit'] // 60} minutes")
        if t["finished"] and now - t["ended"] > KEEP_FINISHED:
            del _tasks[tid]


def running(pid, now=None):
    with _lock:
        _tidy(now or time.time())
        return sum(1 for t in _tasks.values() if t["plugin"] == pid and not t["finished"])


def reserve(data_dir, pid, action, label, limit_minutes=10, now=None):
    """A new task id for this plug-in's action, before the action is sent. Busy when it already runs two."""
    now = now or time.time()
    with _lock:
        _tidy(now)
        if sum(1 for t in _tasks.values() if t["plugin"] == pid and not t["finished"]) >= MAX_RUNNING:
            raise Busy(f"It is already doing {MAX_RUNNING} things. Wait for one to finish")
        tid = secrets.token_hex(16)
        _tasks[tid] = {"id": tid, "plugin": pid, "action": action, "label": words(label, LABEL), "data_dir": data_dir,
                       "started": now, "reported": now, "limit": int(limit_minutes) * 60, "accepted": False,
                       "steps": [], "now": "", "done": None, "total": None, "log": collections.deque(maxlen=KEEP_LOG),
                       "finished": False, "ok": None, "said": "", "stopped": False}
        return tid


def accept(tid):
    """The plug-in answered with the task id: it reports. One audit line for the start."""
    with _lock:
        t = _tasks.get(tid)
        if t:
            t["accepted"] = True
            _audit(t, "started")


def drop(tid):
    """The plug-in did not take the task (an older plug-in, or it failed): it is forgotten."""
    with _lock:
        _tasks.pop(tid, None)


def _count(b, name):
    v = b.get(name)
    if v is None:
        return None
    if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= MAX_COUNT:
        raise ValueError(f"{name} must be a whole number from 0 to {MAX_COUNT}")
    return v


def _steps(raw):
    if not isinstance(raw, list) or len(raw) > MAX_STEPS:
        raise ValueError(f"steps must be a list of up to {MAX_STEPS} steps")
    out = []
    for i, s in enumerate(raw):
        if not isinstance(s, dict) or set(s) - {"id", "label", "state", "detail"}:
            raise ValueError(f"steps[{i}] must be {{id, label, state, detail}}")
        if not isinstance(s.get("id"), str) or not STEP_ID.match(s["id"]):
            raise ValueError(f"steps[{i}].id must be 1 to 40 letters, numbers, dots, dashes or lines")
        if s.get("state") not in STATES:
            raise ValueError(f"steps[{i}].state must be one of {', '.join(STATES)}")
        label = words(s.get("label"), LABEL)
        if not label:
            raise ValueError(f"steps[{i}] needs a label")
        out.append({"id": s["id"], "label": label, "state": s["state"], "detail": words(s.get("detail"), DETAIL)})
    return out


def report(pid, tid, b, now=None):
    """One report from the plug-in, checked whole before anything changes. LookupError for an id that is not this
    plug-in's, Finished after the end, TooSoon within a second of the last, ValueError for anything malformed."""
    now = now or time.time()
    if not isinstance(b, dict):
        raise ValueError("Send a JSON object")
    unknown = sorted(set(b) - BODY)
    if unknown:
        raise ValueError(f"{unknown[0][:40]} is not part of a task report")
    with _lock:
        _tidy(now)
        t = _tasks.get(tid) if isinstance(tid, str) and ID.match(tid) else None
        if not t or t["plugin"] != pid:
            raise LookupError("No task with that id for this plug-in")
        if t["finished"]:
            raise Finished("This task has finished")
        if now - t.get("last_report", 0) < EVERY:
            raise TooSoon(max(1, int(EVERY - (now - t["last_report"]) + 0.999)))
        steps = _steps(b["steps"]) if "steps" in b else None
        done, total = _count(b, "done"), _count(b, "total")
        d = t["done"] if done is None else done
        n = t["total"] if total is None else total
        if d is not None and n is not None and d > n:
            raise ValueError("done must not be more than total")
        log = b.get("log", [])
        if not isinstance(log, list) or len(log) > MAX_LOG_REPORT:
            raise ValueError(f"log must be a list of up to {MAX_LOG_REPORT} new lines")
        lines = [words(x, LOG_LINE) for x in log]
        for k in ("finished", "ok"):
            if k in b and not isinstance(b[k], bool):
                raise ValueError(f"{k} must be true or false")
        now_words = words(b["now"], DETAIL) if "now" in b else None
        said = words(b.get("said"), DETAIL)
        t["last_report"] = t["reported"] = now
        if steps is not None:
            t["steps"] = steps
        if now_words is not None:
            t["now"] = now_words
        t["done"], t["total"] = d, n
        t["log"].extend(x for x in lines if x)
        if b.get("finished"):
            ok = b.get("ok", True)
            _end(t, now, ok, said or ("Done" if ok else "It did not finish"))
        return {"ok": True, "finished": t["finished"]}


def view(pid, tid, now=None):
    """The task as the page draws it: words only."""
    now = now or time.time()
    with _lock:
        _tidy(now)
        t = _tasks.get(tid) if isinstance(tid, str) and ID.match(tid) else None
        if not t or t["plugin"] != pid:
            raise LookupError("No task with that id. A finished task is kept for 10 minutes")
        state = "running" if not t["finished"] else "done" if t["ok"] else "stopped" if t["stopped"] else "failed"
        return {"id": tid, "label": t["label"], "state": state, "now": t["now"], "steps": list(t["steps"]),
                "done": t["done"], "total": t["total"], "log": list(t["log"]), "said": t["said"],
                "started": int(t["started"]), "ended": int(t["ended"]) if t["finished"] else None}


def last(pid):
    """The last result of each of its tasks, for its page: {action id: {label, ok, said, ended}}."""
    with _lock:
        _tidy(time.time())
        return {a: dict(r, ended=int(r["ended"])) for a, r in (_last.get(pid) or {}).items()}


def forget(pid):
    """The plug-in was removed: its tasks and results go with it."""
    with _lock:
        for tid in [tid for tid, t in _tasks.items() if t["plugin"] == pid]:
            del _tasks[tid]
        _last.pop(pid, None)


def reset():
    with _lock:
        _tasks.clear()
        _last.clear()
