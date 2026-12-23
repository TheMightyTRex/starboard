"""The shared pages (DASH-857): People, Libraries, Tasks, Backups, Keys, Now playing and devices, and the Version row,
built once and filled by each app's adapter (starboard/app_adapters). The browser side is web/js/shared-pages.js.

    GET  /api/shared/<app>                       -> {app, name, ready, why, page, ideas: [{id, title, actions: [{id, risk, form}]}]}
    GET  /api/shared/<app>/version               -> {app, name, version, latest, update, checked_at, container, said}
    GET  /api/shared/<app>/<idea>                -> {rows}
    POST /api/shared/<app>/<idea>/<action>/form  {ids}  -> {schema, values, about}   (a change that takes words, DASH-860)
    POST /api/shared/<app>/<idea>/<action>/test  {ids, values}  -> {ok, message}      (its values tried first, DASH-861)
    POST /api/shared/<app>/<idea>/<action>       {ids, values?, password?, confirmed?}
                                                 -> {said, changed, skipped, changes: [{id, name, before, after}]}

A change with a form (the adapter's <idea>_<action>_form) is checked against the form's schema here, with the one
settings validator (settings_schema.clean), before any gate or call; a value that does not fit is refused with the
field and the words ({error, errors: [{key, message}]}) and nothing is asked of the app.

The overview asks the app nothing. A read asks the app only when a person opens that part. A change is checked here,
never on the page: the risk of each one (app_adapters.RISK) decides whether it needs a plain confirmation or
Starboard's password again; it is written to the audit log (never a key or a password); and it is read back from the
app afterwards and said in words, with the old and the new state of each row it touched.
"""
import re

from . import app_adapters, logs, services, settings_schema

_ROUTE = re.compile(r"^/api/shared/(?P<app>[a-z][a-z0-9-]{0,40})(?:/(?P<idea>[a-z_]{1,20})(?:/(?P<action>[a-z_]{1,20})(?P<sub>/form|/test)?)?)?$")
ID = re.compile(r"^[0-9A-Za-z._:-]{1,128}$")
MOST_IDS = 200


class Refused(Exception):
    def __init__(self, status, message, **extra):
        super().__init__(message)
        self.status, self.message, self.extra = status, message, extra


def overview(services_list, app_id):
    """What the shared pages can draw for one app, from the settings alone (nothing is asked of the app)."""
    one = app_adapters.load(app_id)
    if one is None:
        return {"app": app_id, "name": "", "ready": False, "why": "Starboard has no shared pages for this app yet", "page": "", "ideas": []}
    ready = one.find_service(services_list) is not None
    ideas = [{"id": i, "title": app_adapters.IDEAS[i][0],
              "actions": [{"id": a, "risk": app_adapters.RISK.get((i, a), "none"), "form": _has_form(one, i, a)} for a in acts]}
             for i, acts in one.ideas().items()]
    return {"app": one.id, "name": one.name, "ready": ready, "page": one.page, "ideas": ideas,
            "why": "" if ready else f"{one.name} is not set up yet. Add it with its API key in Settings, Apps"}


def _adapter(app_id, idea=None, action=None):
    one = app_adapters.load(app_id)
    if one is None:
        raise LookupError("Starboard has no shared pages for that app")
    offered = one.ideas()
    if idea is not None and idea not in offered:
        raise LookupError(f"{one.name} does not give Starboard that")
    if action is not None and action not in offered[idea]:
        raise LookupError(f"{one.name} does not give Starboard that")
    return one


def _has_form(one, idea, action):
    return callable(getattr(one, f"{idea}_{action}_form", None))


def _ids(body):
    raw = body.get("ids")
    ids = [str(i)[:128] for i in raw][:MOST_IDS] if isinstance(raw, list) else []
    if any(not ID.match(i) for i in ids):
        raise ValueError("That is not one of the app's own names")
    return ids


def _form(one, services_list, idea, action, ids):
    """The checked schema of a change's form and what the app holds now (asks the app)."""
    got = getattr(one, f"{idea}_{action}_form")(services_list, ids)
    schema = settings_schema.check(got["schema"])
    return schema, got.get("values") or {}


