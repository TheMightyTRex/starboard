"""Reelix's admin settings from Starboard (DASH-154): sign in for one change, then sign out again.

Starboard keeps only Reelix's manager key. Reelix's providers (sites to search, download apps, media servers,
notifications and import lists) and its search settings need Reelix's admin rights, and an admin key could run any
command through Reelix's Custom Script notifier. So each change here signs in to Reelix with the admin password the
person has just typed (the `x-reelix-request` header Reelix wants for cookie sign-ins), makes the change, and signs
out again. The password is never kept. Since 25 December 2026 (DASH-779, owner's decision 4) the Reelix sign-in itself
is kept for the visit, in Starboard's memory only: tied to the Starboard session that typed the password, and to its
address, for 15 minutes unused and an hour at most. Signing out of Starboard, Sign out everywhere, a new password,
Lock Reelix's settings and Reelix refusing the sign-in all drop it. The browser keeps nothing. The security look is in
the owner's notes (design/REELIX-PASSWORD-ONCE-SECURITY-2026-12-25.md).

The forms come from Reelix itself: `/{kind}/schema` describes each kind of setting, so a field Reelix adds shows in
Starboard without a Starboard release. Starboard sends back only fields the schema names, with the kind of value the
schema gives. The schema list for sites to search is large (580 sites, about 2 MB), so the browser gets a slim list
(name, kind, public or not, language), kept here for 10 minutes, and asks for one site's fields when it is chosen.

Only Reelix's documented HTTP API is used; no Reelix code is copied (Reelix is GPL-3.0, Starboard MIT).
8 November 2026.
"""
import re
import sys
import threading
import time
import urllib.parse

from . import reelix_setup, reelix_site_wizard, reelix_sites, stack

KINDS = {
    "indexers": "Indexers (sites to search)",
    "downloadclients": "Download apps",
    "mediaservers": "Media servers",
    "notifications": "Notifications",
    "importlists": "Import lists",
}
CATALOGUE_FOR = 600  # seconds a slim schema list is kept, then dropped (lightweight rule)
_cache = {}
_cache_lock = threading.Lock()


class WrongPassword(Exception):
    pass


HOLD_IDLE = 15 * 60  # seconds a kept Reelix sign-in lasts unused (DASH-779)
HOLD_MOST = 60 * 60  # and at most, however often it is used
_held = {}  # hash of the Starboard session -> {"session", "base", "address", "version", "idle", "ends"}
_held_lock = threading.Lock()


def _log_out(session):
    try:
        session.call("POST", "/auth/logout", ok=(200, 204, 401), timeout=5)
    except reelix_setup.ReelixError:
        pass  # it ends on its own


def _let_go(sessions):
    if sessions:
        threading.Thread(target=lambda: [_log_out(x) for x in sessions], daemon=True).start()


def hold_for(handler):
    """Who may use a kept sign-in: (hash of this browser's Starboard session, its address, the session version)."""
    from . import auth
    token = handler.token() if hasattr(handler, "token") else None
    if not token:
        return None
    return auth.Sessions._key(token), handler.client_address_text(), handler.app.session_version


def _kept(hold, base):
    """The kept sign-in for this session, or None. Drops every one that ran out or no longer matches."""
    now, gone, found = time.monotonic(), [], None
    with _held_lock:
        for key, h in list(_held.items()):
            if now > h["idle"] or now > h["ends"] or (hold and h["version"] != hold[2]):  # a new password or Sign out everywhere
                gone.append(_held.pop(key)["session"])
        h = _held.get(hold[0]) if hold else None
        if h and (h["base"], h["address"], h["version"]) == (base, hold[1], hold[2]):
            h["idle"] = now + HOLD_IDLE
            found = h["session"]
        elif h:
            gone.append(_held.pop(hold[0])["session"])
    _let_go(gone)
    return found


def _keep(hold, base, session):
    now = time.monotonic()
    with _held_lock:
        old = _held.pop(hold[0], None)
        _held[hold[0]] = {"session": session, "base": base, "address": hold[1], "version": hold[2],
                          "idle": now + HOLD_IDLE, "ends": now + HOLD_MOST}
    _let_go([old["session"]] if old and old["session"] is not session else [])


