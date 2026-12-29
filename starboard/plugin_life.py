"""A plug-in's life after it is added (DASH-330, ideas from Jellyfin and Stremio; design in
PLUGIN-SYSTEM-COMPARISON-2026-11-12): clear states with one sentence and one button each, updates that keep the
previous version for Roll back, catalogue versions checked by SHA-256 and by the Starboard API they need, events
sent to the plug-ins that asked for them, and the jobs plug-ins declare, run by Starboard's one clock.

Everything is kept in the plug-in's own folder (data/plugins/<id>/): state.json, and previous/ with the manifest,
settings and Compose file of the version before the last update. Only one previous version is kept.
"""
import datetime as dt
import json
import os
import shutil
import threading
import time
import urllib.error
import urllib.request

from . import api_v1, logs, plugins, power_hold
from . import plugins_admin as pa
from . import tls

# Each state: one sentence and one button (the button's action, for the page).
STATES = {
    "needs-setup": ("Fill in its settings, then turn it on.", "Set it up", "settings"),
    "not-supported": ("Starboard cannot run it as it is, so Starboard stopped it and keeps its settings and data. An update may fix it.",
                      "Check for an update", "update"),  # shown as "Needs an update" (DASH-603)
    "failed": ("It did not start, or stopped answering.", "Try again", "enable"),
}


# States -------------------------------------------------------------------------------------------------------

def missing_settings(manifest, values):
    """The labels of required settings with no value yet."""
    return [s.get("label") or s.get("key") for s in manifest.get("settings") or []
            if isinstance(s, dict) and s.get("required") and values.get(s.get("key")) in (None, "", [])]


def status(data_dir, pid, manifest=None, st=None):
    """{state, sentence, button, action, missing, can_roll_back, previous_version}. The state is the stored one
    (installed, enabled, disabled, failed) unless the plug-in needs setting up or this Starboard is past its range."""
    where = pa.folder(data_dir, pid)
    m = manifest or pa._read_kept(os.path.join(where, "manifest.json"), {}) or {}
    st = st if st is not None else pa._read_kept(os.path.join(where, "state.json"), {}) or {}
    values = pa._read_kept(os.path.join(where, "settings.json"), {}) or {}
    state = st.get("state", "installed")
    missing = missing_settings(m, values)
    why = does_not_fit(m)
    if why:
        state = "not-supported"
    elif state != "enabled" and (missing or (m.get("setup_required") and not st.get("set_up"))):
        state = "needs-setup"
    previous = pa._read_kept(os.path.join(where, "previous", "manifest.json"))
    out = {"state": state, "missing": missing, "can_roll_back": bool(previous),
           "previous_version": (previous or {}).get("version")}
    if state in STATES:
        sentence, button, action = STATES[state]
        if state == "not-supported":
            sentence = f"{why} Starboard stopped it and keeps its settings and data. An update may fix it."
        if state == "needs-setup" and missing:
            sentence = f"Fill in {', '.join(missing)}, then turn it on."
        if state == "failed" and st.get("message"):
            sentence = f"{sentence} {st['message'][-160:]}"
        out.update(sentence=sentence, button=button, action=action)
        # A failure soon after an update offers Roll back first (design, change 4).
        if state == "failed" and previous and time.time() - float(st.get("updated_at") or 0) < 600:
            out.update(button=f"Roll back to {previous.get('version')}", action="rollback")
    return out


def does_not_fit(manifest):
    """Why this Starboard cannot run a plug-in, in words, or "" when it can (DASH-603): its `starboard_api` range leaves out
    this Starboard's plug-in API, or it uses something this Starboard no longer has (a manifest field, permission, card type,
    setting type, event or container option). Reads the manifest only; nothing is run."""
    if not isinstance(manifest, dict):
        return ""
    if manifest.get("starboard_api") and not plugins._range_ok(manifest["starboard_api"], plugins.API_VERSION):
        return (f"It was made for Starboard's plug-in API {manifest['starboard_api']}, and this Starboard has "
                f"{plugins.API_VERSION}.")
    from . import plugin_capabilities
    lacking = plugin_capabilities.missing((manifest.get("capabilities") or {}).get("needs") if isinstance(manifest.get("capabilities"), dict) else None)
    if lacking:  # API 1.22: an optional part it cannot work without, which this Starboard does not have
        return f"It needs {', '.join(lacking[:3])}, which this Starboard does not have."
    gone = []
    gone += [f"the manifest field {k}" for k in sorted(set(manifest) - plugins.TOP)]
    gone += [f"the permission {p}" for p in (manifest.get("permissions") or []) if isinstance(p, str) and p not in plugins.PERMISSIONS]
    gone += [f"the {c['type']} card" for c in manifest.get("cards") or [] if isinstance(c, dict) and c.get("type") not in plugins.CARD_TYPES]
    gone += [f"the {c['type']} setting type" for c in manifest.get("settings") or [] if isinstance(c, dict) and c.get("type") not in plugins.SETTING_TYPES]
    gone += [f"the event {e}" for e in (manifest.get("events") or []) if isinstance(e, str) and e not in plugins.EVENTS]
    gone += [f"the container option {k}" for c in manifest.get("containers") or [] if isinstance(c, dict) for k in sorted(set(c) - plugins.CONTAINER)]
    return f"It uses {', '.join(gone[:3])}{' and more' if len(gone) > 3 else ''}, which this Starboard does not have." if gone else ""


