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


# SABnzbd and NZBGet: categories, news servers (with Test) and folders ---------------------------------------------------
#
# SABnzbd (checked on SABnzbd 5.2.0): get_config, set_config and del_config for the sections categories, servers and
# misc, sent as a form with the key in the body (services.sab, post=True). A server's password reads back as stars and
# stars sent back keep it. mode=config&name=test_server tries a server ({value: {result, message}}); with server=<name>
# and the password as stars it uses the saved one. A folder SABnzbd cannot make is kept as it was, without an error.
# NZBGet (checked on NZBGet 26.3): loadconfig gives every saved option as [{Name, Value}] (config gives the running ones,
# which lag while it reloads); saveconfig takes the whole list and reload applies it. Categories are CategoryN.*, news servers ServerN.*, numbered from 1 with no gaps. testserver
# (host, port, user, password, encryption, cipher, timeout, certificate check) gives "" when it worked, or the reason.

HOST = re.compile(r"^(?=.{1,253}$)[A-Za-z0-9]([A-Za-z0-9-]{0,62})(\.[A-Za-z0-9]([A-Za-z0-9-]{0,62}))*$")
MASK = "**********"


def server_id(key):
    return "s" + str(key).encode().hex()[:120]


def news_server_schema(app_id, title, about):
    return {"schema": 1, "id": f"{app_id}.news_servers", "title": title[:120], "about": about,
            "groups": [{"id": "server", "title": "The news server", "save": "group", "test": "connection", "fields": [
                {"key": "host", "kind": "text", "label": "Server address", "required": True, "max_length": 253,
                 "pattern": HOST.pattern, "hint": "As your Usenet provider gives it, such as news.example.com."},
                {"key": "port", "kind": "number", "label": "Port", "required": True, "min": 1, "max": 65535,
                 "hint": "Usually 563 with encryption, or 119 without."},
                {"key": "ssl", "kind": "switch", "label": "Encrypted connection (SSL)", "hint": "Recommended. Your provider says if it has it."},
                {"key": "username", "kind": "text", "label": "User name", "max_length": 200},
                {"key": "password", "kind": "secret", "label": "Password", "max_length": 200,
                 "hint": "Kept by the app. Starboard never shows it again."},
                {"key": "connections", "kind": "number", "label": "Connections", "required": True, "min": 1, "max": 100,
                 "hint": "Your provider says how many your account allows. 8 suits most."},
                {"key": "on", "kind": "switch", "label": "Use this server"}]}]}


def _server_how(how):
    if not isinstance(how, dict):
        raise ValueError("Fill in the server's address, port and connections first")
    host = str(how.get("host") or "").strip().lower()
    if not HOST.match(host):
        raise ValueError("Enter the server's address, such as news.example.com")
    try:
        port, conns = int(how.get("port") or 0), int(how.get("connections") or 0)
    except (TypeError, ValueError):
        raise ValueError("The port and connections are whole numbers") from None
    if not (1 <= port <= 65535 and 1 <= conns <= 100):
        raise ValueError("The port is from 1 to 65535 and connections from 1 to 100")
    user = str(how.get("username") or "").strip()
    pw = how.get("password")
    if any(c in user for c in "\r\n") or (isinstance(pw, str) and any(c in pw for c in "\r\n")):
        raise ValueError("The user name or password has a line break")
    return {"host": host, "port": port, "ssl": bool(how.get("ssl")), "username": user, "connections": conns,
            "on": how.get("on") is not False, "password": pw if isinstance(pw, str) else None}  # None: keep the saved one


