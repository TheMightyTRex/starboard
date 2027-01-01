"""Settings file: load, save, migrate and keep secrets out of what the browser sees."""

import json
import os
import re
import secrets
import shutil
import threading
import time

from . import picture_cache, shadows

SCHEMA = 5
OLDEST_SCHEMA = 4  # settings written by 0.31.0 or later; the update guard refuses an older Starboard (DASH-596)
OLDEST_VERSION = "0.31.0"
BACKUP_SCHEDULES = ("off", "manual", "monthly", "weekly", "nightly")
KEEP_VERSIONS = (5, 10, 20)

SERVICE_TYPES = {
    "sonarr": {"label": "Sonarr", "api": "/api/v3", "searchable": True, "kind": "Series"},
    "radarr": {"label": "Radarr", "api": "/api/v3", "searchable": True, "kind": "Film"},
    "lidarr": {"label": "Lidarr", "api": "/api/v1", "searchable": True, "kind": "Artist"},
    "readarr": {"label": "Readarr", "api": "/api/v1", "searchable": True, "kind": "Author"},
    "prowlarr": {"label": "Prowlarr", "api": "/api/v1", "searchable": False},
    "bazarr": {"label": "Bazarr", "api": "/api", "searchable": False},
    "jellyfin": {"label": "Jellyfin", "api": "", "searchable": False},
    # Plex and Emby (DASH-566, owner, 26 November 2026): proper types with their own forms and checks. Each was an "Other app"
    # with the icon plex or emby for a short while (fold_media_servers moves those).
    "plex": {"label": "Plex", "api": "", "searchable": False},
    "emby": {"label": "Emby", "api": "", "searchable": False},
    "qbittorrent": {"label": "qBittorrent", "api": "/api/v2", "searchable": False},
    "sabnzbd": {"label": "SABnzbd", "api": "/api", "searchable": False},
    # NZBGet signs in with its control user name and password, kept as "user:password" in the API key field.
    "nzbget": {"label": "NZBGet", "api": "/jsonrpc", "searchable": False},
    "gluetun": {"label": "Gluetun (VPN)", "api": "", "searchable": False},
    "slskd": {"label": "Soulseek (slskd)", "api": "/api/v0", "searchable": False},
    "tdarr": {"label": "Tdarr", "api": "/api/v2", "searchable": False},  # DASH-306: set up and run from Starboard  # DASH-94: download hours pause it
    "seerr": {"label": "Seerr, Jellyseerr or Overseerr", "api": "/api/v1", "searchable": False},
    "audiobookshelf": {"label": "Audiobookshelf", "api": "/api", "searchable": False},
    # Kapowarr (DASH-863): its Comic Vine key and download app are set from Settings, Apps, Kapowarr (kapowarr.py).
    "kapowarr": {"label": "Kapowarr", "api": "/api", "searchable": False},
    "link": {"label": "Other app", "api": "", "searchable": False},
}

SERVER_NAME_MAX = 10

DESIGNS = ["health", "tiles", "shelf", "command", "board"]
# The own style's accent colour (DASH-388, DASH-479): Blue, Mica's accent, is the default (tokens.css); the others are the
# design system's palettes (web/palettes.json), Teal being the colour before Mica.
OWN_COLOURS = ("blue", "teal", "dusk", "lime", "rose", "amber", "graphite")
# The design system replaced four palettes (20 November 2026, its palettes/renamed.json): a saved old name, in the
# settings file, a backup or a page from before, moves to its new one.
RENAMED_COLOURS = {"indigo": "dusk", "plum": "rose", "ember": "amber", "forest": "lime"}

UPCOMING_VIEWS = ("list", "calendar")
UPCOMING_DAYS = (7, 14, 30, 60, 90)

