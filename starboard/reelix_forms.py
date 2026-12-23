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

# Requests, Where requests go (DASH-892, MAYBES.md M101): the folder and quality profile each kind of request is added
# with. Reelix keeps them as {profile_id, root_folder_id, tags} under the kind's name in /settings/requests; the page
# shows two choices for each, filled from Reelix's own lists, and "" for none chosen (Reelix then uses its first).
# kind: (group, words, profiles address, folders address, the folder's kind in that list)
DEFAULTS = {
    "movie": ("films", "Films", "/qualityprofiles", "/rootfolders", "movie"),
    "movie_4k": ("films", "4K films", "/qualityprofiles", "/rootfolders", "movie"),
    "series": ("series", "Series", "/qualityprofiles", "/rootfolders", "series"),
    "series_4k": ("series", "4K series", "/qualityprofiles", "/rootfolders", "series"),
    "book_ebook": ("books", "Books", "/qualityprofiles?kind=ebook", "/bookrootfolders", "ebook"),
    "book_audiobook": ("books", "Audiobooks", "/qualityprofiles?kind=audiobook", "/bookrootfolders", "audiobook"),
    "music": ("music", "Music", "/qualityprofiles?kind=music", "/musicrootfolders", "music"),
}
_LISTS = "_where_lists"  # what read() found for the schema's choices; never shown or sent back
_FIRST = {"value": "", "label": "Reelix's first one"}


def _items(answer):
    return answer.get("items") if isinstance(answer, dict) else answer or []


def _where_read(reelix, current):
    """The two choices of each kind as flat keys, and the lists to choose from (asked once for each address)."""
    asked, lists = {}, {}

    def get(path):
        if path not in asked:
            try:
                asked[path] = _items(reelix.call("GET", path)[1])
            except reelix_setup.ReelixError:  # an older Reelix without that kind: its choices are Reelix's first only
                asked[path] = []
        return asked[path]

    for kind, (_, _, profiles, folders, fkind) in DEFAULTS.items():
        lists[f"{kind}_profile"] = [{"value": str(x["id"]), "label": str(x.get("name") or x["id"])[:120]}
                                   for x in get(profiles) if isinstance(x, dict) and isinstance(x.get("id"), int)]
        lists[f"{kind}_folder"] = [{"value": str(x["id"]), "label": str(x.get("path") or x["id"])[:120]}
                                  for x in get(folders) if isinstance(x, dict) and isinstance(x.get("id"), int)
                                  and (x.get("media_kind") or x.get("kind") or fkind) == fkind]
        held = current.get(kind) if isinstance(current.get(kind), dict) else {}
        for key, field in (("profile_id", "profile"), ("root_folder_id", "folder")):
            v = held.get(key)
            current[f"{kind}_{field}"] = str(v) if isinstance(v, int) and not isinstance(v, bool) else ""
    current[_LISTS] = lists


def _where_schema(s, current):
    lists = (current or {}).get(_LISTS) or {}
    groups = {}
    for kind, (group, words, *_) in DEFAULTS.items():
        g = groups.setdefault(group, [])
        four_k = " Reelix uses it when people can ask for 4K." if kind.endswith("_4k") else ""
        for field, label in (("folder", "folder"), ("profile", "quality profile")):
            key = f"{kind}_{field}"
            choices = [_FIRST] + list(lists.get(key) or [])
            have = (current or {}).get(key)
            if have and have not in [c["value"] for c in choices]:
                choices.insert(1, {"value": have, "label": f"One Reelix no longer has (number {have})"[:120]})
            g.append({"key": key, "kind": "choice", "label": f"{words}: {label}", "required": False, "choices": choices,
                      "hint": (f"The folder Reelix puts a request for {words[0].lower() + words[1:]} in." if field == "folder"
                               else f"The quality a request for {words[0].lower() + words[1:]} looks for.") + four_k})
    titles = {"films": "Films", "series": "Series", "books": "Books and audiobooks", "music": "Music"}
    s["groups"] += [{"id": f"where-{g}", "title": f"Where requests go: {titles[g]}",
                     "about": "The folder and quality profile an approved request is added with. With none chosen, Reelix uses its first.",
                     "fields": fields} for g, fields in groups.items()]
    return s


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
    return _where_schema(s, current) if page == "requests" else s


def read(reelix, page):
    _, current = reelix.call("GET", PAGES[page])
    current = dict(current or {})
    if page == "information":  # a choice shows "" for none chosen
        for k in ("language", "region"):
            if current.get(k) is None:
                current[k] = ""
    if page == "requests":
        _where_read(reelix, current)
    return current, {}


def write(reelix, page, values, current):
    s = settings_pages.load("reelix", page)
    kinds = {f["key"]: f["kind"] for g in s["groups"] for f in g["fields"]}
    out = dict(current)
    if page == "information":
        out.update({k: current[k] or None for k in ("language", "region") if k in current})
    if page == "requests":  # the flat choices go back under each kind, keeping its tags
        values = dict(values)
        out.pop(_LISTS, None)
        for kind in DEFAULTS:
            held = dict(current.get(kind) or {}) if isinstance(current.get(kind), dict) else {}
            for key, field in (("profile_id", "profile"), ("root_folder_id", "folder")):
                flat = f"{kind}_{field}"
                v = values.pop(flat, None) if flat in values else out.get(flat)
                held[key] = int(v) if v not in ("", None) else None
                out.pop(flat, None)
            out[kind] = held
    for k, v in values.items():
        out[k] = None if kinds.get(k) in _EMPTY_IS_NULL and v in ("", None) else v
    reelix.call("PUT", PAGES[page], out)
    return [f"{s['title']} saved"]