def stop_unfit(data_dir, helper=None):
    """Stops every plug-in that is on but that this Starboard cannot run (DASH-603), once, at start-up and after a range check
    fails. Its containers are stopped (never removed), its settings, data and key are kept, and it shows as Needs an update with
    the reason. A stopped container is not started again by Docker, whatever its restart policy says. Returns the names stopped.
    Nothing here runs when every plug-in fits: a look at each manifest already on disk."""
    done = []
    for p in pa.basics(data_dir):
        if p["state"] not in ("enabled", "failed"):
            continue
        m = pa._read_kept(os.path.join(pa.folder(data_dir, p["id"]), "manifest.json"), {})
        why = does_not_fit(m)
        if not why:
            continue
        try:
            pa.disable(data_dir, p["id"], helper=helper)
        except Exception as e:  # noqa: BLE001  (logged; the state still shows it as Needs an update)
            logs.error("plug-ins", f"{p['name']} could not be stopped: {e}", e)
        pa.set_state(data_dir, p["id"], "disabled", f"Stopped: {why}")
        api_v1.audit(data_dir, "plugin_stopped_unfit", plugin=p["id"], reason=why[:200])
        logs.event("warning", "plug-ins", f"{p['name']} was stopped because Starboard cannot run it: {why} Its settings and data are kept.")
        done.append(p["name"])
    return done


def can_enable(data_dir, pid):
    """Refuses Turn on while it needs setting up or is not supported, in the words the page shows."""
    s = status(data_dir, pid)
    if s["state"] in ("needs-setup", "not-supported"):
        raise ValueError(s["sentence"])


def mark_set_up(data_dir, pid):
    """A plug-in with setup_required counts as set up once its settings are saved with nothing required missing."""
    path = os.path.join(pa.folder(data_dir, pid), "state.json")
    st = pa._read(path, {}) or {}
    if not st.get("set_up"):
        st["set_up"] = True
        pa._write(path, st)


def whole_words(text, most=600):
    """A catalogue's What is new summary that never stops mid-word (DASH-474): spaces tidied, at most `most`
    characters. Text that was cut, here or before it reached Starboard (Audio description 1.3.0 ended "a described
    track an"), goes back to its last whole sentence, or else its last whole word, and ends with an ellipsis."""
    import re
    text = " ".join(str(text or "").split())
    cut = len(text) > most
    if cut:
        text = text[:most]
    elif not text or text[-1] in ".!?)…\"'" or not re.search(r"[.!?] ", text):
        return text  # whole, or one short line without a full stop
    ends = [m.start() for m in re.finditer(r"[.!?](?= )", text)]
    if ends and ends[-1] + 1 >= len(text) // 2:
        kept = text[:ends[-1] + 1]
        return (kept[:-1] if kept.endswith(".") else kept) + "…"
    words = text.rsplit(" ", 1)[0] if " " in text else text[:most - 1]
    return words.rstrip(" ,;:(-") + "…"


# Catalogue versions ------------------------------------------------------------------------------------------------

def clean_versions(entry):
    """A catalogue entry's versions, newest first, each {version, starboard_api, manifest, sha256, changelog,
    released}; an entry without versions is one version from its own manifest address."""
    import re
    raw = entry.get("versions") if isinstance(entry.get("versions"), list) else [entry]
    out = []
    for v in raw[:50]:
        if not isinstance(v, dict):
            continue
        address = str(v.get("manifest") or v.get("manifest_url") or "")
        sha = str(v.get("manifest_sha256") or "").lower()
        if not re.match(r"^https://\S{1,400}$", address):
            continue
        out.append({"version": str(v.get("version") or "")[:30], "starboard_api": str(v.get("starboard_api") or "")[:40],
                    "manifest": address, "sha256": sha if re.match(r"^[0-9a-f]{64}$", sha) else "",
                    "capabilities_needed": [str(n)[:40] for n in (v.get("capabilities_needed") if isinstance(v.get("capabilities_needed"), list) else [])[:12]],
                    "changelog": whole_words(v.get("changelog"), 600), "released": str(v.get("released") or "")[:10]})

    def key(v):
        try:
            return tuple(int(x) for x in v["version"].split("-")[0].split("."))
        except ValueError:
            return (0,)
    return sorted(out, key=key, reverse=True)


def best_version(versions):
    """(the newest version this Starboard can run, or None; how many newer were hidden; the API they need)."""
    hidden, needs = 0, ""
    for v in versions:
        from . import plugin_capabilities
        gone = plugin_capabilities.missing(v.get("capabilities_needed"))  # API 1.21: a version that needs a part this Starboard lacks
        if (not v["starboard_api"] or plugins._range_ok(v["starboard_api"], plugins.API_VERSION)) and not gone:
            return v, hidden, needs
        hidden += 1
        needs = needs or (("needs " + ", ".join(gone)) if gone else v["starboard_api"])
    return None, hidden, needs