DEFAULTS = {
    "schema": SCHEMA,
    "site_name": "Starboard",
    # Plug-in catalogues added from a link (12 November 2026): [{"url", "name"}]. Starboard's own is always read too.
    "plugin_catalogues": [],
    # Built-in catalogue choices switched on (DASH-563, 23 November 2026): ids such as "stallboard". None is on by default.
    "plugin_catalogues_on": [],
    # Custom cards for any service's JSON (DASH-555): {"allow_outside": False, "cards": [...]}, kept by starboard/json_cards.py.
    "json_cards": {"allow_outside": False, "cards": []},
    # History (12 November 2026): days of Reelix history to show (0 = all), and when Delete history was last used.
    "history_keep_days": 0,
    "history_cleared_at": "",
    # The server's own name, up to 10 characters, at the start of the level 1 menu. Empty shows nothing.
    "server_name": "",
    "design": "health",
    "own_colours": "blue",
    # Remove drop shadows (DASH-536): None until answered, then True or False. Unanswered follows the install (starboard/shadows.py).
    "shadows_off": None,
    # True for one visit after an update that kept an existing install's shadows, to say so once (DASH-536).
    "shadows_note": False,
    "secure_cookies": False,
    "session_days": 7,
    "update_check": True,
    "network_access": None,
    # AI assistants over MCP (DASH-464): /api/v1/mcp answers only once the owner turns it on in Settings, Security,
    # API keys, and then only with a Starboard API key, for what the key's scopes cover.
    "mcp_enabled": False,
    "show_home_address": True,
    "show_outside_address": True,  # None: take STARBOARD_NETWORK on first run (on unless it is 0)
    "fetch_icons": True,  # app icons from the dashboard-icons collection on the internet
    "show_posters": True,  # posters on Coming up, which browsers load from the image sites the apps use
    "settings_advanced": False,  # Settings pages show only the basic settings until this is on (DASH-225)
    "reelix_auto_update": False,  # Starboard installs new Reelix images by itself, with a way back (DASH-263)
    "starboard_auto_update": False,  # Starboard installs its own new releases in quiet hours, with a way back (DASH-417)
    # DASH-422: the other parts that may update by themselves, each turned off until chosen (auto_updates.py), and
    # when: "download" (the download hours when set, otherwise 01:00 to 06:00) or "quiet" (always 01:00 to 06:00).
    "apps_auto_update": False,
    "plugins_auto_update": False,
    "plugin_repo_updates": True,  # DASH-939: look in the GitHub repository a plug-in's manifest names (plugin_repo_updates.py)
    "jellyfin_plugins_auto_update": False,
    "auto_update_hours": "download",
    # Series groups (DASH-824, 826): a folder with `min` or more series is one card on the Series pages. `names`: a shown name
    # for a folder; `also`: series names added to a folder's group (Reelix adds new series elsewhere than the folder).
    "series_groups": {"on": True, "min": 8, "names": {}, "also": {}},
    "infinite_scroll": True,  # long lists load more as you near the end; False keeps the Show more button (DASH-277)
    # The dashboard (DASH-239): the layout, and its cards when changed from the layout's own (None = the layout's).
    "dashboard": {"layout": "glance", "cards": None},
    "upcoming_view": "list",
    "upcoming_days": 14,
    # Download hours: qBittorrent, NZBGet and SABnzbd only download from start to end (whole hours, local time).
    "download_hours": {"enabled": False, "start": 1, "end": 6},
    # Watching in the background (watch.py): off until turned on, because it runs with no page open.
    "watch": {"enabled": False, "every": 5, "weekly": False, "releases": True,
              "channel": {"kind": "", "url": "", "token": ""},
              "alerts": {"apps_down": True, "disk_problem": True, "disk_full": 90, "download_stuck": True,
                         "backup_failed": True, "cert_days": 14},
              # Host alerts (host_alerts.py, DASH-556): each off until switched on with a limit and a time.
              "host": {"cpu_temp": {"on": False, "limit": 85, "minutes": 10}, "load": {"on": False, "limit": 90, "minutes": 10},
                       "memory": {"on": False, "limit": 90, "minutes": 10}, "disk_space": {"on": False, "limit": 95, "minutes": 60},
                       "disk_rate": {"on": False, "limit": 200, "minutes": 10}, "address": {"on": False},
                       "container": {"on": False}}},
    # Hourly jobs (jobs.py): each off until turned on in Settings, Apps, Jellyfin or Settings, Apps, Audiobookshelf.
    "extras": {"livetv": False, "livetv_address": "", "livetv_jellyfin_folder": "", "import_keep": False, "defaults": False,
               "listening_keep": False, "jellyfin_user": "",
               # The set-up's Audio description tick (DASH-399): a wish to install the plug-in, unticked until chosen.
               "audio_description": False,
               # The set-up's Single sign-on tick (DASH-589): a wish to install the plug-in, unticked until chosen.
               "single_sign_on": False},
    # How much Starboard does in the background and how often (Settings, General, Performance).
    "performance": {"preset": "balanced", "history": True, "history_every": 300, "schedule_every": 60,
                    "downloads_refresh": 15, "monitor_refresh": 2, "card_numbers": True,
                    "storage_refresh": 0, "usage_every": "ask", "space_log": True,
                    "cache_pictures": True, "picture_cache_mb": 250},  # DASH-1028
    # Starboard's own logs (System, Logs): days to keep and the most they may take together (DASH-451), and detailed
    # logging for reporting a problem. A Starboard from before 0.20 keeps the 60 days it had.
    "logs": {"keep_days": 30, "max_mb": 50, "detail": "off", "detail_until": 0, "show_lines": 200, "alerts_only": False},
    # Scheduled backups (DASH-17, owner, 9 November 2026): off, manual (by hand only, with a reminder when the newest
    # is a month old), monthly (the 1st at 03:00, keeping 6; owner, 16 November 2026), weekly (Sunday 03:00, keeping 4) or
    # nightly (03:00, keeping 7). Settings, General, Backup/Logs.
    "backup_schedule": "off",
    # Settings copies Starboard saves by itself (DASH-109): those of the newest this many versions stay, older go.
    "backup_keep_versions": 5,
    "setup_guide_done": False,
    "ux_notes": True,  # Send feedback (Snaglist) on every page: on by default since 0.15.2 (owner); Settings, General
    "last_version": "",  # the version the upgrade wizard last finished, so it opens once per upgrade
    "auth": {"password_hash": "", "session_version": 1},
    "services": [],
    "groups": ["Watch, listen and request", "Find and organise", "Search and download", "Dashboards and tools"],
}

SERVICE_FIELDS = {
    "id", "name", "type", "url", "link", "outside_link", "icon", "api_key", "background", "follows", "group", "description", "enabled",
    "quality_profile_id", "metadata_profile_id", "root_folder", "search_on_add", "container",
}

# The category each well-known app goes in by default: the index of one of the four default groups.
CATEGORY_OF = {}
for _index, _names in enumerate([
    "jellyfin plex emby audiobookshelf seerr jellyseerr overseerr ombi wizarr jellystat tautulli navidrome kavita komga calibre-web immich",
    "sonarr radarr lidarr readarr storyarr dewarr bazarr kapowarr mylar whisparr tdarr",
    "prowlarr jackett qbittorrent transmission deluge sabnzbd nzbget profilarr flaresolverr slskd unpackerr autobrr",
]):
    for _name in _names.split():
        CATEGORY_OF[_name] = _index


def guess_group(service, groups):
    """The group to use when none is chosen: the app's usual category, found by name or else by its place in the list."""
    if not groups:
        return ""
    slug = re.sub(r"[^a-z0-9]+", "-", str(service.get("name", "")).lower()).strip("-")
    index = CATEGORY_OF.get(slug, CATEGORY_OF.get(service.get("type", ""), 3))
    wanted = DEFAULTS["groups"][index]
    if wanted in groups:
        return wanted
    return groups[index] if index < len(groups) else groups[-1]  # renamed categories keep their place


MEDIA_SERVER_TYPES = ("plex", "emby")


def fold_media_servers(services):
    """Plex and Emby are service types of their own. An "Other app" saved with the icon plex or emby by the first
    media server pull request (26 November 2026) becomes that type, keeping its name, address and key. Changes the
    list given and answers whether it changed anything; a list with none of them is left alone, so no write follows."""
    changed = False
    for s in services or []:
        if isinstance(s, dict) and s.get("type") == "link" and str(s.get("icon") or "").strip().lower() in MEDIA_SERVER_TYPES:
            s["type"] = str(s["icon"]).strip().lower()
            s.setdefault("api_key", "")
            changed = True
    return changed


_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")


class ConfigError(ValueError):
    pass


