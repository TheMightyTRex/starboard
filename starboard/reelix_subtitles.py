"""Settings, Reelix, Subtitles (DASH-862): one place for the subtitle settings of Reelix and of Bazarr.

Route: POST /api/settings/subtitles/settings/open|save|test (settings_pages.py), drawn by the shared settings form.

Reelix keeps its subtitle settings behind its admin password (GET and PUT /settings/subtitles), so the page is gated
"app-admin", as the other Reelix settings are: each request signs in to Reelix for that request only. When Install apps
put Bazarr beside Reelix, the same page also sets Bazarr, with the key Starboard holds for it:

- the languages, as Bazarr's language profile named Starboard, made the default for new films and series when asked;
- the OpenSubtitles.com name and password, which both apps use;
- the sources Bazarr asks (its providers).

Bazarr's settings are read and changed through its own API (GET /api/system/settings and /api/system/languages/profiles,
POST /api/system/settings as form fields), checked against Bazarr 1.6.3 on a test container. Only the fields the page
changed are sent; every other profile and setting Bazarr has is kept. Nothing is kept in memory between requests.
"""
import contextlib
import json
import urllib.error
import urllib.parse
import urllib.request

from . import reelix_forms, settings_pages, stack, tls

PAGES = ("settings",)
PROFILE = "Starboard"  # the Bazarr language profile this page owns
# Reelix takes two letters, with a region where the sources tell them apart; Bazarr has its own codes for two of them.
TO_BAZARR = {"pt-BR": "pb", "zh-TW": "zt"}
FROM_BAZARR = {v: k for k, v in TO_BAZARR.items()}
REELIX_KEYS = ("enabled", "languages", "normal", "sdh", "forced", "os_enabled", "os_api_key", "os_username", "os_password",
               "stremio_addons", "fetch_after_import", "search_missing", "upgrade")
BOTH_KEYS = ("os_username", "os_password")
LANGUAGE_KEYS = ("languages", "normal", "sdh", "forced")


