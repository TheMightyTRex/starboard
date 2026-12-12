"""Find all wanted (owner, 26 November 2026): ask Reelix to search for everything a Library tab wants, without flooding the
sites. Starboard sends the searches itself, a few at a time, so it knows how far it has got and can stop.

The limits (the owner's, 26 November 2026), each one a number below:
  GROUP     10 searches in each group
  GAP       one group a minute
  MAX_RUN   at most 100 things in one run (the rest wait for the next run)
  RECENT    anything searched in the last 24 hours is left out
  REST      15 minutes after a run before the next
  one run at a time, and while Download hours pause downloads the run waits, then carries on

Search again for everything (DASH-758, 12 December 2026): the tab "all" is one run across every type, with the 100
shared fairly (each type gets an even share, and what a short list does not use goes to the longer ones), the ones
searched longest ago first. After each run Starboard keeps, on disk and per type, when it ran, how many it searched,
how many Reelix sent to the download app (from one history request at the end) and how many are still wanted. Search
times are kept for 30 days (KEEP), and a row's own Search again records its time too. Nothing runs between runs: the
thread lives only while a run goes.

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
HOURS_POLL = 30  # seconds between looks at Download hours while the run waits
MAX_PAGES = 10  # pages of 50 read to find what to search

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


def _candidates(all_services, tab):
    """(everything wanted on the tab as a count, the ids a search covers, in Reelix's order). Radio's ids are shows."""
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
        return total, ids
    kind = KIND[tab]
    ids, total = [], 0
    for page in range(1, MAX_PAGES + 1):
        got = wanted.listing(all_services, "missing", kind, page)
        total = got["total"]
        ids += [w["id"] for w in got["items"]]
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


def _plan(all_services, data_dir, tab):
    """Per type: (wanted count, all ids, fresh ids oldest searched first), and what this run takes of each."""
    tabs = TABS if tab == "all" else (tab,)
    seen = searched(data_dir)
    cut = time.time() - RECENT
    per = {}
    for t in tabs:
        try:
            total, ids = _candidates(all_services, t)
        except (services.ServiceError, ValueError):
            if tab != "all":
                raise
            total, ids = 0, []  # one type Reelix cannot list does not stop the others
        fresh = [i for i in ids if seen.get(f"{t}:{i}", 0) < cut]
        fresh.sort(key=lambda i, t=t: seen.get(f"{t}:{i}", 0))  # never searched first, then the longest ago
        per[t] = (total, ids, fresh)
    take = fair_shares({t: len(p[2]) for t, p in per.items()})
    return per, take


def preview(all_services, data_dir, tab):
    """What a run would do, before anyone says yes: the count first, what is left out, how long it takes."""
    if tab not in NOUN:
        raise ValueError("Choose a Library tab")
    per, take = _plan(all_services, data_dir, tab)
    units = sum(take.values())
    groups = len(_groups([(t, i) for t in per for i in per[t][2][:take[t]]]))
    one, many = NOUN[tab]
    out = {"tab": tab, "noun": [one, many], "wanted": sum(p[0] for p in per.values()),
           "units": "shows" if tab == "radio" else many,
           "left_out": sum(len(p[1]) - len(p[2]) for p in per.values()), "to_search": units,
           "more": max(0, sum(len(p[2]) for p in per.values()) - units),
           "minutes": max(1, round(max(0, groups - 1) * GAP / 60)) if units else 0,
           "group": GROUP, "gap": GAP, "max_run": MAX_RUN, "rest": max(0, int(_last_end + REST - time.time())),
           "run": status()}
    if tab == "all":
        out["types"] = [{"tab": t, "noun": list(NOUN[t]), "units": "shows" if t == "radio" else NOUN[t][1], "wanted": p[0],
                         "left_out": len(p[1]) - len(p[2]), "to_search": take[t]} for t, p in per.items()]
    return out


def status():
    with _lock:
        out = json.loads(json.dumps(_run))
    if out.get("state") == "running" and out.get("next_at"):
        out["next_in"] = max(0, int(out["next_at"] - time.time()))
    return out


def stop():
    """Stops after the group that is going now. Nothing is undone."""
    with _lock:
        if _run.get("state") not in ("running", "waiting"):
            return status()
    _stop.set()
    return status()


def start(all_services, data_dir, tab, paused=lambda: False, sleep=time.sleep):
    """Starts a run in a thread and returns its state at once. One run at a time, and a rest after each."""
    if tab not in NOUN:
        raise ValueError("Choose a Library tab")
    with _lock:
        if _run.get("state") in ("running", "waiting"):
            raise ValueError("A search for wanted things is running already")
        wait = int(_last_end + REST - time.time())
        if wait > 0:
            raise ValueError(f"The last search finished a moment ago. Try again in {max(1, round(wait / 60))} minutes")
        per, take = _plan(all_services, data_dir, tab)
        todo = [(t, i) for t in per for i in per[t][2][:take[t]]]
        if not todo:
            raise ValueError("Nothing is wanted that has not been searched for in the last day")
        _stop.clear()
        _run.clear()
        _run.update({"state": "running", "tab": tab, "noun": list(NOUN[tab]), "units": "shows" if tab == "radio" else NOUN[tab][1],
                     "total": len(todo), "wanted": sum(p[0] for p in per.values()), "searched": 0, "started": time.time(),
                     "next_at": 0, "waiting_for_hours": False, "now_tab": todo[0][0],
                     "per_tab": {t: {"total": take[t], "searched": 0} for t in per if take[t]}})
    threading.Thread(target=_work, args=(all_services, data_dir, tab, todo, paused, sleep), daemon=True).start()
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


def _work(all_services, data_dir, tab, todo, paused, sleep):
    global _last_end
    state, said = "done", ""
    groups = _groups(todo)
    try:
        for n, (t, group) in enumerate(groups):
            while paused() and not _stop.is_set():  # Download hours: wait, then carry on
                with _lock:
                    _run["waiting_for_hours"] = True
                _nap(HOURS_POLL, sleep)
            with _lock:
                _run["waiting_for_hours"] = False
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
        _last_end = 0.0
    _stop.clear()
