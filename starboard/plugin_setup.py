"""A plug-in's setup wizard and the setup results plug-ins share (plug-in API 1.42, DASH-1041).

A plug-in declares `setup_wizard` in its manifest: steps of one question each, what each step detects, how it tests itself and what
it saves. Starboard draws it with the shared wizard and never wakes the plug-in to do so; only a check that names the plug-in, and the
final `apply`, call it. Nothing here runs on a timer: state is written when a step is answered and read when a page opens.

- Where a run stands is in data/plugins/<id>/setup.json: state (not_started, in_progress, done, skipped), the answers so far (never a
  secret) and a hash of the definition, so a changed wizard asks only for the steps that are new.
- A share is a result one plug-in publishes for others: `share` in the owner's manifest names it, says which plug-ins may read and
  write it and, with `setting`, binds it to one of the owner's own settings, so there is one value and one owner. The reader names it in
  `uses`. Secrets are never shared. A write by another plug-in goes through the owner's settings check, so it is saved for the owner.
- A plug-in the running one needs (`needs_plugins`, API 1.41) that has never been set up has its steps marked `essential_for` asked
  first, and saved for it.
Every sentence returned is for a person: plain words, the plug-in named, no codes."""
import hashlib
import ipaddress
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from . import plugin_requires, plugins, plugins_admin as pa

KINDS = ("choice", "multi", "select", "text", "number", "address", "secret", "info")
TOP = {"title", "finish", "run_on_install", "steps", "apply", "checks", "share", "uses"}
STEP = {"id", "title", "question", "hint", "kind", "optional", "required", "error", "options", "value", "label", "unit", "min", "max",
        "detect", "check", "from", "saves", "essential_for", "option_prefix", "all_label"}
BUILT_IN_CHECKS = ("reach", "folder")
DETECTORS = ("own_address", "plugin_address", "media_folders", "jellyfin_address", "time_zone")
MOST_STEPS, MOST_OPTIONS, MOST_SHARES, MOST_TEXT = 30, 60, 30, 500
STEP_ID = r"^[a-z][a-z0-9_-]{0,39}$"
SHARE_NAME = r"^[a-z][a-z0-9_]{0,39}$"
USE = r"^([a-z0-9-]{3,40})\.([a-z][a-z0-9_]{0,39}):(read|write)$"
STATES = ("not_started", "in_progress", "done", "skipped")
SEP = "__"


# The manifest -------------------------------------------------------------------------------------------------------

def _text(v, most):
    return isinstance(v, str) and 0 < len(v.strip()) <= most


