"""A stand-in for a media server plug-in's container (plug-in API 1.27): answers `/media-server/...` as the contract says, on
127.0.0.1, for tests of Starboard's side. `bad` makes it answer wrongly in ways the cleaning has to cope with."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = "made-up-plugin-key-5521"


class StandIn:
    def __init__(self):
        self.seen = []  # (method, path, key header, body)
        self.mode = "good"
        self.down = False
        stand = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _answer(self, method):
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
                stand.seen.append((method, self.path, self.headers.get("X-Api-Key"), body))
                if stand.down or self.headers.get("X-Api-Key") != KEY:
                    return self._send(503 if stand.down else 401, {"error": "no"})
                path = self.path.split("?", 1)[0]
                if stand.mode == "huge":
                    return self._send(200, {"libraries": [{"id": "x", "name": "x" * 400000}]})
                if stand.mode == "wrong":
                    return self._send(200, ["not", "an", "object"])
                if stand.mode == "rude":  # long text, many rows, a wrong type, and a secret-looking field it must not pass on
                    return self._send(200, {"libraries": [{"id": "1", "name": "N" * 500, "type": "T" * 90, "count": -4, "token": KEY}] * 250,
                                            "up": True, "playing": "many", "users": [{"id": 1, "name": "A" * 300, "admin": "yes"}, "junk"],
                                            "recent": [{"title": 5}], "ok": True, "name": "Z" * 200})
                got = {
                    ("GET", "/media-server/status"): {"up": True, "name": "Cinema", "version": "2.1.0", "update_available": False, "restart_needed": False, "playing": 1, "why": ""},
                    ("GET", "/media-server/libraries"): {"libraries": [{"id": "l1", "name": "Films", "type": "movies", "count": 120}, {"id": "l2", "name": "Shows", "type": "tvshows", "count": None}]},
                    ("GET", "/media-server/playing"): {"playing": [{"user": "Sam", "title": "Dune", "kind": "Movie", "device": "Lounge", "converting": False, "progress": 40}]},
                    ("GET", "/media-server/recent"): {"recent": [{"title": "Pilot", "kind": "Episode", "added": "2026-12-01T10:00:00Z", "link": "https://leak.invalid"}] * 5},
                    ("GET", "/media-server/users"): {"users": [{"id": "u1", "name": "Sam", "admin": True}, {"id": "u2", "name": "Alex", "admin": False}]},
                    ("POST", "/media-server/refresh"): {"asked": True},
                    ("POST", "/media-server/scan"): {"asked": True},
                    ("POST", "/media-server/sign-in-check"): {"ok": True, "why": "", "name": "Cinema", "version": "2.1.0"},
                }.get((method, path))
                if got is None:
                    return self._send(404, {"error": "no such call"})
                if path == "/media-server/recent" and "limit=0" in self.path:
                    got = {"recent": []}
                self._send(200, got)

            def _send(self, code, obj):
                raw = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                self._answer("GET")

            def do_POST(self):
                self._answer("POST")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
