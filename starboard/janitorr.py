"""Janitorr's clean-up rules from Starboard (DASH-867, batch A6 of the control plan). Janitorr removes films and
series seasons after an age; it deletes files, so everything here starts from safety (the owner's rule: deletions are
his; things go to a holding folder instead):

- Janitorr has no API: it reads /config/application.yml when it starts, then runs at once and every hour. Starboard
  writes the whole file from the rules kept in data/janitorr.json, through Docker's archive upload into Janitorr's
  container (its own user only, as the file holds keys), and restarts it. A file written by someone else is kept
  once as application.yml.before-starboard.
- Preview only (Janitorr's dry run) is where it starts and where it goes back to whenever the rules change.
- Make a preview runs a throwaway copy of Janitorr's own image once, in dry run, with the media folder read only and
  no settings folder, and lists exactly what its log says the rules would remove. Nothing is changed by it.
- Removing for real needs a preview of the same rules from the last 24 hours, Reelix's recycle bin set, the words of
  what will happen, then Starboard's password (the settings route's gate). Janitorr then asks Reelix to delete only
  the files (the film or series stays in Reelix, no longer followed), and Reelix moves them to its recycle bin.
  Jellyfin is never asked to delete anything, and nothing is added to an exclusion list.
- Janitorr talks to Reelix's Radarr- and Sonarr-style addresses (reelix:7700/radarr and /sonarr, with Starboard's
  manager key, as Bazarr does) and to Jellyfin (its key), by their names on the stack.

Nothing is loaded until the page asks, and nothing polls: the preview runs only when asked."""
import datetime
import hashlib
import json
import os
import re
import threading
import time

from . import containers, settings_pages

SERVICE = "janitorr"
STORE = "janitorr.json"
CONFIG = "/config/application.yml"
MARK = "# Written by Starboard"
REELIX, JELLYFIN = "http://reelix:7700", "http://jellyfin:8096"
RULES = {"films_days": 90, "series_days": 120, "when": "always", "free_below": 10, "keep_tags": ["janitorr_keep"],
         "keep_favourites": True, "keep_people": []}  # keep_people: whose favourites count; none chosen is everyone (DASH-891)
NEVER = 36500  # days: "0 keeps every film" is written as a hundred years, which Janitorr also uses for "never"
PREVIEW_FRESH = 24 * 3600
PREVIEW_WAIT = 300
LIST_MAX = 500  # items kept from one preview, so data/janitorr.json stays small
TAG = re.compile(r"^[a-z0-9_-]{1,40}$")
MOVIE = re.compile(r"RadarrRestService\s*:\s*Deleting movie \((?P<path>.+)\), id: (?P<id>\d+)")
EPISODE = re.compile(r"SonarrRestService\s*:\s*Deleting (?P<path>.+) - episode (?P<ep>\d+) \((?P<id>\d+)\) of season (?P<season>\d+)")
SHOW = re.compile(r"SonarrRestService\s*:\s*Deleting (?:show|series|TV show) \(?(?P<path>/[^),]+)")
SEEDING = re.compile(r"Can't delete (?:movie|season) \[still seeding - file exists\] \((?P<path>.+)\), id: ")
FREE = re.compile(r"Free disk space: (?P<pct>[\d.]+)%")
_RUNNING = threading.Lock()  # one preview at a time: each is a Java app of up to 400 MB for a minute


class Problem(Exception):
    """Said to the person as it is: what is missing or what Janitorr said."""


# What Starboard keeps ----------------------------------------------------------------------------------------------

def load(data_dir):
    try:
        with open(os.path.join(data_dir, STORE), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    saved = dict(d.get("rules") or {})
    if "keep_tag" in saved and "keep_tags" not in saved:  # one tag before DASH-891
        saved["keep_tags"] = [saved["keep_tag"]]
    rules = {**RULES, **{k: v for k, v in saved.items() if k in RULES}}
    return {"rules": rules, "mode": "act" if d.get("mode") == "act" else "preview", "preview": d.get("preview"),
            "kept_old_file": bool(d.get("kept_old_file")), "changed": d.get("changed")}


def save(data_dir, state):
    path = os.path.join(data_dir, STORE)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, path)