# Saved settings copies (DASH-109) ---------------------------------------------------------------------------------
# data/backups/config-<date>-<reason>.json, made by Starboard itself before an update changes the settings and before
# a restore. versions.json says which Starboard version made each. Those of the newest backup_keep_versions versions
# stay; older ones are removed, because they are Starboard's own rolling copies (owner's rule: what Starboard made
# itself as rotation may go beyond the kept number). Copies from before versions were recorded count as one version,
# the oldest.

def _running_version():
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION"), encoding="utf-8") as f:
            return f.read().strip()[:20]
    except OSError:
        return ""


def saved_versions(folder):
    try:
        with open(os.path.join(folder, "versions.json"), encoding="utf-8") as f:
            got = json.load(f)
        return {str(k): str(v)[:20] for k, v in got.items()} if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_versions(folder, versions):
    tmp = os.path.join(folder, "versions.json.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(versions, f)
    os.replace(tmp, os.path.join(folder, "versions.json"))


def prune_saved(folder, keep_versions, keep_name=None):
    """Removes the saved copies older than the newest keep_versions versions. Returns the names removed."""
    if not os.path.isdir(folder):
        return []
    keep_versions = keep_versions if keep_versions in KEEP_VERSIONS else 5
    names = sorted((n for n in os.listdir(folder) if re.match(r"^config-\d{4}-\d{2}-\d{2}-\d{6}-[a-z-]+\.json$", n)), reverse=True)
    versions = saved_versions(folder)
    seen, gone = [], []
    for name in names:  # newest first: the date is in the name
        v = versions.get(name) or "?"
        if v not in seen:
            seen.append(v)
        if len(seen) > keep_versions and name != keep_name:
            try:
                os.remove(os.path.join(folder, name))
                gone.append(name)
            except OSError:
                pass
    if gone or set(versions) - set(names):
        _write_versions(folder, {k: v for k, v in versions.items() if k in names and k not in gone})
    return gone


RUNNING_DATA_DIR = None  # the running server's data folder (App sets it once at start); mediaserver.active_id reads it (#296)


class Config:
    """Thread-safe settings stored as JSON in the data folder (never in the repository)."""

    version = ""  # the running Starboard's version, set by the app: saved copies record it (DASH-109)

    def __init__(self, data_dir):
        self.data_dir = data_dir
        self.path = os.path.join(data_dir, "config.json")
        self.lock = threading.RLock()
        os.makedirs(data_dir, mode=0o700, exist_ok=True)
        self.data = self._load()
        picture_cache.configure(self.data.get("performance"))

    def _load(self):
        if not os.path.exists(self.path):
            data = json.loads(json.dumps(DEFAULTS))
            # DASH-238: a new Starboard shows only the set-up wizard until the first set-up has finished. A settings
            # file from before has no such mark, so an existing server is never shut in the wizard.
            data["first_setup_pending"] = True
            data["dashboard_load_graphs"] = True  # a new install starts with the graphs card (DASH-679)
            data["network_access"] = os.environ.get("STARBOARD_NETWORK", "1") != "0"
            name = os.environ.get("STARBOARD_NAME", "").strip()[:60]
            if name:
                data["site_name"] = name
            self._write(data)
            return data
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("schema", 0) < SCHEMA:
            self.backup("before-migration")
            data = migrate(data)
            self._write(data)
        for key, value in DEFAULTS.items():
            data.setdefault(key, json.loads(json.dumps(value)))
        for key, value in DEFAULTS["performance"].items():  # settings added in later versions
            data["performance"].setdefault(key, value)
        for key, value in DEFAULTS["logs"].items():
            data["logs"].setdefault(key, value)
        for key, value in DEFAULTS["watch"]["host"].items():  # host alerts, added in 0.31.0
            data["watch"].setdefault("host", {}).setdefault(key, json.loads(json.dumps(value)))
        if fold_media_servers(data.get("services")):  # DASH-566: Plex and Emby have their own types now
            self._write(data)
        if data.get("design") not in DESIGNS:  # a design that has since been removed
            data["design"] = DEFAULTS["design"]
            self._write(data)
        if data.get("own_colours", "blue") not in OWN_COLOURS:  # a palette the design system no longer has
            data["own_colours"] = "blue"
            self._write(data)
        if data["network_access"] is None:
            data["network_access"] = os.environ.get("STARBOARD_NETWORK", "1") != "0"
            self._write(data)
        if not data.get("dashboard_load_graphs"):  # DASH-679, once: a saved text System load becomes the graphs card
            move_load_to_graphs(data)
            self._write(data)
        return data

    def _write(self, data):
        tmp = self.path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self.path)
        picture_cache.configure(data.get("performance"))

    def save(self):
        with self.lock:
            self._write(self.data)

    def backup(self, reason):
        folder = os.path.join(self.data_dir, "backups")
        os.makedirs(folder, mode=0o700, exist_ok=True)
        if os.path.exists(self.path):
            name = f"config-{time.strftime('%Y-%m-%d-%H%M%S')}-{reason}.json"
            shutil.copy2(self.path, os.path.join(folder, name))
            os.chmod(os.path.join(folder, name), 0o600)
            versions = saved_versions(folder)
            versions[name] = self.version or _running_version()
            _write_versions(folder, versions)
            prune_saved(folder, getattr(self, "data", {}).get("backup_keep_versions", 5), keep_name=name)

    # Services -----------------------------------------------------------

    def service(self, service_id):
        for s in self.data["services"]:
            if s["id"] == service_id:
                return s
        return None

    def upsert_service(self, incoming):
        with self.lock:
            clean = validate_service(incoming)
            if not clean["group"]:
                clean["group"] = guess_group(clean, self.data["groups"])
            current = self.service(clean["id"]) if incoming.get("id") else None
            if current:
                if not clean.get("api_key"):
                    # A saved key goes only to the server it was saved for: a new address needs the key again,
                    # so a stolen session cannot point an app elsewhere and collect its key.
                    if current.get("api_key") and not same_server(current.get("url", ""), clean.get("url", "")):
                        raise ConfigError("The address points to a different server, so enter the API key again")
                    clean["api_key"] = current.get("api_key", "")
                current.clear()
                current.update(clean)
            else:
                clean["id"] = self._new_id(clean["name"])
                self.data["services"].append(clean)
            self.save()
            return clean["id"]

    def remove_service(self, service_id):
        with self.lock:
            before = len(self.data["services"])
            self.data["services"] = [s for s in self.data["services"] if s["id"] != service_id]
            self.save()
            return len(self.data["services"]) < before

    def reorder_services(self, ids):
        with self.lock:
            by_id = {s["id"]: s for s in self.data["services"]}
            ordered = [by_id.pop(i) for i in ids if i in by_id]
            self.data["services"] = ordered + list(by_id.values())
            self.save()

    def _new_id(self, name):
        base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "app"
        taken = {s["id"] for s in self.data["services"]}
        candidate, n = base, 2
        while candidate in taken:
            candidate, n = f"{base}-{n}", n + 1
        return candidate

    # What the browser may see -------------------------------------------

    def plugin_apps(self):
        from . import plugins_admin
        return plugins_admin.plugin_apps(self.data_dir, self.data["services"])

    def public(self):
        d = self.data
        return {
            "site_name": d["site_name"],
            "server_name": d["server_name"],
            "server_name_max": SERVER_NAME_MAX,
            "design": d["design"],
            "own_colours": d.get("own_colours", "blue"),
            "shadows_off": shadows.effective_off(d, self.data_dir),
            "shadows_answered": isinstance(d.get("shadows_off"), bool),
            "shadows_default_off": shadows.default_off(shadows.installed_edition(self.data_dir)),
            "shadows_note": bool(d.get("shadows_note")),
            "groups": d["groups"],
            "secure_cookies": d["secure_cookies"],
            "session_days": d["session_days"],
            "update_check": d["update_check"],
            "network_access": d["network_access"],
            "mcp_enabled": d.get("mcp_enabled", False),
            "show_home_address": d["show_home_address"],
            "show_outside_address": d["show_outside_address"],
            "fetch_icons": d["fetch_icons"],
            "show_posters": d["show_posters"],
            "settings_advanced": d.get("settings_advanced", False),
            "reelix_auto_update": d.get("reelix_auto_update", False),
            "starboard_auto_update": d.get("starboard_auto_update", False),
            "apps_auto_update": d.get("apps_auto_update", False),
            "plugins_auto_update": d.get("plugins_auto_update", False),
            "plugin_repo_updates": d.get("plugin_repo_updates", True),
            "jellyfin_plugins_auto_update": d.get("jellyfin_plugins_auto_update", False),
            "auto_update_hours": d.get("auto_update_hours", "download"),
            "infinite_scroll": d.get("infinite_scroll", True),
            "series_groups": d.get("series_groups") or DEFAULTS["series_groups"],
            "dashboard": d.get("dashboard") or {"layout": "glance", "cards": None},
            "upcoming_view": d["upcoming_view"],
            "upcoming_days": d["upcoming_days"],
            "upcoming_days_choices": UPCOMING_DAYS,
            "download_hours": d["download_hours"],
            "watch": public_watch(d["watch"]),
            "extras": d["extras"],
            "performance": dict(d["performance"], preset=matching_preset(d)),
            "logs": d["logs"],
            "setup_guide_done": d["setup_guide_done"],
            "ux_notes": d["ux_notes"],
            "backup_schedule": d.get("backup_schedule", "off"),
            "backup_keep_versions": d.get("backup_keep_versions", 5),
            "last_version": d["last_version"],  # what the settings really match
            "presets": {k: v["title"] for k, v in PRESETS.items()},
            "preset_about": PRESET_ABOUT,
            # The preset both set-ups recommend, and list first: Small server under 1 GB of memory, else Balanced.
            "preset_recommended": recommended_preset(),
            # Whether the installer gave Starboard Jellyfin's Live TV folder (STARBOARD_IPTV_DIR), for the set-up.
            "livetv_ready": bool(os.environ.get("STARBOARD_IPTV_DIR")) and os.path.isdir(os.environ.get("STARBOARD_IPTV_DIR", "")),
            "services": [public_service(s) for s in d["services"]],
            # DASH-771: the home-network pages of enabled plug-ins, listed on Apps; never saved in this file
            "plugin_apps": self.plugin_apps(),
            "types": {k: {"label": v["label"], "searchable": v["searchable"]} for k, v in SERVICE_TYPES.items()},
            "category_of": CATEGORY_OF,
            "default_groups": DEFAULTS["groups"],
        }

    def update_general(self, incoming):
        with self.lock:
            d = self.data
            if "site_name" in incoming:
                name = str(incoming["site_name"]).strip()[:60]
                if not name:
                    raise ConfigError("Enter a name for the dashboard")
                d["site_name"] = name
            if "server_name" in incoming:
                name = re.sub(r"\s+", " ", str(incoming["server_name"])).strip()
                if len(name) > SERVER_NAME_MAX:
                    raise ConfigError(f"Use {SERVER_NAME_MAX} characters or fewer for the server name")
                d["server_name"] = name
            if "design" in incoming:
                if incoming["design"] not in DESIGNS:
                    raise ConfigError("Choose one of the designs")
                d["design"] = incoming["design"]
            if "own_colours" in incoming:
                incoming = dict(incoming, own_colours=RENAMED_COLOURS.get(incoming["own_colours"], incoming["own_colours"]))
                if incoming["own_colours"] not in OWN_COLOURS:
                    raise ConfigError("Choose one of the colours")
                d["own_colours"] = incoming["own_colours"]
            if "shadows_off" in incoming:
                if incoming["shadows_off"] is not None and not isinstance(incoming["shadows_off"], bool):  # None: follow the install again
                    raise ConfigError("Choose whether to remove drop shadows")
                d["shadows_off"] = incoming["shadows_off"]
                d["shadows_note"] = False  # answered, so the note about the kept shadows is done
            if "shadows_note" in incoming:
                d["shadows_note"] = bool(incoming["shadows_note"])
            if "groups" in incoming:
                groups = [str(g).strip()[:40] for g in incoming["groups"] if str(g).strip()]
                d["groups"] = groups[:20] or DEFAULTS["groups"]
            move = incoming.get("move_apps")
            if isinstance(move, dict) and move.get("from"):  # renaming or removing a category moves its apps in the same save
                old, new = str(move["from"]), str(move.get("to") or "").strip()[:40]
                if new not in d["groups"]:
                    raise ConfigError("Choose a category in the list for its apps")
                for s in d["services"]:
                    if s.get("group") == old:
                        s["group"] = new
            if "dashboard" in incoming:
                d["dashboard"] = clean_dashboard(incoming["dashboard"])
            if incoming.get("setup_guide_done"):  # the first set-up has finished, in either set-up (DASH-238)
                d.pop("first_setup_pending", None)
            for key in ("secure_cookies", "update_check", "network_access", "mcp_enabled", "show_home_address", "show_outside_address",
                        "fetch_icons", "show_posters", "setup_guide_done", "ux_notes", "settings_advanced", "reelix_auto_update", "starboard_auto_update",
                        "apps_auto_update", "plugins_auto_update", "plugin_repo_updates", "jellyfin_plugins_auto_update", "infinite_scroll"):
                if key in incoming:
                    d[key] = bool(incoming[key])
            if "auto_update_hours" in incoming:  # DASH-422
                if incoming["auto_update_hours"] not in ("download", "quiet"):
                    raise ConfigError("Choose the download hours or the quiet hours")
                d["auto_update_hours"] = incoming["auto_update_hours"]
            if "upcoming_view" in incoming:
                if incoming["upcoming_view"] not in UPCOMING_VIEWS:
                    raise ConfigError("Choose List or Calendar")
                d["upcoming_view"] = incoming["upcoming_view"]
            if "upcoming_days" in incoming:
                days = int(incoming["upcoming_days"])
                if days not in UPCOMING_DAYS:
                    raise ConfigError("Choose 7, 14, 30, 60 or 90 days")
                d["upcoming_days"] = days
            if "last_version" in incoming:
                v = str(incoming["last_version"])[:20]
                if v and not re.match(r"^\d+\.\d+\.\d+$", v):
                    raise ConfigError("Not a version number")
                d["last_version"] = v
            if "preset" in incoming:
                apply_preset(d, incoming["preset"])
            if "performance" in incoming:
                d["performance"] = clean_performance(incoming["performance"], d["performance"])
            if "extras" in incoming:
                d["extras"] = clean_extras(incoming["extras"], d["extras"])
            if "watch" in incoming:
                d["watch"] = clean_watch(incoming["watch"], d["watch"])
            if "download_hours" in incoming:
                d["download_hours"] = clean_hours(incoming["download_hours"], d["download_hours"])
            if "preset" not in incoming:
                d["performance"]["preset"] = matching_preset(d)  # a change by hand is Custom, unless it matches one
            if "logs" in incoming:
                d["logs"] = clean_logs(incoming["logs"], d["logs"])
            if "series_groups" in incoming:
                d["series_groups"] = clean_series_groups(incoming["series_groups"], d.get("series_groups") or DEFAULTS["series_groups"])
            if "backup_schedule" in incoming:
                if incoming["backup_schedule"] not in BACKUP_SCHEDULES:
                    raise ConfigError("Choose Off, Manual, Weekly or Nightly")
                d["backup_schedule"] = incoming["backup_schedule"]
            if "backup_keep_versions" in incoming:
                try:
                    keep = int(incoming["backup_keep_versions"])
                except (TypeError, ValueError):
                    keep = 0
                if keep not in KEEP_VERSIONS:
                    raise ConfigError("Choose 5, 10 or 20 versions")
                d["backup_keep_versions"] = keep
            if "session_days" in incoming:
                days = int(incoming["session_days"])
                if not 1 <= days <= 90:
                    raise ConfigError("Keep people signed in for 1 to 90 days")
                d["session_days"] = days
            self.save()
            if "backup_keep_versions" in incoming:
                prune_saved(os.path.join(self.data_dir, "backups"), d["backup_keep_versions"])


