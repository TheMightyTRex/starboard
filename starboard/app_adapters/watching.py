"""Tdarr and Dispatcharr on the shared pages (DASH-864, batch A5 of the version 1 plan).

Tdarr (checked on a real Tdarr 3.08.00, the plug-in's pinned image, 23 December 2026), with the key Starboard gives it:

    POST /api/v2/cruddb {collection LibrarySettingsJSONDB, mode getAll}       the libraries: _id, name, folder
    POST /api/v2/scan-files {scanConfig: {dbID, arrayOrPath, mode: scanFindNew}}   "OK": looks for new and changed files
    GET  /api/v2/get-nodes                                                     {id: {nodeName, nodePaused}}
    POST /api/v2/update-node {nodeID, nodeUpdates: {nodePaused}}               pause: no new work; what runs finishes
    POST /api/v2/client/status-tables {opts: {table}}                          table3: conversions that failed,
                                                                               table6: health checks that failed
    POST /api/v2/bulk-update-files {fileIds, updatedObj: {TranscodeDecisionMaker or HealthCheck: Queued}}   requeue

Dispatcharr (checked on a real Dispatcharr, ghcr.io/dispatcharr/dispatcharr:latest, 23 December 2026), with the key
Starboard made at its first run:

    GET  /api/backups/                    [{name, size, created}]
    POST /api/backups/create/             202 {task_id}: the backup is made in the background
    GET  /api/backups/schedule/           {enabled, frequency daily or weekly, time HH:MM, day_of_week 0 Monday, retention_count}
    PUT  /api/backups/schedule/update/    the same fields
    Restore and delete stay in Dispatcharr (a restore restarts it; MAYBES.md and the plan).

Nothing is read until a person opens a part; no state is kept here.
"""
import json
import re
import urllib.request

from .. import services
from . import AppAdapter

TIMEOUT = 20
FAILED = (("table3", "TranscodeDecisionMaker", "conversion"), ("table6", "HealthCheck", "health check"))
MOST_FILES = 500  # requeued in one press; Tdarr's own page pages the same lists
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")  # Dispatcharr's 0 to 6
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
SAFE = re.compile(r"[^0-9A-Za-z._:-]")


def _result(done, skipped):
    return {"changed": len(done), "skipped": skipped, "done": done}


def _gone(i, why="That is not there any more"):
    return {"id": i, "name": "", "why": why}


