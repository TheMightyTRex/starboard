"""Starboard's own settings on the shared settings model (DASH-868, batch S1): the plain parts of Settings, General,
Security and People, drawn by the one renderer (settings_pages.py and web/js/settings-schema.js).

Pages, each a schema file starboard.<page>.json:
    names       General: the server name and the dashboard name (Save changes)
    coming-up   General, Pages and lists: what Coming up shows (each change at once)
    logs        General, Logs: how long and how much (each change at once)
    sessions    Security, Sessions: how long Remember me lasts (Save changes)
    person      People: one person's details; "person" in the body names them, none adds a new person

The values are written through the same functions as before (config.update_general and people.add or update), so the
saved shapes do not change and every check those functions make still applies. A key whose value is the same as the
saved one is never written again, so re-saving a page changes nothing (for example Detailed logging "For 24 hours"
keeps its end time). On and off settings, schedules and folders stay on their own rows (the F4 decision, DASH-858).
The password gate is unchanged: nothing on these pages asked for the password before, and nothing does now; changing
the password, signing out everywhere, API keys and forgetting a person keep their own forms with the password."""
import contextlib
import types

from . import settings_pages, settings_schema

PAGES = ("names", "coming-up", "logs", "sessions", "person")


@contextlib.contextmanager
def session(handler, body):
    person = (body or {}).get("person")
    yield types.SimpleNamespace(app=handler.app, person=str(person) if person else "")


def _as_choice(f, current):
    """A saved value the list no longer has stays a choice, so opening and saving the page never changes it."""
    if current not in (None, "") and str(current) not in [c["value"] for c in f["choices"]]:
        f["choices"].append({"value": str(current), "label": str(current)})


def schema(page, current):
    s = settings_pages.load("starboard", page)
    current = current or {}
    for g in s["groups"]:
        for f in g["fields"]:
            if f.get("kind") == "choice" and f.get("keep_current"):
                _as_choice(f, current.get(f["key"]))
    return s


def read(ctx, page):
    d = ctx.app.config.data
    if page == "names":
        return {"server_name": d.get("server_name") or "", "site_name": d.get("site_name") or ""}, {}
    if page == "coming-up":
        return {"upcoming_view": d.get("upcoming_view") or "list", "upcoming_days": str(d.get("upcoming_days") or 14)}, {}
    if page == "logs":
        lg = d.get("logs") or {}
        return {"keep_days": str(lg.get("keep_days", 30)), "max_mb": str(lg.get("max_mb", 50)), "detail": lg.get("detail") or "off"}, {}
    if page == "sessions":
        return {"session_days": d.get("session_days", 7)}, {}
    if not ctx.person:
        return {"name": "", "email": "", "role": "household"}, {}
    p = _person(ctx)
    return {"name": p.get("name", ""), "email": p.get("email", ""), "role": p.get("role", "household")}, {}


def _person(ctx):
    from . import people
    found = next((p for p in people.listing(ctx.app.data_dir, [])["people"] if p["id"] == ctx.person), None)
    if not found:
        raise LookupError("No person with that id")
    return found


def _changed(values, current):
    return {k: v for k, v in values.items() if str(v if v is not None else "") != str(current.get(k) if current.get(k) is not None else "")}


def _general(ctx, incoming, key_of):
    from .config import ConfigError
    try:
        ctx.app.config.update_general(incoming)
    except ConfigError as e:
        raise settings_schema.Invalid([{"key": key_of, "message": str(e)}]) from None


def write(ctx, page, values, current):
    changes = _changed(values, current)
    if page == "person":
        return _write_person(ctx, values, current)
    if not changes:
        return []
    if page == "names":
        for k in ("server_name", "site_name"):
            if k in changes:
                _general(ctx, {k: changes[k] or ""}, k)
        return ["Settings, General: names saved"]
    if page == "coming-up":
        if "upcoming_view" in changes:
            _general(ctx, {"upcoming_view": changes["upcoming_view"]}, "upcoming_view")
        if "upcoming_days" in changes:
            _general(ctx, {"upcoming_days": int(changes["upcoming_days"])}, "upcoming_days")
        return ["Settings, General: Coming up saved"]
    if page == "logs":
        logs = {k: (v if k == "detail" else int(v)) for k, v in changes.items()}
        _general(ctx, {"logs": logs}, next(iter(logs)))
        log = getattr(ctx.app, "log", None)
        if log is not None:
            log.prune()  # new limits apply at once (DASH-451), with no timer
        return ["Settings, General: log limits saved"]
    if page == "sessions":
        _general(ctx, {"session_days": int(changes["session_days"])}, "session_days")
        return ["Settings, Security: how long Remember me lasts saved"]
    raise LookupError("Starboard has no settings page with that name")


def _write_person(ctx, values, current):
    from . import people
    v = {**current, **values}
    v["email"] = v.get("email") or ""
    try:
        if ctx.person:
            p = people.update(ctx.app.data_dir, ctx.person, v["name"], v["email"], v["role"])
            return [f"Person changed: {p['name']}"]
        p = people.add(ctx.app.data_dir, v["name"], v["email"], v["role"])
    except people.PeopleError as e:
        words = str(e)
        key = "email" if "email" in words else "role" if "Household" in words else "name"
        raise settings_schema.Invalid([{"key": key, "message": words}]) from None
    ctx.person = p["id"]  # the answer reads the new person back
    return [f"Person added: {p['name']} ({people.ROLES[p['role']][0]})"]