# The right each key of PUT /api/config/general needs (DASH-278, from the capabilities list): "manage" for everyday
# changes, "admin" for what changes what Starboard does or contacts, "never" for what no API key may change (only a
# signed-in person). A key that is not here is refused, so a new setting must be given its right before it works.
GENERAL_RIGHTS = {
    # Everyday: names, designs, categories, pages, download hours, performance
    "site_name": "manage", "server_name": "manage", "design": "manage", "own_colours": "manage", "shadows_off": "manage", "shadows_note": "manage", "groups": "manage", "move_apps": "manage",
    "dashboard": "manage", "upcoming_view": "manage", "upcoming_days": "manage", "show_home_address": "manage",
    "show_outside_address": "manage", "fetch_icons": "manage", "show_posters": "manage", "settings_advanced": "manage",
    "infinite_scroll": "manage", "series_groups": "manage", "download_hours": "manage", "preset": "manage", "performance": "manage",
    "setup_guide_done": "manage",
    # What Starboard does by itself or reaches out to
    "update_check": "admin", "ux_notes": "admin", "reelix_auto_update": "admin", "starboard_auto_update": "admin", "apps_auto_update": "admin",
    "plugins_auto_update": "admin", "plugin_repo_updates": "admin", "jellyfin_plugins_auto_update": "admin", "auto_update_hours": "admin", "extras": "admin", "watch": "admin",
    "logs": "admin", "backup_schedule": "admin", "backup_keep_versions": "admin",
    # Security: never by key
    "network_access": "never", "mcp_enabled": "never", "secure_cookies": "never", "session_days": "never", "last_version": "never",
}
RIGHT_ORDER = {"read": 0, "manage": 1, "admin": 2, "never": 3}


