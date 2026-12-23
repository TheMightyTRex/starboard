"""Wizarr and Seerr on the shared pages (DASH-864, batch A5 of the version 1 plan). Both run in their plug-ins, so they
are reached the way plug-in API 1.34 reaches them (plugin_app_ops.service_for: the plug-in's own container, and the key
read when asked: Seerr's from its settings.json, Wizarr's from the key the person saved in the plug-in's settings), with
the same headers and no redirects. The key is never handed to the plug-in or the page.

Wizarr (checked on a real Wizarr v2026.10.1, the plug-in's pinned image, 23 December 2026, with a test Jellyfin):

    GET    /api/users                       {users: [{id, username, server, expires}]}   (no paused state is given)
    DELETE /api/users/<id>                  removes the account from the media server too
    PUT    /api/users/<id>/update-expiry    {expires: ISO date}, or {} for no end (it refuses null)
    GET    /api/invitations                 {invitations: [{id, code, url, status, expires, used_by, duration, unlimited}]}
    POST   /api/invitations                 {server_ids, expires_in_days 1, 7 or 30 (else never), duration, unlimited, library_ids}
    DELETE /api/invitations/<id>
    GET    /api/servers, /api/libraries

Pause and resume stay with Starboard's own People page, which pauses the media server account itself (decision 1, A5).

Seerr (checked on a real Seerr 3.5.2, the plug-in's pinned image, 23 December 2026, signed in through a test Jellyfin):

    GET    /api/v1/user?take=                {results: [{id, displayName, jellyfinUsername, permissions, updatedAt}]}
    DELETE /api/v1/user/<id>
    GET    /api/v1/user/<id>/settings/permissions, POST the same {permissions}   a bit mask (PERMS below)
    GET    /api/v1/settings/jellyfin/users, POST /api/v1/user/import-from-jellyfin {jellyfinUserIds}
    GET    /api/v1/settings/jobs; POST .../jobs/<id>/run; POST .../jobs/<id>/schedule {schedule: six-field cron}
    GET    /api/v1/settings/notifications/<agent>; POST the same (whole); POST .../<agent>/test (sends a test message)

Nothing is read until a person opens a part; nothing is kept here.
"""
import datetime
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from .. import services
from . import AppAdapter

TIMEOUT = 20
SAFE = re.compile(r"[^0-9A-Za-z._:-]")
ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Seerr's permissions people change most, in its own bit mask (server/lib/permissions.ts).
PERMS = (("2", "Administrator: every setting and person"), ("8", "Manage people"), ("16", "Manage requests: approve and decline"),
         ("262144", "Request films"), ("524288", "Request series"), ("128", "Requests approved by themselves"),
         ("4194304", "Report problems with a title"))
ADMIN = 2
# What a newly switched on Seerr notification sends: pending, approved, available, failed, declined, auto approved.
TYPES = 2 | 4 | 8 | 16 | 64 | 128
# Seerr's jobs and when each may run, as six-field cron (seconds first).
WHEN = (("0 */5 * * * *", "Every 5 minutes"), ("0 */15 * * * *", "Every 15 minutes"), ("0 0 * * * *", "Every hour"),
        ("0 0 */6 * * *", "Every 6 hours"), ("0 0 3 * * *", "Every day at 03:00"), ("0 0 3 * * 0", "Every Sunday at 03:00"))
# Notification agents Starboard can set: (id, name, [(field, label, kind, hint)]). Email and web push stay in Seerr.
AGENTS = (
    ("discord", "Discord", [("webhookUrl", "Webhook address", "secret", "In Discord: the channel's settings, Integrations, Webhooks.")]),
    ("slack", "Slack", [("webhookUrl", "Webhook address", "secret", "In Slack: an incoming webhook for the channel.")]),
    ("telegram", "Telegram", [("botAPI", "Bot token", "secret", "From BotFather."), ("chatId", "Chat id", "text", "The chat or group the bot sends to.")]),
    ("pushover", "Pushover", [("accessToken", "Application token", "secret", ""), ("userToken", "User key", "secret", "")]),
    ("gotify", "Gotify", [("url", "Gotify address", "address", "Such as http://192.168.1.20:8070"), ("token", "Application token", "secret", "")]),
    ("ntfy", "ntfy", [("url", "ntfy address", "address", "Such as https://ntfy.sh"), ("topic", "Topic", "text", "The topic your phone listens to.")]),
    ("webhook", "Webhook", [("webhookUrl", "Webhook address", "secret", "Seerr sends each message to this address as JSON.")]),
)


