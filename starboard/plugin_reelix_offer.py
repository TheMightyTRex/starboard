"""A plug-in offers to add itself to Reelix (plug-in API 1.31, DASH-786).

A plug-in such as Soulseek is a download app, and may also be a site to search, for Reelix. Before this, its page only
listed the values to type into Reelix. Now it may offer them, and Starboard adds them to Reelix, but only:

- for a plug-in that asked for the permission `reelix:offer` (said in its install warning) and names `reelix_offer` in
  its manifest, and that is turned on
- as a download app (`downloadclients`) or a site to search (`indexers`), never any other part of Reelix
- after the person has read, in a slide-out, exactly what will be added (each field and value; a secret is said to be
  there but never shown) and has given Reelix's admin password, through the same admin gate as Reelix's settings in
  Starboard (reelix_admin.Visit): signed in for this one change and signed out after, nothing kept
- when the offer is still the one that was shown: the browser sends back a fingerprint of what it showed, Starboard asks
  the plug-in again and compares, so neither the browser nor a plug-in that changes its answer in between can add
  anything the person did not read
- with only the fields Reelix's own schema names, each as the kind of value it gives (reelix_admin.provider_body)
- never twice: one that Reelix already has by the same kind and name is left as it is

After adding, Starboard reads each one back from Reelix and shows what Reelix now has. Nothing runs at rest.

    "permissions": ["reelix:offer", ...],
    "reelix_offer": {"path": "/reelix-offer"}

The plug-in answers POST {path} with {"items": [{"kind": "downloadclients", "implementation": "Slskd",
"name": "Soulseek", "fields": {"host": "...", "port": 5030, "apiKey": "..."}}]}.
"""
import hashlib
import json
import re

from . import plugins_admin

KINDS = {"downloadclients": "Download app", "indexers": "Site to search"}
PATH = re.compile(r"^/[A-Za-z0-9/_.-]{0,80}$")
IMPL = re.compile(r"^[A-Za-z0-9._ -]{1,60}$")
FIELD = re.compile(r"^[A-Za-z][A-Za-z0-9_.]{0,59}$")
SECRET = re.compile(r"(?i)(key|password|passwd|secret|token|cookie|passphrase)")
MAX_ITEMS, MAX_FIELDS = 4, 30


def problems(spec):
    if not isinstance(spec, dict) or set(spec) - {"path"} or not isinstance(spec.get("path"), str) or not PATH.match(spec["path"]):
        return ["reelix_offer must be an object with path, the address in its container Starboard asks, such as /reelix-offer (API 1.31)"]
    return []


def _manifest(data_dir, pid):
    import os
    m = plugins_admin._read_kept(os.path.join(plugins_admin.folder(data_dir, pid), "manifest.json")) or {}
    st = plugins_admin._read_kept(os.path.join(plugins_admin.folder(data_dir, pid), "state.json"), {}) or {}
    if not m or "reelix:offer" not in (m.get("permissions") or []) or not isinstance(m.get("reelix_offer"), dict) or not m.get("containers"):
        raise LookupError("That plug-in does not offer to add itself to Reelix")
    if st.get("state") != "enabled":
        raise ValueError(f"Turn on {m.get('name', pid)} first")
    return m


def _value(v):
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, list):
        return [x if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x)[:200] for x in v[:50]]
    return str(v)[:2000]


def clean(answer):
    """The plug-in's offer, kept to what is allowed. ValueError when nothing in it can be offered."""
    items = (answer or {}).get("items") if isinstance(answer, dict) else None
    out = []
    for it in items if isinstance(items, list) else []:
        if not isinstance(it, dict) or it.get("kind") not in KINDS or not IMPL.match(str(it.get("implementation") or "")):
            continue
        name = str(it.get("name") or "").strip()[:100]
        fields = it.get("fields") if isinstance(it.get("fields"), dict) else {}
        out.append({"kind": it["kind"], "implementation": str(it["implementation"]), "name": name or str(it["implementation"]),
                    "fields": {k: _value(v) for k, v in list(fields.items())[:MAX_FIELDS] if isinstance(k, str) and FIELD.match(k)}})
        if len(out) == MAX_ITEMS:
            break
    if not out:
        raise ValueError("The plug-in offered nothing Starboard can add to Reelix")
    return out


def fingerprint(items):
    return hashlib.sha256(json.dumps(items, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def shown(items):
    """What the person reads: each field and value, with a secret said to be there but never shown."""
    def say(k, v):
        if SECRET.search(k) and v not in (None, ""):
            return "Set by the plug-in (hidden)"
        if isinstance(v, bool):
            return "Yes" if v else "No"
        if isinstance(v, list):
            return ", ".join(str(x) for x in v) or "None"
        return "Empty" if v in (None, "") else str(v)
    return [{"kind": it["kind"], "kind_words": KINDS[it["kind"]], "implementation": it["implementation"], "name": it["name"],
             "fields": [{"name": k, "value": say(k, v)} for k, v in it["fields"].items()]} for it in items]


def offer(data_dir, pid, opener=None):
    """{name, items (as shown), fingerprint} for the slide-out. Asks the plug-in; nothing is sent to Reelix."""
    from . import plugin_discover
    m = _manifest(data_dir, pid)
    items = clean(plugin_discover._ask(data_dir, pid, m, m["reelix_offer"]["path"], {}, opener=opener))
    return {"plugin": pid, "name": m.get("name", pid), "items": shown(items), "fingerprint": fingerprint(items)}


def add(data_dir, reelix, pid, seen, opener=None):
    """Adds the offer to Reelix through a signed-in admin visit, when it is still the one the person read (seen: its
    fingerprint). Returns {added, already, items}: items as Reelix has them now, read back."""
    from . import logs, plugin_discover, reelix_admin
    m = _manifest(data_dir, pid)
    items = clean(plugin_discover._ask(data_dir, pid, m, m["reelix_offer"]["path"], {}, opener=opener))
    if not isinstance(seen, str) or fingerprint(items) != seen:
        raise ValueError(f"What {m.get('name', pid)} offers has changed since it was shown. Nothing was added. Review it again")
    added, already, back = [], [], []
    for it in items:
        _, have = reelix.call("GET", f"/{it['kind']}")
        old = next((h for h in have or [] if isinstance(h, dict) and h.get("implementation") == it["implementation"]
                    and str(h.get("name", "")).strip().lower() == it["name"].strip().lower()), None)
        if old:
            already.append(it["name"])
            got = old
        else:
            schema = reelix_admin.schema_of(reelix, it["kind"], it["implementation"])
            _, saved = reelix.call("POST", f"/{it['kind']}", reelix_admin.provider_body(schema, {"name": it["name"], "settings": it["fields"]}))
            added.append(it["name"])
            _, got = reelix.call("GET", f"/{it['kind']}/{int((saved or {}).get('id') or 0)}")
        settings = (got or {}).get("settings") or {}
        back.append({"kind": it["kind"], "kind_words": KINDS[it["kind"]], "implementation": it["implementation"], "name": (got or {}).get("name", it["name"]),
                     "fields": shown([{**it, "fields": {k: settings.get(k) for k in it["fields"] if k in settings}}])[0]["fields"]})
    if added:
        logs.event("info", "reelix", f"{m.get('name', pid)} added to Reelix after the person agreed: {', '.join(added)}")
    return {"added": added, "already": already, "items": back}