def manifest_problems(m):
    """Sentences for everything wrong with `setup_wizard`, `share` and `uses`; [] when there is no wizard or it is fine."""
    w = m.get("setup_wizard")
    if w is None:
        return []
    out = []
    if not isinstance(w, dict):
        return ["setup_wizard must be an object"]
    out += [f"setup_wizard: unknown field {k}" for k in sorted(set(w) - TOP)]
    if plugins._range_ok(str(m.get("starboard_api") or ""), "1.41.0"):
        out.append("A plug-in with setup_wizard needs starboard_api of >=1.42, as older Starboards do not run it")
    for k, most in (("title", 80), ("finish", 40)):
        if k in w and not _text(w[k], most):
            out.append(f"setup_wizard.{k} must be text of up to {most} characters")
    if "run_on_install" in w and not isinstance(w["run_on_install"], bool):
        out.append("setup_wizard.run_on_install must be true or false")
    settings = {s.get("key"): s for s in m.get("settings") or [] if isinstance(s, dict)}
    shares = w.get("share") or {}
    checks = w.get("checks") or {}
    if not isinstance(checks, dict) or not all(isinstance(k, str) and re.match(SHARE_NAME, k) and isinstance(v, dict) for k, v in checks.items()):
        out.append("setup_wizard.checks must name each check, such as reach, with an object")
        checks = {}
    for k, c in checks.items():
        if set(c) - {"built_in", "path"} or bool(c.get("built_in")) == bool(c.get("path")):
            out.append(f"setup_wizard.checks.{k} needs built_in (one of {', '.join(BUILT_IN_CHECKS)}) or path, not both")
        elif c.get("built_in") and c["built_in"] not in BUILT_IN_CHECKS:
            out.append(f"setup_wizard.checks.{k}.built_in must be one of {', '.join(BUILT_IN_CHECKS)}")
        elif c.get("path") and not (isinstance(c["path"], str) and re.match(r"^/[A-Za-z0-9/_.-]{0,100}$", c["path"]) and ".." not in c["path"]):
            out.append(f"setup_wizard.checks.{k}.path must be a path on the plug-in, such as /setup/check")
    if "apply" in w and not (isinstance(w["apply"], str) and re.match(r"^/[A-Za-z0-9/_.-]{0,100}$", w["apply"]) and ".." not in w["apply"]):
        out.append("setup_wizard.apply must be a path on the plug-in, such as /setup/apply")
    if (w.get("apply") or any(c.get("path") for c in checks.values())) and not (m.get("containers") or []):
        out.append("setup_wizard.apply and checks with a path need a container to call")
    if not isinstance(shares, dict) or len(shares) > MOST_SHARES:
        out.append(f"setup_wizard.share must name up to {MOST_SHARES} shared results")
        shares = {}
    for k, s in shares.items():
        if not re.match(SHARE_NAME, str(k)) or not isinstance(s, dict) or set(s) - {"setting", "read", "write"}:
            out.append(f"setup_wizard.share.{k}: a lower case name and an object of setting, read and write")
            continue
        if "setting" in s and not (s["setting"] in settings and settings[s["setting"]].get("type") not in ("custom", "secret")):
            out.append(f"setup_wizard.share.{k}.setting must be one of the plug-in's own settings, never a secret")
        for what in ("read", "write"):
            v = s.get(what, [] if what == "write" else "*")
            if not (v == "*" or (isinstance(v, list) and all(isinstance(i, str) and re.match(plugins.ID, i) for i in v))) or (what == "write" and v == "*"):
                out.append(f"setup_wizard.share.{k}.{what} must be a list of plug-in ids" + (" or *" if what == "read" else ""))
    uses = w.get("uses") or []
    if not (isinstance(uses, list) and len(uses) <= MOST_SHARES and all(isinstance(u, str) and re.match(USE, u) for u in uses)):
        out.append("setup_wizard.uses must list results such as radio.address:read or radio.lan_stations:write")
        uses = []
    steps = w.get("steps")
    if not (isinstance(steps, list) and 1 <= len(steps) <= MOST_STEPS):
        return out + [f"setup_wizard.steps must list 1 to {MOST_STEPS} steps"]
    seen = set()
    for i, s in enumerate(steps):
        where = f"setup_wizard.steps[{i}]"
        if not isinstance(s, dict):
            out.append(f"{where} must be an object")
            continue
        out += [f"{where}: unknown field {k}" for k in sorted(set(s) - STEP)]
        if not (isinstance(s.get("id"), str) and re.match(STEP_ID, s["id"])) or s.get("id") in seen or SEP in str(s.get("id")):
            out.append(f"{where}: id must be lower case letters, numbers, - and _, different from the others")
        seen.add(s.get("id"))
        for k, most in (("title", 40), ("question", 160), ("hint", 300), ("label", 120), ("unit", 40), ("error", 160)):
            if (k in ("title", "question") or k in s) and not _text(s.get(k), most):
                out.append(f"{where}: {k} must be text of up to {most} characters")
        kind = s.get("kind", "choice")
        if kind not in KINDS:
            out.append(f"{where}: kind must be one of {', '.join(KINDS)}")
        for k in ("optional", "required"):
            if k in s and not isinstance(s[k], bool):
                out.append(f"{where}: {k} must be true or false")
        opts = s.get("options")
        if opts is not None:
            if kind not in ("choice", "multi", "select") or not (isinstance(opts, list) and 1 <= len(opts) <= MOST_OPTIONS):
                out.append(f"{where}: options are for choice, multi and select steps, 1 to {MOST_OPTIONS}")
            else:
                for j, o in enumerate(opts):
                    if not (isinstance(o, dict) and _text(o.get("id"), 120) and _text(o.get("label"), 120) and not set(o) - {"id", "label", "hint", "recommended", "checked"}):
                        out.append(f"{where}.options[{j}]: an object of id and label, and perhaps hint, recommended and checked")
        elif kind in ("choice", "multi", "select") and not str(s.get("detect") or "").startswith("media_folders:"):
            out.append(f"{where}: a {kind} step needs options, or detect media_folders")
        det = s.get("detect")
        if det is not None:
            name = str(det).split(":", 1)[0]
            arg = str(det).split(":", 1)[1] if ":" in str(det) else ""
            if name not in DETECTORS or (name in ("plugin_address", "media_folders") and not arg) or (name not in ("plugin_address", "media_folders") and arg):
                out.append(f"{where}: detect must be one of own_address, plugin_address:<id>, media_folders:<folder>, jellyfin_address or time_zone")
        if s.get("check") is not None and s["check"] not in checks and s["check"] not in BUILT_IN_CHECKS:
            out.append(f"{where}: check {s['check']} is not in setup_wizard.checks")
        sv = s.get("saves")
        if sv is not None:
            if not (isinstance(sv, dict) and len(sv) == 1 and set(sv) <= {"setting", "share"}):
                out.append(f"{where}: saves is {{\"setting\": key}} or {{\"share\": name}}")
            elif "setting" in sv and sv["setting"] not in settings:
                out.append(f"{where}: saves.setting must be one of the plug-in's own settings")
            elif "setting" in sv and kind == "secret" and settings[sv["setting"]].get("type") != "secret":
                out.append(f"{where}: a secret step saves to a secret setting")
            elif "setting" in sv and kind != "secret" and settings[sv["setting"]].get("type") in ("secret", "custom"):
                out.append(f"{where}: only a secret step saves to a secret setting, and never to a custom one")
            elif "share" in sv and kind == "secret":
                out.append(f"{where}: a secret is never shared")
            elif "share" in sv and "." in str(sv["share"]):  # a result another plug-in owns, which this one has asked to write
                if f"{sv['share']}:write" not in uses:
                    out.append(f"{where}: saves.share {sv['share']} must be listed in setup_wizard.uses with :write")
            elif "share" in sv and sv["share"] not in shares:
                out.append(f"{where}: saves.share must be one of setup_wizard.share, or a result of another plug-in such as radio.lan_stations")
        if kind == "secret" and not sv:
            out.append(f"{where}: a secret step must save to a secret setting")
        if s.get("from") is not None and not (isinstance(s["from"], str) and f"{s['from']}:read" in uses):
            out.append(f"{where}: from must name a result listed in setup_wizard.uses with :read, such as radio.address:read")
        ess = s.get("essential_for")
        if ess is not None and not (isinstance(ess, list) and all(e == "*" or (isinstance(e, str) and re.match(plugins.ID, e)) for e in ess)):
            out.append(f"{where}: essential_for must list the plug-in ids that need this step first, or *")
    return out