def _result(done, skipped):
    return {"changed": len(done), "skipped": skipped, "done": done}


def _gone(i, why="That is not there any more"):
    return {"id": i, "name": "", "why": why}


class _OwnApp(AppAdapter):
    """An app a plug-in runs (plug-in API 1.34), reached through plugin_app_ops, as Kavita is."""

    def find_service(self, services_list):
        import os

        from .. import app_adapters, plugins_admin
        data = app_adapters.DATA_DIR
        if not data:
            return None
        return {"plugin": self.id} if os.path.isfile(os.path.join(plugins_admin.folder(data, self.id), "manifest.json")) else None

    def _call(self, services_list, method, path, body=None):
        from .. import app_adapters, plugin_app_ops
        try:
            s = plugin_app_ops.service_for(services_list, self.id, app_adapters.DATA_DIR)
        except plugin_app_ops.NotSetUp as e:
            raise services.ServiceError(str(e)) from None
        entry = plugin_app_ops.registry()[0][self.id]
        headers = {**plugin_app_ops._headers(entry, s["api_key"]), "Content-Type": "application/json"}
        req = urllib.request.Request(s["url"] + path, method=method, headers=headers,
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with plugin_app_ops._opener().open(req, timeout=TIMEOUT) as r:  # the plug-in's own container  # nosec B310
                raw = r.read(4_000_000)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise services.ServiceError(f"{self.name} refused Starboard's key. {self.key_help}") from None
            if e.code == 404:
                raise services.ServiceError(f"{self.name} did not find that") from None
            raise services.ServiceError(f"{self.name} answered with error {e.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise services.ServiceError(f"Cannot reach {self.name}. Check that its plug-in is running") from None
        try:
            return json.loads(raw) if raw[:1] in (b"[", b"{") else raw.decode("utf-8", "replace")
        except ValueError:
            raise services.ServiceError(f"{self.name} sent something that is not JSON") from None


class Wizarr(_OwnApp):
    id = "wizarr"
    name = "Wizarr"
    service_type = "wizarr"
    page = ""
    key_help = "Make a key in Wizarr, Settings, API keys, and save it in this plug-in's settings"

    def _users(self, services_list):
        got = self._call(services_list, "GET", "/api/users")
        return [u for u in (got.get("users") if isinstance(got, dict) else None) or [] if isinstance(u, dict) and isinstance(u.get("id"), int)][:500]

    def _user(self, services_list, i):
        return next((u for u in self._users(services_list) if str(u["id"]) == str(i)), None)

    # People made through Wizarr ----------------------------------------------------------------------------------
    def people(self, services_list):
        return [{"id": str(u["id"]), "name": str(u.get("username") or u.get("email") or u["id"])[:120], "admin": False, "paused": False,
                 "hidden": False, "seen": None, "expires": str(u.get("expires") or "")[:10], "server": str(u.get("server") or "")[:60]}
                for u in self._users(services_list)]

    def people_remove(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:50]:
            u = self._user(services_list, i) if str(i).isdigit() else None
            if u is None:
                skipped.append(_gone(i, "That person is not there any more"))
                continue
            self._call(services_list, "DELETE", f"/api/users/{int(i)}")
            done.append({"id": i, "name": str(u.get("username") or i)})
        return _result(done, skipped)

    def people_access_form(self, services_list, ids):
        users = [self._user(services_list, i) if str(i).isdigit() else None for i in ids[:50]]
        if not ids or any(u is None for u in users):
            raise LookupError("That person is not there any more")
        ends = {str(u.get("expires") or "")[:10] for u in users}
        one = next(iter(ends)) if len(ends) == 1 else ""
        about = "When their access ends, Wizarr turns their account off on the media server. Wizarr deletes nothing."
        return {"values": {"ends": "date" if one else "never", "date": one or ""},
                "schema": {"schema": 1, "id": "wizarr.people.access", "title": "How long access lasts", "about": about,
                           "groups": [{"id": "access", "title": "How long access lasts", "about": about, "fields": [
                               {"key": "ends", "kind": "choice", "label": "Access", "required": True,
                                "choices": [{"value": "never", "label": "Never ends"}, {"value": "date", "label": "Ends on a day"}]},
                               {"key": "date", "kind": "text", "label": "Last day", "max_length": 10, "show_if": {"key": "ends", "value": "date"},
                                "hint": "As year, month and day, such as 2027-03-31."}]}]}}

    def people_access(self, services_list, ids, how=""):
        if not isinstance(how, dict) or how.get("ends") not in ("never", "date"):
            raise ValueError("Choose when their access ends first")
        when = None
        if how["ends"] == "date":
            day = str(how.get("date") or "").strip()
            try:
                if not ISO_DAY.match(day):
                    raise ValueError
                when = datetime.date.fromisoformat(day)
            except ValueError:
                raise ValueError("Give the last day as year, month and day, such as 2027-03-31") from None
            if when < datetime.date.today():
                raise ValueError("Choose a day that has not passed yet")
        done, skipped = [], []
        for i in ids[:50]:
            u = self._user(services_list, i) if str(i).isdigit() else None
            if u is None:
                skipped.append(_gone(i, "That person is not there any more"))
                continue
            # Wizarr's own check refuses "expires": null, so no end is sent as an empty object (tried, 23 December 2026)
            self._call(services_list, "PUT", f"/api/users/{int(i)}/update-expiry",
                       {"expires": f"{when.isoformat()}T23:59:59"} if when else {})
            after = (self._user(services_list, i) or {}).get("expires")
            done.append({"id": i, "name": str(u.get("username") or i), "before": f"ends {str(u['expires'])[:10]}" if u.get("expires") else "never ends",
                         "after": f"ends {str(after)[:10]}" if after else "never ends"})
        return _result(done, skipped)

    # Invitations -------------------------------------------------------------------------------------------------
    def _invitations(self, services_list):
        got = self._call(services_list, "GET", "/api/invitations")
        return [x for x in (got.get("invitations") if isinstance(got, dict) else None) or [] if isinstance(x, dict) and isinstance(x.get("id"), int)][:200]

    def invitations(self, services_list):
        return [{"id": str(x["id"]), "name": str(x.get("code") or x["id"])[:40], "state": str(x.get("status") or "")[:20],
                 "expires": str(x.get("expires") or "")[:19], "used_by": str(x.get("used_by") or "")[:120],
                 "lasts": "" if str(x.get("duration") or "unlimited") == "unlimited" else f"{x['duration']} days",
                 "many": bool(x.get("unlimited"))}
                for x in self._invitations(services_list)]

    def invitations_add_form(self, services_list, ids):
        libs = self._call(services_list, "GET", "/api/libraries")
        libs = [x for x in (libs.get("libraries") if isinstance(libs, dict) else None) or [] if isinstance(x, dict) and isinstance(x.get("id"), int) and x.get("enabled", True)]
        fields = [
            {"key": "days", "kind": "choice", "label": "The link works for", "required": True,
             "choices": [{"value": "1", "label": "1 day"}, {"value": "7", "label": "7 days"}, {"value": "30", "label": "30 days"}, {"value": "never", "label": "Until you remove it"}]},
            {"key": "uses", "kind": "choice", "label": "Who can use it", "required": True,
             "choices": [{"value": "one", "label": "One person"}, {"value": "many", "label": "Anyone with the link, until it ends"}]},
            {"key": "lasts", "kind": "choice", "label": "Their access lasts", "required": True,
             "choices": [{"value": "unlimited", "label": "Until you end it"}, {"value": "30", "label": "30 days"}, {"value": "90", "label": "90 days"}, {"value": "365", "label": "A year"}]}]
        if libs:
            fields.append({"key": "libraries", "kind": "choices", "label": "Libraries they can use",
                           "hint": "Choose none for every library.",
                           "choices": [{"value": str(x["id"]), "label": f"{x.get('name')} ({x.get('server_name')})"[:80]} for x in libs[:60]]})
        about = "Wizarr makes a link. The person opens it and makes their own account on your media server."
        return {"values": {"days": "7", "uses": "one", "lasts": "unlimited", "libraries": []},
                "schema": {"schema": 1, "id": "wizarr.invitations.add", "title": "Make an invitation", "about": about,
                           "groups": [{"id": "invitation", "title": "The invitation", "about": about, "fields": fields}]}}

    def invitations_add(self, services_list, ids, how=""):
        if not isinstance(how, dict) or how.get("days") not in ("1", "7", "30", "never") or how.get("lasts") not in ("unlimited", "30", "90", "365"):
            raise ValueError("Choose how long the link works and how long access lasts first")
        servers = self._call(services_list, "GET", "/api/servers")
        sids = [s["id"] for s in (servers.get("servers") if isinstance(servers, dict) else None) or [] if isinstance(s, dict) and isinstance(s.get("id"), int) and s.get("verified", True)]
        if not sids:
            raise ValueError("Wizarr has no media server yet. Connect Jellyfin in Wizarr first")
        body = {"server_ids": sids[:10], "expires_in_days": int(how["days"]) if how["days"] != "never" else 0,
                "duration": how["lasts"], "unlimited": how.get("uses") == "many",
                "library_ids": [int(x) for x in (how.get("libraries") or []) if str(x).isdigit()][:60]}
        got = self._call(services_list, "POST", "/api/invitations", body)
        inv = (got or {}).get("invitation") if isinstance(got, dict) else None
        if not isinstance(inv, dict) or not inv.get("code"):
            raise services.ServiceError("Wizarr did not make the invitation")
        code = str(inv["code"])[:40]
        return {"changed": 1, "skipped": [], "done": [{"id": str(inv.get("id")), "name": code}],
                "said": f"Invitation {code} made. Give the person the link {str(inv.get('url') or '')[:80]} on Wizarr's address"}

    def invitations_remove(self, services_list, ids, how=""):
        have = {str(x["id"]): x for x in self._invitations(services_list)}
        done, skipped = [], []
        for i in ids[:50]:
            if i not in have:
                skipped.append(_gone(i, "That invitation is not there any more"))
                continue
            self._call(services_list, "DELETE", f"/api/invitations/{int(i)}")
            done.append({"id": i, "name": str(have[i].get("code") or i)})
        return _result(done, skipped)


class Seerr(_OwnApp):
    id = "seerr"
    name = "Seerr"
    service_type = "seerr"
    page = ""
    key_help = "Finish setting Seerr up on its own page first"

    def _users(self, services_list):
        got = self._call(services_list, "GET", "/api/v1/user?take=500&skip=0")
        return [u for u in (got.get("results") if isinstance(got, dict) else None) or [] if isinstance(u, dict) and isinstance(u.get("id"), int)]

    def _user(self, services_list, i):
        return next((u for u in self._users(services_list) if str(u["id"]) == str(i)), None)

    @staticmethod
    def _name(u):
        return str(u.get("displayName") or u.get("jellyfinUsername") or u.get("username") or u.get("email") or u["id"])[:120]

    # People ------------------------------------------------------------------------------------------------------
    def people(self, services_list):
        return [{"id": str(u["id"]), "name": self._name(u), "admin": bool(int(u.get("permissions") or 0) & ADMIN) or u["id"] == 1,
                 "paused": False, "hidden": False, "seen": u.get("updatedAt")} for u in self._users(services_list)]

    def people_remove(self, services_list, ids, how=""):
        done, skipped = [], []
        for i in ids[:50]:
            u = self._user(services_list, i) if str(i).isdigit() else None
            if u is None:
                skipped.append(_gone(i, "That person is not there any more"))
            elif u["id"] == 1:
                skipped.append({"id": i, "name": self._name(u), "why": "Seerr's owner account cannot be removed"})
            else:
                self._call(services_list, "DELETE", f"/api/v1/user/{u['id']}")
                done.append({"id": i, "name": self._name(u)})
        return _result(done, skipped)

    def people_access_form(self, services_list, ids):
        users = [self._user(services_list, i) if str(i).isdigit() else None for i in ids[:50]]
        if not ids or any(u is None for u in users):
            raise LookupError("That person is not there any more")
        masks = {int(u.get("permissions") or 0) for u in users}
        mask = next(iter(masks)) if len(masks) == 1 else 0
        about = ("What each person may do in Seerr. Seerr's owner keeps every right." if any(u["id"] == 1 for u in users)
                 else "What each person may do in Seerr. Other rights they have in Seerr stay as they are.")
        return {"values": {"rights": [v for v, _ in PERMS if mask & int(v)]},
                "schema": {"schema": 1, "id": "seerr.people.access", "title": "Rights in Seerr", "about": about,
                           "groups": [{"id": "rights", "title": "Rights in Seerr", "about": about, "fields": [
                               {"key": "rights", "kind": "choices", "label": "They can", "choices": [{"value": v, "label": w} for v, w in PERMS]}]}]}}

    def people_access(self, services_list, ids, how=""):
        if not isinstance(how, dict) or not isinstance(how.get("rights"), list):
            raise ValueError("Choose what they can do first")
        chosen = sum(int(v) for v, _ in PERMS if v in how["rights"])
        ours = sum(int(v) for v, _ in PERMS)
        done, skipped = [], []
        for i in ids[:50]:
            u = self._user(services_list, i) if str(i).isdigit() else None
            if u is None:
                skipped.append(_gone(i, "That person is not there any more"))
                continue
            if u["id"] == 1:
                skipped.append({"id": i, "name": self._name(u), "why": "Seerr's owner keeps every right"})
                continue
            before = int(u.get("permissions") or 0)
            after = (before & ~ours) | chosen  # rights Starboard does not show are kept as they were
            self._call(services_list, "POST", f"/api/v1/user/{u['id']}/settings/permissions", {"permissions": after})
            now = int((self._call(services_list, "GET", f"/api/v1/user/{u['id']}/settings/permissions") or {}).get("permissions") or 0)
            words = lambda m: ", ".join(w.split(":")[0].lower() for v, w in PERMS if m & int(v)) or "no rights Starboard shows"  # noqa: E731
            done.append({"id": i, "name": self._name(u), "before": words(before), "after": words(now)})
        return _result(done, skipped)

    def people_add_form(self, services_list, ids):
        have = {str(u.get("jellyfinUserId")) for u in self._users(services_list)}
        jf = self._call(services_list, "GET", "/api/v1/settings/jellyfin/users")
        new = [u for u in jf if isinstance(u, dict) and isinstance(u.get("id"), str) and u["id"] not in have] if isinstance(jf, list) else []
        about = "Seerr adds each person you choose from Jellyfin, with Seerr's usual rights. They sign in with their Jellyfin password."
        fields = [{"key": "people", "kind": "choices", "label": "People in Jellyfin", "required": True,
                   "choices": [{"value": u["id"], "label": str(u.get("username") or u["id"])[:60]} for u in new[:200]]}] if new else []
        return {"values": {"people": []}, "schema": {"schema": 1, "id": "seerr.people.add", "title": "Add people from Jellyfin",
                "about": about if new else "Everyone in Jellyfin is in Seerr already.", "groups": [{"id": "people", "title": "Add people from Jellyfin",
                "about": about if new else "Everyone in Jellyfin is in Seerr already.", "fields": fields}]}}

    def people_add(self, services_list, ids, how=""):
        chosen = [x for x in (how.get("people") if isinstance(how, dict) else None) or [] if isinstance(x, str) and re.fullmatch(r"[0-9a-f-]{8,64}", x)]
        if not chosen:
            raise ValueError("Choose at least one person first")
        got = self._call(services_list, "POST", "/api/v1/user/import-from-jellyfin", {"jellyfinUserIds": chosen[:100]})
        made = [u for u in got if isinstance(u, dict) and isinstance(u.get("id"), int)] if isinstance(got, list) else []
        return _result([{"id": str(u["id"]), "name": self._name(u)} for u in made], [])

    # Jobs -------------------------------------------------------------------------------------------------------
    def _jobs(self, services_list):
        got = self._call(services_list, "GET", "/api/v1/settings/jobs")
        return [j for j in got if isinstance(j, dict) and isinstance(j.get("id"), str)][:50] if isinstance(got, list) else []

    def tasks(self, services_list):
        words = dict(WHEN)
        return [{"id": SAFE.sub("-", j["id"])[:64], "name": str(j.get("name") or j["id"])[:120], "group": "Seerr's jobs",
                 "state": "running" if j.get("running") else "idle", "when": words.get(j.get("cronSchedule"), f"Seerr's own timetable ({j.get('cronSchedule')})"),
                 "last": ""} for j in self._jobs(services_list)]

    def tasks_run(self, services_list, ids, how=""):
        jobs = {j["id"]: j for j in self._jobs(services_list)}
        done, skipped = [], []
        for i in ids[:20]:
            if i not in jobs:
                skipped.append(_gone(i, "That job is not there any more"))
                continue
            self._call(services_list, "POST", f"/api/v1/settings/jobs/{urllib.parse.quote(i, safe='')}/run")
            done.append({"id": i, "name": str(jobs[i].get("name") or i)})
        return _result(done, skipped)

    def tasks_schedule_form(self, services_list, ids):
        j = next((j for j in self._jobs(services_list) if ids == [j["id"]]), None)
        if j is None:
            raise LookupError("That job is not there any more")
        now = j.get("cronSchedule")
        choices = [{"value": c, "label": w} for c, w in WHEN]
        about = f"Now: {dict(WHEN).get(now, 'its own timetable')}." + ("" if now in dict(WHEN) else " Saving replaces it with the time below.")
        return {"values": {"when": now if now in dict(WHEN) else "0 0 3 * * *"},
                "schema": {"schema": 1, "id": "seerr.tasks.schedule", "title": f"When {j.get('name')} runs"[:120], "about": about,
                           "groups": [{"id": "when", "title": "When it runs", "about": about,
                                       "fields": [{"key": "when", "kind": "choice", "label": "Runs", "required": True, "choices": choices}]}]}}

    def tasks_schedule(self, services_list, ids, how=""):
        jobs = {j["id"]: j for j in self._jobs(services_list)}
        if not isinstance(how, dict) or how.get("when") not in dict(WHEN):
            raise ValueError("Choose when it runs first")
        done, skipped = [], []
        for i in ids[:1]:
            if i not in jobs:
                skipped.append(_gone(i, "That job is not there any more"))
                continue
            self._call(services_list, "POST", f"/api/v1/settings/jobs/{urllib.parse.quote(i, safe='')}/schedule", {"schedule": how["when"]})
            now = next((j for j in self._jobs(services_list) if j["id"] == i), {})
            w = dict(WHEN)
            done.append({"id": i, "name": str(jobs[i].get("name") or i), "before": w.get(jobs[i].get("cronSchedule"), "its own timetable"),
                         "after": w.get(now.get("cronSchedule"), "its own timetable")})
        return _result(done, skipped)

    # Notifications ----------------------------------------------------------------------------------------------
    def _agent(self, services_list, agent):
        got = self._call(services_list, "GET", f"/api/v1/settings/notifications/{agent}")
        return got if isinstance(got, dict) else {}

    def notifications(self, services_list):
        out = []
        for aid, name, fields in AGENTS:
            a = self._agent(services_list, aid)
            ready = all(str((a.get("options") or {}).get(f) or "") for f, *_ in fields)
            out.append({"id": aid, "name": name, "on": bool(a.get("enabled")), "ready": ready})
        return out

    def notifications_edit_form(self, services_list, ids):
        agent = next((x for x in AGENTS if ids == [x[0]]), None)
        if agent is None:
            raise LookupError("Starboard cannot set that notification")
        aid, name, fields = agent
        a = self._agent(services_list, aid)
        opts = a.get("options") or {}
        values = {"on": bool(a.get("enabled"))}
        schema_fields = [{"key": "on", "kind": "switch", "label": f"Send messages by {name}"}]
        for f, label, kind, hint in fields:
            key = f.lower()
            if kind == "secret":
                values[key] = {"set": bool(opts.get(f))}
            else:
                values[key] = str(opts.get(f) or "")
            schema_fields.append({"key": key, "kind": kind, "label": label, **({"hint": hint} if hint else {})})
        about = f"Seerr sends a message by {name} when a request is made, approved, declined, available or fails."
        return {"values": values, "schema": {"schema": 1, "id": f"seerr.notifications.{aid}", "title": name, "about": about,
                                             "groups": [{"id": aid, "title": name, "about": about, "fields": schema_fields}]}}

    def notifications_edit(self, services_list, ids, how=""):
        agent = next((x for x in AGENTS if ids == [x[0]]), None)
        if agent is None:
            return _result([], [_gone(i, "Starboard cannot set that notification") for i in ids[:1]])
        aid, name, fields = agent
        if not isinstance(how, dict):
            raise ValueError("Fill in the form first")
        a = self._agent(services_list, aid)
        opts = dict(a.get("options") or {})
        for f, _, kind, _ in fields:
            v = how.get(f.lower())
            if kind == "secret" and isinstance(v, dict):
                v = v.get("value") if v.get("value") else None  # Keep: the saved one stays
            if isinstance(v, str) and v.strip():
                opts[f] = v.strip()[:500]
            elif kind != "secret" and v == "":
                opts[f] = ""
        on = bool(how.get("on"))
        if on and not all(str(opts.get(f) or "") for f, *_ in fields):
            raise ValueError(f"Fill in every field before you switch {name} on")
        body = {**a, "enabled": on, "options": opts}
        if on and not int(a.get("types") or 0):
            body["types"] = TYPES
        self._call(services_list, "POST", f"/api/v1/settings/notifications/{aid}", body)
        after = self._agent(services_list, aid)
        return _result([{"id": aid, "name": name, "before": "on" if a.get("enabled") else "off", "after": "on" if after.get("enabled") else "off"}], [])

    def notifications_test(self, services_list, ids, how=""):
        agent = next((x for x in AGENTS if ids == [x[0]]), None)
        if agent is None:
            return _result([], [_gone(i, "Starboard cannot set that notification") for i in ids[:1]])
        aid, name, fields = agent
        a = self._agent(services_list, aid)
        if not all(str((a.get("options") or {}).get(f) or "") for f, *_ in fields):
            return _result([], [{"id": aid, "name": name, "why": "Fill it in with Change first"}])
        try:
            self._call(services_list, "POST", f"/api/v1/settings/notifications/{aid}/test", {**a, "enabled": True})
        except services.ServiceError as e:
            return {"changed": 1, "skipped": [], "done": [{"id": aid, "name": name}], "said": f"the test message by {name} did not go: {e}"}
        return {"changed": 1, "skipped": [], "done": [{"id": aid, "name": name}], "said": f"a test message went by {name}. Check that it arrived"}
