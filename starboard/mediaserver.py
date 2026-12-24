"""The media server contract (DASH-565, design/media-server-plugins.md): what Starboard asks of a media server, and the
one place that is filled by whichever media server is active. Jellyfin is the first, and the default, so nothing a
person sees changes.

A media server is an adapter: a small class with the calls below. Starboard asks the active one for its name, status,
libraries, what is playing, what was added, users, a refresh and a sign-in check, and draws only the capabilities it
offers (no empty panel and no disabled button). The adapters here run in Starboard's own process and are imported only
when asked for, so a server that is not active costs no memory. A media server plug-in (Plex and Emby are next,
DASH-566) fills the same slot.

The active one is `extras.media_server`; when it is not set it is "jellyfin", so an existing install needs no
migration, and an older Starboard ignores the key. Nothing is written until a person chooses another server."""

import os
import re
import time
import urllib.parse

from . import services

DEFAULT = "jellyfin"
PAGE = "/settings-jellyfin.html"  # Settings, Apps: the active media server's tab, whichever it is (its address is kept for older links)

# What a media server may offer beyond the nine required calls; a page draws a part only when it is listed.
CAPABILITIES = ("admin_libraries", "admin_tasks", "admin_activity", "admin_logs", "admin_users", "admin_playback", "admin_devices", "admin_network", "admin_keys", "admin_branding", "admin_backups", "play", "watched", "restart", "own_plugins", "conversion_test", "live_tv", "libraries_add", "first_run",
                "history_import", "user_defaults", "metadata_folder", "detect", "updates")
# What each capability means to a person, and why a server without it says so (the Media server tab lists every one for each
# server, so nothing is hidden: "Yes", or "No" with the reason in words). A server's own reasons are in its `limits`.
CAPABILITY_LABELS = {
    "admin_libraries": "Libraries and scans", "admin_tasks": "Scheduled tasks", "admin_activity": "Activity", "admin_logs": "The server's logs", "admin_users": "People: pause, resume, administrators and removing",
    "admin_playback": "Video conversion settings", "admin_devices": "Devices and signing them out", "admin_network": "Remote access and UPnP",
    "admin_keys": "API keys: list and revoke", "admin_branding": "Server name and sign-in message", "admin_backups": "Backups of the server's own data",
    "play": "Play from Library", "watched": "Watched and not watched", "restart": "Restart from Starboard",
    "own_plugins": "The server's own plug-ins and their updates", "conversion_test": "Test of video conversion",
    "live_tv": "Live TV channels", "libraries_add": "Libraries filled by plug-ins", "first_run": "First set-up by Starboard",
    "history_import": "Watch history import", "user_defaults": "Defaults for every user",
    "metadata_folder": "Pictures and details folder", "detect": "Finding it on this computer", "updates": "Checking and updating the server",
}
REQUIRED = ("describe", "status", "libraries", "playing", "recent", "refresh", "users", "sign_in_check", "keys_needed")


class MediaServer:
    """The contract. Each call takes the saved services (Settings, Apps) and answers plain data; one that cannot be
    answered raises services.ServiceError with a sentence for people."""

    id = ""
    name = ""
    service_type = ""  # the entry in the saved services that holds its address and key
    capabilities = ()
    page = ""  # its own settings page, when it has one
    # Changes on the shared pages that go beyond a capability (DASH-860): (idea, action) pairs this server's code does and
    # that have been tried. The media server adapter offers one only when it is listed here.
    shared_actions = ()

    def find_service(self, services_list):
        """The saved app that holds its address and key (enabled, with both), or None."""
        return next((s for s in services_list or [] if isinstance(s, dict) and s.get("type") == self.service_type
                     and s.get("enabled", True) and s.get("api_key") and s.get("url")), None)

    def _service(self, services_list):
        found = self.find_service(services_list)
        if not found:
            raise services.ServiceError(f"{self.name} is not set up yet. Add it with its API key in Settings, Apps")
        return found

    limits = {}  # capability id: the plain reason this server does not offer it (or offers it only in part)

    def capability_rows(self):
        """Every capability, each marked Yes or No for this server with a reason in words (never a colour alone)."""
        return [{"id": c, "label": CAPABILITY_LABELS[c], "can": c in self.capabilities,
                 "why": "" if c in self.capabilities else self.limits.get(c, f"{self.name} does not offer this through Starboard yet")}
                for c in CAPABILITIES]

    # Administration (DASH-568): the server's own admin jobs Starboard can do, each read or done only when a person asks. ----------
    admin_coverage_rows = ()  # (job, who does it: "starboard", "server" or "no", words, page of the server's own admin, "" for none)

    def admin_coverage(self):
        """Every administration job of this server: where it is done, so a person never has to guess. `who` is "starboard" (done
        on the media server tab), "server" (done in the server's own pages: the words say why and `page` says where) or "no"
        (nobody can, through the server's interface)."""
        return [{"job": j, "who": w, "says": t, "page": p} for j, w, t, p in self.admin_coverage_rows]

    def _no(self, what):
        raise services.ServiceError(f"{self.name} does not give Starboard {what}")

    def admin_libraries(self, services_list):
        """[{id, name, type, folders: [str], count: int or None}]."""
        self._no("its libraries")

    def admin_scan(self, services_list, library_id="", how="new"):
        """Asks the server to scan one library, or all when library_id is "". how: "new" (new and changed files) or "all"
        (every file and its details again)."""
        self._no("a scan")

    def admin_tasks(self, services_list):
        """[{id, name, group, state ("idle", "running"), last: words, when: words about its times}]."""
        self._no("its scheduled tasks")

    def admin_run_task(self, services_list, task_id):
        self._no("a way to run a task")

    def admin_activity(self, services_list, limit=40):
        """[{when, what, who, kind}], newest first."""
        self._no("its activity")

    def admin_logs(self, services_list):
        """[{name, size, when}], newest first."""
        self._no("its log files")

    def admin_log(self, services_list, name, lines=300):
        """The last `lines` lines of one log file, as text."""
        self._no("its log files")

    def admin_users(self, services_list):
        """[{id, name, admin, paused, hidden, seen}]: every account, with whether it is an administrator, paused (cannot sign in)
        or hidden from the sign-in page, and when it was last active (as the server wrote it, or "")."""
        self._no("its accounts")

    def admin_playback(self, services_list):
        """The video conversion settings Starboard changes: [{key, label, hint, kind: "choice", "switch" or "text", choices: [[value, words]], value, confirm}]."""
        self._no("its video conversion settings")

    def admin_network(self, services_list):
        """Remote access and UPnP, as admin_playback gives settings (some read only: kind "fact")."""
        self._no("its network settings")

    def admin_branding(self, services_list):
        """The server name and the sign-in message, as admin_playback gives settings."""
        self._no("its name and sign-in message")

    def admin_setting_set(self, services_list, part, key, value):
        """Changes one setting of `part` ("playback", "network" or "branding") to `value`; returns the setting as read back."""
        self._no("a way to change that setting")

    def admin_devices(self, services_list):
        """[{id, name, app, version, user, seen}]: every device that has signed in."""
        self._no("its devices")

    def admin_devices_change(self, services_list, ids, what):
        """Signs out ("remove") each device in `ids`. Returns {changed, skipped, done}."""
        self._no("a way to sign devices out")

    def admin_keys(self, services_list):
        """[{id, app, made, own}]: API keys by a short handle, never the key itself; `own` is the key Starboard uses."""
        self._no("its API keys")

    def admin_keys_change(self, services_list, ids, what):
        """Revokes ("revoke") each key in `ids`, never Starboard's own. Returns {changed, skipped, done}."""
        self._no("a way to revoke keys")

    def admin_backups(self, services_list):
        """[{name, made, size, what}], newest first."""
        self._no("its backups")

    def admin_backup_create(self, services_list):
        """Asks the server for a backup of its own data; returns {asked: True}."""
        self._no("a way to make a backup")

    def admin_users_change(self, services_list, ids, what):
        """Does `what` ("pause", "resume", "admin", "not_admin" or "remove") to each account in `ids`. The plan is made first
        (plan_users) so the server is never left without an active administrator. Returns {changed, skipped: [{id, name, why}]}."""
        self._no("a way to change accounts")

    # Items in the server, for Play and Watched (optional: offered when "play" or "watched" is a capability) -------------
    def play_info(self, services_list):
        """What a Play link needs besides the item's id: {"server_id": ...} or {}."""
        return {}

    def play_link(self, base, item_id, server_id=""):
        raise NotImplementedError

    def film_ids(self, services_list):
        """{("tmdb" or "imdb", id): the server's own id} for every film it has."""
        raise NotImplementedError

    def watched_user(self, services_list, wanted=""):
        """(id, name) of the person whose watched state is shown, or None."""
        raise NotImplementedError

    def watched_film(self, services_list, who, tmdb):
        """{"id", "watched"} for a film, or None when the server does not have it."""
        raise NotImplementedError

    def watched_series(self, services_list, who, tmdb):
        """{"id", "episodes": {(season, episode): {"id", "watched"}}} for a series, or None."""
        raise NotImplementedError

    def mark(self, services_list, who, ids, watched):
        raise NotImplementedError

    def describe(self):
        return {"id": self.id, "name": self.name, "kind": "media-server", "page": self.page, "capabilities": list(self.capabilities),
                "capability_rows": self.capability_rows()}

    def status(self, services_list):
        raise NotImplementedError

    def libraries(self, services_list):
        raise NotImplementedError

    def playing(self, services_list):
        raise NotImplementedError

    def recent(self, services_list, limit=12):
        raise NotImplementedError

    def refresh(self, services_list):
        raise NotImplementedError

    def users(self, services_list):
        raise NotImplementedError

    def sign_in_check(self, services_list):
        raise NotImplementedError

    def keys_needed(self):
        raise NotImplementedError

    def legacy_status(self, services_list):
        """The answer the dashboard and System have always had from GET /api/jellyfin (its own words for each part)."""
        raise NotImplementedError


