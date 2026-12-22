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
