"""Settings, Reelix: Information, Files, Requests, Books and Music (DASH-193, 195, 197), drawn from the shared settings
model (DASH-856). Each page is a schema file, starboard/settings_schemas/reelix.<page>.json, drawn by the design
system's settings-form and checked by settings_schema.clean; this module is the adapter that reads and writes them
(settings_pages.py). Each field is one of Reelix's own settings (GET and PUT /settings/...). Only the fields in the
schema are read and changed; everything else Reelix keeps is sent back as it was. Reelix keeps these behind its admin
password, so the schemas are gated "app-admin": each request signs in to Reelix for that request only (Visit)."""
import contextlib

from . import reelix_admin, reelix_setup, services, settings_pages

# Reelix's own address for each page's settings.
PAGES = {"information": "/settings/metadata", "files": "/settings/mediamanagement", "requests": "/settings/requests",
         "books": "/settings/books", "music": "/settings/music"}
# Fields where Reelix takes null for "none chosen": an empty choice or box is sent as null, as before.
_EMPTY_IS_NULL = ("choice", "text", "folder")


@contextlib.contextmanager
def session(handler, body):
    """Signed in to Reelix as its admin for this one request. A wrong password counts towards Starboard's own limit
    on password attempts, as on every Reelix admin change."""
    app = handler.app
    address = handler.client_address_text()
    if not app.limits.attempt(address):
        raise settings_pages.AppProblem("Too many attempts. Wait 15 minutes and try again", 429, "password")
    base = reelix_admin.base_url(app.data_dir, app.config.data["services"])
    try:
        with reelix_admin.Visit(base, str(body.get("password") or ""), str(body.get("user") or reelix_setup.ADMIN)) as reelix:
            app.limits.clear(address)
            yield reelix
    except reelix_admin.WrongPassword as e:
        raise settings_pages.AppProblem(str(e), 401, "password") from None
    except services.ServiceError as e:
        raise settings_pages.AppProblem(f"Reelix did not answer: {e}") from None


def schema(page, current):
    """The page's schema. A language or region Reelix already holds that is not in the list stays a choice."""
    s = settings_pages.load("reelix", page)
    for g in s["groups"]:
        for f in g["fields"]:
            have = (current or {}).get(f["key"])
            if f.get("keep_current") and have and have not in [c["value"] for c in f["choices"]]:
                f["choices"].insert(0, {"value": have, "label": f"{have} (as Reelix has it now)"})
    return s


def read(reelix, page):
    _, current = reelix.call("GET", PAGES[page])
    current = dict(current or {})
    if page == "information":  # a choice shows "" for none chosen
        for k in ("language", "region"):
            if current.get(k) is None:
                current[k] = ""
    return current, {}


def write(reelix, page, values, current):
    s = settings_pages.load("reelix", page)
    kinds = {f["key"]: f["kind"] for g in s["groups"] for f in g["fields"]}
    out = dict(current)
    if page == "information":
        out.update({k: current[k] or None for k in ("language", "region") if k in current})
    for k, v in values.items():
        out[k] = None if kinds.get(k) in _EMPTY_IS_NULL and v in ("", None) else v
    reelix.call("PUT", PAGES[page], out)
    return [f"{s['title']} saved"]