def wizard_of(manifest):
    w = (manifest or {}).get("setup_wizard")
    return w if isinstance(w, dict) and isinstance(w.get("steps"), list) else None


def digest(w):
    return hashlib.sha256(json.dumps(w, sort_keys=True).encode()).hexdigest()[:16]


# What is kept -------------------------------------------------------------------------------------------------------

def _manifest(data_dir, pid):
    return pa._read_kept(os.path.join(pa.folder(data_dir, pid), "manifest.json"))


def _settings(data_dir, pid):
    return pa._read_kept(os.path.join(pa.folder(data_dir, pid), "settings.json"), {}) or {}


def read_state(data_dir, pid):
    s = pa._read(os.path.join(pa.folder(data_dir, pid), "setup.json"), {}) or {}
    return {"state": s.get("state") if s.get("state") in STATES else "not_started", "answers": s.get("answers") if isinstance(s.get("answers"), dict) else {},
            "hash": s.get("hash", ""), "at": s.get("at", 0)}


def write_state(data_dir, pid, st):
    import time
    pa._write(os.path.join(pa.folder(data_dir, pid), "setup.json"), {**st, "at": int(time.time())})


def _added(data_dir):
    return {p["id"]: p for p in pa.basics(data_dir)}


def _coerce(manifest, key, value):
    """A wizard answer is text; a switch setting takes true or false and a number setting a number."""
    t = next((x.get("type") for x in (manifest or {}).get("settings") or [] if isinstance(x, dict) and x.get("key") == key), "")
    if t == "switch":
        return str(value).strip().lower() in ("true", "yes", "on", "1")
    if t == "number":
        try:
            n = float(value)
            return int(n) if n == int(n) else n
        except (TypeError, ValueError):
            return value
    return value