class UsenetAdapter(DownloadAdapter):
    """News servers for SABnzbd and NZBGet: one form, with Test before or after it is saved."""

    def news_servers_add_form(self, services_list, ids):
        return {"values": {"port": 563, "ssl": True, "connections": 8, "on": True},
                "schema": news_server_schema(self.id, "Add a news server", f"{self.name} downloads from your Usenet provider's server. Test tries it first.")}

    def news_servers_edit_form(self, services_list, ids):
        row = self._server(services_list, ids)
        values = {k: row[k] for k in ("host", "port", "ssl", "connections", "on")}
        values.update(username=row.get("_user", ""), password={"set": bool(row.get("_has_password"))})
        return {"values": values, "schema": news_server_schema(self.id, f"Change {row['name']}", f"{self.name} uses the new details at once.")}

    def news_servers_add_test(self, services_list, ids, how):
        return self._test(services_list, _server_how(how), None)

    def news_servers_edit_test(self, services_list, ids, how):
        return self._test(services_list, _server_how(how), self._server(services_list, ids))

    def news_servers_test(self, services_list, ids, how=""):
        rows = {r["id"]: r for r in self.news_servers(services_list, private=True)}
        done, skipped, words = [], [], []
        for i in ids:
            if i not in rows:
                skipped.append({"id": i, "name": "", "why": "That server is not there any more"})
                continue
            r = rows[i]
            got = self._test(services_list, {**r, "username": r.get("_user", ""), "password": None}, r)
            done.append({"id": i, "name": r["name"]})
            words.append(f"{r['name']} {'works' if got['ok'] else 'did not work'}" + ("" if got["ok"] else f" ({got['message']})"))
        return {**_result(done, skipped), **({"said": "; ".join(words)} if words else {})}

    def _server(self, services_list, ids, gone=LookupError):
        if len(ids) != 1:
            raise ValueError("Choose one server")
        row = next((r for r in self.news_servers(services_list, private=True) if r["id"] == ids[0]), None)
        if row is None and gone:
            raise gone("That server is not there any more")
        return row