def fingerprint(rules):
    return hashlib.sha256(json.dumps({k: rules.get(k) for k in RULES}, sort_keys=True).encode()).hexdigest()[:16]


def words(rules):
    """The rules as [name, sentence] pairs, for the page."""
    def age(n, what):
        return f"keeps every {what}" if not n else f"removes a {what} {n} days after it came in"
    when = "whenever something reaches that age" if rules["when"] == "always" else f"only while free space is below {rules['free_below']}%"
    tags = _tags(rules)
    keep = [f"anything with the Reelix tag{'s' if len(tags) > 1 else ''} {', '.join(tags)}"]
    if rules["keep_favourites"]:
        people = [str(p) for p in rules.get("keep_people") or []]
        keep.append(f"favourites of {', '.join(people)} in Jellyfin" if people else "anything someone marked as a favourite in Jellyfin")
    def up(text):
        return text[:1].upper() + text[1:] + "."
    return [["Films", up(age(rules["films_days"], "film"))], ["Series", up(age(rules["series_days"], "season"))],
            ["When", up(when)], ["Always kept", up(" and ".join(keep))]]


# The settings file -------------------------------------------------------------------------------------------------

def _tags(rules):
    """The keep tags that are safe to write (small letters, numbers, - and _); the default when none is."""
    tags = [str(t) for t in (rules.get("keep_tags") or []) if TAG.match(str(t))][:10]
    return tags or list(RULES["keep_tags"])


def _q(text):
    return json.dumps(str(text))  # a JSON string is a YAML double-quoted string


def settings_file(rules, keys, dry_run=True, preview=False):
    """Janitorr's whole application.yml. keys: {"reelix": manager key, "jellyfin": key}. preview: the one-off copy
    (runs once, logs to its output only, leaving-soon folders in its own /tmp)."""
    threshold = 100 if rules["when"] == "always" else max(1, min(99, int(rules["free_below"])))
    films = int(rules["films_days"]) or NEVER
    seasons = int(rules["series_days"]) or NEVER
    lines = [
        f"{MARK} (DASH-867). Change the rules in Starboard, Settings, Clean-up rules: Starboard writes this whole file.",
        "file-system:",
        "  access: true",
        "  validate-seeding: true",  # a file a torrent still shares is kept
        '  leaving-soon-dir: "/tmp/janitorr-leaving-soon"',
        '  media-server-leaving-soon-dir: "/tmp/janitorr-leaving-soon"',
        "  from-scratch: false",
        '  free-space-check-dir: "/data/media"',
        "application:",
        f"  dry-run: {'true' if dry_run else 'false'}",
        f"  run-once: {'true' if preview else 'false'}",
        "  whole-tv-show: false",
        "  whole-show-seeding-check: false",
        "  leaving-soon: 0d",
        "  leaving-soon-threshold-offset-percent: 0",
        "  exclusion-tags:",
        *[f"    - {_q(t)}" for t in _tags(rules)],
        "  media-deletion:",
        "    enabled: true",
        "    movie-expiration:",
        f"      {threshold}: {films}d",
        "    season-expiration:",
        f"      {threshold}: {seasons}d",
        "  tag-based-deletion:",
        "    enabled: false",
        "  episode-deletion:",
        "    enabled: false",
        "clients:",
        "  sonarr:",
        "    enabled: true",
        f"    url: {_q(REELIX + '/sonarr')}",
        f"    api-key: {_q(keys['reelix'])}",
        "    delete-empty-shows: false",  # the series stays in Reelix, only its files go
        "    import-exclusions: false",
        "  radarr:",
        "    enabled: true",
        f"    url: {_q(REELIX + '/radarr')}",
        f"    api-key: {_q(keys['reelix'])}",
        "    only-delete-files: true",  # the film stays in Reelix, no longer followed; only its file goes
        "    import-exclusions: false",
        "  bazarr:",
        "    enabled: false",
        "  jellyfin:",
        "    enabled: true",
        f"    url: {_q(JELLYFIN)}",
        f"    api-key: {_q(keys['jellyfin'])}",
        "    delete: false",  # Jellyfin is never asked to delete: Reelix's recycle bin is the one way out
        f"    exclude-favorited: {'true' if rules['keep_favourites'] else 'false'}",
        *(["    exclude-favorited-allowlist:", *[f"      - {_q(p)}" for p in rules.get("keep_people") or []]]
          if rules["keep_favourites"] and rules.get("keep_people") else []),
        "    leaving-soon-type: NONE",
        "  emby:",
        "    enabled: false",
        "  jellyseerr:",
        "    enabled: false",
        "  jellystat:",
        "    enabled: false",
        "  streamystats:",
        "    enabled: false",
    ]
    return "\n".join(lines) + "\n"


