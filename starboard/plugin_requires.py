"""A plug-in that needs another plug-in (API 1.41, DASH-997).

The manifest's `needs_plugins` (API 1.21) lists plug-in ids. From 1.41 an entry may also carry a version range after the id,
written as in a catalogue's `starboard_api`: "radio" or "radio >=0.3.0" or "radio >=0.3.0 <1.0.0". `needs` still names built-in
apps such as jellyfin and is not touched.

This module only decides; it changes nothing. The routes in server.py and update_runs.py act on what it says:
- plan(): before an install, which required plug-ins to install first (from the catalogue), or why that cannot be done;
- removal_blockers(): the added plug-ins that need the one being removed;
- update_problems(): whether an update keeps every requirement true, both for the plug-in itself and for those that need it.
Every sentence it returns is for a person: plain words, the plug-in named, no codes."""
import os
import re

from . import plugins


def split(entry):
    """("radio", ">=0.3.0") from "radio >=0.3.0"; the range is "" for a bare id."""
    parts = str(entry or "").split(None, 1)
    return (parts[0] if parts else "", parts[1].strip() if len(parts) > 1 else "")


def needs_of(manifest):
    """[(id, range)] a manifest needs, in order, each id once."""
    seen, out = set(), []
    for e in (manifest or {}).get("needs_plugins") or []:
        pid, rng = split(e)
        if pid and pid not in seen:
            seen.add(pid)
            out.append((pid, rng))
    return out


def check_entry(entry):
    """A sentence when one needs_plugins entry is not an id with an optional version range, else ""."""
    if not isinstance(entry, str):
        return "needs_plugins must list plug-in ids, each with an optional version range such as radio >=0.3.0 (API 1.41)"
    pid, rng = split(entry)
    if not re.match(plugins.ID, pid):
        return "needs_plugins must list plug-in ids, each with an optional version range such as radio >=0.3.0 (API 1.41)"
    if rng and not all(re.match(r"^(>=|<=|>|<|=)?\d+(?:\.\d+){0,2}$", c) for c in rng.split()):
        return f"The version range for {pid} in needs_plugins must be like >=0.3.0 or >=0.3.0 <1.0.0"
    return ""


def fits(version, rng):
    """True when `version` is inside `rng` ("" means any version)."""
    if not rng:
        return True
    if not re.match(plugins.SEMVER, str(version or "")):
        return False
    return plugins._range_ok(rng, str(version))


def words_for_range(rng):
    """"version 0.3.0 or newer" for >=0.3.0; the range itself when it is more than that."""
    m = re.match(r"^>=(\d+(?:\.\d+){0,2})$", rng or "")
    if m:
        return f"version {m.group(1)} or newer"
    return f"a version in the range {rng}" if rng else "any version"


def _name(pid, names):
    return names.get(pid) or pid