class Sabnzbd(UsenetAdapter):
    id = "sabnzbd"
    name = "SABnzbd"
    service_type = "sabnzbd"
    page = "/"

    def _call(self, services_list, mode, **params):
        return services.sab(self._service(services_list), mode, post=True, **params)

    def categories(self, services_list):
        got = (self._call(services_list, "get_config", section="categories").get("config") or {}).get("categories") or []
        rows = [{"id": category_id(c["name"]), "name": c["name"], "folder": str(c.get("dir") or "")}
                for c in got if isinstance(c, dict) and isinstance(c.get("name"), str) and c["name"] != "*"]
        return sorted(rows, key=lambda r: r["name"].lower())

    def categories_add(self, services_list, ids, how=""):
        name = self._new_name(services_list, how).lower()  # SABnzbd keeps every category name in small letters
        self._call(services_list, "set_config", section="categories", name=name, dir=_sab_folder(how.get("folder")))
        return _result([{"id": category_id(name), "name": name}], [])

    def categories_edit(self, services_list, ids, how=""):
        row = self._row(services_list, ids, gone=None)
        if row is None:
            return _result([], [{"id": ids[0], "name": "", "why": "That category is not there any more"}])
        self._call(services_list, "set_config", section="categories", name=row["name"],
                   dir=_sab_folder((how or {}).get("folder") if isinstance(how, dict) else ""))
        return _result([{"id": row["id"], "name": row["name"]}], [])

    def categories_remove(self, services_list, ids, how=""):
        rows = {r["id"]: r for r in self.categories(services_list)}
        done = [{"id": i, "name": rows[i]["name"]} for i in ids if i in rows]
        for d in done:
            self._call(services_list, "del_config", section="categories", keyword=d["name"])
        return _result(done, [{"id": i, "name": "", "why": "That category is not there any more"} for i in ids if i not in rows])

    def news_servers(self, services_list, private=False):
        got = (self._call(services_list, "get_config", section="servers").get("config") or {}).get("servers") or []
        rows = []
        for s in got:
            if not (isinstance(s, dict) and s.get("name")):
                continue
            row = {"id": server_id(s["name"]), "name": str(s.get("displayname") or s.get("host") or s["name"]), "host": str(s.get("host") or ""),
                   "port": int(s.get("port") or 0), "ssl": bool(int(s.get("ssl") or 0)), "connections": int(s.get("connections") or 0),
                   "on": bool(int(s.get("enable") or 0))}
            if private:
                row.update(_key=s["name"], _user=str(s.get("username") or ""), _has_password=bool(s.get("password")))
            rows.append(row)
        return rows

    def _server_fields(self, s):
        out = {"host": s["host"], "port": s["port"], "ssl": "1" if s["ssl"] else "0", "username": s["username"],
               "connections": s["connections"], "enable": "1" if s["on"] else "0", "displayname": s["host"]}
        out["password"] = s["password"] if s["password"] is not None else MASK
        return out

    def news_servers_add(self, services_list, ids, how=""):
        s = _server_how(how)
        taken = {r["_key"] for r in self.news_servers(services_list, private=True)}
        key = s["host"] if s["host"] not in taken else next(f"{s['host']}-{n}" for n in range(2, 100) if f"{s['host']}-{n}" not in taken)
        self._call(services_list, "set_config", section="servers", name=key, **{**self._server_fields(s), "password": s["password"] or ""})
        return _result([{"id": server_id(key), "name": s["host"]}], [])

    def news_servers_edit(self, services_list, ids, how=""):
        row = self._server(services_list, ids, gone=None)
        if row is None:
            return _result([], [{"id": ids[0], "name": "", "why": "That server is not there any more"}])
        s = _server_how(how)
        self._call(services_list, "set_config", section="servers", name=row["_key"], **self._server_fields(s))
        return _result([{"id": row["id"], "name": s["host"]}], [])

    def news_servers_remove(self, services_list, ids, how=""):
        rows = {r["id"]: r for r in self.news_servers(services_list, private=True)}
        done = [{"id": i, "name": rows[i]["name"]} for i in ids if i in rows]
        for i in ids:
            if i in rows:
                self._call(services_list, "del_config", section="servers", keyword=rows[i]["_key"])
        return _result(done, [{"id": i, "name": "", "why": "That server is not there any more"} for i in ids if i not in rows])

    def _test(self, services_list, s, saved):
        params = {"host": s["host"], "port": s["port"], "ssl": "1" if s["ssl"] else "0", "username": s["username"],
                  "connections": 1, "password": s["password"] if s["password"] is not None else MASK}
        if saved is not None:
            params["server"] = saved["_key"]
        got = self._call(services_list, "config", name="test_server", timeout=40, **params)
        v = got.get("value") if isinstance(got, dict) else None
        if not isinstance(v, dict):
            raise ServiceError("SABnzbd did not say how the test went")
        return {"ok": bool(v.get("result")), "message": str(v.get("message") or ("It works" if v.get("result") else "It did not work"))[:300]}


def _sab_folder(value):
    """SABnzbd takes a folder inside its own, or one from /: the same checks either way."""
    text = str(value or "").strip()
    return folder(text) if text.startswith("/") or not text else folder("/" + text)[1:]


def nzbget_reload(s, wait=20):
    """NZBGet applies saved settings by reloading, and does not answer for a few seconds while it does; this waits for
    it (up to 20 seconds, one call each half second), so the read back that follows asks a running NZBGet."""
    import time
    services.nzbget(s, "reload")
    began = time.monotonic()
    while time.monotonic() - began < wait:
        time.sleep(0.5)
        try:
            services.nzbget(s, "version", timeout=2)
            return
        except ServiceError:
            continue
    raise ServiceError("NZBGet saved the change but has not answered since it reloaded. Open this page again in a moment")