def updates_known(data_dir):
    """For each added plug-in, a newer version from a catalogue Starboard has already read (nothing is fetched here):
    {id: {version, changelog, manifest, sha256, permissions (what the catalogue says it asks for), released}}."""
    out = {}
    have = {p["id"]: p for p in pa.basics(data_dir)}
    for hit in list(pa._catalogues.values()):
        for e in hit.get("items") or []:
            p = have.get(e["id"])
            v = (e.get("versions") or [None])[0] if e.get("versions") else None
            if p and v and _newer(v["version"], p.get("version") or "0") and (e["id"] not in out or _newer(v["version"], out[e["id"]]["version"])):
                out[e["id"]] = {**{k: v[k] for k in ("version", "changelog", "manifest", "sha256")},
                                "permissions": e.get("permissions") or [], "released": v.get("released", "")}
    from . import plugin_repo_updates  # DASH-939: a plug-in's own GitHub repository, for one no catalogue lists
    for pid, k in plugin_repo_updates.known(data_dir).items():
        out.setdefault(pid, k)
    return out


def _newer(a, b):
    def parts(v):
        try:
            return tuple(int(x) for x in str(v).split("-")[0].split("."))
        except ValueError:
            return (0,)
    return parts(a) > parts(b)


# Update and Roll back --------------------------------------------------------------------------------------------

FILES = ("manifest.json", "settings.json", "compose.yaml", "logo.svg", "logo.png")  # the logo: API 1.14


def _new_key_if_scopes_changed(data_dir, pid, old, new, st):
    if plugins.key_scopes(old) == plugins.key_scopes(new) or not new.get("containers"):
        return st
    if st.get("key_id"):
        api_v1.revoke_key(data_dir, st["key_id"])
    key, item = api_v1.create_key(data_dir, f"Plug-in: {new['name']}"[:60], "read", plugins.key_scopes(new), None)
    pa._write(os.path.join(pa.folder(data_dir, pid), "key"), key)
    return {**st, "key_id": item["id"]}


def new_permissions(old, new):
    """What the new version may do that the installed one may not: shown as New in the update warning."""
    return sorted(set(new.get("permissions") or []) - set(old.get("permissions") or []))


def update(data_dir, pid, manifest, media_dir, helper=None, services=None, dev=False, note=""):
    """Installs a newer (or any other) version over an added plug-in, keeping the one before in previous/ for Roll
    back. Settings stay; new settings get their defaults. An active plug-in is started again on the new version.
    `note`: the catalogue's line about the new version, kept for What is new when the manifest has no changes."""
    where = pa.folder(data_dir, pid)
    old = pa._read(os.path.join(where, "manifest.json"))
    if not old:
        raise LookupError("No plug-in with that id")
    st = pa._read(os.path.join(where, "state.json"), {}) or {}
    if st.get("builtin"):
        raise ValueError("A plug-in built into Starboard updates with Starboard")
    if manifest.get("id") != pid:
        raise ValueError("That manifest is for another plug-in")
    problems = plugins.check(manifest, dev=dev)
    if problems:
        raise ValueError("This version cannot be used: " + "; ".join(problems[:6]))
    prev = os.path.join(where, "previous")
    os.makedirs(prev, mode=0o700, exist_ok=True)
    for name in FILES:
        if os.path.exists(os.path.join(where, name)):
            shutil.copy2(os.path.join(where, name), os.path.join(prev, name))
    values = pa._read(os.path.join(where, "settings.json"), {}) or {}
    # API 1.14 (DASH-424): the new version's migrations move the saved settings first (renamed or removed keys, new
    # defaults). The settings from before are in previous/ with the old version, so Roll back puts them back.
    from . import plugin_update
    values, migrated = plugin_update.migrate(old, manifest, values)
    for s in manifest.get("settings") or []:
        if s.get("key") not in values and "default" in s:
            values[s["key"]] = s["default"]
    st = _new_key_if_scopes_changed(data_dir, pid, old, manifest, st)
    pa._write(os.path.join(where, "manifest.json"), manifest)
    pa._write(os.path.join(where, "settings.json"), values)
    if manifest.get("containers"):
        pa._write(os.path.join(where, "compose.yaml"), plugins.compose(manifest, pa.host_path(data_dir, pid), media_dir,
                                                                           media_user=pa.media_owner(data_dir), extra=pa.base_extra(data_dir, manifest)), 0o644)  # the rest: written by enable()
    was_on = st.get("state") == "enabled"
    st.update(updated_at=time.time(), previous_version=old.get("version"), migrated=migrated)
    st["whats_new"] = _whats_new_mark(st, old.get("version"), manifest.get("version"), note)
    pa._write(os.path.join(where, "state.json"), st)
    api_v1.audit(data_dir, "plugin_updated", plugin=pid, version=manifest.get("version"), previous=old.get("version"),
                 **({"settings_moved": "; ".join(migrated)[:300]} if migrated else {}))
    if was_on:
        try:
            pa.enable(data_dir, pid, helper=helper, services=services)
        except ValueError:
            pass  # enable() recorded failed; the tab offers Roll back first for ten minutes
    return f"{manifest['name']} is now {manifest['version']}; {old.get('version')} is kept for Roll back"


