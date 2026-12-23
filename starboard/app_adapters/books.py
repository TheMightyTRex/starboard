"""Audiobookshelf on the shared pages (DASH-863, batch A4 of the version 1 plan): its libraries (scan, add, change,
remove), its backups (make one now) and what it does by itself (a backup and each library's scan, run now or given a
time). Checked first on a real Audiobookshelf 3.0.0 (22 December 2026):

    GET    /api/libraries                       {libraries: [{id, name, mediaType, folders: [{fullPath}], settings, lastScan}]}
    GET    /api/libraries/<id>/items?limit=1    {total}   (limit=0 means every item, so 1)
    POST   /api/libraries/<id>/scan             "OK"
    POST   /api/libraries                       {name, mediaType, folders: [{fullPath}]}   (any path is taken, so Starboard checks it first)
    PATCH  /api/libraries/<id>                  {name, folders, settings: {autoScanCronExpression}}
    DELETE /api/libraries/<id>                  forgets the library and its items; no file is touched
    GET    /api/filesystem?path=/media          {directories: [{path}]}   (the folders Audiobookshelf can reach)
    GET    /api/backups, POST /api/backups      {backups: [{id, datePretty, fileSize, createdAt, serverVersion}]}
    POST   /api/authorize                       {serverSettings: {backupSchedule (cron or false), backupsToKeep}}
    PATCH  /api/settings                        {backupSchedule, backupsToKeep}

Every call carries the key Starboard made at first run as a bearer token, never in an address. A restore stays in
Audiobookshelf's own page: it replaces everything and restarts the server.
"""
import datetime
import json
import re
import urllib.parse
import urllib.request

from .. import services
from . import AppAdapter

TIMEOUT = 20
DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")  # cron's 0 to 6
KINDS = (("book", "Audiobooks and books"), ("podcast", "Podcasts and radio"))
SHARED_KIND = {"book": "audiobooks", "podcast": "podcasts"}  # the shared pages' words for them (SHARED_KINDS)
FOLDER = re.compile(r"^/[^\x00-\x1f]{0,499}$")
CRON = re.compile(r"^(\d{1,2}) (\d{1,2}) \* \* (\*|[0-6])$")  # the times Starboard sets: a minute, an hour, every day or one day


def _when(cron):
    """(words, form values) for a cron expression; one Starboard did not set is said as it is."""
    if not cron:
        return "Only when you run it", {"how": "manual", "day": "every", "at": "03:00"}
    m = CRON.match(str(cron).strip())
    if not m or int(m.group(1)) > 59 or int(m.group(2)) > 23:
        return f"On its own timetable ({str(cron)[:40]})", {"how": "time", "day": "every", "at": "03:00", "other": True}
    at = f"{int(m.group(2)):02d}:{int(m.group(1)):02d}"
    day = "every" if m.group(3) == "*" else DAYS[int(m.group(3))]
    return (f"Every day at {at}" if day == "every" else f"Every {day} at {at}"), {"how": "time", "day": day, "at": at}


def _cron(how):
    """The cron expression for the form's values, or None for only when you run it."""
    if how.get("how") != "time":
        return None
    hh, _, mm = str(how.get("at") or "03:00").partition(":")
    day = how.get("day") or "every"
    return f"{int(mm)} {int(hh)} * * " + ("*" if day == "every" else str(DAYS.index(day)))