class Nzbget(UsenetAdapter):
    id = "nzbget"
    name = "NZBGet"
    service_type = "nzbget"
    page = "/"

    def _config(self, services_list):
        got = services.nzbget(self._service(services_list), "loadconfig") or []
        return [(str(o.get("Name")), str(o.get("Value") if o.get("Value") is not None else "")) for o in got if isinstance(o, dict) and o.get("Name")]

    @staticmethod
    def _numbered(config, prefix):
        """{n: {field: value}} for prefix "Category" or "Server", in order."""
        out = {}
        for k, v in config:
            m = re.match(rf"^{prefix}(\d+)\.(\w+)$", k)
            if m:
                out.setdefault(int(m.group(1)), {})[m.group(2)] = v
        return dict(sorted(out.items()))

    def _save(self, services_list, config, prefix, items):
        """Writes the whole configuration with `prefix` items numbered again from 1, then reloads."""
        kept = [(k, v) for k, v in config if not re.match(rf"^{prefix}\d+\.", k)]
        for n, item in enumerate(items, 1):
            kept += [(f"{prefix}{n}.{f}", str(v)) for f, v in item.items()]
        s = self._service(services_list)
        if not services.nzbget(s, "saveconfig", [[{"Name": k, "Value": v} for k, v in kept]]):
            raise ServiceError("NZBGet did not save its settings")
        nzbget_reload(s)

    def categories(self, services_list):
        cats = self._numbered(self._config(services_list), "Category")
        rows = [{"id": category_id(c["Name"]), "name": c["Name"], "folder": c.get("DestDir", "")} for c in cats.values() if c.get("Name")]
        return sorted(rows, key=lambda r: r["name"].lower())

    def categories_add(self, services_list, ids, how=""):
        name = self._new_name(services_list, how)
        config = self._config(services_list)
        items = list(self._numbered(config, "Category").values()) + [{"Name": name, "DestDir": folder(how.get("folder")), "Unpack": "yes"}]
        self._save(services_list, config, "Category", items)
        return _result([{"id": category_id(name), "name": name}], [])

    def categories_edit(self, services_list, ids, how=""):
        config = self._config(services_list)
        items = list(self._numbered(config, "Category").values())
        hit = next((c for c in items if c.get("Name") and category_id(c["Name"]) == (ids or [""])[0]), None)
        if len(ids) != 1:
            raise ValueError("Choose one category to change")
        if hit is None:
            return _result([], [{"id": ids[0], "name": "", "why": "That category is not there any more"}])
        hit["DestDir"] = folder((how or {}).get("folder") if isinstance(how, dict) else "")
        self._save(services_list, config, "Category", items)
        return _result([{"id": ids[0], "name": hit["Name"]}], [])

    def categories_remove(self, services_list, ids, how=""):
        config = self._config(services_list)
        items = list(self._numbered(config, "Category").values())
        by = {category_id(c["Name"]): c for c in items if c.get("Name")}
        done = [{"id": i, "name": by[i]["Name"]} for i in ids if i in by]
        if done:
            self._save(services_list, config, "Category", [c for c in items if category_id(c.get("Name", "")) not in ids])
        return _result(done, [{"id": i, "name": "", "why": "That category is not there any more"} for i in ids if i not in by])

    def _servers(self, config):
        """[(id, item)] with an id from the address and its place among servers with that address."""
        out, seen = [], {}
        for item in self._numbered(config, "Server").values():
            host = item.get("Host", "")
            seen[host] = seen.get(host, 0) + 1
            out.append((server_id(host if seen[host] == 1 else f"{host}#{seen[host]}"), item))
        return out

    def news_servers(self, services_list, private=False):
        rows = []
        for sid, s in self._servers(self._config(services_list)):
            if not s.get("Host"):
                continue
            row = {"id": sid, "name": s.get("Name") or s["Host"], "host": s["Host"], "port": int(s.get("Port") or 0),
                   "ssl": s.get("Encryption") == "yes", "connections": int(s.get("Connections") or 0), "on": s.get("Active", "yes") == "yes"}
            if private:
                row.update(_user=s.get("Username", ""), _has_password=bool(s.get("Password")), _password=s.get("Password", ""))
            rows.append(row)
        return rows

    @staticmethod
    def _item(s, old=None):
        item = dict(old or {"Level": "0", "Optional": "no", "Group": "0", "JoinGroup": "no", "Cipher": "", "Retention": "0",
                            "CertVerification": "strict", "IpVersion": "auto", "Notes": "", "Name": ""})
        item.update(Active="yes" if s["on"] else "no", Host=s["host"], Port=str(s["port"]), Encryption="yes" if s["ssl"] else "no",
                    Username=s["username"], Connections=str(s["connections"]))
        if s["password"] is not None:
            item["Password"] = s["password"]
        item.setdefault("Password", "")
        return item

    def news_servers_add(self, services_list, ids, how=""):
        s = _server_how(how)
        config = self._config(services_list)
        items = [i for _, i in self._servers(config)] + [self._item(s)]
        self._save(services_list, config, "Server", items)
        return _result([{"id": self._servers(self._config(services_list))[-1][0], "name": s["host"]}], [])

    def news_servers_edit(self, services_list, ids, how=""):
        if len(ids) != 1:
            raise ValueError("Choose one server")
        s = _server_how(how)
        config = self._config(services_list)
        pairs = self._servers(config)
        at = next((n for n, (sid, _) in enumerate(pairs) if sid == ids[0]), None)
        if at is None:
            return _result([], [{"id": ids[0], "name": "", "why": "That server is not there any more"}])
        items = [i for _, i in pairs]
        items[at] = self._item(s, items[at])
        self._save(services_list, config, "Server", items)
        now = self._servers(self._config(services_list))[at][0]
        return _result([{"id": ids[0], "name": s["host"], **({"now": now} if now != ids[0] else {})}], [])

    def news_servers_remove(self, services_list, ids, how=""):
        config = self._config(services_list)
        pairs = self._servers(config)
        by = dict(pairs)
        done = [{"id": i, "name": by[i].get("Name") or by[i].get("Host", "")} for i in ids if i in by]
        if done:
            self._save(services_list, config, "Server", [item for sid, item in pairs if sid not in ids])
        return _result(done, [{"id": i, "name": "", "why": "That server is not there any more"} for i in ids if i not in by])

    def _test(self, services_list, s, saved):
        password = s["password"] if s["password"] is not None else (saved or {}).get("_password", "")
        args = [s["host"], s["port"], s["username"], password, s["ssl"], "", 10, 2]
        svc = self._service(services_list)
        try:
            got = services.nzbget(svc, "testserver", args, timeout=40)
        except ServiceError as e:
            if "Invalid parameters" not in str(e):
                raise
            got = services.nzbget(svc, "testserver", args[:7], timeout=40)  # NZBGet 21 to 23: no certificate check
        if got is None:
            raise ServiceError("NZBGet did not say how the test went")
        message = str(got).replace(password, "***") if password else str(got)
        return {"ok": got == "", "message": "It works" if got == "" else message[:300]}