def rollback(data_dir, pid, media_dir, helper=None, services=None):
    """Swaps the current version with the kept one (no download), and starts it again if it was on."""
    where = pa.folder(data_dir, pid)
    prev = os.path.join(where, "previous")
    old = pa._read(os.path.join(prev, "manifest.json"))
    now = pa._read(os.path.join(where, "manifest.json"))
    if not old or not now:
        raise LookupError("There is no earlier version to go back to")
    st = pa._read(os.path.join(where, "state.json"), {}) or {}
    swap = os.path.join(where, ".swap")
    os.makedirs(swap, mode=0o700, exist_ok=True)
    for name in FILES:
        here, kept = os.path.join(where, name), os.path.join(prev, name)
        if os.path.exists(here):
            shutil.move(here, os.path.join(swap, name))
        if os.path.exists(kept):
            shutil.move(kept, here)
        if os.path.exists(os.path.join(swap, name)):
            shutil.move(os.path.join(swap, name), kept)
    os.rmdir(swap)
    st = _new_key_if_scopes_changed(data_dir, pid, now, old, st)
    was_on = st.get("state") in ("enabled", "failed")
    st.update(updated_at=0, previous_version=now.get("version"), message="", migrated=[])
    st["whats_new"] = _whats_new_mark(st, now.get("version"), old.get("version"), "")
    pa._write(os.path.join(where, "state.json"), st)
    api_v1.audit(data_dir, "plugin_rolled_back", plugin=pid, version=old.get("version"), previous=now.get("version"))
    if was_on and old.get("containers"):
        try:
            pa.enable(data_dir, pid, helper=helper, services=services)
        except ValueError:
            pass
    return f"{old.get('name', pid)} is back on {old.get('version')}; {now.get('version')} is kept in case you want it again"


# What is new (DASH-393) --------------------------------------------------------------------------------------------
# After an update, a Roll back or an update from an address, the plug-in's State says what changed until someone
# chooses Got it. The words come from the manifest's own changes (API 1.10), so nothing is fetched; a plug-in without
# them shows the catalogue's line, or says its maker did not list them. Starboard has one account, so the mark is
# kept on the server in the plug-in's state.json and is the same on every device.

def _whats_new_mark(st, came_from, went_to, note):
    """The mark kept until Got it. Two changes before anyone looked keep the first version, so nothing is skipped."""
    before = st.get("whats_new") if isinstance(st.get("whats_new"), dict) else {}
    start = before.get("from") or came_from
    if start == went_to:  # back where they started: nothing changed for them
        return None
    return {"from": start, "to": went_to, "note": str(note or "")[:600], "at": time.time()}


def _key(version):
    try:
        return tuple(int(x) for x in str(version).split("-")[0].split("."))
    except ValueError:
        return (0,)


def whats_new(data_dir, pid, manifest=None, st=None):
    """{kind, from, to, versions, note} while there is something not yet seen, else None. kind is "newer" after
    going up a version and "older" after going back; versions are the changes between the two, newest first, each
    {version, date, sections: [{type, items: [parts]}]} in the parts the page builds as text."""
    from . import plugin_update
    where = pa.folder(data_dir, pid)
    st = st if st is not None else pa._read_kept(os.path.join(where, "state.json"), {}) or {}
    mark = st.get("whats_new")
    if not isinstance(mark, dict) or not mark.get("to"):
        return None
    m = manifest or pa._read_kept(os.path.join(where, "manifest.json"), {}) or {}
    newer = _newer(mark["to"], mark.get("from") or "0")
    low, high = (mark.get("from"), mark["to"]) if newer else (mark["to"], mark.get("from"))
    # Going back, the words are in the version left behind, kept in previous/ (or the current one, which may list it).
    source = m if newer else (pa._read_kept(os.path.join(where, "previous", "manifest.json"), {}) or m)
    versions = plugin_update.changes_between(source, low, high)  # the same words the update warning showed before
    return {"kind": "newer" if newer else "older", "from": mark.get("from"), "to": mark["to"],
            "versions": versions, "note": mark.get("note", "")}


def whats_new_seen(data_dir, pid):
    """Got it: the mark goes, so What is new is not shown again on any device."""
    path = os.path.join(pa.folder(data_dir, pid), "state.json")
    st = pa._read(path, {}) or {}
    if st.pop("whats_new", None) is not None:
        pa._write(path, st)


# Events -------------------------------------------------------------------------------------------------------

_data_dir = None


def listen(data_dir):
    """Called once at start: from then on, events go to the plug-ins that asked for them."""
    global _data_dir
    _data_dir = data_dir


def emit(event, data=None):
    """Sends one event to every active plug-in that listed it: a POST of {event, at, data} to /events on its main
    container, 3 seconds, one retry, in the background. Nothing is kept or queued. The API's event stream hears it
    too (DASH-274, /api/v1/events)."""
    from . import api_v1
    api_v1.publish(event, data)
    if not _data_dir or event not in plugins.EVENTS:
        return 0
    from . import plugin_cards
    sent = 0
    for p in pa.basics(_data_dir):
        if p["state"] != "enabled":
            continue
        m = pa._read(os.path.join(pa.folder(_data_dir, p["id"]), "manifest.json"), {}) or {}
        if event not in (m.get("events") or []) or not m.get("containers"):
            continue
        main = m["containers"][0]
        body = json.dumps({"event": event, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "data": data or {}}).encode()

        def send(pid=p["id"], main=main, body=body):
            url = f"http://{plugin_cards._host(pid, main)}:{int(main.get('port') or 80)}/events"
            for _ in range(2):
                try:
                    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json", "User-Agent": "Starboard"})
                    with tls.opener().open(req, timeout=3):  # the plug-in's own container  # nosec B310
                        return
                except OSError:
                    time.sleep(1)
        threading.Thread(target=send, name=f"event-{p['id']}", daemon=True).start()
        sent += 1
    return sent


