"""The media servers on the shared pages (DASH-857). Their reads and changes were already in mediaserver.py (the
Administration part, DASH-568): this adapter gives them the shared names, for any media server Starboard knows
(Jellyfin, Emby, Plex and media servers that are plug-ins), offering only what the server's capabilities say. Jellyfin
adds Now playing with Stop; Emby asks the same question and gets it after a test on a real Emby (batch A1)."""
import re
import urllib.parse

from .. import mediaserver
from . import AppAdapter

SESSION_ID = re.compile(r"^[0-9A-Za-z-]{1,64}$")
ITEM_ID = re.compile(r"^[0-9A-Za-z-]{1,64}$")

# idea: the media server capability it needs
NEEDS = {"people": "admin_users", "libraries": "admin_libraries", "tasks": "admin_tasks", "backups": "admin_backups",
         "devices": "admin_devices", "keys": "admin_keys"}


class MediaServerAdapter(AppAdapter):
    def __init__(self, server):
        self.ms = server()
        self.id, self.name, self.service_type = self.ms.id, self.ms.name, self.ms.service_type

    def ideas(self):
        caps = set(self.ms.capabilities)
        return {i: a for i, a in super().ideas().items() if NEEDS.get(i) is None or NEEDS[i] in caps}

    def find_service(self, services_list):
        return self.ms.find_service(services_list)

    # People ---------------------------------------------------------------------------------------------------------
    def people(self, services_list):
        return self.ms.admin_users(services_list)

    def people_pause(self, services_list, ids, how=""):
        return self.ms.admin_users_change(services_list, ids, "pause")

    def people_resume(self, services_list, ids, how=""):
        return self.ms.admin_users_change(services_list, ids, "resume")

    def people_admin(self, services_list, ids, how=""):
        return self.ms.admin_users_change(services_list, ids, "admin")

    def people_not_admin(self, services_list, ids, how=""):
        return self.ms.admin_users_change(services_list, ids, "not_admin")

    def people_remove(self, services_list, ids, how=""):
        return self.ms.admin_users_change(services_list, ids, "remove")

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
            if i not in rows:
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
            if i not in rows:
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

    # Version --------------------------------------------------------------------------------------------------------
    def version(self, services_list):
        got = self.ms.sign_in_check(services_list)
        return {"version": got.get("version", "") if got.get("ok") else "", "update": None, "why": got.get("why", "")}


class Jellyfin(MediaServerAdapter):
    page = "/web/#/dashboard"

    def __init__(self):
        super().__init__(mediaserver.Jellyfin)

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