# SABnzbd's and NZBGet's folders, on their own settings pages -----------------------------------------------------------

class _FolderSettings:
    """settings_pages adapter for /api/settings/<app>/folders: each folder written, read back, and said when the app
    kept the old one (it could not make the new one)."""
    PAGES = ("folders",)
    session = staticmethod(settings_pages.plain_session)
    APP = None  # the adapter class
    KEYS = {}  # page key: the app's own name

    @classmethod
    def _service(cls, app):
        s = cls.APP().find_service(app.config.data.get("services") or [])
        if s is None:
            raise LookupError(f"{cls.APP.name} is not set up in Starboard yet. Add it with its API key in Settings, Apps")
        return s

    @classmethod
    def schema(cls, page, current):
        return settings_pages.load(cls.APP.id, page)

    @classmethod
    def read(cls, app, page):
        try:
            got = cls._get(cls._service(app))
        except ServiceError as e:
            raise settings_pages.AppProblem(str(e)) from None
        return {k: got.get(name, "") for k, name in cls.KEYS.items()}, {}

    @classmethod
    def write(cls, app, page, values, current):
        s = cls._service(app)
        labels = {f["key"]: f["label"] for g in settings_pages.load(cls.APP.id, page)["groups"] for f in g["fields"]}
        try:
            cls._set(s, {cls.KEYS[k]: folder(v, labels.get(k, k)) for k, v in values.items()})
        except ServiceError as e:
            raise settings_pages.AppProblem(str(e)) from None
        now, _ = cls.read(app, page)
        done = []
        for k, v in values.items():
            want = folder(v)
            if now.get(k) != want:
                done.append(f"{cls.APP.name} kept {labels.get(k, k).lower()} as {now.get(k) or 'none'}. It could not use {want or 'none'}")
            elif current.get(k) != want:
                done.append(f"{cls.APP.name}, {labels.get(k, k).lower()}: {current.get(k) or 'none'} before, {want or 'none'} now")
        return done