# Starboard learns of these by checking. The last four came in API 1.11 (DASH-401), for a notifications plug-in.
POLLED = ("item.added", "download.finished", "playback.started", "request.available", "download.failed", "disk.nearly_full",
          "update.available", "disk.changed")
REQUEST_READY = ("Available", "Completed")  # Reelix's and Seerr's words for a request that can be watched now


def listened(data_dir):
    """The events active plug-ins asked for."""
    out = set()
    for p in pa.basics(data_dir):
        if p["state"] == "enabled":
            out |= set((pa._read(os.path.join(pa.folder(data_dir, p["id"]), "manifest.json"), {}) or {}).get("events") or [])
    return out


class EventWatch:
    """New items in Jellyfin, finished downloads and playback starting, found by comparing one check with the last,
    using the same cached checks the pages use. The first check only sets the starting point, so nothing old is sent."""

    def __init__(self):
        self.seen = {}

    def check(self, wanted, app_services, send=None, disks=None, limit=90, updates=None, pool_job=None):
        """`disks` gives [{label, used, total, free}] and `updates` gives [{app, current, latest}] (API 1.11): both read
        what Starboard already knows, so nothing extra is fetched for them."""
        from . import services
        send = send or emit
        sent = 0
        if wanted & {"item.added", "playback.started"}:
            jf = services.cached("jellyfin", 20, lambda: services.jellyfin(app_services))
            if jf.get("configured") is not False:
                added = {f"{a.get('type')}|{a.get('series')}|{a.get('title')}|{a.get('when')}": a for a in jf.get("added") or []}
                playing = {f"{x.get('user')}|{x.get('device')}|{x.get('title')}": x for x in jf.get("playing") or []}
                for name, now, fields in (("item.added", added, ("title", "series", "type", "year")),
                                          ("playback.started", playing, ("title", "series", "type", "user", "client"))):
                    before = self.seen.get(name)
                    if before is not None and name in wanted:
                        for key in now.keys() - before:
                            sent += send(name, {k: now[key].get(k) for k in fields}) or 0
                    self.seen[name] = set(now)
        if "download.finished" in wanted:
            q = services.cached("queue", 10, lambda: services.queue(app_services))
            done = {f"{i.get('service_name')}|{i.get('title')}": i for i in q.get("items") or [] if float(i.get("progress") or 0) >= 100}
            before = self.seen.get("download.finished")
            if before is not None:
                for key in done.keys() - before:
                    sent += send("download.finished", {"title": done[key].get("title"), "app": done[key].get("service_name")}) or 0
            self.seen["download.finished"] = set(done)
        sent += self._more(wanted, app_services, send, disks, limit, updates)
        sent += self._pool(wanted, send, pool_job)
        return sent

    def _pool(self, wanted, send, pool_job):
        """disk.changed (API 1.16, issue #187): a pool job the root helper finished since the last check, read from the
        job record only the helper writes, so a job asked for without Starboard's page is reported too."""
        if "disk.changed" not in wanted or not pool_job:
            return 0
        try:
            j = pool_job() or {}
        except Exception:  # noqa: BLE001  no pool helper, or its status cannot be read: nothing to say this time
            return 0
        done = {f"{j.get('id')}|{j.get('finished')}": j} if j.get("id") and j.get("finished") else {}
        sent = 0
        for _key in self._new("disk.changed", done):
            erased = [x for x in j.get("erased") or [] if x]
            words = {"add": "added to the pool", "remove": "taken out of the pool", "balance": "balanced"}.get(j.get("action"), "changed")
            logs.event("warning" if erased else "info", "pool",
                       f"Pool job {j.get('state')}: {j.get('drive') or 'the pool'} {words}" + (f"; erased {', '.join(erased)}" if erased else ""))
            sent += send("disk.changed", {"action": j.get("action"), "state": j.get("state"), "disk": j.get("drive") or "",
                                          "erased": erased, "result": str(j.get("result") or "")[:300]}) or 0
        return sent

    def _new(self, name, now):
        """The keys in `now` that were not there at the last check; none on the first check, which sets the start."""
        before = self.seen.get(name)
        self.seen[name] = set(now)
        return [] if before is None else [k for k in now if k not in before]

    def _more(self, wanted, app_services, send, disks, limit, updates):
        """The API 1.11 events (DASH-401): a request that became ready, a download that stopped with a problem, a disk
        that went past the limit (said again only after it drops 2 points below), and an update that appeared."""
        from . import services
        sent = 0
        if "request.available" in wanted:
            try:  # the page's own cached check; Reelix or Seerr not answering skips this one check only
                req = services.cached("requests-False", 20, lambda: services.requests(app_services))
            except Exception:  # noqa: BLE001
                req = {"items": None}
            ready = {f"{r.get('id')}|{r.get('title')}": r for r in req.get("items") or []
                     if r.get("status") in REQUEST_READY or r.get("media") == "Available"}
            for key in (self._new("request.available", ready) if req.get("configured") and req.get("items") is not None else []):
                r = ready[key]
                sent += send("request.available", {"title": r.get("title"), "year": r.get("year") or "", "kind": r.get("kind"),
                                                   "by": r.get("by") or ""}) or 0
        if "download.failed" in wanted:
            q = services.cached("queue", 10, lambda: services.queue(app_services))
            bad = {f"{i.get('service_name')}|{i.get('title')}": i for i in q.get("items") or [] if i.get("problem")}
            for key in self._new("download.failed", bad):
                i = bad[key]
                sent += send("download.failed", {"title": i.get("title"), "app": i.get("service_name"),
                                                 "reason": " ".join(str(m) for m in i.get("messages") or [])[:300]}) or 0
        if "disk.nearly_full" in wanted and disks:
            full = self.seen.setdefault("disk.full", set())
            first = "disk.nearly_full" not in self.seen
            self.seen["disk.nearly_full"] = True
            for d in disks() or []:
                if d.get("missing") or not d.get("total"):
                    continue
                pct = round(d["used"] / d["total"] * 100)
                if pct >= limit and d["label"] not in full:
                    full.add(d["label"])
                    if not first:
                        sent += send("disk.nearly_full", {"disk": d["label"], "percent": pct, "free": d.get("free")}) or 0
                elif pct < limit - 2:
                    full.discard(d["label"])
        if "update.available" in wanted and updates:
            found = {f"{u.get('app')}|{u.get('latest')}": u for u in updates() or [] if u.get("latest")}
            for key in self._new("update.available", found):
                u = found[key]
                sent += send("update.available", {"app": u.get("app"), "current": u.get("current") or "", "latest": u.get("latest")}) or 0
        return sent