def form(services_list, app_id, idea, action, body):
    """What a change's form draws: its schema and the app's values now, as the settings form expects them."""
    one = _adapter(app_id, idea, action)
    if not _has_form(one, idea, action):
        raise LookupError(f"{one.name} needs no form for that")
    schema, values = _form(one, services_list, idea, action, _ids(body))
    return settings_schema.view(schema, values)


def try_form(services_list, app_id, idea, action, body):
    """A form's values tried before they are saved (a news server, DASH-861): checked against the form's schema first, so
    nothing that does not fit is sent; the app is asked, and nothing is changed or audited."""
    one = _adapter(app_id, idea, action)
    tester = getattr(one, f"{idea}_{action}_test", None)
    if not (_has_form(one, idea, action) and callable(tester)):
        raise LookupError(f"{one.name} has nothing to test there")
    ids = _ids(body)
    schema, now = _form(one, services_list, idea, action, ids)
    try:
        how = {**now, **settings_schema.clean(schema, body.get("values") if body.get("values") is not None else {}, now)}
    except settings_schema.Invalid as e:
        raise Refused(400, str(e), errors=e.errors) from None
    got = tester(services_list, ids, how)
    return {"ok": bool(got.get("ok")), "message": str(got.get("message") or "")[:300]}


def read(services_list, app_id, idea):
    one = _adapter(app_id, idea)
    return {"rows": getattr(one, idea)(services_list)}


def _state(idea, row):
    """A row's state in words, for the read back (old and new): a list, so only what changed is said."""
    if row is None:
        return ["no longer listed"]
    if idea == "libraries":
        return [f"named {row.get('name', '')}", "folders " + (", ".join(row.get("folders") or []) or "none")]
    if idea == "people":
        return ["administrator" if row.get("admin") else "not an administrator", "paused" if row.get("paused") else "active"]
    if idea == "tasks":
        return [{"running": "running", "paused": "paused"}.get(row.get("state"), "not running")]
    if idea == "playing":
        return ["paused" if row.get("paused") else "playing"]
    if idea == "news_servers":
        return [f"{row.get('host', '')} port {row.get('port', '')}", "encrypted" if row.get("ssl") else "not encrypted",
                f"{row.get('connections', 0)} connections", "on" if row.get("on") else "off"]
    if idea == "categories":
        return [f"named {row.get('name', '')}", f"folder {row['folder']}" if row.get("folder") else "in the app's own downloads folder"]
    if idea == "invitations":
        return [str(row.get("state") or "listed")]
    if idea == "notifications":
        return ["on" if row.get("on") else "off"]
    return ["listed"]


def _moved(idea, old, new):
    """(before, after) in words, naming only what changed; the same words twice when nothing did."""
    if old is None and new is not None:  # something added
        return "not there yet", ", ".join(_state(idea, new))
    a, b = _state(idea, old), _state(idea, new)
    if a == b:
        return ", ".join(a), ", ".join(b)
    if len(a) == len(b):
        pairs = [(x, y) for x, y in zip(a, b) if x != y]
        return ", ".join(x for x, _ in pairs), ", ".join(y for _, y in pairs)
    return ", ".join(a), ", ".join(b)


READ_BACK = ("people", "tasks", "playing", "devices", "keys")  # a change these ideas show in their own list
READ_BACK_ACTIONS = {("libraries", "add"), ("libraries", "edit"), ("libraries", "remove"),  # and these changes of other ideas
                     ("categories", "add"), ("categories", "edit"), ("categories", "remove"),
                     ("news_servers", "add"), ("news_servers", "edit"), ("news_servers", "remove"),
                     ("invitations", "add"), ("invitations", "remove")}
