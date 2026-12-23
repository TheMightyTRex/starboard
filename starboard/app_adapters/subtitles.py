"""Bazarr on the shared pages (DASH-890, the version 1 gate, MAYBES.md M72): its scheduled tasks, with Run now.

Bazarr's schedule, its subtitle options and its wanted lists stay in Bazarr (G1, question 3); which subtitles it fetches
is Settings, Apps, Reelix, Subtitles (DASH-862). Tried on a throwaway Bazarr 1.6.3 (linuxserver image):
- GET  /api/system/tasks -> {data: [{job_id, name, interval, next_run_in, next_run_time, job_running}]}; the search
  and sync tasks are listed only while Bazarr is connected to Reelix (as Sonarr and Radarr).
- POST /api/system/tasks {taskid} -> 204 and the task starts at once; an id Bazarr does not know answers 500.
Every call carries Bazarr's API key in its header (services._api), never in the address.
"""
import re

from .. import services
from ..services import ServiceError
from . import AppAdapter

JOB_ID = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
# Bazarr's own task ids, put in groups as its System, Tasks page has none. Anything else is "Upkeep".
GROUPS = (("wanted_", "Subtitles"), ("upgrade_", "Subtitles"), ("movies_full_scan", "Subtitles"),
          ("series_full_scan", "Subtitles"), ("update_movies", "Reelix"), ("update_series", "Reelix"),
          ("sync_", "Reelix"))


def _group(job_id):
    return next((g for start, g in GROUPS if job_id.startswith(start)), "Upkeep")


class Bazarr(AppAdapter):
    id = "bazarr"
    name = "Bazarr"
    service_type = "bazarr"
    page = "/system/tasks"

    def _service(self, services_list):
        s = self.find_service(services_list)
        if s is None:
            raise ServiceError("Bazarr is not set up in Starboard yet")
        return s

    def tasks(self, services_list):
        got = services._api(self._service(services_list), "/system/tasks") or {}
        rows = got.get("data") if isinstance(got, dict) else None
        if not isinstance(rows, list):
            raise ServiceError("Bazarr did not send its tasks")
        out = []
        for t in rows:
            job = str((t or {}).get("job_id") or "") if isinstance(t, dict) else ""
            if not JOB_ID.match(job):
                continue
            every, nxt = str(t.get("interval") or "")[:60], str(t.get("next_run_in") or "")[:40]
            # Bazarr says when a task runs next, not when it last ran, so the next run goes beside its interval.
            out.append({"id": job, "name": str(t.get("name") or job)[:120], "group": _group(job),
                        "state": "running" if t.get("job_running") else "idle",
                        "when": ", next ".join(x for x in (every, nxt) if x) or "Not set", "last": ""})
        return out

    def tasks_run(self, services_list, ids, how=""):
        rows = {r["id"]: r for r in self.tasks(services_list)}
        done, skipped = [], []
        for i in ids[:20]:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "That task is not there any more"})
            elif rows[i]["state"] == "running":
                skipped.append({"id": i, "name": rows[i]["name"], "why": "It is running already"})
            else:
                services._api(self._service(services_list), "/system/tasks", method="POST", body={"taskid": i})
                done.append({"id": i, "name": rows[i]["name"]})
        return {"changed": len(done), "skipped": skipped, "done": done}