class Tdarr(AppAdapter):
    id = "tdarr"
    name = "Tdarr"
    service_type = "tdarr"
    page = ""

    def _s(self, services_list):
        s = self.find_service(services_list)
        if not s:
            raise services.ServiceError("Starboard has no key for Tdarr yet")
        return s

    def _libraries(self, services_list):
        got = services.tdarr(self._s(services_list), "cruddb", {"data": {"collection": "LibrarySettingsJSONDB", "mode": "getAll"}})
        return [x for x in got if isinstance(x, dict) and isinstance(x.get("_id"), str)][:50] if isinstance(got, list) else []

    def _nodes(self, services_list):
        got = services.tdarr(self._s(services_list), "get-nodes")
        return {k: v for k, v in got.items() if isinstance(v, dict)} if isinstance(got, dict) else {}

    def _failed(self, services_list, table, size=MOST_FILES):
        got = services.tdarr(self._s(services_list), "client/status-tables",
                             {"data": {"start": 0, "pageSize": size, "filters": [], "sorts": [], "opts": {"table": table}}})
        if not isinstance(got, dict):
            return 0, []
        ids = [x["_id"] for x in got.get("array") or [] if isinstance(x, dict) and isinstance(x.get("_id"), str)]
        return int(got.get("totalCount") or 0), ids

    def version(self, services_list):
        got = services.tdarr(self._s(services_list), "status")
        return {"version": str((got or {}).get("version") or "") if isinstance(got, dict) else "", "update": None}

    # Libraries: scan for new and changed files ----------------------------------------------------------------------
    def libraries(self, services_list):
        kinds = {"/media/movies": "movies", "/media/tv": "tvshows"}
        return [{"id": SAFE.sub("-", x["_id"])[:128], "name": str(x.get("name") or x["_id"])[:120], "type": kinds.get(x.get("folder"), "mixed"),
                 "folders": [str(x["folder"])] if x.get("folder") else [], "count": None} for x in self._libraries(services_list)]

    def libraries_scan(self, services_list, ids, how=""):
        libs = {SAFE.sub("-", x["_id"])[:128]: x for x in self._libraries(services_list)}
        done, skipped = [], []
        for i in (ids or list(libs))[:50]:
            x = libs.get(i)
            if x is None or not x.get("folder"):
                skipped.append(_gone(i, "That library is not there any more"))
                continue
            services.tdarr(self._s(services_list), "scan-files",
                           {"data": {"scanConfig": {"dbID": x["_id"], "arrayOrPath": x["folder"], "mode": "scanFindNew"}}})
            done.append({"id": i, "name": str(x.get("name") or i)})
        return _result(done, skipped)

    # What it does: work on the queue (pause and resume), and files that failed (requeue) -----------------------------
    def tasks(self, services_list):
        nodes = self._nodes(services_list)
        paused = bool(nodes) and all(n.get("nodePaused") for n in nodes.values())
        rows = [{"id": "work", "name": "Convert and check files", "group": "Queue", "state": "paused" if paused else "running",
                 "when": "In the hours chosen above", "last": "", "can": ["resume"] if paused else ["pause"]}]
        failed = sum(self._failed(services_list, t, 1)[0] for t, _, _ in FAILED)
        rows.append({"id": "requeue", "name": "Try failed files again", "group": "Queue", "state": "idle",
                     "when": f"{failed} failed, only when you run it" if failed else "Nothing has failed", "last": "",
                     "can": ["run"] if failed else []})
        return rows

    def _nodes_paused(self, services_list, ids, paused):
        done, skipped = [], []
        for i in ids[:1]:
            if i != "work":
                skipped.append(_gone(i))
                continue
            for nid in list(self._nodes(services_list))[:10]:
                services.tdarr(self._s(services_list), "update-node", {"data": {"nodeID": nid, "nodeUpdates": {"nodePaused": paused}}})
            done.append({"id": i, "name": "Convert and check files"})
        return _result(done, skipped)

    def tasks_pause(self, services_list, ids, how=""):
        return self._nodes_paused(services_list, ids, True)

    def tasks_resume(self, services_list, ids, how=""):
        return self._nodes_paused(services_list, ids, False)

    def tasks_run(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:1]:
            if i != "requeue":
                skipped.append(_gone(i, "Only failed files can be tried again from here"))
                continue
            n = 0
            for table, field, _ in FAILED:
                _, files = self._failed(services_list, table)
                if files:
                    services.tdarr(self._s(services_list), "bulk-update-files", {"data": {"fileIds": files, "updatedObj": {field: "Queued"}}})
                    n += len(files)
            if not n:
                skipped.append({"id": i, "name": "Try failed files again", "why": "Nothing has failed"})
                continue
            done.append({"id": i, "name": f"Try failed files again ({n} back in the queue)"})
        return _result(done, skipped)


