"""App operations through Starboard (plug-in API 1.33, capability app-operations, DASH-859).

A plug-in asks Starboard to do one named thing in an app, such as refreshing a Jellyfin library:

    POST /api/v1/plugin/apps/<app>/<operation>      with its own key, and a JSON object of arguments
    {"item_id": "e9843c0b...", "mode": "default"}

Starboard finds the operation in its own registry (app_operations.json, read from disk on each call), checks that the
plug-in was approved the operation's permission, checks every argument, builds the request itself from the address
and key saved now, calls the app, keeps only the fields the operation lists, masks them and answers. The plug-in never
gets the app's key, its other routes or Starboard's settings.

Security (control plan, platform.md 4c):
- Allow-list: only operations in the registry; a plug-in cannot add one. Only GET and POST (DELETE only with the person
  gate). Paths are templates with typed holes: a value must match its pattern in full and is URL-encoded, so no `..`,
  `?`, `#`, `%2e` or line break can change the path. Bodies are built by Starboard, never passed through.
- 404 for an operation the plug-in was not approved for, an unknown one, or another app's. The route answers only the
  plug-in's own key while it is active (api_v1.plugin_of_key), so a person's key, another plug-in's, a renewed or
  expired key, or a turned-off plug-in gets 404 or 401, and a refused key is counted as for any route.
- Person gate: an operation marked gate "person" does not run. It waits (at most 5 for each plug-in, 24 hours) for a
  person to review it on the plug-in's page and agree with Starboard's password. The page sends back the SHA-256
  fingerprint of what it showed; Starboard rebuilds the request and runs it only when the fingerprint is the same, then
  forgets it, so it cannot run twice.
- Rate limits: a token bucket for each plug-in and operation, from the registry, and one call at a time for each
  plug-in (a second waits up to 10 seconds). 429 with Retry-After.
- Answers: only the fields in keep, each of its listed kind (an id must look like an id, a number must be a number);
  words go through masker.py. At most 500 rows and 256 KB. An app's own error is reduced to words. A redirect is never
  followed, so the key goes only to the address saved for the app.
- Audit: one plugin_app_call line for each call (plug-in, operation, result), never an argument value or a key. The
  last 50 calls are kept in the plug-in's folder for its page, "What it asked other apps to do".

Nothing runs at rest: no thread, no timer. The rate buckets hold one small entry for each plug-in and operation used in
the last hour, pruned when read; the waiting reviews hold at most 5 for each plug-in.
"""
import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

REGISTRY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_operations.json")
APP = re.compile(r"^[a-z][a-z0-9-]{1,30}$")
OP = re.compile(r"^[a-z][a-z0-9-]{1,30}(\.[a-z][a-z0-9-]{1,30}){1,3}$")
RATE = re.compile(r"^([1-9][0-9]{0,3})/(minute|hour)$")
HOLE = re.compile(r"\{([a-z][a-z0-9_]{0,30})\}")
WINDOW = {"minute": 60, "hour": 3600}
KINDS = ("id", "number", "choice", "bool")
KEEP_KINDS = ("text", "hex32", "number", "bool")
METHODS = ("GET", "POST", "DELETE")
GATES = ("none", "person")
SECRET = re.compile(r"(api_?key|token|password|secret|cookie|authori[sz]ation|pass|pin|hash|session)", re.I)
MAX_ARGS_BYTES = 2048
MAX_VALUE = 200
MAX_ROWS = 500
MAX_ANSWER = 256 * 1024
MAX_READ = 4 * 1024 * 1024
TEXT = 300
TIMEOUT = 20
BUSY_WAIT = 10
MAX_WAITING = 5
KEEP_WAITING = 24 * 3600
KEEP_RECORD = 50
RECORD = "app-calls.jsonl"
HEX32 = re.compile(r"^[0-9a-f]{32}$")

_lock = threading.Lock()
_turn = threading.Condition(_lock)
_busy = set()  # plug-in ids with a call running now
_buckets = {}  # (plug-in id, operation id) -> [tokens, last time]
_waiting = {}  # plug-in id -> {request id: the request waiting for a person}


class Refused(ValueError):
    """An argument or body that is not right: 400, before any call."""