def general_right(incoming):
    """The highest right a change to the general settings needs. Raises ConfigError for a key with no right."""
    if not isinstance(incoming, dict):
        raise ConfigError("Send the settings as an object")
    unknown = sorted(k for k in incoming if k not in GENERAL_RIGHTS)
    if unknown:
        raise ConfigError(f"Not a setting Starboard knows: {', '.join(unknown)[:200]}")
    need = "read"
    for key, value in incoming.items():
        right = GENERAL_RIGHTS[key]
        if key == "watch" and isinstance(value, dict) and "channel" in value:
            right = "never"  # the alert channel can send your server's news anywhere: never by key
        if RIGHT_ORDER[right] > RIGHT_ORDER[need]:
            need = right
    return need


def allowed(right_held, right_needed):
    """True when a key's right covers what a change needs; "never" is covered by nothing a key can hold."""
    return right_needed != "never" and RIGHT_ORDER.get(right_held, -1) >= RIGHT_ORDER[right_needed]


PERF_CHOICES = {"history_every": (60, 300, 900), "schedule_every": (60, 300), "downloads_refresh": (0, 10, 15, 30, 60),
                "monitor_refresh": (2, 5, 10), "storage_refresh": (0, 60, 300),
                "picture_cache_mb": picture_cache.SIZES_MB}
