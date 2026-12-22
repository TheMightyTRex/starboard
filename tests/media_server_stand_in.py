"""A small stand-in media server (DASH-860, batch A1) that keeps what it is told, for the shared pages' changes: Jellyfin's
and Emby's libraries (by name, as the real ones keep them), people's policies and when scheduled tasks run. The tests use it through services._fetch (fetch_for), and the
example server answers the made-up Jellyfin's administration calls with it, so a person can try every change on made-up
data. No real server is ever changed."""
import json
import threading
import urllib.parse

from starboard import services


class MediaServerStandIn:
    def __init__(self, prefix=""):
        self.prefix, self.seen, self.lock = prefix, [], threading.Lock()
        self.libs = [{"Name": "Films", "CollectionType": "movies", "Locations": ["/data/media/movies"]},
                     {"Name": "Series", "CollectionType": "tvshows", "Locations": ["/data/media/tv"]}]
        # The example server's five made-up people (the first an administrator, Tom paused), with whole policies.
        self.users = [{"Id": i, "Name": n, "LastActivityDate": seen,
                       "Policy": {"IsAdministrator": n == "Sam", "IsDisabled": n == "Tom", "IsHidden": False, "EnableAllFolders": True,
                                  "EnabledFolders": [], "MaxParentalRating": None, "EnableContentDownloading": True,
                                  "EnableContentDeletion": n == "Sam", "MaxActiveSessions": 0, "EnableRemoteAccess": True,
                                  "AuthenticationProviderId": "Jellyfin.Server.Implementations.Users.DefaultAuthenticationProvider"}}
                      for i, n, seen in (("e" * 32, "Sam", "2026-12-12T18:20:00Z"), ("u2", "Alex", "2026-12-13T21:05:00Z"), ("u3", "Jo", "2026-12-10T09:40:00Z"),
                                         ("u4", "Priya", "2026-12-14T07:15:00Z"), ("u5", "Tom", "2026-11-02T16:00:00Z"))]
        self.ratings = [{"Name": "U", "Value": 0}, {"Name": "PG", "Value": 10}, {"Name": "12", "Value": 12}, {"Name": "PG-13", "Value": 13},
                        {"Name": "15", "Value": 15}, {"Name": "18", "Value": 18}]
        self.devices = [{"Id": "d1", "Name": "Lounge TV", "AppName": "Jellyfin Android TV", "AppVersion": "0.18", "LastUserName": "Sam",
                         "DateLastActivity": "2026-12-20T20:00:00Z"}, {"Id": "d2", "Name": "Phone", "AppName": "Web", "LastUserName": "Alex"}]
        self.tasks = [{"Id": "t1", "Name": "Scan media library", "Category": "Library", "State": "Idle",
                       "Triggers": [{"Type": "IntervalTrigger", "IntervalTicks": 12 * 36_000_000_000}],
                       "LastExecutionResult": {"Status": "Completed", "EndTimeUtc": "2026-12-21T03:31:00Z"}},
                      {"Id": "t2", "Name": "Clean up the cache", "Category": "Maintenance", "State": "Idle",
                       "Triggers": [{"Type": "DailyTrigger", "TimeOfDayTicks": 3 * 36_000_000_000}, {"Type": "StartupTrigger"}]}]

    @staticmethod
    def item_id(name):
        """Jellyfin's id for a library comes from its folder, so a rename gives it a new one; so does this."""
        return "lib" + "".join(c for c in name.lower() if c.isalnum())[:20]

    def handle(self, method, path, body=None):
        """(status, answer) for one request, or None when it is not one of these calls."""
        route, _, query = path.partition("?")
        q = {k: v[0] for k, v in urllib.parse.parse_qs(query).items()}
        with self.lock:
            self.seen.append((method, route, q, body))
            lib = next((x for x in self.libs if x["Name"] == q.get("name") or (isinstance(body, dict) and x["Name"] == body.get("Name"))), None)
            if (method, route) == ("GET", "/Library/VirtualFolders"):
                return 200, [dict(x, ItemId=self.item_id(x["Name"])) for x in self.libs]
            if (method, route) == ("POST", "/Library/VirtualFolders") and q.get("name") and q.get("paths"):
                self.libs.append({"Name": q["name"], "CollectionType": q.get("collectionType", ""), "Locations": [q["paths"]]})
                return 204, None
            if (method, route) == ("DELETE", "/Library/VirtualFolders") and lib:
                self.libs.remove(lib)
                return 204, None
            if (method, route) == ("POST", "/Library/VirtualFolders/Name") and lib and q.get("newName"):
                lib["Name"] = q["newName"]
                return 204, None
            if (method, route) == ("POST", "/Library/VirtualFolders/Paths") and lib:
                lib["Locations"].append(body["PathInfo"]["Path"])
                return 204, None
            if (method, route) == ("DELETE", "/Library/VirtualFolders/Paths") and lib and q.get("path") in lib["Locations"]:
                lib["Locations"].remove(q["path"])
                return 204, None
            parts = route.strip("/").split("/")
            if (method, route) == ("GET", "/Users"):
                return 200, [json.loads(json.dumps(u)) for u in self.users]
            user = next((u for u in self.users if len(parts) > 1 and parts[0] == "Users" and u["Id"] == parts[1]), None)
            if method == "GET" and user and len(parts) == 2:
                return 200, json.loads(json.dumps(user))
            if method == "POST" and user and parts[2:] == ["Policy"] and isinstance(body, dict):
                user["Policy"] = body
                return 204, None
            if (method, route) == ("GET", "/Devices"):
                return 200, {"Items": [dict(d) for d in self.devices]}
            gone = next((d for d in self.devices if d["Id"] == (q.get("id") or q.get("Id"))), None)
            if (method, route) == ("DELETE", "/Devices") and gone:
                self.devices.remove(gone)
                return 204, None
            if (method, route) == ("GET", "/Localization/ParentalRatings"):
                return 200, list(self.ratings)
            if method == "GET" and parts[0] == "ScheduledTasks" and len(parts) == 1:
                return 200, json.loads(json.dumps(self.tasks))
            if method == "POST" and parts[:2] == ["ScheduledTasks", "Running"] and any(t["Id"] == parts[-1] for t in self.tasks):
                return 204, None
            task = next((t for t in self.tasks if len(parts) > 1 and parts[0] == "ScheduledTasks" and t["Id"] == parts[1]), None)
            if method == "GET" and task and len(parts) == 2:
                return 200, json.loads(json.dumps(task))
            if method == "POST" and task and parts[2:] == ["Triggers"] and isinstance(body, list):
                task["Triggers"] = body
                return 204, None
        return None

    def __call__(self, service, req, timeout):
        """services._fetch for the tests: the path after the address and prefix, the body as JSON."""
        url = urllib.parse.urlsplit(req.full_url)
        assert url.path.startswith(self.prefix), url.path
        path = url.path[len(self.prefix):] + (f"?{url.query}" if url.query else "")
        got = self.handle(req.get_method(), path, json.loads(req.data) if req.data else None)
        if got is None:
            raise services.ServiceError(f"The stand-in has no answer for {req.get_method()} {url.path}")
        return got[1] if got[1] is not None else ""

    def changes(self):
        return [(m, p) for m, p, *_ in self.seen if m != "GET"]