def _pool_job():
    """The pool helper's last job record (disk.changed), or None where there is no pool helper."""
    from . import pool
    st = pool.status()
    return st.get("job") if st.get("set_up") else None


# Jobs ---------------------------------------------------------------------------------------------------------

def _jobs_file(data_dir):
    return os.path.join(pa.root(data_dir), "jobs.json")


def jobs(data_dir):
    """Every job from every added plug-in, for System, Jobs: [{plugin, id, title, when, enabled, last...}]."""
    last = pa._read_kept(_jobs_file(data_dir), {}) or {}
    out = []
    for p in pa.basics(data_dir):
        m = pa._read_kept(os.path.join(pa.folder(data_dir, p["id"]), "manifest.json"), {}) or {}
        for j in m.get("jobs") or []:
            key = f"{p['id']}/{j['id']}"
            when = (f"Daily at {j['daily']}" if "daily" in j else f"Every {j['every_hours']} hours" if "every_hours" in j
                    else plugins.schedule_words(schedule_of(data_dir, p["id"], m, j)) if "schedule" in j else "Each time it starts")
            if "schedule" in j:  # API 1.14: when it runs next, and where to change it
                sched = schedule_of(data_dir, p["id"], m, j)
                when = (f"{when}, next {next_slot(sched, dt.datetime.now()).strftime('%A %-d %B at %H:%M')}" if sched
                        else "Not scheduled yet: choose when in its settings")
            if j.get("quiet_hours"):
                when += ", in quiet hours"
            out.append({"key": key, "plugin": p["id"], "job": j["id"], "title": f"{p['name']}: {j['label']}", "when": when,
                        "enabled": p["state"] == "enabled", **{k: (last.get(key) or {}).get(k) for k in ("started", "finished", "status", "summary")}})
        tasks = [a for a in m.get("actions") or [] if isinstance(a, dict) and a.get("task") is True]
        if tasks:  # API 1.32 (DASH-859): a task's last result, from Starboard's memory; it starts from the plug-in's page
            from . import plugin_tasks
            results = plugin_tasks.last(p["id"])
            for i, a in enumerate(tasks):
                aid = a.get("id") or str(i)
                r = results.get(aid) or {}
                out.append({"key": f"{p['id']}/task/{aid}", "plugin": p["id"], "job": aid, "task": True,
                            "title": f"{p['name']}: {a.get('label', '')}", "when": "When you start it on its page",
                            "enabled": p["state"] == "enabled", "started": None, "finished": r.get("ended"),
                            "status": None if not r else "done" if r.get("ok") else "failed", "summary": r.get("said") or None})
    return out


def _record(data_dir, key, **values):
    with _jobs_lock:
        data = pa._read(_jobs_file(data_dir), {}) or {}
        data.setdefault(key, {}).update(values)
        pa._write(_jobs_file(data_dir), data)


_jobs_lock = threading.Lock()
_running = set()


