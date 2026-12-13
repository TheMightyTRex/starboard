"""A media server that runs in its own container (plug-in API 1.27, #296). Jellyfin, Emby and Plex come with Starboard and run
in its process; any other media server is a plug-in with a container that answers the same contract over HTTP, at
`/media-server/` on its first container's port, and says `provides: "media-server"` in its manifest.

The container answers (every answer is JSON, at most 256 KB, read with the plug-in's own key in `X-Api-Key`):

    GET  /media-server/status          {"up", "name", "version", "update_available", "restart_needed", "playing": number, "why"}
    GET  /media-server/libraries       {"libraries": [{"id", "name", "type", "count"}]}
    GET  /media-server/playing         {"playing": [{"user", "title", "kind", "device", "converting", "progress"}]}
    GET  /media-server/recent?limit=12 {"recent": [{"title", "kind", "added", "link"}]}
    GET  /media-server/users           {"users": [{"id", "name", "admin"}]}
    POST /media-server/refresh         {"asked": true}
    POST /media-server/sign-in-check   {"ok", "why", "name", "version"}
    POST /media-server/scan            {"asked": true}, only when the manifest offers admin_libraries

What it offers (capabilities, the reason for each it does not, the keys a person needs) comes from the manifest's
`media_server` block, so Starboard asks nothing of a container to draw a tab. Whatever the container answers is cleaned here:
text is cut to length, lists are capped, a wrong shape is an error in words. The container's own address and key stay in the
plug-in's own settings, so Starboard keeps no entry for it in Settings, Apps."""
import json
import urllib.error
import urllib.parse
import urllib.request

from .. import mediaserver, services

MAX_BYTES = 256 * 1024
MAX_ROWS = 200
TIMEOUT = 15


def _text(v, n=200):
    return v.strip()[:n] if isinstance(v, str) else ""


def _count(v):
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else None


def _rows(answer, key):
    rows = answer.get(key) if isinstance(answer, dict) else None
    if not isinstance(rows, list):
        raise services.ServiceError("It answered in a shape Starboard does not know")
    return [r for r in rows[:MAX_ROWS] if isinstance(r, dict)]


