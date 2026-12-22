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
# Changes offered only when the server lists them in its shared_actions (DASH-860): written for Jellyfin first, and for
# Emby and Plex only where each has been tried.
ASKED = {("libraries", "add"), ("libraries", "edit"), ("libraries", "remove"), ("libraries", "empty_trash"), ("people", "access"),
         ("tasks", "schedule")}


def _access_words(a, libraries):
    names = {r["id"]: r["name"] for r in libraries}
    where = "every library" if a["every"] else ", ".join(names.get(x, "a library no longer there") for x in a["libraries"]) or "no library"
    rights = [w for w, on in (("download", a["download"]), ("delete", a["delete"])) if on]
    return "; ".join([where, f"rating up to {a['rating']}" if a["rating"] else "any rating",
                      ("can " + " and ".join(rights)) if rights else "cannot download or delete",
                      f"{a['streams']} streams at once" if a["streams"] else "any number of streams"])


def _result(done, skipped):
    return {"changed": len(done), "skipped": skipped, "done": done}


class MediaServerAdapter(AppAdapter):
    def __init__(self, server):
        self.ms = server()
        self.id, self.name, self.service_type = self.ms.id, self.ms.name, self.ms.service_type

    def ideas(self):
        caps, asked = set(self.ms.capabilities), set(self.ms.shared_actions)
        return {i: [x for x in a if (i, x) not in ASKED or (i, x) in asked]
                for i, a in super().ideas().items() if NEEDS.get(i) is None or NEEDS[i] in caps}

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

    def people_access_form(self, services_list, ids):
        if not ids:
            raise ValueError("Choose at least one person first")
        now = self.ms.admin_user_access(services_list, ids[0])
        if now is None:
            raise LookupError("That person is not there any more")
        libs = self.libraries(services_list)
        who = now["name"] if len(ids) == 1 else f"these {len(ids)} people"
        return {"values": {k: now[k] for k in ("every", "libraries", "rating", "download", "delete", "streams")},
                "schema": {"schema": 1, "id": f"{self.id}.people.access", "title": f"Access for {who}"[:120],
                           "about": "What each chosen person can use. Starboard changes only these and leaves the rest of the account as it is.",
                           "groups": [{"id": "access", "title": "What they can use", "fields": [
                               {"key": "every", "kind": "switch", "label": "Every library, and new ones as they are added"},
                               {"key": "libraries", "kind": "choices", "label": "Libraries", "show_if": {"key": "every", "value": False},
                                "choices": [{"value": r["id"], "label": r["name"]} for r in libs]},
                               {"key": "rating", "kind": "choice", "label": "Highest rating they can watch",
                                "choices": [{"value": "", "label": "No limit"}] + [{"value": v, "label": w} for v, w in self.ms.admin_ratings(services_list)],
                                "hint": "Anything rated higher is hidden from them."},
                               {"key": "download", "kind": "switch", "label": "Can download films and episodes"},
                               {"key": "delete", "kind": "switch", "label": "Can delete films and episodes", "hint": "Deleting removes the file from the disk."},
                               {"key": "streams", "kind": "number", "label": "Most streams at once", "min": 0, "max": 50,
                                "hint": "0 for no limit."}]}]}}

    def people_access(self, services_list, ids, how=""):
        done, skipped = [], []
        libs = None
        for i in ids[:50]:
            was = self.ms.admin_user_access(services_list, i)
            if was is None:
                skipped.append({"id": i, "name": "", "why": "That person is not there any more"})
                continue
            if not isinstance(how, dict):
                raise ValueError("Choose what they can use first")
            libs = libs if libs is not None else self.libraries(services_list)
            now = self.ms.admin_user_access_set(services_list, i, how)
            done.append({"id": i, "name": was["name"], "before": _access_words(was, libs), "after": _access_words(now, libs)})
        return _result(done, skipped)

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

    def libraries_add_form(self, services_list, ids):
        kinds = getattr(self.ms, "LIBRARY_KINDS", ())
        return {"values": {"kind": "movies"}, "schema": {"schema": 1, "id": f"{self.id}.libraries.add", "title": "Add a library",
                "about": f"{self.name} adds the library and scans its folder. A large folder can take a while.",
                "groups": [{"id": "library", "title": "The new library", "fields": [
                    {"key": "name", "kind": "text", "label": "Name", "required": True, "max_length": 60,
                     "hint": "What people see in the app, such as Films or Children's series."},
                    {"key": "kind", "kind": "choice", "label": "What it holds", "required": True,
                     "choices": [{"value": k, "label": w} for k, w in kinds]},
                    {"key": "folder", "kind": "folder", "label": "Folder", "required": True,
                     "hint": f"The folder as {self.name} sees it. You can add more folders afterwards."}]}]}}

    def libraries_add(self, services_list, ids, how=""):
        if not isinstance(how, dict):
            raise ValueError("Fill in the name, what it holds and its folder first")
        row = self.ms.admin_library_add(services_list, how.get("name"), how.get("kind"), how.get("folder"))
        return _result([{"id": row["id"], "name": row["name"]}], [])

    def libraries_edit_form(self, services_list, ids):
        if len(ids) != 1:
            raise ValueError("Choose one library to change")
        row = next((r for r in self.libraries(services_list) if r["id"] == ids[0]), None)
        if row is None:
            raise LookupError("That library is not there any more")
        return {"values": {"name": row["name"], "folders": row["folders"]}, "schema": {"schema": 1, "id": f"{self.id}.libraries.edit",
                "title": f"Change {row['name']}"[:120], "about": f"{self.name} scans the library again after a change.",
                "groups": [{"id": "library", "title": "Name and folders", "fields": [
                    {"key": "name", "kind": "text", "label": "Name", "required": True, "max_length": 60},
                    {"key": "folders", "kind": "list", "label": "Folders", "required": True, "max_items": 20, "max_length": 500,
                     "noun": "folder",
                     "hint": f"Each folder as {self.name} sees it, starting with /. Items in a folder you take away leave the library. The files stay on the disk."}]}]}}

    def libraries_edit(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:1]:
            if not isinstance(how, dict):
                row = next((r for r in self.libraries(services_list) if r["id"] == i), None)
                if row is None:
                    skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
                    continue
                raise ValueError("Fill in the name and folders first")
            row = self.ms.admin_library_edit(services_list, i, how.get("name"), how.get("folders"))
            if row is None:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
            else:
                done.append({"id": i, "name": row["name"], "now": row["id"]})
        return _result(done, skipped)

    def libraries_empty_trash(self, services_list, ids, how=""):
        rows = {r["id"]: r for r in self.libraries(services_list)}
        if not ids:  # every library
            for r in rows.values():
                self.ms.admin_empty_trash(services_list, r["id"])
            return _result([{"id": "", "name": "every library"}], [])
        done, skipped = [], []
        for i in ids[:50]:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
                continue
            self.ms.admin_empty_trash(services_list, i)
            done.append({"id": i, "name": rows[i]["name"]})
        return _result(done, skipped)

    def libraries_remove(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:20]:
            row = self.ms.admin_library_remove(services_list, i)
            if row is None:
                skipped.append({"id": i, "name": "", "why": "That library is not there any more"})
            else:
                done.append({"id": i, "name": row["name"]})
        return _result(done, skipped)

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

    def tasks_schedule_form(self, services_list, ids):
        if len(ids) != 1:
            raise ValueError("Choose one task")
        now = self.ms.admin_task_when(services_list, ids[0])
        if now is None:
            raise LookupError("That task is not there any more")
        days = [{"value": "every", "label": "Every day"}] + [{"value": d, "label": f"Every {d}"} for d in self.ms.DAYS]
        about = f"Now: {now['words']}." + (" Saving keeps only the one time below." if now["more"] else "")
        return {"values": {k: now[k] for k in ("how", "hours", "day", "at")},
                "schema": {"schema": 1, "id": f"{self.id}.tasks.schedule", "title": f"When {now['name']} runs"[:120], "about": about,
                           "groups": [{"id": "when", "title": "When it runs", "about": about, "fields": [
                               {"key": "how", "kind": "choice", "label": "Runs", "required": True, "choices": [
                                   {"value": "time", "label": "At a set time"}, {"value": "interval", "label": "Every few hours"},
                                   {"value": "startup", "label": "When the server starts"}, {"value": "manual", "label": "Only when you run it"}]},
                               {"key": "hours", "kind": "number", "label": "Hours between runs", "min": 1, "max": 168, "show_if": {"key": "how", "value": "interval"}},
                               {"key": "day", "kind": "choice", "label": "Day", "choices": days, "show_if": {"key": "how", "value": "time"}},
                               {"key": "at", "kind": "time", "label": "Time", "show_if": {"key": "how", "value": "time"},
                                "hint": "In the server's time zone."}]}]}}

    def tasks_schedule(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:1]:
            was = self.ms.admin_task_when(services_list, i)
            if was is None:
                skipped.append({"id": i, "name": "", "why": "That task is not there any more"})
                continue
            if not isinstance(how, dict):
                raise ValueError("Choose when it runs first")
            now = self.ms.admin_task_when_set(services_list, i, how)
            done.append({"id": i, "name": was["name"], "before": was["words"], "after": now["words"]})
        return _result(done, skipped)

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


class Plex(MediaServerAdapter):
    """Plex adds Now playing with Stop (DASH-860). Stopping needs Plex Pass; without it Plex refuses and the words say so."""
    page = "/web/index.html#!/settings/manage-libraries"

    def __init__(self):
        from ..mediaservers import plex
        super().__init__(plex.Plex)

    def playing(self, services_list):
        return self.ms.admin_playing(services_list)

    def playing_stop(self, services_list, ids, how=""):
        rows = {r["id"]: r for r in self.playing(services_list)}
        done, skipped = [], []
        for i in ids[:50]:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "It is not playing any more"})
                continue
            self.ms.admin_stop(services_list, i, "The server's owner stopped this stream")
            done.append({"id": i, "name": f"{rows[i]['title']} for {rows[i]['user'] or 'someone'}"})
        return _result(done, skipped)
