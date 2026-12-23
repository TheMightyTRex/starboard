"""App adapters (DASH-857, batch F3 of the version 1 plan): one adapter for each app says which shared ideas the app
supports, and how it reads and changes each one. The shared pages (shared_pages.py and web/js/shared-pages.js) are
built once and filled by every adapter that supports an idea, so People in Jellyfin and People in Emby, Audiobookshelf
or Kavita look and behave the same.

The ideas, each read only when a person asks (nothing polls at rest), and what a row holds:

    people      [{id, name, admin, paused, hidden, seen, expires?}]        pause, resume, admin, not_admin, remove, access, add
    libraries   [{id, name, type, folders, count}]                         scan, refresh, add, edit, remove, empty_trash
    tasks       [{id, name, group, state, when, last, can?}]               run, schedule, pause, resume
    backups     [{id, name, made, what}]                                   make
    keys        [{id, app, made, own}]  (never the key itself)             revoke
    categories  [{id, name, folder}]                                       add, edit, remove  (download apps, DASH-861)
    news_servers [{id, name, host, port, ssl, connections, on}]  (never a password)  add, edit, remove, test
    invitations [{id, name, state, expires, used_by}]  (Wizarr, DASH-864)   add, remove
    notifications [{id, name, on, ready}]  (never a token, DASH-864)       edit, test
    playing     [{id, user, title, device, app, paused, progress, converting}]  stop
    devices     [{id, name, app, version, user, seen}]                     sign_out

A read is the method named after the idea, `people(services)`; a change is `<idea>_<action>(services, ids, how)` and
gives {changed, skipped: [{id, name, why}], done: [{id, name, now?, before?, after?}]} (now: the row's id after the
change, when the app gives it a new one, such as a renamed library; before and after: what changed in words, read back
from the app by the adapter, for a change the row does not show, such as a person's access). An adapter offers an idea when it has the read, and an action when it
has the change: nothing else to declare, so an idea cannot be listed without the code behind it. A row may hold `can`,
the actions that fit that row alone (a task that can be paused but not run, DASH-864); a row without it takes them all.

A change that needs words from the person (a library's name and folders, DASH-860) also has `<idea>_<action>_form(
services, ids)` -> {schema, values}: a settings schema (settings_schema.py) with what the app holds now. The shared page
draws it with the shared settings form; the server checks what comes back against the same schema and passes the
checked values to the change as `how`, a dict. Without a form, `how` is "". A form whose group has "test" may also have
`<idea>_<action>_test(services, ids, how)` -> {ok, message}: it tries the values before they are saved (a news server,
DASH-861). A change may give "said" in its answer when it has more to say than the shared words (a test's result).

The version row is the same for every app, with or without an adapter (shared_pages.version_row); an adapter may add
what the app says of itself with `version(services)` -> {version, update}.

Adapters are imported on the first request that needs one and kept only as classes: no state, no threads.
"""
import importlib

# The idea, its actions, and the words a page uses for it. The order is the order the shared pages are drawn in.
IDEAS = {
    "playing": ("Now playing", ("stop",)),
    "people": ("People", ("pause", "resume", "admin", "not_admin", "remove", "access", "add")),
    "invitations": ("Invitations", ("add", "remove")),
    "libraries": ("Libraries", ("scan", "refresh", "add", "edit", "remove", "empty_trash")),
    "tasks": ("Scheduled tasks", ("run", "schedule", "pause", "resume")),
    "backups": ("Backups", ("make",)),
    "devices": ("Devices", ("sign_out",)),
    "keys": ("API keys", ("revoke",)),
    "categories": ("Categories and their folders", ("add", "edit", "remove")),
    "news_servers": ("News servers", ("add", "edit", "remove", "test")),
    "notifications": ("Notifications", ("edit", "test")),
}

# What every row of an idea holds (the contract suite, tests/app_adapter_contract.py, checks each adapter against it).
ROW_KEYS = {
    "playing": {"id", "user", "title", "device", "app", "paused", "progress", "converting"},
    "people": {"id", "name", "admin", "paused", "hidden", "seen"},
    "libraries": {"id", "name", "type", "folders", "count"},
    "tasks": {"id", "name", "group", "state", "when", "last"},
    "backups": {"id", "name", "made", "what"},
    "devices": {"id", "name", "app", "version", "user", "seen"},
    "keys": {"id", "app", "made", "own"},
    "categories": {"id", "name", "folder"},
    "news_servers": {"id", "name", "host", "port", "ssl", "connections", "on"},
    "invitations": {"id", "name", "state", "expires", "used_by"},
    "notifications": {"id", "name", "on", "ready"},
}