def sab_gb(value):
    """SABnzbd's size text ("", "10G", "500M", "1.5T" or bytes) as whole GB, rounded up so a small limit stays on."""
    text = str(value or "").strip().upper().rstrip("B")
    m = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*([KMGTP]?)", text)
    if not m:
        return 0
    size = float(m.group(1)) * 1024 ** "_KMGTP".index(m.group(2) or "_") if m.group(2) else float(m.group(1))
    return int(-(-size // 1024 ** 3)) if size > 0 else 0


class SabnzbdFolders(_FolderSettings):
    """The folders, and (DASH-889, research M63) one number: SABnzbd's download_free, the free space in the downloads in
    progress folder below which it pauses. Sent as whole GB ("10G"), or "" for never."""
    APP = Sabnzbd
    KEYS = {"incomplete": "download_dir", "complete": "complete_dir", "watched": "dirscan_dir"}
    PAUSE = ("pause_below", "download_free")

    @classmethod
    def read(cls, app, page):
        try:
            got = cls._get(cls._service(app))
        except ServiceError as e:
            raise settings_pages.AppProblem(str(e)) from None
        values = {k: got.get(name, "") for k, name in cls.KEYS.items()}
        values[cls.PAUSE[0]] = sab_gb(got.get(cls.PAUSE[1]))
        return values, {}

    @classmethod
    def write(cls, app, page, values, current):
        values = dict(values)
        done = []
        if cls.PAUSE[0] in values:
            n = values.pop(cls.PAUSE[0])
            if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= 10000:
                raise ValueError("Pause when free space is under: give a whole number of GB from 0 to 10000")
            try:
                services.sab(cls._service(app), "set_config", post=True, section="misc", keyword=cls.PAUSE[1], value=f"{n}G" if n else "")
            except ServiceError as e:
                raise settings_pages.AppProblem(str(e)) from None
            now, _ = cls.read(app, page)
            said = lambda v: f"{v} GB" if v else "never"  # noqa: E731
            if now.get(cls.PAUSE[0]) != n:
                done.append(f"SABnzbd kept pause when free space is under as {said(now.get(cls.PAUSE[0]))}. It could not use {said(n)}")
            elif current.get(cls.PAUSE[0]) != n:
                done.append(f"SABnzbd, pause when free space is under: {said(current.get(cls.PAUSE[0]))} before, {said(n)} now")
        return (super().write(app, page, values, current) if values else []) + done

    @staticmethod
    def _get(s):
        return (services.sab(s, "get_config", post=True, section="misc").get("config") or {}).get("misc") or {}

    @staticmethod
    def _set(s, change):
        for k, v in change.items():
            services.sab(s, "set_config", post=True, section="misc", keyword=k, value=v)


class NzbgetFolders(_FolderSettings):
    APP = Nzbget
    KEYS = {"complete": "DestDir", "incomplete": "InterDir", "watched": "NzbDir"}

    @staticmethod
    def _get(s):
        return {str(o.get("Name")): str(o.get("Value") or "") for o in services.nzbget(s, "loadconfig") or [] if isinstance(o, dict)}

    @staticmethod
    def _set(s, change):
        config = [{"Name": str(o.get("Name")), "Value": change.get(o.get("Name"), o.get("Value"))} for o in services.nzbget(s, "loadconfig") or [] if isinstance(o, dict)]
        if not services.nzbget(s, "saveconfig", [config]):
            raise ServiceError("NZBGet did not save its settings")
        nzbget_reload(s)
