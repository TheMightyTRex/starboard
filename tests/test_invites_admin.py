"""Wizarr and Seerr on the shared pages (DASH-864): against stand-ins that answer as Wizarr v2026.10.1 and Seerr 3.5.2
did on test servers on 23 December 2026. The way in (plugin_app_ops.service_for) is Kavita's, tested with Kavita."""
import tempfile
import unittest
from unittest import mock

from starboard import app_adapters, services, shared_pages
from starboard.app_adapters import invites
from tests.app_adapter_contract import AdapterContract


class StandIn:
    def __init__(self):
        self.seen = []
        self.wz_users = {1: {"id": 1, "username": "owner", "server": "Jellyfin", "expires": None},
                         2: {"id": 2, "username": "anna", "server": "Jellyfin", "expires": None}}
        self.invites = {1: {"id": 1, "code": "5LKVRK1CNA", "url": "/j/5LKVRK1CNA", "status": "pending", "expires": "2026-12-30T03:43:09",
                            "used_by": None, "duration": "30", "unlimited": False}}
        self.sr_users = {1: {"id": 1, "displayName": "a5admin", "jellyfinUserId": "aa" * 16, "permissions": 2, "updatedAt": "2026-12-23T03:23:03.000Z"},
                         2: {"id": 2, "displayName": "anna", "jellyfinUserId": "bb" * 16, "permissions": 32, "updatedAt": None}}
        self.jobs = [{"id": "jellyfin-full-scan", "name": "Jellyfin Full Library Scan", "cronSchedule": "0 0 3 * * *", "running": False}]
        self.agents = {a: {"enabled": False, "types": 0, "options": {f: "" for f, *_ in fields}} for a, _, fields in invites.AGENTS}

    def __call__(self, adapter, services_list, method, path, body=None):
        self.seen.append((method, path, body))
        return (self.wizarr if adapter.id == "wizarr" else self.seerr)(method, path, body)

    def wizarr(self, method, path, body):
        if (method, path) == ("GET", "/api/users"):
            return {"users": [dict(u) for u in self.wz_users.values()]}
        if method == "DELETE" and path.startswith("/api/users/"):
            del self.wz_users[int(path.rsplit("/", 1)[1])]
            return {"message": "ok"}
        if method == "PUT" and path.endswith("/update-expiry"):
            assert "expires" not in body or body["expires"] is not None, "Wizarr refuses null"
            self.wz_users[int(path.split("/")[3])]["expires"] = body.get("expires")
            return {"message": "ok"}
        if (method, path) == ("GET", "/api/invitations"):
            return {"invitations": list(self.invites.values())}
        if (method, path) == ("GET", "/api/servers"):
            return {"servers": [{"id": 1, "name": "Jellyfin", "verified": True}]}
        if (method, path) == ("GET", "/api/libraries"):
            return {"libraries": [{"id": 1, "name": "Films", "server_name": "Jellyfin", "enabled": True}]}
        if (method, path) == ("POST", "/api/invitations"):
            n = max(self.invites) + 1
            self.invites[n] = {"id": n, "code": "HZ2JYJMP2S", "url": "/j/HZ2JYJMP2S", "status": "pending", "expires": None, "used_by": None,
                               "duration": body["duration"], "unlimited": body["unlimited"], "body": body}
            return {"invitation": self.invites[n]}
        if method == "DELETE" and path.startswith("/api/invitations/"):
            del self.invites[int(path.rsplit("/", 1)[1])]
            return {"message": "ok"}
        raise services.ServiceError("Wizarr did not find that")

    def seerr(self, method, path, body):
        if method == "GET" and path.startswith("/api/v1/user?"):
            return {"results": [dict(u) for u in self.sr_users.values()]}
        if method == "DELETE" and path.startswith("/api/v1/user/"):
            del self.sr_users[int(path.rsplit("/", 1)[1])]
            return {}
        if path.endswith("/settings/permissions"):
            u = self.sr_users[int(path.split("/")[4])]
            if method == "POST":
                u["permissions"] = body["permissions"]
            return {"permissions": u["permissions"]}
        if path == "/api/v1/settings/jellyfin/users":
            return [{"id": "aa" * 16, "username": "a5admin"}, {"id": "bb" * 16, "username": "anna"}, {"id": "cc" * 16, "username": "ben"}]
        if path == "/api/v1/user/import-from-jellyfin":
            self.sr_users[3] = {"id": 3, "displayName": "ben", "jellyfinUserId": body["jellyfinUserIds"][0], "permissions": 32}
            return [self.sr_users[3]]
        if path == "/api/v1/settings/jobs":
            return self.jobs
        if path.startswith("/api/v1/settings/jobs/"):
            job = next(j for j in self.jobs if j["id"] == path.split("/")[5])
            if path.endswith("/schedule"):
                job["cronSchedule"] = body["schedule"]
            return job
        if path.startswith("/api/v1/settings/notifications/"):
            agent = path.split("/")[5]
            if path.endswith("/test"):
                return {}
            if method == "POST":
                self.agents[agent] = body
            return self.agents[agent]
        raise services.ServiceError("Seerr did not find that")


class Base(unittest.TestCase):
    app_id = "wizarr"

    def setUp(self):
        self.app = StandIn()
        app = self.app
        p = mock.patch.object(invites._OwnApp, "_call", lambda adapter, *a: app(adapter, *a))
        p.start()
        self.addCleanup(p.stop)
        self.adapter = app_adapters.load(self.app_id)
        self.saved = []
        self.sent = lambda: [(m, path) for m, path, _ in self.app.seen]