# How careful each change is (the plan's safety rules). "password": Starboard's password again (a delete: removing a
# person, revoking a key). "confirm": a plain confirmation first. Anything else goes at once. The server holds these;
# a page can only show them.
RISK = {
    ("people", "remove"): "password",
    ("keys", "revoke"): "password",
    ("people", "admin"): "confirm",
    ("people", "not_admin"): "confirm",
    ("people", "pause"): "confirm",
    ("devices", "sign_out"): "confirm",
    ("playing", "stop"): "confirm",
    ("libraries", "refresh"): "confirm",
    ("libraries", "add"): "confirm",
    ("libraries", "edit"): "confirm",
    ("libraries", "remove"): "password",
    ("people", "access"): "confirm",
    ("libraries", "empty_trash"): "confirm",
    ("categories", "remove"): "password",
    # A news server holds a password and an address, so adding, changing and removing one needs the password (owner,
    # 19 December 2026: secrets, network and address changes). Test changes nothing.
    ("news_servers", "add"): "password",
    ("news_servers", "edit"): "password",
    ("news_servers", "remove"): "password",
    # DASH-864: an invitation removed cannot be used; a notification holds a token or a webhook address (a secret).
    ("people", "add"): "confirm",
    ("invitations", "remove"): "confirm",
    ("notifications", "edit"): "password",
}

# app id: "module:Class" under starboard.app_adapters. Every other media server Starboard knows (Emby, Plex and media
# servers that are plug-ins) gets the media server adapter with what its capabilities allow. The download apps are in
# downloads.py (DASH-861). Audiobookshelf is in books.py and Kapowarr's Version row in comics.py (DASH-863), Bazarr in
# subtitles.py (DASH-890). Kavita and the rest join in their batches.
ADAPTERS = {"jellyfin": "media:Jellyfin", "plex": "media:Plex", "qbittorrent": "downloads:QBittorrent", "sabnzbd": "downloads:Sabnzbd",
            "nzbget": "downloads:Nzbget", "audiobookshelf": "books:Audiobookshelf", "bazarr": "subtitles:Bazarr",
            "tdarr": "watching:Tdarr", "dispatcharr": "watching:Dispatcharr", "kapowarr": "comics:Kapowarr", "kavita": "kavita:Kavita",
            "wizarr": "invites:Wizarr", "seerr": "invites:Seerr"}


class AppAdapter:
    """The contract. `service_type` names the saved app that holds the address and key; `page` is the app's own
    administration page (for the "in the app" links); every read and change raises services.ServiceError with a
    sentence for people when the app does not answer."""

    id = ""
    name = ""
    service_type = ""
    page = ""

    def ideas(self):
        """{idea: [actions]} for every idea this adapter reads, in the shared order."""
        out = {}
        for idea, (_, actions) in IDEAS.items():
            if callable(getattr(self, idea, None)):
                out[idea] = [a for a in actions if callable(getattr(self, f"{idea}_{a}", None))]
        return out

    def find_service(self, services_list):
        """The saved app that holds its address and key (enabled, with both), or None."""
        return next((s for s in services_list or [] if isinstance(s, dict) and s.get("type") == self.service_type
                     and s.get("enabled", True) and s.get("api_key") and s.get("url")), None)


# Starboard's data folder, set by the shared pages' route before an adapter is asked anything: an app that runs in a
# plug-in (Kavita, DASH-863) is reached through the plug-in's folder (plugin_app_ops.service_for).
DATA_DIR = ""


def load(app_id):
    """The adapter for one app id, or None when the app has none yet."""
    spec = ADAPTERS.get(app_id)
    if not spec:
        from .. import mediaserver
        server = mediaserver.all_adapters().get(app_id)
        if server is None:
            return None
        from .media import MediaServerAdapter
        return MediaServerAdapter(server)
    module, _, cls = spec.partition(":")
    return getattr(importlib.import_module(f"{__name__}.{module}"), cls)()