def dry_run_of(text):
    """True, False or None (no file, or not one Janitorr can read) from a settings file's dry-run line."""
    m = re.search(r"(?m)^\s*dry-run:\s*(true|false)\s*$", text or "")
    return None if not m else m.group(1) == "true"


# Janitorr's container ----------------------------------------------------------------------------------------------

def container():
    """Janitorr's container ({id, name, state, image}), or None. Found by its name on the stack."""
    flt = json.dumps({"label": [f"com.docker.compose.service={SERVICE}"]})
    found = containers.docker("GET", "/containers/json?all=1&filters=" + _quote(flt)) or []
    if not found:
        found = [c for c in containers.docker("GET", "/containers/json?all=1&filters=" + _quote(json.dumps({"name": [SERVICE]}))) or []
                 if f"/{SERVICE}" in (c.get("Names") or [])]
    if not found:
        return None
    c = found[0]
    return {"id": c["Id"], "name": (c.get("Names") or ["/" + SERVICE])[0].lstrip("/"), "state": c.get("State") or "",
            "image": c.get("ImageID") or c.get("Image")}


def _quote(text):
    import urllib.parse
    return urllib.parse.quote(text, safe="")


def _user(image):
    """Janitorr's own user from its image (1002:1001 for the official one), so the file is readable by it alone."""
    cfg = (containers.docker("GET", f"/images/{_quote(image)}/json") or {}).get("Config") or {}
    u, _, g = str(cfg.get("User") or "").partition(":")
    return (int(u) if u.isdigit() else 1000), (int(g) if g.isdigit() else 1000)


def _keys(cfg):
    services = cfg.data.get("services") or []
    rx = next((s for s in services if s.get("icon") == "reelix" and s.get("type") == "link" and s.get("api_key")), None)
    jf = next((s for s in services if s.get("type") == "jellyfin" and s.get("api_key")), None)
    missing = [n for n, s in (("Reelix", rx), ("Jellyfin", jf)) if not s]
    if missing:
        raise Problem(f"Connect {' and '.join(missing)} in Starboard first: Janitorr reaches them with the keys Starboard keeps")
    return {"reelix": rx["api_key"], "jellyfin": jf["api_key"]}, rx


def recycle_bin(cfg):
    """Reelix's recycle bin ({path, keep_days}) as Reelix says, read with the manager key; path None when it has none."""
    from . import jsonhttp
    _, rx = _keys(cfg)
    try:  # Reelix's address from Starboard's own apps
        mm = jsonhttp.request(rx["url"].rstrip("/") + "/api/v1/settings/mediamanagement", "GET", None,
                              {"X-Api-Key": rx["api_key"], "X-Reelix-Request": "1"}, 20) or {}
    except Exception as e:  # noqa: BLE001  (any failure is said, and acting stays refused)
        raise Problem(f"Starboard could not read Reelix's recycle bin: {getattr(e, 'reason', e)}") from None
    path = str(mm.get("recycle_bin_path") or "").strip() or None
    return {"path": path, "keep_days": int(mm.get("recycle_bin_retention_days") or 0)}


