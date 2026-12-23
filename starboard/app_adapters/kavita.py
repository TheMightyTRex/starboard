"""Kavita on the shared pages (DASH-863, batch A4): its libraries (scan, add, change, remove) and its tasks (run now,
and how often the scan, the backup and the clean-up run). Kavita runs in its plug-in, so it is reached the way plug-in
API 1.34 reaches it (plugin_app_ops.service_for: the plug-in's own container, and the key read from Kavita's own
database when asked), with the same headers and no redirects. One way into Kavita, not a second.

Checked on a real Kavita 0.9.1.4 (22 December 2026). Its token route (POST /api/Plugin/authenticate?apiKey=&pluginName=)
gives a sign-in token for the key; the key also works on its own in the x-api-key header, which is what is used here:

    GET  /api/Library/libraries                 [{id, name, type, folders, lastScanned, libraryFileTypes, ...}]
    GET  /api/Library/list?path=                [{name, fullPath}]   the folders Kavita can reach
    GET  /api/Library/metadata-providers?libraryType=   [ids]        the first is the one Kavita's own page picks
    POST /api/Library/create, /api/Library/update (the whole library, fileGroupTypes and excludePatterns required)
    DELETE /api/Library/delete?libraryId=      forgets the library; Kavita's media folder is read only, so no file goes
    POST /api/Library/scan?libraryId=&force=false, /api/Library/scan-all
    POST /api/Server/cleanup, backup-db, clear-cache, analyze-files
    GET  /api/Settings, POST /api/Settings (whole)   taskScan, taskBackup, taskCleanup: disabled, daily or weekly
    GET  /api/Server/jobs                       [{id, title, cron, lastExecutionUtc}]
    GET  /api/Server/server-info-slim           {kavitaVersion}
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from .. import services
from . import AppAdapter

TIMEOUT = 20
KINDS = ((0, "Manga"), (5, "Comics"), (2, "Books"), (4, "Light novels"), (3, "Pictures"))
SHARED_KIND = {0: "manga", 1: "comics", 5: "comics", 2: "books", 3: "photos", 4: "books"}
FREQ = {"disabled": "Only when you run it", "daily": "Every day", "weekly": "Every week"}
# Task id: (name, Kavita's run call, its setting, its job id in /api/Server/jobs)
TASKS = {"scan": ("Scan every library", "/api/Library/scan-all", "taskScan", "scan-libraries"),
         "backup": ("Back up Kavita's database", "/api/Server/backup-db", "taskBackup", "backup"),
         "cleanup": ("Clean up covers, cache and old backups", "/api/Server/cleanup", "taskCleanup", "cleanup"),
         "clear-cache": ("Clear the cache", "/api/Server/clear-cache", None, None),
         "analyse": ("Read every file's details again", "/api/Server/analyze-files", None, None)}
FOLDER = re.compile(r"^/[^\x00-\x1f]{0,499}$")


def _result(done, skipped):
    return {"changed": len(done), "skipped": skipped, "done": done}


class Kavita(AppAdapter):
    id = "kavita"
    name = "Kavita"
    service_type = "kavita"
    page = ""

    def find_service(self, services_list):
        """Kavita's plug-in, when it is installed (its key is read only when Kavita is asked something)."""
        from .. import app_adapters, plugins_admin
        data = app_adapters.DATA_DIR
        if not data:
            return None
        import os
        return {"plugin": "kavita"} if os.path.isfile(os.path.join(plugins_admin.folder(data, "kavita"), "manifest.json")) else None

    # The app, as API 1.34 reaches it --------------------------------------------------------------------------------
    def _call(self, services_list, method, path, body=None):
        from .. import app_adapters, plugin_app_ops
        try:
            s = plugin_app_ops.service_for(services_list, "kavita", app_adapters.DATA_DIR)
        except plugin_app_ops.NotSetUp as e:
            raise services.ServiceError(str(e)) from None
        entry = plugin_app_ops.registry()[0]["kavita"]
        headers = {**plugin_app_ops._headers(entry, s["api_key"]), "Content-Type": "application/json"}
        req = urllib.request.Request(s["url"] + path, method=method, headers=headers,
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with plugin_app_ops._opener().open(req, timeout=TIMEOUT) as r:  # the plug-in's own container  # nosec B310
                raw = r.read(4_000_000)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise services.ServiceError("Kavita refused Starboard's key. Finish setting Kavita up on its own page first") from None
            raise services.ServiceError(f"Kavita answered with error {e.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise services.ServiceError("Cannot reach Kavita. Check that its plug-in is running") from None
        try:
            return json.loads(raw) if raw[:1] in (b"[", b"{") else raw.decode("utf-8", "replace")
        except ValueError:
            raise services.ServiceError("Kavita sent something that is not JSON") from None

    def _libraries(self, services_list):
        got = self._call(services_list, "GET", "/api/Library/libraries")
        return [x for x in got if isinstance(x, dict) and isinstance(x.get("id"), int)][:50] if isinstance(got, list) else []

    def _library(self, services_list, lib_id):
        return next((x for x in self._libraries(services_list) if str(x["id"]) == lib_id), None)

    def version(self, services_list):
        got = self._call(services_list, "GET", "/api/Server/server-info-slim")
        return {"version": str(got.get("kavitaVersion") or "") if isinstance(got, dict) else ""}

    # Libraries ------------------------------------------------------------------------------------------------------
    def libraries(self, services_list):
        return [{"id": str(x["id"]), "name": str(x.get("name") or "")[:120], "type": SHARED_KIND.get(x.get("type"), "books"),
                 "folders": [str(f) for f in x.get("folders") or [] if isinstance(f, str)][:20], "count": None}
                for x in self._libraries(services_list)]

    def libraries_scan(self, services_list, ids, how=""):
        if not ids:
            self._call(services_list, "POST", "/api/Library/scan-all")
            return _result([{"id": "", "name": "every library"}], [])
        rows = {str(x["id"]): x for x in self._libraries(services_list)}
        done, skipped = [], []
        for i in ids[:50]:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
                continue
            self._call(services_list, "POST", f"/api/Library/scan?libraryId={int(i)}&force=false")
            done.append({"id": i, "name": str(rows[i].get("name") or "")})
        return _result(done, skipped)

    def _reachable(self, services_list, folders):
        tidy = []
        for f in folders:
            f = str(f).strip().rstrip("/") or "/"
            if not FOLDER.match(f) or "/../" in f + "/" or f == "/":
                raise ValueError(f"{f} is not a folder. Enter each folder as it is inside Kavita, such as /media/books")
            parent = f.rsplit("/", 1)[0] or "/"
            got = self._call(services_list, "GET", "/api/Library/list?" + urllib.parse.urlencode({"path": parent}))
            have = {str(d.get("fullPath")).rstrip("/") for d in got if isinstance(d, dict)} if isinstance(got, list) else set()
            if f not in have:
                raise ValueError(f"Kavita cannot find {f}. Enter a folder it can reach, such as /media/books")
            if f not in tidy:
                tidy.append(f)
        return tidy

    def libraries_add_form(self, services_list, ids):
        return {"values": {"kind": "0"}, "schema": {"schema": 1, "id": "kavita.libraries.add", "title": "Add a library",
                "about": "Kavita adds the library and scans its folder. A large folder can take a while.",
                "groups": [{"id": "library", "title": "The new library", "fields": [
                    {"key": "name", "kind": "text", "label": "Name", "required": True, "max_length": 60,
                     "hint": "What people see in Kavita, such as Manga or Comics."},
                    {"key": "kind", "kind": "choice", "label": "What it holds", "required": True,
                     "choices": [{"value": str(k), "label": w} for k, w in KINDS],
                     "hint": "Kavita reads names and numbers in a different way for each kind."},
                    {"key": "folder", "kind": "folder", "label": "Folder", "required": True,
                     "hint": "The folder inside Kavita, such as /media/books/manga. You can add more folders afterwards."}]}]}}

    def libraries_add(self, services_list, ids, how=""):
        if not isinstance(how, dict) or not how.get("name") or str(how.get("kind")) not in {str(k) for k, _ in KINDS}:
            raise ValueError("Fill in the name, what it holds and its folder first")
        folders = self._reachable(services_list, [how.get("folder") or ""])
        same = next((x for x in self._libraries(services_list) if str(x.get("name") or "").lower() == how["name"].strip().lower()), None)
        if same is not None:
            raise ValueError(f"Kavita has a library named {same.get('name')} already. Choose another name")
        kind = int(how["kind"])
        providers = self._call(services_list, "GET", f"/api/Library/metadata-providers?libraryType={kind}")
        provider = providers[0] if isinstance(providers, list) and providers and isinstance(providers[0], int) else 3
        # As Kavita's own page makes one: watched, on the home page and in search, with collections and reading lists.
        self._call(services_list, "POST", "/api/Library/create", {
            "name": how["name"].strip(), "type": kind, "folders": folders, "fileGroupTypes": [1, 2, 3, 4], "excludePatterns": [],
            "metadataProvider": provider, "folderWatching": True, "includeInDashboard": True, "includeInSearch": True,
            "manageCollections": True, "manageReadingLists": True, "allowMetadataMatching": True, "enableMetadata": True})
        made = next((x for x in self._libraries(services_list) if x.get("name") == how["name"].strip()), None)
        if made is None:
            raise services.ServiceError("Kavita did not add the library")
        return _result([{"id": str(made["id"]), "name": str(made["name"])}], [])

    def libraries_edit_form(self, services_list, ids):
        if len(ids) != 1:
            raise ValueError("Choose one library to change")
        row = next((r for r in self.libraries(services_list) if r["id"] == ids[0]), None)
        if row is None:
            raise LookupError("That library is not there any more")
        return {"values": {"name": row["name"], "folders": row["folders"]}, "schema": {"schema": 1, "id": "kavita.libraries.edit",
                "title": f"Change {row['name']}"[:120], "about": "Kavita scans the library again after a change.",
                "groups": [{"id": "library", "title": "Name and folders", "fields": [
                    {"key": "name", "kind": "text", "label": "Name", "required": True, "max_length": 60},
                    {"key": "folders", "kind": "list", "label": "Folders", "required": True, "max_items": 20, "max_length": 500, "noun": "folder",
                     "hint": "Each folder inside Kavita, starting with /. Series in a folder you take away leave the library. The files stay on the disk."}]}]}}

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
            body = {k: v for k, v in was.items() if k not in ("lastScanned", "coverImage", "libraryFileTypes")}
            body.update(name=how["name"].strip(), folders=folders, fileGroupTypes=was.get("libraryFileTypes") or [1, 2, 3, 4],
                        excludePatterns=was.get("excludePatterns") or [])
            self._call(services_list, "POST", "/api/Library/update", body)
            self._call(services_list, "POST", f"/api/Library/scan?libraryId={int(i)}&force=false")
            done.append({"id": i, "name": body["name"]})
        return _result(done, skipped)

    def libraries_remove(self, services_list, ids, how=""):
        rows = {str(x["id"]): x for x in self._libraries(services_list)}
        done, skipped = [], []
        for i in ids[:20]:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
                continue
            self._call(services_list, "DELETE", f"/api/Library/delete?libraryId={int(i)}")
            done.append({"id": i, "name": str(rows[i].get("name") or "")})
        return _result(done, skipped)

    # Tasks ----------------------------------------------------------------------------------------------------------
    def _settings(self, services_list):
        got = self._call(services_list, "GET", "/api/Settings")
        return got if isinstance(got, dict) else {}

    def tasks(self, services_list):
        settings = self._settings(services_list)
        jobs = self._call(services_list, "GET", "/api/Server/jobs")
        last = {j.get("id"): str(j.get("lastExecutionUtc") or "")[:16].replace("T", " ") for j in jobs if isinstance(j, dict)} if isinstance(jobs, list) else {}
        return [{"id": i, "name": name, "group": "Kept by itself" if key else "Only when you run it", "state": "idle",
                 "when": FREQ.get(str(settings.get(key) or ""), f"On its own timetable ({str(settings.get(key))[:40]})") if key else "Only when you run it",
                 "last": last.get(job, "") if job else ""}
                for i, (name, _, key, job) in TASKS.items()]

    def tasks_run(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:10]:
            if i not in TASKS:
                skipped.append({"id": i, "name": "", "why": "That task is not there any more"})
                continue
            self._call(services_list, "POST", TASKS[i][1])
            done.append({"id": i, "name": TASKS[i][0]})
        return _result(done, skipped)

    def tasks_schedule_form(self, services_list, ids):
        if len(ids) != 1 or ids[0] not in TASKS:
            raise LookupError("That task is not there any more")
        name, _, key, _ = TASKS[ids[0]]
        if not key:
            raise ValueError("Kavita runs this one only when you ask")
        now = str(self._settings(services_list).get(key) or "")
        about = f"Now: {FREQ.get(now, now)}." + ("" if now in FREQ else " Saving replaces that timetable.")
        return {"values": {"how": now if now in FREQ else "daily"},
                "schema": {"schema": 1, "id": "kavita.tasks.schedule", "title": f"When {name} runs"[:120], "about": about,
                           "groups": [{"id": "when", "title": "When it runs", "about": about, "fields": [
                               {"key": "how", "kind": "choice", "label": "Runs", "required": True,
                                "choices": [{"value": v, "label": w} for v, w in FREQ.items()],
                                "hint": "Kavita picks the time of day itself."}]}]}}

    def tasks_schedule(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:1]:
            if i not in TASKS or not TASKS[i][2]:
                skipped.append({"id": i, "name": "", "why": "That task is not there any more"})
                continue
            if not isinstance(how, dict) or how.get("how") not in FREQ:
                raise ValueError("Choose when it runs first")
            key = TASKS[i][2]
            settings = self._settings(services_list)
            before = str(settings.get(key) or "")
            self._call(services_list, "POST", "/api/Settings", {**settings, key: how["how"]})
            after = str(self._settings(services_list).get(key) or "")
            done.append({"id": i, "name": TASKS[i][0], "before": FREQ.get(before, before), "after": FREQ.get(after, after)})
        return _result(done, skipped)