USER_ID = re.compile(r"^[0-9A-Za-z-]{1,64}$")


def _clean_ids(ids, pattern, most=200):
    """The ids asked for, once each, every one matching `pattern`. Raises ValueError, in words, for none, too many or a bad one."""
    wanted = list(dict.fromkeys(ids or []))
    if not wanted or len(wanted) > most:
        raise ValueError(f"Choose between 1 and {most}")
    if not all(isinstance(i, str) and pattern.match(i) for i in wanted):
        raise ValueError("That is not one of the server's items")
    return wanted
USER_CHANGES = ("pause", "resume", "admin", "not_admin", "remove")


def plan_users(rows, ids, what):
    """What a change to accounts would do, before anything is sent (the same for every server): {do: [rows to change], skipped:
    [{id, name, why}]}. Raises ValueError, in words, when the change is not one of USER_CHANGES, names nobody, or would leave the
    server without an active administrator: that one is refused whole, so a person is never locked out of their own server."""
    if what not in USER_CHANGES:
        raise ValueError("Choose pause, resume, make administrator, end administrator or remove")
    wanted = [i for i in dict.fromkeys(ids or []) if isinstance(i, str) and USER_ID.match(i)]
    if not wanted or len(wanted) > 200:
        raise ValueError("Choose between 1 and 200 people")
    by_id = {r["id"]: r for r in rows}
    do, skipped = [], []
    for i in wanted:
        r = by_id.get(i)
        if r is None:
            skipped.append({"id": i, "name": "", "why": "That account is not there any more"})
        elif (what == "pause" and r["paused"]) or (what == "resume" and not r["paused"]) or (what == "admin" and r["admin"]) or (what == "not_admin" and not r["admin"]):
            skipped.append({"id": i, "name": r["name"], "why": {"pause": "Already paused", "resume": "Not paused", "admin": "Already an administrator",
                                                                  "not_admin": "Not an administrator"}[what]})
        else:
            do.append(r)
    after = {r["id"]: dict(r) for r in rows}
    for r in do:
        if what == "remove":
            after.pop(r["id"], None)
        else:
            after[r["id"]].update({"paused": what == "pause" or (after[r["id"]]["paused"] and what != "resume"),
                                   "admin": what == "admin" or (after[r["id"]]["admin"] and what != "not_admin")})
    if do and what in ("pause", "not_admin", "remove") and not any(r["admin"] and not r["paused"] for r in after.values()):
        raise ValueError("That would leave no administrator who can sign in. Keep at least one, or make another person an administrator first")
    return {"do": do, "skipped": skipped}


def _trigger_words(triggers):
    """A scheduled task's times in plain words, from the server's trigger list (ticks are tenths of a microsecond)."""
    out = []
    for t in triggers or []:
        if not isinstance(t, dict):
            continue
        kind = t.get("Type")
        if kind == "DailyTrigger":
            out.append(f"every day at {_clock(t.get('TimeOfDayTicks'))}")
        elif kind == "WeeklyTrigger":
            out.append(f"every {t.get('DayOfWeek', 'week')} at {_clock(t.get('TimeOfDayTicks'))}")
        elif kind == "IntervalTrigger":
            mins = round((t.get("IntervalTicks") or 0) / 600_000_000)
            out.append(f"every {mins // 60} hours" if mins >= 120 and mins % 60 == 0 else f"every {mins} minutes")
        elif kind == "StartupTrigger":
            out.append("when the server starts")
    return ", ".join(out) or "only when you run it"


def _clock(ticks):
    mins = round((ticks or 0) / 600_000_000)
    return f"{mins // 60:02d}:{mins % 60:02d}"