def _shown(value):
    """A saved value as a wizard option id: a switch reads as yes or no."""
    return ("yes" if value else "no") if isinstance(value, bool) else value


# Shared results -----------------------------------------------------------------------------------------------------

def _shared_path(data_dir):
    return os.path.join(data_dir, "setup-shared.json")


def _stored(data_dir):
    s = pa._read(_shared_path(data_dir), {}) or {}
    return s if isinstance(s, dict) else {}


def _allowed(m, name, asker, what):
    """Whether `asker` may read or write the owner's share `name`: the owner allows it and the asker's manifest uses it."""
    share = ((wizard_of(m) or {}).get("share") or {}).get(name)
    if not isinstance(share, dict):
        return False
    who = share.get("read", "*") if what == "read" else share.get("write", [])
    return who == "*" or asker in (who or [])


def read_share(data_dir, owner, name, asker):
    """The shared value, or None: the owner's bound setting, or what was published. `asker` is a plug-in id (its `uses` are checked)
    or None for Starboard's own wizard, which has checked the asking plug-in's manifest already."""
    m = _manifest(data_dir, owner)
    if not m or owner not in _added(data_dir):
        return None
    if asker and asker != owner:
        am = _manifest(data_dir, asker)
        if f"{owner}.{name}:read" not in ((wizard_of(am) or {}).get("uses") or []) or not _allowed(m, name, asker, "read"):
            return None
    share = ((wizard_of(m) or {}).get("share") or {}).get(name)
    if not share:
        return None
    if share.get("setting"):
        v = _settings(data_dir, owner).get(share["setting"])
        return v if v not in ("", [], None) else None
    return (_stored(data_dir).get(owner) or {}).get(name)


def readable(data_dir, asker):
    """{"radio.address": value, ...}: every result this plug-in may read, that has a value."""
    out = {}
    am = _manifest(data_dir, asker) or {}
    for u in (wizard_of(am) or {}).get("uses") or []:
        mt = re.match(USE, u)
        if mt and mt.group(3) == "read" and (v := read_share(data_dir, mt.group(1), mt.group(2), asker)) is not None:
            out[f"{mt.group(1)}.{mt.group(2)}"] = v
    return out


def write_share(data_dir, owner, name, value, asker):
    """Saves a shared result for its owner. A plug-in other than the owner needs `owner.name:write` in its own uses and a place in the
    owner's write list. Raises LookupError (no such result) or PermissionError, both in words."""
    m = _manifest(data_dir, owner)
    share = ((wizard_of(m) or {}).get("share") or {}).get(name) if m and owner in _added(data_dir) else None
    if not share:
        raise LookupError(f"There is no shared result {owner}.{name}")
    names = {p["id"]: p["name"] for p in pa.basics(data_dir)}
    if asker != owner:
        am = _manifest(data_dir, asker)
        if f"{owner}.{name}:write" not in ((wizard_of(am) or {}).get("uses") or []) or not _allowed(m, name, asker, "write"):
            raise PermissionError(f"{names.get(owner, owner)} does not let {names.get(asker, asker)} change {name.replace('_', ' ')}")
    if isinstance(value, (dict, list)) or len(str(value)) > MOST_TEXT:
        raise ValueError("A shared result is one short value")
    if share.get("setting"):
        pa.save_settings(data_dir, owner, {share["setting"]: _coerce(m, share["setting"], value)})
    else:
        allv = _stored(data_dir)
        allv.setdefault(owner, {})[name] = value
        pa._write(_shared_path(data_dir), allv)
    return value


def forget(data_dir, owner):
    """A removed plug-in takes its published results with it."""
    allv = _stored(data_dir)
    if owner in allv:
        del allv[owner]
        pa._write(_shared_path(data_dir), allv)


def uses_words(manifest, names=None):
    """Plain lines for the install panel: what this plug-in's uses let it do with other plug-ins' results."""
    names = names or {}
    out = []
    for u in (wizard_of(manifest) or {}).get("uses") or []:
        mt = re.match(USE, u)
        if mt:
            who, what = names.get(mt.group(1)) or mt.group(1).replace("-", " ").capitalize(), mt.group(2).replace("_", " ")
            out.append(f"{'Can read' if mt.group(3) == 'read' else 'Can change'} {who}'s {what}")
    return out


# Detecting ----------------------------------------------------------------------------------------------------------