USAGE_CHOICES = ("off", "ask", "open", "nightly", "weekly")

# Presets set every optional piece of background work at once. Features you choose for what they do (Live TV,
# download hours, the import itself) are left as they are; only how often and how much changes.
# What each preset does, in words: shown by the browser and terminal set-ups and Settings, General, Performance.
PRESET_ABOUT = {
    "small": "For a small or busy server: no history, no watching, no card numbers, no posters, no hourly "
             "Jellyfin or Audiobookshelf jobs, slower pages. Live TV and download hours stay as you set them.",
    "balanced": "The default: history every 5 minutes, card numbers, posters, normal page updates. Watching "
                "and the hourly Jellyfin and Audiobookshelf jobs stay as you set them.",
    "everything": "Everything on and as fresh as it goes. History every minute, watching every 5 minutes with a weekly "
                  "summary, the hourly Jellyfin and Audiobookshelf jobs, faster Downloads.",
}
PRESETS = {
    "small": {"title": "Small server", "performance": {"history": False, "history_every": 900, "schedule_every": 300,
              "downloads_refresh": 30, "monitor_refresh": 5, "card_numbers": False,
              "storage_refresh": 0, "usage_every": "ask"},
              "watch": {"enabled": False}, "extras": {"import_keep": False, "defaults": False, "listening_keep": False},
              "show_posters": False},
    "balanced": {"title": "Balanced", "performance": {"history": True, "history_every": 300, "schedule_every": 60,
                 "downloads_refresh": 15, "monitor_refresh": 2, "card_numbers": True,
                 "storage_refresh": 0, "usage_every": "ask"},
                 "watch": {}, "extras": {}, "show_posters": True},
    "everything": {"title": "Everything", "performance": {"history": True, "history_every": 60, "schedule_every": 60,
                   "downloads_refresh": 10, "monitor_refresh": 2, "card_numbers": True,
                   "storage_refresh": 60, "usage_every": "weekly"},
                   "watch": {"enabled": True, "every": 5, "weekly": True},
                   "extras": {"import_keep": True, "defaults": True, "listening_keep": True}, "show_posters": True},
}


def apply_preset(d, name):
    if name == "custom":
        d["performance"]["preset"] = "custom"
        return
    if name not in PRESETS:
        raise ConfigError("Choose Small server, Balanced, Everything or Custom")
    p = PRESETS[name]
    d["performance"].update(p["performance"])
    d["watch"].update(p["watch"])
    d["extras"].update(p["extras"])
    d["show_posters"] = p["show_posters"]
    d["performance"]["preset"] = name


def matching_preset(d):
    for name, p in PRESETS.items():
        if all(d["performance"].get(k) == v for k, v in p["performance"].items()) and \
                all(d["watch"].get(k) == v for k, v in p["watch"].items()) and \
                all(d["extras"].get(k) == v for k, v in p["extras"].items()) and d.get("show_posters") == p["show_posters"]:
            return name
    return "custom"


def clean_performance(incoming, current):
    if not isinstance(incoming, dict):
        raise ConfigError("Send the performance settings as an object")
    out = dict(current)
    for key in ("history", "card_numbers", "space_log", "cache_pictures"):
        if key in incoming:
            out[key] = bool(incoming[key])
    if "usage_every" in incoming:
        if incoming["usage_every"] not in USAGE_CHOICES:
            raise ConfigError("Choose when to work out what uses the space from the list")
        out["usage_every"] = incoming["usage_every"]
    for key, choices in PERF_CHOICES.items():
        if key in incoming:
            value = int(incoming[key])
            if value not in choices:
                raise ConfigError("Choose a value from the list")
            out[key] = value
    return out


def clean_series_groups(incoming, current):
    """Settings, Library, Series groups (DASH-826): on or off, the series a folder needs, a shown name for a folder, and
    series names added to a folder's group. Each text is kept short; a folder or name that is empty is dropped."""
    if not isinstance(incoming, dict):
        raise ConfigError("Send the series group settings as an object")
    out = {"on": bool(current.get("on", True)), "min": int(current.get("min") or 8), "names": dict(current.get("names") or {}),
           "also": {k: list(v) for k, v in (current.get("also") or {}).items()}}
    if "on" in incoming:
        out["on"] = bool(incoming["on"])
    if "min" in incoming:
        try:
            least = int(incoming["min"])
        except (TypeError, ValueError):
            least = 0
        if not 2 <= least <= 100:
            raise ConfigError("Choose from 2 to 100 series")
        out["min"] = least
    for key, size in (("names", 60), ("also", 60)):
        if key in incoming:
            if not isinstance(incoming[key], dict) or len(incoming[key]) > 50:
                raise ConfigError("Send at most 50 folders")
            if key == "names":
                out[key] = {str(k).strip()[:120]: str(v).strip()[:size] for k, v in incoming[key].items() if str(k).strip() and str(v).strip()}
            else:
                out[key] = {}
                for k, v in incoming[key].items():
                    if not isinstance(v, list) or len(v) > 200:
                        raise ConfigError("Send at most 200 series names for a group")
                    names = [str(n).strip()[:200] for n in v if str(n).strip()]
                    if str(k).strip() and names:
                        out[key][str(k).strip()[:120]] = names
    return out