def held(handler):
    """True when this browser's session has a kept Reelix sign-in, so the page need not ask."""
    hold = hold_for(handler)
    with _held_lock:
        h = _held.get(hold[0]) if hold else None
    return bool(h) and _kept(hold, h["base"]) is not None


def forget(key):
    """Drops the kept sign-in of one Starboard session (by its hash), or every one with key None."""
    with _held_lock:
        gone = [h["session"] for h in _held.values()] if key is None else [h["session"] for h in [_held.pop(key, None)] if h]
        if key is None:
            _held.clear()
    _let_go(gone)


class _Kept:
    """A kept sign-in in use: Reelix refusing it (it ran out at Reelix's end) asks for the password again."""

    def __init__(self, session, key):
        self.session, self.key = session, key

    def call(self, *a, **kw):
        try:
            return self.session.call(*a, **kw)
        except reelix_setup.ReelixError as e:
            if "said 401 " in f"{e} ":
                forget(self.key)
                raise WrongPassword("Reelix asked for its password again") from None
            raise

    def __getattr__(self, name):
        return getattr(self.session, name)


def base_url(data_dir, services):
    """Reelix's address: the one Install apps gave it, or else the Reelix entry on the dashboard (a Reelix the person
    added by hand). The dialog shows this address, so the person sees where the password goes."""
    url = stack.reelix_url(data_dir)
    if url:
        return url
    for s in services:
        if s.get("icon") == "reelix" and s.get("type") == "link" and s.get("url"):
            return str(s["url"]).rstrip("/")
    for s in services:
        if s.get("icon") == "reelix" and s.get("url"):
            return re.sub(r"/(radarr|sonarr|readarr|lidarr)/?$", "", str(s["url"]).rstrip("/"))
    return None


def service_id(services):
    """The id of the Reelix app in Manage apps, for its Restart (/api/services/<id>/restart), or "" when there is none:
    its web page entry first, as base_url chooses."""
    found = [s for s in services if s.get("icon") == "reelix" and s.get("enabled", True)]
    found.sort(key=lambda s: s.get("type") != "link")
    return found[0]["id"] if found else ""


class Visit:
    """Signed in to Reelix as an admin for one change: `with Visit(base, password) as reelix: reelix.call(...)`.
    Signs out on the way out, whatever happened."""

    def __init__(self, base, password, user=reelix_setup.ADMIN, opener=None, hold=None):
        if not base:
            raise ValueError("Starboard does not know where Reelix is. Add Reelix in Settings, Your apps first")
        self.base, self.password, self.user, self.opener = base, password, user or reelix_setup.ADMIN, opener
        self.hold, self.session, self.kept = hold, None, None
        if not password:
            self.kept = _kept(hold, base) if hold else None
            if self.kept is None:
                raise WrongPassword("Enter your Reelix password")

    def __enter__(self):
        if self.kept is not None:
            self.session = self.kept
            return _Kept(self.kept, self.hold[0])
        self.session = reelix_setup.Session(self.base, opener=self.opener)
        try:
            self.session.call("POST", "/auth/login", {"username": self.user, "password": self.password, "remember_me": False})
        except reelix_setup.ReelixError as e:
            if " 401 " in f" {e} " or "said 401" in str(e) or "said 403" in str(e):
                raise WrongPassword(f"Reelix did not accept that password for its user {self.user}") from None
            raise
        finally:
            self.password = None  # used once, then gone
        if self.hold:
            _keep(self.hold, self.base, self.session)  # the sign-in, not the password, for the visit (DASH-779)
            self.kept = self.session
            return _Kept(self.session, self.hold[0])
        return self.session

    def __exit__(self, *exc):
        if self.kept is not None:
            self.session = None
            return False
        try:
            self.session.call("POST", "/auth/logout", ok=(200, 204, 401))
        except reelix_setup.ReelixError:
            pass  # the session ends on its own; nothing is kept here either way
        self.session = None
        return False