class EmbyStandIn(MediaServerStandIn):
    """Emby 4.10 as it answered on a real server (DASH-887): a library has an id that stays through a rename and a Guid that
    a person's EnabledFolders holds, and the library changes are asked by that id in the body. Its calls by name answer 204
    and change nothing, or 500, as the real one did. People and devices answer as in MediaServerStandIn."""

    def __init__(self, prefix="/emby"):
        super().__init__(prefix)
        for n, x in enumerate(self.libs, 3):
            x.update(Id=str(n), Guid=f"{n:032x}")
        self.next = 10
        for u in self.users:
            pol = u["Policy"]
            pol["SimultaneousStreamLimit"] = pol.pop("MaxActiveSessions", 0)

    def handle(self, method, path, body=None):
        route, _, query = path.partition("?")
        if not route.startswith("/Library/VirtualFolders"):
            return super().handle(method, path, body)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(query).items()}
        with self.lock:
            self.seen.append((method, route, q, body))
            lib = next((x for x in self.libs if isinstance(body, dict) and x["Id"] == body.get("Id")), None)
            if (method, route) == ("GET", "/Library/VirtualFolders"):
                return 200, [dict(x, ItemId=x["Id"]) for x in self.libs]
            if (method, route) == ("POST", "/Library/VirtualFolders") and q.get("name") and q.get("paths"):
                self.libs.append({"Name": q["name"], "CollectionType": q.get("collectionType", ""), "Locations": [q["paths"]],
                                  "Id": str(self.next), "Guid": f"{self.next:032x}"})
                self.next += 1
                return 204, None
            if (method, route) == ("POST", "/Library/VirtualFolders/Delete") and lib:
                self.libs.remove(lib)
            elif (method, route) == ("POST", "/Library/VirtualFolders/Name") and lib and body.get("NewName"):
                lib["Name"] = body["NewName"]
            elif (method, route) == ("POST", "/Library/VirtualFolders/Paths") and lib:
                lib["Locations"].append((body.get("PathInfo") or {}).get("Path") or body.get("Path"))
            elif (method, route) == ("POST", "/Library/VirtualFolders/Paths/Delete") and lib and body.get("Path") in lib["Locations"]:
                lib["Locations"].remove(body["Path"])
            elif method == "POST" and not lib:
                raise services.ServiceError("Emby answered with error 500")  # "Unrecognized Guid format", as it answered a body by name
        return 204, None  # DELETE by name: answered, nothing changed