class Bazarr:
    """Bazarr's API with its key, for one request."""

    def __init__(self, base, key, opener=None):
        self.base, self.key, self.opener = base.rstrip("/"), key, opener

    def _open(self, req):
        try:
            with (self.opener or tls.opener()).open(req, timeout=30) as r:  # Bazarr's address on this computer  # nosec B310
                raw = r.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise settings_pages.AppProblem("Bazarr did not accept the key Starboard holds for it. Check Bazarr in Settings, Manage apps") from None
            raise settings_pages.AppProblem(f"Bazarr said {e.code}") from None
        except (urllib.error.URLError, OSError) as e:
            raise settings_pages.AppProblem(f"Bazarr did not answer: {getattr(e, 'reason', e)}") from None
        return json.loads(raw) if raw else None

    def get(self, path):
        return self._open(urllib.request.Request(self.base + path, headers={"X-API-KEY": self.key, "User-Agent": "Starboard"}))

    def post(self, fields):
        data = urllib.parse.urlencode(fields, doseq=True).encode()
        self._open(urllib.request.Request(self.base + "/api/system/settings", data=data, method="POST", headers={
            "X-API-KEY": self.key, "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "Starboard"}))


def bazarr_for(data_dir, services):
    """Bazarr beside Reelix, or None: the address and key on the dashboard first, then the ones Install apps made."""
    entry = next((s for s in services if s.get("type") == "bazarr" and s.get("enabled", True)), None) or {}
    base = entry.get("url") or stack.app_url(data_dir, "bazarr", 6767)
    key = entry.get("api_key") or stack.bazarr_key(data_dir)
    return Bazarr(base, key) if base and key else None


class Context:
    def __init__(self, reelix, bazarr):
        self.reelix, self.bazarr = reelix, bazarr


@contextlib.contextmanager
def session(handler, body):
    app = handler.app
    with reelix_forms.session(handler, body) as reelix:
        yield Context(reelix, bazarr_for(app.data_dir, app.config.data["services"]))


def schema(page, current):
    s = settings_pages.load("subtitles", page)
    if not current.get("_bazarr"):
        s["groups"] = [g for g in s["groups"] if not g["id"].startswith("bazarr")]
        return s
    for g in s["groups"]:
        for f in g["fields"]:
            # a language or source the app already has that is not in the list stays a choice
            have = current.get(f["key"]) if f["kind"] == "choices" else None
            listed = [c["value"] for c in f["choices"]] if have is not None else []
            for v in have or []:
                if v not in listed:
                    f["choices"].append({"value": v, "label": f"{v} (as it is set now)"})
    return s


def _profile(profiles):
    return next((p for p in profiles or [] if p.get("name") == PROFILE), None)


def read(ctx, page):
    try:
        _, r = ctx.reelix.call("GET", "/settings/subtitles")
    except Exception as e:  # an older Reelix, from before its own subtitles
        if "said 404" in str(e):
            raise settings_pages.AppProblem("This Reelix has no subtitle settings yet. Update Reelix, then try again", 409) from None
        raise
    r = r or {}
    langs = r.get("languages") or []
    os_ = r.get("opensubtitles") or {}
    current = {
        "enabled": bool(r.get("enabled")),
        "languages": [str(lang.get("code")) for lang in langs if lang.get("code")],
        "normal": any(lang.get("normal", True) for lang in langs) if langs else True,
        "sdh": any(lang.get("sdh") for lang in langs),
        "forced": any(lang.get("forced") for lang in langs),
        "os_enabled": bool(os_.get("enabled")),
        "os_api_key": os_.get("api_key") or "",
        "os_username": os_.get("username") or "",
        "os_password": os_.get("password") or "",
        "stremio_addons": list(r.get("stremio_addons") or []),
        "fetch_after_import": r.get("fetch_after_import", True),
        "search_missing": r.get("search_missing", True),
        "upgrade": r.get("upgrade", True),
        "_bazarr": False,
    }
    about = {"reelix": r}
    if ctx.bazarr:
        b = ctx.bazarr.get("/api/system/settings") or {}
        general = b.get("general") or {}
        mine = _profile(ctx.bazarr.get("/api/system/languages/profiles"))
        on = bool(mine) and all(general.get(f"{k}_default_enabled") and str(general.get(f"{k}_default_profile")) == str(mine["profileId"])
                                for k in ("serie", "movie"))
        current.update({"_bazarr": True, "bazarr_default": on,
                        "bazarr_providers": [p for p in general.get("enabled_providers") or [] if p and p != "[]"]})
    return current, about


def _languages(values):
    return [{"code": c, "normal": values["normal"], "sdh": values["sdh"], "forced": values["forced"]} for c in values["languages"]]


def _bazarr_profile(ctx, values):
    """Bazarr's Starboard profile, made or changed to the chosen languages, kept with every other profile; its id."""
    profiles = ctx.bazarr.get("/api/system/languages/profiles") or []
    mine = _profile(profiles)
    pid = mine["profileId"] if mine else max([int(p.get("profileId") or 0) for p in profiles] + [0]) + 1
    flag = lambda b: "True" if b else "False"  # noqa: E731
    items = []
    for i, code in enumerate(values["languages"], 1):
        for hi, forced, want in ((False, False, values["normal"]), (True, False, values["sdh"]), (False, True, values["forced"])):
            if want:
                items.append({"id": len(items) + 1, "language": TO_BAZARR.get(code, code.split("-")[0]),
                              "audio_exclude": "False", "audio_only_include": "False", "hi": flag(hi), "forced": flag(forced)})
    new = {"profileId": pid, "name": PROFILE, "items": items, "cutoff": None, "mustContain": [], "mustNotContain": [],
           "originalFormat": False, "tag": None}
    kept = [p for p in profiles if p.get("profileId") != pid]
    used = {i.get("language") for p in kept + [new] for i in p.get("items") or []}
    enabled = [lang["code2"] for lang in ctx.bazarr.get("/api/system/languages") or [] if lang.get("enabled")]
    ctx.bazarr.post({"languages-enabled": sorted(set(enabled) | used), "languages-profiles": json.dumps(kept + [new])})
    return pid


def write(ctx, page, values, current):
    """Saves to Reelix what is Reelix's, then to Bazarr what is Bazarr's; says each in words."""
    done = []
    want = {**current, **values}
    if values.get("bazarr_default") and not want["languages"]:
        raise ValueError("Choose at least one language first, so Bazarr has languages to use")
    if any(k in values for k in REELIX_KEYS):
        _, raw = ctx.reelix.call("GET", "/settings/subtitles")  # anything newer Reelix keeps is sent back as it was
        out = {**(raw or {}), "enabled": want["enabled"], "languages": _languages(want),
               "opensubtitles": {"enabled": want["os_enabled"], "api_key": want["os_api_key"] or "",
                                 "username": want["os_username"] or "", "password": want["os_password"] or ""},
               "stremio_addons": want["stremio_addons"] or [], "fetch_after_import": want["fetch_after_import"],
               "search_missing": want["search_missing"], "upgrade": want["upgrade"]}
        try:
            ctx.reelix.call("PUT", "/settings/subtitles", out)
        except Exception as e:  # Reelix says why in its own words, such as a language it does not know
            said = str(e).split(": ", 2)[-1] if "said 400" in str(e) else ""
            if said:
                raise ValueError(f"Reelix did not save the subtitles: {said}") from None
            raise
        done.append("Reelix's subtitle settings saved")
    if not ctx.bazarr or not current.get("_bazarr"):
        return done
    fields = {}
    if "bazarr_providers" in values:
        fields["settings-general-enabled_providers"] = want["bazarr_providers"]
    if any(k in values for k in BOTH_KEYS):
        fields["settings-opensubtitlescom-username"] = want["os_username"] or ""
        if "os_password" in values:
            fields["settings-opensubtitlescom-password"] = want["os_password"] or ""
    profile_changed = want.get("bazarr_default") and (("bazarr_default" in values) or any(k in values for k in LANGUAGE_KEYS))
    if profile_changed and want["languages"]:
        pid = _bazarr_profile(ctx, want)
        for kind in ("serie", "movie"):
            fields.update({f"settings-general-{kind}_default_enabled": "true", f"settings-general-{kind}_default_profile": str(pid)})
    elif "bazarr_default" in values and not want["bazarr_default"]:
        fields.update({"settings-general-serie_default_enabled": "false", "settings-general-movie_default_enabled": "false"})
    if fields:
        ctx.bazarr.post(fields)
    if fields or profile_changed:
        done.append("Bazarr's subtitle settings saved")
    return done
