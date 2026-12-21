"""Jellyfin, the first app on the shared pages (DASH-857). The reads and changes were already in mediaserver.MediaBrowser
(the Administration part, DASH-568); this adapter gives them the shared names and adds Now playing with Stop. Emby asks
the same questions under /emby, so its adapter (batch A1) is this one with another media server class."""
import re
import urllib.parse

from .. import mediaserver
from . import AppAdapter

SESSION_ID = re.compile(r"^[0-9A-Za-z-]{1,64}$")
LIBRARY_ID = re.compile(r"^[0-9A-Za-z-]{1,64}$")
TASK_ID = re.compile(r"^[0-9A-Za-z-]{1,64}$")


class Jellyfin(AppAdapter):
    id = "jellyfin"
    name = "Jellyfin"
    service_type = "jellyfin"
    page = "/web/#/dashboard"
    server = mediaserver.Jellyfin

    def __init__(self):
        self.ms = self.server()

    # People ---------------------------------------------------------------------------------------------------------
    def people(self, services_list):
        return self.ms.admin_users(services_list)

    def _people(self, services_list, ids, what):
        return self.ms.admin_users_change(services_list, ids, what)

    def people_pause(self, services_list, ids, how=""):
        return self._people(services_list, ids, "pause")

    def people_resume(self, services_list, ids, how=""):
        return self._people(services_list, ids, "resume")

    def people_admin(self, services_list, ids, how=""):
        return self._people(services_list, ids, "admin")

    def people_not_admin(self, services_list, ids, how=""):
        return self._people(services_list, ids, "not_admin")

    def people_remove(self, services_list, ids, how=""):
        return self._people(services_list, ids, "remove")

    # Libraries ------------------------------------------------------------------------------------------------------
    def libraries(self, services_list):
        return self.ms.admin_libraries(services_list)

    def _scan(self, services_list, ids, how):
        if not ids:  # every library
            self.ms.admin_scan(services_list, "", how)
            return {"changed": 1, "skipped": [], "done": [{"id": "", "name": "every library"}]}
        rows = {r["id"]: r for r in self.libraries(services_list)}
        done, skipped = [], []
        for i in ids[:50]:
            if not LIBRARY_ID.match(i) or i not in rows:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
                continue
            self.ms.admin_scan(services_list, i, how)
            done.append({"id": i, "name": rows[i]["name"]})
        return {"changed": len(done), "skipped": skipped, "done": done}

    def libraries_scan(self, services_list, ids, how=""):
        return self._scan(services_list, ids, "new")

    def libraries_refresh(self, services_list, ids, how=""):
        return self._scan(services_list, ids, "all")

    # Scheduled tasks ------------------------------------------------------------------------------------------------
    def tasks(self, services_list):
        return self.ms.admin_tasks(services_list)

    def tasks_run(self, services_list, ids, how=""):
        rows = {r["id"]: r for r in self.tasks(services_list)}
        done, skipped = [], []
        for i in ids[:20]:
            if not TASK_ID.match(i) or i not in rows:
                skipped.append({"id": i, "name": "", "why": "That task is not there any more"})
            elif rows[i]["state"] == "running":
                skipped.append({"id": i, "name": rows[i]["name"], "why": "It is running already"})
            else:
                self.ms.admin_run_task(services_list, i)
                done.append({"id": i, "name": rows[i]["name"]})
        return {"changed": len(done), "skipped": skipped, "done": done}

    # Backups --------------------------------------------------------------------------------------------------------
    def backups(self, services_list):
        return [{"id": r["name"], **r} for r in self.ms.admin_backups(services_list)]

    def backups_make(self, services_list, ids, how=""):
        self.ms.admin_backup_create(services_list)
        return {"changed": 1, "skipped": [], "done": [{"id": "new", "name": "a new backup"}]}

    # Devices and keys -----------------------------------------------------------------------------------------------
    def devices(self, services_list):
        return self.ms.admin_devices(services_list)

    def devices_sign_out(self, services_list, ids, how=""):
        return self.ms.admin_devices_change(services_list, ids, "remove")

    def keys(self, services_list):
        return self.ms.admin_keys(services_list)

    def keys_revoke(self, services_list, ids, how=""):
        return self.ms.admin_keys_change(services_list, ids, "revoke")

    # Now playing ----------------------------------------------------------------------------------------------------
    def playing(self, services_list):
        """What is playing now, one row for each session with something on screen (the last 15 minutes)."""
        found = self.ms._service(services_list)
        out = []
        for s in self.ms._send(found, "GET", "/Sessions?activeWithinSeconds=900") or []:
            item = s.get("NowPlayingItem") if isinstance(s, dict) else None
            if not item or not SESSION_ID.match(str(s.get("Id") or "")):
                continue
            play, trans = s.get("PlayState") or {}, s.get("TranscodingInfo") or {}
            length = item.get("RunTimeTicks") or 0
            title = str(item.get("Name") or "")
            if item.get("SeriesName"):
                title = f"{item['SeriesName']}: {title}"
            out.append({"id": str(s["Id"]), "user": str(s.get("UserName") or "")[:60], "title": title[:160],
                        "device": str(s.get("DeviceName") or "")[:80], "app": str(s.get("Client") or "")[:60],
                        "paused": bool(play.get("IsPaused")),
                        "progress": round((play.get("PositionTicks") or 0) / length * 100) if length else None,
                        "converting": bool(trans) and not trans.get("IsVideoDirect", True)})
        return out

    def playing_stop(self, services_list, ids, how=""):
        found = self.ms._service(services_list)
        rows = {r["id"]: r for r in self.playing(services_list)}
        done, skipped = [], []
        for i in ids[:50]:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "It is not playing any more"})
                continue
            self.ms._send(found, "POST", f"/Sessions/{urllib.parse.quote(i, safe='')}/Playing/Stop")
            done.append({"id": i, "name": f"{rows[i]['title']} for {rows[i]['user'] or 'someone'}"})
        return {"changed": len(done), "skipped": skipped, "done": done}

    # Version --------------------------------------------------------------------------------------------------------
    def version(self, services_list):
        got = self.ms.sign_in_check(services_list)
        if not got.get("ok"):
            return {"version": "", "update": None, "why": got.get("why", "")}
        return {"version": got.get("version", ""), "update": None, "why": ""}
