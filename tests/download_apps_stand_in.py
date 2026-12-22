"""Small stand-in download apps (DASH-861, batch A2) that keep what they are told, shaped as the real ones answered on
test containers (qBittorrent 5.3.0): the tests use them through services._fetch, and the example server answers the
made-up apps' calls with them, so a person can try every change on made-up data. No real app is ever changed."""
import json
import threading
import urllib.parse

from starboard import services

KEY = "standin-key-0123456789abcdef"


class QBittorrentStandIn:
    """qBittorrent's categories and the preferences Starboard changes. Form posts, as qBittorrent takes them."""

    def __init__(self):
        self.lock, self.seen = threading.Lock(), []
        self.cats = {"films": "/data/downloads/films", "series": ""}
        self.prefs = {"save_path": "/data/downloads", "temp_path_enabled": False, "temp_path": "/data/downloads/incomplete",
                      "queueing_enabled": True, "max_active_downloads": 3, "max_active_uploads": 3, "max_active_torrents": 5,
                      "max_ratio_enabled": False, "max_ratio": -1, "max_seeding_time_enabled": False, "max_seeding_time": -1,
                      "max_ratio_act": 0, "web_ui_api_key": KEY}
        self.refuse = set()  # folders the app cannot make: a change to one is kept as it was, as qBittorrent does

    def handle(self, method, route, form):
        with self.lock:
            self.seen.append((method, route, dict(form)))
            if route == "torrents/categories":
                return {k: {"name": k, "savePath": v, "download_path": None} for k, v in self.cats.items()}
            if route == "torrents/createCategory":
                if form.get("category", "") in self.cats or not form.get("category"):
                    return 409, "Unable to create category"
                self.cats[form["category"]] = form.get("savePath", "")
                return ""
            if route == "torrents/editCategory":
                if form.get("category") not in self.cats:
                    return 409, "Category does not exist"
                self.cats[form["category"]] = form.get("savePath", "")
                return ""
            if route == "torrents/removeCategories":
                for name in form.get("categories", "").split("\n"):
                    self.cats.pop(name, None)
                return ""
            if route == "app/preferences":
                return dict(self.prefs)
            if route == "app/setPreferences":
                change = json.loads(form.get("json", "{}"))
                for k, v in change.items():
                    if k in ("save_path", "temp_path") and v in self.refuse:
                        continue
                    self.prefs[k] = v
                return ""
        return None

    def __call__(self, service, req, timeout):
        url = urllib.parse.urlsplit(req.full_url)
        assert req.get_header("Authorization") == f"Bearer {service.get('api_key')}"
        route = url.path.split("/api/v2/", 1)[-1]
        form = {k: v[0] for k, v in urllib.parse.parse_qs(req.data.decode() if req.data else "", keep_blank_values=True).items()}
        got = self.handle(req.get_method(), route, form)
        if got is None:
            raise services.ServiceError(f"The stand-in has no answer for {route}")
        if isinstance(got, tuple):
            raise services.ServiceError(f"{service['name']} answered with error {got[0]}")
        return got

    def changes(self):
        return [r for m, r, _ in self.seen if m == "POST"]


