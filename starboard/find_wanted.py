"""Find all wanted (owner, 26 November 2026): ask Reelix to search for everything a Library tab wants, without flooding the
sites. Starboard sends the searches itself, a few at a time, so it knows how far it has got and can stop.

The limits (the owner's, 26 November 2026), each one a number below:
  GROUP     10 searches in each group
  GAP       one group a minute
  MAX_RUN   at most 100 things in one run (the rest wait for the next run)
  RECENT    anything searched in the last 24 hours is left out
  REST      15 minutes after a run before the next
  one run at a time. Download hours do not stop the run (DASH-787, 15 December 2026): a search costs almost nothing,
  and any grab waits in the download app's own queue, which Download hours pause, until the hours open

Search again for everything (DASH-758, 12 December 2026): the tab "all" is one run across every type, with the 100
shared fairly (each type gets an even share, and what a short list does not use goes to the longer ones), the ones
searched longest ago first. After each run Starboard keeps, on disk and per type, when it ran, how many it searched,
how many Reelix sent to the download app (from one history request at the end) and how many are still wanted. Search
times are kept for 30 days (KEEP), and a row's own Search again records its time too. Nothing runs between runs: the
thread lives only while a run goes.

Search all (DASH-1050, 2 January 2027): start(..., everything=True) searches every wanted item that was not searched in the
last day, with no limit of 100, at the same pace (GROUP a GAP). It is for the results slide-out, which owns the run: the
per-item results live only in memory while that slide-out is open. A run that is asked to wait (HTTP 429 or 503, with or
without Retry-After) waits that long, up to BACKOFF_TRIES times, then stops cleanly and says why; a group Reelix says is
already searching (409) is marked so. Closing the slide-out discards the run (discard()); a run nobody has asked about for
WATCH_TIMEOUT stops itself, and results are freed KEEP_RESULTS after the run ends. Nothing about a Search all run's items
is written to disk except the search times every run records.

Films, TV, music, books and audiobooks use Reelix's own search for the ids (starboard/wanted.py, the same route as the
Wanted pages). Radio asks Reelix to search each followed show that has wanted episodes (POST /radio/shows/{id}/search),
because Reelix has no search for the whole of Radio."""
import datetime as dt
import json
import os
import threading
import time
import traceback

from . import library, services, wanted

GROUP = 10
GAP = 60
MAX_RUN = 100
RECENT = 24 * 3600
KEEP = 30 * 24 * 3600  # search times are kept this long, for Last searched
REST = 15 * 60
MAX_PAGES = 10  # pages of 50 read to find what to search
ALL_PAGES = 400  # the same for Search all: up to 20,000 wanted items
BACKOFF_TRIES = 3  # Search all: waits for a busy app this many times before it stops
BACKOFF_CAP = 300  # and never waits longer than this, in seconds
WATCH_TIMEOUT = 30 * 60  # Search all stops when nobody has asked how it is going for this long
KEEP_RESULTS = 15 * 60  # and frees its results this long after it ends

KIND = {"films": "movie", "tv": "episode", "music": "album", "books": "ebook", "audiobooks": "audiobook"}
TAB_OF = {v: k for k, v in KIND.items()}
TABS = ("films", "tv", "music", "books", "audiobooks", "radio")
NOUN = {"films": ("film", "films"), "tv": ("episode", "episodes"), "music": ("album", "albums"),
        "books": ("book", "books"), "audiobooks": ("audiobook", "audiobooks"), "radio": ("episode", "episodes"),
        "all": ("wanted item", "wanted items")}
# Reelix's history names for what was sent, by type (one history request at the end of a run).
HISTORY_TAB = {"movie": "films", "series": "tv", "episode": "tv", "artist": "music", "album": "music", "book": "books",
               "ebook": "books", "audiobook": "audiobooks", "radio": "radio", "radio_show": "radio", "radio_episode": "radio"}

_lock = threading.RLock()
_run = {}      # the run now, or the last one: state, tab, total, searched, started, next_at, said, per_tab, now_tab
_stop = threading.Event()
_last_end = 0.0
_results = []  # Search all: one dict per item, in memory only (tab, id, title, outcome, said); freed with the run