class MediaBrowser(MediaServer):
    """What Jellyfin and Emby share: both answer the same questions in the same shapes (Jellyfin began as a copy of
    Emby), at the same paths, apart from a prefix and the header that carries the key."""

    prefix = ""

    def _headers(self, service):
        raise NotImplementedError

    def _send(self, service, method, path, body=None):
        import json
        import urllib.request
        headers = self._headers(service)
        data = None
        if body is not None:  # a change (DASH-587): a library or a person added to the new server, as JSON
            data = json.dumps(body).encode()
            headers = {**headers, "Content-Type": "application/json"}
        req = urllib.request.Request(service["url"].rstrip("/") + self.prefix + path, data=data, method=method, headers=headers)
        return services._fetch(service, req, services.TIMEOUT)

    def status(self, services_list):
        try:
            got = self.legacy_status(services_list)
        except services.ServiceError as e:
            return {"configured": True, "up": False, "name": self.name, "version": "", "update_available": False,
                    "restart_needed": False, "playing": 0, "why": str(e)}
        if not got.get("configured"):
            return {"configured": False, "up": False, "name": self.name, "version": "", "update_available": False,
                    "restart_needed": False, "playing": 0, "why": ""}
        return {"configured": True, "up": True, "name": got.get("name") or self.name, "version": got.get("version", ""),
                "update_available": bool(got.get("update")), "restart_needed": bool(got.get("restart")),
                "playing": len(got.get("playing") or []), "why": ""}

    def libraries(self, services_list):
        rows = self._send(self._service(services_list), "GET", "/Library/VirtualFolders") or []
        return [{"id": str(r.get("ItemId") or r.get("Name") or ""), "name": str(r.get("Name") or ""),
                 "type": str(r.get("CollectionType") or "mixed"), "count": None}
                for r in rows if isinstance(r, dict)]

    def playing(self, services_list):
        return [{"user": p["user"], "title": p["title"], "kind": p["type"], "device": p["device"], "converting": p["transcoding"],
                 "progress": p["progress"]} for p in self.legacy_status(services_list).get("playing") or []]

    def recent(self, services_list, limit=12):
        rows = self.legacy_status(services_list).get("added") or []
        return [{"title": r["title"], "kind": r["type"], "added": r["when"], "link": None} for r in rows[:max(0, int(limit))]]

    def refresh(self, services_list):
        self._send(self._service(services_list), "POST", "/Library/Refresh")
        return {"asked": True}

    # Administration, shared by Jellyfin and Emby (the same questions, under a prefix) ----------------------------------------
    def admin_libraries(self, services_list):
        rows = self._send(self._service(services_list), "GET", "/Library/VirtualFolders") or []
        return [{"id": str(r.get("ItemId") or ""), "name": str(r.get("Name") or ""), "type": str(r.get("CollectionType") or "mixed"),
                 "folders": [str(x) for x in r.get("Locations") or [] if isinstance(x, str)][:20], "count": None}
                for r in rows if isinstance(r, dict) and r.get("ItemId")]

    def admin_scan(self, services_list, library_id="", how="new"):
        found = self._service(services_list)
        if how not in ("new", "all"):
            raise ValueError("Choose new and changed files, or everything")
        if not library_id:
            self._send(found, "POST", "/Library/Refresh")
            return {"asked": True}
        if not re.match(r"^[0-9A-Za-z-]{1,64}$", library_id):
            raise ValueError("That is not a library")
        mode = "Default" if how == "new" else "FullRefresh"
        self._send(found, "POST", f"/Items/{library_id}/Refresh?Recursive=true&ImageRefreshMode={mode}&MetadataRefreshMode={mode}&ReplaceAllImages=false&ReplaceAllMetadata={'true' if how == 'all' else 'false'}")
        return {"asked": True}

    # Libraries: add, rename, folders and remove (DASH-860). Jellyfin and Emby keep a library by its name; Starboard finds it by
    # the id it read and sends the name the server holds now, so a renamed or removed library is never changed by mistake.
    LIBRARY_KINDS = (("movies", "Films"), ("tvshows", "Series"), ("music", "Music"), ("books", "Books"),
                     ("homevideos", "Home videos and photos"), ("musicvideos", "Music videos"), ("mixed", "Films and series together"))
    LIBRARY_NAME = re.compile(r"^[^/\\:*?\"<>|\x00-\x1f]{1,60}$")

    def _library_name(self, name, taken, own=""):
        name = str(name or "").strip()
        if not self.LIBRARY_NAME.match(name) or name in (".", ".."):
            raise ValueError("Enter a name of up to 60 characters, without / \\ : * ? \" < > or |")
        if any(t.lower() == name.lower() for t in taken if t.lower() != own.lower()):
            raise ValueError(f"{self.name} already has a library called {name}")
        return name

    @staticmethod
    def _folder(path):
        path = str(path or "").strip()
        if not path.startswith("/") or "\x00" in path or len(path) > 4096 or "/../" in path + "/":
            raise ValueError("Enter each folder as the server sees it, starting with /")
        return path.rstrip("/") or "/"

    def admin_library_add(self, services_list, name, kind, folder):
        found = self._service(services_list)
        name = self._library_name(name, [r["name"] for r in self.admin_libraries(services_list)])
        if kind not in [k for k, _ in self.LIBRARY_KINDS]:
            raise ValueError("Choose what the library holds")
        folder = self._folder(folder)
        q = [("name", name), ("paths", folder), ("refreshLibrary", "true")] + ([("collectionType", kind)] if kind != "mixed" else [])
        self._send(found, "POST", "/Library/VirtualFolders?" + urllib.parse.urlencode(q), {"LibraryOptions": {"PathInfos": [{"Path": folder}]}})
        return next((r for r in self.admin_libraries(services_list) if r["name"] == name), {"id": "", "name": name})

    def admin_library_edit(self, services_list, library_id, name, folders):
        """Changes one library's folders, then its name. Folders are added before any is taken away, and a library
        always keeps at least one."""
        found = self._service(services_list)
        rows = self.admin_libraries(services_list)
        row = next((r for r in rows if r["id"] == library_id), None)
        if row is None:
            return None
        name = self._library_name(name, [r["name"] for r in rows], own=row["name"])
        wanted = list(dict.fromkeys(self._folder(f) for f in folders or []))
        if not wanted:
            raise ValueError("A library needs at least one folder")
        if len(wanted) > 20:
            raise ValueError("Give a library up to 20 folders")
        have = [f.rstrip("/") or "/" for f in row["folders"]]
        for f in [f for f in wanted if f not in have]:
            self._library_folder_add(found, row, f)
        for f in [f for f in have if f not in wanted]:
            self._library_folder_remove(found, row, f)
        if name != row["name"]:
            self._library_rename(found, row, name)
        return next((r for r in self.admin_libraries(services_list) if r["name"] == name), {"id": library_id, "name": name})

    def admin_library_remove(self, services_list, library_id):
        found = self._service(services_list)
        row = next((r for r in self.admin_libraries(services_list) if r["id"] == library_id), None)
        if row is None:
            return None
        self._library_delete(found, row)
        return row

    # The four library changes as Jellyfin asks them, by the library's name. Emby 4.10 asks them by the library's id instead.
    def _library_folder_add(self, found, row, path):
        self._send(found, "POST", "/Library/VirtualFolders/Paths?refreshLibrary=true", {"Name": row["name"], "PathInfo": {"Path": path}})

    def _library_folder_remove(self, found, row, path):
        self._send(found, "DELETE", "/Library/VirtualFolders/Paths?" + urllib.parse.urlencode({"name": row["name"], "path": path, "refreshLibrary": "true"}))

    def _library_rename(self, found, row, name):
        self._send(found, "POST", "/Library/VirtualFolders/Name?" + urllib.parse.urlencode({"name": row["name"], "newName": name, "refreshLibrary": "true"}))

    def _library_delete(self, found, row):
        self._send(found, "DELETE", "/Library/VirtualFolders?" + urllib.parse.urlencode({"name": row["name"], "refreshLibrary": "true"}))

    # People's access (DASH-860): the libraries each can use, the highest rating, download and delete rights and how many
    # streams at once. Starboard reads the whole policy, changes only these keys and sends the whole policy back, as the
    # server's own page does, so nothing else about the account changes.
    STREAMS_KEY = "MaxActiveSessions"

    def _user(self, services_list, found, uid):
        if not USER_ID.match(str(uid)):
            raise ValueError("That is not one of the server's people")
        if uid not in {r["id"] for r in self.admin_users(services_list)}:  # gone: nothing more is asked
            return None
        got = self._send(found, "GET", f"/Users/{uid}")
        return got if isinstance(got, dict) and got.get("Id") else None

    def admin_ratings(self, services_list):
        """[(value, words)] for the highest rating a person can watch, one for each level the server knows."""
        try:
            rows = self._send(self._service(services_list), "GET", "/Localization/ParentalRatings") or []
        except services.ServiceError:
            return []
        out = {}
        for r in rows if isinstance(rows, list) else []:
            if not isinstance(r, dict):
                continue
            score = r.get("Value") if r.get("Value") is not None else (r.get("RatingScore") or {}).get("Score")
            if isinstance(score, int) and not isinstance(score, bool) and 0 <= score <= 1000 and r.get("Name"):
                out.setdefault(score, []).append(str(r["Name"])[:20])
        return [(str(k), ", ".join(v[:4])) for k, v in sorted(out.items())][:40]

    def _policy_folders(self, services_list):
        """{library id: the value a person's EnabledFolders holds for it}, or None when it holds the library id itself
        (Jellyfin). Emby holds each library's Guid (DASH-887)."""
        return None

    def admin_user_access(self, services_list, uid):
        """One person's access in Starboard's names, or None when they are not there."""
        u = self._user(services_list, self._service(services_list), uid)
        if u is None:
            return None
        pol = u.get("Policy") if isinstance(u.get("Policy"), dict) else {}
        rating = pol.get("MaxParentalRating")
        libs = [str(x) for x in pol.get("EnabledFolders") or [] if isinstance(x, str)]
        held = self._policy_folders(services_list)
        if held:  # back to Starboard's library ids
            back = {v: k for k, v in held.items()}
            libs = [back.get(x, x) for x in libs]
        return {"name": str(u.get("Name") or "")[:80], "every": pol.get("EnableAllFolders") is not False,
                "libraries": libs,
                "rating": str(rating) if isinstance(rating, int) and not isinstance(rating, bool) else "",
                "download": pol.get("EnableContentDownloading") is True, "delete": pol.get("EnableContentDeletion") is True,
                "streams": int(pol.get(self.STREAMS_KEY) or 0)}

    def admin_user_access_set(self, services_list, uid, how):
        """Sets one person's access from Starboard's names (checked here too) and gives it back as the server holds it."""
        found = self._service(services_list)
        u = self._user(services_list, found, uid)
        if u is None:
            return None
        known = {r["id"] for r in self.admin_libraries(services_list)}
        libs = [x for x in how.get("libraries") or [] if x in known]
        every = how.get("every") is True
        if not every and not libs:
            raise ValueError("Choose at least one library, or every library")
        held = self._policy_folders(services_list)
        if held:
            libs = [held.get(x, x) for x in libs]
        rating = str(how.get("rating") or "")
        if rating and not rating.isdigit():
            raise ValueError("Choose one of the ratings")
        streams = how.get("streams") or 0
        if not isinstance(streams, int) or isinstance(streams, bool) or not 0 <= streams <= 50:
            raise ValueError("Enter the most streams at once from 0 to 50")
        policy = dict(u.get("Policy") or {})
        policy.update({"EnableAllFolders": every, "EnabledFolders": [] if every else libs, "MaxParentalRating": int(rating) if rating else None,
                       "EnableContentDownloading": how.get("download") is True, "EnableContentDeletion": how.get("delete") is True,
                       self.STREAMS_KEY: streams})
        self._send(found, "POST", f"/Users/{uid}/Policy", policy)
        return self.admin_user_access(services_list, uid)

    # When a scheduled task runs (DASH-860): one trigger, as Starboard's names, from the server's list.
    DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    TASK_ID = re.compile(r"^[0-9A-Za-z-]{1,64}$")

    def admin_task_when(self, services_list, task_id):
        """{name, how, hours, day, at, words} for one task, or None when it is not there. A task with more than one
        trigger shows the first; saving gives it that one only (the words say so)."""
        if not self.TASK_ID.match(str(task_id)):
            raise ValueError("That is not a task")
        if task_id not in {r["id"] for r in self.admin_tasks(services_list)}:  # gone: nothing more is asked
            return None
        t = self._send(self._service(services_list), "GET", f"/ScheduledTasks/{task_id}")
        if not isinstance(t, dict) or not t.get("Id"):
            return None
        trig = [x for x in t.get("Triggers") or [] if isinstance(x, dict)]
        first = trig[0] if trig else {}
        kind = first.get("Type")
        out = {"name": str(t.get("Name") or "")[:120], "how": "manual", "hours": 24, "day": "every", "at": "03:00",
               "words": _trigger_words(trig), "more": len(trig) > 1, "limit": first.get("MaxRuntimeTicks")}
        if kind == "StartupTrigger":
            out["how"] = "startup"
        elif kind == "IntervalTrigger":
            out.update(how="interval", hours=max(1, min(168, round((first.get("IntervalTicks") or 0) / 36_000_000_000))))
        elif kind in ("DailyTrigger", "WeeklyTrigger"):
            out.update(how="time", at=_clock(first.get("TimeOfDayTicks")),
                       day=first.get("DayOfWeek") if kind == "WeeklyTrigger" and first.get("DayOfWeek") in self.DAYS else "every")
        return out

    def admin_task_when_set(self, services_list, task_id, how):
        now = self.admin_task_when(services_list, task_id)
        if now is None:
            return None
        kind = how.get("how")
        if kind == "manual":
            triggers = []
        elif kind == "startup":
            triggers = [{"Type": "StartupTrigger"}]
        elif kind == "interval":
            hours = how.get("hours")
            if not isinstance(hours, int) or isinstance(hours, bool) or not 1 <= hours <= 168:
                raise ValueError("Enter the hours between runs from 1 to 168")
            triggers = [{"Type": "IntervalTrigger", "IntervalTicks": hours * 36_000_000_000}]
        elif kind == "time":
            m = re.match(r"^([01]\d|2[0-3]):([0-5]\d)$", str(how.get("at") or ""))
            day = how.get("day")
            if not m or day not in ("every",) + self.DAYS:
                raise ValueError("Choose the day and enter the time, such as 03:00")
            ticks = (int(m.group(1)) * 60 + int(m.group(2))) * 600_000_000
            triggers = [{"Type": "DailyTrigger", "TimeOfDayTicks": ticks} if day == "every" else {"Type": "WeeklyTrigger", "DayOfWeek": day, "TimeOfDayTicks": ticks}]
        else:
            raise ValueError("Choose when it runs")
        if isinstance(now.get("limit"), int) and not isinstance(now["limit"], bool) and now["limit"] > 0:
            for t in triggers:  # the longest a run may take, as the server had it (Emby and Jellyfin, DASH-888)
                t["MaxRuntimeTicks"] = now["limit"]
        self._send(self._service(services_list), "POST", f"/ScheduledTasks/{task_id}/Triggers", triggers)
        return self.admin_task_when(services_list, task_id)

    def admin_tasks(self, services_list):
        out = []
        for t in self._send(self._service(services_list), "GET", "/ScheduledTasks?isHidden=false") or []:
            if not isinstance(t, dict) or not t.get("Id"):
                continue
            last = t.get("LastExecutionResult") or {}
            out.append({"id": str(t["Id"]), "name": str(t.get("Name") or ""), "group": str(t.get("Category") or ""),
                        "state": "running" if t.get("State") == "Running" else "idle",
                        "last": f"{last.get('Status', '')} {str(last.get('EndTimeUtc') or '')[:16].replace('T', ' ')}".strip(),
                        "when": _trigger_words(t.get("Triggers"))})
        return out

    def admin_run_task(self, services_list, task_id):
        if not re.match(r"^[0-9A-Za-z-]{1,64}$", str(task_id)):
            raise ValueError("That is not a task")
        self._send(self._service(services_list), "POST", f"/ScheduledTasks/Running/{task_id}")
        return {"asked": True}

    def admin_activity(self, services_list, limit=40):
        got = self._send(self._service(services_list), "GET", f"/System/ActivityLog/Entries?limit={max(1, min(int(limit), 100))}") or {}
        return [{"when": str(e.get("Date") or "")[:16].replace("T", " "), "what": str(e.get("Name") or ""), "who": str(e.get("ShortOverview") or ""),
                 "kind": str(e.get("Severity") or "Information")} for e in (got.get("Items") or []) if isinstance(e, dict)]

    def admin_logs(self, services_list):
        rows = self._send(self._service(services_list), "GET", "/System/Logs") or []
        return sorted(({"name": str(r.get("Name") or ""), "size": int(r.get("Size") or 0), "when": str(r.get("DateModified") or "")[:16].replace("T", " ")}
                       for r in rows if isinstance(r, dict) and r.get("Name")), key=lambda r: r["when"], reverse=True)[:60]

    def admin_log(self, services_list, name, lines=300):
        if not re.match(r"^[A-Za-z0-9._ -]{1,120}$", str(name)) or ".." in str(name):
            raise ValueError("That is not a log file")
        got = self._send(self._service(services_list), "GET", "/System/Logs/Log?name=" + urllib.parse.quote(str(name)))
        return "\n".join(str(got).splitlines()[-max(1, min(int(lines), 1000)):])

    def users(self, services_list):
        rows = self._send(self._service(services_list), "GET", "/Users") or []
        return [{"id": str(r.get("Id") or ""), "name": str(r.get("Name") or ""),
                 "admin": bool((r.get("Policy") or {}).get("IsAdministrator"))} for r in rows if isinstance(r, dict)]

    def admin_users(self, services_list):
        rows = self._send(self._service(services_list), "GET", "/Users") or []
        out = []
        for r in rows:
            if not isinstance(r, dict) or not USER_ID.match(str(r.get("Id") or "")):
                continue
            pol = r.get("Policy") if isinstance(r.get("Policy"), dict) else {}
            out.append({"id": str(r["Id"]), "name": str(r.get("Name") or "")[:80], "admin": pol.get("IsAdministrator") is True,
                        "paused": pol.get("IsDisabled") is True, "hidden": pol.get("IsHidden") is True,
                        "seen": str(r.get("LastActivityDate") or r.get("LastLoginDate") or "")[:30]})
        return out

    def admin_users_change(self, services_list, ids, what):
        found = self._service(services_list)
        plan = plan_users(self.admin_users(services_list), ids, what)
        done = 0
        for u in plan["do"]:
            if what == "remove":
                self._send(found, "DELETE", f"/Users/{u['id']}")
            else:
                now = self._send(found, "GET", f"/Users/{u['id']}") or {}
                policy = dict(now.get("Policy") or {}) if isinstance(now, dict) else {}
                policy.update({"pause": {"IsDisabled": True}, "resume": {"IsDisabled": False}, "admin": {"IsAdministrator": True},
                               "not_admin": {"IsAdministrator": False}}[what])
                self._send(found, "POST", f"/Users/{u['id']}/Policy", policy)
            done += 1
        return {"changed": done, "skipped": plan["skipped"], "done": [{"id": u["id"], "name": u["name"]} for u in plan["do"]]}

    # Settings Starboard changes, each applied at once (#299): (key, source, the server's name for it, words, kind, choices, hint, asks first)
    SOURCES = {"encoding": ("/System/Configuration/encoding", "/System/Configuration/encoding"),
               "network": ("/System/Configuration/network", "/System/Configuration/network"),
               "system": ("/System/Configuration", "/System/Configuration"),
               "branding": ("/Branding/Configuration", "/System/Configuration/branding")}
    SETTING_FIELDS = {
        "playback": (
            ("hardware", "encoding", "HardwareAccelerationType", "Hardware that converts video", "choice",
             [["none", "None, use the processor"], ["vaapi", "VAAPI"], ["qsv", "Intel Quick Sync"], ["nvenc", "NVIDIA NVENC"], ["amf", "AMD AMF"],
              ["rkmpp", "Rockchip"], ["v4l2m2m", "V4L2"], ["videotoolbox", "Apple VideoToolbox"]],
             "Choose the one that matches the chip. The server's container needs that chip passed to it.", False),
            ("hardware_encoding", "encoding", "EnableHardwareEncoding", "Encode on the hardware too", "switch", None, "Off keeps encoding on the processor.", False),
            ("tone_mapping", "encoding", "EnableTonemapping", "Tone mapping for HDR video", "switch", None, "Makes HDR video look right on a screen that is not HDR.", False),
            ("throttling", "encoding", "EnableThrottling", "Pause conversion when it is ahead of the viewer", "switch", None, "Saves processor time.", False)),
        "network": (
            ("remote", "network", "EnableRemoteAccess", "Allow remote access", "switch", None, "Off stops every connection from outside your home network.", True),
            ("upnp", "network", "EnableUPnP", "Open the port on the router by UPnP", "switch", None, "Only if your router allows it.", True),
            ("http_port", "network", "InternalHttpPort", "Port", "fact", None, "Change it in Jellyfin's Dashboard, Networking.", False),
            ("https", "network", "RequireHttps", "HTTPS required", "fact", None, "Change it in Jellyfin's Dashboard, Networking.", False)),
        "branding": (
            ("name", "system", "ServerName", "Server name", "text", None, "Shown to people when they choose a server.", False),
            ("message", "branding", "LoginDisclaimer", "Message on the sign-in page", "text", None, "Leave it empty for none.", False)),
    }
    TEXT_LIMIT = 300

    def _source(self, found, src):
        got = self._send(found, "GET", self.SOURCES[src][0])
        return got if isinstance(got, dict) else {}

    def _settings(self, services_list, part):
        found = self._service(services_list)
        cache, out = {}, []
        for key, src, jf, label, kind, choices, hint, confirm in self.SETTING_FIELDS[part]:
            obj = cache.setdefault(src, self._source(found, src))
            raw = obj.get(jf)
            value = bool(raw) if kind == "switch" else ("yes" if raw is True else "no" if raw is False else str(raw if raw is not None else "")[:self.TEXT_LIMIT])
            out.append({"key": key, "label": label, "hint": hint, "kind": kind, "choices": choices or [], "value": value, "confirm": confirm})
        return out

    def admin_playback(self, services_list):
        return self._settings(services_list, "playback")

    def admin_network(self, services_list):
        return self._settings(services_list, "network")

    def admin_branding(self, services_list):
        return self._settings(services_list, "branding")

    def admin_setting_set(self, services_list, part, key, value):
        field = next((f for f in self.SETTING_FIELDS.get(part, ()) if f[0] == key), None)
        if field is None or field[4] == "fact":
            raise ValueError("That setting is not one Starboard changes")
        _k, src, jf, _label, kind, choices, _hint, _confirm = field
        if kind == "switch":
            if not isinstance(value, bool):
                raise ValueError("Choose on or off")
        elif kind == "choice":
            if value not in [c[0] for c in choices]:
                raise ValueError("Choose one of the choices")
        else:
            if not isinstance(value, str) or len(value) > self.TEXT_LIMIT or any(ord(c) < 32 for c in value):
                raise ValueError(f"Enter text of up to {self.TEXT_LIMIT} characters on one line")
            value = value.strip()
            if key == "name" and not value:
                raise ValueError("The server needs a name")
        found = self._service(services_list)
        obj = dict(self._source(found, src))
        obj[jf] = value  # the whole object goes back with the one change, as the server's own page does
        self._send(found, "POST", self.SOURCES[src][1], obj)
        return next(r for r in self._settings(services_list, part) if r["key"] == key)

    DEVICE_ID = re.compile(r"^[0-9A-Za-z._:-]{1,128}$")

    def admin_devices(self, services_list):
        got = self._send(self._service(services_list), "GET", "/Devices") or {}
        rows = got.get("Items") if isinstance(got, dict) else got
        out = []
        for r in rows or []:
            if isinstance(r, dict) and self.DEVICE_ID.match(str(r.get("Id") or "")):
                out.append({"id": str(r["Id"]), "name": str(r.get("Name") or "")[:80], "app": str(r.get("AppName") or "")[:60],
                            "version": str(r.get("AppVersion") or "")[:30], "user": str(r.get("LastUserName") or "")[:60],
                            "seen": str(r.get("DateLastActivity") or "")[:30]})
        return out

    def admin_devices_change(self, services_list, ids, what):
        if what != "remove":
            raise ValueError("Starboard signs devices out; nothing else")
        found = self._service(services_list)
        rows = {r["id"]: r for r in self.admin_devices(services_list)}
        wanted = _clean_ids(ids, self.DEVICE_ID)
        do, skipped = [], []
        for i in wanted:
            (do if i in rows else skipped).append(rows[i] if i in rows else {"id": i, "name": "", "why": "That device is not there any more"})
        for r in do:
            self._send(found, "DELETE", "/Devices?id=" + urllib.parse.quote(r["id"], safe=""))
        return {"changed": len(do), "skipped": skipped, "done": [{"id": r["id"], "name": r["name"]} for r in do]}

    @staticmethod
    def _handle(token):
        import hashlib
        return hashlib.sha256(token.encode()).hexdigest()[:12]

    def _keys(self, found):
        got = self._send(found, "GET", "/Auth/Keys") or {}
        rows = got.get("Items") if isinstance(got, dict) else got
        return [(str(r["AccessToken"]), r) for r in rows or [] if isinstance(r, dict) and r.get("AccessToken")]

    def admin_keys(self, services_list):
        found = self._service(services_list)
        return [{"id": self._handle(t), "app": str(r.get("AppName") or "")[:60], "made": str(r.get("DateCreated") or "")[:30], "own": t == found.get("api_key")}
                for t, r in self._keys(found)]  # never the key itself

    def admin_keys_change(self, services_list, ids, what):
        if what != "revoke":
            raise ValueError("Starboard revokes keys; nothing else")
        found = self._service(services_list)
        have = {self._handle(t): (t, r) for t, r in self._keys(found)}
        do, skipped = [], []
        for i in _clean_ids(ids, re.compile(r"^[0-9a-f]{12}$")):
            if i not in have:
                skipped.append({"id": i, "name": "", "why": "That key is not there any more"})
            elif have[i][0] == found.get("api_key"):
                skipped.append({"id": i, "name": str(have[i][1].get("AppName") or ""), "why": "That is the key Starboard uses, so it stays"})
            else:
                do.append(i)
        for i in do:
            self._send(found, "DELETE", "/Auth/Keys/" + urllib.parse.quote(have[i][0], safe=""))
        return {"changed": len(do), "skipped": skipped, "done": [{"id": i, "name": str(have[i][1].get("AppName") or "")} for i in do]}

    def admin_backups(self, services_list):
        try:
            got = self._send(self._service(services_list), "GET", "/Backup") or []
        except services.ServiceError as e:
            raise services.ServiceError(f"{self.name} did not give its backups. They need Jellyfin 10.11 or later ({e})") from None
        rows = got if isinstance(got, list) else []
        out = [{"name": os.path.basename(str(r.get("Path") or ""))[:120], "made": str(r.get("DateCreated") or "")[:30],
                "what": ("Server " + str(r.get("ServerVersion"))) if r.get("ServerVersion") else ""} for r in rows if isinstance(r, dict) and r.get("Path")]
        return sorted(out, key=lambda r: r["made"], reverse=True)

    def admin_backup_create(self, services_list):
        self._send(self._service(services_list), "POST", "/Backup/Create", {"Metadata": True, "Trickplay": False, "Subtitles": True, "Database": True})
        return {"asked": True}

    def sign_in_check(self, services_list):
        try:
            info = self._send(self._service(services_list), "GET", "/System/Info")
        except services.ServiceError as e:
            return {"ok": False, "why": str(e)}
        return {"ok": True, "why": "", "name": (info or {}).get("ServerName") or self.name, "version": (info or {}).get("Version", "")}


