"""Kapowarr from Starboard (DASH-863, batch A4 of the version 1 plan): its Comic Vine API key, which it needs before it
can find any comic, and the download app it sends torrents to. Checked first on a real Kapowarr V1.3.2 (22 December
2026); its interface is not documented, so these are the calls it answered:

    POST /api/auth {"password": ""}          {result: {api_key}} while Kapowarr has no password of its own
    GET  /api/settings                       {result: {comicvine_api_key, download_folder, api_key, auth_password, ...}}
    PUT  /api/settings {comicvine_api_key}   checked with Comic Vine first: InvalidKeyValue when Comic Vine refuses it
    PUT  /api/settings {download_folder}     FolderNotFound when Kapowarr cannot reach the folder
    GET  /api/externalclients                [{id, client_type, title, base_url, username, password, ...}]
    POST /api/externalclients/test           {result: {success, description}}
    POST /api/externalclients                {download_type: 2, client_type: "qBittorrent", title, enabled, base_url, username, password}
    DELETE /api/externalclients/<id>
    GET  /api/system/about                   {result: {version}}

Kapowarr takes its key only in the address (api_key=), so an address is never written to a log here. Its answers hold
its own key, its password and each download app's password: only what a page needs leaves this module, never those.
Kapowarr V1.3.2 can send torrents to qBittorrent or Transmission, and cannot use NZBGet or SABnzbd. Nothing here runs
at rest: each call is made when a person opens or saves the page."""
import json
import re
import urllib.error
import urllib.parse

from . import jsonhttp, logs

TIMEOUT = 20
INSIDE_PORT = 5656
QBIT_TITLE = "qBittorrent (Starboard)"
# Where Kapowarr and qBittorrent both see the comics download folder (stack.py mounts it in both), so a torrent
# qBittorrent finishes is where Kapowarr looks for it.
SHARED_DOWNLOADS = "/data/downloads/comics"
KEY = re.compile(r"^[A-Za-z0-9]{16,64}$")


class KapowarrError(Exception):
    """Kapowarr said no (code: its error name, such as InvalidKeyValue) or did not answer (code "unreachable")."""

    def __init__(self, message, code=""):
        super().__init__(message)
        self.code = code


def find(services_list):
    """The saved Kapowarr: its own type, or an older install's "Other app" with the Kapowarr icon."""
    return next((s for s in services_list or [] if isinstance(s, dict) and s.get("enabled", True) and s.get("url")
                 and (s.get("type") == "kapowarr" or (s.get("type") == "link" and s.get("icon") == "kapowarr"))), None)


def _send(url, method, body, timeout=TIMEOUT):
    """(status, answer): the one place a request leaves (the tests answer here)."""
    return jsonhttp.request(url, method, body, {}, timeout, limit=2_000_000, full=True)


def call(service, method, path, body=None, key=None, timeout=TIMEOUT):
    """One call; gives Kapowarr's result, or raises KapowarrError with its error name."""
    key = key if key is not None else service.get("api_key") or ""
    url = service["url"].rstrip("/") + "/api" + path
    if key:
        url += ("&" if "?" in path else "?") + urllib.parse.urlencode({"api_key": key})
    try:
        _, answer = _send(url, method, body, timeout)
    except urllib.error.HTTPError as e:
        try:
            got = json.loads(e.read(200_000) or b"{}")
        except (ValueError, OSError):
            got = {}
        code = str(got.get("error") or e.code) if isinstance(got, dict) else str(e.code)
        logs.detail("apps", f"Kapowarr {method} {path} answered {e.code} {code}")
        if e.code == 401:
            raise KapowarrError("Kapowarr refused Starboard's key. Enter Kapowarr's API key again in Settings, Apps, Manage apps", "ApiKeyInvalid") from None
        raise KapowarrError(f"Kapowarr said {code}", code) from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        raise KapowarrError("Kapowarr did not answer. Check that it is running in Settings, Apps", "unreachable") from None
    return answer.get("result") if isinstance(answer, dict) else None


def key_from(service):
    """Kapowarr's API key, which it gives to anyone while it has no password of its own; None when it has one."""
    try:
        got = call(service, "POST", "/auth", {"password": ""}, key="")
    except KapowarrError:
        return None
    key = str((got or {}).get("api_key") or "") if isinstance(got, dict) else ""
    return key if KEY.match(key) else None


def ready(config):
    """The saved Kapowarr with its key. Fetches and keeps the key the first time when Kapowarr gives it (an older
    install saved Kapowarr as an "Other app" without one: it becomes a Kapowarr). Raises LookupError in words."""
    s = find(config.data.get("services"))
    if s is None:
        raise LookupError("Kapowarr is not installed. Add it in Settings, Apps, Your install")
    if s.get("type") == "kapowarr" and s.get("api_key"):
        return s
    key = s.get("api_key") or key_from(s)
    if not key:
        raise LookupError("Kapowarr has a password of its own, so Starboard needs its API key. Copy it from Kapowarr's "
                          "own page (Settings, General) into Settings, Apps, Manage apps, Kapowarr")
    config.upsert_service({**s, "type": "kapowarr", "api_key": key})
    from . import services
    services.forget()
    return find(config.data.get("services"))