def _file(data_dir, name="find-wanted.json"):
    return os.path.join(data_dir, "library", name)


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            got = json.load(f)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(path, data):
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    tmp = f"{path}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def searched(data_dir, keep=KEEP):
    """{"tab:id": time} for what was searched in the last 30 days (by a run or a row's Search again)."""
    cut = time.time() - keep
    return {k: v for k, v in _read(_file(data_dir)).items() if isinstance(v, (int, float)) and v >= cut}


def _recent(data_dir):
    return searched(data_dir, RECENT)


def remember(data_dir, tab, ids):
    """Records that these were searched now (a run's group, or a row's Search again)."""
    with _lock:
        seen = searched(data_dir)
        now = time.time()
        seen.update({f"{tab}:{i}": now for i in ids})
        _write(_file(data_dir), seen)


def last_runs(data_dir):
    """{tab: {at, state, searched, total, sent, still_wanted, said}}: the last run that covered each type."""
    return _read(_file(data_dir, "find-wanted-runs.json"))


def _keep_runs(data_dir, record):
    runs = last_runs(data_dir)
    runs.update(record)
    _write(_file(data_dir, "find-wanted-runs.json"), runs)


def _candidates(all_services, tab, pages=MAX_PAGES, names=None):
    """(everything wanted on the tab as a count, the ids a search covers, in Reelix's order). Radio's ids are shows.
    names, when given, gets {id: (title, series id)} for the results list."""
    if tab == "radio":
        reelix = library.reelix_of(all_services)
        if not reelix:
            raise ValueError("Add Reelix in Settings, Manage apps, with its key, to find what is wanted")
        total, ids = 0, []
        for page in library._pages(reelix, "/radio/shows", {"followed": "true"}):
            for show in page:
                n = int((show.get("statistics") or {}).get("wanted_count") or 0)
                if n and (show.get("follow") or "all") != "none":
                    total += n
                    ids.append(show["id"])
                    if names is not None:
                        names[show["id"]] = (show.get("title") or show.get("name") or f"Show {show['id']}", None)
        return total, ids
    kind = KIND[tab]
    ids, total = [], 0
    for page in range(1, pages + 1):
        got = wanted.listing(all_services, "missing", kind, page)
        total = got["total"]
        ids += [w["id"] for w in got["items"]]
        if names is not None:
            for w in got["items"]:
                names[w["id"]] = (" · ".join(x for x in (w.get("title"), w.get("detail")) if x) or f"Item {w['id']}", w.get("series_id"))
        if len(ids) >= total or not got["items"]:
            break
    return total, ids


def fair_shares(waiting, limit=MAX_RUN):
    """{tab: how many this run takes} from {tab: how many are waiting}: an even share each, and what a short list does
    not use goes to the longer ones (any odd one over to the types in TABS order)."""
    share, left = {t: 0 for t in waiting}, limit
    open_ = [t for t in TABS if waiting.get(t)]
    while open_ and left > 0:
        each = left // len(open_)
        if each == 0:
            for t in open_[:left]:
                share[t] += 1
            break
        for t in list(open_):
            take = min(each, waiting[t] - share[t])
            share[t] += take
            left -= take
            if share[t] >= waiting[t]:
                open_.remove(t)
    return share


def _plan(all_services, data_dir, tab, everything=False, names=None):
    """Per type: (wanted count, all ids, fresh ids oldest searched first), and what this run takes of each.
    everything: Search all takes every fresh one of every type, with no share and no limit of MAX_RUN."""
    tabs = TABS if tab == "all" else (tab,)
    seen = searched(data_dir)
    cut = time.time() - RECENT
    per = {}
    for t in tabs:
        try:
            total, ids = _candidates(all_services, t, ALL_PAGES if everything else MAX_PAGES, names.setdefault(t, {}) if names is not None else None)
        except (services.ServiceError, ValueError):
            if tab != "all":
                raise
            total, ids = 0, []  # one type Reelix cannot list does not stop the others
        fresh = [i for i in ids if seen.get(f"{t}:{i}", 0) < cut]
        fresh.sort(key=lambda i, t=t: seen.get(f"{t}:{i}", 0))  # never searched first, then the longest ago
        per[t] = (total, ids, fresh)
    take = {t: len(p[2]) for t, p in per.items()} if everything else fair_shares({t: len(p[2]) for t, p in per.items()})
    return per, take