def clean_logs(incoming, current):
    from .logs import DETAIL_CHOICES, KEEP_CHOICES, SHOW_CHOICES, SIZE_CHOICES
    if not isinstance(incoming, dict):
        raise ConfigError("Send the log settings as an object")
    out = dict(current)
    if "keep_days" in incoming:
        try:
            days = int(incoming["keep_days"])
        except (TypeError, ValueError):
            days = None
        if days not in KEEP_CHOICES:
            raise ConfigError("Choose how long to keep logs from the list")
        out["keep_days"] = days
    if "max_mb" in incoming:
        try:
            most = int(incoming["max_mb"])
        except (TypeError, ValueError):
            most = None
        if most not in SIZE_CHOICES:
            raise ConfigError("Choose the most the logs can take from the list")
        out["max_mb"] = most
    if "show_lines" in incoming:  # DASH-534: how many lines System, Logs, Copy and Download give
        try:
            lines = int(incoming["show_lines"])
        except (TypeError, ValueError):
            lines = None
        if lines not in SHOW_CHOICES:
            raise ConfigError("Choose how many lines to show from the list")
        out["show_lines"] = lines
    if "alerts_only" in incoming:
        if not isinstance(incoming["alerts_only"], bool):
            raise ConfigError("Alerts only is on or off")
        out["alerts_only"] = incoming["alerts_only"]
    if "detail" in incoming:
        if incoming["detail"] not in DETAIL_CHOICES:
            raise ConfigError("Choose Off, For 24 hours or Until I turn it off")
        out["detail"] = incoming["detail"]
        out["detail_until"] = int(time.time()) + 86400 if out["detail"] == "day" else 0
    return out


def same_server(a, b):
    """True when two addresses reach the same server: the same scheme, host and port."""
    import urllib.parse
    pa, pb = urllib.parse.urlsplit(a or ""), urllib.parse.urlsplit(b or "")
    return (pa.scheme, pa.hostname, pa.port) == (pb.scheme, pb.hostname, pb.port)


DASHBOARD_LAYOUTS = ("glance", "watch", "downloads", "compact")
DASHBOARD_CARDS = ("setup", "playing", "downloads", "coming", "recent", "disk", "load", "loadgraphs", "loadnetwork", "loaddisk", "vpn", "speed", "health",
                   "requests", "alerts", "links")
DASHBOARD_SIZES = ("small", "medium", "half", "wide", "full")


def move_load_to_graphs(data):
    """DASH-679 (owner, 30 November 2026): a saved dashboard that holds the text System load card (id "load") gets the
    graphs card (id "loadgraphs") in its place and at its size; the text card stays available in Add a card. Done once, so
    a person who later adds Load as text keeps it. A layout that already holds both is left as it is."""
    cards = (data.get("dashboard") or {}).get("cards")
    if isinstance(cards, list):
        ids = [c.get("id") for c in cards if isinstance(c, dict)]
        if "load" in ids and "loadgraphs" not in ids:
            for c in cards:
                if isinstance(c, dict) and c.get("id") == "load":
                    c["id"] = "loadgraphs"
    data["dashboard_load_graphs"] = True
    return data


def clean_dashboard(incoming):
    """The dashboard's layout and cards (DASH-239): known cards and sizes only, each card once, at most 20."""
    if not isinstance(incoming, dict) or incoming.get("layout") not in DASHBOARD_LAYOUTS:
        raise ConfigError("Choose one of the four dashboard layouts")
    cards = incoming.get("cards")
    if cards is None:
        return {"layout": incoming["layout"], "cards": None}
    if not isinstance(cards, list) or len(cards) > 20:
        raise ConfigError("Too many cards")
    out, seen = [], set()
    for c in cards:
        plugin_card = isinstance(c, dict) and re.match(r"^(plugin:[a-z0-9-]{3,40}:[A-Za-z0-9_-]{1,40}|json:jc[0-9a-f]{8})$", str(c.get("id", "")))
        if not isinstance(c, dict) or (c.get("id") not in DASHBOARD_CARDS and not plugin_card) or c.get("size") not in DASHBOARD_SIZES or c["id"] in seen:
            raise ConfigError("A card on the dashboard is not one Starboard knows")
        seen.add(c["id"])
        out.append({"id": c["id"], "size": c["size"]})
    return {"layout": incoming["layout"], "cards": out}


def clean_extras(incoming, current):
    if not isinstance(incoming, dict):
        raise ConfigError("Send the Jellyfin job settings as an object")
    out = dict(current)
    for key in ("livetv", "import_keep", "defaults", "listening_keep", "audio_description", "single_sign_on"):
        if key in incoming:
            out[key] = bool(incoming[key])
    if "jellyfin_user" in incoming:  # whose watched status the Library shows (DASH-276); "" is Jellyfin's first admin
        name = str(incoming["jellyfin_user"] or "").strip()[:100]
        if any(c in name for c in "\r\n\t"):
            raise ConfigError("Choose a Jellyfin user from the list")
        out["jellyfin_user"] = name
    if "livetv_address" in incoming:
        url = str(incoming["livetv_address"] or "").strip().rstrip("/")[:200]
        if url and not re.match(r"^https?://[^\s/]+$", url):
            raise ConfigError("Enter the address as http://address:port, with nothing after the port")
        out["livetv_address"] = url
    if "livetv_jellyfin_folder" in incoming:  # the Live TV folder as Jellyfin sees it (DASH-229); "" works it out
        path = str(incoming["livetv_jellyfin_folder"] or "").strip().rstrip("/")[:300]
        if path and not re.match(r"^/[A-Za-z0-9 ._()&+/-]*$", path):
            raise ConfigError("Enter the folder inside Jellyfin, such as /config/iptv")
        out["livetv_jellyfin_folder"] = path
    return out


WATCH_EVERY = (1, 5, 10, 15, 30, 60)


def public_watch(w):
    out = json.loads(json.dumps(w))
    out["channel"]["has_token"] = bool(out["channel"].pop("token", ""))
    return out