def _host_address(data_dir, pid):
    m = _manifest(data_dir, pid)
    if not m:
        return ""
    ports = (pa._read_kept(os.path.join(pa.folder(data_dir, pid), "state.json"), {}) or {}).get("ports") or {}
    for name, _inner, preferred in plugins.published_lan(m):
        ip = pa.home_ip()
        return f"http://{ip}:{ports.get(name) or preferred}" if ip else ""
    return ""


def detect(data_dir, pid, spec):
    """(value, options) from a detector, run now. Nothing is kept and nothing runs until a person opens the step."""
    name, _, arg = str(spec).partition(":")
    if name == "own_address":
        return _host_address(data_dir, pid), None
    if name == "plugin_address":
        return (_host_address(data_dir, arg) if arg in _added(data_dir) else ""), None
    if name == "media_folders":
        base = os.path.join(pa._media_dir_from(pa.folder(data_dir, pid)) or "", arg)
        try:
            found = sorted(n for n in os.listdir(base) if not n.startswith(".") and os.path.isdir(os.path.join(base, n)))[:MOST_OPTIONS - 1]
        except OSError:
            found = []
        return "", found
    if name == "time_zone":
        import time
        return time.tzname[0] if time.tzname else "", None
    if name == "jellyfin_address":
        j = pa._read_kept(os.path.join(pa.folder(data_dir, pid), "jellyfin.json"), {}) or {}
        return str(j.get("url") or ""), None
    return "", None


# Checking -----------------------------------------------------------------------------------------------------------

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def check_reach(address):
    """(ok, message): does a plug-in or app answer at this address. A home-network address is the point, so only an address that
    is not http or https, a cloud metadata name or a link-local one is refused. One request, 3 seconds, no redirects."""
    parts = urllib.parse.urlsplit(str(address or "").strip())
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or not host:
        return False, "The address must start with http:// or https://"
    try:
        if ipaddress.ip_address(host).is_link_local:
            return False, "That address is not one Starboard calls"
    except ValueError:
        if host in ("metadata.google.internal", "metadata"):
            return False, "That address is not one Starboard calls"
    url = f"{parts.scheme}://{parts.netloc}/health"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Starboard setup"})
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=3) as r:  # nosec B310: http or https only, checked above
            r.read(512)
        return True, "It answered"
    except urllib.error.HTTPError as e:
        return (e.code < 500, "It answered" if e.code < 500 else f"It answered with an error ({e.code})")
    except (OSError, ValueError):
        return False, "Nothing answered there within 3 seconds. Check the address and that the plug-in is on"


def check_folder(data_dir, pid, spec, value):
    base = os.path.join(pa._media_dir_from(pa.folder(data_dir, pid)) or "", spec)
    rel = str(value or "").partition(":")[2].strip("/")
    path = os.path.normpath(os.path.join(base, rel))
    if not (path == os.path.normpath(base) or path.startswith(os.path.normpath(base) + os.sep)):
        return False, "That folder is outside the media folder"
    return (True, "The folder is there") if os.path.isdir(path) else (False, "There is no such folder")


def run_check(data_dir, pid, w, step, answer, answers):
    """{"name", "ok", "message"} for the step's check, or None when it has none."""
    name = step.get("check")
    if not name:
        return None
    c = (w.get("checks") or {}).get(name) or {"built_in": name}
    kind = c.get("built_in")
    if kind == "reach":
        ok, msg = check_reach(answer)
        if not ok:  # a plug-in that rests until it is asked starts when Starboard calls it: wake the one at this address and look again
            ok, msg = _wake_and_retry(data_dir, answer, (ok, msg))
    elif kind == "folder":
        det = str(step.get("detect") or "")
        found = [check_folder(data_dir, pid, det.partition(":")[2], a) for a in (answer if isinstance(answer, list) else [answer])] if det.startswith("media_folders:") else [(True, "")]
        bad = [m for ok_, m in found if not ok_]
        ok, msg = (not bad, bad[0] if bad else "The folder is there" if len(found) == 1 else "The folders are there")
    else:
        from . import plugin_custom
        m = _manifest(data_dir, pid)
        try:
            got = plugin_custom.ask(data_dir, pid, m, {"choices": c["path"]}, {"check": name, "step": step["id"], "answer": answer, "answers": _plain(answers)})
        except ValueError as e:
            return {"name": name, "ok": False, "message": str(e)[:200]}
        ok, msg = bool(got.get("ok")), str(got.get("message") or "")[:200]
    return {"name": name, "ok": ok, "message": msg}