def preview(all_services, data_dir, tab, everything=False):
    """What a run would do, before anyone says yes: the count first, what is left out, how long it takes."""
    if tab not in NOUN:
        raise ValueError("Choose a Library tab")
    per, take = _plan(all_services, data_dir, tab, everything)
    units = sum(take.values())
    groups = len(_groups([(t, i) for t in per for i in per[t][2][:take[t]]]))
    one, many = NOUN[tab]
    out = {"tab": tab, "noun": [one, many], "wanted": sum(p[0] for p in per.values()),
           "units": "shows" if tab == "radio" else many,
           "left_out": sum(len(p[1]) - len(p[2]) for p in per.values()), "to_search": units,
           "more": max(0, sum(len(p[2]) for p in per.values()) - units),
           "minutes": max(1, round(max(0, groups - 1) * GAP / 60)) if units else 0,
           "everything": bool(everything), "group": GROUP, "gap": GAP, "max_run": None if everything else MAX_RUN, "rest": max(0, int(_last_end + REST - time.time())),
           "run": status()}
    if tab == "all":
        out["types"] = [{"tab": t, "noun": list(NOUN[t]), "units": "shows" if t == "radio" else NOUN[t][1], "wanted": p[0],
                         "left_out": len(p[1]) - len(p[2]), "to_search": take[t]} for t, p in per.items()]
    return out


def _counts():
    out = {}
    for r in _results:
        out[r["outcome"]] = out.get(r["outcome"], 0) + 1
    return out


def status(watch=False):
    """The run now. watch=True is the Search all slide-out asking: it notes the time, so a run nobody watches stops.
    A Search all run that ended long ago has its results freed here (no timer)."""
    with _lock:
        if _run.get("everything"):
            if watch:
                _run["seen"] = time.time()
            if _run.get("ended") and time.time() - _run["ended"] > KEEP_RESULTS:
                _results.clear()
                _run.clear()
        out = json.loads(json.dumps({k: v for k, v in _run.items() if k != "seen"}))
        if _run.get("everything") and _run:
            out["counts"] = _counts()
            if _run.get("state") not in ("running", "waiting"):
                out["results"] = json.loads(json.dumps(_results))
    if out.get("state") == "running" and out.get("next_at"):
        out["next_in"] = max(0, int(out["next_at"] - time.time()))
    return out


def discard():
    """The Search all slide-out was closed: stop after the group that is going, and free every result at once."""
    with _lock:
        running = _run.get("state") in ("running", "waiting")
        if running:
            _run["discard"] = True
        elif _run.get("everything"):
            _run.clear()
        _results.clear()
    if running:
        _stop.set()
    return {}


def stop():
    """Stops after the group that is going now. Nothing is undone."""
    with _lock:
        if _run.get("state") not in ("running", "waiting"):
            return status()
    _stop.set()
    return status()