class TooMany(Exception):
    def __init__(self, message, wait):
        super().__init__(message)
        self.wait = int(max(1, wait))


class Full(Exception):
    """Five requests wait for review already: 409."""


class Changed(Exception):
    """The request is not what the person reviewed: 409."""


class NotSetUp(Exception):
    """The app has no saved address and key: 409."""


class Failed(Exception):
    """The app did not do it: 502, in words."""


# The registry -------------------------------------------------------------------------------------------------------

def registry(path=None):
    """The registry, read from disk now. Every entry is checked; a broken one is left out (and the tests fail)."""
    with open(path or REGISTRY, encoding="utf-8") as f:
        raw = json.load(f)
    apps = raw.get("apps") or {}
    ops = {}
    for op in raw.get("operations") or []:
        if not problems(op, apps):
            ops[op["id"]] = op
    return apps, ops


def problems(op, apps):
    """What is wrong with one registry entry, in words. Used on every read and by the tests."""
    from . import plugins
    out = []
    if not isinstance(op, dict):
        return ["An operation must be an object"]
    if not (isinstance(op.get("id"), str) and OP.match(op["id"])):
        out.append("id must be app.thing.verb")
    elif op.get("app") not in apps or not op["id"].startswith(op["app"] + "."):
        out.append(f"{op.get('id')}: app must be one of the registry's apps and start the id")
    if op.get("permission") not in plugins.APP_OPERATIONS or not str(op.get("permission")).startswith(str(op.get("app")) + ":"):
        out.append(f"{op.get('id')}: permission must be one of the app's own operation permissions, never a whole key")
    if op.get("method") not in METHODS:
        out.append(f"{op.get('id')}: method must be GET or POST")
    if op.get("method") == "DELETE" and op.get("gate") != "person":
        out.append(f"{op.get('id')}: DELETE needs gate person")
    if op.get("gate") not in GATES:
        out.append(f"{op.get('id')}: gate must be none or person")
    if not (isinstance(op.get("rate"), str) and RATE.match(op["rate"])):
        out.append(f"{op.get('id')}: rate must be such as 6/hour")
    if not (isinstance(op.get("words"), str) and 0 < len(op["words"]) <= 80):
        out.append(f"{op.get('id')}: words must say what it does")
    path = op.get("path")
    args = op.get("args")
    if not isinstance(args, dict):
        return out + [f"{op.get('id')}: args must be an object"]
    if not (isinstance(path, str) and path.startswith("/") and re.match(r"^[A-Za-z0-9/_{}.-]+$", path) and ".." not in path):
        out.append(f"{op.get('id')}: path must be a plain path with holes such as {{item_id}}")
    for name, a in args.items():
        if not (re.match(r"^[a-z][a-z0-9_]{0,30}$", name) and isinstance(a, dict) and a.get("kind") in KINDS) or SECRET.search(name):
            out.append(f"{op.get('id')}: argument {name} must be a plain name with a kind from {', '.join(KINDS)}")
            continue
        if a["kind"] == "id" and not (isinstance(a.get("pattern"), str) and a["pattern"].startswith("^") and a["pattern"].endswith("$")):
            out.append(f"{op.get('id')}: argument {name} needs a whole pattern, from ^ to $")
        if a["kind"] == "choice" and not (isinstance(a.get("choices"), dict) and a["choices"]):
            out.append(f"{op.get('id')}: argument {name} needs choices")
        if a["kind"] == "number" and not (isinstance(a.get("min"), int) and isinstance(a.get("max"), int)):
            out.append(f"{op.get('id')}: argument {name} needs min and max")
    for hole in HOLE.findall(str(path)):
        if hole not in args or args[hole]["kind"] not in ("id", "choice", "number") or not args[hole].get("required"):
            out.append(f"{op.get('id')}: the path hole {hole} must be a required id, choice or number")
    keep = op.get("keep")
    if not isinstance(keep, dict) or any(k not in KEEP_KINDS for k in keep.values()):
        out.append(f"{op.get('id')}: keep must name fields and their kinds")
    elif any(SECRET.search(f) for f in keep):
        out.append(f"{op.get('id')}: keep must never name a key, token or password field")
    return out