class WizarrContract(AdapterContract, Base):
    pass


class SeerrContract(AdapterContract, Base):
    app_id = "seerr"


class Wizarr(Base):
    def test_offers_people_and_invitations_only_when_the_plugin_is_there(self):
        self.assertEqual(self.adapter.ideas(), {"people": ["remove", "access"], "invitations": ["add", "remove"]})
        with tempfile.TemporaryDirectory() as d, mock.patch.object(app_adapters, "DATA_DIR", d):
            self.assertFalse(shared_pages.overview([], "wizarr")["ready"])
        self.assertEqual(self.app.seen, [], "the overview asks the app nothing")

    def test_access_ends_on_a_day_or_never(self):
        got = self.adapter.people_access([], ["2"], {"ends": "date", "date": "2099-03-31"})
        self.assertEqual((got["done"][0]["before"], got["done"][0]["after"]), ("never ends", "ends 2099-03-31"))
        got = self.adapter.people_access([], ["2"], {"ends": "never", "date": ""})
        self.assertEqual(got["done"][0]["after"], "never ends")
        for bad in ("2020-01-01", "31/03/2099", "2099-02-30"):
            with self.assertRaises(ValueError):
                self.adapter.people_access([], ["2"], {"ends": "date", "date": bad})

    def test_an_invitation_is_made_for_one_person_and_removed(self):
        form = self.adapter.invitations_add_form([], [])
        self.assertEqual([f["key"] for f in form["schema"]["groups"][0]["fields"]], ["days", "uses", "lasts", "libraries"])
        got = self.adapter.invitations_add([], [], {"days": "30", "uses": "one", "lasts": "90", "libraries": ["1"]})
        self.assertIn("HZ2JYJMP2S", got["said"])
        body = self.app.invites[2]["body"]
        self.assertEqual((body["server_ids"], body["expires_in_days"], body["duration"], body["unlimited"], body["library_ids"]), ([1], 30, "90", False, [1]))
        self.assertEqual(self.adapter.invitations_remove([], ["2"])["changed"], 1)
        self.assertNotIn(2, self.app.invites)


class Seerr(Base):
    app_id = "seerr"

    def test_offers_people_jobs_and_notifications(self):
        self.assertEqual(self.adapter.ideas(), {"people": ["remove", "access", "add"], "tasks": ["run", "schedule"], "notifications": ["edit", "test"]})

    def test_the_owner_is_never_removed_or_changed(self):
        self.assertEqual(self.adapter.people_remove([], ["1"])["changed"], 0)
        self.assertEqual(self.adapter.people_access([], ["1"], {"rights": []})["changed"], 0)
        self.assertEqual(self.app.sr_users[1]["permissions"], 2)

    def test_rights_change_and_others_are_kept(self):
        self.app.sr_users[2]["permissions"] = 32 | 64  # request and vote: vote is not on Starboard's list
        got = self.adapter.people_access([], ["2"], {"rights": ["262144", "16"]})
        self.assertEqual(self.app.sr_users[2]["permissions"], 32 | 64 | 262144 | 16)
        self.assertEqual(got["done"][0]["after"], "manage requests, request films")

    def test_people_are_added_from_jellyfin(self):
        form = self.adapter.people_add_form([], [])
        self.assertEqual([c["label"] for c in form["schema"]["groups"][0]["fields"][0]["choices"]], ["ben"])
        self.assertEqual(self.adapter.people_add([], [], {"people": ["cc" * 16]})["done"][0]["name"], "ben")
        with self.assertRaises(ValueError):
            self.adapter.people_add([], [], {"people": ["../x"]})

    def test_jobs_run_and_change_when(self):
        self.assertEqual(self.adapter.tasks([])[0]["when"], "Every day at 03:00")
        self.adapter.tasks_schedule([], ["jellyfin-full-scan"], {"when": "0 0 3 * * 0"})
        self.assertEqual(self.app.jobs[0]["cronSchedule"], "0 0 3 * * 0")
        with self.assertRaises(ValueError):
            self.adapter.tasks_schedule([], ["jellyfin-full-scan"], {"when": "* * * * * *"})

    def test_a_notification_is_set_switched_on_and_its_token_never_shown(self):
        self.adapter.notifications_edit([], ["gotify"], {"on": True, "url": "http://gotify.example", "token": "secret-token-1234"})
        a = self.app.agents["gotify"]
        self.assertEqual((a["enabled"], a["types"], a["options"]["token"]), (True, invites.TYPES, "secret-token-1234"))
        form = self.adapter.notifications_edit_form([], ["gotify"])
        self.assertEqual(form["values"]["token"], {"set": True})
        self.assertNotIn("secret-token-1234", str(self.adapter.notifications([])) + str(form))
        self.adapter.notifications_edit([], ["gotify"], {"on": False, "url": "http://gotify.example", "token": {"set": True}})
        self.assertEqual((self.app.agents["gotify"]["enabled"], self.app.agents["gotify"]["options"]["token"]), (False, "secret-token-1234"))
        with self.assertRaises(ValueError):
            self.adapter.notifications_edit([], ["discord"], {"on": True, "webhookurl": {"set": False}})

    def test_changing_a_notification_needs_the_password(self):
        self.assertEqual(app_adapters.RISK[("notifications", "edit")], "password")


if __name__ == "__main__":
    unittest.main()