def start(all_services, data_dir, tab, sleep=time.sleep, everything=False):
    """Starts a run in a thread and returns its state at once. One run at a time, and a rest after each.
    everything: Search all (no limit of MAX_RUN; results kept in memory for the slide-out)."""
    if tab not in NOUN:
        raise ValueError("Choose a Library tab")
    with _lock:
        if _run.get("state") in ("running", "waiting"):
            raise ValueError("A search for wanted things is running already")
        wait = int(_last_end + REST - time.time())
        if wait > 0:
            raise ValueError(f"The last search finished a moment ago. Try again in {max(1, round(wait / 60))} minutes")
        names = {} if everything else None
        per, take = _plan(all_services, data_dir, tab, everything, names)
        todo = [(t, i) for t in per for i in per[t][2][:take[t]]]
        if not todo:
            raise ValueError("Nothing is wanted that has not been searched for in the last day")
        _stop.clear()
        _run.clear()
        _results.clear()
        _run.update({"state": "running", "tab": tab, "noun": list(NOUN[tab]), "units": "shows" if tab == "radio" else NOUN[tab][1],
                     "total": len(todo), "wanted": sum(p[0] for p in per.values()), "searched": 0, "started": time.time(),
                     "next_at": 0, "waiting_for_hours": False,  # always false, kept for old clients (deprecated)
                     "now_tab": todo[0][0],
                     "per_tab": {t: {"total": take[t], "searched": 0} for t in per if take[t]}})
        if everything:
            _run.update({"everything": True, "seen": time.time(), "minutes": max(1, round(max(0, len(_groups(todo)) - 1) * GAP / 60))})
    if everything:
        threading.Thread(target=_work_all, args=(all_services, data_dir, todo, sleep, names), daemon=True).start()
    else:
        threading.Thread(target=_work, args=(all_services, data_dir, tab, todo, sleep), daemon=True).start()
    return status()


def _search(all_services, tab, ids):
    if tab == "radio":
        reelix = library.reelix_of(all_services)
        for show in ids:
            services._api(reelix, f"/radio/shows/{int(show)}/search", method="POST", body={})
    else:
        wanted.search(all_services, "missing", KIND[tab], ids)


def _nap(seconds, sleep):
    """Waits in short steps, so Stop is heard within a second or two."""
    end = time.time() + seconds
    while time.time() < end and not _stop.is_set():
        sleep(min(1, max(0, end - time.time())))