def _slim(kind, entry):
    s = entry.get("schema") or {}
    out = {"implementation": s.get("implementation"), "name": s.get("name") or s.get("implementation"),
           "description": s.get("description") or "", "source": entry.get("source")}
    for k in ("protocol", "privacy", "language"):
        if entry.get(k):
            out[k] = entry[k]
    if s.get("info_url"):
        out["info_url"] = s["info_url"]
    if kind != "indexers":
        out["fields"] = s.get("fields") or []  # short lists: the fields come with them
    else:  # how it is signed in to, and the cookie guide for a cookie site (DASH-936, DASH-934)
        wiz = reelix_site_wizard
        out["login"] = wiz.login_of(s, entry.get("privacy"))
        if out["login"] == "cookie":
            out["cookie"] = wiz.cookie_help(s)
        out["wizard_fields"] = [f.get("name") for f in s.get("fields") or [] if isinstance(f, dict) and not f.get("advanced")]
    return out


def catalogue(reelix, kind, base=""):
    """What can be added for this kind: the slim list, from Reelix's schema (kept for CATALOGUE_FOR seconds)."""
    now = time.time()
    key = (base or reelix.base, kind)
    with _cache_lock:
        for k in [k for k, (t, _) in _cache.items() if now - t > CATALOGUE_FOR]:
            del _cache[k]
        if key in _cache:
            return _cache[key][1]
    _, raw = reelix.call("GET", f"/{kind}/schema", timeout=60)
    slim = [_slim(kind, e) for e in raw or [] if isinstance(e, dict)]
    slim.sort(key=lambda x: (x.get("source") != "builtin", str(x["name"]).lower()))
    with _cache_lock:
        _cache[key] = (now, slim)
    return slim


def forget_catalogues():
    with _cache_lock:
        _cache.clear()


def schema_of(reelix, kind, implementation):
    """One implementation's full schema (its fields), or ValueError when Reelix has no such thing."""
    _, raw = reelix.call("GET", f"/{kind}/schema", timeout=60)
    for e in raw or []:
        s = (e or {}).get("schema") or {}
        if s.get("implementation") == implementation:
            return {**_slim(kind, e), "fields": s.get("fields") or []}
    raise ValueError(f"Reelix has nothing called {implementation} in {KINDS.get(kind, kind)}")


MASK = re.compile(r"^\*{3,}$|^•{3,}$")


def clean_settings(fields, settings, editing=False):
    """Only the fields the schema names, each as the kind of value the schema gives. A secret left as Reelix's mask
    (or empty, when editing) is sent back as it came, so Reelix keeps the saved one."""
    settings = settings if isinstance(settings, dict) else {}
    out, problems = {}, []
    for f in fields:
        name, kind = f.get("name"), f.get("type")
        if not name or name not in settings:
            continue
        v = settings[name]
        if v is None or v == "":
            if f.get("required") and not (editing and kind == "secret"):
                problems.append(f"{f.get('label') or name} is needed")
            if editing and kind == "secret":
                continue
            out[name] = None if kind in ("number", "select") else ([] if kind in ("list", "multi_select") else "")
            continue
        try:
            if kind == "bool":
                out[name] = v if isinstance(v, bool) else str(v).lower() in ("1", "true", "on", "yes")
            elif kind == "number":
                n = float(v)
                out[name] = int(n) if n.is_integer() else n
            elif kind in ("list", "multi_select"):
                items = v if isinstance(v, list) else [x.strip() for x in re.split(r"[,\n]", str(v)) if x.strip()]
                out[name] = [int(x) if re.fullmatch(r"-?\d+", str(x)) else str(x) for x in items][:200]
            elif kind == "select":
                allowed = {str(o.get("value")): o.get("value") for o in f.get("options") or []}
                if allowed and str(v) not in allowed:
                    problems.append(f"{f.get('label') or name}: choose one of the choices")
                    continue
                out[name] = allowed.get(str(v), v)
            elif kind == "url":
                text = str(v).strip()
                if not re.match(r"^https?://[^\s/]+", text):
                    problems.append(f"{f.get('label') or name}: enter an address starting http:// or https://")
                    continue
                out[name] = text[:2000]
            elif kind == "secret" and MASK.match(str(v)):
                continue  # Reelix keeps the saved secret
            else:
                out[name] = str(v)[:4000]
        except (TypeError, ValueError):
            problems.append(f"{f.get('label') or name}: enter a number")
    if problems:
        raise ValueError(". ".join(problems))
    return out