def write(cfg, data_dir, state, c=None):
    """Writes Janitorr's settings file for state and restarts it (or starts it). Returns what was done, in words."""
    c = c or container()
    if not c:
        raise Problem("Janitorr is not installed")
    keys, _ = _keys(cfg)
    uid, gid = _user(c["image"])
    old = containers.get_file(c["id"], CONFIG)
    if old and MARK.encode() not in old and not state.get("kept_old_file"):
        containers.put_archive(c["id"], "/config", {"application.yml.before-starboard": (old, 0o600)}, uid, gid)
        state["kept_old_file"] = True
    text = settings_file(state["rules"], keys, dry_run=state["mode"] != "act")
    containers.put_archive(c["id"], "/config", {"application.yml": (text.encode(), 0o600)}, uid, gid)
    back = dry_run_of((containers.get_file(c["id"], CONFIG) or b"").decode("utf-8", "replace"))
    if back is None or back != (state["mode"] != "act"):
        raise Problem("Janitorr's settings file did not read back as written, so Janitorr was not restarted")
    state["changed"] = _now()
    save(data_dir, state)
    if c["state"] == "running":
        containers.restart(c["name"])
    else:
        containers.docker("POST", f"/containers/{_quote(c['id'])}/start", timeout=60)
    return ["Janitorr restarted with preview only" if state["mode"] != "act" else
            "Janitorr restarted and now removes files: it runs at once, then every hour"]


def _now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


# The preview -------------------------------------------------------------------------------------------------------

def parse(log, secrets=()):
    """What a dry run's log says Janitorr would remove: {films, seasons, kept, free, problem}."""
    films, seasons, kept, free, problem = [], {}, [], None, None
    for line in log.splitlines():
        m = MOVIE.search(line)
        if m:
            path = m.group("path").rstrip("/")
            if path not in [f["path"] for f in films]:
                films.append({"name": os.path.basename(path) or path, "path": path})
            continue
        m = EPISODE.search(line)
        if m:
            path = m.group("path").rstrip("/")
            key = (path, int(m.group("season")))
            seasons.setdefault(key, set()).add(int(m.group("ep")))
            continue
        m = SEEDING.search(line)
        if m:
            kept.append(os.path.basename(m.group("path").rstrip("/")) or m.group("path"))
            continue
        m = FREE.search(line)
        if m:
            free = round(float(m.group("pct")), 1)
            continue
        if problem is None and (" ERROR " in line or line.startswith("Caused by:")):
            text = line.split(" : ", 1)[-1].strip()
            for s in secrets:
                if s:
                    text = text.replace(s, "[key]")
            problem = text[:300]
    rows = [{"name": os.path.basename(p) or p, "path": p, "season": s, "episodes": len(eps)}
            for (p, s), eps in sorted(seasons.items())]
    return {"films": films[:LIST_MAX], "seasons": rows[:LIST_MAX], "kept": kept[:LIST_MAX], "free": free, "problem": problem,
            "more": max(0, len(films) - LIST_MAX) + max(0, len(rows) - LIST_MAX)}


def preview(cfg, data_dir):
    """Runs Janitorr once in dry run in a throwaway container and keeps what it would remove. Returns the result."""
    if not _RUNNING.acquire(blocking=False):
        raise Problem("A preview is already running. Wait for it to finish")
    try:
        return _preview(cfg, data_dir)
    finally:
        _RUNNING.release()


