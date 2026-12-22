"""A made-up Bazarr for tests and the example server (DASH-862): the parts of its API the Subtitles section uses, as
Bazarr 1.6.3 answered them on a test container on 22 December 2026.

- GET /api/system/settings gives every section; general holds enabled_providers and the default profiles.
- POST /api/system/settings takes form fields: languages-enabled and settings-general-enabled_providers repeated,
  languages-profiles as JSON (it replaces every profile), settings-<section>-<key> for the rest. A field not sent is
  kept. It answers 204.
- GET /api/system/languages lists every language with enabled; /api/system/languages/profiles the profiles.
Every call needs the key in X-API-KEY.
"""
import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LANGUAGES = [("en", "English"), ("fr", "French"), ("de", "German"), ("es", "Spanish"), ("pt", "Portuguese"),
             ("pb", "Portuguese (Brazil)"), ("zh", "Chinese Simplified"), ("zt", "Chinese Traditional"), ("cy", "Welsh")]


class BazarrStandIn:
    def __init__(self, key="bazarr-made-up-key"):
        self.key = key
        self.lock = threading.Lock()
        self.posts = []
        self.settings = {"general": {"enabled_providers": ["embeddedsubtitles"], "serie_default_enabled": False, "serie_default_profile": "",
                                     "movie_default_enabled": False, "movie_default_profile": ""},
                         "opensubtitlescom": {"username": "", "password": "", "use_hash": True}}
        self.enabled = set()
        # someone's own profile from before, which the Subtitles section must keep
        self.profiles = [{"profileId": 1, "name": "Anime", "items": [{"id": 1, "language": "fr", "hi": "False", "forced": "False",
                                                                       "audio_exclude": "False", "audio_only_include": "False"}],
                          "cutoff": None, "mustContain": [], "mustNotContain": [], "originalFormat": 0, "tag": None}]
        self.enabled.add("fr")

    def handle(self, method, path, form, key):
        if key != self.key:
            return 401, {"message": "Unauthorized"}
        if path == "/api/system/settings":
            if method == "GET":
                return 200, json.loads(json.dumps(self.settings))
            self.posts.append(form)
            for name, values in form.items():
                if name == "languages-enabled":
                    self.enabled = set(values)
                elif name == "languages-profiles":
                    self.profiles = [{**p, "originalFormat": 0, "profileType": "basic"} for p in json.loads(values[0])]
                elif name == "settings-general-enabled_providers":
                    self.settings["general"]["enabled_providers"] = list(values)
                elif name.startswith("settings-"):
                    _, section, field = name.split("-", 2)
                    v = values[0]
                    v = True if v == "true" else False if v == "false" else v
                    self.settings.setdefault(section, {})[field] = v
            return 204, None
        if path == "/api/system/languages":
            return 200, [{"name": n, "code2": c, "code3": c + "x", "enabled": c in self.enabled} for c, n in LANGUAGES]
        if path == "/api/system/languages/profiles":
            return 200, json.loads(json.dumps(self.profiles))
        return 404, {"message": "Not found"}


def serve(state):
    """Runs the stand-in on a free port on this computer; returns (server, base address)."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _do(self, method):
            path = self.path.split("?")[0]
            length = int(self.headers.get("Content-Length") or 0)
            form = urllib.parse.parse_qs(self.rfile.read(length).decode(), keep_blank_values=True) if length else {}
            with state.lock:
                status, answer = state.handle(method, path, form, self.headers.get("X-API-KEY"))
            raw = json.dumps(answer).encode() if answer is not None else b""
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            self._do("GET")

        def do_POST(self):
            self._do("POST")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"