def provider_body(schema, item, editing=False):
    name = str(item.get("name") or schema["name"]).strip()[:100]
    if not name:
        raise ValueError("Give it a name")
    priority = item.get("priority", 25)
    try:
        priority = max(1, min(50, int(priority)))
    except (TypeError, ValueError):
        priority = 25
    return {"implementation": schema["implementation"], "name": name, "enabled": bool(item.get("enabled", True)),
            "priority": priority, "tags": [int(t) for t in item.get("tags") or [] if str(t).isdigit()][:20],
            "settings": clean_settings(schema["fields"], item.get("settings"), editing)}


def listing(reelix, kind):
    """What Reelix has for this kind (secrets masked by Reelix), with each site's counters and state for indexers."""
    _, items = reelix.call("GET", f"/{kind}")
    items = [i for i in items or [] if isinstance(i, dict)]
    out = {"items": items}
    if kind == "indexers":
        try:
            _, stats = reelix.call("GET", "/indexers/stats")
            by_id = {s.get("indexer_id"): s for s in stats or []}
            for i in items:
                i["site_state"] = reelix_site_wizard.state_of(i)  # Working, Paused or Needs your attention, in words (DASH-936)
                s = by_id.get(i.get("id")) or {}
                i["stats"] = {k: s.get(k) for k in ("queries", "rss_queries", "grabs", "failures", "avg_response_ms")}
        except reelix_setup.ReelixError:
            pass
        try:
            _, status = reelix.call("GET", "/indexers/definitions/status")
            out["definitions"] = {k: status.get(k) for k in ("loaded", "last_sync", "last_error", "syncing")}
        except reelix_setup.ReelixError:
            pass
    return out


def find(items, provider_id):
    return next((i for i in items if str(i.get("id")) == str(provider_id)), None)


def test(reelix, kind, item):
    schema = schema_of(reelix, kind, str(item.get("implementation", "")))
    editing = bool(item.get("id"))
    body = provider_body(schema, item, editing)
    if editing:
        body["id"] = int(item["id"])  # Reelix fills masked secrets in from the saved one
    _, result = reelix.call("POST", f"/{kind}/test", body, timeout=60, ok=(200, 201, 400, 422))
    return result if isinstance(result, dict) else {"ok": False, "message": "Reelix gave no answer to the test"}


def save(reelix, kind, item):
    schema = schema_of(reelix, kind, str(item.get("implementation", "")))
    if item.get("id"):
        _, have = reelix.call("GET", f"/{kind}")
        old = find(have or [], item["id"])
        if not old:
            raise ValueError("Reelix no longer has that one. Load the page again")
        body = provider_body(schema, item, editing=True)
        merged = {**(old.get("settings") or {}), **body["settings"]}
        # Masked secrets go back as Reelix sent them, which Reelix reads as "keep the saved one".
        body["settings"] = merged
        _, saved = reelix.call("PUT", f"/{kind}/{int(item['id'])}", body)
    else:
        _, saved = reelix.call("POST", f"/{kind}", provider_body(schema, item))
    return saved


def remove(reelix, kind, provider_id):
    reelix.call("DELETE", f"/{kind}/{int(provider_id)}", ok=(200, 204))


# The route -------------------------------------------------------------------------------------------------------

_ROUTE = re.compile(r"^/api/reelix/admin/(?P<kind>[a-z]+)/(?P<action>[a-z-]+)$")


def visit(handler, base, body):
    """The Visit for a request from a Settings page: the password typed now, or the sign-in kept for this visit."""
    return Visit(base, str(body.get("password") or ""), str(body.get("user") or reelix_setup.ADMIN), hold=hold_for(handler))


def counts(app, address, body):
    """A request with a password counts towards Starboard's limit on password attempts; one that uses the kept
    sign-in does not. False when the limit is reached."""
    return not body.get("password") or app.limits.attempt(address)


