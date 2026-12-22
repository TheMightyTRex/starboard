"""The download apps on the shared pages (DASH-861, batch A2): categories and their folders, and each app's own
settings page drawn from the shared settings model (settings_pages.py).

qBittorrent (5.2 or later, its API key as a bearer token, services.qbit), checked on a qBittorrent 5.3.0 test container:
- categories: GET torrents/categories {name: {name, savePath}}; POST torrents/createCategory and torrents/editCategory
  (category, savePath), torrents/removeCategories (categories, one name a line). A category cannot be renamed, only
  given a new folder; an empty folder means qBittorrent's default folder and the category's name.
- settings: app/preferences and app/setPreferences (json=...): save_path, temp_path_enabled and temp_path; queueing
  (queueing_enabled, max_active_downloads, max_active_uploads, max_active_torrents, -1 for no limit); seeding limits
  (max_ratio_enabled, max_ratio, max_seeding_time_enabled, max_seeding_time in minutes, max_ratio_act: 0 stop,
  1 remove, 3 remove with its files, 2 super seeding).

Nothing is asked of an app until a person opens its part or page, and every change is read back.
"""
import json
import posixpath
import re

from .. import services, settings_pages, settings_schema
from ..services import ServiceError
from . import AppAdapter

CATEGORY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.()&'-]{0,58}(/[A-Za-z0-9][A-Za-z0-9 _.()&'-]{0,58}){0,3}$")


def _result(done, skipped):
    return {"changed": len(done), "skipped": skipped, "done": done}


def category_id(name):
    """A category's id on the shared pages: its name in hex, as names may hold spaces and slashes."""
    return "c" + name.encode().hex()[:120]


def folder(value, label="The folder"):
    """A folder inside the app's container: starts with /, no .. and no line break; "" stays "" (the app's own)."""
    text = str(value or "").strip()
    if not text:
        return ""
    if not text.startswith("/") or ".." in text.split("/") or re.search(r"[\x00-\x1f]", text) or len(text) > 1000:
        raise ValueError(f"{label} must start with / and name a folder inside the app, such as /data/downloads")
    return posixpath.normpath(text)


class DownloadAdapter(AppAdapter):
    """What the download apps share: categories are rows {id, name, folder} with a form to add and change."""

    def _service(self, services_list):
        s = self.find_service(services_list)
        if s is None:
            raise ServiceError(f"{self.name} is not set up in Starboard yet")
        return s

    def _row(self, services_list, ids, gone=LookupError):
        """The one category chosen; when it is gone, raises `gone` (404 for a form) or gives None (a change skips it)."""
        if len(ids) != 1:
            raise ValueError("Choose one category to change")
        row = next((r for r in self.categories(services_list) if r["id"] == ids[0]), None)
        if row is None and gone:
            raise gone("That category is not there any more")
        return row

    def categories_add_form(self, services_list, ids):
        return {"values": {}, "schema": {"schema": 1, "id": f"{self.id}.categories.add", "title": "Add a category",
                "about": f"{self.name} puts what Reelix sends with this category in its folder.",
                "groups": [{"id": "category", "title": "The new category", "save": "group", "fields": [
                    {"key": "name", "kind": "text", "label": "Name", "required": True, "max_length": 60,
                     "pattern": CATEGORY.pattern, "hint": "Such as films or series. Letters, numbers, spaces and dashes."},
                    {"key": "folder", "kind": "folder", "label": "Folder",
                     "hint": f"The path inside {self.name}'s container. Leave it empty for {self.name}'s own folder and the category's name."}]}]}}

    def categories_edit_form(self, services_list, ids):
        row = self._row(services_list, ids)
        return {"values": {"folder": row["folder"]}, "schema": {"schema": 1, "id": f"{self.id}.categories.edit",
                "title": f"Change {row['name']}"[:120], "about": f"{self.name} keeps the name. New downloads in it go to the new folder.",
                "groups": [{"id": "category", "title": "Folder", "fields": [
                    {"key": "folder", "kind": "folder", "label": "Folder",
                     "hint": f"The path inside {self.name}'s container. Leave it empty for {self.name}'s own folder and the category's name."}]}]}}

    def _new_name(self, services_list, how):
        if not isinstance(how, dict):
            raise ValueError("Fill in the name first")
        name = str(how.get("name") or "").strip()
        if not CATEGORY.match(name):
            raise ValueError("A category name is letters, numbers, spaces and dashes, up to 60 characters")
        if any(r["name"].lower() == name.lower() for r in self.categories(services_list)):
            raise ValueError(f"{self.name} has a category named {name} already")
        return name