def _sent(all_services, since):
    """{tab: how many Reelix sent to the download app since the run started}, from one history request, or None."""
    try:
        reelix = library.reelix_of(all_services)
        if not reelix:
            return None
        got = services._api(reelix, "/history", {"event_type": "grabbed", "page": 1, "page_size": 200}) or {}
        out = {}
        for row in got.get("items") or []:
            try:
                at = dt.datetime.fromisoformat(str(row.get("date") or "").replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            tab = HISTORY_TAB.get(str((row.get("media") or {}).get("kind") or ""))
            if tab and at >= since:
                out[tab] = out.get(tab, 0) + 1
        return out
    except Exception:  # noqa: BLE001 - the summary goes without the sent count rather than fail the run
        return None


def _groups(todo):
    """Groups of up to GROUP, each of one type, in the run's order."""
    out = []
    for t, i in todo:
        if out and out[-1][0] == t and len(out[-1][1]) < GROUP:
            out[-1][1].append(i)
        else:
            out.append((t, [i]))
    return out


def _work(all_services, data_dir, tab, todo, sleep):
    global _last_end
    state, said = "done", ""
    groups = _groups(todo)
    try:
        for n, (t, group) in enumerate(groups):
            with _lock:
                _run["now_tab"] = t
            if _stop.is_set():
                state = "stopped"
                break
            _search(all_services, t, group)
            remember(data_dir, t, group)
            with _lock:
                _run["searched"] += len(group)
                _run["per_tab"][t]["searched"] += len(group)
                more = n + 1 < len(groups)
                _run["next_at"] = time.time() + GAP if more else 0
                if more:
                    _run["now_tab"] = groups[n + 1][0]
            if more:
                _nap(GAP, sleep)
    except (services.ServiceError, ValueError) as e:
        state, said = "failed", str(e)
    except Exception as e:  # a bug must end the run, not leave it "running" for ever
        traceback.print_exc()
        state, said = "failed", f"Starboard could not finish the search ({type(e).__name__})"
    with _lock:
        per_tab = json.loads(json.dumps(_run.get("per_tab") or {}))
        started = _run.get("started") or time.time()
    after = {}
    for t in per_tab:
        try:
            after[t] = _candidates(all_services, t)[0]
        except (services.ServiceError, ValueError):
            after[t] = None
    sent = _sent(all_services, started)
    end = time.time()
    try:
        _keep_runs(data_dir, {t: {"at": end, "state": state, "said": said, "searched": c["searched"], "total": c["total"],
                                  "sent": None if sent is None else sent.get(t, 0), "still_wanted": after.get(t)}
                              for t, c in per_tab.items()})
    except OSError:
        traceback.print_exc()
    still = [v for v in after.values() if v is not None]
    with _lock:
        _run.update({"state": state, "said": said, "still_wanted": sum(still) if still else None, "next_at": 0, "ended": end,
                     "sent": None if sent is None else sum(sent.get(t, 0) for t in per_tab)})
        _last_end = time.time()

class _Limit(Exception):
    """The app keeps asking us to wait: Search all stops here and says so."""


def _search_patiently(all_services, tab, group, sleep):
    """One group of a Search all run: (outcome, reason). A busy app (429 or 503) is waited for, as long as it asks
    (never over BACKOFF_CAP), up to BACKOFF_TRIES times, then _Limit. 409 is Reelix already searching for them."""
    for attempt in range(BACKOFF_TRIES + 1):
        try:
            _search(all_services, tab, group)
            return "searched", ""
        except services.ServiceError as e:
            if e.status == 409:
                return "busy", "Reelix is already searching for it"
            if e.status not in (429, 503):
                return "failed", str(e)
            if attempt == BACKOFF_TRIES:
                raise _Limit("The app said it was too busy, so Starboard stopped to keep to its request limit") from None
            wait = min(BACKOFF_CAP, max(e.retry_after or 0, GAP * (attempt + 1)))
            with _lock:
                _run["next_at"] = time.time() + wait
                _run["backoff"] = wait
            _nap(wait, sleep)
            with _lock:
                _run.pop("backoff", None)
            if _stop.is_set():
                return "skipped", "Stopped before it was searched"
    return "failed", "Not searched"


def _found(all_services, since, names):
    """{(tab, id)} Reelix sent to the download app since the run started, from Reelix's history (films, music, books and
    audiobooks by their own id, episodes by their series). One to ten history requests at the end of a run."""
    out = set()
    try:
        reelix = library.reelix_of(all_services)
        if not reelix:
            return out
        for page in range(1, 11):
            got = services._api(reelix, "/history", {"event_type": "grabbed", "page": page, "page_size": 200}) or {}
            rows = got.get("items") or []
            fresh = 0
            for row in rows:
                try:
                    at = dt.datetime.fromisoformat(str(row.get("date") or "").replace("Z", "+00:00")).timestamp()
                except ValueError:
                    continue
                media = row.get("media") or {}
                tab = HISTORY_TAB.get(str(media.get("kind") or ""))
                if at >= since:
                    fresh += 1
                    if tab and media.get("id") is not None:
                        out.add((tab, media["id"]))
            if len(rows) < 200 or not fresh:
                break
    except Exception:  # noqa: BLE001 - results go without "found" rather than fail the run
        pass
    return out


def _work_all(all_services, data_dir, todo, sleep, names):
    global _last_end
    state, said = "done", ""
    groups = _groups(todo)
    failed_in_a_row = 0
    started = time.time()
    try:
        for n, (t, group) in enumerate(groups):
            with _lock:
                _run["now_tab"] = t
            if _stop.is_set():
                state = "stopped"
                break
            if time.time() - _run.get("seen", 0) > WATCH_TIMEOUT:
                state, said = "stopped", "Nobody was watching, so Starboard stopped"
                with _lock:
                    _run["discard"] = True
                break
            outcome, why = _search_patiently(all_services, t, group, sleep)
            if outcome == "searched":
                remember(data_dir, t, group)
            failed_in_a_row = failed_in_a_row + 1 if outcome == "failed" else 0
            with _lock:
                for i in group:
                    _results.append({"tab": t, "id": i, "title": (names.get(t, {}).get(i) or (f"Item {i}",))[0], "outcome": outcome, "said": why})
                _run["searched"] += len(group) if outcome != "skipped" else 0
                _run["per_tab"][t]["searched"] += len(group) if outcome != "skipped" else 0
                more = n + 1 < len(groups)
                _run["next_at"] = time.time() + GAP if more else 0
                if more:
                    _run["now_tab"] = groups[n + 1][0]
            if failed_in_a_row >= 3:
                state, said = "failed", f"Three groups in a row failed: {why}"
                break
            if more:
                _nap(GAP, sleep)
    except _Limit as e:
        state, said = "stopped", str(e)
        with _lock:
            _run["limit"] = True
    except (services.ServiceError, ValueError) as e:
        state, said = "failed", str(e)
    except Exception as e:  # a bug must end the run, not leave it "running" for ever
        traceback.print_exc()
        state, said = "failed", f"Starboard could not finish the search ({type(e).__name__})"
    with _lock:  # what was not reached says so
        done = {(r["tab"], r["id"]) for r in _results}
        for t, group in groups:
            for i in group:
                if (t, i) not in done:
                    _results.append({"tab": t, "id": i, "title": (names.get(t, {}).get(i) or (f"Item {i}",))[0], "outcome": "skipped",
                                     "said": "Not searched"})
        discarded = _run.get("discard")
    if not discarded:
        got = _found(all_services, started, names)
        with _lock:
            for r in _results:
                if r["outcome"] == "searched":
                    sid = (names.get(r["tab"], {}).get(r["id"]) or (None, None))[1]
                    if (r["tab"], r["id"]) in got or (r["tab"] == "tv" and sid is not None and ("tv", sid) in got):
                        r["outcome"] = "found"
    with _lock:
        if discarded:
            _results.clear()
            _run.clear()
            _run.update({"state": "cancelled", "everything": True, "ended": time.time()})
        else:
            _run.update({"state": state, "said": said, "next_at": 0, "ended": time.time()})
        if state != "stopped" or _run.get("limit"):  # a run its owner stopped asks for nothing more, so it needs no rest
            _last_end = time.time()


def most_by(items, total):
    """The one artist or author who makes up more than half of a list of at least 10, from its first page:
    {"who", "who_id", "share", "about"} (about: that share of the whole list), or None."""
    names = {}
    for w in items:
        if w.get("who"):
            key = (w["who"], w.get("who_id"))
            names[key] = names.get(key, 0) + 1
    if len(items) < 10 or not names:
        return None
    (who, who_id), n = max(names.items(), key=lambda x: x[1])
    if n * 2 <= len(items):
        return None
    return {"who": who, "who_id": who_id, "share": round(n / len(items), 2), "about": round(total * n / len(items))}


def summary(all_services, data_dir):
    """All wanted (DASH-759): per type the count, when it was last searched, the last run, the three searched longest
    ago from the first page, and the one artist or author who makes up most of it. One small request a type, cached for
    a minute."""
    seen = searched(data_dir)
    runs = last_runs(data_dir)
    out = []
    for tab in TABS:
        last = max((v for k, v in seen.items() if k.startswith(f"{tab}:")), default=None)
        row = {"tab": tab, "noun": list(NOUN[tab]), "last_searched": last, "last_run": runs.get(tab), "wanted": None,
               "oldest": [], "most_by": None, "error": ""}
        try:
            if tab == "radio":
                total, ids = services.cached("find-wanted-radio", 60, lambda: _candidates(all_services, "radio"))
                row.update(wanted=total, shows=len(ids))
            else:
                got = services.cached(f"find-wanted-first-{tab}", 60, lambda tab=tab: wanted.listing(all_services, "missing", KIND[tab], 1))
                row["wanted"] = got["total"]
                items = sorted(got["items"], key=lambda w, tab=tab: seen.get(f"{tab}:{w['id']}", 0))
                row["oldest"] = [dict(w, searched_at=seen.get(f"{tab}:{w['id']}")) for w in items[:3]]
                row["most_by"] = most_by(got["items"], got["total"])
        except (services.ServiceError, ValueError) as e:
            row["error"] = str(e)
        out.append(row)
    return {"types": out, "run": status(), "rest": max(0, int(_last_end + REST - time.time())),
            "limits": {"group": GROUP, "gap": GAP, "max_run": MAX_RUN, "recent": RECENT, "rest": REST}}


def _reset_for_tests():
    global _last_end
    with _lock:
        _run.clear()
        _results.clear()
        _last_end = 0.0
    _stop.clear()