def route(handler, method, path):
    """POST /api/reelix/admin/{kind}/{open|schema|test|save|remove} and /api/reelix/admin/search/{open|vpn}, with the
    Reelix password in the body (never in the address). Answers through the handler. A wrong password counts
    towards Starboard's own limit on password attempts."""
    app = handler.app
    m = _ROUTE.match(path)
    if method == "GET" and path == "/api/reelix/admin/about":
        return handler.json(200, {**about(app), "held": held(handler)})
    if method == "POST" and path == "/api/reelix/admin/visit/forget":  # Lock Reelix's settings (DASH-779)
        hold = hold_for(handler)
        forget(hold[0] if hold else "")
        return handler.json(200, {"held": False})
    if method != "POST" or not m:
        return handler.error(404, "Not found")
    kind, action = m.group("kind"), m.group("action")
    if kind not in KINDS and kind not in ("search", "library", "basics", "quality", "radio", "folders", "people", "system", "direct", "extras"):
        return handler.error(404, "Starboard does not change that part of Reelix")
    body = handler.body()
    address = handler.client_address_text()
    if not counts(app, address, body):
        return handler.error(429, "Too many attempts. Wait 15 minutes and try again", reason="password")
    base = base_url(app.data_dir, app.config.data["services"])
    try:
        with visit(handler, base, body) as reelix:
            app.limits.clear(address)
            out = _act(app, reelix, base, kind, action, body)
            if kind == "indexers" and isinstance(out, dict) and isinstance(out.get("items"), list):
                from . import reelix_site_health  # how many sites Reelix has, for the line on its card (DASH-559)
                reelix_site_health.record(app.data_dir, out["items"])
    except WrongPassword as e:
        return handler.error(401, str(e), reason="password")
    return handler.json(200, out)