def run_job(data_dir, pid, jid, helper=None):
    """Runs one job now: starts a when-needed container first and stops it after; the job's time limit applies."""
    from . import plugin_cards
    m = pa._read(os.path.join(pa.folder(data_dir, pid), "manifest.json"), {}) or {}
    job = next((j for j in m.get("jobs") or [] if j.get("id") == jid), None)
    if not job or not m.get("containers"):
        raise LookupError("No such job")
    key = f"{pid}/{jid}"
    with _jobs_lock:
        if key in _running:
            return "It is already running"
        _running.add(key)
    main = m["containers"][0]
    _record(data_dir, key, started=time.time(), status="running", summary="")
    try:
        # A resting when_needed container is started by _host, and rests again once idle (DASH-357, plugin_watch).
        url = f"http://{plugin_cards._host(pid, main)}:{int(main.get('port') or 80)}{job['path']}"
        req = urllib.request.Request(url, data=b"", method="POST", headers={"Accept": "application/json", "User-Agent": "Starboard"})
        with tls.opener().open(req, timeout=60 * int(job.get("time_limit_minutes") or 10)) as r:  # its own container  # nosec B310
            raw = r.read(plugin_cards.MAX_BYTES)
        said = (json.loads(raw) or {}).get("said") if raw[:1] == b"{" else ""
        summary = plugin_cards._text(said or "Done", 160)
        _record(data_dir, key, finished=time.time(), status="done", summary=summary)
        return summary
    except urllib.error.HTTPError as e:
        # The plug-in's own words, not only the status line (DASH-448): its helper answers {"error": "..."}.
        why = answer_error(e)
        _record(data_dir, key, finished=time.time(), status="failed", summary=why[:200])
        logs.event("warning", "plug-ins", f"Job {key} failed: {why}")
        return f"It failed: {why}"
    except (OSError, ValueError) as e:
        _record(data_dir, key, finished=time.time(), status="failed", summary=str(e)[:200])
        logs.event("warning", "plug-ins", f"Job {key} failed: {e}")
        return f"It failed: {e}"
    finally:
        with _jobs_lock:
            _running.discard(key)


def answer_error(e):
    """A failed answer from a plug-in in words: the "error" (or "said") its answer gives, then the status line, so
    "HTTP Error 403: Forbidden (the plug-in answered 502: Bad Gateway)" rather than the status line alone (DASH-448)."""
    from . import plugin_cards
    try:
        raw = e.read(plugin_cards.MAX_BYTES) or b""
        body = json.loads(raw) if raw[:1] == b"{" else {}
    except (OSError, ValueError):
        body = {}
    said = body.get("error") or body.get("said") if isinstance(body, dict) else ""
    said = plugin_cards._text(said, 160) if isinstance(said, str) else ""
    line = f"{e.code}: {e.reason}" if e.reason else str(e.code)
    return f"{said} (the plug-in answered {line})" if said else str(e)


def last_failure(data_dir, pid):
    """{job label: why} for this plug-in's jobs whose last run failed, for Settings, Plug-ins (DASH-448)."""
    last = pa._read_kept(_jobs_file(data_dir), {}) or {}
    return {jid: (v.get("summary") or "") for k, v in last.items() if isinstance(v, dict) and v.get("status") == "failed"
            for p, _, jid in [k.partition("/")] if p == pid}


def _in_quiet_hours(cfg, now):
    hours = (cfg.data.get("download_hours") if cfg else None) or {}
    start, end = (int(hours.get("start", 1)), int(hours.get("end", 6))) if hours.get("enabled") else (1, 6)
    h = now.hour
    return start <= h < end if start < end else (h >= start or h < end)


def schedule_of(data_dir, pid, manifest, job):
    """A schedule job's schedule (API 1.14): the setting it names, as saved, else that setting's default; None when
    neither is usable, and then the job does not run on its own (Run now still works)."""
    key = job.get("schedule")
    spec = next((s for s in manifest.get("settings") or [] if isinstance(s, dict) and s.get("key") == key and s.get("type") == "schedule"), None)
    if not spec:
        return None
    values = pa._read_kept(os.path.join(pa.folder(data_dir, pid), "settings.json"), {}) or {}
    for value in (values.get(key), spec.get("default")):
        if value is not None and not plugins.schedule_problem(value):
            return value
    return None


def last_slot(schedule, now):
    """The latest time at or before `now` the schedule names (API 1.14), as a datetime. A monthly date the month does
    not have (the 31st in April, the 30th in February) is that month's last day."""
    import calendar
    hh, mm = (int(x) for x in schedule["time"].split(":"))
    at = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if schedule["every"] == "day":
        return at if at <= now else at - dt.timedelta(days=1)
    if schedule["every"] == "week":
        back = (now.weekday() - plugins.WEEKDAYS.index(schedule["day"])) % 7
        at -= dt.timedelta(days=back)
        return at if at <= now else at - dt.timedelta(days=7)
    year, month = now.year, now.month
    for _ in range(2):
        day = min(int(schedule["date"]), calendar.monthrange(year, month)[1])
        at = now.replace(year=year, month=month, day=day, hour=hh, minute=mm, second=0, microsecond=0)
        if at <= now:
            return at
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    return at


def next_slot(schedule, now):
    """The next time after `now` the schedule names (API 1.14), for System, Jobs."""
    import calendar
    hh, mm = (int(x) for x in schedule["time"].split(":"))
    if schedule["every"] in ("day", "week"):
        step = dt.timedelta(days=1 if schedule["every"] == "day" else 7)
        return last_slot(schedule, now) + step
    year, month = now.year, now.month
    for _ in range(2):
        day = min(int(schedule["date"]), calendar.monthrange(year, month)[1])
        at = now.replace(year=year, month=month, day=day, hour=hh, minute=mm, second=0, microsecond=0)
        if at > now:
            return at
        year, month = (year, month + 1) if month < 12 else (year + 1, 1)
    return at