class Jellyfin(MediaBrowser):
    id = "jellyfin"
    name = "Jellyfin"
    service_type = "jellyfin"
    page = PAGE
    capabilities = ("admin_libraries", "admin_tasks", "admin_activity", "admin_logs", "admin_users", "admin_playback", "admin_devices", "admin_network", "admin_keys", "admin_branding", "admin_backups", "play", "watched", "restart", "own_plugins", "conversion_test", "live_tv", "libraries_add", "first_run",
                    "history_import", "user_defaults", "metadata_folder", "detect", "updates")
    shared_actions = (("libraries", "add"), ("libraries", "edit"), ("libraries", "remove"), ("people", "access"), ("tasks", "schedule"))
    admin_coverage_rows = (
        ("Libraries: list, scan new and changed files, refresh everything", "starboard", "On this tab, under Administration.", ""),
        ("Libraries: add, rename or remove one, and change its folders", "starboard", "On this tab, under Administration, Libraries.", ""),
        ("Libraries: the options of each, such as subtitle downloads and trickplay", "later", "Not in Starboard yet. Use Jellyfin's Dashboard, Libraries.", "/web/#/dashboard/libraries"),
        ("People: their passwords", "starboard", "Settings, People makes and changes a password for each person.", ""),
        ("People: pause or resume an account, make or end an administrator, remove an account", "starboard", "On this tab, under Administration, People.", ""),
        ("People: the libraries each can use, the highest rating, download and delete rights, and streams at once", "starboard", "On this tab, under Administration, People, Change access.", ""),
        ("People: add an account", "starboard", "Settings, People adds a person to every app at once.", ""),
        ("Scheduled tasks: read, and run now", "starboard", "On this tab, under Administration.", ""),
        ("Scheduled tasks: change when they run", "starboard", "On this tab, under Administration, Scheduled tasks, Change when.", ""),
        ("Activity and server logs", "starboard", "On this tab, under Administration.", ""),
        ("Video conversion: test which kind works", "starboard", "System, Overview has the test.", ""),
        ("Video conversion: the kind of hardware, hardware encoding, tone mapping and throttling", "starboard", "On this tab, under Administration, Video conversion.", ""),
        ("Video conversion: the temporary folder, thread count and every other option", "server", "Rare, and a wrong thread count can stall playback, so these stay in Jellyfin's Dashboard, Playback.", "/web/#/dashboard/playback/transcoding"),
        ("Remote access and UPnP", "starboard", "On this tab, under Administration, Network.", ""),
        ("Ports, subnets, the base address and HTTPS", "later", "Not in Starboard yet. Use Jellyfin's Dashboard, Networking.", "/web/#/dashboard/networking"),
        ("Jellyfin's own plug-ins and their updates", "starboard", "Settings, Apps, Jellyfin, Recommended plug-ins, and Ready to update.", ""),
        ("Devices: list and sign out", "starboard", "On this tab, under Administration, Devices.", ""),
        ("API keys: list and revoke (a key is never shown)", "starboard", "On this tab, under Administration, API keys. Jellyfin shows a new key only in its own Dashboard.", ""),
        ("API keys: make a new one", "later", "Use Jellyfin's Dashboard, API Keys.", "/web/#/dashboard/keys"),
        ("Server name and the sign-in message", "starboard", "On this tab, under Administration, Server name and sign-in message.", ""),
        ("Language, custom style and the rest of the General settings", "server", "Custom style is free text Starboard cannot check, so these stay in Jellyfin's Dashboard, General.", "/web/#/dashboard/settings"),
        ("Update the server", "starboard", "Ready to update changes its container and waits while anyone is watching.", ""),
        ("Restart", "starboard", "System, Restart where needed.", ""),
        ("Backup of the server's own data: list and make one", "starboard", "On this tab, under Administration, Backups. Needs Jellyfin 10.11 or later and has not been tried on a real one yet.", ""),
        ("Backup of the server's own data: restore one", "server", "A restore restarts the server, so it stays in Jellyfin's Dashboard, Backups. Starboard's backups also copy its settings folder.", "/web/#/dashboard/backups"),
    )

    def _headers(self, service):
        return {"Authorization": f'MediaBrowser Token="{service.get("api_key", "")}"', "Accept": "application/json", "User-Agent": services.USER_AGENT}

    def legacy_status(self, services_list):
        return services.jellyfin(services_list)

    def keys_needed(self):
        return [{"what": "API key", "where": "Dashboard, API keys", "kept": "Settings, Apps"}]


