"""Tidy the metadata of newly added audiobooks through Audiobookshelf's own API (DASH-837).

A post-import step: it reads items added since a date, works out clean metadata with `audiobook_meta` (clean title and
subtitle, one author spelling, language, series and number from the subtitle) and writes only what differs. Safe by design:

- Audiobookshelf's API only. No file is moved, renamed, tagged or deleted, and no library scan is started, so a book that is
  still downloading or seeding, a hard link or a torrent path is never touched.
- A dry run by default. With --apply it writes a ledger (item, field, old, new, reason) and --undo puts the old values back.
- It fills what is missing and cleans clear clutter. It never guesses a series: only a number the book itself states.

Run:  python3 -m starboard.audiobook_tidy [--since 2026-12-16] [--apply] [--undo] [--ledger FILE]
Cost: one request for the list and one per new book; about a second for ten books, no storage kept.
"""
import json
import os
import re
import sys
import time
import urllib.request

from . import audiobook_meta as am

_FIELDS = ("title", "subtitle", "authors", "language", "narrators", "series")


def plan_item(md, tags=(), known_authors=()):
    """{field: {"old", "new", "why"}} for one item's metadata dict (as Audiobookshelf returns it); {} when it is already clean."""
    out = {}

    def put(field, old, new, why):
        if old != new:
            out[field] = {"old": old, "new": new, "why": why}
    series = [(x.get("name") or "", x.get("sequence") or "") for x in md.get("series") or []]
    names = [a.get("name") or "" for a in md.get("authors") or []]
    sername = series[0][0] if series else ""
    title = am.clean_title(md.get("title"), ", ".join(names), sername)
    put("title", md.get("title"), title, "store code, year, 'Unabridged' or repeated author removed")
    if md.get("subtitle"):
        put("subtitle", md["subtitle"], am.clean_subtitle(md["subtitle"], sername), "subtitle only repeats the series or is marketing")
    put("authors", names, [am.canonical_author(n, known_authors) for n in names if am.split_author(n) or n], "one author spelling")
    if not md.get("language") or md.get("language") in ("en", "eng"):
        lang = am.detect_language(title, "", md.get("language") or "")
        if lang:
            put("language", md.get("language"), lang, "English title, or tagged English")
    if not series:  # only a number the book states itself, never a guess
        m = re.match(r"^(.+?),?\s+book\s+(\d+(?:\.\d+)?)$", md.get("subtitle") or "", re.I)
        if m:
            put("series", [], [(m.group(1).strip(), m.group(2))], "series and number stated in the subtitle")
    if not md.get("narrators"):
        for t in tags:
            if t and t.strip() and t.strip() not in names and len(t) < 60 and not re.search(r"\d", t):
                put("narrators", [], [x.strip() for x in t.split(",")], "narrator from the files' composer tag")
                break
    return out


def _body(changes, key):
    md = {}
    for f, v in changes.items():
        x = v[key]
        md[f] = ([{"name": n, "sequence": q} for n, q in x] if f == "series" else [{"name": n} for n in x] if f == "authors" else x)
    return {"metadata": md}


def make_api(svc):
    base, key = svc["url"].rstrip("/"), svc["api_key"].strip()

    def call(path, method="GET", body=None):
        req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:  # the owner's own Audiobookshelf  # nosec B310
            raw = r.read(16 * 1024 * 1024)
        return json.loads(raw) if raw else None
    return call


def run(call, since=0, apply=False, ledger=None):
    """Plans (and with apply, writes) changes for audiobook libraries' items added after `since` (epoch seconds). Returns the plan."""
    libs = [x for x in (call("/api/libraries") or {}).get("libraries", []) if x.get("mediaType") == "book"]
    rows, known = [], set()
    for lib in libs:
        for r in (call(f"/api/libraries/{lib['id']}/items?limit=2000") or {}).get("results", []):
            known.update(a.strip() for a in (r["media"]["metadata"].get("authorName") or "").split(",") if a.strip())
            if (r.get("addedAt") or 0) / 1000 >= since:
                rows.append(r)
    plan = []
    for r in rows:
        d = call("/api/items/" + r["id"])
        tags = [(f.get("metaTags") or {}).get("tagComposer") for f in (d["media"].get("audioFiles") or [])[:3]]
        ch = plan_item(d["media"]["metadata"], tags, known)
        if ch:
            plan.append({"id": r["id"], "path": r.get("relPath"), "changes": ch})
    if apply:
        done = []
        for e in plan:
            call(f"/api/items/{e['id']}/media", "PATCH", _body(e["changes"], "new"))
            done.append(e)
            if ledger:
                with open(ledger, "w") as f:
                    json.dump(done, f, indent=1)
    return plan


def undo(call, ledger):
    with open(ledger) as f:
        entries = json.load(f)
    for e in reversed(entries):
        call(f"/api/items/{e['id']}/media", "PATCH", _body(e["changes"], "old"))


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    cfg = os.path.join(os.environ.get("STARBOARD_DATA", "data"), "config.json")
    with open(cfg) as f:
        services = json.load(f).get("services", [])
    svc = next((s for s in services if s.get("type") == "audiobookshelf" and s.get("url") and s.get("api_key")), None)
    if not svc:
        print("No Audiobookshelf with an API key is set up.")
        return 1
    call = make_api(svc)
    ledger = a[a.index("--ledger") + 1] if "--ledger" in a else os.path.join(os.environ.get("STARBOARD_DATA", "data"), "audiobook-tidy-ledger.json")
    if "--undo" in a:
        undo(call, ledger)
        return 0
    since = time.mktime(time.strptime(a[a.index("--since") + 1], "%Y-%m-%d")) if "--since" in a else 0
    plan = run(call, since, "--apply" in a, ledger)
    print(f"{len(plan)} books {'changed' if '--apply' in a else 'would change'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