def clean_watch(incoming, current):
    if not isinstance(incoming, dict):
        raise ConfigError("Send the alert settings as an object")
    out = json.loads(json.dumps(current))
    for key in ("enabled", "weekly", "releases"):
        if key in incoming:
            out[key] = bool(incoming[key])
    if "every" in incoming:
        every = int(incoming["every"])
        if every not in WATCH_EVERY:
            raise ConfigError("Choose how often to check from the list")
        out["every"] = every
    ch = incoming.get("channel")
    if isinstance(ch, dict):
        if "kind" in ch:
            if ch["kind"] not in ("", "ntfy", "gotify", "webhook"):
                raise ConfigError("Choose ntfy, Gotify or a webhook")
            out["channel"]["kind"] = ch["kind"]
        if "url" in ch:
            url = str(ch["url"]).strip()[:300]
            if url and not re.match(r"^https?://[^\s/]+(/\S*)?$", url):
                raise ConfigError("The alert address must start with http:// or https:// and have no spaces")
            if out["channel"].get("token") and not same_server(out["channel"].get("url", ""), url) and not ch.get("token"):
                out["channel"]["token"] = ""  # the saved token goes only to the server it was saved for
            out["channel"]["url"] = url
        if ch.get("token"):  # blank keeps the saved token
            out["channel"]["token"] = str(ch["token"]).strip()[:300]
        if ch.get("clear_token"):
            out["channel"]["token"] = ""
    alerts = incoming.get("alerts")
    if isinstance(alerts, dict):
        for key in ("apps_down", "disk_problem", "download_stuck", "backup_failed"):
            if key in alerts:
                out["alerts"][key] = bool(alerts[key])
        if "disk_full" in alerts:
            pct = int(alerts["disk_full"] or 0)
            if pct and not 50 <= pct <= 99:
                raise ConfigError("Choose a limit from 50% to 99%, or off")
            out["alerts"]["disk_full"] = pct
        if "cert_days" in alerts:
            days = int(alerts["cert_days"] or 0)
            if not 0 <= days <= 60:
                raise ConfigError("Choose from 0 to 60 days")
            out["alerts"]["cert_days"] = days
    host = incoming.get("host")
    if isinstance(host, dict):
        from . import host_alerts
        out["host"] = host_alerts.clean(host, out.get("host") or {})
    return out


def clean_hours(incoming, current):
    if not isinstance(incoming, dict):
        raise ConfigError("Send the download hours as an object")
    out = dict(current)
    if "enabled" in incoming:
        out["enabled"] = bool(incoming["enabled"])
    for key in ("start", "end"):
        if key in incoming:
            hour = int(incoming[key])
            if not 0 <= hour <= 23:
                raise ConfigError("Choose an hour from 00:00 to 23:00")
            out[key] = hour
    if out["start"] == out["end"]:
        raise ConfigError("Choose a different time for the start and the end")
    return out


def public_service(s):
    out = {k: v for k, v in s.items() if k != "api_key"}
    out["has_api_key"] = bool(s.get("api_key"))
    out["link"] = s.get("link") or s.get("url", "")
    return out


def validate_service(s):
    if not isinstance(s, dict):
        raise ConfigError("Send the app as an object")
    clean = {k: s[k] for k in SERVICE_FIELDS if k in s}
    clean["name"] = str(clean.get("name", "")).strip()[:60]
    if not clean["name"]:
        raise ConfigError("Enter a name for the app")
    if clean.get("type") not in SERVICE_TYPES:
        raise ConfigError("Choose what kind of app this is")
    labels = {"url": "address the server uses", "link": "address to open in your browser", "outside_link": "outside address"}
    for key, label in labels.items():
        value = str(clean.get(key, "")).strip().rstrip("/")[:300]
        if value and not re.match(r"^https?://[^\s/]+$|^https?://[^\s/]+/\S*$", value):
            raise ConfigError(f"The {label} must start with http:// or https:// and have no spaces")
        if value and key in ("url", "outside_link"):  # Starboard itself calls these (DASH-279)
            from . import outside
            try:
                outside.check_url(value)
            except ValueError as e:
                raise ConfigError(str(e)) from None
        clean[key] = value
    clean["background"] = bool(clean.get("background", False))
    follows = str(clean.get("follows") or "").strip()
    if follows and not _ID_RE.match(follows):
        raise ConfigError("Choose an app from the list for the status to follow")
    clean["follows"] = follows
    # A background service has no web page, so it may have no address: its status can follow another app.
    if not clean["url"] and not clean["background"]:
        raise ConfigError("Enter the address the server uses to reach the app")
    if "id" in clean and clean["id"] and not _ID_RE.match(str(clean["id"])):
        raise ConfigError("That app ID is not valid")
    clean["api_key"] = str(clean.get("api_key", "")).strip()[:2000]  # Audiobookshelf keys are over 200 characters
    clean["group"] = str(clean.get("group", "")).strip()[:40]
    icon = str(clean.get("icon", "")).strip()[:300]
    if icon and not (re.match(r"^[a-z0-9][a-z0-9-]{0,63}$", icon.lower()) or re.match(r"^https://[^\s]+$", icon)):
        raise ConfigError("The icon must be a name such as sonarr, or an address starting with https://")
    clean["icon"] = icon
    clean["description"] = str(clean.get("description", "")).strip()[:200]
    container = str(clean.get("container", "")).strip()[:128]
    if container and not re.match(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$", container):
        raise ConfigError("Choose a container from the list")
    clean["container"] = container
    clean["root_folder"] = str(clean.get("root_folder", "")).strip()[:300]
    clean["enabled"] = bool(clean.get("enabled", True))
    clean["search_on_add"] = bool(clean.get("search_on_add", True))
    for key in ("quality_profile_id", "metadata_profile_id"):
        value = clean.get(key)
        clean[key] = int(value) if str(value or "").isdigit() else None
    return clean


def migrate(data):
    """Bring a settings file up to SCHEMA. Add a step for every schema change. Files from before 0.31.0 (schema 4) have
    no steps any more (DASH-596): the update guard refuses to update from such a version, and a file that is older anyway
    is kept as it is, after Config saves a copy, and marked as the current schema. Nothing is removed from it."""
    version = data.get("schema", 0)
    if version < 5:  # DASH-596, the clean break (0.40.0): settings are marked as written by 0.40.0 or later. Nothing is
        # changed or removed here: an unknown key or an app of an unknown kind stays as it is. There is no way back by
        # running an older Starboard on these settings without warning; update.sh says so and --restore puts back the backup.
        data["schema"] = 5
    return data


def new_setup_token(data_dir):
    """A one-time code that must be entered to create the first password. Kept across restarts and updates, so the
    code the installer printed still works until a password is set."""
    path = os.path.join(data_dir, "setup-token")
    try:
        with open(path, encoding="utf-8") as f:
            existing = f.read().strip()
        if len(existing) >= 12:
            return existing
    except OSError:
        pass
    token = secrets.token_urlsafe(12)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(token + "\n")
    return token


def recommended_preset(meminfo="/proc/meminfo"):
    """Small server on a computer with less than 1 GB of memory, Balanced otherwise (and when it cannot tell)."""
    try:
        with open(meminfo, encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return "small" if int(line.split()[1]) // 1024 < 1024 else "balanced"
    except (OSError, ValueError, IndexError):
        pass
    return "balanced"
