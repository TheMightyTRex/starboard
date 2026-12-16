"""Add the books a series is missing (DASH-788; 15 December 2026).

One button per series, and one for every series. Two sources, Reelix first:
1. Reelix keeps every work of each author it follows with the series its metadata gives (GET /bookseries). The books of a
   series that you neither hold nor follow come from GET /bookseries/missing (the Reelix fork, DASH-789), books not out yet
   included. They are followed with PUT /books/monitor.
2. For books Reelix does not know, the engine of the old Add the rest (group_complete.py): the series from Audiobookshelf and
   the books you do not have from Audible. Each is looked up in Reelix (Open Library) and added.
Then the books that are out get a search, as Add the rest did, in Find all wanted's way: groups of 10, a minute apart, at most
100 a run, no wait for Download hours. Books not out yet are followed and left to Reelix, which searches when a release shows.

One run at a time, in a thread that lives only while it works (the server holds no state while idle)."""
import threading
import time

from . import find_wanted, group_complete as gc, logs, services

FORMATS = {"books": "ebook", "audiobooks": "audiobook"}
CHUNK = 100  # books in one follow request to Reelix
ALL_SERIES_FALLBACK = 40  # series asked of Audible in one check of every series, a third of a second apart
_lock = threading.Lock()
_run = {"state": "idle"}


def _fold(text):
    return gc.fold(text)


def _left_out(raw):
    n = raw or {}
    parts = [(n.get("not_released"), "not released yet"), (n.get("box_sets"), "box sets or collections"),
             (n.get("no_position"), "with no place in the series"), (n.get("duplicates"), "that look like another edition"),
             (n.get("author_not_monitored"), "by an author Reelix does not follow")]
    return [{"count": int(c), "text": t} for c, t in parts if c]


def _series_id(reelix, title):
    found = services.cached("library-bookseries", 600, lambda: services._api(reelix, "/bookseries", timeout=30) or [])
    key = _fold(title)
    return next((s.get("id") for s in found if _fold(s.get("title")) == key), None)


def _reelix_part(reelix, fmt, group):
    params = {"include_unreleased": "true"}
    if group:
        sid = _series_id(reelix, group)
        if sid is None:
            return {}, {}
        params["series_id"] = sid
    try:
        raw = services._api(reelix, "/bookseries/missing", params, timeout=60) or {}
    except services.ServiceError as e:
        if getattr(e, "status", None) in (404, 405):
            return None, {}
        raise
    out = {}
    for s in raw.get("series") or []:
        books = [{"id": b["book_id"], "title": b.get("title") or "Untitled", "author": b.get("author_name") or "",
                  "position": b.get("position") or "", "date": b.get("release_date") or "", "not_out": bool(b.get("not_released")),
                  "source": "reelix"} for b in s.get("books") or [] if fmt in (b.get("formats") or [])]
        if books:
            out[s.get("title") or ""] = books
    return out, raw.get("left_out")


def _fallback(data_dir, reelix, all_services, tab, names, known):
    """Audible's books for these series that neither Reelix's list nor your library has: {series name: [books]}."""
    try:
        from . import library
        mine = {_fold(e.get("t")) for e in library.load(data_dir, reelix, tab)["items"]}
    except (OSError, ValueError, services.ServiceError):
        mine = set()
    out = {}
    for name in names:
        try:
            d = gc.detail(reelix, all_services, tab, name)
        except Exception:  # noqa: BLE001 - Audible or Audiobookshelf may not answer; Reelix's own list still stands
            d = None
        if not d:
            continue
        books = [{"id": i["key"], "title": i["title"], "author": i.get("author") or "", "position": i["when"].replace("Book ", ""),
                  "date": "", "not_out": False, "source": "audible"}
                 for i in d["items"] if not i["have"] and not i["wanted"] and str(i.get("key", "")).startswith("audible:")
                 and _fold(i["title"]) not in mine and _fold(i["title"]) not in known.get(_fold(name), set())]
        if books:
            out[name] = books
    return out


def check(data_dir, reelix, all_services, tab, group=""):
    """What would be added on this tab, for one series (named in `group`) or every series. {supported: False} when this Reelix
    cannot say (an older one)."""
    fmt = FORMATS[tab]
    mine, left = _reelix_part(reelix, fmt, group)
    if mine is None:
        return {"supported": False}
    known = {_fold(n): {_fold(b["title"]) for b in books} for n, books in mine.items()}
    if group:
        names = [group]
    else:
        try:  # Audiobookshelf may be off or not answering: Reelix's own list still stands
            names = [s["name"] for s in gc.abs_series(all_services).values()][:ALL_SERIES_FALLBACK] if gc._abs(all_services) else []
        except (OSError, ValueError, KeyError, services.ServiceError):
            names = []
    extra = {}
    for i, name in enumerate(names):
        if i and not group:
            time.sleep(0.3)
        extra.update(_fallback(data_dir, reelix, all_services, tab, [name], known))
    series, ids = [], set()
    for title in sorted({*mine, *extra}, key=str.lower):
        books = [*mine.get(title, []), *extra.get(title, [])]
        books.sort(key=lambda b: (gc._num(b["position"]) if b["position"] else 9999.0, b["title"]))
        series.append({"title": title, "books": books})
        ids.update(str(b["id"]) for b in books)
    return {"supported": True, "format": fmt, "series": series, "books": len(ids), "left_out": _left_out(left),
            "from_audible": sum(1 for s in series for b in s["books"] if b["source"] == "audible")}