MAKES = {("libraries", "add"), ("categories", "add"), ("news_servers", "add"), ("people", "add"), ("invitations", "add")}  # changes that make something new, so they name no row
EVERY = {("libraries", "scan"), ("libraries", "refresh"), ("libraries", "empty_trash")}  # changes that may name nothing, meaning all of them
VERBS = {("people", "pause"): "paused", ("people", "resume"): "resumed", ("people", "admin"): "made an administrator",
         ("people", "not_admin"): "no longer an administrator", ("people", "remove"): "removed",
         ("libraries", "scan"): "asked to scan for new and changed files", ("libraries", "refresh"): "asked to refresh everything",
         ("libraries", "add"): "added", ("libraries", "edit"): "changed", ("libraries", "remove"): "removed",
         ("libraries", "empty_trash"): "emptied of items whose files have gone", ("people", "access"): "given new access", ("tasks", "schedule"): "given a new time to run",
         ("tasks", "run"): "started", ("tasks", "pause"): "paused", ("tasks", "resume"): "resumed", ("backups", "make"): "asked to make a backup",
         ("devices", "sign_out"): "signed out", ("keys", "revoke"): "revoked", ("playing", "stop"): "stopped",
         ("categories", "add"): "added", ("categories", "edit"): "changed", ("categories", "remove"): "removed",
         ("news_servers", "add"): "added", ("news_servers", "edit"): "changed", ("news_servers", "remove"): "removed",
         ("news_servers", "test"): "tested",
         ("people", "add"): "added", ("invitations", "add"): "made", ("invitations", "remove"): "removed",
         ("notifications", "edit"): "changed", ("notifications", "test"): "tested"}
NOUNS = {"people": ("person", "people"), "libraries": ("library", "libraries"), "tasks": ("task", "tasks"), "backups": ("backup", "backups"),
         "devices": ("device", "devices"), "keys": ("key", "keys"), "playing": ("stream", "streams"),
         "categories": ("category", "categories"), "news_servers": ("news server", "news servers"),
         "invitations": ("invitation", "invitations"), "notifications": ("notification", "notifications")}


def act(handler, services_list, app_id, idea, action, body):
    """One change a person asked for, gated by its risk, done, read back and said in words."""
    one = _adapter(app_id, idea, action)
    ids = _ids(body)
    if not ids and (idea, action) not in EVERY and idea != "backups" and (idea, action) not in MAKES:
        raise ValueError("Choose at least one first")
    how = ""
    if _has_form(one, idea, action):  # checked before any gate, so a confirmation is only ever asked for a change that fits
        schema, now = _form(one, services_list, idea, action, ids)
        try:
            how = {**now, **settings_schema.clean(schema, body.get("values") if body.get("values") is not None else {}, now)}
        except settings_schema.Invalid as e:
            raise Refused(400, str(e), errors=e.errors) from None
    risk = app_adapters.RISK.get((idea, action), "none")
    if risk in ("confirm", "password") and body.get("confirmed") is not True:
        raise Refused(400, "Confirm the change first", reason="confirm")
    if risk == "password":
        handler.check_password(body)  # PasswordProblem (401 or 429), the same limit on attempts as every password check
    back = idea in READ_BACK or (idea, action) in READ_BACK_ACTIONS
    before = {r["id"]: r for r in getattr(one, idea)(services_list)} if back else {}
    got = getattr(one, f"{idea}_{action}")(services_list, ids, how)
    after = {r["id"]: r for r in getattr(one, idea)(services_list)} if back else {}
    changes = [{"id": d["id"], "name": d.get("name", ""),
                **({"before": str(d["before"])[:300], "after": str(d["after"])[:300]} if "before" in d and "after" in d else
                   dict(zip(("before", "after"), _moved(idea, before.get(d["id"]), after.get(d.get("now") or d["id"])))) if back else {})}
               for d in got.get("done", [])]
    n = got.get("changed", len(changes))
    noun = NOUNS[idea][0 if n == 1 else 1]
    if idea == "backups":
        said = f"{one.name} was asked to make a backup. It shows in the list when it is done"
    elif (idea, action) in EVERY and not ids:
        said = f"{one.name} was asked to " + {"scan": "scan every library for new and changed files", "refresh": "refresh everything in every library",
                                              "empty_trash": "empty the trash in every library"}[action]
    elif got.get("said"):  # the app's own words, such as a test's result
        said = f"{one.name}: {got['said']}"
    elif idea in ("libraries", "categories", "news_servers", "invitations"):
        said = f"{one.name}: {n} {noun} {VERBS[(idea, action)]} ({', '.join(c['name'] for c in changes[:10])})"
    else:
        said = f"{one.name}: {n} {noun} {VERBS[(idea, action)]}"
    moved = [c for c in changes if c.get("before") and c["before"] != c["after"]]
    if moved:
        said += ". " + "; ".join(f"{c['name'] or 'one'}: {c['before']} before, {c['after']} now" for c in moved[:10])
    if got.get("skipped"):
        said += f". {len(got['skipped'])} left as they were"
    from .api_v1 import audit
    for c in changes:
        audit(handler.app.data_dir, f"shared_{idea}_{action}", app=one.id, session=handler.session_label(), target=c["id"] or "all")
    logs.event("info", one.id, said)
    services.forget(one.service_type)
    return {"said": said, "changed": n, "skipped": got.get("skipped", []), "changes": changes}