class SabnzbdStandIn:
    """SABnzbd's categories, servers and folders through get_config, set_config and del_config, as a form post with the
    key in the body (never in the address), and test_server."""

    def __init__(self):
        self.lock, self.seen = threading.Lock(), []
        self.cats = [{"name": "*", "dir": ""}, {"name": "movies", "dir": "/data/downloads/usenet/movies"}, {"name": "tv", "dir": ""}]
        self.servers = [{"name": "news.example.com", "displayname": "news.example.com", "host": "news.example.com", "port": 563, "ssl": 1,
                         "username": "someone", "password": "made-up-password", "connections": 8, "enable": 1}]
        self.misc = {"download_dir": "/data/downloads/usenet/incomplete", "complete_dir": "/data/downloads/usenet/completed", "dirscan_dir": ""}
        self.refuse = set()

    def handle(self, q):
        mode, section = q.get("mode"), q.get("section")
        with self.lock:
            self.seen.append((mode, section, {k: v for k, v in q.items() if k not in ("apikey", "password")}))
            if mode == "get_config" and section == "categories":
                return {"config": {"categories": [dict(c) for c in self.cats]}}
            if mode == "get_config" and section == "servers":
                return {"config": {"servers": [dict(s, password="*" * 10 if s["password"] else "") for s in self.servers]}}
            if mode == "get_config" and section == "misc":
                return {"config": {"misc": dict(self.misc)}}
            if mode == "set_config" and section == "categories":
                hit = next((c for c in self.cats if c["name"] == q["name"].lower()), None)
                if hit is None:
                    self.cats.append(hit := {"name": q["name"].lower(), "dir": ""})
                hit["dir"] = q.get("dir", hit["dir"])
                return {"config": {"categories": [hit]}}
            if mode == "set_config" and section == "servers":
                hit = next((s for s in self.servers if s["name"] == q["name"]), None)
                if hit is None:
                    self.servers.append(hit := {"name": q["name"], "password": ""})
                for k in ("displayname", "host", "username"):
                    if k in q:
                        hit[k] = q[k]
                for k in ("port", "ssl", "connections", "enable"):
                    if k in q:
                        hit[k] = int(q[k])
                if "password" in q and q["password"].strip("*"):
                    hit["password"] = q["password"]
                return {"config": {"servers": [hit]}}
            if mode == "set_config" and section == "misc":
                if q["value"] not in self.refuse:
                    self.misc[q["keyword"]] = q["value"]
                return {"config": {"misc": {q["keyword"]: self.misc[q["keyword"]]}}}
            if mode == "del_config":
                listed = self.cats if section == "categories" else self.servers
                listed[:] = [x for x in listed if x["name"] != q["keyword"]]
                return {"status": True}
            if mode == "config" and q.get("name") == "test_server":
                password = q.get("password", "")
                if password and not password.strip("*"):
                    password = next((s["password"] for s in self.servers if s["name"] == q.get("server")), "")
                ok = q.get("host") == "news.example.com" and password == "made-up-password"
                return {"value": {"result": ok, "message": "Connection successful" if ok else "Authentication failed, check username/password."}}
        return None

    def __call__(self, service, req, timeout):
        url = urllib.parse.urlsplit(req.full_url)
        assert not url.query, "the key and passwords go in the body"
        q = {k: v[0] for k, v in urllib.parse.parse_qs(req.data.decode() if req.data else "", keep_blank_values=True).items()}
        assert q.get("apikey") == service.get("api_key")
        got = self.handle(q)
        if got is None:
            raise services.ServiceError(f"The stand-in has no answer for {q.get('mode')}")
        return got

    def changes(self):
        return [(m, s) for m, s, _ in self.seen if m in ("set_config", "del_config")]


class NzbgetStandIn:
    """NZBGet's whole configuration through loadconfig, saveconfig and reload, and testserver."""

    def __init__(self):
        self.lock, self.seen = threading.Lock(), []
        self.config = [("MainDir", "/config"), ("DestDir", "/data/downloads/usenet/completed"), ("InterDir", "/data/downloads/usenet/intermediate"),
                       ("NzbDir", "/config/nzb"), ("Server1.Active", "yes"), ("Server1.Name", ""), ("Server1.Host", "news.example.com"),
                       ("Server1.Port", "563"), ("Server1.Encryption", "yes"), ("Server1.Username", "someone"),
                       ("Server1.Password", "made-up-password"), ("Server1.Connections", "8"), ("Category1.Name", "Movies"),
                       ("Category1.DestDir", ""), ("Category2.Name", "Series"), ("Category2.DestDir", "/data/downloads/usenet/series")]

    def handle(self, method, params):
        with self.lock:
            self.seen.append(method)
            if method in ("loadconfig", "config"):
                return [{"Name": k, "Value": v} for k, v in self.config]
            if method == "saveconfig":
                self.config = [(o["Name"], o["Value"]) for o in params[0]]
                return True
            if method == "reload":
                return True
            if method == "version":
                return "26.3"
            if method == "testserver":
                host, password = params[0], params[3]
                return "" if host == "news.example.com" and password == "made-up-password" else f"Connection to {host} failed: Error 111 - Connection refused"
        return None

    def __call__(self, service, req, timeout):
        body = json.loads(req.data)
        got = self.handle(body["method"], body.get("params") or [])
        if got is None:
            raise services.ServiceError(f"The stand-in has no answer for {body['method']}")
        return {"result": got}

    def changes(self):
        return [m for m in self.seen if m == "saveconfig"]