def _wake_and_retry(data_dir, address, failed, wait=2.0, tries=3):
    """When the address is another plug-in's own (its home address and port), start that plug-in as any call does and try again, for at
    most about 6 seconds. Anything else stays failed: Starboard wakes nothing it was not asked about."""
    import time
    from . import plugin_cards
    target = str(address or "").strip().rstrip("/")
    for p in pa.basics(data_dir):
        m = _manifest(data_dir, p["id"])
        if m and m.get("containers") and _host_address(data_dir, p["id"]) == target:
            try:
                plugin_cards._host(p["id"], m["containers"][0])  # wake=True: what every real call does
            except (OSError, KeyError, ValueError):
                return failed
            for _ in range(tries):
                time.sleep(wait)
                got = check_reach(address)
                if got[0]:
                    return got
            return failed
    return failed


def _plain(answers):
    return {k: v for k, v in (answers or {}).items() if isinstance(k, str) and isinstance(v, (str, list, int, float, bool))}


# The plan and the view ----------------------------------------------------------------------------------------------

def _needed(data_dir, pid, seen=None):
    """The added plug-ins `pid` needs that have a setup wizard, each once, deepest first."""
    seen = seen if seen is not None else [pid]
    out = []
    for need, _rng in plugin_requires.needs_of(_manifest(data_dir, pid)):
        if need not in seen and need in _added(data_dir):
            seen.append(need)
            out += _needed(data_dir, need, seen)
            if wizard_of(_manifest(data_dir, need)):
                out.append(need)
    return out


def plan(data_dir, pid):
    """[{plugin, name, steps: [step]}]: the needed plug-ins' essential steps that still have to be asked, then its own."""
    names = {p["id"]: p["name"] for p in pa.basics(data_dir)}
    groups = []
    for need in _needed(data_dir, pid):
        nm = _manifest(data_dir, need)
        if read_state(data_dir, need)["state"] == "done":
            continue
        steps = [s for s in wizard_of(nm)["steps"] if isinstance(s, dict) and ("*" in (s.get("essential_for") or []) or pid in (s.get("essential_for") or []))]
        if steps:
            groups.append({"plugin": need, "name": names.get(need, need), "steps": steps})
    own = wizard_of(_manifest(data_dir, pid))
    if own:
        groups.append({"plugin": pid, "name": names.get(pid, pid), "steps": [s for s in own["steps"] if isinstance(s, dict)]})
    return groups


def _start_value(data_dir, owner, step, answers, full):
    """A step's starting answer and where it came from: what was answered, what the plug-in has now, a shared result, or a detector."""
    if full in answers:
        return answers[full], "answered", None
    sv = step.get("saves") or {}
    if step.get("kind") != "secret":
        now = _settings(data_dir, owner).get(sv["setting"]) if sv.get("setting") else None
        if now not in (None, "", []) and now is not False:  # a switch that is off has not been chosen yet
            return _shown(now), "current", None
    if step.get("from"):
        o, _, n = step["from"].partition(".")
        v = read_share(data_dir, o, n, owner)
        if v not in (None, ""):
            return _shown(v), "shared", None
    if step.get("detect"):
        v, options = detect(data_dir, owner, step["detect"])
        if v or options:
            return v, "detected", options
    return step.get("value", ""), None, None


