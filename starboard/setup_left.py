"""What is left to set up (DASH-185): a short checklist on the first screen and at the end of both set-ups, like
Reelix's own. Each item says what it is for, links to the Starboard place that does it, and goes once done; the
list goes once everything is done. Worked out only when a page asks, and kept for 5 minutes (lightweight rule).

Where each answer comes from: Reelix's own health checks (sites to search, download apps), read with Starboard's
manager key; the Usenet app's own settings (a news server); Starboard's dashboard (Jellyfin and Audiobookshelf
with their keys); and what Starboard's set-up did, kept in data/stack/setup-state.json (the TMDB key, media servers
connected to Reelix, radio), because Reelix shows those only to its admin."""
import json
import os
import threading
import time

from . import services, stack

STATE_FILE = "setup-state.json"
KEEP = 300
_cache = {}
_lock = threading.Lock()


def record(data_dir, **values):
    """Notes what the set-up or Settings did (tmdb, media_servers, radio), for the checklist."""
    path = os.path.join(stack.folder(data_dir), STATE_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            current = json.load(f)
    except (OSError, ValueError):
        current = {}
    if all(current.get(k) == v for k, v in values.items()):
        return  # already noted: opening Basics each time writes nothing
    current.update(values)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(current, f)
    forget()


def recorded(data_dir):
    try:
        with open(os.path.join(stack.folder(data_dir), STATE_FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def forget():
    with _lock:
        _cache.clear()


def _reelix_health(svcs):
    """Reelix's health checks, read with the manager key (Reelix answers 503 with the same list when one is an
    error); None when Reelix is not on the dashboard or does not answer."""
    import urllib.error
    import urllib.request
    reelix = next((s for s in svcs if s.get("icon") == "reelix" and s["type"] == "link" and s.get("api_key")), None)
    if not reelix:
        return None
    req = urllib.request.Request(reelix["url"].rstrip("/") + "/api/v1/system/health",
                                 headers={"X-Api-Key": reelix["api_key"], "Accept": "application/json", "User-Agent": "Starboard"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:  # Reelix's address from Starboard's own set-up  # nosec B310
            raw = r.read(200000)
    except urllib.error.HTTPError as e:
        if e.code != 503:
            return None
        raw = e.read(200000)
    except (urllib.error.URLError, OSError):
        return None
    try:
        body = json.loads(raw)
    except ValueError:
        return None
    return body.get("checks") or [] if isinstance(body, dict) else None


def _usenet_server(svcs):
    """True when the Usenet app has a news server, False when not, None when there is no Usenet app to ask."""
    for s in svcs:
        if not (s.get("enabled", True) and s.get("api_key")):
            continue
        try:
            if s["type"] == "nzbget":
                cfg = {o.get("Name"): o.get("Value") for o in services.nzbget(s, "config") or []}
                return any(v for k, v in cfg.items() if k.startswith("Server") and k.endswith(".Host"))
            if s["type"] == "sabnzbd":
                return bool((services.sab(s, "get_config", section="servers").get("config") or {}).get("servers"))
        except services.ServiceError:
            return None
    return None


def items(cfg, data_dir):
    """[{key, title, why, href, done}] for what applies to this install; done ones are kept so pages can count, and
    one whose app could not be asked is left out."""
    keys = set(stack.chosen_keys(data_dir) or [])
    if not keys:
        return []
    svcs = cfg.data["services"]
    state = recorded(data_dir)
    groups = set(stack.chosen_groups(data_dir) or [])
    has = lambda kind: any(s["type"] == kind and s.get("api_key") for s in svcs)  # noqa: E731
    out = []
    if "reelix" in keys:
        health = _reelix_health(svcs)
        msgs = {c.get("source"): c.get("message", "") for c in health or [] if c.get("level") in ("warning", "error")}
        out.append({"key": "sites", "title": "Add a site to search", "why": "Reelix needs at least one site to find releases.",
                    "href": "/settings-indexers.html#rx-indexers-h", "done": None if health is None else "No indexers" not in msgs.get("indexers", "")})
        out.append({"key": "download", "title": "Connect a download app", "why": "Reelix hands what it finds to a download app.",
                    "href": "/settings-download-apps.html#rx-downloadclients-h",
                    "done": None if health is None else "No download clients" not in msgs.get("download_clients", "")})
        out.append({"key": "tmdb", "title": "Add a TMDB key", "why": "Reelix finds films and series far better with a free TMDB key.",
                    "href": "/settings-quality.html#rx-basics-h", "done": bool(state.get("tmdb"))})
    if "reelix" in keys:  # DASH-186: media already on disk that Reelix does not know yet
        from . import media_import
        for tab, words in (("films", "films"), ("tv", "series"), ("audiobooks", "audiobooks"), ("books", "books"), ("music", "music")):
            try:
                waiting = sum(f["waiting"] for f in media_import.folders(cfg, tab))
            except media_import.ImportError_:
                continue
            if waiting:
                out.append({"key": f"import-{tab}", "title": f"Bring in {words} already on disk",
                            "why": f"{waiting} {'folder is' if waiting == 1 else 'folders are'} not in your library yet.",
                            "href": f"/library-{tab}.html#lib-import", "done": False})
    if "reelix" in keys:  # DASH-455: media from other disks, shares or folders, copied in; optional, so Ignore stays
        from . import bring_in
        job = bring_in.status(data_dir).get("state")
        tried = os.path.exists(os.path.join(data_dir, bring_in.STATE, "job.json.last"))
        out.append({"key": "bring-in", "title": "Bring in media you already have",
                    "why": "Copy films, series, music and books from another disk, folder or network share, named so they match.",
                    "href": "/bring-in.html", "done": job == "done" or tried, "optional": True})
    if "reelix" in keys and "audiobookshelf" in keys:  # radio shows already on disk (10 November 2026)
        from . import radio_import
        try:
            radio = radio_import.status(cfg)
        except (ValueError, OSError):
            radio = None
        if radio or "radio" in groups:
            out.append({"key": "radio", "title": "Point Reelix's radio at Audiobookshelf",
                        "why": "Radio shows then play in Audiobookshelf, and the ones you have come in.",
                        "href": "/settings-radio.html#rx-radio-h",
                        "done": radio["connected"] if radio else bool(state.get("radio"))})
        if radio and radio["connected"] and radio["waiting"]:
            out.append({"key": "import-radio", "title": "Bring in radio shows already on disk",
                        "why": f"{radio['waiting']} {'show is' if radio['waiting'] == 1 else 'shows are'} not in your library yet.",
                        "href": "/library-radio.html#lib-import", "done": False})
    if "tdarr" in keys:  # DASH-306: Tdarr's choices are in Starboard now, not a guided step in Tdarr's own page
        out.append({"key": "tdarr", "title": "Choose what Tdarr converts", "why": "Starboard sets up Tdarr's libraries and when it works.",
                    "href": "/settings-tdarr.html#td-choices-h", "done": bool(state.get("tdarr"))})
    if "dispatcharr" in keys:  # DASH-228: Dispatcharr is set up from Starboard now, not a guided step in its own page
        out.append({"key": "dispatcharr", "title": "Add your IPTV source to Dispatcharr",
                    "why": "Starboard adds your playlist and guide, and adds Dispatcharr to Jellyfin as a tuner.",
                    "href": "/settings-dispatcharr.html#dp-source-h", "done": bool(state.get("dispatcharr")) or "dispatcharr" in (state.get("guided_done") or [])})  # Done on the old guided step counts
    if keys & {"nzbget", "sabnzbd"}:
        server = _usenet_server(svcs)
        out.append({"key": "usenet", "title": "Add your Usenet provider's server", "why": "The Usenet app downloads nothing without one.",
                    "href": "/install-apps.html", "done": server})
    if "jellyfin" in keys:
        out.append({"key": "jellyfin", "title": "Finish Jellyfin's set-up", "why": "Starboard makes Jellyfin's admin and libraries.",
                    "href": "/settings-jellyfin.html", "done": has("jellyfin")})
    if "audiobookshelf" in keys:
        out.append({"key": "audiobookshelf", "title": "Finish Audiobookshelf's set-up", "why": "Starboard makes its admin and libraries.",
                    "href": "/settings-audiobookshelf.html", "done": has("audiobookshelf")})
    if "reelix" in keys and keys & {"jellyfin", "audiobookshelf"}:
        out.append({"key": "mediaservers", "title": "Connect Reelix to your media servers", "why": "New files then show in them at once.",
                    "href": "/settings-jellyfin.html#rx-mediaservers-h", "done": bool(state.get("media_servers"))})
    # Apps Starboard does not set up by itself, on purpose (DASH-230, DASH-231): one short step in the app, then
    # Done on the checklist. Wizarr's own pages change with its updates, so Starboard does not script them;
    # Dispatcharr has an API, so Settings, Apps, Dispatcharr sets it up (DASH-228).
    finished = set(state.get("guided_done") or [])
    for key, title, why in GUIDED:
        if key in keys:
            # The address to open in a browser first; the page makes 127.0.0.1 the address Starboard was opened at.
            app = next((s for s in svcs if (s.get("icon") or s.get("type")) == key and (s.get("link") or s.get("url"))), None)
            url = (app.get("link") or app.get("url")) if app else None
            out.append({"key": key, "title": title, "why": why, "href": url or "/index.html", "done": key in finished, "guided": True})
    ignored = set(state.get("ignored") or [])  # Ignore in the set-up wizard: not asked again until brought back
    out = [i for i in out if i["done"] is not None]  # one Starboard could not ask is left out, not guessed
    for i in out:
        i["ignored"] = i["key"] in ignored
    return out


# The pages Still to set up shows inside its slide-out (Starboard's own steps). The server lets only Starboard's own
# pages frame them; tests/test_setup_left.py checks every step's page is here.
PANEL_PAGES = frozenset({"/settings-reelix.html", "/settings-indexers.html", "/settings-download-apps.html", "/settings-quality.html", "/settings-folders.html", "/settings-reelix-extras.html", "/settings-radio.html",  # DASH-779: Reelix by job
                         "/settings-jellyfin.html", "/settings-audiobookshelf.html",
                         "/install-apps.html", "/library-films.html", "/library-tv.html", "/library-radio.html",
                         "/library-audiobooks.html", "/library-books.html", "/settings-tdarr.html",
                         "/settings-dispatcharr.html", "/bring-in.html"})


GUIDED = [
    ("wizarr", "Finish Wizarr's set-up",
     "In Wizarr, make its admin, then add Jellyfin at http://jellyfin:8096 with Jellyfin's API key from Apps, Jellyfin. "
     "Then select Done."),
    ("slskd", "Add your Soulseek name",
     "In slskd, Options: type a Soulseek name and password under soulseek (a new name makes a free account), and "
     "choose what to share. Then select Done."),
    ("plex", "Claim your Plex server",
     "Open Plex at its address on port 32400 and sign in with your Plex account. Plex needs one for its first set-up, and Starboard "
     "cannot make or enter it for you. Add your libraries from /data/media, then in Manage apps add Plex with its token. "
     "Then select Done."),
    ("emby", "Finish Emby's set-up",
     "Open Emby at its address on port 8097 and follow its first-run steps: language, a user, and your libraries from "
     "/data/media. Then in Dashboard, API Keys make a key and add Emby in Manage apps with it. Then select Done."),
    ("kavita", "Finish Kavita's set-up",
     "In Kavita, make its admin, then add a library: Books, at /media/books (and Comics at /media/comics if you have "
     "them). Kavita reads them where they are. Then select Done."),
]


def mark_done(data_dir, key):
    """Done on a guided step: the checklist then drops it."""
    if key not in {k for k, _, _ in GUIDED}:
        raise ValueError("Not a step Starboard guides")
    done = sorted(set(recorded(data_dir).get("guided_done") or []) | {key})
    record(data_dir, guided_done=done)
    return done


def ignore(data_dir, key, on=True):
    """Ignore (or bring back) an item: an ignored one no longer counts as left to set up."""
    if not isinstance(key, str) or not 1 <= len(key) <= 40:
        raise ValueError("Not an item on the list")
    have = set(recorded(data_dir).get("ignored") or [])
    have = have | {key} if on else have - {key}
    record(data_dir, ignored=sorted(have))
    return sorted(have)


def left(cfg, data_dir):
    """{items, left}: cached for 5 minutes."""
    with _lock:
        hit = _cache.get("left")
        if hit and time.time() - hit[0] < KEEP:
            return hit[1]
    out = items(cfg, data_dir)
    # An optional item (Bring in media) is listed but not counted, so it never keeps the count up on its own.
    result = {"items": out, "left": sum(1 for i in out if not i["done"] and not i.get("ignored") and not i.get("optional"))}
    with _lock:
        _cache["left"] = (time.time(), result)
    return result
