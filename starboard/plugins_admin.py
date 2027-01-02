"""Settings, Plug-ins (DASH-149): adding, enabling, disabling and removing plug-ins, their settings, and Stop all.
The manifest, permissions and Compose file are in plugins.py; the design is PLUGIN-SYSTEM-DESIGN (DASH-272).

Each plug-in lives in data/plugins/<id>/ (owner-only): manifest.json, settings.json, key (its API key), compose.yaml
and state.json. What its containers read (settings.json, key and jellyfin.json) is copied into run/, which they mount
as the folder /run/starboard (DASH-357): readable by any user a container runs as, while the 0700 folder around it
keeps everyone else on the computer out, and a saved setting reaches a running plug-in at once. Removing one moves the folder to data/plugins/.removed/<id>-<date>;
Starboard never deletes it (the owner removes it by hand).
"""
import datetime as dt
import json
import os
import re
import shutil
import threading
import urllib.parse
import urllib.request

from . import api_v1, deprecations, plugin_setup, plugin_systems, plugins

STATES = ("installed", "enabled", "disabled", "failed")  # stored; plugin_life.status adds needs-setup and not-supported
MAX_MANIFEST = 256 * 1024


def root(data_dir):
    return os.path.join(data_dir, "plugins")


def folder(data_dir, pid):
    """data/plugins/<id>. The id pattern allows no / or .., and the folder is checked again once built: it must lie
    directly inside data/plugins, or nothing is read, written or moved."""
    if not re.match(plugins.ID, pid or ""):
        raise ValueError("Not a plug-in id")
    base = os.path.normpath(root(data_dir))
    where = os.path.normpath(os.path.join(base, pid))
    if not where.startswith(base + os.sep) or os.path.dirname(where) != base:
        raise ValueError("Not a plug-in id")
    return where


SHARED = ("settings.json", "key", "jellyfin.json", "reelix.json", "usenet.json")  # what a plug-in's containers read, from run/ (DASH-357)


def _write(path, data, mode=0o600):
    tmp = path + ".new"
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode), "w", encoding="utf-8") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, indent=1))
    os.replace(tmp, path)
    where, name = os.path.split(path)
    if name in SHARED and os.path.basename(os.path.dirname(where)) == "plugins":
        share(where)


def share(where):
    """Copies what the plug-in's containers read into run/ (0755, files 0644) inside its 0700 folder. Each file is
    replaced whole, so a container never reads half a file, and the folder mount shows the new one at once."""
    run = os.path.join(where, "run")
    os.makedirs(run, exist_ok=True)
    os.chmod(where, 0o700)
    os.chmod(run, 0o755)  # nosec B103: inside the 0700 folder above, so only the plug-in's container users reach it
    for name in SHARED:
        src, dst = os.path.join(where, name), os.path.join(run, name)
        if not os.path.exists(src):
            if os.path.exists(dst):
                os.remove(dst)  # a copy of something Starboard no longer keeps, such as Jellyfin's key once not allowed
            continue
        with open(src, "rb") as f:
            raw = f.read()
        tmp = dst + ".new"
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644), "wb") as f:
            f.write(raw)
        os.chmod(tmp, 0o644)
        os.replace(tmp, dst)


