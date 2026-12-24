"""Live TV without the hand steps (DASH-229): after Starboard builds the channel lists and guides, it adds them to
Jellyfin itself, as M3U tuners and XMLTV guides, over Jellyfin's API (/LiveTv/TunerHosts, /LiveTv/ListingProviders).
Safe to run again: a file Jellyfin already has is left alone, so a person's own tuners and guides stay as they are.

Jellyfin reads the files from its own side of the folder, so Starboard works out the path Jellyfin sees: the folder
the person typed in Settings, Apps, Jellyfin, or, for an Install apps stack, the Live TV folder inside Jellyfin's
settings folder (CONFIG_DIR/jellyfin is /config for Jellyfin). The FFmpeg wrapper from DASH-169 is not touched.
"""
import os
import posixpath
import urllib.error
import urllib.request

from . import jsonhttp
from . import livetv
from . import tls

PLAYLISTS = [("channels.m3u", "Free-TV"), ("samsung.m3u", "Samsung TV Plus"), ("pluto.m3u", "Pluto TV"), ("own.m3u", "Your lists")]
GUIDES = ["guide.xml", "guide-samsung.xml", "guide-pluto.xml", "guide-own.xml"]
# Each guide belongs to one channel list. Set to every tuner, Jellyfin takes programmes from the first guide only
# (owner's server, 10 November 2026: Samsung TV Plus and Pluto TV had no listings), so each is linked to its own.
GUIDE_OF = {"guide.xml": "channels.m3u", "guide-samsung.xml": "samsung.m3u", "guide-pluto.xml": "pluto.m3u", "guide-own.xml": "own.m3u"}
TIMEOUT = 20


def jellyfin_folder(extras, data_dir, host_path=None, env=None):
    """The Live TV folder as Jellyfin sees it, or None when Starboard cannot tell."""
    given = str((extras or {}).get("livetv_jellyfin_folder") or "").strip().rstrip("/")
    if given:
        return given
    host = (host_path if host_path is not None else os.environ.get("STARBOARD_LIVETV_PATH") or "").rstrip("/")
    if not host:
        return None
    if env is None:
        from . import stack
        env = stack.env_values(data_dir) or {}
    config_dir = (env.get("CONFIG_DIR") or "").rstrip("/")
    data = (env.get("DATA_DIR") or "").rstrip("/")
    for prefix, inside in ((f"{config_dir}/jellyfin", "/config"), (f"{data}/media", "/data/media")):
        if prefix.startswith("/") and len(prefix) > 1 and (host == prefix or host.startswith(prefix + "/")):
            return posixpath.join(inside, host[len(prefix):].lstrip("/")).rstrip("/")
    return None


def _call(base, key, method, path, body=None, opener=None):
    # Newer Jellyfin (10.11 and later) takes the key only in Authorization; older versions and Emby in X-Emby-Token.
    headers = {"Authorization": f'MediaBrowser Token="{key}"', "X-Emby-Token": key}
    return jsonhttp.request(base.rstrip("/") + path, method, body, headers, TIMEOUT, opener=opener or tls.opener())


class Direct:
    """Jellyfin with the key Starboard keeps: Starboard's own calls, such as Dispatcharr's."""

    def __init__(self, jf, opener=None):
        self.jf, self.opener = jf, opener

    def config(self):
        return _call(self.jf["url"], self.jf["api_key"], "GET", "/System/Configuration/livetv", opener=self.opener) or {}

    def add_tuner(self, path, name, label):
        _call(self.jf["url"], self.jf["api_key"], "POST", "/LiveTv/TunerHosts",
              {"Type": "m3u", "Url": path, "FriendlyName": label, "TunerCount": 0, "ImportFavoritesOnly": False,
               "AllowHWTranscoding": True, "EnableStreamLooping": False, "IgnoreDts": True}, opener=self.opener)

    def save_guide(self, path, want, existing=None):
        _call(self.jf["url"], self.jf["api_key"], "POST", "/LiveTv/ListingProviders?validateListings=false&validateLogin=false",
              {**existing, **want} if existing else {"Type": "xmltv", "Path": path, **want}, opener=self.opener)

    def refresh(self):
        return _refresh(self.jf, self.opener)


class Through:
    """Jellyfin through Starboard's app operations, for the Live TV plug-in (DASH-882, plug-in API 1.38): it asks with
    jellyfin:refresh and jellyfin:read and never holds Jellyfin's key. ask(operation, arguments) answers Starboard's
    JSON, or raises urllib.error.URLError or HTTPError."""
    LABELS = {"channels.m3u": "free-tv", "samsung.m3u": "samsung", "pluto.m3u": "pluto", "own.m3u": "own"}

    def __init__(self, ask):
        self.ask = ask

    def config(self):
        return {"TunerHosts": self.ask("jellyfin.livetv.tuners.list", {}).get("items") or [],
                "ListingProviders": self.ask("jellyfin.livetv.guides.list", {}).get("items") or []}

    def add_tuner(self, path, name, label):
        self.ask("jellyfin.livetv.tuner.add", {"path": path, "label": self.LABELS[name]})

    def save_guide(self, path, want, existing=None):
        args = {"path": path, "all_tuners": bool(want.get("EnableAllTuners"))}
        if want.get("EnabledTuners"):
            args["tuner_id"] = want["EnabledTuners"][0]
        if existing and existing.get("Id"):
            args["guide_id"] = existing["Id"]
        self.ask("jellyfin.livetv.guide.add", args)

    def refresh(self):
        self.ask("jellyfin.guide.refresh", {})
        return True


