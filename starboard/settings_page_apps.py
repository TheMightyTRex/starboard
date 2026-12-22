"""Adapters for the settings pages of Tdarr, Dispatcharr and Jellyfin (DASH-856): each reads and writes one page drawn
from the shared settings model (settings_pages.py). The apps' own modules keep their logic; these only translate
between a page's values and what each module takes. Nothing here is loaded until a settings page asks."""
import os

from . import settings_pages, settings_schema
from .settings_pages import plain_session as session  # noqa: F401  (every page here needs only Starboard's sign-in)


class Tdarr:
    PAGES = ("choices",)
    session = staticmethod(session)

    @staticmethod
    def schema(page, current):
        s = settings_pages.load("tdarr", page)
        words = (current or {}).get("_hours")
        if words:
            when = s["groups"][0]["fields"][-1]
            when["choices"][1]["hint"] = f"{words}, so the server stays quick in the day."
        return s

    @staticmethod
    def read(app, page):
        from . import tdarr
        s = tdarr.state(app.config)
        libs = [k for k, on in (s.get("libraries") or {}).items() if on]
        hours = (s.get("quiet_hours") or "01:00 to 06:00") + (", your download hours" if s.get("quiet_from_download_hours") else "")
        return {"libraries": libs or ["films", "series"], "mode": s.get("mode") or "save_space", "at_once": str(s.get("at_once") or 1),
                "when": "night" if s.get("night") else "any", "_hours": hours}, {}

    @staticmethod
    def write(app, page, values, current):
        from . import tdarr
        v = {**current, **values}
        out = tdarr.save(app.config, {"mode": v["mode"], "at_once": int(v["at_once"]), "night": v["when"] == "night",
                                      "libraries": {k: k in (v["libraries"] or ["films", "series"]) for k in ("films", "series")}})
        return out.get("done") or []


class Dispatcharr:
    PAGES = ("source",)
    session = staticmethod(session)

    @staticmethod
    def schema(page, current):
        return settings_pages.load("dispatcharr", page)

    @staticmethod
    def read(app, page):
        from . import dispatcharr
        try:
            s = dispatcharr.state(app.config, app.data_dir)
        except dispatcharr.DispatcharrError as e:
            raise settings_pages.AppProblem(str(e)) from None
        if not s.get("connected"):
            raise LookupError("Set up Dispatcharr first")
        src = s.get("source") or {}
        return {"kind": src.get("kind") or "m3u", "url": src.get("url") or "", "username": src.get("username") or "",
                "guide": (s.get("guide") or {}).get("url") or "", "max_streams": int(src.get("max_streams") or 0),
                "password": {"set": src.get("kind") == "xc"}}, {}

    @staticmethod
    def write(app, page, values, current):
        from . import dispatcharr
        v = {**current, **values}
        if v.get("kind") == "xc" and not v.get("username"):
            raise settings_schema.Invalid([{"key": "username", "message": "Enter the user name your IPTV provider gave you"}])
        if not v.get("url"):
            raise settings_schema.Invalid([{"key": "url", "message": "Enter your playlist address" if v.get("kind") != "xc" else "Enter your IPTV server's address"}])
        password = values.get("password") if isinstance(values.get("password"), str) else ""
        try:
            out = dispatcharr.save(app.config, app.data_dir, {"kind": v["kind"], "url": v["url"], "username": v.get("username") or "",
                                                              "password": password, "guide": v.get("guide") or "",
                                                              "max_streams": v.get("max_streams") or 0})
        except dispatcharr.DispatcharrError as e:
            raise settings_pages.AppProblem(str(e)) from None
        from . import services
        services.forget()
        return out.get("done") or []


class Jellyfin:
    """The plain parts of Settings, Jellyfin: User defaults and Your Jellyfin user (Starboard's own settings for it)."""
    PAGES = ("defaults", "you")
    session = staticmethod(session)

    @staticmethod
    def schema(page, current):
        s = settings_pages.load("jellyfin", page)
        if page == "you":
            f = s["groups"][0]["fields"][0]
            f["choices"] += [{"value": u, "label": u} for u in (current or {}).get("_users", []) if u]
            have = (current or {}).get("jellyfin_user")
            if have and have not in [c["value"] for c in f["choices"]]:  # a user Jellyfin no longer lists stays a choice
                f["choices"].append({"value": have, "label": have})
        return s

    @staticmethod
    def read(app, page):
        extras = app.config.data.get("extras") or {}
        if page == "defaults":
            return {"defaults": bool(extras.get("defaults"))}, {}
        from . import migrate, services
        jf = next((s for s in app.config.data["services"] if s.get("type") == "jellyfin" and s.get("api_key")), None)
        try:
            users = migrate.jellyfin_users(jf) if jf else []
        except (services.ServiceError, OSError, ValueError):
            users = []
        return {"jellyfin_user": extras.get("jellyfin_user") or "", "_users": users}, {}

    @staticmethod
    def write(app, page, values, current):
        app.config.update_general({"extras": dict(values)})
        if os.environ.get("STARBOARD_JOBS", "1") != "0" and getattr(app, "jobs", None):
            app.jobs.ensure()
        return [f"Jellyfin, {'User defaults' if page == 'defaults' else 'Your Jellyfin user'} saved"]


class Kapowarr:
    """Settings, Apps, Kapowarr (DASH-863): its Comic Vine API key and whether it sends torrents to Starboard's
    qBittorrent. Kapowarr holds both; Starboard keeps only Kapowarr's own key, to ask it (kapowarr.py)."""
    PAGES = ("comics",)
    session = staticmethod(session)

    @staticmethod
    def schema(page, current):
        s = settings_pages.load("kapowarr", page)
        others = (current or {}).get("_others") or []
        if others:
            s["groups"][1]["about"] += " Kapowarr also has: " + ", ".join(others) + ". Change those in Kapowarr's own page."
        return s

    @staticmethod
    def _service(app):
        from . import kapowarr
        return kapowarr.ready(app.config)

    @staticmethod
    def read(app, page):
        from . import kapowarr
        try:
            s = kapowarr.state(Kapowarr._service(app), app.data_dir)
        except kapowarr.KapowarrError as e:
            raise settings_pages.AppProblem(str(e)) from None
        about = {"qbittorrent": {"unavailable": s["qbit_why"]}} if s["qbit_why"] and not s["qbittorrent"] else {}
        return {"comicvine_key": {"set": s["comicvine"]}, "qbittorrent": s["qbittorrent"], "_others": s["others"]}, about

    @staticmethod
    def write(app, page, values, current):
        from . import kapowarr
        service, done = Kapowarr._service(app), []
        try:
            if isinstance(values.get("comicvine_key"), str) and values["comicvine_key"]:
                try:
                    kapowarr.set_comicvine(service, values["comicvine_key"].strip())
                except ValueError as e:
                    raise settings_schema.Invalid([{"key": "comicvine_key", "message": str(e)}]) from None
                done.append("Kapowarr has your Comic Vine API key")
            if "qbittorrent" in values and values["qbittorrent"] != current.get("qbittorrent"):
                try:
                    done += kapowarr.use_qbit(service, app.data_dir, bool(values["qbittorrent"]))
                except ValueError as e:
                    raise settings_schema.Invalid([{"key": "qbittorrent", "message": str(e)}]) from None
        except kapowarr.KapowarrError as e:
            raise settings_pages.AppProblem(str(e)) from None
        return done