ADAPTERS = {Jellyfin.id: Jellyfin}
from .mediaservers import emby as _emby, plex as _plex  # noqa: E402 - the others, which need the classes above
ADAPTERS.update({_emby.Emby.id: _emby.Emby, _plex.Plex.id: _plex.Plex})


_CONTAINER = {}  # plug-in id: (its manifest's modified time, the adapter class or None)


def container_adapters():
    """The media servers that are plug-ins with their own container (API 1.27): one adapter class for each added plug-in that
    says provides "media-server" and passes the manifest checks. Made from the saved manifests, kept until a manifest changes;
    without a running server (unit tests of the settings alone) there are none."""
    where_data = _data_dir()
    if where_data is None:
        return {}
    from . import media_server_manifest, plugins, plugins_admin as pa
    try:
        names = sorted(os.listdir(pa.root(where_data)))
    except OSError:
        return {}
    out = {}
    for pid in names:
        if pid in ADAPTERS or not re.match(plugins.ID, pid):
            continue
        path = os.path.join(pa.folder(where_data, pid), "manifest.json")
        try:
            mtime = os.stat(path).st_mtime_ns
        except OSError:
            continue
        hit = _CONTAINER.get(pid)
        if hit is None or hit[0] != mtime or hit[2] != where_data:
            m = pa._read_kept(path)
            cls = None
            if isinstance(m, dict) and m.get("provides") == "media-server" and not media_server_manifest.problems(m, m.get("permissions") or [], False):
                from .mediaservers import container
                cls = container.make(where_data, m)
            hit = _CONTAINER[pid] = (mtime, cls, where_data)
        if hit[1]:
            out[pid] = hit[1]
    return out