def version_row(services_list, app_id):
    """The Version row, the same for every app, with or without an adapter: the version the container runs and what
    the last update check found (Apps, Updates; nothing new is asked of a registry), and what the app says of itself
    when it has an adapter."""
    from . import containers
    saved = [s for s in services_list or [] if isinstance(s, dict)]
    s = next((x for x in saved if x.get("id") == app_id), None) or next((x for x in saved if x.get("type") == app_id), None)
    if s is None:  # an app a plug-in runs (Kavita, DASH-863) is not a saved app: its adapter finds it
        one = app_adapters.load(app_id)
        if one is None or one.find_service(saved) is None:
            raise LookupError("This app is not set up in Starboard yet")
        s = {"id": app_id, "name": one.name, "type": app_id}
    out = {"app": s["id"], "name": s.get("name") or s["id"], "version": "", "latest": "", "update": None, "checked_at": None,
           "container": "", "said": ""}
    if containers.available():
        try:
            row = next((r for r in containers.apps([s]).get("items", []) if r["id"] == s["id"]), None)
        except containers.DockerError:
            row = None
        if row and row.get("container"):
            out.update(version=row["container"].get("version") or "", container=row["container"]["name"],
                       latest=row.get("latest") or "", update=row.get("update") if "update" in row else None)
            last = containers.last_check()
            out["checked_at"] = last["at"] if last else None
    one = app_adapters.load(s.get("type") or "")
    if one is not None and callable(getattr(one, "version", None)) and one.find_service([s]):
        try:
            own = one.version([s])
        except (services.ServiceError, OSError, ValueError):
            own = {}
        if own.get("version"):
            out["version"] = own["version"]
    if not out["version"]:
        out["said"] = f"{out['name']} does not report its version to Starboard"
    elif out["update"] is True:
        out["said"] = f"Version {out['latest'] or 'newer'} is ready. You have {out['version']}"
    elif out["update"] is False:
        out["said"] = "Up to date when last checked"
    else:
        out["said"] = "Not checked for updates yet"
    return out


def route(handler, method, path):
    m = _ROUTE.match(path)
    if not m:
        return handler.error(404, "Not found")
    app_id, idea, action = m.group("app"), m.group("idea"), m.group("action")
    app_adapters.DATA_DIR = handler.app.data_dir  # for an app a plug-in runs (DASH-863)
    saved = handler.app.config.data.get("services") or []
    try:
        if method == "GET" and idea is None:
            return handler.json(200, overview(saved, app_id))
        if method == "GET" and idea == "version" and action is None:
            return handler.json(200, version_row(saved, app_id))
        if method == "GET" and action is None:
            return handler.json(200, read(saved, app_id, idea))
        if method == "POST" and m.group("sub") == "/form":
            return handler.json(200, form(saved, app_id, idea, action, handler.body()))
        if method == "POST" and m.group("sub") == "/test":
            return handler.json(200, try_form(saved, app_id, idea, action, handler.body()))
        if method == "POST" and action is not None:
            return handler.json(200, act(handler, saved, app_id, idea, action, handler.body()))
        return handler.error(405, "Not allowed")
    except LookupError as e:
        return handler.error(404, str(e))
    except Refused as e:
        return handler.error(e.status, e.message, **e.extra)
    except ValueError as e:
        return handler.error(400, str(e))
    except services.ServiceError as e:
        return handler.error(502, str(e))
    except Exception as e:
        from .server import PasswordProblem
        if isinstance(e, PasswordProblem):
            return handler.error(e.status, e.message, reason="password")
        raise