# The download app: Starboard's own qBittorrent, as Kapowarr reaches it on Starboard's network -----------------------
def qbit_target(data_dir):
    """{base_url, username, password} for the qBittorrent Install apps set up, or (None, words why not)."""
    from . import stack
    if "qbittorrent" not in (stack.chosen_keys(data_dir) or []):
        return None, "Starboard did not install qBittorrent, so Kapowarr cannot be given it here. Add a download app in Kapowarr's own page"
    password = stack.qbittorrent_password(data_dir)
    if not password:
        return None, "Starboard does not know qBittorrent's password, as it was set up before Starboard made one. Add qBittorrent in Kapowarr's own page"
    from . import reelix_move
    host = "gluetun" if reelix_move.qbit_through_vpn() else "qbittorrent"
    return {"base_url": f"http://{host}:8080", "username": reelix_move.qbit_user(), "password": password}, ""


def clients(service):
    """Kapowarr's download apps, without their passwords."""
    rows = call(service, "GET", "/externalclients") or []
    return [{"id": int(c["id"]), "type": str(c.get("client_type") or ""), "title": str(c.get("title") or "")[:80],
             "base_url": str(c.get("base_url") or "")[:200]} for c in rows if isinstance(c, dict) and isinstance(c.get("id"), int)]


def ours(rows, target):
    """Kapowarr's entry for Starboard's qBittorrent (the one Starboard named, or one at its address), or None."""
    return next((c for c in rows if c["type"] == "qBittorrent" and (c["title"] == QBIT_TITLE or (target and c["base_url"].rstrip("/") == target["base_url"]))), None)


def test_qbit(service, target):
    """(ok, words): whether Kapowarr can sign in to Starboard's qBittorrent."""
    # Kapowarr waits 30 seconds for a download app that does not answer, so this call waits longer than the others.
    got = call(service, "POST", "/externalclients/test", {"download_type": 2, "client_type": "qBittorrent", **target}, timeout=45) or {}
    if got.get("success"):
        return True, "Kapowarr signed in to qBittorrent"
    why = {"not_client_instance": "Kapowarr reached something that is not qBittorrent, or qBittorrent refused the sign-in",
           "failed_connection": "Kapowarr could not reach qBittorrent. Check that it is running in Settings, Apps",
           "connection_error": "Kapowarr could not reach qBittorrent. Check that it is running in Settings, Apps"}.get(
        str(got.get("description") or ""), f"qBittorrent said {str(got.get('description') or 'no')[:80]}")
    return False, why


def state(service, data_dir):
    """What the page shows: whether a Comic Vine key is set, whether Kapowarr sends torrents to Starboard's
    qBittorrent, and the other download apps it has, in words."""
    settings = call(service, "GET", "/settings") or {}
    rows = clients(service)
    target, why = qbit_target(data_dir)
    mine = ours(rows, target)
    others = [c for c in rows if c is not mine]
    return {"comicvine": bool(settings.get("comicvine_api_key")), "qbittorrent": mine is not None, "qbit_why": why,
            "others": [f"{c['title'] or c['type']} ({c['type']})" for c in others][:10],
            "folder": str(settings.get("download_folder") or "")}


def set_comicvine(service, key):
    try:
        call(service, "PUT", "/settings", {"comicvine_api_key": key})
    except KapowarrError as e:
        if e.code == "InvalidKeyValue":
            raise ValueError("Comic Vine did not accept that key. Copy it again from comicvine.gamespot.com/api") from None
        raise


def use_qbit(service, data_dir, on):
    """Adds or removes Starboard's qBittorrent in Kapowarr; gives what was done, in words."""
    target, why = qbit_target(data_dir)
    mine = ours(clients(service), target)
    if target is None and on:
        raise ValueError(why)
    done = []
    if on and mine is None:
        ok, words = test_qbit(service, target)
        if not ok:
            raise ValueError(words)
        call(service, "POST", "/externalclients", {"download_type": 2, "client_type": "qBittorrent", "title": QBIT_TITLE, "enabled": True, **target})
        done.append("Kapowarr sends torrents to qBittorrent")
        try:  # where qBittorrent puts them is where Kapowarr looks, when Kapowarr can reach the shared folder
            if str((call(service, "GET", "/settings") or {}).get("download_folder") or "").rstrip("/") != SHARED_DOWNLOADS:
                call(service, "PUT", "/settings", {"download_folder": SHARED_DOWNLOADS})
                done.append(f"Kapowarr's download folder is now {SHARED_DOWNLOADS}, which qBittorrent also uses")
        except KapowarrError as e:
            if e.code != "FolderNotFound":
                raise
            done.append(f"Kapowarr cannot reach {SHARED_DOWNLOADS} yet, so it cannot pick up what qBittorrent downloads. "
                        "Apply your install again in Settings, Apps, Your install, which gives Kapowarr that folder")
    elif not on and mine is not None:
        call(service, "DELETE", f"/externalclients/{mine['id']}")
        done.append("Kapowarr no longer sends torrents to qBittorrent")
    return done


def version(service):
    return str((call(service, "GET", "/system/about") or {}).get("version") or "").lstrip("Vv")