def view(data_dir, pid):
    """What the page draws: {type: wizard, title, mode, finish, steps, state, groups, has_essential} in the shared wizard's shape."""
    m = _manifest(data_dir, pid)
    w = wizard_of(m)
    if not w:
        raise LookupError("This plug-in has no setup wizard")
    st = read_state(data_dir, pid)
    groups = plan(data_dir, pid)
    steps = []
    for g in groups:
        answers = read_state(data_dir, g["plugin"])["answers"]
        for s in g["steps"]:
            full = f"{g['plugin']}{SEP}{s['id']}"
            kind = s.get("kind", "choice")
            value, source, found = _start_value(data_dir, g["plugin"], s, answers, s["id"])
            options = [{"id": o["id"], "label": o["label"], **({"hint": o["hint"]} if o.get("hint") else {}), **({"recommended": True} if o.get("recommended") else {})}
                       for o in s.get("options") or []]
            if found is not None:
                prefix = s.get("option_prefix", "")
                options = ([{"id": prefix, "label": s.get("all_label") or "All of it", "recommended": True}] if s.get("all_label") else []) \
                    + [{"id": prefix + f, "label": f} for f in found]
            if kind in ("choice", "select"):
                for o in options:
                    o["current" if source in ("current", "answered") else "checked"] = o["id"] == value if value else False
                    if not o.get("current") and not o.get("checked"):
                        o.pop("current", None)
                        o.pop("checked", None)
            elif kind == "multi":
                have = value if isinstance(value, list) else []
                for o in options:
                    if o["id"] in have:
                        o["checked"] = True
            steps.append({"id": full, "title": s["title"], "question": s["question"], "kind": "choice" if kind == "info" else kind,
                          **({"hint": s["hint"]} if s.get("hint") else {}), "optional": bool(s.get("optional")), "required": bool(s.get("required")),
                          **({"error": s["error"]} if s.get("error") else {}), "options": options,
                          **({"label": s["label"]} if s.get("label") else {}), **({"unit": s["unit"]} if s.get("unit") else {}),
                          **({"value": "" if kind == "secret" else (value if isinstance(value, (str, int, float)) else "")} if kind in ("text", "number", "address", "secret") else {}),
                          "source": source or "", "owner": g["plugin"], "owner_name": g["name"], "checked_by": bool(s.get("check")),
                          "info": kind == "info", "secret": kind == "secret"})
    resume = next((s["id"] for s in steps if s["id"].partition(SEP)[2] and s["id"] not in {f"{g['plugin']}{SEP}{k}" for g in groups for k in read_state(data_dir, g["plugin"])["answers"]}), "")
    return {"type": "wizard", "title": w.get("title") or f"Set up {m['name']}", "mode": "again" if st["state"] == "done" else "new",
            **({"mode_label": f"Run setup again for {m['name']}"} if st["state"] == "done" else {}), "finish": w.get("finish") or "Finish set-up",
            "steps": steps, "state": st["state"], "resume": resume, "stale": bool(st["hash"]) and st["hash"] != digest(w),
            "groups": [{"plugin": g["plugin"], "name": g["name"]} for g in groups]}


# Running ------------------------------------------------------------------------------------------------------------

def _find(data_dir, pid, full):
    plugin, sep, sid = str(full).partition(SEP)
    if not sep or plugin not in {g["plugin"] for g in plan(data_dir, pid)}:
        raise LookupError("That step is not in this wizard")
    for g in plan(data_dir, pid):
        if g["plugin"] == plugin:
            for s in g["steps"]:
                if s["id"] == sid:
                    return plugin, s
    raise LookupError("That step is not in this wizard")


def _clean_answer(step, answer):
    kind = step.get("kind", "choice")
    if kind == "multi":
        if not isinstance(answer, list):
            raise ValueError("Choose from the list")
        return [str(a)[:120] for a in answer[:MOST_OPTIONS]]
    if kind == "number":
        try:
            n = float(answer)
        except (TypeError, ValueError):
            raise ValueError(f"{step.get('label') or step['title']}: give a number") from None
        if n < step.get("min", float("-inf")) or n > step.get("max", float("inf")):
            raise ValueError(f"{step.get('label') or step['title']}: give a number from {step.get('min', '')} to {step.get('max', '')}".replace("from  to ", ""))
        return int(n) if n == int(n) else n
    if not isinstance(answer, (str, int, float)) or isinstance(answer, bool):
        raise ValueError("Give one answer")
    text = str(answer).strip()[:MOST_TEXT]
    if kind in ("choice", "select") and text and step.get("options") and text not in [o["id"] for o in step["options"]]:
        raise ValueError("Choose from the list")
    return text


