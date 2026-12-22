"""Kapowarr on the shared pages (DASH-863): the Version row only. Its Comic Vine key and download app are on its own
settings page (settings_page_apps.Kapowarr), and its comics stay in its own page (the plan's "leave in the app")."""
from .. import kapowarr
from . import AppAdapter


class Kapowarr(AppAdapter):
    id = "kapowarr"
    name = "Kapowarr"
    service_type = "kapowarr"
    page = ""

    def version(self, services_list):
        s = self.find_service(services_list)
        try:
            return {"version": kapowarr.version(s) if s else ""}
        except kapowarr.KapowarrError:
            return {"version": ""}