def due(job, last, now, started_at, schedule=None):
    """True when a job should run now. `last` is its last start (epoch), `started_at` when Starboard started.
    `schedule`: a schedule job's schedule from its settings (API 1.14)."""
    if "schedule" in job:
        if not schedule:
            return False
        slot = last_slot(schedule, now)
        # Within six hours of its time, so a computer that was off at 03:30 does not run it in the afternoon.
        return (last or 0) < slot.timestamp() and (now - slot) <= dt.timedelta(hours=6)
    if "at_start" in job:
        return (last or 0) < started_at
    if "every_hours" in job:
        return now.timestamp() - (last or 0) >= job["every_hours"] * 3600
    hh, mm = (int(x) for x in job["daily"].split(":"))
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    return now >= target and (last or 0) < target.timestamp()


class Clock:
    """Starboard's one clock for plug-in jobs: a thread that runs only while an active plug-in has a job, wakes each
    five minutes, and runs what is due (a daily job within five minutes of its time)."""

    def __init__(self, data_dir, cfg=None):
        self.data_dir, self.cfg = data_dir, cfg
        self.started_at = time.time()
        self.thread = None
        self.wake = threading.Event()
        self.events = EventWatch()
        self._manifests = {}
        self.app = None  # set by the server: its disks and what it knows of updates, for the API 1.11 events
        power_hold.on_change(self.wake.set)  # DASH-572: a hold starting or ending is looked at at once

    def _active_jobs(self):
        out = []
        self._manifests = {}
        for p in pa.basics(self.data_dir):
            if p["state"] == "enabled":
                m = pa._read(os.path.join(pa.folder(self.data_dir, p["id"]), "manifest.json"), {}) or {}
                self._manifests[p["id"]] = m
                out += [(p["id"], j) for j in m.get("jobs") or []]
        return out

    def _hooks(self):
        """What the disk and update events read (API 1.11): the disks Starboard shows, and updates it already knows of
        from its own release check (at most every 6 hours), the last app check and the catalogues it has read."""
        app = self.app
        if app is None:
            return {}
        from . import sysinfo

        def updates():
            from . import containers
            from .server import newer
            out = []
            latest = app.latest_release() if hasattr(app, "latest_release") else None
            if latest and newer(latest, getattr(app, "version", "")):
                out.append({"app": "Starboard", "current": app.version, "latest": latest.lstrip("v")})
            for name, c in (containers._state.get("check") or {}).items():
                if c.get("update") and c.get("latest"):
                    out.append({"app": name, "current": "", "latest": c["latest"]})
            names = {p["id"]: p for p in pa.basics(self.data_dir)}
            for pid, u in updates_known(self.data_dir).items():
                p = names.get(pid) or {}
                out.append({"app": p.get("name") or pid, "current": p.get("version") or "", "latest": u["version"]})
            return out

        alerts = ((self.cfg.data.get("watch") or {}).get("alerts") or {}) if self.cfg is not None else {}
        return {"disks": lambda: sysinfo.snapshot(app.disks).get("disks") or [] if getattr(app, "disks", None) else [],
                "limit": int(alerts.get("disk_full") or 90), "updates": updates, "pool_job": _pool_job}

    def _needed(self):
        """Jobs due, and the polled events wanted: by active plug-ins, or all of them while an API event stream is open."""
        from . import api_v1
        return self._active_jobs(), (listened(self.data_dir) | (set(POLLED) if api_v1.streams_open() else set())) & set(POLLED)

    def _loop(self):
        while True:
            todo, polled = self._needed()
            if not todo and not polled:
                self.thread = None
                return
            if polled and self.cfg is not None:
                try:
                    self.events.check(polled, self.cfg.data.get("services") or [], **self._hooks())
                except Exception as e:  # noqa: BLE001 - an app that does not answer never stops the clock
                    logs.event("warning", "plug-ins", f"Events not checked: {e}")
            last = pa._read(_jobs_file(self.data_dir), {}) or {}
            now = dt.datetime.now()
            for pid, job in todo:
                if job.get("quiet_hours") and not _in_quiet_hours(self.cfg, now):
                    continue
                if power_hold.held(exempt=pid if "power:hold" in ((self._manifests.get(pid) or {}).get("permissions") or []) else None):
                    continue  # DASH-572: on battery; the job is due still, so it runs at the first look after the hold ends
                sched = schedule_of(self.data_dir, pid, self._manifests.get(pid) or {}, job) if "schedule" in job else None
                if due(job, (last.get(f"{pid}/{job['id']}") or {}).get("started"), now, self.started_at, sched):
                    run_job(self.data_dir, pid, job["id"])
            self.wake.wait(power_hold.CHECK_EVERY if power_hold.held() else 300)
            self.wake.clear()

    def ensure(self):
        if self.thread and self.thread.is_alive():
            self.wake.set()
            return
        if any(self._needed()):
            self.thread = threading.Thread(target=self._loop, name="plugin-jobs", daemon=True)
            self.thread.start()