def _read(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


# Plug-in files read on every page (the menus, through /api/session) and by the cards, jobs and lists are parsed once
# and kept while the file is unchanged (optimisation review, 13 November 2026: a page parsed each plug-in's manifest
# again, 13 KB for On demand, and the plug-ins list read about 13 files for each plug-in shown). Plug-in files are
# written whole and moved into place, so a change always shows in the file's size, time or inode.
_kept = {}  # path -> (stamp, parsed)
_kept_lock = threading.Lock()


def _read_kept(path, default=None):
    """As _read, for reading only: the parsed file is shared between requests, so never change what it returns."""
    try:
        st = os.stat(path)
    except OSError:
        with _kept_lock:
            _kept.pop(path, None)
        return default
    stamp = (st.st_mtime_ns, st.st_ctime_ns, st.st_size, st.st_ino)  # the change time: a copy over the file shows too
    hit = _kept.get(path)
    if hit and hit[0] == stamp:
        return hit[1]
    value = _read(path)
    if value is None:
        return default
    with _kept_lock:
        _kept[path] = (stamp, value)
    return value


def basics(data_dir):
    """The plug-ins added, as listing() names and orders them, with only what their manifest and state files say:
    [{id, name, version, state, builtin}]. For code that needs only which plug-ins are added and which are on, such as
    the styles, the cards, the jobs and the background checks (optimisation review, 16 November 2026: listing() also
    works out each one's status, logo, settings and pages, about 13 files each, and ran every minute at idle)."""
    try:
        names = sorted(os.listdir(root(data_dir)))
    except OSError:
        return []
    out = []
    for pid in names:
        if pid.startswith(".") or not re.match(plugins.ID, pid):
            continue
        where = folder(data_dir, pid)
        m = _read_kept(os.path.join(where, "manifest.json"))
        if m:
            st = _read_kept(os.path.join(where, "state.json"), {}) or {}
            out.append({"id": pid, "name": m.get("name"), "version": m.get("version"), "state": st.get("state", "installed"),
                        "builtin": bool(st.get("builtin"))})
    return out


def styles(data_dir):
    """Every style from plug-ins that are turned on: [{value, name, description, plugin}] for Display (DASH-284)."""
    out = []
    for p in basics(data_dir):
        if p["state"] != "enabled":
            continue
        m = _read_kept(os.path.join(folder(data_dir, p["id"]), "manifest.json"), {})
        for st in m.get("styles") or []:
            out.append({"value": f"{p['id']}.{st['id']}", "name": st["name"], "description": st.get("description", ""),
                        "plugin": p["name"], "light": st["light"]["accent"], "dark": st["dark"]["accent"],
                        "bg": st["light"]["bg"], "bg_dark": st["dark"]["bg"]})
    return out


def styles_css(data_dir):
    from . import plugin_styles
    rules = []
    for p in basics(data_dir):
        if p["state"] == "enabled":
            m = _read_kept(os.path.join(folder(data_dir, p["id"]), "manifest.json"), {})
            rules.append(plugin_styles.css(p["id"], m.get("styles") or []))
    return "".join(rules)


def summary(manifest, problems=None):
    """What the Add a plug-in screen shows before anything is installed."""
    return {"id": manifest.get("id"), "name": manifest.get("name"), "version": manifest.get("version"),
            "description": manifest.get("description"), "author": manifest.get("author"), "licence": manifest.get("licence"),
            "note": plugins.clean_note(manifest.get("replaces_or_adds")),  # API 1.23 (DASH-585)
            "homepage": manifest.get("homepage"), "needs": manifest.get("needs") or [],
            "system": plugin_systems.describe(manifest),  # API 1.19 (DASH-567): the tag, from `requires` or the permissions
            "permissions": plugins.permission_words(manifest) if isinstance(manifest.get("permissions"), list) else [],
            "containers": [{"name": c.get("name"), "network": c.get("network", "default"), "volumes": c.get("volumes") or []}
                           for c in manifest.get("containers") or [] if isinstance(c, dict)],
            # confirm: the plug-in page asks first with these words (DASH-441); it was left out before.
            "actions": [{"id": a.get("id") or str(i), "label": a.get("label", ""), **({"task": True} if a.get("task") is True else {}),
                         **({"confirm": str(a["confirm"])[:300]} if isinstance(a.get("confirm"), str) and a["confirm"].strip() else {})}
                        for i, a in enumerate(manifest.get("actions") or []) if isinstance(a, dict)],
            "styles": [{"id": st.get("id"), "name": st.get("name"), "description": st.get("description", "")}
                       for st in manifest.get("styles") or [] if isinstance(st, dict)],
            "warning": plugins.install_warning(manifest),
            "problems": problems if problems is not None else plugins.check(manifest)}


# Logos (API 1.14, DASH-428) -------------------------------------------------------------------------------------

def logo_info(data_dir, pid, manifest):
    """{url, alt} for the logo kept in its folder, or None: the page then shows its initials (plugin_logo.initials)."""
    from . import plugin_logo
    got = plugin_logo.kept(folder(data_dir, pid))
    if not got or not isinstance(manifest.get("logo"), dict):
        return None
    return {"url": f"/api/plugins/{pid}/logo?v={got[2]}", "alt": str(manifest["logo"].get("alt") or "")[:80]}


def fetch_logo(manifest, address, opener=None):
    """(bytes, content type) for a manifest's logo, from beside its address or, for a plug-in built into Starboard,
    its own folder; (None, why) when it has none or it was refused. Never stops the plug-in being added."""
    from . import plugin_logo
    logo = manifest.get("logo")
    if not isinstance(logo, dict) or plugin_logo.check_entry(logo):
        return None, ""
    try:
        if address == "builtin":
            path = os.path.join(plugins.BUILTIN_DIR, str(manifest.get("id")), logo["file"])
            with open(path, "rb") as f:
                return plugin_logo.clean(f.read(plugin_logo.PNG_MAX + 1), logo["file"]), ""
        if not address:
            return None, "Its logo is read from beside its manifest, so it shows only when it is added from an address"
        return plugin_logo.fetch(address, logo["file"], opener), ""
    except (OSError, ValueError) as e:
        return None, str(e)[:200]


def builtin_logo(manifest):
    """{url (a data address), alt} for a plug-in built into Starboard that is not added yet, or None."""
    from . import plugin_logo
    got, _why = fetch_logo(manifest, "builtin")
    return {"url": plugin_logo.as_data(*got), "alt": manifest["logo"]["alt"][:80]} if got else None


def keep_logo(data_dir, pid, got):
    """Keeps a fetched logo in the plug-in's folder, or puts the last one aside when this version has none."""
    from . import plugin_logo
    where = folder(data_dir, pid)
    if got:
        plugin_logo.save(where, *got)
        return
    for ext in ("svg", "png"):
        p = os.path.join(where, f"logo.{ext}")
        if os.path.exists(p):
            os.replace(p, p + ".old")


def fetch_manifest(address, opener=None, sha256=""):
    """A manifest from an https address (a repository's raw starboard-plugin.json), checked like any address
    Starboard is told to call (DASH-279), 5 seconds and 256 KB at most."""
    from . import outside
    address = str(address or "").strip()
    if not re.match(r"^https://\S+$", address):
        raise ValueError("Give the manifest's https address, such as a repository's raw starboard-plugin.json")
    outside.check_url(address)
    req = urllib.request.Request(address, headers={"User-Agent": "Starboard", "Accept": "application/json"})
    with (opener or outside.guarded_opener()).open(req, timeout=5) as r:  # checked above, on redirects and when it connects  # nosec B310
        raw = r.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise ValueError("That manifest is too large")
    if sha256:  # from a catalogue (DASH-330): the file must be the one the catalogue listed
        import hashlib
        if hashlib.sha256(raw).hexdigest() != sha256:
            raise ValueError("The file changed since the catalogue listed it, so Starboard did not use it")
    return parse(raw)


def parse(raw):
    try:
        m = json.loads(raw if isinstance(raw, str) else raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise ValueError("That is not a plug-in manifest (starboard-plugin.json)") from None
    if not isinstance(m, dict):
        raise ValueError("That is not a plug-in manifest (starboard-plugin.json)")
    return m


def settings_group(m):
    """The Settings group a plug-in's settings show in (API 1.39, DASH-781): the one its manifest names, or Apps and
    plug-ins for a manifest without settings_group (every plug-in before 1.39) or with a group this Starboard lacks."""
    g = m.get("settings_group") if isinstance(m, dict) else None
    return g if g in plugins.SETTINGS_GROUPS else plugins.DEFAULT_SETTINGS_GROUP


def added(data_dir):
    """The plug-ins added (any state), [{id, name, icon, group}], for the menus and Settings: a plug-in's pages show
    only once it is added, and its settings show in its Settings group and in Settings by plug-in."""
    try:
        names = sorted(os.listdir(root(data_dir)))
    except OSError:
        return []
    out = []
    for p in names:
        m = _read_kept(os.path.join(folder(data_dir, p), "manifest.json")) if re.match(plugins.ID, p) else None
        if isinstance(m, dict) and not is_media_server(m):  # a media server plug-in shows in Manage and the Catalogue only (DASH-565)
            out.append({"id": p, "name": str(m.get("name") or p)[:40], "icon": plugins.clean_icon(m.get("icon")),  # icon: API 1.23 (DASH-604)
                        "group": settings_group(m),  # API 1.39 (DASH-781): the Settings group its settings show in
                        **({"discover": {"label": str((m.get("discover") or {}).get("label") or "")[:30], "icon": str((m.get("discover") or {}).get("icon") or "compass")}}
                           if isinstance(m.get("discover"), dict) else {})})  # a Discover page (API 1.29, DASH-840)
    return sorted(out, key=lambda x: x["name"].lower())


CATALOGUE_URL = "https://raw.githubusercontent.com/TheMightyTRex/starboard-plugins/main/catalogue.json"
CATALOGUE_FILE = os.path.join(plugins.BUILTIN_DIR, "catalogue.json")  # the copy Starboard ships, used until the first fetch
MAX_SOURCES = 10
# Built-in catalogue choices (DASH-563, owner, 23 November 2026): switched on with one tick, never on by themselves, and
# kept in the plugin_catalogues_on setting by id. Starboard's own collection is always read; these are other people's
# lists, so a plug-in from one is shown with the same warning as any other and never recommends itself.
BUILTIN_SOURCES = (
    {"id": "stallboard", "name": "Stallboard", "url": "https://themightytrex.github.io/stallboard/catalogue.json",
     "note": "Run by TheMightyTRexUK, who reads each plug-in's files and what it asks for before it is listed. "
             "The Reviewed mark on its pages names who read it and when. Ticking it installs nothing."},
)
_catalogues = {}  # address -> {"at", "name", "items", "error"}

# The plug-in store (Stallboard) and the plug-ins it lists, by id and maker (DASH-761). Each listing is a page at
# plugins/<id>.html. Nothing is fetched: the ids are written here, and a Stallboard catalogue already read adds any newer
# ones. A plug-in with no listing has no store link, rather than a broken one.
STORE_HOME = "https://themightytrex.github.io/stallboard/"
STORE_MAKER = "TheMightyTRexUK"
STORE_LISTED = frozenset((
    "audio-description", "audio-description-tracks", "backups-watch", "calibre-web", "checkrr", "direct-play", "disk-forecast",
    "dns-blocking", "download-summary", "home-assistant", "jellystat", "kavita", "library-cleanup", "library-health", "line-speed",
    "maintainerr", "most-watched", "navidrome", "notifications", "outside-services", "philips-hue", "picture-shrinker",
    "remote-access", "seerr", "styles", "tdarr", "themearr", "tv-station", "uptime-kuma", "vpn-check", "watch-stats",
    "watching-now", "wizarr"))


def store_url(pid, author=""):
    """The store page of a plug-in, or "" when it has none. A plug-in with another maker's name is not the listed one."""
    if author and author != STORE_MAKER and pid in STORE_LISTED:
        return ""
    if pid in STORE_LISTED and re.match(plugins.ID, str(pid)):
        return f"{STORE_HOME}plugins/{pid}.html"
    hit = _catalogues.get(BUILTIN_SOURCES[0]["url"])  # Stallboard's own list, when it has been read already
    if hit and re.match(plugins.ID, str(pid)) and any(x["id"] == pid and (not author or x.get("author") == author) for x in hit["items"]):
        return f"{STORE_HOME}plugins/{pid}.html"
    return ""


def _clean_entry(e):
    if not isinstance(e, dict) or not re.match(plugins.ID, str(e.get("id", ""))):
        return None
    # Versions (DASH-330): each with the Starboard API it needs and its manifest's SHA-256. Only the newest version
    # this Starboard can run is offered; how many newer ones were hidden, and what they need, is said under it.
    from . import plugin_life
    versions = plugin_life.clean_versions(e)
    best, hidden, needs = plugin_life.best_version(versions)
    return {"id": e["id"], "name": str(e.get("name") or e["id"])[:40], "description": str(e.get("description") or "")[:240],
            "kind": str(e.get("kind") or "Other")[:30], "author": str(e.get("author") or "")[:60],
            "permissions": [p for p in e.get("permissions") or [] if p in plugins.PERMISSIONS],
            "system": plugin_systems.describe({"requires": [x for x in e["requires"] if isinstance(x, str)][:plugin_systems.MAX_NEEDS]}
                                              if isinstance(e.get("requires"), list) else {"permissions": e.get("permissions") or []}),
            "notices": [n for n in e.get("notices") or [] if n in plugins.NOTICES],
            "note": plugins.clean_note(e.get("replaces_or_adds")),  # API 1.23 (DASH-585): the catalogue's own line
            "manifest": (best or {}).get("manifest", ""), "version": (best or {}).get("version", ""),
            "sha256": (best or {}).get("sha256", ""), "changelog": (best or {}).get("changelog", ""),
            "versions": [best] if best else [], "hidden": hidden, "hidden_needs": needs,
            "published": bool(e.get("published", True)), "rest": _rest(e.get("rest")),
            # Its logo (API 1.14, DASH-428): a small data address, checked and cleaned as a logo file is; else None.
            "logo": _catalogue_logo(e),
            # Recommended by the collection (DASH-425, owner 14 November 2026): shown first, never added by itself.
            "recommended": e.get("recommended") is True}


def _catalogue_logo(e):
    from . import plugin_logo
    data = plugin_logo.from_data(e.get("logo"))
    alt = str(e.get("logo_alt") or "").strip()[:plugin_logo.ALT_MAX]
    return {"url": data, "alt": alt} if data and len(alt) >= plugin_logo.ALT_MIN else None


def _rest(r):
    """What an app plug-in uses at rest, measured (API 1.13, DASH-411): {memory_mb, cpu_percent}, or None."""
    if not isinstance(r, dict):
        return None
    try:
        mem, cpu = float(r.get("memory_mb")), float(r.get("cpu_percent", 0))
    except (TypeError, ValueError):
        return None
    return {"memory_mb": round(mem), "cpu_percent": round(cpu, 2)} if 0 < mem < 100000 and 0 <= cpu < 1000 else None


def _why(e):
    """Why an address did not answer, in words (no error codes or Python names)."""
    import socket
    import urllib.error
    if isinstance(e, urllib.error.HTTPError):
        return {404: "the page is not there (error 404)", 403: "it would not let Starboard read it (error 403)",
                429: "it asked Starboard to wait (error 429)"}.get(e.code, f"it sent an error (error {e.code})")
    reason = getattr(e, "reason", e)
    if isinstance(reason, (socket.timeout, TimeoutError)) or "timed out" in str(reason):
        return "it took more than 5 seconds to reply"
    if isinstance(reason, socket.gaierror):
        return "Starboard could not find that address. Check this server's internet connection"
    if isinstance(reason, ConnectionRefusedError):
        return "the server refused the connection"
    return "Starboard could not reach it"


def fetch_catalogue(address, opener=None):
    """One catalogue.json from an https address: {"name", "plugins": [...]}, checked like any outside address
    (5 seconds, 256 KB). ValueError says what is wrong in plain words."""
    from . import outside
    address = str(address or "").strip()
    if not re.match(r"^https://\S{1,400}$", address):
        raise ValueError("Give the catalogue's https address, such as a repository's raw catalogue.json")
    outside.check_url(address)
    req = urllib.request.Request(address, headers={"User-Agent": "Starboard", "Accept": "application/json"})
    try:
        with (opener or outside.guarded_opener()).open(req, timeout=5) as r:  # checked above, on redirects and when it connects  # nosec B310
            raw = r.read(MAX_MANIFEST + 1)
    except OSError as e:
        raise ValueError(f"That address did not answer: {_why(e)}") from None
    if len(raw) > MAX_MANIFEST:
        raise ValueError("That catalogue is too large")
    try:
        data = json.loads(raw)
    except ValueError:
        raise ValueError("That is not a plug-in catalogue (catalogue.json)") from None
    if not isinstance(data, dict) or not isinstance(data.get("plugins"), list):
        raise ValueError("That is not a plug-in catalogue: it has no list of plug-ins")
    items = [x for x in map(_clean_entry, data["plugins"]) if x][:200]
    return {"name": str(data.get("name") or address.split("/")[2])[:60], "items": items}


def _builtin_on(cfg):
    on = cfg.data.get("plugin_catalogues_on")
    return [b for b in BUILTIN_SOURCES if isinstance(on, list) and b["id"] in on]


def sources(cfg):
    """The catalogues Starboard reads: its own collection first (always), then the built-in choices that are ticked,
    then the ones added from a link (an address already read as a built-in choice is read once)."""
    built = _builtin_on(cfg)
    seen = {CATALOGUE_URL} | {b["url"] for b in built}
    extra = [x for x in cfg.data.get("plugin_catalogues") or [] if isinstance(x, dict) and x.get("url") and x["url"] not in seen]
    return ([{"url": CATALOGUE_URL, "own": True}] + [{"url": b["url"], "own": False, "builtin": b["id"]} for b in built]
            + [{"url": x["url"], "own": False} for x in extra][:MAX_SOURCES])


def builtin_choices(cfg):
    """The built-in choices for the Catalogue sources section, each with whether it is on."""
    on = {b["id"] for b in _builtin_on(cfg)}
    return [{"id": b["id"], "name": b["name"], "url": b["url"], "note": b["note"], "on": b["id"] in on} for b in BUILTIN_SOURCES]


def set_builtin(cfg, cid, on):
    """Ticks or unticks a built-in catalogue. Reads nothing and installs nothing: the catalogue is read when the
    Catalogue page is drawn, like any other."""
    b = next((x for x in BUILTIN_SOURCES if x["id"] == cid), None)
    if not b:
        raise LookupError("That is not a built-in catalogue")
    have = [i for i in cfg.data.get("plugin_catalogues_on") or [] if isinstance(i, str) and i != cid]
    cfg.data["plugin_catalogues_on"] = have + [cid] if on else have
    cfg.save()
    return b


def add_source(cfg, address, opener=None):
    if any(address.strip() == b["url"] for b in BUILTIN_SOURCES):
        raise ValueError("That catalogue is a built-in choice. Tick it under Catalogue sources instead")
    got = fetch_catalogue(address, opener)
    have = [x for x in cfg.data.get("plugin_catalogues") or [] if isinstance(x, dict)]
    if address.strip() == CATALOGUE_URL or any(x.get("url") == address.strip() for x in have):
        raise ValueError("That catalogue is already in the list")
    if len(have) >= MAX_SOURCES:
        raise ValueError(f"Starboard reads {MAX_SOURCES} catalogues at most. Remove one first")
    cfg.data["plugin_catalogues"] = have + [{"url": address.strip(), "name": got["name"]}]
    cfg.save()
    _catalogues.pop(address.strip(), None)
    return got


def remove_source(cfg, address):
    have = [x for x in cfg.data.get("plugin_catalogues") or [] if isinstance(x, dict)]
    left = [x for x in have if x.get("url") != address]
    if len(left) == len(have):
        raise LookupError("That catalogue is not in the list")
    cfg.data["plugin_catalogues"] = left
    cfg.save()
    _catalogues.pop(address, None)


CATALOGUE_KEEP = 6 * 3600  # how long a read is kept before the next page asks again (6 hours, as GitHub's tag look)
MIN_GAP = 30  # seconds: Check for updates now cannot be pressed again sooner, however often it is pressed
_forced = {"at": 0.0}
_force_lock = threading.Lock()


def catalogue(cfg=None, opener=None, now=None, force=False):
    """Every catalogue's plug-ins, each read at most once every 6 hours (CATALOGUE_KEEP), or now when force is true.
    Starboard's own collection falls back to the copy it ships; another catalogue that does not answer keeps its last
    good list and says so, with when it last answered ("read_at", 0 for the shipped copy).
    Returns (catalogues [{url, name, own, count, error, read_at}], plug-ins [... with "catalogue" and "own"])."""
    import time
    now = now or time.time()
    srcs = sources(cfg) if cfg is not None else [{"url": CATALOGUE_URL, "own": True}]
    out_sources, out_items = [], []
    for src in srcs:
        url = src["url"]
        hit = _catalogues.get(url)
        if force or not hit or now - hit["at"] > CATALOGUE_KEEP:
            try:
                got = fetch_catalogue(url, opener)
                hit = {"at": now, "read_at": now, "name": got["name"], "items": got["items"], "error": ""}
            except Exception as e:  # noqa: BLE001 - offline, moved or broken: say so, keep what we had
                if src["own"] and not (hit and hit["items"]):
                    shipped = _read(CATALOGUE_FILE, {}) or {}
                    # The list that came with this Starboard is shown, and the page says it did not answer.
                    hit = {"at": now, "read_at": 0, "name": shipped.get("name") or "Starboard plug-ins",
                           "items": [x for x in map(_clean_entry, shipped.get("plugins") or []) if x], "error": str(e)[:200]}
                else:
                    hit = {**(hit or {"name": url.split("/")[2], "items": [], "read_at": 0}), "at": now, "error": str(e)[:200]}
            _catalogues[url] = hit
        out_sources.append({"url": url, "name": hit["name"], "own": src["own"], "builtin": src.get("builtin", ""), "count": len(hit["items"]),
                            "error": hit["error"], "read_at": hit.get("read_at", 0)})
        # Only Starboard's own collection may recommend: a catalogue added from a link cannot put itself first.
        out_items += [{**x, "catalogue": hit["name"], "own": src["own"], "recommended": bool(x.get("recommended")) and src["own"]}
                      for x in hit["items"]]
    return out_sources, out_items


def refresh(cfg=None, opener=None, now=None):
    """Check for updates now: reads every catalogue again, however recent the last read, but never twice within
    MIN_GAP seconds (a second press gets what the first found, and says how long to wait). Returns
    {checked_at, too_soon, wait, catalogues: [{url, name, own, count, error, read_at, ok}], failed, said}."""
    import time
    now = now or time.time()
    with _force_lock:
        too_soon = now - _forced["at"] < MIN_GAP
        if not too_soon:
            _forced["at"] = now
    cats, _ = catalogue(cfg, opener, now, force=not too_soon)
    cats = [{**c, "ok": not c["error"]} for c in cats]
    failed = [c for c in cats if c["error"]]
    wait = max(1, int(MIN_GAP - (now - _forced["at"]) + 0.999)) if too_soon else 0
    n = len(cats)
    said = f"Read {n} {'catalogue' if n == 1 else 'catalogues'}"
    if failed:
        said += f". {len(failed)} did not answer: " + "; ".join(f"{c['name']}: {c['error']}" for c in failed[:4])
    if too_soon:
        said = f"Catalogues were read {int(now - _forced['at'])} seconds ago. Try again in {wait} seconds"
    return {"checked_at": now, "too_soon": too_soon, "wait": wait, "catalogues": cats, "failed": len(failed),
            "said": said if too_soon else said + "."}


def last_read(now=None):
    """What Starboard knows of its catalogue reads, with nothing fetched: {read_at (the oldest answer among the
    catalogues read, 0 when none), errors: how many did not answer on their last try}."""
    hits = list(_catalogues.values())
    answered = [h.get("read_at", 0) for h in hits if h.get("read_at")]
    return {"read_at": min(answered) if answered else 0, "errors": sum(1 for h in hits if h.get("error")), "read": len(hits)}


def listing(data_dir):
    out = []
    try:
        names = sorted(os.listdir(root(data_dir)))
    except OSError:
        names = []
    for pid in names:
        if pid.startswith(".") or not re.match(plugins.ID, pid):
            continue
        where = folder(data_dir, pid)
        m = _read_kept(os.path.join(where, "manifest.json"))
        st = _read_kept(os.path.join(where, "state.json"), {})
        if m:
            from . import plugin_styles
            fonts = plugin_styles.FONTS
            looks = [{"value": f"{pid}.{x['id']}", "id": x["id"], "name": x["name"], "description": x.get("description", ""),
                      "light": x["light"], "dark": x["dark"], "radius": x.get("radius", 0), "shadow": x.get("shadow", "none"),
                      "font": fonts.get(x.get("font", "hyperlegible"), fonts["hyperlegible"])}
                     for x in m.get("styles") or [] if isinstance(x, dict)]
            from . import plugin_forms, plugin_life, plugin_tasks
            out.append({**summary(m, []), "logo": logo_info(data_dir, pid, m), "looks": looks, "builtin": bool(st.get("builtin")), "state": st.get("state", "installed"), "installed_at": st.get("installed_at"),
                        "status": plugin_life.status(data_dir, pid, m, st), "retiring": [deprecations.warning_sentence(w) for w in deprecations.for_manifest(m)], "whats_new": plugin_life.whats_new(data_dir, pid, m, st), "jobs": job_lines(data_dir, pid, m),
                        "message": st.get("message", ""), "settings": public_settings(data_dir, pid, m),
                        "needs_plugins": requirement_list(data_dir, m),  # API 1.41 (DASH-997): shown on the plug-in's page
                        "web": web_pages(data_dir, pid, m, st), "publishes": bool(plugins.published_lan(m)),
                        "adopt": adopt_info(m), "adopted": st.get("adopted"),
                        "setup": plugin_setup.status(data_dir, pid, m),  # API 1.42 (DASH-1041): has a setup wizard, where it stands
                        "first_sign_in": _first_sign_in(data_dir, pid, m),  # API 1.20 (DASH-590): the user and whether it can be shown, never the password
                        # API 1.15: added from a zip (DASH-414), so it updates from one; its Jellyfin libraries (DASH-430)
                        "from_zip": bool(plugins.builds(m)) or os.path.isdir(os.path.join(where, "zips")),
                        "media_server": is_media_server(m),  # DASH-565: it fills the media server slot
                        "fetch": [h for h in m.get("fetch") or [] if isinstance(h, str)] if "fetch" in (m.get("permissions") or []) else [],  # API 1.25 (DASH-620)
                        "libraries": st.get("libraries"),
                        # API 1.31 (DASH-786): it offers to add itself to Reelix, after the person agrees
                        "reelix_offer": "reelix:offer" in (m.get("permissions") or []) and isinstance(m.get("reelix_offer"), dict),
                        # API 1.32 (DASH-858): settings on the shared form, and the last result of each task
                        "settings_schema": plugin_forms.uses_schema(m) and bool(plugin_forms.manifest_schema(m)["groups"]),
                        # API 1.33 (DASH-859): it may ask Starboard to run app operations, so its page shows what it asked
                        "app_operations": [o for o in m.get("permissions") or [] if o in plugins.APP_OPERATIONS],
                        "task_results": plugin_tasks.last(pid) if any(isinstance(a, dict) and a.get("task") for a in m.get("actions") or []) else {}})
    return out


def _first_sign_in(data_dir, pid, m):
    if not m.get("first_sign_in"):
        return None
    from . import plugin_first_sign_in
    return plugin_first_sign_in.info(data_dir, pid, m)


def job_lines(data_dir, pid, m):
    """Each job's label for Settings, Plug-ins, with why its last run failed when it did (DASH-448)."""
    from . import plugin_life
    failed = plugin_life.last_failure(data_dir, pid)
    return [f"{j.get('label')}. Last run failed: {failed[j.get('id')]}" if failed.get(j.get("id")) else j.get("label")
            for j in m.get("jobs") or []]


# Plug-ins the set-up offers (DASH-399): the extras key the tick saves, and the plug-in it asks for. Ticking saves a
# wish only. The plug-in is installed from the catalogue, where its permissions are shown and the password asked, as
# for any other, and stays inactive until someone turns it on.
FROM_SETUP = {"audio_description": "audio-description", "single_sign_on": "single-sign-on"}


def _setup_words():
    from . import setup_answers
    return setup_answers.WORDS


def wanted_from_setup(cfg, added_ids):
    """The plug-ins ticked in the set-up and not added yet, with the words the Plug-ins pages show."""
    extras = cfg.data.get("extras") or {}
    out = []
    for key, pid in FROM_SETUP.items():
        if extras.get(key) and pid not in added_ids:
            w = _setup_words().get(key) or {}
            out.append({"id": pid, "name": w.get("label", pid), "title": w.get("notice_title", ""), "text": w.get("notice_text", ""),
                        "coming": w.get("coming", ""), "install": w.get("install", "Install…"), "later": w.get("later", "Not now")})
    return out


def drop_wanted(cfg, pid):
    """Forgets a set-up wish (Not now, or the plug-in was added). Returns what was done, in words."""
    key = next((k for k, v in FROM_SETUP.items() if v == pid), None)
    if not key:
        raise ValueError("That plug-in was not offered in the set-up")
    with cfg.lock:
        if (cfg.data.get("extras") or {}).get(key):
            cfg.data["extras"][key] = False
            cfg.save()
    return (_setup_words().get(key) or {}).get("later_done", "No longer offered")


def builtins():
    """Plug-ins that ship inside Starboard (plugins/<id>/starboard-plugin.json), by id."""
    out = {}
    try:
        names = sorted(os.listdir(plugins.BUILTIN_DIR))
    except OSError:
        return out
    for name in names:
        m = _read(os.path.join(plugins.BUILTIN_DIR, name, "starboard-plugin.json"))
        if m and m.get("id") == name:
            out[name] = m
    return out


def own_image():
    """The image Starboard itself runs, which built-in plug-ins run too; None outside Docker."""
    from . import containers
    try:
        info = containers.docker("GET", "/containers/starboard/json")
    except containers.DockerError:
        return None
    return (info.get("Config") or {}).get("Image") or None


def host_for_builtin():
    """What a built-in plug-in's Compose file needs from this install."""
    return {"image": own_image(), "user": f"{os.getuid()}:{os.getgid()}",
            "iptv": os.environ.get("STARBOARD_LIVETV_PATH") or None, "tz": os.environ.get("TZ") or None}


def install(data_dir, manifest, media_dir, dev=False, builtin=False, defaults=None, host=None, listed=True):
    """Checks and installs a plug-in (not started): its folder, settings with defaults, its API key with exactly the
    approved scopes, and its Compose file. Returns its listing entry."""
    builtin = builtin and manifest.get("id") in builtins() and builtins()[manifest["id"]] == manifest
    problems = plugins.check(manifest, dev=dev, builtin=builtin)
    if problems:
        raise ValueError("This plug-in cannot be added: " + "; ".join(problems[:6]))
    pid = manifest["id"]
    where = folder(data_dir, pid)
    if os.path.exists(os.path.join(where, "manifest.json")):
        raise ValueError(f"{manifest['name']} is already added. Update it from its tab instead")
    os.makedirs(where, mode=0o700, exist_ok=True)
    _write(os.path.join(where, "manifest.json"), manifest)
    values = {s["key"]: s["default"] for s in manifest.get("settings") or [] if "default" in s}
    values.update({k: v for k, v in (defaults or {}).items() if k in {s["key"] for s in manifest.get("settings") or []}})
    _write(os.path.join(where, "settings.json"), values)
    item = {"id": None}
    if manifest.get("containers"):  # only something that runs gets an API key and a Compose file
        key, item = _make_key(data_dir, manifest)
        _write(os.path.join(where, "key"), key)
        hosted = (host or host_for_builtin()) if builtin else None
        _write(os.path.join(where, "compose.yaml"), plugins.compose(manifest, host_path(data_dir, pid), media_dir, hosted,
                                                                     media_owner(data_dir), base_extra(data_dir, manifest)), 0o644)  # the rest: written by enable()
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write(os.path.join(where, "state.json"), {"state": "installed", "installed_at": now, "key_id": item["id"], "builtin": builtin})
    api_v1.audit(data_dir, "plugin_installed", plugin=pid, version=manifest["version"], permissions=manifest.get("permissions") or [])
    if not listed:  # the default media server record: nothing to show, and listing() loads the styles, logos and more
        return None
    return next(p for p in listing(data_dir) if p["id"] == pid)


def host_path(data_dir, pid):
    """data/plugins/<id> as the computer itself sees it (Starboard may run in a container)."""
    from . import stack
    host = stack.host_folder(data_dir)
    base = host[: -len("/stack")] if host and host.endswith("/stack") else os.path.abspath(data_dir)
    return f"{base}/plugins/{pid}"


def media_owner(data_dir):
    """The media folder's owner as "uid:gid": the apps' PUID and PGID from Install apps, 1000:1000 when unknown, as
    everywhere else in Starboard. A container with user "media" runs as it (API 1.12, DASH-410)."""
    from . import stack
    env = stack.env_values(data_dir)
    uid, gid = str(env.get("PUID") or "1000"), str(env.get("PGID") or "1000")
    return f"{uid}:{gid}" if re.fullmatch(r"[1-9]\d{0,5}", uid) and re.fullmatch(r"\d{1,6}", gid) else "1000:1000"


def media_host_dir(data_dir):
    """The media folder on the computer itself, as the Compose files name it; None when Install apps has not set it."""
    from . import stack
    media = (stack.env_values(data_dir).get("DATA_DIR") or "").rstrip("/")
    return f"{media}/media" if media.startswith("/") and ".." not in media else None


def _prepare_media(data_dir, pid):
    """Shell lines that make each media/<one folder> a container mounts and is missing, owned by the user it runs as,
    and the folder to show the helper (API 1.12, DASH-410). Docker would make a missing one as root, and the plug-in
    could not write there. A folder that is there already is left as it is: it may be the person's own."""
    from . import containers
    m = _read(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {}
    media = media_host_dir(data_dir)
    lines = []
    for c in m.get("containers") or []:
        user = c.get("user") or "10001:10001"
        user = media_owner(data_dir) if user == "media" else user
        if not re.match(r"^\d{1,6}:\d{1,6}$", user):
            continue
        for v in c.get("volumes") or []:
            if media and isinstance(v, str) and re.match(r"^media/[A-Za-z0-9._-]{1,60}$", v) and v.split("/", 1)[1] not in (".", ".."):
                d = containers._quote(f"{media}/{v.split('/', 1)[1]}")
                lines.append(f"{{ [ -d {d} ] || {{ mkdir -p {d} && chown {user} {d}; }}; }}")
                # API 1.15 (DASH-430): the folders of its Jellyfin libraries, which Jellyfin needs before it adds them
                for lib in m.get("jellyfin_libraries") or []:
                    parts = str((lib or {}).get("folder", "")).split("/") if isinstance(lib, dict) else []
                    if len(parts) > 2 and f"media/{parts[1]}" == v and not plugins.check_libraries([lib], [c], ["jellyfin:libraries"]):
                        sub = containers._quote(f"{media}/{'/'.join(parts[1:])}")
                        made = " ".join(containers._quote(f"{media}/{'/'.join(parts[1:i])}") for i in range(3, len(parts) + 1))
                        lines.append(f"{{ [ -d {sub} ] || {{ mkdir -p {sub} && chown {user} {made}; }}; }}")
    return " && ".join(lines), (media if lines else None)


def _prepare_folders(data_dir, pid):
    """Shell lines that make each container's data folder and give it to the user the container runs as, run as root
    in the helper before starting: a folder Docker makes by itself belongs to root, and the plug-in could not write."""
    from . import containers
    m = _read(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {}
    st = _read(os.path.join(folder(data_dir, pid), "state.json"), {}) or {}
    lines = []
    for c in m.get("containers") or []:
        vols = [v for v in c.get("volumes") or [] if isinstance(v, str)]
        subs = [v.split(":", 1)[0][5:] for v in vols if re.match(plugins.DATA_AT, v) and v.startswith("data/")]
        if "data" not in vols and not any(re.match(plugins.DATA_AT, v) for v in vols):
            continue
        user = c.get("user") or (f"{os.getuid()}:{os.getgid()}" if st.get("builtin") and c.get("image") == "starboard" else "10001:10001")
        user = media_owner(data_dir) if user == "media" else user  # API 1.12
        if not re.match(r"^\d{1,6}:\d{1,6}$", user) or not re.match(r"^[a-z0-9-]{1,21}$", c.get("name", "")):
            continue
        d = containers._quote(f"data/{c['name']}")
        lines.append(f"mkdir -p {d} && chown {user} {d} && chmod 700 {d}")
        # API 1.13: files the app needs before its first start, such as Kavita's appsettings.json, written once and
        # never over what the app or the person changed. Holes such as {secret:token_key} are filled in.
        made = secrets_for(data_dir, pid, m) if c.get("files") else {}
        for fname, text in (c.get("files") or {}).items():
            if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,60}$", fname):
                continue
            import base64
            body = base64.b64encode(str(plugins._fill(text, {"secrets": made})).encode()).decode()
            f = containers._quote(f"data/{c['name']}/{fname}")
            lines.append(f"{{ [ -e {f} ] || {{ echo {body} | base64 -d > {f} && chown {user} {f} && chmod 600 {f}; }}; }}")
        for sub in subs:  # API 1.13: data/<folder>:/path, each its own folder inside the container's data folder
            if re.match(r"^[a-z0-9][a-z0-9._-]{0,39}$", sub):
                q = containers._quote(f"data/{c['name']}/{sub}")
                lines.append(f"mkdir -p {q} && chown {user} {q}")
    return " && ".join(lines)


def _compose_run(data_dir, pid, command, helper=None):
    """Runs `docker compose <command>` for the plug-in in the short-lived helper; returns (ok, text)."""
    from . import containers
    if helper is None and not containers.available():
        return False, "Starboard has no access to Docker here, so it cannot start or stop plug-ins"
    host = host_path(data_dir, pid)
    q = containers._quote
    # The exit code is kept (a pipe into tail would hide a failure), and only the last lines are shown.
    prep = _prepare_folders(data_dir, pid) if command.startswith("up") else ""
    media_prep, media = _prepare_media(data_dir, pid) if command.startswith("up") else ("", None)
    script = ((f"{prep} || {{ echo 'Could not make its data folder'; exit 1; }}; " if prep else "") +
              (f"{media_prep} || {{ echo 'Could not make its folder in the media folder'; exit 1; }}; " if media_prep else "") +
              f"out=$(docker compose -p {q('plugin-' + pid)} -f compose.yaml {command} 2>&1); code=$?; "
              "printf '%s\n' \"$out\" | tail -n 40")
    script += "; exit $code"
    try:
        # The media folder is shown to the helper only when a folder in it must be made (API 1.12).
        code, text = (helper or containers._helper)(host, script, *([[f"{media}:{media}"]] if media else []))
    except containers.ImageMissing as e:
        return False, str(e)
    except containers.DockerError as e:
        return False, f"Starboard cannot reach Docker ({e})"
    return code == 0, text


KEY_DAYS = 30


def key_socket_only(manifest):
    """True when no container of the plug-in can reach Starboard's port, so its key may work on its socket alone (DASH-603).
    A plug-in on the home network (`lan`) may use either, so its key works on both."""
    cs = [c for c in (manifest.get("containers") or []) if isinstance(c, dict)]
    return bool(cs) and all(c.get("network") != "lan" for c in cs)


def _make_key(data_dir, manifest):
    """A plug-in's own key (DASH-603): read scopes as approved, 30 days, moved on while it is used, socket only where it can be."""
    return api_v1.create_key(data_dir, f"Plug-in: {manifest['name']}"[:60], "read", plugins.key_scopes(manifest), KEY_DAYS,
                             socket_only=key_socket_only(manifest), slide=True)


def new_key(data_dir, pid):
    """A new key for the plug-in each time it starts or updates (DASH-603): the old one is revoked, the new one is written
    to the key file the plug-in reads. A plug-in that reads the file for each call (Starboard's helper does) never notices."""
    where = folder(data_dir, pid)
    m = _read_kept(os.path.join(where, "manifest.json"), {}) or {}
    st = _read(os.path.join(where, "state.json"), {}) or {}
    if not m.get("containers") or not st.get("key_id"):
        return
    key, item = _make_key(data_dir, m)
    _write(os.path.join(where, "key"), key)
    old = st["key_id"]
    st["key_id"] = item["id"]
    _write(os.path.join(where, "state.json"), st)
    api_v1.revoke_key(data_dir, old)
    api_v1.audit(data_dir, "plugin_key_renewed", plugin=pid)


def renew_old_keys(data_dir):
    """Once, at start-up: a plug-in key made before this had no end date. Give it 30 days from now that move on while it is used,
    and make it socket only where its plug-in cannot use the port anyway. The key itself does not change, so nothing running breaks."""
    keys = api_v1._load(data_dir)
    if not any(str(k.get("name", "")).startswith("Plug-in: ") and not k.get("slide_days") for k in keys):
        return 0
    manifests = {}
    for p in basics(data_dir):
        st = _read(os.path.join(folder(data_dir, p["id"]), "state.json"), {}) or {}
        if st.get("key_id"):
            manifests[st["key_id"]] = _read_kept(os.path.join(folder(data_dir, p["id"]), "manifest.json"), {}) or {}
    n = 0
    for k in keys:
        if k["id"] in manifests and not k.get("slide_days"):
            k["expires_at"] = api_v1._iso(api_v1._now() + dt.timedelta(days=KEY_DAYS))
            k["slide_days"] = KEY_DAYS
            if key_socket_only(manifests[k["id"]]):
                k["socket_only"] = True
            n += 1
    if n:
        api_v1._save(data_dir, keys)
    return n


def set_state(data_dir, pid, state, message=""):
    st = _read(os.path.join(folder(data_dir, pid), "state.json"), {})
    st.update(state=state, message=message[:500])
    _write(os.path.join(folder(data_dir, pid), "state.json"), st)


def is_media_server(manifest):
    """True for a plug-in that fills the media server slot (DASH-565): it asks for slot:media-server."""
    return "slot:media-server" in ((manifest or {}).get("permissions") or [])


DEFAULT_MEDIA_SERVER = "jellyfin"


def ensure_default(data_dir, services):
    """DASH-565, PR C: Jellyfin is added by default as the built-in media server plug-in, on new and existing installs.
    A record only: a state file and the manifest from Starboard's own copy, so nothing runs and nothing changes for
    the person; Jellyfin's settings, address and key stay where they were. It is additive and idempotent: it never
    changes an added plug-in's state or settings, only follows Starboard's copy of the manifest, and it does not add
    the plug-in again once it was removed. Enabled when Jellyfin is set up, else added but not active. Returns True
    when it added the record."""
    pid = DEFAULT_MEDIA_SERVER
    where = folder(data_dir, pid)
    shipped = builtins().get(pid)
    if not shipped:
        return False
    mine = _read(os.path.join(where, "manifest.json"))
    if mine:
        if mine != shipped and (_read(os.path.join(where, "state.json"), {}) or {}).get("builtin"):
            _write(os.path.join(where, "manifest.json"), shipped)  # the version follows Starboard's
        return False
    aside = os.path.join(root(data_dir), ".removed")
    try:
        if any(n.startswith(f"{pid}-") for n in os.listdir(aside)):
            return False  # removed on purpose: not added again behind a person's back
    except OSError:
        pass
    install(data_dir, shipped, "", builtin=True, listed=False)
    if any(isinstance(s, dict) and s.get("type") == "jellyfin" and s.get("enabled", True) and s.get("url") and s.get("api_key")
           for s in services or []):
        set_state(data_dir, pid, "enabled")
    return True


def follow_builtins(data_dir):
    """DASH-882: an added built-in plug-in, such as Live TV, follows Starboard's copy of its manifest when the copy asks
    for nothing new. Each permission must be approved already, or be an app operation of an app whose whole key was
    approved, since the whole key could do all of them. Anything more waits for the person. Returns the ids it moved."""
    done = []
    for pid, shipped in builtins().items():
        if pid == DEFAULT_MEDIA_SERVER:
            continue  # ensure_default() keeps it current
        where = folder(data_dir, pid)
        mine = _read(os.path.join(where, "manifest.json"))
        if not mine or mine == shipped or not (_read(os.path.join(where, "state.json"), {}) or {}).get("builtin"):
            continue
        old = set(mine.get("permissions") or [])
        if all(p in old or (p in plugins.APP_OPERATIONS and f"{p.split(':')[0]}:key" in old) for p in shipped.get("permissions") or []):
            _write(os.path.join(where, "manifest.json"), shipped)
            done.append(pid)
    return done


def ensure_installed(data_dir, services):
    """DASH-586: Plex and Emby installed from Starboard (or added in Manage apps) show as media servers that are installed
    and not in use, with no second step in the catalogue. When a Plex or Emby app is in Manage apps, its built-in media
    server plug-in is added as a record (nothing runs), and made active once the app has its key, so it can be chosen.
    It is additive and idempotent: it never changes a state a person chose, only the one it made itself ("auto"), and it
    does not add a plug-in that was removed on purpose. Returns the ids it added or woke."""
    done = []
    for pid in ("plex", "emby"):
        svc = next((s for s in services or [] if isinstance(s, dict) and s.get("type") == pid and s.get("enabled", True) and s.get("url")), None)
        shipped = builtins().get(pid) if svc else None
        if not shipped:
            continue
        where = folder(data_dir, pid)
        has_key = bool(svc.get("api_key"))
        if not _read(os.path.join(where, "manifest.json")):
            try:
                if any(n.startswith(f"{pid}-") for n in os.listdir(os.path.join(root(data_dir), ".removed"))):
                    continue
            except OSError:
                pass
            install(data_dir, shipped, "", builtin=True, listed=False)
            st = _read(os.path.join(where, "state.json"), {}) or {}
            _write(os.path.join(where, "state.json"), {**st, "auto": True})
            if has_key:
                set_state(data_dir, pid, "enabled")
            done.append(pid)
        else:
            st = _read(os.path.join(where, "state.json"), {}) or {}
            if st.get("auto") and st.get("state") == "installed" and has_key:
                set_state(data_dir, pid, "enabled")
                done.append(pid)
    return done


_default_seen = set()
_default_lock = threading.Lock()


def ensure_default_once(data_dir, services):
    """ensure_default() once for each data folder and run, for the pages that already load this module: it is not asked
    at start-up (nothing is loaded for it until someone opens a page, DASH-565), and costs nothing after the first time."""
    with _default_lock:  # two pages asking together: the second waits for the first, and then finds it done
        if data_dir in _default_seen:
            return False
        try:
            added = ensure_default(data_dir, services)
            follow_builtins(data_dir)  # DASH-882: Live TV off the whole key
        except (OSError, ValueError) as e:  # a record only: never stops a page
            import logging
            logging.getLogger("starboard").warning("The Jellyfin media server plug-in was not added: %s", e)
            return False
        _default_seen.add(data_dir)
    if added:
        from . import logs
        logs.event("info", "plug-ins", "Jellyfin was added as the media server plug-in, with its settings as they were")
    return added


def _runs_nothing(data_dir, pid):
    return not (_read(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {}).get("containers")


def write_jellyfin(data_dir, pid, services):
    """Jellyfin's address and key for a plug-in that was allowed them (jellyfin:key), owner-only, as the plug-in's
    containers reach Jellyfin: an address on this computer goes through host.docker.internal."""
    m = _read(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {}
    if "jellyfin:key" not in (m.get("permissions") or []):
        if os.path.exists(os.path.join(folder(data_dir, pid), "jellyfin.json")):  # DASH-882: a key no longer allowed goes
            os.remove(os.path.join(folder(data_dir, pid), "jellyfin.json"))
        return False
    jf = next((s for s in services or [] if s.get("type") == "jellyfin" and s.get("url") and s.get("api_key")), None)
    url = re.sub(r"^(https?://)(127\.0\.0\.1|localhost)(?=[:/]|$)", r"\1host.docker.internal", (jf or {}).get("url", ""))
    _write(os.path.join(folder(data_dir, pid), "jellyfin.json"), {"url": url, "api_key": (jf or {}).get("api_key", "")})
    return bool(jf)


def _to_plugin(url):
    """An address on this computer as a plug-in's container reaches it."""
    return re.sub(r"^(https?://)(127\.0\.0\.1|localhost)(?=[:/]|$)", r"\1host.docker.internal", url or "")


def write_reelix(data_dir, pid, services):
    """Reelix's address and API key for a plug-in allowed them (reelix:key, API 1.6). The key is the one on
    Starboard's own Reelix entry. Removes the file when the plug-in is not allowed it."""
    where = folder(data_dir, pid)
    m = _read(os.path.join(where, "manifest.json"), {}) or {}
    if "reelix:key" not in (m.get("permissions") or []):
        if os.path.exists(os.path.join(where, "reelix.json")):
            os.remove(os.path.join(where, "reelix.json"))
        return False
    rx = next((s for s in services or [] if s.get("icon") == "reelix" and s.get("api_key")), None)
    from . import stack
    url = stack.reelix_url(data_dir) or (rx or {}).get("url", "")
    _write(os.path.join(where, "reelix.json"), {"url": _to_plugin(url), "api_key": (rx or {}).get("api_key", "")})
    return bool(rx)


def usenet_servers(services):
    """The news servers the Usenet app uses, as [{name, host, port, ssl, user, password, connections}]: NZBGet's own
    settings over its API, else SABnzbd's sabnzbd.ini through Docker. Active servers only, first priority first."""
    from . import services as svc
    nz = next((s for s in services or [] if s.get("type") == "nzbget" and s.get("url") and s.get("api_key")), None)
    out = []
    if nz:
        try:
            conf = {o.get("Name", ""): o.get("Value", "") for o in svc.nzbget(nz, "config") or []}
        except Exception:  # noqa: BLE001 - NZBGet not answering: no servers, said by the plug-in
            conf = {}
        n = 1
        while f"Server{n}.Host" in conf:
            g = lambda k, n=n: conf.get(f"Server{n}.{k}", "")  # noqa: E731
            if g("Host") and g("Active").lower() != "no":
                out.append({"name": g("Name") or g("Host"), "host": g("Host"), "port": int(g("Port") or 563),
                            "ssl": g("Encryption").lower() == "yes", "user": g("Username"), "password": g("Password"),
                            "connections": int(g("Connections") or 0), "level": int(g("Level") or 0)})
            n += 1
        out.sort(key=lambda s: s["level"])
    if not out and any(s.get("type") == "sabnzbd" for s in services or []):
        from . import usenet_move
        try:
            for s in usenet_move.parse_sab_servers(usenet_move.read_sab_ini() or ""):
                if s.get("host") and str(s.get("enable", "1")) != "0":
                    out.append({"name": s.get("displayname") or s["host"], "host": s["host"], "port": int(s.get("port") or 563),
                                "ssl": str(s.get("ssl", "1")) == "1", "user": s.get("username", ""), "password": s.get("password", ""),
                                "connections": int(s.get("connections") or 0), "level": int(s.get("priority") or 0)})
        except Exception:  # noqa: BLE001 - SABnzbd's file not readable here
            pass
    return out


def write_usenet(data_dir, pid, services):
    """The news servers for a plug-in allowed them (usenet:servers, API 1.6), owner-only on the computer. Removes
    the file when the plug-in is not allowed it."""
    where = folder(data_dir, pid)
    m = _read(os.path.join(where, "manifest.json"), {}) or {}
    if "usenet:servers" not in (m.get("permissions") or []):
        if os.path.exists(os.path.join(where, "usenet.json")):
            os.remove(os.path.join(where, "usenet.json"))
        return False
    servers = usenet_servers(services)
    _write(os.path.join(where, "usenet.json"), {"servers": servers})
    return bool(servers)


# App plug-ins (API 1.13, DASH-411) --------------------------------------------------------------------------------
# A generated secret for each {secret:name} in its env, made once and kept owner-only in secrets.json; a port on the
# home network for each published lan container, chosen once and kept in state.json; and the Compose file written
# again from both before each start, so Roll back and Update keep the same port and the same database password.

RESERVED_PORTS = {22, 53, 80, 443, 8095, 8096, 8920, 13378, 7700, 8080, 6789, 8989, 7878, 8686, 9696}  # Starboard, its apps and common ones
PORT_TAKEN = re.compile(r"port is already allocated|address already in use|bind: address", re.I)


def secrets_for(data_dir, pid, manifest):
    """{name: value} for every {secret:name} the plug-in uses: made once with the secrets module, kept owner-only."""
    import secrets as _secrets
    path = os.path.join(folder(data_dir, pid), "secrets.json")
    have = _read(path, {}) or {}
    wanted = plugins.secret_names(manifest)
    if any(n not in have for n in wanted):
        have.update({n: _secrets.token_hex(24) for n in wanted if n not in have})
        _write(path, have)
    return {n: have[n] for n in wanted}


def ports_in_use(skip_pid=None):
    """Ports on this computer that Docker containers publish (any Compose project), and those other plug-ins chose."""
    from . import containers
    out = set()
    try:
        for c in containers.docker("GET", "/containers/json?all=1") or []:
            if (c.get("Labels") or {}).get("com.docker.compose.project") == f"plugin-{skip_pid}":
                continue
            out |= {int(p["PublicPort"]) for p in c.get("Ports") or [] if p.get("PublicPort")}
    except Exception:  # noqa: BLE001 - no Docker here: the start itself says if the port is taken
        pass
    return out


def choose_ports(data_dir, pid, manifest, refused=()):
    """{container: port on the home network} for its published lan containers. The port chosen before is kept unless
    it was refused; otherwise the app's own port (host_port) if free, then the next free one above it."""
    path = os.path.join(folder(data_dir, pid), "state.json")
    st = _read(path, {}) or {}
    kept = dict(st.get("ports") or {})
    taken = set(RESERVED_PORTS) | ports_in_use(pid) | set(refused)
    for p in basics(data_dir):
        if p["id"] != pid:
            taken |= {int(v) for v in ((_read(os.path.join(folder(data_dir, p["id"]), "state.json"), {}) or {}).get("ports") or {}).values()}
    out = {}
    for name, _inner, preferred in plugins.published_lan(manifest):
        mine = kept.get(name)
        if isinstance(mine, int) and mine not in taken:
            out[name] = mine
            taken.add(mine)
            continue
        for port in [preferred, *range(preferred + 1, min(preferred + 200, 65535)), *range(20000, 20500)]:
            if 1024 <= port <= 65535 and port not in taken:
                out[name] = port
                taken.add(port)
                break
    if out != {k: v for k, v in kept.items() if k in out} or set(kept) - set(out):
        st["ports"] = out
        _write(path, st)
    return out


def home_ip():
    """The server's address on the home network, as other devices reach it (Starboard runs on the host's network).
    Connecting a UDP socket sends nothing. Empty when there is none."""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            ip = s.getsockname()[0]
    except OSError:
        return ""
    return "" if ip.startswith("127.") else ip


def write_compose(data_dir, pid, media_dir=None, refused=()):
    """Writes the plug-in's Compose file again with its ports, secrets and Jellyfin's details (API 1.13)."""
    where = folder(data_dir, pid)
    m = _read(os.path.join(where, "manifest.json"), {}) or {}
    st = _read(os.path.join(where, "state.json"), {}) or {}
    if not m.get("containers") or st.get("builtin"):
        return False
    extra = {"ports": choose_ports(data_dir, pid, m, refused), "secrets": secrets_for(data_dir, pid, m),
             "jellyfin": _read(os.path.join(where, "jellyfin.json"), {}) or {}, "home_ip": home_ip(), **base_extra(data_dir, m),
             # API 1.34 (DASH-865): {setting:<key>} in env, only for choice, number, switch and time settings
             "settings": {k: v for k, v in (_read(os.path.join(where, "settings.json"), {}) or {}).items()
                          if any(isinstance(st, dict) and st.get("key") == k and st.get("type") in plugins.SETTING_IN_ENV
                                 for st in m.get("settings") or [])}}
    try:
        with open(os.path.join(where, "compose.yaml"), encoding="utf-8") as f:
            has_socket = "STARBOARD_API_SOCKET" in f.read()
    except OSError:
        has_socket = False
    if not (extra["ports"] or extra["secrets"] or extra.get("jellyfin_metadata") or not has_socket
            or any(plugins.FILLED.search(str(v)) for c in m["containers"] for v in (c.get("env") or {}).values())):
        return False  # nothing of API 1.13 or 1.14: the Compose file written at install stays as it is
    # (one written before DASH-482 is written again, so the plug-in is told where its API socket is)
    media = media_dir or _media_dir_from(where)
    _write(os.path.join(where, "compose.yaml"), plugins.compose(m, host_path(data_dir, pid), media, None,
                                                                 media_owner(data_dir), extra), 0o644)
    return True


def mounts_metadata(manifest):
    """True when one of its containers mounts Jellyfin's metadata folder (API 1.14, DASH-432)."""
    return any(v in plugins.JELLYFIN_METADATA for c in manifest.get("containers") or [] if isinstance(c, dict)
               for v in c.get("volumes") or [])


def jellyfin_metadata_dir(data_dir):
    """Jellyfin's metadata folder on the computer (API 1.14, DASH-432), or None. In order: what Jellyfin's own
    container mounts at /metadata (new installs and moved ones, DASH-431); its config folder's data/metadata (an
    install not moved yet); the install's CONFIG_DIR/jellyfin-metadata."""
    from . import containers, stack
    try:
        mounts = (containers.docker("GET", "/containers/jellyfin/json") or {}).get("Mounts") or []
    except containers.DockerError:
        mounts = []
    for want, add in (("/metadata", ""), ("/config", "/data/metadata")):
        for mnt in mounts:
            src = str(mnt.get("Source") or "")
            if mnt.get("Destination") == want and src.startswith("/") and ".." not in src:
                return src.rstrip("/") + add
    cfg = str(stack.env_values(data_dir).get("CONFIG_DIR") or "").strip("'\"").rstrip("/")
    return f"{cfg}/jellyfin-metadata" if cfg.startswith("/") and ".." not in cfg else None


def handoff_kinds(manifest):
    """The hand-off kinds a plug-in sends or receives (API 1.25, DASH-620), from its volumes."""
    out = set()
    for c in (manifest or {}).get("containers") or []:
        for v in c.get("volumes") or [] if isinstance(c, dict) else []:
            m = re.match(plugins.HANDOFF, v) if isinstance(v, str) else None
            if m:
                out.add(m.group(1))
    return sorted(out)


def ensure_handoff(data_dir, manifest):
    """Makes data/handoff/<kind> for each kind a plug-in sends or receives. The mode is 0777 with no sticky bit, so any
    container user may add files and the receiver may remove them. Nothing else lives there."""
    base = os.path.normpath(os.path.join(data_dir, "handoff"))
    for kind in handoff_kinds(manifest):
        where = os.path.normpath(os.path.join(base, kind))
        if not re.fullmatch(r"[a-z][a-z0-9-]{1,29}", kind) or not where.startswith(base + os.sep):
            continue  # check() already refused anything else; this keeps a folder inside data/handoff whatever it is given
        os.makedirs(where, exist_ok=True)
        os.chmod(where, 0o777)  # nosec B103: see above; the folder holds only what plug-ins hand to each other


def base_extra(data_dir, manifest):
    """What every Compose file of this plug-in needs from the install, even before enable() (API 1.14): Jellyfin's
    metadata folder for a plug-in that mounts it. ValueError in plain words when that folder is not found."""
    ensure_handoff(data_dir, manifest)
    if not mounts_metadata(manifest):
        return {}
    where = jellyfin_metadata_dir(data_dir)
    if not where:
        raise ValueError("Starboard could not find Jellyfin's metadata folder. Install Jellyfin with Install apps first")
    return {"jellyfin_metadata": where}


def _media_dir_from(where):
    """The media folder, by the rule the plug-in routes use: the install's DATA_DIR plus /media."""
    from . import stack
    data_dir = os.path.dirname(os.path.dirname(where))
    media = (stack.env_values(data_dir).get("DATA_DIR") or "").rstrip("/")
    return f"{media}/media" if media else "/nonexistent-media-folder"


def web_pages(data_dir, pid, manifest=None, st=None):
    """[{container, port, label}] for its pages on the home network (API 1.13), once it has a port."""
    where = folder(data_dir, pid)
    m = manifest or _read_kept(os.path.join(where, "manifest.json"), {}) or {}
    st = st if st is not None else _read_kept(os.path.join(where, "state.json"), {}) or {}
    ports = st.get("ports") or {}
    return [{"container": name, "port": ports[name], "label": f"Open {m.get('name', pid)}"}
            for name, _inner, _pref in plugins.published_lan(m) if isinstance(ports.get(name), int)]


PLUGIN_GROUP = "Plug-ins"


def _port_of(url):
    m = re.match(r"^https?://[^/:]+:(\d{1,5})(?:/|$)", str(url or ""))
    return int(m.group(1)) if m else None


def plugin_apps(data_dir, services):
    """DASH-771: the apps an enabled plug-in opens on the home network, for the Apps page, with no write to config.json.
    One row for each published lan container that has its port, in the shape of an app of type link, with `plugin` set
    so the page offers Manage plug-in in place of Edit. A port already used by an app in `services` is left out (the
    owner added that app by hand). Reads only each enabled plug-in's two small files, so it costs nothing at idle."""
    taken = {p for s in services for p in (_port_of(s.get("url")), _port_of(s.get("link"))) if p}
    ids = {s.get("id") for s in services}
    out = []
    try:
        names = sorted(os.listdir(root(data_dir)))
    except OSError:
        return out
    for pid in names:
        if not re.match(plugins.ID, pid):
            continue
        where = folder(data_dir, pid)
        st = _read(os.path.join(where, "state.json"), {}) or {}
        if st.get("state") != "enabled" or not isinstance(st.get("ports"), dict) or not st["ports"]:
            continue
        m = _read(os.path.join(where, "manifest.json"), {}) or {}
        pages = web_pages(data_dir, pid, m, st)
        for page in pages:
            port = page["port"]
            sid = f"plugin-{pid}" if len(pages) == 1 else f"plugin-{pid}-{page['container']}"
            if port in taken or sid in ids or not re.fullmatch(r"[a-z0-9-]{1,80}", sid):
                continue
            name = str(m.get("name") or pid)[:60]
            if len(pages) > 1:
                name = f"{name} ({page['container']})"[:60]
            about = re.split(r"(?<=[.!?])\s", str(m.get("description") or "").strip(), maxsplit=1)[0][:200]
            logo = logo_info(data_dir, pid, m)
            out.append({"id": sid, "name": name, "type": "link", "enabled": True, "background": False, "group": PLUGIN_GROUP,
                        "description": about, "url": f"http://127.0.0.1:{port}", "link": f"http://127.0.0.1:{port}",
                        "plugin": pid, "logo_url": (logo or {}).get("url", "")})
    return out


def listing_state(data_dir, pid):
    """Its saved state: installed, enabled, disabled or failed."""
    return (_read(os.path.join(folder(data_dir, pid), "state.json"), {}) or {}).get("state", "")


def activate_after_install(data_dir, pid, services=None):
    """Turns on a plug-in just installed (owner, 19 November 2026: "When you install a plugin - it should automatically
    turn on. Keep the option in state."). One that needs setting up first, or does not suit this Starboard, stays as
    it is and its page says why. Returns what happened, in words for the page: never raises, as the install is done."""
    from . import plugin_life
    try:
        plugin_life.can_enable(data_dir, pid)
    except ValueError as e:
        return str(e)
    # An app plug-in that can bring in the same app from the main install, such as Tdarr, waits while that app is on
    # this computer: Bring in only copies into an inactive plug-in, and a plug-in started first would begin empty.
    try:
        a = adopt_info(_read(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {})
    except ValueError:
        a = None
    if a:
        from . import containers
        try:
            containers.docker("GET", f"/containers/{a['app']}/json")
            return (f"Not turned on yet: {a['name']} is already on this computer. Bring in the {a['name']} you "
                    f"already have first, then select Turn on")
        except Exception:  # noqa: BLE001  no such app here, or Docker cannot say: a new app starts as usual
            pass
    try:
        enable(data_dir, pid, services=services)
    except Exception as e:  # noqa: BLE001  installed either way: Turn on on its page tries again
        return f"It did not start: {str(e)[:200]}. Select Turn on on its page to try again"
    return ""


def enable(data_dir, pid, helper=None, services=None):
    from . import plugin_life
    plugin_life.can_enable(data_dir, pid)  # set up first, and only on a Starboard it was made for (DASH-330)
    if _runs_nothing(data_dir, pid):  # only styles: nothing to start (DASH-284)
        set_state(data_dir, pid, "enabled")
        api_v1.audit(data_dir, "plugin_enabled", plugin=pid)
        return
    new_key(data_dir, pid)  # a new key each time it starts or updates (DASH-603)
    write_jellyfin(data_dir, pid, services)
    write_reelix(data_dir, pid, services)
    write_usenet(data_dir, pid, services)
    where = folder(data_dir, pid)
    if helper is None:  # API 1.15 (DASH-414): a zip plug-in whose image has gone is built again from its kept zip
        from . import plugin_zip
        try:
            plugin_zip.ensure_images(data_dir, pid)
        except (ValueError, OSError) as e:
            set_state(data_dir, pid, "failed", str(e))
            raise ValueError(f"It did not start: {e}") from None
    share(where)  # also after Roll back, which moves files rather than writing them
    from . import plugin_socket
    plugin_socket.serve(data_dir, pid)  # DASH-482: its API socket, there before its containers start
    write_compose(data_dir, pid)  # API 1.13: its port, secrets and Jellyfin's details, as they are now
    ok, text = _compose_run(data_dir, pid, "up -d --remove-orphans", helper)
    refused = []
    while not ok and PORT_TAKEN.search(text or "") and len(refused) < 3:
        # Something outside Docker, or started since, holds the port: choose the next one and try again.
        now = (_read(os.path.join(where, "state.json"), {}) or {}).get("ports") or {}
        refused += [p for p in now.values() if str(p) in text] or list(now.values())
        if not write_compose(data_dir, pid, refused=refused):
            break
        ok, text = _compose_run(data_dir, pid, "up -d --remove-orphans", helper)
    if ok and any(isinstance(c, dict) and c.get("publish") for c in (_read(os.path.join(where, "manifest.json"), {}) or {}).get("containers") or []):
        set_state(data_dir, pid, "enabled")  # counted as active before its port goes on Gluetun
        from . import stack
        stack.publish_plugin_ports(data_dir)
    st = _read(os.path.join(where, "state.json"), {}) or {}
    if st.pop("resting", None) is not None:  # up -d started every container, resting ones too (DASH-357)
        _write(os.path.join(where, "state.json"), st)
    set_state(data_dir, pid, "enabled" if ok else "failed", "" if ok else text[-300:])
    api_v1.audit(data_dir, "plugin_enabled" if ok else "plugin_failed", plugin=pid)
    if not ok:
        raise ValueError(f"It did not start: {text.strip()[-200:]}")
    if services is not None:  # API 1.15 (DASH-430): its Jellyfin libraries, real-time monitoring as it wants
        from . import plugin_libraries
        plugin_libraries.ensure(data_dir, pid, services)


def dependents(data_dir, pid):
    """The added plug-ins that are on and need this one (API 1.21, DASH-589: needs_plugins in their manifest): [{id, name}]."""
    out = []
    for p in basics(data_dir):
        if p["id"] == pid or p.get("state") != "enabled":
            continue
        m = _read_kept(os.path.join(folder(data_dir, p["id"]), "manifest.json"), {}) or {}
        from . import plugin_requires
        if any(n == pid for n, _ in plugin_requires.needs_of(m)):
            out.append({"id": p["id"], "name": p.get("name") or p["id"]})
    return out


def _manifest_of(data_dir):
    return lambda pid: _read_kept(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {}


def installed_map(data_dir):
    """{id: {name, version, state}} for every added plug-in, on or off (API 1.41, DASH-997)."""
    return {p["id"]: {"name": p.get("name") or p["id"], "version": p.get("version") or "", "state": p.get("state")} for p in basics(data_dir)}


def requirement_plan(data_dir, config, manifest, opener=None):
    """What installing `manifest` needs first (API 1.41, DASH-997): see plugin_requires.plan. The required plug-ins come from the
    catalogues, each manifest fetched and checked by its SHA-256, so what is shown is what is installed."""
    from . import plugin_requires
    if not plugin_requires.needs_of(manifest):
        return {"install": [], "have": [], "problems": [], "sentence": ""}
    _, items = catalogue(config, opener=opener)
    listed = {e["id"]: e for e in items if e.get("manifest") and e.get("published", True)}
    fetched = {}

    def fetch(pid):
        if pid not in fetched:
            e = listed[pid]
            fetched[pid] = fetch_manifest(e["manifest"], opener=opener, sha256=e.get("sha256", ""))
        return fetched[pid]
    out = plugin_requires.plan(manifest, installed_map(data_dir), listed, fetch)
    out["manifests"] = fetched
    out["sentence"] = plugin_requires.sentence(out)
    return out


def requirement_list(data_dir, manifest):
    """The plug-in page's line (API 1.41): [{id, name, range, words, state, ok}] for each plug-in a manifest needs."""
    from . import plugin_requires
    needs = plugin_requires.needs_of(manifest)
    if not needs:
        return []
    have = installed_map(data_dir)
    out = []
    for pid, rng in needs:
        h = have.get(pid)
        out.append({"id": pid, "name": (h or {}).get("name") or pid, "range": rng, "words": plugin_requires.words_for_range(rng) if rng else "",
                    "added": bool(h), "state": (h or {}).get("state"), "version": (h or {}).get("version"),
                    "ok": bool(h) and plugin_requires.fits(h["version"], rng)})
    return out


def removal_blockers(data_dir, pid):
    """The added plug-ins, on or off, that need this one: [{id, name}]. A plug-in that is needed cannot be removed (API 1.41)."""
    from . import plugin_requires
    return plugin_requires.removal_blockers(data_dir, pid, _manifest_of(data_dir), basics(data_dir))


def update_problems(data_dir, new_manifest):
    """What an update to `new_manifest` would break, in words; [] when every requirement still holds (API 1.41)."""
    from . import plugin_requires
    return plugin_requires.update_problems(new_manifest, installed_map(data_dir), _manifest_of(data_dir), basics(data_dir))


def switching_off(data_dir, pid, incoming):
    """True when `incoming` (a settings save) turns the plug-in's own on and off switch (the manifest's `switch`, API 1.21) from on
    to off. A plug-in with no switch, or a save that does not touch it, is never switching off."""
    m = _read_kept(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {}
    key = m.get("switch")
    if not key or key not in (incoming or {}):
        return False
    now = (_read(os.path.join(folder(data_dir, pid), "settings.json"), {}) or {}).get(key)
    if now is None:
        now = next((x.get("default") for x in m.get("settings") or [] if x.get("key") == key), False)
    return bool(now) and not bool(incoming[key])


def dependents_words(name, deps, what):
    """The plain-English warning before something that other plug-ins need is turned off."""
    names = [d["name"] for d in deps]
    listed = ", ".join(names[:-1]) + (" and " if len(names) > 1 else "") + names[-1]
    return (f"{listed} {'need' if len(names) > 1 else 'needs'} {name}. If you {what}, {'they' if len(names) > 1 else 'it'} will be turned off too, "
            "and nothing is deleted. Continue?")


def disable(data_dir, pid, helper=None):
    if _runs_nothing(data_dir, pid):
        set_state(data_dir, pid, "disabled")
        api_v1.audit(data_dir, "plugin_disabled", plugin=pid)
        return
    ok, text = _compose_run(data_dir, pid, "stop", helper)
    from . import plugin_socket
    plugin_socket.stop(pid)
    set_state(data_dir, pid, "disabled", "" if ok else text[-300:])
    api_v1.audit(data_dir, "plugin_disabled", plugin=pid)


def apps_links(data_dir, pid, services, manifest=None, st=None):
    """The Apps page entries that belong to an app plug-in (DASH-427): one for its own containers (plugin-<id>-...,
    as Search for new apps adds it), one at the port Starboard gave its web page on this computer, and the app it
    adopted (API 1.13), whose entry the plug-in took over. Never an entry for anything else."""
    where = folder(data_dir, pid)
    m = manifest if manifest is not None else _read_kept(os.path.join(where, "manifest.json"), {}) or {}
    st = st if st is not None else _read_kept(os.path.join(where, "state.json"), {}) or {}
    if not m.get("containers"):
        return []
    ports = {int(p) for p in (st.get("ports") or {}).values() if isinstance(p, int)}
    adopted = (m.get("adopt") or {}).get("app") if isinstance(m.get("adopt"), dict) else None
    out = []
    for s in services or []:
        container = str(s.get("container") or "")
        u = urllib.parse.urlsplit(str(s.get("url") or ""))
        try:
            port = u.port
        except ValueError:
            port = None
        local = u.hostname in ("127.0.0.1", "localhost", "::1", "host.docker.internal")
        if (container.startswith(f"plugin-{pid}-") or (local and port in ports)
                or (adopted and (container == adopted or (st.get("adopted") and not container and s.get("icon") == adopted and local)))):
            out.append(s)
    return out


def uninstall(data_dir, pid, helper=None, to_holding=False, config=None):
    """Stops and removes its containers, revokes its key, and moves its folder aside (never deleted). With
    `to_holding` (API 1.13, DASH-411), the folder goes on to the holding folder in System, Clean up, from where it
    can be put back or deleted for good by the person. With `config`, an app plug-in's entry on the Apps page goes
    too (DASH-427: Tdarr stayed on Apps after it was uninstalled, 14 November 2026); its names are in the audit."""
    where = folder(data_dir, pid)
    st = _read(os.path.join(where, "state.json"), {})
    from . import plugin_tasks
    plugin_tasks.forget(pid)  # API 1.32: its tasks and their results go with it
    from . import plugin_app_ops
    plugin_app_ops.forget(pid)  # API 1.33: its rate buckets and waiting reviews go with it
    if config is not None:
        gone = []
        for s in apps_links(data_dir, pid, config.data.get("services") or []):
            if config.remove_service(s["id"]):
                gone.append(s.get("name") or s["id"])
        if gone:
            api_v1.audit(data_dir, "plugin_apps_link_removed", plugin=pid, apps=", ".join(gone)[:200])
    try:
        if not _runs_nothing(data_dir, pid):
            _compose_run(data_dir, pid, "down", helper)
    except Exception:  # Docker may be unreachable; the folder still moves and the key still goes
        pass
    from . import plugin_socket
    plugin_socket.stop(pid)
    if st.get("key_id"):
        api_v1.revoke_key(data_dir, st["key_id"])
    aside = os.path.join(root(data_dir), ".removed")
    os.makedirs(aside, mode=0o700, exist_ok=True)
    target = os.path.join(aside, f"{pid}-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}")
    shutil.move(where, target)
    api_v1.audit(data_dir, "plugin_removed", plugin=pid)
    if to_holding:
        from . import cleanup
        try:
            cleanup.hold(data_dir, [cleanup._id(target)])
            return os.path.join(data_dir, cleanup.HOLDING)
        except ValueError:
            pass  # on another disk: it stays in data/plugins/.removed, which Clean up lists
    return target


def refresh_builtins(data_dir, media_dir, services, helper=None, host=None):
    """At each start: a built-in plug-in follows Starboard's own update. Its manifest and Compose file are written
    again from the copy inside Starboard, and an active one is started again, so it runs the new image with the new
    settings. One left failed is tried again too (DASH-449): failed means someone turned it on and it did not start,
    for example because its helper image had been tidied away, so it is never left off for good while its container
    may run. Returns the names started again; a problem is left in the plug-in's own state, never raised."""
    done = []
    shipped = builtins()
    for p in basics(data_dir):
        if not p.get("builtin") or p["id"] not in shipped:
            continue
        pid, manifest = p["id"], shipped[p["id"]]
        where = folder(data_dir, pid)
        if not manifest.get("containers"):
            continue  # a media server built into Starboard runs nothing; ensure_default() keeps its manifest current
        try:
            text = plugins.compose(manifest, host_path(data_dir, pid), media_dir, host or host_for_builtin(),
                                   media_owner(data_dir), None)
        except ValueError as e:
            set_state(data_dir, pid, p["state"], str(e))
            continue
        _write(os.path.join(where, "manifest.json"), manifest)
        _write(os.path.join(where, "compose.yaml"), text, 0o644)
        keep_logo(data_dir, pid, fetch_logo(manifest, "builtin")[0])  # API 1.14: its logo follows Starboard's copy
        if p["state"] in ("enabled", "failed"):
            try:
                enable(data_dir, pid, helper=helper, services=services)
                done.append(p["name"])
            except ValueError:
                pass  # enable() has recorded why, for its section in Settings, Plug-ins
    return done


def upgrade_all(data_dir, services, helper=None):
    """At each start: every plug-in's files are written again as they are now (Reelix's key and the news servers, API 1.6)
    and shared into run/, where its containers read them. The rewriting of Compose files from before DASH-357 is gone
    (DASH-596): any version since 0.17.0 has done it at every start."""
    for p in basics(data_dir):
        where = folder(data_dir, p["id"])
        try:
            if p["state"] == "enabled":
                write_reelix(data_dir, p["id"], services)
                write_usenet(data_dir, p["id"], services)
            share(where)
        except OSError as e:
            set_state(data_dir, p["id"], p["state"], f"Its files could not be shared: {e}")


def stop_all(data_dir, helper=None, keep=()):
    """The kill switch (PS11): every enabled plug-in stopped, except the ones named in `keep` (the media server in use,
    which is not a container and stays until another is chosen, DASH-565)."""
    stopped = []
    for p in basics(data_dir):
        if p["state"] == "enabled" and p["id"] not in keep:
            disable(data_dir, p["id"], helper)
            stopped.append(p["name"])
    return stopped


# Settings -----------------------------------------------------------------------------------------------------

def public_settings(data_dir, pid, manifest=None):
    """Its settings for the page: secrets as set or not set, never their values (P7)."""
    m = manifest or _read_kept(os.path.join(folder(data_dir, pid), "manifest.json"), {})
    values = _read_kept(os.path.join(folder(data_dir, pid), "settings.json"), {})
    from . import plugin_forms
    on_form = plugin_forms.uses_schema(m)  # API 1.32: these are drawn by the shared settings form, not here
    out = []
    for s in m.get("settings") or []:
        v = values.get(s["key"])
        shown = v
        if v is None and s.get("type") == "schedule" and not plugins.schedule_problem(s.get("default")):
            shown = s["default"]  # the schedule the job really uses until one is saved (plugin_life.schedule_of), not a guess in the page
        if v is None and s.get("type") == "time" and isinstance(s.get("default"), str) and re.match(plugins.TIME, s["default"]):
            shown = s["default"]  # API 1.24: the time the plug-in uses until one is saved
        out.append({**{k: s[k] for k in ("key", "label", "type", "hint", "min", "max", "unit", "required", "group") if k in s},
                    **({"choices": [{"value": v, "label": w} for v, w in plugins.choices(s)]} if s["type"] == "choice"
                       else {"choices": s["choices"]} if "choices" in s else {}),
                    "value": (None if s["type"] == "secret" else shown), "set": v not in (None, ""),
                    # DASH-704: the page shows Default or Changed and a Reset named for the field (never for a secret)
                    **({"default": s["default"]} if "default" in s and s["type"] != "secret" else {}),
                    **({"form": True} if on_form and plugin_forms.on_form(m, s) else {})})
    return out


def old_route_only(data_dir, pid, incoming):
    """API 1.32 (DASH-858): a plug-in whose settings are on the shared form saves them there, where every secret and
    address needs the password. This route keeps only its schedule settings and its on and off switch."""
    from . import plugin_forms
    m = _read_kept(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {}
    if not plugin_forms.uses_schema(m):
        return
    spec = {s.get("key"): s for s in m.get("settings") or [] if isinstance(s, dict)}
    for key in incoming or {}:
        if plugin_forms.on_form(m, spec.get(key)):
            raise ValueError(f"{spec[key].get('label', key)} is saved on its settings form")


def save_settings(data_dir, pid, incoming):
    m = _read(os.path.join(folder(data_dir, pid), "manifest.json"))
    if not m:
        raise LookupError("No plug-in with that id")
    path = os.path.join(folder(data_dir, pid), "settings.json")
    values = _read(path, {})
    spec = {s["key"]: s for s in m.get("settings") or []}
    for key, v in (incoming or {}).items():
        s = spec.get(key)
        if not s or s["type"] == "custom":
            raise ValueError(f"{key} is not one of {m['name']}'s settings")
        t = s["type"]
        if t == "switch":
            v = bool(v)
        elif t == "number":
            if not isinstance(v, (int, float)) or isinstance(v, bool) or v < s.get("min", float("-inf")) or v > s.get("max", float("inf")):
                raise ValueError(f"{s['label']}: give a number from {s.get('min', '')} to {s.get('max', '')}".replace("from  to ", ""))
        elif t == "choice":
            if v not in [value for value, _ in plugins.choices(s)]:
                raise ValueError(f"{s['label']}: choose one from the list")
        elif t == "address":
            from . import outside
            outside.check_url(v)
        elif t == "secret":
            if v in (None, ""):
                continue  # empty keeps the one there is
            from . import plugin_app_ops
            if key in plugin_app_ops.sealed_settings(pid):  # API 1.36 (DASH-886): only on the form, behind the gate
                raise ValueError(f"{s['label']}: give it on the plug-in's settings form, with your Starboard password")
            v = str(v)[:2000]
        elif t in ("text", "folder"):
            v = str(v)[:500]
            if t == "folder":
                from .plugins import media_mounts
                inside = media_mounts(m)
                v = v.rstrip("/") or "/"
                if ".." in v.split("/") or not any(v == top or v.startswith(top + "/") for top in inside):
                    raise ValueError(f"{s['label']}: choose a folder inside {', '.join(inside) or 'the media folder'}")
        elif t == "time":  # API 1.24 (DASH-572): one time of day, such as 22:00
            if not isinstance(v, str) or not re.match(plugins.TIME, v):
                raise ValueError(f"{s['label']}: give a time such as 22:00")
        elif t == "schedule":  # API 1.14 (DASH-432): every day, week or month at a time, checked before it is kept
            problem = plugins.schedule_problem(v)
            if problem:
                raise ValueError(f"{s['label']}: {problem}")
            v = plugins.schedule_clean(v)
        elif t == "list":
            if not isinstance(v, list):
                raise ValueError(f"{s['label']}: give a list")
            v = [str(x)[:500] for x in v][:200]
        values[key] = v
    _write(path, values)
    api_v1.audit(data_dir, "plugin_settings", plugin=pid, keys=sorted(incoming or {}))
    from . import plugin_life
    if not plugin_life.missing_settings(m, values):
        plugin_life.mark_set_up(data_dir, pid)
    return public_settings(data_dir, pid, m)


# Adopt (API 1.13, DASH-411) ------------------------------------------------------------------------------------
# An app plug-in may take over the same app from the main install, such as Tdarr: Starboard copies the folders the
# manifest names from the app's own folders into the plug-in's data folder, so its settings and history carry over.
# Copied, never moved or deleted: the app's folders are mounted read only for the copy. With "stop", the app is
# stopped first (not removed), so its files are copied whole and its port is free for the plug-in.

def adopt_info(manifest):
    a = manifest.get("adopt")
    return {"app": a["app"], "name": a["name"]} if isinstance(a, dict) and a.get("app") and a.get("name") else None


def _adopt_sources(manifest):
    """[(path in the app, host folder, folder in the plug-in)] from the app's container, through Docker."""
    from . import containers
    a = manifest["adopt"]
    try:
        info = containers.docker("GET", f"/containers/{a['app']}/json")
    except containers.DockerError:
        raise LookupError(f"Starboard found no {a['name']} on this computer (no container called {a['app']})") from None
    mounts = {m.get("Destination"): m for m in info.get("Mounts") or []}
    out = []
    for inside, to in a["copy"].items():
        m = mounts.get(inside)
        if not m:
            continue
        if m.get("Type") != "bind" or not str(m.get("Source", "")).startswith("/"):
            raise ValueError(f"{a['name']} keeps {inside} in a Docker volume, which Starboard cannot copy. Copy it by hand")
        out.append((inside, m["Source"], to))
    if not out:
        raise LookupError(f"{a['name']} has none of the folders this plug-in copies")
    return out, info


def adopt_preview(data_dir, pid):
    m = _read(os.path.join(folder(data_dir, pid), "manifest.json"), {}) or {}
    if not adopt_info(m):
        raise LookupError("This plug-in cannot take over an app")
    try:
        found, info = _adopt_sources(m)
    except LookupError as e:
        return {"found": False, "said": str(e)}
    running = bool((info.get("State") or {}).get("Running"))
    return {"found": True, "running": running, "stops": bool(m["adopt"].get("stop")) and running,
            "folders": [{"from": src, "inside": inside, "to": f"data/{m['adopt']['into']}/{to}"} for inside, src, to in found]}


def adopt(data_dir, pid, helper=None):
    """Copies the app's folders into the plug-in. The plug-in must be inactive. Returns what was done, in words."""
    from . import containers
    where = folder(data_dir, pid)
    m = _read(os.path.join(where, "manifest.json"), {}) or {}
    st = _read(os.path.join(where, "state.json"), {}) or {}
    a = m.get("adopt")
    if not adopt_info(m):
        raise LookupError("This plug-in cannot take over an app")
    if st.get("state") == "enabled":
        raise ValueError(f"Turn off {m['name']} first, so nothing writes to its folder while the copy is made")
    found, info = _adopt_sources(m)
    stopped = False
    if a.get("stop") and (info.get("State") or {}).get("Running"):
        try:
            containers.docker("POST", f"/containers/{a['app']}/stop?t=60", timeout=90)
            stopped = True
        except containers.DockerError as e:
            raise ValueError(f"Starboard could not stop {a['name']} for the copy: {e}") from None
    into = next(c for c in m["containers"] if c.get("name") == a["into"])
    user = into.get("user") or "10001:10001"
    user = media_owner(data_dir) if user == "media" else user  # API 1.12: Tdarr runs as the media folder's owner
    q = containers._quote
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    lines = []
    for _inside, src, to in found:
        dst = q(f"data/{a['into']}/{to}")
        # Anything the plug-in made there itself is put beside, not deleted.
        lines.append(f"if [ -d {dst} ] && [ -n \"$(ls -A {dst} 2>/dev/null)\" ]; then mv {dst} {q('data/' + a['into'] + '/' + to + '.before-copy-' + stamp)}; fi")
        lines.append(f"mkdir -p {dst} && cp -a {q(src)}/. {dst}/ && chown -R {user} {dst}")
    script = "set -e; " + "; ".join(lines) + f"; du -sm {q('data/' + a['into'])} | cut -f1"
    binds = [f"{src}:{src}:ro" for _inside, src, _to in found]
    run = helper or containers._helper
    try:
        code, text = run(host_path(data_dir, pid), script, binds) if helper is None else run(host_path(data_dir, pid), script)
    except containers.DockerError as e:
        raise ValueError(f"Starboard cannot reach Docker ({e})") from None
    if code != 0:
        raise ValueError(f"The copy did not finish: {text.strip()[-200:]}. Your {a['name']} was not changed")
    size = (text.strip().split() or ["0"])[-1]
    st = _read(os.path.join(where, "state.json"), {}) or {}
    st["adopted"] = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "app": a["app"],
                     "folders": [src for _i, src, _t in found], "stopped": stopped}
    _write(os.path.join(where, "state.json"), st)
    api_v1.audit(data_dir, "plugin_adopted", plugin=pid, app=a["app"])
    return (f"Copied {a['name']}'s {', '.join(t for _i, _s, t in found)} folders into {m['name']} (about {size} MB). "
            + (f"Your {a['name']} is stopped, not removed. " if stopped else f"Your {a['name']} was not changed. ")
            + f"Turn on {m['name']} and check it has your settings, then remove {a['name']} from the main install "
            f"in Settings, Install apps. Its own folders stay where they are until you move them.")