def all_adapters():
    """Every media server Starboard can use: the built-in ones, then the added plug-ins with their own container."""
    return {**ADAPTERS, **container_adapters()}


def _data_dir():
    """Starboard's data folder as the running server named it (config.RUNNING_DATA_DIR, set once at start), or None
    when none is running (unit tests of the settings alone) or the folder is gone."""
    from . import config
    one = getattr(config, "RUNNING_DATA_DIR", None)
    return one if one and os.path.isdir(one) else None


def is_added(data, pid):
    """True when the media server plug-in `pid` is added (any state: a server that is added and not yet set up still has
    its tab, so it can be set up). Removing the plug-in is the one thing that hides a media server's menu entry, panel,
    Play and Watched; the media server itself and its data are never touched. Without a running server it is True."""
    where_data = _data_dir()
    if where_data is None or not pid:
        return True
    from . import plugins_admin as pa
    if os.path.isfile(os.path.join(pa.folder(where_data, pid), "manifest.json")):
        return True
    # No record. Jellyfin's is made on the first page that asks (pa.ensure_default_once), so until then it counts as added,
    # unless it was removed on purpose (its folder is set aside in .removed). Nothing is written here.
    if pid != DEFAULT:
        return False
    try:
        return not any(n.startswith(f"{pid}-") for n in os.listdir(os.path.join(pa.root(where_data), ".removed")))
    except OSError:
        return True