def find(app, op_id, path=None):
    """(app entry, operation) or LookupError. The operation must belong to the app in the address."""
    if not (APP.match(app or "") and OP.match(op_id or "")):
        raise LookupError("Nothing here for this key")
    apps, ops = registry(path)
    op = ops.get(op_id)
    if not op or op["app"] != app:
        raise LookupError("Nothing here for this key")
    return apps[app], op


def operations_for(permissions, path=None):
    """[{id, app, words, permission, gate}] a plug-in with these permissions may ask for: for its page and the docs."""
    _, ops = registry(path)
    return [{"id": o["id"], "app": o["app"], "words": o["words"], "permission": o["permission"], "gate": o["gate"]}
            for o in ops.values() if o["permission"] in (permissions or [])]


# Arguments and the request -------------------------------------------------------------------------------------------

def clean_args(op, body):
    """The arguments, each checked against its kind, with defaults. Refused on anything else."""
    if body is None:
        body = {}
    if not isinstance(body, dict):
        raise Refused("Send the arguments as a JSON object, such as {}")
    if len(json.dumps(body, separators=(",", ":"))) > MAX_ARGS_BYTES:
        raise Refused(f"The arguments are too long: up to {MAX_ARGS_BYTES} bytes")
    extra = sorted(set(body) - set(op["args"]))
    if extra:
        raise Refused(f"{op['id']} takes no argument named {str(extra[0])[:40]}")
    out = {}
    for name, a in op["args"].items():
        if name not in body:
            if a.get("required"):
                raise Refused(f"{op['id']} needs {name}")
            if "default" in a:
                out[name] = a["default"]
            continue
        v = body[name]
        if a["kind"] == "id":
            if not (isinstance(v, str) and len(v) <= MAX_VALUE and v.isascii() and v.isprintable() and re.fullmatch(a["pattern"], v)):
                raise Refused(f"{name} must be an id such as the app gives")
        elif a["kind"] == "number":
            if not (isinstance(v, int) and not isinstance(v, bool) and a["min"] <= v <= a["max"]):
                raise Refused(f"{name} must be a whole number from {a['min']} to {a['max']}")
        elif a["kind"] == "choice":
            if not (isinstance(v, str) and v in a["choices"]):
                raise Refused(f"{name} must be one of {', '.join(a['choices'])}")
        elif a["kind"] == "bool":
            if not isinstance(v, bool):
                raise Refused(f"{name} must be true or false")
        out[name] = v
    return out


def _fill(value, op, args):
    """A query or body value with its {hole} filled from the cleaned arguments; None when the argument is not given."""
    if isinstance(value, list):
        return [x for x in (_fill(v, op, args) for v in value) if x is not None]
    if isinstance(value, dict):
        return {k: x for k, x in ((k, _fill(v, op, args)) for k, v in value.items()) if x is not None}
    m = HOLE.fullmatch(value) if isinstance(value, str) else None
    if not m:
        return value
    name = m.group(1)
    if name not in args:
        return None
    a = op["args"][name]
    return a["choices"][args[name]] if a["kind"] == "choice" else args[name]


def build(op, args):
    """(method, path with query, JSON body or None), from the template and the cleaned arguments only."""
    def hole(m):
        a = op["args"][m.group(1)]
        v = args[m.group(1)]
        v = a["choices"][v] if a["kind"] == "choice" else v
        return urllib.parse.quote(str(v), safe="")
    path = HOLE.sub(hole, op["path"])
    query = {k: v for k, v in (_fill(op.get("query") or {}, op, args)).items()}
    if query:
        path += "?" + urllib.parse.urlencode({k: str(v).lower() if isinstance(v, bool) else v for k, v in sorted(query.items())})
    body = _fill(op["body"], op, args) if "body" in op else None
    return op["method"], path, body