def plan(manifest, installed, catalogue, fetch=None, names=None):
    """What installing `manifest` needs first.

    installed: {id: {"version": ..., "name": ...}} for every added plug-in, on or off.
    catalogue: {id: {"version", "name", "manifest", "sha256"}}, the newest fitting version of each listed plug-in.
    fetch(id): the real manifest of that catalogue entry (checked by its SHA-256), so a required plug-in's own requirements are
      followed too; a cycle shows as soon as the chain meets a plug-in already on it. Without it only the first level is checked.
    Returns {"install": [{id, name, version, range}] in the order to install them, "have": [{id, name, version, range}] already
    here and fine, "problems": [sentence]}. `install` is empty when there are problems."""
    names = dict(names or {})
    install, have, problems = [], [], []
    on_path = [manifest.get("id")]

    def walk(m, chain):
        who = m.get("name") or _name(m.get("id"), names)
        for pid, rng in needs_of(m):
            label = names.get(pid) or (catalogue.get(pid) or {}).get("name") or (installed.get(pid) or {}).get("name") or pid
            if pid in chain:
                loop = " needs ".join(_name(c, names) for c in chain[chain.index(pid):] + [pid])
                problems.append(f"These plug-ins need each other in a circle ({loop}), so none of them can be installed first")
                continue
            here = installed.get(pid)
            if here:
                if fits(here.get("version"), rng):
                    have.append({"id": pid, "name": label, "version": here.get("version"), "range": rng})
                else:
                    problems.append(f"{who} needs {label} {words_for_range(rng)}, and {label} {here.get('version')} is added. "
                                    f"Update {label} first")
                continue
            listed = catalogue.get(pid)
            if not listed or not listed.get("manifest"):
                problems.append(f"{who} needs {label}, which is not added and is not in any catalogue you have. "
                                f"Add {label} first, from its own address or a zip file")
                continue
            if not fits(listed.get("version"), rng):
                problems.append(f"{who} needs {label} {words_for_range(rng)}, and the newest {label} in the catalogue is "
                                f"{listed.get('version') or 'unknown'}")
                continue
            if any(i["id"] == pid for i in install):
                continue
            sub = {"id": pid, "name": label}
            if fetch:
                try:
                    sub = fetch(pid) or sub
                except (ValueError, OSError, LookupError):
                    problems.append(f"{label} could not be read from the catalogue just now, so {who} cannot be installed. Try again later")
                    continue
                if not fits(sub.get("version"), rng):
                    problems.append(f"{who} needs {label} {words_for_range(rng)}, and the newest {label} in the catalogue is "
                                    f"{sub.get('version') or 'unknown'}")
                    continue
            walk(sub, chain + [pid])
            if not any(i["id"] == pid for i in install):
                install.append({"id": pid, "name": label, "version": listed.get("version"), "range": rng})

    walk(manifest, on_path)
    return {"install": [] if problems else install, "have": have, "problems": problems}


def sentence(plan_):
    """The line the confirm step shows: "This plug-in needs Radio. It will be installed too."; "" when nothing is added."""
    ins = plan_.get("install") or []
    if not ins:
        return ""
    names = [i["name"] for i in ins]
    listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return f"This plug-in needs {listed}. {'It' if len(names) == 1 else 'They'} will be installed too, first."


def removal_blockers(data_dir, pid, read_manifest, basics):
    """The added plug-ins (on or off) that need `pid`: [{id, name}]. `read_manifest(id)` gives an added plug-in's manifest."""
    out = []
    for p in basics:
        if p["id"] == pid:
            continue
        if any(n == pid for n, _ in needs_of(read_manifest(p["id"]) or {})):
            out.append({"id": p["id"], "name": p.get("name") or p["id"]})
    return out


def removal_words(name, blockers):
    names = [b["name"] for b in blockers]
    if len(names) == 1:
        return f"{names[0]} needs {name}, so {name} cannot be removed. Remove {names[0]} first."
    listed = ", ".join(names[:-1]) + " and " + names[-1]
    return f"{listed} need {name}, so {name} cannot be removed. Remove them first."


def update_problems(new_manifest, installed, read_manifest, basics):
    """Sentences for what an update of `new_manifest` would break: the plug-ins it now needs and does not find, and the plug-ins that
    need it and do not accept its new version. [] when every requirement still holds."""
    out = []
    pid, version, me = new_manifest.get("id"), new_manifest.get("version"), new_manifest.get("name") or new_manifest.get("id")
    for dep, rng in needs_of(new_manifest):
        here = installed.get(dep)
        label = (here or {}).get("name") or dep
        if dep == pid:
            continue
        if not here:
            out.append(f"{me} {version} needs {label}, which is not added. Add {label} first")
        elif not fits(here.get("version"), rng):
            out.append(f"{me} {version} needs {label} {words_for_range(rng)}, and {label} {here.get('version')} is added. Update {label} first")
    for p in basics:
        if p["id"] == pid:
            continue
        for dep, rng in needs_of(read_manifest(p["id"]) or {}):
            if dep == pid and not fits(version, rng):
                out.append(f"{p.get('name') or p['id']} needs {me} {words_for_range(rng)}, so {me} cannot go to {version}")
    return out