def active_id(data):
    """The id of the active media server from the settings (`extras.media_server`): "jellyfin" when it is not set, or
    "" for none. An id this Starboard does not have is treated as none, never as an error. One that is not added as a
    plug-in is none too (#296): its menu entry, panel, Play and Watched are gone until the plug-in is added again."""
    extras = (data or {}).get("extras") or {}
    chosen = extras.get("media_server") if isinstance(extras, dict) else None
    if chosen is None or chosen == "":
        chosen = DEFAULT if chosen is None else ""
    if not (isinstance(chosen, str) and chosen in all_adapters()):
        return ""
    return chosen if is_added(data, chosen) else ""


def any_added(data):
    """True when at least one media server plug-in is added: the menu keeps the Media server tab while there is one to
    use or to switch to, and drops it when there is none (#296)."""
    return any(is_added(data, pid) for pid in all_adapters())


def active(data):
    """The active adapter, or None when there is no media server."""
    cls = all_adapters().get(active_id(data))
    return cls() if cls else None


BACK_HOURS = 24  # the way back after a change: one step for this long (design, section 4)


def back_info(data, now=None):
    """The way back after a change, while it lasts: {"id", "name", "until"} (id "" is no media server), else None."""
    extras = (data or {}).get("extras") or {}
    raw = extras.get("media_server_back") if isinstance(extras, dict) else None
    if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not isinstance(raw.get("at"), (int, float)):
        return None
    until = raw["at"] + BACK_HOURS * 3600
    if (now if now is not None else time.time()) >= until or (raw["id"] and raw["id"] not in all_adapters()) or raw["id"] == active_id(data):
        return None
    return {"id": raw["id"], "name": all_adapters()[raw["id"]].name if raw["id"] else "", "until": until}


def state(data, added=None, now=None):
    """What GET /api/media-server answers, from the settings alone (nothing is asked of the server): the active
    one, whether it is set up, the ones this Starboard has, which of them are added as plug-ins (`added`, when the
    caller knows) and the way back while there is one."""
    one = active(data)
    saved = (data or {}).get("services") or []
    have = bool(one and one.find_service(saved))
    return {"active": one.id if one else "", "name": one.name if one else "", "configured": have,
            "any_added": any_added(data),
            "capabilities": list(one.capabilities) if one else [], "page": one.page if one else "",
            # set_up: its address and key are saved; has_app: it is in Manage apps at all (with or without its key). A media
            # server that is set up and not the active one is "installed, not in use" (DASH-586).
            "available": [{"id": c.id, "name": c.name, "page": c.page, "capability_rows": c().capability_rows(), "set_up": bool(c().find_service(saved)),
                           "has_app": any(isinstance(x, dict) and x.get("type") == c.service_type and x.get("enabled", True) and x.get("url") for x in saved)}
                          for c in all_adapters().values()],
            "added": sorted(added if added is not None else all_adapters()), "back": back_info(data, now)}


def status_for_pages(data):
    """The answer of GET /api/jellyfin: the active adapter's, as the pages have always had it. With no media server
    (or one this Starboard does not know) there is nothing configured."""
    one = active(data)
    if one is None:
        return {"configured": False}
    return one.legacy_status((data or {}).get("services") or [])