def service_of(services_list, app):
    """{url, api_key} saved for the app now, or NotSetUp. Read on every call, so a changed address is used at once."""
    from . import services as svc
    if app == "jellyfin":
        s = next((s for s in services_list or [] if s.get("type") == "jellyfin" and s.get("enabled", True)
                  and s.get("url") and s.get("api_key")), None)
        url = (s or {}).get("url", "")
    elif app == "reelix":
        s = next((r for r in svc.reelix_native(services_list or []) if r.get("api_key")), None)
        url = (s or {}).get("url", "")
    else:
        s, url = None, ""
    if not s:
        raise NotSetUp(f"Add {app.capitalize()} in Settings, Manage apps, with its key")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
        raise NotSetUp(f"The address saved for {app.capitalize()} is not an http or https address")
    return {"url": url.rstrip("/"), "api_key": s["api_key"]}


def fingerprint(pid, rid, op, args, base):
    """SHA-256 of what the person reviews: the plug-in, the request, the operation, the request built and the address."""
    method, path, body = build(op, args)
    raw = json.dumps({"plugin": pid, "request": rid, "operation": op["id"], "method": method, "path": path, "body": body,
                      "address": base}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


# The call ------------------------------------------------------------------------------------------------------------

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follows a redirect: the app's key goes only to the address saved for it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _opener():
    from . import tls
    return tls.opener(_NoRedirect)


def _headers(app_entry, key):
    h = {"User-Agent": "Starboard", "Accept": "application/json"}
    if app_entry["auth"] == "mediabrowser":
        h["Authorization"] = f'MediaBrowser Token="{key}"'
    else:
        h["X-Api-Key"] = key
    return h


def call(app_entry, op, args, service, opener=None):
    """Calls the app and answers what the operation keeps. Failed, in words, on anything else."""
    method, path, body = build(op, args)
    name = app_entry["name"]
    data = json.dumps(body).encode() if body is not None else (b"" if method == "POST" else None)
    headers = _headers(app_entry, service["api_key"])
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(service["url"] + path, data=data, method=method, headers=headers)
    try:
        with (opener or _opener()).open(req, timeout=TIMEOUT) as r:
            raw = r.read(MAX_READ + 1)
    except urllib.error.HTTPError as e:
        code = e.code
        e.close()
        if 300 <= code < 400:
            raise Failed(f"{name} answered with a redirect, which Starboard does not follow") from None
        if code in (401, 403):
            raise Failed(f"{name} refused Starboard's key") from None
        if code == 404:
            raise Failed(f"{name} did not find that") from None
        raise Failed(f"{name} answered with error {code}") from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        raise Failed(f"Starboard cannot reach {name}") from None
    if len(raw) > MAX_READ:
        raise Failed(f"{name} answered with more than Starboard reads")
    if not op["keep"]:
        return {"ok": True}
    try:
        got = json.loads(raw or b"null")
    except ValueError:
        raise Failed(f"{name} did not answer with JSON") from None
    return keep(op, got)


def _dig(row, dotted):
    for part in dotted.split("."):
        if not isinstance(row, dict) or part not in row:
            return None
        row = row[part]
    return row


def _put(out, dotted, value):
    parts = dotted.split(".")
    for part in parts[:-1]:
        out = out.setdefault(part, {})
    out[parts[-1]] = value


def _kept(kind, v):
    from . import masker
    if kind == "hex32":
        return v.lower() if isinstance(v, str) and HEX32.match(v.lower()) else None
    if kind == "number":
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    if kind == "bool":
        return v if isinstance(v, bool) else None
    if not isinstance(v, str):
        return None
    v = masker.mask(v[: TEXT * 2])[0]
    return v if len(v) <= TEXT else v[: TEXT - 1] + "…"


def keep(op, got):
    """Only the fields the operation lists, each of its kind; rows cut to 500 and the answer to 256 KB."""
    where = op.get("list")
    rows = got if where == "" else (got.get(where) if isinstance(got, dict) and where else None)
    single = where is None
    if single:
        rows = [got] if isinstance(got, dict) else []
    if not isinstance(rows, list):
        rows = []
    out, cut = [], len(rows) > MAX_ROWS
    for row in rows[:MAX_ROWS]:
        if not isinstance(row, dict) or (op.get("only_with") and not row.get(op["only_with"])):
            continue
        one = {}
        for field, kind in op["keep"].items():
            v = _kept(kind, _dig(row, field))
            if v is not None:
                _put(one, field, v)
        out.append(one)
    while out and len(json.dumps(out, separators=(",", ":"))) > MAX_ANSWER:
        out, cut = out[: len(out) // 2], True
    if single:
        return {"ok": True, "item": out[0] if out else {}}
    return {"ok": True, "items": out, "cut": cut}


# Limits --------------------------------------------------------------------------------------------------------------

def _take(pid, op, now):
    """Takes one token from the plug-in's bucket for this operation, or TooMany. Buckets idle for an hour are pruned."""
    n, per = RATE.match(op["rate"]).groups()
    n, window = int(n), WINDOW[per]
    for k in [k for k, b in _buckets.items() if now - b[1] > 3600]:
        del _buckets[k]
    tokens, last = _buckets.get((pid, op["id"]), [float(n), now])
    tokens = min(float(n), tokens + (now - last) * n / window)
    if tokens < 1:
        _buckets[(pid, op["id"])] = [tokens, now]
        raise TooMany(f"Up to {n} of {op['id']} a {per} for each plug-in", (1 - tokens) * window / n)
    _buckets[(pid, op["id"])] = [tokens - 1, now]


def _enter(pid):
    with _turn:
        end = time.monotonic() + BUSY_WAIT
        while pid in _busy:
            left = end - time.monotonic()
            if left <= 0:
                raise TooMany("One call at a time for each plug-in. Try again in a moment", 5)
            _turn.wait(left)
        _busy.add(pid)


def _leave(pid):
    with _turn:
        _busy.discard(pid)
        _turn.notify_all()


# Record and audit ----------------------------------------------------------------------------------------------------

def _audit(data_dir, pid, op_id, result, by="plug-in"):
    from . import api_v1
    try:
        api_v1.audit(data_dir, "plugin_app_call", plugin=pid, operation=op_id, result=result, by=by)
    except OSError:
        pass


def _record(data_dir, pid, op, result, by="plug-in", now=None):
    from . import plugins_admin
    path = os.path.join(plugins_admin.folder(data_dir, pid), RECORD)
    line = json.dumps({"at": int(now or time.time()), "operation": op["id"], "words": op["words"], "result": result[:160], "by": by})
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()
        if len(lines) > KEEP_RECORD * 2:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.writelines(lines[-KEEP_RECORD:])
            os.replace(tmp, path)
    except OSError:
        pass


def record_of(data_dir, pid):
    """The last 50 calls, newest first: when, which operation in words, the result and who asked."""
    from . import plugins_admin
    try:
        with open(os.path.join(plugins_admin.folder(data_dir, pid), RECORD), encoding="utf-8") as f:
            lines = f.readlines()[-KEEP_RECORD:]
    except OSError:
        return []
    out = []
    for line in reversed(lines):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append({k: r.get(k) for k in ("at", "operation", "words", "result", "by")})
    return out


# The route -----------------------------------------------------------------------------------------------------------

def ask(data_dir, plugin, permissions, services_list, app, op_id, body, opener=None, now=None, registry_path=None):
    """One call from a plug-in. LookupError (404) unless the plug-in was approved the operation's permission."""
    pid = plugin["id"]
    app_entry, op = find(app, op_id, registry_path)
    if op["permission"] not in (permissions or []):
        raise LookupError("Nothing here for this key")
    args = clean_args(op, body)
    now = now or time.time()
    with _lock:
        _take(pid, op, now)
    service = service_of(services_list, app)
    if op["gate"] == "person":
        return _wait_for_person(data_dir, pid, op, args, now)
    _enter(pid)
    try:
        out = call(app_entry, op, args, service, opener)
    except Failed as e:
        _audit(data_dir, pid, op["id"], "failed")
        _record(data_dir, pid, op, f"Failed: {e}", now=now)
        raise
    finally:
        _leave(pid)
    _audit(data_dir, pid, op["id"], "ok")
    _record(data_dir, pid, op, "Done" if not op["keep"] else f"Read {len(out.get('items') or [])} rows" if "items" in out else "Read", now=now)
    return out


def _tidy(now):
    for pid in list(_waiting):
        for rid in [r for r, w in _waiting[pid].items() if now - w["at"] > KEEP_WAITING]:
            del _waiting[pid][rid]
        if not _waiting[pid]:
            del _waiting[pid]


def _wait_for_person(data_dir, pid, op, args, now):
    with _lock:
        _tidy(now)
        mine = _waiting.setdefault(pid, {})
        if len(mine) >= MAX_WAITING:
            if not mine:
                del _waiting[pid]
            raise Full(f"{MAX_WAITING} changes already wait for review on its page")
        rid = secrets.token_hex(16)
        mine[rid] = {"id": rid, "operation": op["id"], "app": op["app"], "args": args, "at": now}
    _audit(data_dir, pid, op["id"], "waiting for review")
    _record(data_dir, pid, op, "Waiting for review", now=now)
    return {"ok": True, "waiting": rid, "said": "Waiting for a person to review it on the plug-in's page"}


def waiting(pid, services_list, registry_path=None, now=None):
    """What waits for review, as the page shows it: the operation in words, each argument with its label, and the
    fingerprint of exactly that. A request whose operation left the registry, or whose app has no address, is shown
    as such and cannot be run."""
    with _lock:
        _tidy(now or time.time())
        rows = [dict(w) for w in (_waiting.get(pid) or {}).values()]
    apps, ops = registry(registry_path)
    out = []
    for w in sorted(rows, key=lambda w: w["at"]):
        op = ops.get(w["operation"])
        row = {"id": w["id"], "operation": w["operation"], "at": int(w["at"]), "app": (apps.get(w["app"]) or {}).get("name", w["app"])}
        if not op:
            out.append({**row, "words": "An operation this Starboard no longer has", "lines": [], "fingerprint": None})
            continue
        lines = [{"label": op["args"][k].get("label", k), "value": str(v)} for k, v in w["args"].items()]
        try:
            base = service_of(services_list, op["app"])["url"]
            fp = fingerprint(pid, w["id"], op, w["args"], base)
        except NotSetUp:
            fp = None
        out.append({**row, "words": op["words"], "lines": lines, "fingerprint": fp})
    return out


def decide(data_dir, pid, rid, decision, given, services_list, opener=None, registry_path=None, now=None):
    """The person's answer to one waiting request: decline, or run after the password (checked by the caller). The
    request is taken out first, so it can never run twice; a changed request is refused and nothing runs."""
    with _lock:
        w = (_waiting.get(pid) or {}).pop(rid, None) if isinstance(rid, str) else None
        if pid in _waiting and not _waiting[pid]:
            del _waiting[pid]
    if not w:
        raise LookupError("Nothing waits for review with that id. It may have run or been declined already")
    apps, ops = registry(registry_path)
    op = ops.get(w["operation"])
    if decision == "decline" or not op:
        _audit(data_dir, pid, w["operation"], "declined", by="person")
        if op:
            _record(data_dir, pid, op, "Declined", by="person", now=now)
        return {"ok": True, "said": "Declined. Nothing was changed"}
    if decision != "run":
        with _lock:
            _waiting.setdefault(pid, {})[rid] = w
        raise Refused("Choose run or decline")
    service = service_of(services_list, op["app"])
    if not (isinstance(given, str) and secrets.compare_digest(given, fingerprint(pid, rid, op, w["args"], service["url"]))):
        _audit(data_dir, pid, op["id"], "refused: changed after review", by="person")
        _record(data_dir, pid, op, "Refused: it changed after review", by="person", now=now)
        raise Changed("This request is not the one you reviewed. Nothing was changed. The plug-in can ask again")
    _enter(pid)
    try:
        call(apps[op["app"]], op, w["args"], service, opener)
    except Failed as e:
        _audit(data_dir, pid, op["id"], "failed", by="person")
        _record(data_dir, pid, op, f"Failed: {e}", by="person", now=now)
        raise
    finally:
        _leave(pid)
    _audit(data_dir, pid, op["id"], "ok", by="person")
    _record(data_dir, pid, op, "Done after review", by="person", now=now)
    return {"ok": True, "said": f"Done: {op['words']}"}


def forget(pid):
    """A plug-in removed: its buckets and waiting requests go with it."""
    with _lock:
        _waiting.pop(pid, None)
        for k in [k for k in _buckets if k[0] == pid]:
            del _buckets[k]


def reset():
    with _lock:
        _waiting.clear()
        _buckets.clear()
        _busy.clear()