class Dispatcharr(AppAdapter):
    id = "dispatcharr"
    name = "Dispatcharr"
    service_type = "dispatcharr"
    page = ""

    def find_service(self, services_list):
        """Dispatcharr is kept on Starboard's apps as a link with the icon dispatcharr (dispatcharr.save_key)."""
        return next((s for s in services_list or [] if isinstance(s, dict) and (s.get("icon") or s.get("type")) == "dispatcharr"
                     and s.get("enabled", True) and s.get("url") and s.get("api_key")), None)

    def _call(self, services_list, method, path, body=None):
        s = self.find_service(services_list)
        if not s:
            raise services.ServiceError("Starboard has no key for Dispatcharr yet. Connect it on this page first")
        req = urllib.request.Request(s["url"].rstrip("/") + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"X-API-Key": s["api_key"], "Content-Type": "application/json", "Accept": "application/json",
                                              "User-Agent": services.USER_AGENT})
        return services._fetch({**s, "name": "Dispatcharr"}, req, TIMEOUT)

    def _schedule(self, services_list):
        got = self._call(services_list, "GET", "/api/backups/schedule/")
        return got if isinstance(got, dict) else {}

    def _when(self, sch):
        if not sch.get("enabled"):
            return "Only when you run it"
        at = str(sch.get("time") or "03:00")
        day = sch.get("day_of_week")
        base = f"Every {DAYS[day]} at {at}" if sch.get("frequency") == "weekly" and isinstance(day, int) and 0 <= day <= 6 else f"Every day at {at}"
        return f"{base}, keeps {int(sch.get('retention_count') or 0)}"

    # Backups ------------------------------------------------------------------------------------------------------
    def _backups(self, services_list):
        got = self._call(services_list, "GET", "/api/backups/")
        rows = [b for b in got if isinstance(b, dict) and isinstance(b.get("name"), str)] if isinstance(got, list) else []
        return sorted(rows, key=lambda b: str(b.get("created") or ""), reverse=True)[:100]

    def backups(self, services_list):
        out = []
        for b in self._backups(services_list):
            size = b.get("size")
            what = f"{size / 1048576:.1f} MB" if isinstance(size, (int, float)) and size >= 1048576 else f"{max(1, round((size or 0) / 1024))} KB" if isinstance(size, (int, float)) else ""
            out.append({"id": SAFE.sub("-", b["name"])[:128], "name": b["name"][:120], "made": str(b.get("created") or ""), "what": what})
        return out

    def backups_make(self, services_list, ids, how=""):
        self._call(services_list, "POST", "/api/backups/create/", {})
        return {"changed": 1, "skipped": [], "done": [{"id": "new", "name": "a new backup"}]}

    # The backup on a timetable ---------------------------------------------------------------------------------------
    def tasks(self, services_list):
        sch = self._schedule(services_list)
        newest = next(iter(self._backups(services_list)), None)
        return [{"id": "backup", "name": "Back up Dispatcharr", "group": "Backups", "state": "idle", "when": self._when(sch),
                 "last": str(newest.get("created") or "")[:16].replace("T", " ") if newest else ""}]

    def tasks_run(self, services_list, ids, how=""):
        if ids[:1] != ["backup"]:
            return _result([], [_gone(i) for i in ids[:1]])
        self._call(services_list, "POST", "/api/backups/create/", {})
        return _result([{"id": "backup", "name": "Back up Dispatcharr"}], [])

    def tasks_schedule_form(self, services_list, ids):
        if ids != ["backup"]:
            raise LookupError("That task is not there any more")
        sch = self._schedule(services_list)
        day = sch.get("day_of_week") if isinstance(sch.get("day_of_week"), int) and 0 <= sch["day_of_week"] <= 6 else 0
        values = {"how": "time" if sch.get("enabled") else "manual",
                  "day": DAYS[day] if sch.get("frequency") == "weekly" else "every",
                  "at": str(sch.get("time")) if HHMM.match(str(sch.get("time") or "")) else "03:00",
                  "keep": max(1, min(50, int(sch.get("retention_count") or 3)))}
        about = f"Now: {self._when(sch)}."
        fields = [{"key": "how", "kind": "choice", "label": "Runs", "required": True, "choices": [
                      {"value": "time", "label": "At a set time"}, {"value": "manual", "label": "Only when you run it"}]},
                  {"key": "day", "kind": "choice", "label": "Day", "show_if": {"key": "how", "value": "time"},
                   "choices": [{"value": "every", "label": "Every day"}] + [{"value": d, "label": f"Every {d}"} for d in DAYS]},
                  {"key": "at", "kind": "time", "label": "Time", "show_if": {"key": "how", "value": "time"}, "hint": "In Dispatcharr's time zone."},
                  {"key": "keep", "kind": "number", "label": "Backups to keep", "min": 1, "max": 50, "unit": "backups",
                   "hint": "Dispatcharr deletes the oldest of its own backups when it has more."}]
        return {"values": values, "schema": {"schema": 1, "id": "dispatcharr.tasks.schedule", "title": "When Back up Dispatcharr runs",
                                             "about": about, "groups": [{"id": "when", "title": "When it runs", "about": about, "fields": fields}]}}

    def tasks_schedule(self, services_list, ids, how=""):
        if ids[:1] != ["backup"]:
            return _result([], [_gone(i) for i in ids[:1]])
        if not isinstance(how, dict) or how.get("how") not in ("time", "manual"):
            raise ValueError("Choose when it runs first")
        before = self._when(self._schedule(services_list))
        body = {"enabled": how["how"] == "time", "retention_count": max(1, min(50, int(how.get("keep") or 3)))}
        if how["how"] == "time":
            at = str(how.get("at") or "03:00")
            if not HHMM.match(at):
                raise ValueError("Give the time as hours and minutes, such as 03:00")
            body["time"] = at
            if how.get("day") in DAYS:
                body.update(frequency="weekly", day_of_week=DAYS.index(how["day"]))
            else:
                body["frequency"] = "daily"
        self._call(services_list, "PUT", "/api/backups/schedule/update/", body)
        after = self._when(self._schedule(services_list))
        return _result([{"id": "backup", "name": "Back up Dispatcharr", "before": before, "after": after}], [])