def answer_step(data_dir, pid, full, answer, anyway=False):
    """Tests one answered step and, when it passes (or the person chose to keep it), saves it. {"ok", "checks": [..], "saved", "said"}.
    A secret is saved to its setting only, never to setup.json and never sent back."""
    plugin, step = _find(data_dir, pid, full)
    w = wizard_of(_manifest(data_dir, plugin))
    kind = step.get("kind", "choice")
    text = _clean_answer(step, answer) if kind != "info" else ""
    if step.get("required") and text in ("", []):
        raise ValueError(step.get("error") or f"Give an answer to {step['title'].lower()}")
    st = read_state(data_dir, plugin)
    chk = run_check(data_dir, plugin, w, step, text, {**st["answers"], step["id"]: text}) if text not in ("", []) or kind == "info" else None
    if chk:
        chk["name"] = step["title"]  # the check's own id is for the manifest; the person reads the step's name
    checks = [chk] if chk else []
    if chk and not chk["ok"] and not anyway:
        return {"ok": False, "checks": checks, "saved": False, "said": chk["message"] or "The check did not pass"}
    sv = step.get("saves") or {}
    if text not in ("", []):
        if sv.get("setting"):
            pa.save_settings(data_dir, plugin, {sv["setting"]: _coerce(_manifest(data_dir, plugin), sv["setting"], text)})
        elif sv.get("share"):
            owner, _, name = sv["share"].rpartition(".")
            write_share(data_dir, owner or plugin, name, text, plugin)  # saved for its owner when another plug-in's
    if kind != "secret":
        st["answers"][step["id"]] = text
    st["state"] = "in_progress" if st["state"] in ("not_started", "skipped", "done") else st["state"]
    st["hash"] = digest(w)
    write_state(data_dir, plugin, st)
    return {"ok": True, "checks": checks, "saved": True, "said": "Saved"}


def finish(data_dir, pid):
    """Calls each plug-in's apply for what it was asked, then marks each one done. {"said", "checks": [{name, ok, message}]}."""
    from . import plugin_custom
    lines = []
    for g in plan(data_dir, pid):
        plugin = g["plugin"]
        m = _manifest(data_dir, plugin)
        w = wizard_of(m)
        st = read_state(data_dir, plugin)
        now = _settings(data_dir, plugin)
        todo = [s for s in g["steps"] if s.get("required") and s["id"] not in st["answers"] and now.get((s.get("saves") or {}).get("setting")) in (None, "", [])]
        if todo:
            raise ValueError(f"Answer {todo[0]['title'].lower()} first")
        if w.get("apply"):
            try:
                got = plugin_custom.ask(data_dir, plugin, m, {"choices": w["apply"]}, {"action": "apply", "answers": _plain(st["answers"])})
            except ValueError as e:
                lines.append({"name": g["name"], "ok": False, "message": str(e)[:200]})
                continue
            lines.append({"name": g["name"], "ok": got.get("ok", True) is not False, "message": str(got.get("said") or "Set up")[:200]})
            for c in got.get("checks") or []:
                if isinstance(c, dict):
                    lines.append({"name": str(c.get("name") or "")[:80], "ok": bool(c.get("ok")), "message": str(c.get("message") or "")[:200]})
        every = all(s["id"] in st["answers"] or s.get("optional") or s.get("kind") == "info" for s in w["steps"] if isinstance(s, dict))
        st["state"] = "done" if plugin == pid or every else "in_progress"
        st["hash"] = digest(w)
        write_state(data_dir, plugin, st)
    bad = [x for x in lines if not x["ok"]]
    return {"said": "Set up finished" if not bad else "Set up finished, with something to check", "checks": lines}


def skip(data_dir, pid):
    st = read_state(data_dir, pid)
    st["state"] = "skipped"
    write_state(data_dir, pid, st)
    return {"said": "Skipped for now. You can set it up later from the plug-in's page"}


def reset(data_dir, pid):
    """Run setup again: the answers stay as Current values; the state goes back to not started."""
    st = read_state(data_dir, pid)
    st["state"] = "not_started"
    write_state(data_dir, pid, st)
    return {"said": "Ready to run again"}


def status(data_dir, pid, manifest=None):
    """{has, state, run_on_install, steps} for one plug-in, for lists and the plug-in's page."""
    w = wizard_of(manifest or _manifest(data_dir, pid))
    if not w:
        return {"has": False}
    st = read_state(data_dir, pid)
    return {"has": True, "state": st["state"], "run_on_install": bool(w.get("run_on_install")), "steps": len(w["steps"]), "answered": len(st["answers"]),
            "title": w.get("title") or ""}


def statuses(data_dir):
    return [{"id": p["id"], "name": p["name"], **s} for p in pa.basics(data_dir) if (s := status(data_dir, p["id"]))["has"]]
