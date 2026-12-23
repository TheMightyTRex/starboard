"""One route for every settings page drawn from a schema (DASH-856, issue 584):

    POST /api/settings/<app>/<page>/open   {password?, user?}                       -> {schema, values, about}
    POST /api/settings/<app>/<page>/save   {values, password?, user?, confirmed?}   -> {schema, values, about, done, restart_needed}
    POST /api/settings/<app>/<page>/test   {values, ...}                            -> {ok, message, key}

The page draws the answer with the design system's settings-form (web/js/settings-schema.js). Every value is checked by
settings_schema.clean, the one validator, against the schema the page was drawn from, so a key that was not on the
page is refused. The gate is the server's, never the page's: a change to a field gated "password" needs Starboard's
password in the body (the same limit on attempts as every password check), and a field with confirm words needs
"confirmed": true. An "app-admin" page signs in to the app for this one request (Reelix's admin password).

Each app is an adapter module with:
    PAGES                                   the page names it has
    session(handler, body)                  a context manager giving what read and write need (signed in to the app)
    schema(page, current)                   the page's schema (from starboard/settings_schemas/<app>.<page>.json)
    read(ctx, page)                         (values, about) as the app holds them now
    write(ctx, page, values, current)       saves the checked values; gives what was done, in words
    test(ctx, page, values)                 optional: {ok, message, key}
Nothing is loaded until a settings page asks: the adapter and its schema file are read for each request and freed.
"""
import contextlib
import importlib
import json
import pathlib
import re

from . import logs, settings_schema

SCHEMAS = pathlib.Path(__file__).resolve().parent / "settings_schemas"
ADAPTERS = {"reelix": "reelix_forms", "subtitles": "reelix_subtitles", "tdarr": "settings_page_apps:Tdarr", "dispatcharr": "settings_page_apps:Dispatcharr",
            "jellyfin": "settings_page_apps:Jellyfin", "qbittorrent": "app_adapters.downloads:QBittorrentSettings",
            "sabnzbd": "app_adapters.downloads:SabnzbdFolders", "nzbget": "app_adapters.downloads:NzbgetFolders",
            "starboard": "settings_page_starboard", "janitorr": "janitorr:Settings", "kapowarr": "settings_page_apps:Kapowarr"}
_ROUTE = re.compile(r"^/api/settings/(?P<app>[a-z][a-z0-9-]{0,30})/(?P<page>[a-z][a-z0-9-]{0,30})/(?P<action>open|save|test)$")


class AppProblem(Exception):
    """The app said no or did not answer (502), or its own password was wrong (401, reason password)."""

    def __init__(self, message, status=502, reason=None):
        super().__init__(message)
        self.status, self.reason = status, reason


class Refused(Exception):
    """An answer that is not a save: status, words and anything the page needs to put it right."""

    def __init__(self, status, message, **extra):
        super().__init__(message)
        self.status, self.message, self.extra = status, message, extra


def load(app, page):
    """The schema file for one page, as written (the adapter may add to it, then settings_schema.check reads it)."""
    return json.loads((SCHEMAS / f"{app}.{page}.json").read_text())


def adapter(app, page):
    name = ADAPTERS.get(app)
    if not name:
        raise LookupError("Starboard has no settings page for that app")
    name, _, attr = name.partition(":")
    mod = importlib.import_module(f".{name}", __package__)
    mod = getattr(mod, attr) if attr else mod
    if page not in mod.PAGES:
        raise LookupError("Starboard has no settings page with that name")
    return mod


def _check_gate(handler, schema, keys, body):
    if settings_schema.gate_for(schema, keys) == "password":
        handler.check_password(body)  # PasswordProblem: 401 or 429, said beside the password box
    asks = settings_schema.confirms(schema, keys)
    if asks and body.get("confirmed") is not True:
        raise Refused(409, asks[0]["message"], confirm=asks)


def act(handler, mod, page, action, body, check=None):
    """open, save or test one page. Raises Refused, settings_schema.Invalid or the adapter's own errors. check is the
    schema checker: settings_schema.check, or a stricter one for a schema from a plug-in (plugin_forms.check)."""
    check = check or settings_schema.check
    with mod.session(handler, body) as ctx:
        current, about = mod.read(ctx, page)
        schema = check(mod.schema(page, current))
        if action == "open":
            return settings_schema.view(schema, current, about)
        values = body.get("values")
        if action == "test":
            if not hasattr(mod, "test"):
                raise Refused(404, "This page has nothing to test")
            checked = settings_schema.clean(schema, values or {}, current)
            return mod.test(ctx, page, {**current, **checked})
        changes = settings_schema.clean(schema, values, current)
        sent = list((values or {}).keys())
        if not changes:
            return {**settings_schema.view(schema, current, about), "done": [], "restart_needed": False}
        _check_gate(handler, schema, sent, body)
        done = mod.write(ctx, page, changes, current) or []
        current, about = mod.read(ctx, page)
        schema = check(mod.schema(page, current))
        return {**settings_schema.view(schema, current, about), "done": done,
                "restart_needed": settings_schema.restart_needed(schema, list(changes))}


def route(handler, method, path):
    m = _ROUTE.match(path)
    if method != "POST" or not m:
        return handler.error(404, "Not found")
    app, page, action = m.group("app"), m.group("page"), m.group("action")
    return answer(handler, app, page, action, lambda: adapter(app, page), act)


def answer(handler, app, page, action, make, run):
    """One request, with every refusal said in words: make() gives the adapter, run(handler, mod, page, action, body)
    the answer. Shared by Starboard's own pages and a plug-in's (plugin_forms)."""
    try:
        mod = make()
        body = handler.body()
        out = run(handler, mod, page, action, body)
    except LookupError as e:
        return handler.error(404, str(e))
    except Refused as e:
        return handler.error(e.status, e.message, **e.extra)
    except settings_schema.Invalid as e:
        return handler.error(400, str(e), errors=e.errors)
    except settings_schema.SchemaError as e:  # a schema Starboard ships is wrong: a bug, said plainly
        logs.event("error", "settings", f"The {app} {page} settings could not be drawn: {e}")
        return handler.error(500, "Starboard could not draw these settings. The log says why")
    except AppProblem as e:
        return handler.error(e.status, str(e), **({"reason": e.reason} if e.reason else {}))
    except ValueError as e:
        return handler.error(400, str(e))
    except Exception as e:
        from .server import PasswordProblem
        if isinstance(e, PasswordProblem):
            return handler.error(e.status, e.message, reason="password")
        raise
    if action == "save" and out.get("done"):
        for line in out["done"]:
            logs.event("info", app, line)
    return handler.json(200, out)


@contextlib.contextmanager
def plain_session(handler, body):
    """For an adapter that needs nothing more than Starboard's own sign-in: the app itself."""
    yield handler.app