def _act(app, reelix, base, kind, action, body):
    from . import logs
    if kind == "extras":  # tags, path mappings and the site list (DASH-204)
        from . import reelix_extras
        out = reelix_extras.act(reelix, action, body)
        if out.get("done"):
            logs.event("info", "reelix", out["done"])
        return out
    if kind == "direct":  # YouTube and Spotify in the full version (DASH-216, 217)
        from . import reelix_direct as rd
        acts = {"open": lambda: rd.state(reelix), "save": lambda: rd.save(reelix, body.get("on"), body.get("folder")),
                "spotify-start": lambda: rd.spotify_start(reelix), "spotify-finish": lambda: rd.spotify_finish(reelix, body.get("address")),
                "spotify-off": lambda: rd.spotify_disconnect(reelix), "preview": lambda: rd.preview(reelix, body),
                "queue": lambda: rd.queue(reelix), "start": lambda: rd.start(reelix, body),
                "change": lambda: rd.change(reelix, body.get("id"), str(body.get("what", "")))}
        if action not in acts:
            raise ValueError("Not something Starboard does")
        out = acts[action]()
        if out.get("done"):
            logs.event("info", "reelix", out["done"])
        # Kept for Starboard's Reelix health, which has only the manager key (DASH-218)
        from . import reelix_direct_health
        reelix_direct_health.record(app.data_dir, state=out if "tools" in out else None,
                                    queue=out if action in ("queue", "start", "change") else None)
        return out
    if kind == "system":  # Reelix's backups, logs and tasks in System (DASH-201, 202, 203)
        from . import reelix_system as rs
        acts = {"backups": lambda: rs.backups(reelix), "backup-now": lambda: rs.backup_now(reelix),
                "backup-settings": lambda: rs.backup_settings(reelix, body.get("every"), body.get("keep")),
                "backup-place": lambda: rs.backup_place(app.data_dir, reelix, body.get("place")),
                "restore": lambda: rs.restore(reelix, body.get("name")), "logs": lambda: rs.logs(reelix, str(body.get("level", "")), body.get("lines")),
                "tasks": lambda: rs.tasks(reelix), "run-task": lambda: rs.run_task(reelix, body.get("task"))}
        if action not in acts:
            raise ValueError("Not something Starboard does")
        out = acts[action]()
        if out.get("done"):
            logs.event("info", "reelix", out["done"])
        if "restore_waiting" in out:  # the app Restart Reelix restarts, beside a restore that waits (DASH-470)
            out["service"] = service_id(app.config.data["services"])
            from . import reelix_backup_place  # where the backups are kept, and whether another disk is on offer (DASH-386)
            out["place"] = reelix_backup_place.place(app.data_dir, out.get("folder"))
        return out
    if kind == "folders":  # library folders after set-up (DASH-194)
        from . import reelix_folders
        if action == "open":
            return reelix_folders.listing(reelix)
        if action in ("add", "remove"):
            out = reelix_folders.change(reelix, action, body)
            logs.event("info", "reelix", out["done"])
            return out
        raise ValueError("Not something Starboard does")
    if kind == "people":  # users and roles (DASH-199)
        from . import reelix_people
        if action == "open":
            return reelix_people.listing(reelix)
        if action == "role":
            out = reelix_people.set_role(reelix, body.get("id"), str(body.get("role", "")))
            logs.event("info", "reelix", out["done"])
            return out
        raise ValueError("Not something Starboard does")
    if kind == "basics":  # the basic settings (DASH-226)
        from . import reelix_basics, setup_answers
        if action == "open":
            out = reelix_basics.state(reelix)
            if out.get("tmdb"):  # a key added in Reelix or in Basics also clears Still to set up
                from . import setup_left
                setup_left.record(app.config.data_dir, tmdb=True)
            return out
        if action == "test-tmdb":
            setup_answers.test_tmdb(body.get("tmdb"))
            return {"ok": True, "message": setup_answers.WORDS["tmdb"]["ok"]}
        if action == "save":
            out = reelix_basics.save(reelix, body.get("changes"))
            for line in out["done"]:
                logs.event("info", "reelix", line)
            if (body.get("changes") or {}).get("tmdb"):
                from . import reelix_waiting, setup_left
                setup_left.record(app.config.data_dir, tmdb=True)
                reelix_waiting.nudge()  # titles a move could not match may match now (DASH-253)
            return out
        raise ValueError("Not something Starboard does")
    if kind == "quality":  # Picture quality in full (DASH-196)
        from . import reelix_quality
        if action == "open":
            return reelix_quality.state(reelix)
        if action in ("choose", "save"):
            out = reelix_quality.choose(reelix, body.get("id")) if action == "choose" else reelix_quality.save(reelix, body.get("id"), body.get("changes"))
            for line in out["done"]:
                logs.event("info", "reelix", line)
            return out
        raise ValueError("Not something Starboard does")
    if kind == "radio":  # point Reelix's radio at Audiobookshelf's Radio library (radio import, 10 November 2026)
        from . import radio_import
        if action in ("sources", "sources-save"):  # Settings, Radio (12 November 2026)
            from . import radio_settings
            if action == "sources":
                return radio_settings.state(reelix)
            out = radio_settings.save(reelix, body)
            logs.event("info", "reelix", "Radio sources saved: " + "; ".join(out["done"]))
            return out
        if action == "connect":
            out = radio_import.connect(reelix, app.config)
            from . import setup_left
            setup_left.record(app.config.data_dir, radio=True)
            for line in out["done"]:
                logs.event("info", "reelix", line)
            return out
        raise ValueError("Not something Starboard does")
    if kind == "library":  # naming and background pace (DASH-188, DASH-200)
        from . import reelix_library
        if action == "open":
            return reelix_library.state(reelix)
        if action == "preview":
            return reelix_library.preview(reelix, body.get("naming"))
        if action == "save":
            out = reelix_library.save(reelix, body.get("naming"), body.get("pace"))
            logs.event("info", "reelix", "Naming and background work saved")
            return out
        raise ValueError("Not something Starboard does")
    if kind == "search":
        if action == "open":
            return reelix_sites.search_state(reelix, app.data_dir)
        if action in ("vpn", "private"):
            done = (reelix_sites.set_vpn(reelix, app.data_dir, bool(body.get("on"))) if action == "vpn"
                    else reelix_sites.set_private(reelix, bool(body.get("on"))))
            logs.event("info", "reelix", done)
            return {"done": done, **reelix_sites.search_state(reelix, app.data_dir)}
        raise ValueError("Not something Starboard does")
    if action == "open":
        out = listing(reelix, kind)
        out["catalogue"] = catalogue(reelix, kind, base)
        if kind == "indexers":
            out["suggested"] = [i for i, _, _ in reelix_sites.SUGGESTED]
        if kind == "mediaservers":
            out["offers"] = reelix_sites.media_server_offers(app.config.data["services"], app.data_dir, out["items"], active=_active(app))
            if out["items"]:
                from . import setup_left
                setup_left.record(app.data_dir, media_servers=True)
        if kind == "importlists":
            out["offers"] = reelix_sites.watchlist_offers(app.config.data["services"], out["items"], active=_active(app))
        if kind == "downloadclients":  # DASH-257: the ones that differ from Starboard's set-up, for Repair
            from . import download_repair
            out["repair"] = download_repair.needs(app.data_dir, out["items"])
        return out
    if action == "schema":
        return schema_of(reelix, kind, str(body.get("implementation", "")))
    item = body.get("item") if isinstance(body.get("item"), dict) else {}
    if kind == "indexers" and action == "reset":  # Reset and retry (DASH-936)
        reelix_site_wizard.reset(reelix, sys.modules[__name__], body.get("id"))
        logs.event("info", "reelix", f"{KINDS[kind]}: reset the back-off of one ({body.get('id')})")
        return listing(reelix, kind)
    if kind == "indexers" and action in ("wizard-test", "wizard-save"):  # the add a site wizard (DASH-936)
        wiz = reelix_site_wizard
        if action == "wizard-test":
            return wiz.test(reelix, sys.modules[__name__], item)
        out = wiz.save(reelix, sys.modules[__name__], item)
        if out.get("saved"):
            logs.event("info", "reelix", f"{KINDS[kind]}: added {out['saved'].get('name') if isinstance(out['saved'], dict) else item.get('name')} with the wizard")
            out.update(listing(reelix, kind))
        return out
    if action == "test":
        return test(reelix, kind, item)
    if action == "save":
        saved = save(reelix, kind, item)
        logs.event("info", "reelix", f"{KINDS[kind]}: saved {saved.get('name') if isinstance(saved, dict) else item.get('name')}")
        return {"saved": saved, **listing(reelix, kind)}
    if action == "remove":
        remove(reelix, kind, body.get("id"))
        logs.event("info", "reelix", f"{KINDS[kind]}: removed one ({body.get('id')})")
        return listing(reelix, kind)
    if action == "connect" and kind == "mediaservers":
        done = reelix_sites.connect_media_servers(reelix, app.config.data["services"], app.data_dir,
                                                  only=str(body.get("app") or "") or None, active=_active(app))
        for line in done:
            logs.event("info", "reelix", line)
        if any(line.startswith("Connected") for line in done):
            from . import setup_left
            setup_left.record(app.data_dir, media_servers=True)
        return {"done": done, **listing(reelix, kind),
                "offers": reelix_sites.media_server_offers(app.config.data["services"], app.data_dir, listing(reelix, kind)["items"], active=_active(app))}
    if action == "connect" and kind == "importlists":
        if str(body.get("app") or "") != "plex":
            raise ValueError("Not something Starboard does")
        done = reelix_sites.add_plex_watchlist(reelix, app.config.data["services"])
        for line in done:
            logs.event("info", "reelix", line)
        got = listing(reelix, kind)
        return {"done": done, **got, "offers": reelix_sites.watchlist_offers(app.config.data["services"], got["items"], active=_active(app))}
    if action == "repair" and kind == "downloadclients":
        from . import download_repair
        done = download_repair.repair(reelix, app.data_dir)
        for line in done:
            logs.event("info", "reelix", line)
        out = listing(reelix, kind)
        return {"done": done, **out, "repair": download_repair.needs(app.data_dir, out["items"])}
    if action == "add-sites" and kind == "indexers":
        done = reelix_sites.add_sites(reelix, reelix_sites.clean_choice(body.get("sites")))
        for line in done:
            logs.event("info", "reelix", line)
        return {"done": done, **listing(reelix, kind)}
    raise ValueError("Not something Starboard does")


def _active(app):
    from . import mediaserver
    return mediaserver.active_id(app.config.data)


def about(app):
    """What the Settings, Reelix page needs before the password: where Reelix is, and what Starboard could connect."""
    base = base_url(app.data_dir, app.config.data["services"])
    host = urllib.parse.urlparse(base).netloc if base else None
    return {"address": host, "installed_here": bool(stack.reelix_url(app.data_dir)),
            "vpn": reelix_sites.vpn_available(app.data_dir), "kinds": KINDS,
            "edition": stack.edition_of(stack.reelix_in_stack(app.data_dir)),
            "media_keys": [k for k in ("jellyfin", "emby", "plex", "audiobookshelf")
                           if any(s.get("type") == k and s.get("api_key") for s in app.config.data["services"])]}