def make(data_dir, manifest, opener=None):
    """The adapter class for one added media server plug-in. `manifest` is its saved manifest; `opener` is for tests."""
    block = manifest.get("media_server") or {}
    pid = manifest["id"]
    caps = tuple(block.get("capabilities") or ())
    shown = _text(block.get("name") or manifest.get("name"), 40) or pid
    rows = tuple(block.get("keys") or ())
    why = dict(block.get("limits") or {})

    class Container(mediaserver.MediaServer):
        id = pid
        name = shown
        service_type = pid
        capabilities = caps
        page = mediaserver.PAGE
        limits = {**{c: "This media server does not offer it through its plug-in" for c in mediaserver.CAPABILITIES}, **why}
        container = True
        admin_coverage_rows = (
            ("Libraries: list and scan", "starboard" if "admin_libraries" in caps else "no",
             "On this tab, under Administration." if "admin_libraries" in caps else why.get("admin_libraries", "This media server does not offer it through its plug-in"), ""),
            ("Everything else in the server's own administration", "server", f"Use {shown}'s own pages.", ""),
        )

        def find_service(self, services_list):
            """The plug-in is its own address and key: it counts as set up when it is added and enabled."""
            return {"id": pid, "type": pid, "name": shown, "enabled": True} if _active(data_dir, pid) else None

        def _call(self, method, path, query=None, body=None):
            from .. import plugin_cards, plugins_admin, tls
            main = (manifest.get("containers") or [{}])[0]
            try:
                with open(f"{plugins_admin.folder(data_dir, pid)}/key", encoding="utf-8") as f:
                    key = f.read().strip()
            except OSError:
                key = ""
            url = f"http://{plugin_cards._host(pid, main)}:{int(main.get('port') or 80)}/media-server/{path}"
            if query:
                url += "?" + urllib.parse.urlencode(query)
            req = urllib.request.Request(url, method=method, data=json.dumps(body or {}).encode() if method == "POST" else None,
                                         headers={"Accept": "application/json", "Content-Type": "application/json", "X-Api-Key": key, "User-Agent": services.USER_AGENT})
            try:
                with (opener or tls.opener()).open(req, timeout=TIMEOUT) as r:  # the plug-in's own container  # nosec B310
                    raw = r.read(MAX_BYTES + 1)
            except urllib.error.HTTPError as e:
                raise services.ServiceError(f"{shown} answered {e.code}") from None
            except OSError:
                raise services.ServiceError(f"Starboard could not reach {shown}. Check that its plug-in is active on State") from None
            if len(raw) > MAX_BYTES:
                raise services.ServiceError(f"{shown} gave a larger answer than Starboard reads")
            try:
                got = json.loads(raw or b"{}")
            except ValueError:
                raise services.ServiceError(f"{shown} did not answer in JSON") from None
            if not isinstance(got, dict):
                raise services.ServiceError(f"{shown} answered in a shape Starboard does not know")
            return got

        def status(self, services_list):
            try:
                got = self._call("GET", "status")
            except services.ServiceError as e:
                return {"configured": True, "up": False, "name": shown, "version": "", "update_available": False, "restart_needed": False, "playing": 0, "why": str(e)}
            return {"configured": True, "up": bool(got.get("up", True)), "name": _text(got.get("name"), 60) or shown, "version": _text(got.get("version"), 40),
                    "update_available": got.get("update_available") is True, "restart_needed": got.get("restart_needed") is True,
                    "playing": _count(got.get("playing")) or 0, "why": _text(got.get("why"))}

        def libraries(self, services_list):
            return [{"id": _text(r.get("id"), 80), "name": _text(r.get("name"), 80), "type": _text(r.get("type"), 20) or "mixed", "count": _count(r.get("count"))}
                    for r in _rows(self._call("GET", "libraries"), "libraries") if _text(r.get("name"), 80)]

        def playing(self, services_list):
            return [{"user": _text(r.get("user"), 60), "title": _text(r.get("title"), 120), "kind": _text(r.get("kind"), 20), "device": _text(r.get("device"), 60),
                     "converting": r.get("converting") is True, "progress": min(100, _count(r.get("progress"))) if _count(r.get("progress")) is not None else None}
                    for r in _rows(self._call("GET", "playing"), "playing")]

        def recent(self, services_list, limit=12):
            n = max(0, min(int(limit), 50))
            return [{"title": _text(r.get("title"), 120), "kind": _text(r.get("kind"), 20), "added": _text(r.get("added"), 30), "link": None}
                    for r in _rows(self._call("GET", "recent", {"limit": n}), "recent")[:n]]

        def users(self, services_list):
            return [{"id": _text(r.get("id"), 80), "name": _text(r.get("name"), 60), "admin": r.get("admin") is True}
                    for r in _rows(self._call("GET", "users"), "users") if _text(r.get("name"), 60)]

        def refresh(self, services_list):
            self._call("POST", "refresh")
            return {"asked": True}

        def sign_in_check(self, services_list):
            try:
                got = self._call("POST", "sign-in-check")
            except services.ServiceError as e:
                return {"ok": False, "why": str(e)}
            if got.get("ok") is not True:
                return {"ok": False, "why": _text(got.get("why")) or f"{shown} did not accept its sign-in"}
            return {"ok": True, "why": "", "name": _text(got.get("name"), 60) or shown, "version": _text(got.get("version"), 40)}

        def keys_needed(self):
            return [{"what": _text(k.get("what"), 80), "where": _text(k.get("where"), 80), "kept": _text(k.get("kept"), 80)} for k in rows]

        def legacy_status(self, services_list):
            if not self.find_service(services_list):
                return {"configured": False}
            st = self.status(services_list)
            if not st["up"]:
                raise services.ServiceError(st["why"] or f"{shown} did not answer")
            now = [{"user": p["user"], "device": p["device"], "client": "", "title": p["title"], "series": "", "type": p["kind"], "paused": False,
                    "progress": p["progress"], "transcoding": p["converting"], "reason": ""} for p in self.playing(services_list)]
            new = [{"title": r["title"], "series": "", "type": r["kind"], "when": r["added"], "year": None} for r in self.recent(services_list)]
            return {"configured": True, "name": st["name"], "version": st["version"], "update": st["update_available"], "restart": st["restart_needed"],
                    "can_restart": False, "playing": now, "added": new, "channels": None, "guide": None}

        def admin_libraries(self, services_list):
            if "admin_libraries" not in caps:
                self._no("its libraries")
            return [{**r, "folders": []} for r in self.libraries(services_list)]

        def admin_scan(self, services_list, library_id="", how="new"):
            if "admin_libraries" not in caps:
                self._no("a scan")
            self._call("POST", "scan", body={"id": _text(library_id, 80), "how": "all" if how == "all" else "new"})
            return {"asked": True}

    Container.__name__ = Container.__qualname__ = f"Container_{pid.replace('-', '_')}"
    return Container


def _active(data_dir, pid):
    from .. import plugins_admin as pa
    return any(p["id"] == pid and p["state"] == "enabled" for p in pa.basics(data_dir))