def start(data_dir, reelix, all_services, tab, ids, group=""):
    """Follows or adds the chosen books (only ones still listed as missing), then searches the ones that are out."""
    fmt = FORMATS[tab]
    wanted = {str(i) for i in ids}
    with _lock:
        if _run["state"] == "working":
            raise ValueError("Books are being added already. Wait for that to finish")
        now = check(data_dir, reelix, all_services, tab, group)
        if not now.get("supported"):
            raise ValueError("This Reelix cannot say which books a series is missing. Update Reelix")
        listed = {str(b["id"]): (s["title"], b) for s in now["series"] for b in s["books"]}
        chosen = [listed[i] for i in listed if i in wanted]
        _run.clear()
        _run.update(state="working", phase="following", total=len(chosen), done=0, format=fmt, skipped=len(wanted - set(listed)),
                    searching=0, searched=0, unsearched=0, not_out=sum(1 for _, b in chosen if b["not_out"]), failed=[], at=time.time(), error="")
    threading.Thread(target=_work, args=(data_dir, reelix, all_services, tab, fmt, chosen), name="series-missing", daemon=True).start()
    return progress()


def _add_from_audible(data_dir, reelix, tab, fmt, title, book):
    """Looks the book up in Reelix (Open Library) and adds it, without a search (the run searches in groups). The id, or None."""
    from . import library
    term = f"{book['title']} {book['author']}".strip()
    rows = services._api(reelix, "/books/lookup", {"term": term}, timeout=20) or []
    row = next((r for r in rows if _fold(r.get("title")) == _fold(book["title"])), None) or (rows[0] if rows else None)
    if not row or not row.get("openlibrary_work_id"):
        return None
    if not row.get("book_id"):
        library.add(data_dir, reelix, "books", f"olw:{row['openlibrary_work_id']}", {"formats": [fmt], "search": False})
        row = next((r for r in services._api(reelix, "/books/lookup", {"term": f"olid:{row['openlibrary_work_id']}"}, timeout=20) or []), {})
    return row.get("book_id")


def _work(data_dir, reelix, all_services, tab, fmt, chosen):
    try:
        follow = [b for _, b in chosen if b["source"] == "reelix"]
        for i in range(0, len(follow), CHUNK):
            part = [b["id"] for b in follow[i:i + CHUNK]]
            services._api(reelix, "/books/monitor", method="PUT", body={"book_ids": part, "format": fmt, "monitored": True}, timeout=60)
            _run["done"] += len(part)
        _run["phase"] = "adding"
        new_ids = []
        for title, b in ((t, b) for t, b in chosen if b["source"] == "audible"):
            try:
                book_id = _add_from_audible(data_dir, reelix, tab, fmt, title, b)
            except Exception:  # noqa: BLE001 - one book failing does not stop the rest
                book_id = None
            if book_id:
                new_ids.append(book_id)
                _run["done"] += 1
            else:
                _run["failed"].append(b["title"])
        to_search = [b["id"] for b in follow if not b["not_out"]] + new_ids
        _run["unsearched"] = max(0, len(to_search) - find_wanted.MAX_RUN)
        to_search = to_search[:find_wanted.MAX_RUN]
        _run.update(phase="searching", searching=len(to_search))
        for i in range(0, len(to_search), find_wanted.GROUP):
            if i:
                time.sleep(find_wanted.GAP)
            group = to_search[i:i + find_wanted.GROUP]
            find_wanted._search(all_services, tab, group)
            find_wanted.remember(data_dir, tab, group)
            _run["searched"] += len(group)
        state, error = "done", ""
    except Exception as e:  # noqa: BLE001 - the page says what went wrong; books already followed stay followed
        state, error = "failed", str(e)[:300]
        logs.event("warn", "library", f"Adding missing books stopped: {error}")
    try:
        from . import library
        for t in ("books", "audiobooks"):
            library._background(data_dir, reelix, t)
    except Exception:  # noqa: BLE001 - a wall is rebuilt on its own within minutes anyway
        pass
    if state == "done":
        logs.event("info", "library", f"Followed or added {_run['done']} missing {fmt}s from their series, searched {_run['searched']}")
    _run.update(state=state, phase="", error=error, at=time.time())


def progress():
    """{state: idle | working | done | failed, phase, total, done, searched, ...}; a finished run is shown for ten minutes."""
    out = dict(_run)
    if out.get("state") in ("done", "failed") and time.time() - out.get("at", 0) > 600:
        return {"state": "idle"}
    return out