def _preview(cfg, data_dir):
    c = container()
    if not c:
        raise Problem("Janitorr is not installed")
    keys, _ = _keys(cfg)
    state = load(data_dir)
    info = containers.docker("GET", f"/containers/{_quote(c['id'])}/json") or {}
    media = next((m.get("Source") for m in info.get("Mounts") or [] if m.get("Destination") == "/data"), None)
    if not media:
        raise Problem("Janitorr's container has no /data folder, so a preview cannot check sizes and sharing")
    nets = list(((info.get("NetworkSettings") or {}).get("Networks") or {}).keys())
    uid, gid = _user(c["image"])
    body = {"Image": c["image"], "Labels": {"starboard.janitorr-preview": "1"},
            "HostConfig": {"Binds": [f"{media}:/data:ro"], "NetworkMode": nets[0] if nets else "bridge",
                           "Memory": 400 * 1024 * 1024, "NanoCpus": 1_000_000_000, "ReadonlyRootfs": False,
                           "SecurityOpt": ["no-new-privileges"], "CapDrop": ["ALL"]}}
    cid = containers.docker("POST", f"/containers/create?name=starboard-janitorr-preview-{int(time.time() * 1000)}", body)["Id"]
    started = time.time()
    try:
        text = settings_file(state["rules"], keys, dry_run=True, preview=True)
        containers.put_archive(cid, "/", {"config/application.yml": (text.encode(), 0o600)}, uid, gid)
        containers.docker("POST", f"/containers/{cid}/start")
        try:
            containers.docker("POST", f"/containers/{cid}/wait", timeout=PREVIEW_WAIT)
            timed_out = False
        except containers.DockerError:
            timed_out = True
        raw = containers.docker("GET", f"/containers/{cid}/logs?stdout=1&stderr=1&tail=5000", raw=True, limit=8 * 1024 * 1024)
    finally:
        try:
            containers.docker("DELETE", f"/containers/{cid}?force=1")
        except containers.DockerError:
            pass
    out = parse(containers.demux(raw), secrets=keys.values())
    if timed_out:
        out["problem"] = out["problem"] or f"Janitorr did not finish its preview in {PREVIEW_WAIT // 60} minutes"
    out.update({"at": _now(), "seconds": round(time.time() - started), "fingerprint": fingerprint(state["rules"]),
                "complete": not out["problem"]})
    state["preview"] = out
    save(data_dir, state)
    return out


def fresh_preview(state):
    """The last preview when it is of these rules, finished cleanly and less than a day old; otherwise None."""
    p = state.get("preview") or {}
    if not p.get("complete") or p.get("fingerprint") != fingerprint(state["rules"]):
        return None
    try:
        at = datetime.datetime.fromisoformat(p["at"])
    except (KeyError, ValueError):
        return None
    if (datetime.datetime.now(datetime.timezone.utc) - at).total_seconds() > PREVIEW_FRESH:
        return None
    return p


def what_happens(p, bin_):
    """The plain words said before Janitorr may remove files (at most 300 characters: the confirmation's limit)."""
    films, seasons = len(p["films"]), len(p["seasons"])
    count = f"{films} film{'s' if films != 1 else ''} and {seasons} season{'s' if seasons != 1 else ''}"
    keep = f"Reelix keeps them for {bin_['keep_days']} days, then deletes them for good" if bin_["keep_days"] else "Reelix keeps them until you empty it"
    return (f"Janitorr moves {count} into Reelix's recycle bin now, then more every hour as files reach the age. "
            f"{keep}. Films and series stay in Reelix, no longer followed.")[:300]


def state_for_page(cfg, data_dir):
    """Everything the Clean-up rules page shows."""
    state = load(data_dir)
    c = container()
    out = {"installed": bool(c), "running": bool(c and c["state"] == "running"), "mode": state["mode"],
           "rules": state["rules"], "words": words(state["rules"]), "preview": state.get("preview"),
           "preview_fresh": bool(fresh_preview(state)), "kept_old_file": state["kept_old_file"], "problems": []}
    if not c:
        return out
    try:
        _keys(cfg)
        out["recycle_bin"] = recycle_bin(cfg)
    except Problem as e:
        out["problems"].append(str(e))
        out["recycle_bin"] = None
    text = (containers.get_file(c["id"], CONFIG) or b"").decode("utf-8", "replace")
    out["file"] = "starboard" if MARK in text else ("other" if text else "none")
    out["file_dry_run"] = dry_run_of(text)
    if text and out["file_dry_run"] is False and state["mode"] != "act":
        out["problems"].append("Janitorr's own settings file removes files now. Save the rules here to put it on preview only.")
    return out