def in_use(data, pid):
    """True when the plug-in `pid` is the media server in use (the active one). A media server plug-in that is in use
    cannot be turned off or removed: choose another one, or none, first (Settings, Apps, the media server tab)."""
    return bool(pid) and active_id(data) == pid


def check(data, wanted):
    """Asks the media server `wanted` whether it answers, and what it found, in words for people. Nothing is changed.
    Returns {ok, name, said, libraries}; never raises for a server that does not answer."""
    cls = all_adapters().get(wanted)
    if cls is None:
        raise LookupError("Starboard does not have that media server")
    one = cls()
    got = one.sign_in_check((data or {}).get("services") or [])
    if not got.get("ok"):
        return {"ok": False, "name": one.name, "said": got.get("why") or f"{one.name} did not answer", "libraries": []}
    try:
        libs = [x["name"] for x in one.libraries((data or {}).get("services") or []) if x.get("name")]
    except services.ServiceError:
        libs = []
    said = f"It answered{(' (version ' + got['version'] + ')') if got.get('version') else ''}. " + (
        f"It has {len(libs)} {'library' if len(libs) == 1 else 'libraries'}: {', '.join(libs[:8])}{' and more' if len(libs) > 8 else ''}." if libs
        else "It lists no libraries yet.")
    return {"ok": True, "name": got.get("name") or one.name, "said": said, "libraries": libs[:50]}


def choose(cfg, wanted, added, now=None):
    """Makes `wanted` the active media server ("" is none) and keeps the way back to the one before for 24 hours.
    A media server is asked first (check): if it does not answer, nothing changes. `added` lists the ids of media
    server plug-ins that are added and active. Never switches by itself. Raises LookupError for a server Starboard does
    not have and ValueError, in words, for one that is not added or does not answer. Returns {changed, said}."""
    if wanted and wanted not in all_adapters():
        raise LookupError("Starboard does not have that media server")
    before = active_id(cfg.data)
    if wanted == before:
        return {"changed": False, "said": f"{all_adapters()[wanted].name if wanted else 'No media server'} is already in use"}
    if wanted:
        name = all_adapters()[wanted].name
        if wanted not in added:
            raise ValueError(f"{name} is not added as a plug-in yet. Add it from the catalogue's Media servers first")
        got = check(cfg.data, wanted)
        if not got["ok"]:
            kept = all_adapters()[before].name if before else "No media server"
            raise ValueError(f"{name} did not answer: {got['said']} Nothing changed: {kept} stays in use")
    _write(cfg, wanted, {"id": before, "at": now if now is not None else time.time()})
    if not wanted:
        return {"changed": True, "said": f"No media server is in use now. {all_adapters()[before].name} stays added; you can go back to it for 24 hours"}
    return {"changed": True, "said": f"{all_adapters()[wanted].name} answered and is now your media server" + (
        f". {all_adapters()[before].name} stays added; you can go back to it for 24 hours" if before else "")}


def go_back(cfg, now=None):
    """The one step back, while it lasts. It does not ask the old server first (it was the one in use before), so a
    person is never stuck; the pages show whether it answers."""
    back = back_info(cfg.data, now)
    if not back:
        raise ValueError("There is nothing to go back to. The way back lasts 24 hours after a change")
    before = active_id(cfg.data)
    _write(cfg, back["id"], {"id": before, "at": now if now is not None else time.time()})
    return {"changed": True, "said": f"{back['name'] or 'No media server'} is your media server again" if back["id"]
            else "No media server is in use now"}


def _write(cfg, wanted, back):
    """One write for the choice and the way back, under the settings lock."""
    with cfg.lock:
        cfg.data["extras"]["media_server"] = wanted
        cfg.data["extras"]["media_server_back"] = back
        cfg.save()
    services.forget()  # the dashboard's panel and System ask the new one at once, not from a saved answer


def watching(data, app_id):
    """How many people are watching now on the media server whose app is `app_id`, or 0 when it is not the media server in use,
    does not answer or nobody is. Asked only when an update of that app is about to start (DASH-566), so nothing runs at rest."""
    one = active(data)
    saved = (data or {}).get("services") or []
    mine = next((x for x in saved if isinstance(x, dict) and x.get("id") == app_id and one and x.get("type") == one.service_type), None)
    if not one or not mine:
        return 0
    try:
        return len(one.playing(saved))
    except (services.ServiceError, OSError, ValueError):
        return 0


# The parts the Administration tab reads here. Libraries, tasks, people, devices, keys and backups are the shared pages,
# through the media server adapter (app_adapters/media.py, DASH-857).
ADMIN_PARTS = {"activity": "admin_activity", "logs": "admin_logs", "playback": "admin_playback", "network": "admin_network", "branding": "admin_branding"}
SETTING_PARTS = ("playback", "network", "branding")  # parts that are a few settings, each applied at once


def admin_overview(data):
    """What the Administration part of the media server tab draws, from the settings alone (nothing is asked of the server): the
    server in use, which parts it offers, and for every job where it is done (admin_coverage)."""
    one = active(data)
    if one is None:
        return {"active": "", "name": "", "parts": [], "coverage": []}
    return {"active": one.id, "name": one.name, "parts": [p for p, c in ADMIN_PARTS.items() if c in one.capabilities], "coverage": one.admin_coverage()}


def admin_read(data, part, name=""):
    """One part of the administration, read from the media server in use only now, when a person asks. Raises LookupError (no
    media server, or no such part), ValueError (a name that is not allowed) and services.ServiceError (it did not answer)."""
    one = active(data)
    if one is None:
        raise LookupError("No media server is in use")
    saved = (data or {}).get("services") or []
    if part == "log":
        if "admin_logs" not in one.capabilities:
            raise LookupError(f"{one.name} does not give Starboard its logs")
        return {"name": name, "text": one.admin_log(saved, name)}
    if part not in ADMIN_PARTS or ADMIN_PARTS[part] not in one.capabilities:
        raise LookupError(f"{one.name} does not give Starboard that")
    return {"rows": getattr(one, "admin_" + part)(saved)}






def _active_with(data, cap):
    one = active(data)
    if one is None:
        raise LookupError("No media server is in use")
    if cap not in one.capabilities:
        raise LookupError(f"{one.name} does not give Starboard that")
    return one, (data or {}).get("services") or []


def admin_setting(data, part, key, value, confirm=False):
    """One setting of playback, network or branding, changed at once. A setting that can cut people off (remote access, UPnP) needs
    `confirm`. Returns {said, setting}. Raises LookupError, ValueError (in words) and services.ServiceError."""
    if part not in SETTING_PARTS:
        raise LookupError("No such part")
    one, saved = _active_with(data, ADMIN_PARTS[part])
    field = next((f for f in one.SETTING_FIELDS.get(part, ()) if f[0] == key), None)
    if field is not None and field[7] and confirm is not True:
        raise ValueError("Confirm the change first")
    got = one.admin_setting_set(saved, part, key, value)
    shown = "on" if got["value"] is True else "off" if got["value"] is False else (dict(got["choices"]).get(got["value"]) or got["value"] or "empty")
    return {"said": f"{got['label']} is now {shown} in {one.name}", "setting": got, "label": got["label"]}






def comparison():
    """The measured comparison of Jellyfin, Plex and Emby (DASH-580), from the small file kept with Starboard (measured once, on
    the date it says; tools/bench/bench.sh makes the figures). Read when asked and not kept: nothing is measured here."""
    import json
    import os
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "media_server_comparison.json"), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {"servers": [], "method": "", "caveat": ""}
    return got if isinstance(got, dict) else {"servers": [], "method": "", "caveat": ""}
