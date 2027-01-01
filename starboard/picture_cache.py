"""The picture cache (owner, 12 November 2026: "are you caching the images? Remove old images after a period of time,
with a clear cache in the settings"). Every poster, cover and logo Starboard shows is fetched once by the server and
kept in data/posters, so browsers never call image sites. Pictures are fetched again after a week when shown; any
not shown for four weeks are removed; Settings, General, Performance shows the size and has Clear the picture cache.
Clearing only empties this cache: every picture comes back the next time a page shows it."""
import os
import threading
import time

UNUSED = 28 * 86400

# DASH-1028 (1 January 2027): the cache is on by default, bounded in size (oldest removed first) and served with long
# cache headers. Settings, General, Performance, Pictures turns it off or changes the size limit.
SIZES_MB = (50, 100, 250, 500, 1000, 2000)
_opts = {"on": True, "mb": 250}
_lock = threading.Lock()
_total = {}  # data folder -> bytes counted so far (measured once, then kept up as pictures are saved)
FETCHES = threading.BoundedSemaphore(6)  # at most six pictures are fetched from image sites at once, the rest wait their turn
LONG = "private, max-age=2592000"  # 30 days: the browser keeps a picture until it is cleared from the server's cache
SHORT = "private, max-age=300"  # with the cache off
NONE_YET = {"Cache-Control": "no-store", "Retry-After": "2"}  # an image site did not answer: the page asks again


def configure(perf):
    """Called whenever the settings are read or saved."""
    perf = perf if isinstance(perf, dict) else {}
    _opts["on"] = perf.get("cache_pictures", True) is not False
    mb = perf.get("picture_cache_mb", 250)
    _opts["mb"] = mb if mb in SIZES_MB else 250


def enabled():
    return _opts["on"]


def cache_control(long_lived=True):
    return LONG if _opts["on"] and long_lived else SHORT


def missing(send, busy):
    """The answer for a picture that did not come. busy: the image site did not answer, so 503 and nothing is kept
    (the page asks again); otherwise it has no picture, a 404 the browser keeps for an hour."""
    if busy:
        return send(503, b"", "text/plain; charset=utf-8", NONE_YET)
    return send(404, b"", "text/plain; charset=utf-8", {"Cache-Control": "private, max-age=3600"})


def stored(data_dir, added):
    """Call after saving a picture of `added` bytes: when the folder passes its limit the oldest go first, down to 90%."""
    limit = _opts["mb"] * 1048576
    with _lock:
        total = _total.get(data_dir)
        total = (stats(data_dir)["bytes"] if total is None else total + added)
        if total > limit:
            found = []
            for p in _files(data_dir):
                try:
                    st = os.stat(p)
                    found.append((st.st_mtime, st.st_size, p))
                except OSError:
                    pass
            found.sort()
            total = sum(f[1] for f in found)
            for _mtime, size, p in found:
                if total <= limit * 0.9:
                    break
                try:
                    os.remove(p)
                    total -= size
                except OSError:
                    pass
        _total[data_dir] = total


def folder(data_dir):
    return os.path.join(data_dir, "posters")


def _files(data_dir):
    for root, _dirs, names in os.walk(folder(data_dir)):
        for n in names:
            yield os.path.join(root, n)


def stats(data_dir):
    count = size = 0
    oldest = None
    for p in _files(data_dir):
        try:
            st = os.stat(p)
        except OSError:
            continue
        count += 1
        size += st.st_size
        oldest = st.st_mtime if oldest is None else min(oldest, st.st_mtime)
    return {"pictures": count, "bytes": size, "oldest_days": int((time.time() - oldest) // 86400) if oldest else 0,
            "unused_days": UNUSED // 86400,
            "on": _opts["on"], "limit_mb": _opts["mb"]}


def sweep(data_dir, now=None):
    """Removes pictures not fetched or refreshed for four weeks. Returns how many."""
    now = now or time.time()
    _total.pop(data_dir, None)
    gone = 0
    for p in list(_files(data_dir)):
        try:
            if now - os.path.getmtime(p) > UNUSED:
                os.remove(p)
                gone += 1
        except OSError:
            pass
    return gone


_last = {}


def maybe_sweep(data_dir):
    """At most once a day, whenever a new picture is saved: no thread of its own (lightweight rule)."""
    if time.time() - _last.get(data_dir, 0) > 86400:
        _last[data_dir] = time.time()
        sweep(data_dir)


def clear(data_dir):
    """Empties the cache (only picture files Starboard made; folders stay)."""
    from . import posters
    _total.pop(data_dir, None)
    posters._missing.clear()  # items with no picture are looked for again (DASH-65)
    gone = 0
    for p in list(_files(data_dir)):
        try:
            os.remove(p)
            gone += 1
        except OSError:
            pass
    return gone