# The settings pages (settings_pages.py): rules and what Janitorr does --------------------------------------------

class Settings:
    """janitorr/rules (the slide-out) and janitorr/mode (preview only or remove for real, behind the gates)."""
    PAGES = ("rules", "mode")
    session = staticmethod(settings_pages.plain_session)

    @staticmethod
    def schema(page, current):
        s = settings_pages.load("janitorr", page)
        if page == "rules":
            people = [p for p in (current or {}).get("_people") or [] if p]
            keep = next(g for g in s["groups"] if g["id"] == "keep")
            if people:
                field = next(f for f in keep["fields"] if f["key"] == "keep_people")
                field["choices"] = [{"value": p, "label": p} for p in people]
            else:  # no Jellyfin people to choose from: every favourite counts, and the page says nothing more
                keep["fields"] = [f for f in keep["fields"] if f["key"] != "keep_people"]
        if page == "mode" and (current or {}).get("_confirm"):
            field = s["groups"][0]["fields"][0]
            field["confirm"] = {"message": current["_confirm"], "button": "Let Janitorr remove files"}
        return s

    @staticmethod
    def read(app, page):
        state = load(app.data_dir)
        if page == "rules":
            current = dict(state["rules"])
            people = list(current.get("keep_people") or [])
            try:  # Jellyfin's people, to choose whose favourites keep things
                from . import migrate
                jf = next((x for x in app.config.data.get("services") or [] if x.get("type") == "jellyfin" and x.get("api_key")), None)
                people = sorted(set(people) | set(migrate.jellyfin_users(jf) if jf else []), key=str.lower)
            except Exception:  # noqa: BLE001  (Jellyfin not answering: the ones chosen before stay choices)
                pass
            current["_people"] = people
            return current, {}
        current = {"mode": state["mode"]}
        if state["mode"] != "act":
            p = fresh_preview(state)
            try:
                bin_ = recycle_bin(app.config)
            except Problem:
                bin_ = None
            if p and bin_ and bin_["path"]:
                current["_confirm"] = what_happens(p, bin_)
            else:  # the gate still asks; write() refuses with the reason
                current["_confirm"] = "Janitorr would remove files from your library. Starboard first checks the preview and Reelix's recycle bin."
        return current, {}

    @staticmethod
    def write(app, page, values, current):
        state = load(app.data_dir)
        if page == "rules":
            rules = {**state["rules"], **values}
            if not rules.get("keep_tags") or not all(TAG.match(str(t)) for t in rules["keep_tags"]):
                from . import settings_schema
                raise settings_schema.Invalid([{"key": "keep_tags", "message": "Enter at least one tag: small letters, numbers, - and _ only, up to 40 each"}])
            back_to_preview = state["mode"] == "act"
            state.update(rules=rules, mode="preview")
            done = ["Clean-up rules saved"]
            try:
                if container():
                    done += write(app.config, app.data_dir, state)
                else:
                    save(app.data_dir, state)
            except (Problem, containers.DockerError) as e:
                raise settings_pages.AppProblem(str(e)) from None
            if back_to_preview:
                done.append("Janitorr is back to preview only, because the rules changed. Make a preview, then let it remove files again")
            return done
        want = values.get("mode")
        if want == state["mode"]:
            return []
        if want == "act":
            if not fresh_preview(state):
                raise settings_pages.Refused(409, "Make a preview of these rules first. Starboard lets Janitorr remove files only after a preview from the last day")
            bin_ = recycle_bin(app.config)
            if not bin_["path"]:
                raise settings_pages.Refused(409, "Set Reelix's recycle bin first (Settings, Reelix, Files), so what Janitorr removes can be put back")
        state["mode"] = "act" if want == "act" else "preview"
        try:
            return write(app.config, app.data_dir, state)
        except (Problem, containers.DockerError) as e:
            raise settings_pages.AppProblem(str(e)) from None