def _iso(ms):
    try:
        return datetime.datetime.fromtimestamp(int(ms) / 1000, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if ms else ""
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def _size(n):
    n = int(n or 0)
    return f"{n / 1_048_576:.1f} MB" if n >= 1_048_576 else f"{max(1, round(n / 1024))} KB"


def _result(done, skipped):
    return {"changed": len(done), "skipped": skipped, "done": done}


class Audiobookshelf(AppAdapter):
    id = "audiobookshelf"
    name = "Audiobookshelf"
    service_type = "audiobookshelf"
    page = "/config"

    # The app, through services._fetch (its timing, its backing off and its words when the app does not answer) -------
    def _call(self, services_list, method, path, body=None):
        s = self.find_service(services_list)
        if s is None:
            raise services.ServiceError("Audiobookshelf is not set up yet. Add it with its API key in Settings, Apps")
        req = urllib.request.Request(s["url"].rstrip("/") + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {s['api_key']}", "Accept": "application/json",
                                              "Content-Type": "application/json", "User-Agent": services.USER_AGENT})
        return services._fetch(s, req, TIMEOUT)

    def _libraries(self, services_list):
        got = self._call(services_list, "GET", "/api/libraries")
        return [x for x in (got.get("libraries") if isinstance(got, dict) else None) or [] if isinstance(x, dict) and x.get("id")][:50]

    def _library(self, services_list, lib_id):
        return next((x for x in self._libraries(services_list) if str(x["id"]) == lib_id), None)

    def _server(self, services_list):
        got = self._call(services_list, "POST", "/api/authorize")
        return (got.get("serverSettings") if isinstance(got, dict) else None) or {}

    def version(self, services_list):
        got = self._call(services_list, "GET", "/status")
        return {"version": str((got or {}).get("serverVersion") or "") if isinstance(got, dict) else ""}

    # Libraries ------------------------------------------------------------------------------------------------------
    def libraries(self, services_list):
        out = []
        for x in self._libraries(services_list):
            try:
                got = self._call(services_list, "GET", f"/api/libraries/{urllib.parse.quote(str(x['id']), safe='')}/items?limit=1&minified=1")
                count = int(got.get("total")) if isinstance(got, dict) and got.get("total") is not None else None
            except (services.ServiceError, TypeError, ValueError):
                count = None
            out.append({"id": str(x["id"]), "name": str(x.get("name") or "")[:120],
                        "type": SHARED_KIND.get(x.get("mediaType"), str(x.get("mediaType") or "")),
                        "folders": [str(f.get("fullPath")) for f in x.get("folders") or [] if isinstance(f, dict) and f.get("fullPath")][:20],
                        "count": count})
        return out

    def libraries_scan(self, services_list, ids, how=""):
        rows = {str(x["id"]): x for x in self._libraries(services_list)}
        if not ids:  # every library
            for i in rows:
                self._call(services_list, "POST", f"/api/libraries/{urllib.parse.quote(i, safe='')}/scan")
            return _result([{"id": "", "name": "every library"}], [])
        done, skipped = [], []
        for i in ids[:50]:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
                continue
            self._call(services_list, "POST", f"/api/libraries/{urllib.parse.quote(i, safe='')}/scan")
            done.append({"id": i, "name": str(rows[i].get("name") or "")})
        return _result(done, skipped)

    def _reachable(self, services_list, folders):
        """Each folder checked against what Audiobookshelf itself can open: it takes any path, and a folder it cannot
        reach would leave an empty library. Raises ValueError with the words."""
        tidy = []
        for f in folders:
            f = str(f).strip().rstrip("/") or "/"
            if not FOLDER.match(f) or "/../" in f + "/" or f == "/":
                raise ValueError(f"{f} is not a folder. Enter each folder as it is inside Audiobookshelf, such as /media/audiobooks")
            parent = f.rsplit("/", 1)[0] or "/"
            got = self._call(services_list, "GET", "/api/filesystem?" + urllib.parse.urlencode({"path": parent}))
            have = {str(d.get("path")).rstrip("/") for d in (got.get("directories") if isinstance(got, dict) else None) or [] if isinstance(d, dict)}
            if f not in have:
                raise ValueError(f"Audiobookshelf cannot find {f}. Enter a folder it can reach, such as /media/audiobooks")
            if f not in tidy:
                tidy.append(f)
        return tidy

    def libraries_add_form(self, services_list, ids):
        return {"values": {"kind": "book"}, "schema": {"schema": 1, "id": "audiobookshelf.libraries.add", "title": "Add a library",
                "about": "Audiobookshelf adds the library and scans its folder. A large folder can take a while.",
                "groups": [{"id": "library", "title": "The new library", "fields": [
                    {"key": "name", "kind": "text", "label": "Name", "required": True, "max_length": 60,
                     "hint": "What people see in Audiobookshelf, such as Audiobooks or Children's books."},
                    {"key": "kind", "kind": "choice", "label": "What it holds", "required": True,
                     "choices": [{"value": k, "label": w} for k, w in KINDS],
                     "hint": "Podcasts and radio cannot be changed to books afterwards."},
                    {"key": "folder", "kind": "folder", "label": "Folder", "required": True,
                     "hint": "The folder inside Audiobookshelf, such as /media/audiobooks. You can add more folders afterwards."}]}]}}

    def libraries_add(self, services_list, ids, how=""):
        if not isinstance(how, dict) or not how.get("name") or how.get("kind") not in dict(KINDS):
            raise ValueError("Fill in the name, what it holds and its folder first")
        folders = self._reachable(services_list, [how.get("folder") or ""])
        same = next((x for x in self._libraries(services_list) if str(x.get("name") or "").lower() == how["name"].strip().lower()), None)
        if same is not None:
            raise ValueError(f"Audiobookshelf has a library named {same.get('name')} already. Choose another name")
        got = self._call(services_list, "POST", "/api/libraries",
                         {"name": how["name"].strip(), "mediaType": how["kind"], "folders": [{"fullPath": f} for f in folders]})
        if not isinstance(got, dict) or not got.get("id"):
            raise services.ServiceError("Audiobookshelf did not add the library")
        return _result([{"id": str(got["id"]), "name": str(got.get("name") or how["name"])}], [])

    def libraries_edit_form(self, services_list, ids):
        if len(ids) != 1:
            raise ValueError("Choose one library to change")
        row = next((r for r in self.libraries(services_list) if r["id"] == ids[0]), None)
        if row is None:
            raise LookupError("That library is not there any more")
        return {"values": {"name": row["name"], "folders": row["folders"]}, "schema": {"schema": 1, "id": "audiobookshelf.libraries.edit",
                "title": f"Change {row['name']}"[:120], "about": "Audiobookshelf scans the library again after a change.",
                "groups": [{"id": "library", "title": "Name and folders", "fields": [
                    {"key": "name", "kind": "text", "label": "Name", "required": True, "max_length": 60},
                    {"key": "folders", "kind": "list", "label": "Folders", "required": True, "max_items": 20, "max_length": 500,
                     "noun": "folder",
                     "hint": "Each folder inside Audiobookshelf, starting with /. Books in a folder you take away leave the library. The files stay on the disk."}]}]}}

    def libraries_edit(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:1]:
            was = self._library(services_list, i)
            if was is None:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
                continue
            if not isinstance(how, dict) or not how.get("name") or not how.get("folders"):
                raise ValueError("Fill in the name and folders first")
            folders = self._reachable(services_list, how["folders"])
            self._call(services_list, "PATCH", f"/api/libraries/{urllib.parse.quote(i, safe='')}",
                       {"name": how["name"].strip(), "folders": [{"fullPath": f} for f in folders]})
            self._call(services_list, "POST", f"/api/libraries/{urllib.parse.quote(i, safe='')}/scan")
            done.append({"id": i, "name": how["name"].strip()})
        return _result(done, skipped)

    def libraries_remove(self, services_list, ids, how=""):
        rows = {str(x["id"]): x for x in self._libraries(services_list)}
        done, skipped = [], []
        for i in ids[:20]:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
                continue
            self._call(services_list, "DELETE", f"/api/libraries/{urllib.parse.quote(i, safe='')}")
            done.append({"id": i, "name": str(rows[i].get("name") or "")})
        return _result(done, skipped)

    # Backups --------------------------------------------------------------------------------------------------------
    def _backups(self, services_list):
        got = self._call(services_list, "GET", "/api/backups")
        rows = [b for b in (got.get("backups") if isinstance(got, dict) else None) or [] if isinstance(b, dict) and b.get("id")]
        return sorted(rows, key=lambda b: int(b.get("createdAt") or 0), reverse=True)[:100]

    def backups(self, services_list):
        return [{"id": re.sub(r"[^0-9A-Za-z._:-]", "-", str(b["id"]))[:128], "name": str(b.get("filename") or f"{b['id']}.audiobookshelf")[:120],
                 "made": _iso(b.get("createdAt")),
                 "what": ", ".join(x for x in (_size(b.get("fileSize")), f"Audiobookshelf {b['serverVersion']}" if b.get("serverVersion") else "") if x)}
                for b in self._backups(services_list)]

    def backups_make(self, services_list, ids, how=""):
        self._call(services_list, "POST", "/api/backups")
        return {"changed": 1, "skipped": [], "done": [{"id": "new", "name": "a new backup"}]}

    # What it does by itself: a backup, and each library's scan -----------------------------------------------------
    def tasks(self, services_list):
        server = self._server(services_list)
        newest = next(iter(self._backups(services_list)), None)
        rows = [{"id": "backup", "name": "Make a backup", "group": "Backups", "state": "idle",
                 "when": _when(server.get("backupSchedule"))[0] + f", keeps {int(server.get('backupsToKeep') or 0)}",
                 "last": formatted(newest.get("createdAt")) if newest else ""}]
        for x in self._libraries(services_list):
            rows.append({"id": f"scan.{x['id']}", "name": f"Scan {x.get('name') or 'a library'}"[:120], "group": "Libraries", "state": "idle",
                         "when": _when((x.get("settings") or {}).get("autoScanCronExpression"))[0],
                         "last": formatted(x.get("lastScan"))})
        return rows

    def _task(self, services_list, task_id):
        if task_id == "backup":
            server = self._server(services_list)
            return {"id": "backup", "name": "Make a backup", "cron": server.get("backupSchedule"), "keep": int(server.get("backupsToKeep") or 0)}
        if task_id.startswith("scan."):
            x = self._library(services_list, task_id[5:])
            if x is not None:
                return {"id": task_id, "name": f"Scan {x.get('name') or 'a library'}", "cron": (x.get("settings") or {}).get("autoScanCronExpression")}
        return None

    def tasks_run(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:20]:
            t = self._task(services_list, i)
            if t is None:
                skipped.append({"id": i, "name": "", "why": "That task is not there any more"})
                continue
            if i == "backup":
                self._call(services_list, "POST", "/api/backups")
            else:
                self._call(services_list, "POST", f"/api/libraries/{urllib.parse.quote(i[5:], safe='')}/scan")
            done.append({"id": i, "name": t["name"]})
        return _result(done, skipped)

    def tasks_schedule_form(self, services_list, ids):
        if len(ids) != 1:
            raise ValueError("Choose one task")
        t = self._task(services_list, ids[0])
        if t is None:
            raise LookupError("That task is not there any more")
        words, values = _when(t["cron"])
        about = f"Now: {words}." + (" Saving replaces that timetable with the time below." if values.pop("other", False) else "")
        fields = [{"key": "how", "kind": "choice", "label": "Runs", "required": True, "choices": [
                      {"value": "time", "label": "At a set time"}, {"value": "manual", "label": "Only when you run it"}]},
                  {"key": "day", "kind": "choice", "label": "Day", "show_if": {"key": "how", "value": "time"},
                   "choices": [{"value": "every", "label": "Every day"}] + [{"value": d, "label": f"Every {d}"} for d in DAYS]},
                  {"key": "at", "kind": "time", "label": "Time", "show_if": {"key": "how", "value": "time"}, "hint": "In the server's time zone."}]
        if ids[0] == "backup":
            values["keep"] = int(self._server(services_list).get("backupsToKeep") or 2)
            fields.append({"key": "keep", "kind": "number", "label": "Backups to keep", "min": 1, "max": 50, "unit": "backups",
                           "hint": "Audiobookshelf deletes the oldest of its own backups when it has more."})
        else:
            about += " Audiobookshelf also notices new files by itself while it runs."
        return {"values": values, "schema": {"schema": 1, "id": "audiobookshelf.tasks.schedule", "title": f"When {t['name']} runs"[:120],
                                             "about": about, "groups": [{"id": "when", "title": "When it runs", "about": about, "fields": fields}]}}

    def tasks_schedule(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:1]:
            t = self._task(services_list, i)
            if t is None:
                skipped.append({"id": i, "name": "", "why": "That task is not there any more"})
                continue
            if not isinstance(how, dict) or how.get("how") not in ("time", "manual"):
                raise ValueError("Choose when it runs first")
            cron = _cron(how)
            if i == "backup":
                body = {"backupSchedule": cron or False}
                if how.get("keep"):
                    body["backupsToKeep"] = max(1, min(50, int(how["keep"])))
                self._call(services_list, "PATCH", "/api/settings", body)
            else:
                self._call(services_list, "PATCH", f"/api/libraries/{urllib.parse.quote(i[5:], safe='')}",
                           {"settings": {"autoScanCronExpression": cron}})
            now = self._task(services_list, i) or {}
            before, after = _when(t["cron"])[0], _when(now.get("cron"))[0]
            if i == "backup":
                before, after = f"{before}, keeps {t['keep']}", f"{after}, keeps {now.get('keep')}"
            done.append({"id": i, "name": t["name"], "before": before, "after": after})
        return _result(done, skipped)


def formatted(ms):
    """When something last happened, in the words the shared Tasks list shows (day and time, as Jellyfin's are)."""
    iso = _iso(ms)
    return iso[:16].replace("T", " ") if iso else ""
