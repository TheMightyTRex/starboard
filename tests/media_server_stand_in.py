"""A small stand-in media server (DASH-860, batch A1) that keeps what it is told, for the shared pages' changes: Jellyfin's
and Emby's libraries (by name, as the real ones keep them). The tests use it through services._fetch (fetch_for), and the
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