def _jellyfin(services, opener=None):
    """Through when the plug-in gave one, else Direct for a Jellyfin with an address and key, else None."""
    for s in services or []:
        if isinstance(s, Through):
            return s
    jf = next((s for s in services or [] if isinstance(s, dict) and s.get("type") == "jellyfin" and s.get("url") and s.get("api_key")), None)
    return Direct(jf, opener) if jf else None


def folder_from_jellyfin(services, opener=None):
    """The Live TV folder as Jellyfin sees it, read from the tuners Jellyfin already has for Starboard's lists, so a
    move never adds the same lists again under another path. None when Jellyfin has none, or does not answer."""
    jf = next((s for s in services or [] if s.get("type") == "jellyfin" and s.get("url") and s.get("api_key")), None)
    if not jf:
        return None
    try:
        options = _call(jf["url"], jf["api_key"], "GET", "/System/Configuration/livetv", opener=opener) or {}
    except (urllib.error.URLError, OSError, ValueError):
        return None
    names = {n for n, _ in PLAYLISTS}
    for t in options.get("TunerHosts") or []:
        url = str(t.get("Url") or "")
        if posixpath.basename(url) in names and url.startswith("/"):
            return posixpath.dirname(url)
    return None


def _refresh(jf, opener=None):
    tasks = _call(jf["url"], jf["api_key"], "GET", "/ScheduledTasks?isHidden=false", opener=opener) or []
    task = next((t.get("Id") for t in tasks if t.get("Key") == "RefreshGuide"), None)
    if task:
        _call(jf["url"], jf["api_key"], "POST", f"/ScheduledTasks/Running/{task}", opener=opener)
    return bool(task)


def refresh_guide(services, opener=None):
    """Asks Jellyfin to read the guides again, after new ones were written (owner, 10 November 2026: Jellyfin kept
    the morning's guide until its own daily refresh). Returns a sentence, or "" when there is no Jellyfin."""
    jf = _jellyfin(services, opener)
    if not jf:
        return ""
    try:
        return "Jellyfin: reading the new guides" if jf.refresh() else ""
    except (urllib.error.URLError, OSError, ValueError) as e:
        return f"Jellyfin: no answer ({getattr(e, 'reason', e)})"


def connect(services, extras, data_dir, local_folder=None, opener=None, host_path=None, env=None):
    """Adds the playlists and guides that exist to Jellyfin. Returns a short line, or "" when nothing changed."""
    jf = _jellyfin(services, opener)
    if not jf:
        return "Jellyfin: add its API key in Settings, Apps to add the channels to Jellyfin by itself"
    inside = jellyfin_folder(extras, data_dir, host_path=host_path, env=env)
    if not inside:
        return "Jellyfin: enter the Live TV folder inside Jellyfin in Settings, Apps, Jellyfin, so Starboard can add the channels"
    here = local_folder or livetv.folder()
    try:
        options = jf.config()
        tuners = {t.get("Url") for t in options.get("TunerHosts") or []}
        added = 0
        for name, label in PLAYLISTS:
            path = f"{inside}/{name}"
            if path in tuners or not os.path.exists(os.path.join(here, name)):
                continue
            jf.add_tuner(path, name, label)
            added += 1
        if added:  # the new lists' ids, for linking their guides
            options = jf.config()
        tuner_id = {t.get("Url"): t.get("Id") for t in options.get("TunerHosts") or []}
        existing = {g.get("Path"): g for g in options.get("ListingProviders") or []}
        linked = 0
        for name in GUIDES:
            path = f"{inside}/{name}"
            own = tuner_id.get(f"{inside}/{GUIDE_OF[name]}")
            want = {"EnableAllTuners": False, "EnabledTuners": [own]} if own else {"EnableAllTuners": True}
            if path in existing:  # already there: linked to its own list, if it is not yet
                g = existing[path]
                if own and (g.get("EnableAllTuners") or list(g.get("EnabledTuners") or []) != [own]):
                    jf.save_guide(path, want, g)
                    linked += 1
                continue
            if not os.path.exists(os.path.join(here, name)):
                continue
            jf.save_guide(path, want)
            added += 1
        if not added and not linked:
            return ""
        jf.refresh()
        if not added:
            return f"Jellyfin: linked {linked} {'guide' if linked == 1 else 'guides'} to {'its' if linked == 1 else 'their'} own channel list and started its guide refresh"
        return f"Jellyfin: added {added} channel {'list or guide' if added == 1 else 'lists and guides'} and started its guide refresh"
    except urllib.error.HTTPError as e:
        return f"Jellyfin: did not take the channels ({e.code}); add them by hand as Help, Set up Live TV says"
    except (urllib.error.URLError, OSError, ValueError) as e:
        return f"Jellyfin: no answer ({getattr(e, 'reason', e)})"