class QBittorrent(DownloadAdapter):
    id = "qbittorrent"
    name = "qBittorrent"
    service_type = "qbittorrent"
    page = "/"

    def categories(self, services_list):
        got = services.qbit(self._service(services_list), "torrents/categories") or {}
        if not isinstance(got, dict):
            raise ServiceError("qBittorrent did not send its categories")
        rows = [{"id": category_id(k), "name": k, "folder": str((v or {}).get("savePath") or "")} for k, v in got.items() if isinstance(k, str)]
        return sorted(rows, key=lambda r: r["name"].lower())

    def categories_add(self, services_list, ids, how=""):
        name = self._new_name(services_list, how)
        services.qbit(self._service(services_list), "torrents/createCategory", {"category": name, "savePath": folder(how.get("folder"))})
        return _result([{"id": category_id(name), "name": name}], [])

    def categories_edit(self, services_list, ids, how=""):
        row = self._row(services_list, ids, gone=None)
        if row is None:
            return _result([], [{"id": ids[0], "name": "", "why": "That category is not there any more"}])
        services.qbit(self._service(services_list), "torrents/editCategory",
                      {"category": row["name"], "savePath": folder((how or {}).get("folder") if isinstance(how, dict) else "")})
        return _result([{"id": row["id"], "name": row["name"]}], [])

    def categories_remove(self, services_list, ids, how=""):
        rows = {r["id"]: r for r in self.categories(services_list)}
        done = [{"id": i, "name": rows[i]["name"]} for i in ids if i in rows]
        skipped = [{"id": i, "name": "", "why": "That category is not there any more"} for i in ids if i not in rows]
        if done:
            services.qbit(self._service(services_list), "torrents/removeCategories", {"categories": "\n".join(d["name"] for d in done)})
        return _result(done, skipped)


# qBittorrent's own settings page: folders, queueing and seeding limits ------------------------------------------------

RATIO_ACTIONS = {"stop": 0, "remove": 1, "remove_files": 3, "super": 2}


def _limit(n):
    """qBittorrent's -1 for no limit is 0 on the page."""
    try:
        return max(0, int(n))
    except (TypeError, ValueError):
        return 0


class QBittorrentSettings:
    """settings_pages adapter for /api/settings/qbittorrent/downloads (schema settings_schemas/qbittorrent.downloads.json)."""
    PAGES = ("downloads",)
    session = staticmethod(settings_pages.plain_session)

    @staticmethod
    def _service(app):
        s = QBittorrent().find_service(app.config.data.get("services") or [])
        if s is None:
            raise LookupError("qBittorrent is not set up in Starboard yet. Add it with its API key in Settings, Apps")
        return s

    @staticmethod
    def schema(page, current):
        return settings_pages.load("qbittorrent", page)

    @staticmethod
    def read(app, page):
        try:
            p = services.qbit(QBittorrentSettings._service(app), "app/preferences") or {}
        except ServiceError as e:
            raise settings_pages.AppProblem(str(e)) from None
        if not isinstance(p, dict):
            raise settings_pages.AppProblem("qBittorrent did not send its settings")
        act = {v: k for k, v in RATIO_ACTIONS.items()}.get(p.get("max_ratio_act"), "stop")
        ratio = p.get("max_ratio")
        return {"save_path": p.get("save_path") or "/downloads", "temp_on": bool(p.get("temp_path_enabled")),
                "temp_path": p.get("temp_path") or "", "queueing": bool(p.get("queueing_enabled")),
                "max_downloads": _limit(p.get("max_active_downloads")), "max_uploads": _limit(p.get("max_active_uploads")),
                "max_torrents": _limit(p.get("max_active_torrents")), "ratio_on": bool(p.get("max_ratio_enabled")),
                "ratio": round(float(ratio), 2) if isinstance(ratio, (int, float)) and ratio >= 0 else 2.0,
                "time_on": bool(p.get("max_seeding_time_enabled")),
                "minutes": _limit(p.get("max_seeding_time")) or 1440, "when_reached": act}, {}

    @staticmethod
    def write(app, page, values, current):
        v = {**current, **values}
        if v.get("temp_on") and not v.get("temp_path"):
            raise settings_schema.Invalid([{"key": "temp_path", "message": "Choose the folder for downloads still in progress"}])
        prefs = {"save_path": folder(v["save_path"], "The downloads folder"), "temp_path_enabled": bool(v["temp_on"]),
                 "queueing_enabled": bool(v["queueing"]),
                 "max_active_downloads": int(v["max_downloads"]) or -1, "max_active_uploads": int(v["max_uploads"]) or -1,
                 "max_active_torrents": int(v["max_torrents"]) or -1, "max_ratio_enabled": bool(v["ratio_on"]),
                 "max_ratio": round(float(v["ratio"]), 2), "max_seeding_time_enabled": bool(v["time_on"]),
                 "max_seeding_time": int(v["minutes"]), "max_ratio_act": RATIO_ACTIONS[v["when_reached"]]}
        if v.get("temp_path"):
            prefs["temp_path"] = folder(v["temp_path"], "The folder for downloads in progress")
        old = {k: current.get(k) for k in values}
        try:
            services.qbit(QBittorrentSettings._service(app), "app/setPreferences", {"json": json.dumps(prefs)})
        except ServiceError as e:
            raise settings_pages.AppProblem(str(e)) from None
        services.forget("qbittorrent")
        now, _ = QBittorrentSettings.read(app, page)
        labels = {f["key"]: f["label"] for g in settings_pages.load("qbittorrent", page)["groups"] for f in g["fields"]}
        done = []
        for k in values:
            if now.get(k) != values[k]:
                done.append(f"qBittorrent kept {labels.get(k, k).lower()} as {_said(now.get(k))}. It did not take {_said(values[k])}")
            elif old.get(k) != now.get(k):
                done.append(f"qBittorrent, {labels.get(k, k).lower()}: {_said(old.get(k))} before, {_said(now.get(k))} now")
        return done


def _said(v):
    if isinstance(v, bool):
        return "on" if v else "off"
    if v in (0, None):
        return "no limit"
    if v == "":
        return "none"
    return {"stop": "stop it", "remove": "remove it, keep the files", "remove_files": "remove it and its files", "super": "super seeding"}.get(v, str(v))
