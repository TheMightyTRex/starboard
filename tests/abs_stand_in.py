"""A small stand-in Audiobookshelf (DASH-863, batch A4) that keeps what it is told, answering as Audiobookshelf 3.0.0
did on a test server on 22 December 2026: libraries (add, change, scan, remove), the folders it can reach, backups and
the backup timetable. The tests use it through services._fetch; the example server answers the made-up
Audiobookshelf's calls with it, so a person can try every change on made-up data. No real server is ever changed."""
import json
import threading
import urllib.parse

from starboard import services

KEY = "abs-made-up-key-0123456789"
FOLDERS = ("/media/audiobooks", "/media/books", "/media/radio", "/media/podcasts")


class AbsStandIn:
    def __init__(self, prefix=""):
        self.prefix, self.seen, self.lock, self.n = prefix, [], threading.Lock(), 0
        self.libs = [self._lib("lib-audiobooks", "Audiobooks", "book", ["/media/audiobooks"], 48, None),
                     self._lib("lib-radio", "Radio", "podcast", ["/media/radio"], 12, "0 4 * * *")]
        self.backups = [{"id": "2026-12-20T0130", "key": "sqlite", "datePretty": "Sun, Dec 20 2026 01:30", "fileSize": 1_843_200,
                         "createdAt": 1797730200000, "serverVersion": "3.0.0"}]
        self.settings = {"backupSchedule": "30 1 * * *", "backupsToKeep": 2, "maxBackupSize": 1}

    @staticmethod
    def _lib(i, name, kind, folders, count, cron):
        return {"id": i, "name": name, "mediaType": kind, "folders": [{"fullPath": f} for f in folders], "count": count,
                "settings": {"autoScanCronExpression": cron, "disableWatcher": False}, "lastScan": 1797800000000}

    def _find(self, i):
        return next((x for x in self.libs if x["id"] == i), None)

    def handle(self, method, path, body=None):
        """(status, answer) for one request, or None when it is not one of these calls."""
        route, _, query = path.partition("?")
        q = {k: v[0] for k, v in urllib.parse.parse_qs(query).items()}
        parts = route.strip("/").split("/")
        with self.lock:
            self.seen.append((method, route, q, body))
            if (method, route) == ("GET", "/status"):
                return 200, {"app": "audiobookshelf", "serverVersion": "3.0.0", "isInit": True}
            if (method, route) == ("GET", "/api/libraries"):
                return 200, {"libraries": [{k: v for k, v in x.items() if k != "count"} for x in self.libs]}
            if (method, route) == ("POST", "/api/libraries") and isinstance(body, dict) and body.get("name"):
                self.n += 1
                x = self._lib(f"lib-new-{self.n}", body["name"], body.get("mediaType", "book"),
                              [f["fullPath"] for f in body.get("folders") or []], 0, None)
                self.libs.append(x)
                return 200, {k: v for k, v in x.items() if k != "count"}
            if parts[:2] == ["api", "libraries"] and len(parts) >= 3:
                x = self._find(parts[2])
                if x is None:
                    return 404, "Library not found"
                if method == "GET" and len(parts) == 4 and parts[3] == "items":
                    return 200, {"results": [], "total": x["count"]}
                if method == "POST" and len(parts) == 4 and parts[3] == "scan":
                    x["lastScan"] = 1797900000000
                    return 200, "OK"
                if method == "PATCH" and len(parts) == 3 and isinstance(body, dict):
                    if body.get("name"):
                        x["name"] = body["name"]
                    if body.get("folders"):
                        x["folders"] = [{"fullPath": f["fullPath"]} for f in body["folders"]]
                    if isinstance(body.get("settings"), dict):
                        x["settings"].update(body["settings"])
                    return 200, {k: v for k, v in x.items() if k != "count"}
                if method == "DELETE" and len(parts) == 3:
                    self.libs.remove(x)
                    return 200, {k: v for k, v in x.items() if k != "count"}
            if (method, route) == ("GET", "/api/filesystem"):
                where = q.get("path", "/").rstrip("/") or "/"
                return 200, {"posix": True, "directories": [{"path": f, "dirname": f.rsplit("/", 1)[1], "level": 0}
                                                            for f in FOLDERS if f.rsplit("/", 1)[0] == where]}
            if (method, route) == ("GET", "/api/backups"):
                return 200, {"backups": list(self.backups), "backupLocation": "/metadata/backups"}
            if (method, route) == ("POST", "/api/backups"):
                self.n += 1
                self.backups.append({"id": f"2026-12-22T16{self.n:02d}", "datePretty": f"Tue, Dec 22 2026 16:{self.n:02d}",
                                     "fileSize": 10_632, "createdAt": 1797957900000 + self.n * 60_000, "serverVersion": "3.0.0"})
                return 200, {"backups": list(self.backups)}
            if (method, route) == ("POST", "/api/authorize"):
                return 200, {"user": {"id": "root", "username": "admin"}, "serverSettings": dict(self.settings)}
            if (method, route) == ("PATCH", "/api/settings") and isinstance(body, dict):
                self.settings.update({k: v for k, v in body.items() if k in ("backupSchedule", "backupsToKeep")})
                return 200, {"serverSettings": dict(self.settings)}
        return None

    def __call__(self, service, req, timeout):
        """services._fetch for the tests: the path after the address and prefix, the body as JSON."""
        url = urllib.parse.urlsplit(req.full_url)
        assert url.path.startswith(self.prefix), url.path
        assert req.get_header("Authorization") == f"Bearer {service['api_key']}"
        assert service["api_key"] not in req.full_url
        got = self.handle(req.get_method(), url.path[len(self.prefix):] + (f"?{url.query}" if url.query else ""),
                          json.loads(req.data) if req.data else None)
        if got is None or got[0] >= 400:
            raise services.ServiceError(f"{service['name']} answered with error {got[0] if got else 404}")
        return got[1]

    def changes(self):
        return [(m, p) for m, p, *_ in self.seen if m != "GET" and p != "/api/authorize"]
