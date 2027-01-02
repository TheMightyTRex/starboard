"""The Library: what Reelix holds, as walls of covers with an A to Z list, item pages and Search (DASH-163, DASH-162).

Reelix's list answers are large (every film with its files and details), so Starboard keeps its own slim index:
one file per tab in data/library/<tab>.json with only what a wall needs (id, title, sort key, letter, year, a
small poster address, one status word and one count). The index is read from disk for each request and never
held in memory. It is built in pages of 500, refreshed when a tab is opened and the index is older than five
minutes, and every 30 minutes while the Library has been used in the last hour. Nothing runs when nobody uses
the Library.

Item pages ask Reelix for one item at a time, kept for 60 seconds. Posters are fetched by the server only from
the image sites Reelix uses (TMDB, Open Library, Cover Art Archive) or from Reelix itself, at a small size, and
kept in data/posters/library (7 days, at most 400 files), so the browser never contacts an image site.
"""

import datetime as dt
import gc
import hashlib
import json
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

from . import logs, picture_cache, series_names, services
from . import tls

TABS = ("films", "tv", "music", "radio", "books", "audiobooks")  # the same as media-types.json (tests/test_media_types.py checks)
PAGE = 250  # items per request while building: about 0.35 MB of Reelix's answer, far under the 8 MB read cap,
# and small enough that reading it costs little memory (each Reelix list request costs about the same at any size)
STALE = 300  # a tab opened with an index older than this is refreshed in the background
REFRESH = 1800  # while in use, every 30 minutes
IN_USE = 3600  # the Library counts as in use for an hour after it was last opened
ITEM_SECONDS = 60
WALL_MAX = 200  # at most this many covers in one answer
INDEX_VERSION = 6  # 6: Space Odyssey kept and The Forever War named as Audiobookshelf does (DASH-1713); 5: one real series for each book (DASH-838); 2: the facts Search filters by (DASH-301); 3: audiobook narrators (DASH-261); 4: films' Jellyfin ids (DASH-480)
SEARCH_MAX = 500  # Search sends at most this many of each kind, with their facts, so the browser can filter them
LABELS = {"films": "Films", "tv": "TV", "music": "Music", "radio": "Radio", "books": "Books", "audiobooks": "Audiobooks"}  # the area words in media-types.json
NOUNS = {"films": ("film", "films"), "tv": ("series", "series"), "music": ("artist", "artists"),
         "radio": ("show", "shows"), "books": ("book", "books"), "audiobooks": ("audiobook", "audiobooks")}
STATUS = {  # Storyarr's status words: label and tone
    "in_library": ("In library", "success"),
    "partly": ("Partly in library", "info"),
    "wanted": ("Wanted", "neutral"),
    "not_released": ("Not released", "muted"),
    "not_monitored": ("Not followed", "muted"),
    "downloading": ("Downloading", "info"),
    "searching": ("Searching", "info"),
    "pending": ("Waiting for Reelix", "neutral"),  # added in Starboard, not yet in the Library's copy of Reelix's list (DASH-1030)
}
CHIPS = {  # filter chips for each tab: key, label
    "films": [("released", "Released"), ("coming", "Not released"), ("missing", "Wanted")],
    "tv": [("continuing", "Continuing"), ("ended", "Ended"), ("missing", "Wanted")],
    "music": [("complete", "In library"), ("missing", "Wanted")],
    "radio": [("in_library", "In library"), ("wanted", "Wanted"), ("podcast", "Podcasts"), ("radio_show", "Radio shows")],
    "books": [("in_library", "In library"), ("wanted", "Wanted"), ("not_released", "Not released")],
    "audiobooks": [("in_library", "In library"), ("wanted", "Wanted"), ("not_released", "Not released")],
}
GROUPS = {"films": "Collection", "tv": "Network", "radio": "Station", "books": "Series", "audiobooks": "Series",
          "books-authors": "Author", "audiobooks-authors": "Author", "audiobooks-narrators": "Narrator"}
IMAGE_HOSTS = ("image.tmdb.org", "covers.openlibrary.org", "coverartarchive.org",
               # Discover, Radio (12 November 2026): BBC Sounds' and Apple Podcasts' covers
               "ichef.bbci.co.uk", *(f"is{n}-ssl.mzstatic.com" for n in range(1, 6)))
POSTER_KEEP = 7 * 86400
POSTER_FILES = 400  # the least kept; the real limit follows the libraries (poster_limit)
POSTER_MARGIN = 50  # room for pictures of items added since the last count, and the larger page posters
BUSY = False  # poster(): the image site was busy or did not answer, so try again soon (None means it has no picture)
POSTER_BYTES = 400_000
_locks = {tab: threading.Lock() for tab in TABS}
_one_build = threading.Lock()  # one tab is built at a time, so opening Search does not read six lists at once
_building = set()
_again = set()  # tabs to build once more when the build now running ends (DASH-1029)
_state = {"used": 0.0, "tabs": {}, "thread": None, "errors": {}}
_state_lock = threading.Lock()

# Indexes read from disk are kept, parsed, for a short time after their last use (optimisation review, 13 November
# 2026): each wall page, filter and search read and parsed the whole file again, and folded every title for each
# search (10,000 films: a 2.7 MB file, about 94 ms a wall page and 166 ms a search here). Each is dropped KEEP_INDEX
# seconds after it was last used, by a thread that runs only while something is kept, so an unused Library still
# costs nothing. A kept index is shared: treat it as read only.
KEEP_INDEX = 120
_kept = {}  # path -> [stamp, index, last used]
_kept_lock = threading.Lock()
_sweeper = None
_sweep_now = threading.Event()  # set when everything is dropped, so the thread ends at once


def _stamp(path):
    st = os.stat(path)
    return st.st_mtime_ns, st.st_size


# Just added (DASH-1030) ---------------------------------------------------------------------------------------
# What was added in Starboard and is not yet in a tab's index file: a few records in one small file, merged into what the
# Library, Search and the overview read as greyed items "Waiting for Reelix". A record goes when the index holds the item
# or after a day; at most PENDING_MAX are kept. Nothing runs and nothing is asked: the next index build clears them.
PENDING_MAX = 50
PENDING_KEEP = 86400
_pending_lock = threading.Lock()
_merged = {}  # index path: (stamps, merged index)


def _pending_path(data_dir):
    return os.path.join(data_dir, "library", "pending.json")


def _pending_read(data_dir):
    try:
        with open(_pending_path(data_dir), encoding="utf-8") as f:
            got = json.load(f)
        return [r for r in got if isinstance(r, dict)] if isinstance(got, list) else []
    except (OSError, ValueError):
        return []


def _pending_write(data_dir, records):
    path = _pending_path(data_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(records[-PENDING_MAX:], f)
    os.replace(tmp, path)


def note_added(data_dir, tab, item_id, title, year=None, image="", detail=""):
    """Remembers one added item until the index holds it. Without Reelix's id there is nothing to open, so nothing is kept."""
    if not isinstance(item_id, int) or not title:
        return
    with _pending_lock:
        records = [r for r in _pending_read(data_dir) if not (r.get("tab") == tab and r.get("id") == item_id)]
        records.append({"tab": tab, "id": item_id, "title": str(title)[:200], "year": year if isinstance(year, int) else None,
                        "image": image if isinstance(image, str) and image.startswith("/api/library/lookup-poster?") else "", "detail": str(detail or "")[:200], "t": int(time.time())})
        _pending_write(data_dir, records)


def _with_pending(path, index):
    """The index with the items added since it was built. The same object when there are none."""
    data_dir = os.path.dirname(os.path.dirname(path))
    tab = os.path.basename(path)[:-5]
    try:
        stamp = _stamp(_pending_path(data_dir))
    except OSError:
        return index
    key = (stamp, id(index))
    with _pending_lock:
        hit = _merged.get(path)
        if hit and hit[0] == key:
            return hit[1]
        records = _pending_read(data_dir)
        have = {e.get("i") for e in index.get("items") or [] if isinstance(e, dict)}
        now = time.time()
        keep = [r for r in records if now - r.get("t", 0) < PENDING_KEEP and not (r.get("tab") in TABS and r.get("id") in have and r.get("tab") == tab)]
        if len(keep) != len(records):
            try:
                _pending_write(data_dir, keep)
                key = (_stamp(_pending_path(data_dir)), id(index))
            except OSError:
                pass
        mine = [r for r in keep if r.get("tab") == tab and r.get("id") not in have]
        if not mine:
            _merged[path] = (key, index)
            return index
        extra = []
        for r in mine:
            e = _entry(r["id"], r["title"], "", r.get("year"), "", "pending", "", r.get("t", 0), ["pending"], r.get("detail", ""))
            e["pu"] = r.get("image", "")
            extra.append(e)
        merged = dict(index, items=sorted([*index["items"], *extra], key=lambda e: (e["l"] != "#", e["s"], e["i"])))
        merged.pop("_folded", None)
        _merged[path] = (key, merged)
        return merged


def _read_index(path):
    """The index at path with what was added since (DASH-1030). Raises OSError or ValueError as reading the file does."""
    return _with_pending(path, _read_raw(path))


def _read_raw(path):
    """The parsed index file at path ({built, v, items}), from the kept copy while the file is unchanged. Raises
    OSError or ValueError as reading the file does."""
    global _sweeper
    stamp = _stamp(path)
    with _kept_lock:
        hit = _kept.get(path)
        if hit and hit[0] == stamp:
            hit[2] = time.time()
            return hit[1]
    with open(path, encoding="utf-8") as f:
        index = json.load(f)
    if not isinstance(index, dict):
        raise ValueError("Not a Library index")
    with _kept_lock:
        _kept[path] = [stamp, index, time.time()]
        if _sweeper is None:
            _sweeper = threading.Thread(target=_sweep, name="library-kept", daemon=True)
            _sweeper.start()
    return index


def _sweep():
    """Drops kept indexes not used for KEEP_INDEX seconds; ends when none is left."""
    global _sweeper
    while True:
        _sweep_now.wait(KEEP_INDEX / 2)
        with _kept_lock:
            _sweep_now.clear()
            for path in [p for p, hit in _kept.items() if time.time() - hit[2] > KEEP_INDEX]:
                del _kept[path]
            if not _kept:
                _sweeper = None
                return


def _drop_kept(path=None):
    with _kept_lock:
        if path is None:
            _kept.clear()
            _sweep_now.set()
        else:
            _kept.pop(path, None)


def _folded(index):
    """Each item's title and line below it, folded for matching, worked out once for a kept index."""
    got = index.get("_folded")
    if got is None or len(got) != len(index["items"]):
        got = [fold(e.get("t")) + "\n" + fold(e.get("m", "")) for e in index["items"]]
        index["_folded"] = got  # a new list each time, never changed after: safe to share between requests
    return got


def _matching(index, words):
    """The items whose title or line below it holds every word (already folded), in index order."""
    return [e for e, f in zip(index["items"], _folded(index)) if all(w in f for w in words)]


# Letters and sort keys -------------------------------------------------------------------------------------

def fold(text):
    """Lower case, accents folded: 'Émile' -> 'emile'."""
    return "".join(c for c in unicodedata.normalize("NFD", str(text or "")) if unicodedata.category(c) != "Mn").lower()


def sort_key(title, given=""):
    """The title as it sorts: no leading The, A or An, accents folded, no leading punctuation."""
    key = fold(given or title).strip()
    key = re.sub(r"^(the|a|an)\s+", "", key)
    return re.sub(r"^[^\w]+", "", key)


def letter(key):
    first = key[:1].upper()
    return first if "A" <= first <= "Z" else "#"


# Posters ---------------------------------------------------------------------------------------------------

def small(url, size="wall"):
    """The same picture at a small size: TMDB w185 on walls and w342 on pages, Open Library -M."""
    if not isinstance(url, str) or not url:
        return ""
    url = re.sub(r"/t/p/(w\d+|original)/", "/t/p/w185/" if size == "wall" else "/t/p/w342/", url)
    url = re.sub(r"-L\.jpg$", "-M.jpg", url)
    return url


def poster_allowed(url, reelix_base="", hosts=()):
    """Only https from the image sites Reelix uses, or Reelix's own address (an image it serves itself)."""
    try:
        u = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    if u.username or u.password:
        return False
    if u.scheme == "https" and ((u.hostname or "").lower() in IMAGE_HOSTS or (u.hostname or "").lower() in hosts):  # hosts: a plug-in's own (API 1.29)
        return True
    if reelix_base:
        r = urllib.parse.urlsplit(reelix_base)
        return (u.scheme, u.hostname, u.port) == (r.scheme, r.hostname, r.port) and u.scheme in ("http", "https")
    return False


def image_url(url, hosts=()):
    """The address to fetch for a picture on an image site, or None when it is refused (CodeQL #91). Only https on the
    usual port, to an image site or a host the plug-in names that is a real site name (never an address, localhost or
    a home name), and only when every address the name points to is on the internet: never this computer, the home
    network or link-local space such as a cloud metadata service. The host in the answer is taken from the allow-list,
    not from the address asked for. Raises plugin_fetch.Failed when the name cannot be looked up just now."""
    from . import plugin_fetch
    allowed = tuple(IMAGE_HOSTS) + tuple(h for h in hosts if isinstance(h, str) and not plugin_fetch.host_problem(h))
    try:
        host, rest = plugin_fetch.parse(url, allowed)
        plugin_fetch.resolve(host)
    except plugin_fetch.Refused:
        return None
    return "https://" + allowed[allowed.index(host)] + rest


class _ImagesOnly(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to another image site (Cover Art Archive sends pictures from archive.org), and only when
    that site's name points to public addresses."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from . import plugin_fetch
        host = (urllib.parse.urlsplit(newurl).hostname or "").lower()
        if not newurl.startswith("https://") or not (host in IMAGE_HOSTS or host == "archive.org" or host.endswith(".archive.org")):
            return None
        try:
            plugin_fetch.resolve(host)
        except (plugin_fetch.Refused, plugin_fetch.Failed):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_image_opener = tls.opener(_ImagesOnly)


def poster(data_dir, url, reelix=None, size="wall", hosts=()):
    """(bytes, content type) of a small poster, kept on disk, or None. url is the address from the index."""
    base = (reelix or {}).get("url", "").rsplit("/api/v1", 1)[0]
    url = small(url, size)
    if not poster_allowed(url, base, hosts):
        return None
    folder = os.path.join(data_dir, "posters", "library")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    path = os.path.join(folder, hashlib.sha256(url.encode()).hexdigest()[:32] + ".img")
    keep = picture_cache.enabled()  # DASH-1028: with the cache off, nothing is read from or written to the disk
    try:
        age = time.time() - os.path.getmtime(path)
        if keep and age < POSTER_KEEP:
            with open(path, "rb") as f:
                raw = f.read()
            if not raw:  # the site had no picture: ask again only after a day
                if age < 86400:
                    return None
            else:
                kind, _, body = raw.partition(b"\n")
                return body, kind.decode()
    except (OSError, UnicodeDecodeError):
        pass
    headers = {"User-Agent": services.USER_AGENT, "Accept": "image/*"}
    own = base and url.startswith(base + "/api/v1/")
    if own:  # a picture Reelix serves itself (radio artwork) needs the key; it never leaves Reelix's address
        headers["X-Api-Key"] = reelix.get("api_key", "")
        fetch = base + url[len(base):]  # the owner's own Reelix address, set in Settings
    else:
        from . import plugin_fetch
        try:
            fetch = image_url(url, hosts)
        except plugin_fetch.Failed:
            return BUSY  # the name did not look up just now: try again soon
        if not fetch:
            return None
    req = urllib.request.Request(fetch, headers=headers)
    data = b""
    try:
        opener = tls.opener() if own else _image_opener
        with picture_cache.FETCHES, opener.open(req, timeout=8) as resp:  # checked by poster_allowed and image_url  # nosec B310
            kind = (resp.headers.get("Content-Type") or "").split(";")[0].strip()
            if kind in ("image/jpeg", "image/png", "image/webp", "image/gif"):
                data = resp.read(POSTER_BYTES + 1)
            else:
                return BUSY  # an answer that is not a picture (a busy or blocking page): asked again soon, not remembered
    except urllib.error.HTTPError as e:
        if e.code != 404:
            return BUSY  # busy or refused: try again soon
    except (urllib.error.URLError, OSError, ValueError):
        return BUSY
    if not keep:
        return (data, kind) if data and len(data) <= POSTER_BYTES else None
    if not data or len(data) > POSTER_BYTES:
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb"):
            pass  # remembered as "no picture" for a day
        return None
    tmp = path + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
        f.write(kind.encode() + b"\n" + data)
    os.replace(tmp, path)
    _prune(folder, poster_limit(data_dir), len(data))
    return data, kind


_limit = {}  # data folder -> (counted at, limit)


def poster_limit(data_dir):
    """How many pictures the cache keeps: one for every item with a poster in every library, every network logo,
    and a margin (owner, 10 November 2026: the cache matches each library). Counted again at most every 10 minutes,
    and at once when a library's list is rebuilt."""
    hit = _limit.get(data_dir)
    if hit and time.time() - hit[0] < 600:
        return hit[1]
    count = 0
    for tab in TABS:
        try:
            with open(_path(data_dir, tab), encoding="utf-8") as f:
                count += sum(1 for e in json.load(f).get("items", []) if isinstance(e, dict) and e.get("p"))
        except (OSError, ValueError, AttributeError):
            pass
    from . import networks
    count += sum(1 for v in networks.known(data_dir).values() if isinstance(v, dict) and v.get("url"))
    limit = max(POSTER_FILES, count + POSTER_MARGIN)
    _limit[data_dir] = (time.time(), limit)
    return limit


def _prune(folder, limit=POSTER_FILES, added=0):
    """The cache's size limit holds, oldest first (DASH-1028, replacing the count limit), and pictures unused for four
    weeks go."""
    data_dir = os.path.dirname(os.path.dirname(folder))
    picture_cache.maybe_sweep(data_dir)
    picture_cache.stored(data_dir, added)


# Reading Reelix --------------------------------------------------------------------------------------------

def reelix_of(all_services):
    """The first Reelix with a saved key, or None."""
    found = services.reelix_native(all_services)
    return found[0] if found else None


def _pages(reelix, path, params=None):
    """Every item of a paged list, PAGE at a time; each page is turned into slim entries by the caller."""
    page = 1
    while True:
        answer = services._api(reelix, path, dict(params or {}, page=page, page_size=PAGE), timeout=30) or {}
        items = answer.get("items") or []
        yield items
        if len(items) < PAGE or page * PAGE >= int(answer.get("total") or 0):
            return
        page += 1


def _added(value):
    try:
        return int(dt.datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp())
    except ValueError:
        return 0


def _entry(item_id, title, sort_title, year, image, status, count, added, filters, meta="", groups=()):
    key = sort_key(title, sort_title)
    return {"i": item_id, "t": title or "Untitled", "s": key, "l": letter(key), "y": year or None, "p": image or "",
            "w": status, "c": count, "a": added, "f": filters, "m": meta, "g": [g for g in groups if g]}


# Search filters (DASH-301): a few short facts kept with each entry, so Search can filter by them without asking
# Reelix again: genres (at most four), the language, the rating (certification), followed or not, below the quality
# wanted, released or coming soon, and for radio where it comes from. Only what is known is kept.
LANGS3 = {"eng": "en", "fre": "fr", "fra": "fr", "ger": "de", "deu": "de", "spa": "es", "ita": "it", "por": "pt", "pol": "pl",
          "heb": "he", "jpn": "ja", "kor": "ko", "chi": "zh", "zho": "zh", "rus": "ru", "dut": "nl", "nld": "nl", "swe": "sv",
          "nor": "no", "dan": "da", "fin": "fi", "ara": "ar", "hin": "hi", "tur": "tr", "gre": "el", "ell": "el", "cze": "cs",
          "ces": "cs", "hun": "hu", "ice": "is", "isl": "is", "gle": "ga", "wel": "cy", "cym": "cy", "gla": "gd", "ukr": "uk"}
RADIO_SOURCES = {"bbc": "BBC Sounds", "apple": "Podcasts", "podcastindex": "Podcasts", "archive": "Internet Archive"}


def lang(code):
    """A two-letter language code where there is one ("eng" and "en" are both "en"), or ""."""
    code = str(code or "").strip().lower()[:12]
    if not re.match(r"^[a-z]{2,3}(-[a-z0-9]{2,8})?$", code):
        return ""
    base = code.split("-")[0]
    return LANGS3.get(base, base)


def radio_source(provider, podcast=False, station=""):
    return RADIO_SOURCES.get(str(provider or "").lower()) or ("Podcasts" if podcast else station or "")


def _facts(e, genres=(), language="", rating="", followed=None, below=False, release="", source=""):
    g = [str(x)[:40] for x in genres or [] if x][:4]
    for key, value in (("ge", g), ("la", lang(language)), ("ce", str(rating or "")[:12]), ("rl", release), ("so", str(source or "")[:60])):
        if value:
            e[key] = value
    if followed is not None:
        e["fo"] = 1 if followed else 0
    if below:
        e["cu"] = 1
    return e


def _plural(n, one, many):
    return f"{n:,} {one if n == 1 else many}"


def _film(m):
    has = bool(m.get("has_file"))
    released = m.get("status") == "released" or has
    status = "in_library" if has else ("wanted" if released and m.get("monitored", True) else
                                       "not_released" if not released else "not_monitored")
    filters = ["released"] if released else ["coming"]
    if released and not has:
        filters.append("missing")
    coll = (m.get("collection") or {}).get("title") or ""
    e = _entry(m["id"], m.get("title"), m.get("sort_title"), m.get("year"), (m.get("images") or {}).get("poster"),
               status, "", _added(m.get("added")), filters, str(m.get("year") or ""), [coll])
    return _facts(e, m.get("genres"), m.get("original_language"), m.get("certification"), m.get("monitored", True),
                  has and (m.get("movie_file") or {}).get("cutoff_met") is False, "released" if released else "coming")


def _series(s):
    st = s.get("statistics") or {}
    have, total = int(st.get("episode_file_count") or 0), int(st.get("episode_count") or 0)
    status = "in_library" if total and have >= total else "partly" if have else "wanted" if total else "not_released"
    filters = ["continuing" if s.get("status") in ("continuing", "upcoming") else "ended"]
    if have < total:
        filters.append("missing")
    years = str(s.get("year") or "")
    if s.get("status") == "ended" and (s.get("last_aired") or "")[:4] and (s.get("last_aired") or "")[:4] != years:
        years += f" to {s['last_aired'][:4]}"
    elif s.get("status") in ("continuing", "upcoming") and years:
        years += " to now"
    meta = " · ".join(x for x in (s.get("network") or "", years) if x)
    e = _entry(s["id"], s.get("title"), s.get("sort_title"), s.get("year"), (s.get("images") or {}).get("poster"),
               status, f"{have:,} of {total:,} episodes" if total else "", _added(s.get("added")), filters, meta,
               [s.get("network") or ""])
    coming = s.get("status") == "upcoming" or (not total and s.get("status") != "ended")
    return _facts(e, s.get("genres"), s.get("original_language"), s.get("certification"), s.get("monitored", True),
                  release="coming" if coming else "released")


def narrators(text):
    """The narrators of an audiobook from Reelix's one line ("A, B and C"), each once, at most six (DASH-261)."""
    out = []
    for part in re.split(r"\s*(?:,|;|&|\band\b)\s*", str(text or "")):
        name = part.strip()[:80]
        if name and name.lower() not in (x.lower() for x in out):
            out.append(name)
    return out[:6]


def _book(b, fmt, today):
    has = bool(b.get(f"{fmt}_file"))
    if not has and not b.get(f"monitored_{fmt}"):
        return None  # not in this format at all
    released = not b.get("release_date") or b["release_date"] <= today
    status = "in_library" if has else "wanted" if released else "not_released"
    groups = [s.get("title") for s in b.get("series") or []]
    entry = _entry(b["id"], b.get("title"), b.get("sort_title"), b.get("year"), (b.get("images") or {}).get("poster"),
                   status, "", _added(b.get("added")), [status], b.get("author_name") or "", groups)
    entry["au"] = b.get("author_name") or ""
    if fmt == "audiobook":
        read_by = narrators((b.get("audiobook_file") or {}).get("narrator"))
        if read_by:
            entry["na"] = read_by
    return _facts(entry, b.get("genres"), b.get("language"), "", bool(b.get(f"monitored_{fmt}")),
                  has and (b.get(f"{fmt}_file") or {}).get("cutoff_met") is False, "released" if released else "coming")


def _artist(a):
    st = a.get("statistics") or {}
    have, total = int(st.get("track_file_count") or 0), int(st.get("track_count") or 0)
    status = "in_library" if total and have >= total else "partly" if have else "wanted"
    e = _entry(a["id"], a.get("name"), a.get("sort_name"), None, (a.get("images") or {}).get("poster"), status,
               _plural(int(st.get("album_count") or 0), "album", "albums"), _added(a.get("added")),
               ["complete" if total and have >= total else "missing"], a.get("disambiguation") or a.get("country") or "")
    return _facts(e, a.get("genres"), followed=a.get("monitored", True), release="released")


PODCAST_SOURCES = ("podcastindex", "apple")  # Podcasts (DASH-319): shows from a podcast directory, or a feed with no station


def is_podcast(r):
    return r.get("provider") in PODCAST_SOURCES or (not r.get("station_name") and bool(r.get("feed_url")))


def _show(r, base):
    st = r.get("statistics") or {}
    have, wanted = int(st.get("in_library_count") or 0), int(st.get("wanted_count") or 0)
    status = "in_library" if have and not wanted else "partly" if have else "wanted" if wanted else "not_released"
    podcast = is_podcast(r)
    filters = (["in_library"] if have else []) + (["wanted"] if wanted else []) + (["podcast"] if podcast else ["radio_show"])
    art = f"{base}/api/v1/radio/shows/{int(r['id'])}/artwork" if r.get("has_artwork") else ""
    e = _entry(r["id"], r.get("title"), r.get("sort_title"), (r.get("first_broadcast") or "")[:4] or None, art, status,
               _plural(have, "episode", "episodes") if have else "", _added(r.get("added_at")), filters,
               r.get("station_name") or "", [r.get("station_name") or ("Podcasts" if podcast else "")])
    return _facts(e, followed=r.get("follow", "all") != "none", release="released",
                  source=radio_source(r.get("provider"), podcast, r.get("station_name") or ""))


BELOW_PAGES = 20  # at most 20 pages of 250 episodes below the quality wanted
BELOW_KEEP = 6 * 3600  # measured 13 November 2026 on the owner's Reelix: 4,906 episodes, 20 pages, 21.7 s in all, so
# the answer is kept for six hours and the TV index's 30-minute rebuilds do not ask again


def _series_below(reelix):
    """The series with an episode below the quality wanted (Search's Below the quality wanted, DASH-301), read while
    the TV index is built in the background, never while someone searches. Nothing when Reelix cannot say."""
    def ask():
        found = set()
        for n, page in enumerate(_pages(reelix, "/wanted/cutoff", {"kind": "episode"})):
            found.update(x.get("series_id") for x in page if isinstance(x, dict) and x.get("series_id"))
            if n + 1 >= BELOW_PAGES:
                break
        return found
    try:
        return services.cached("library-series-below", BELOW_KEEP, ask)
    except Exception:  # noqa: BLE001 - an older Reelix, or one that does not answer: the filter has nothing to show
        return set()


def build(reelix, tab, jellyfin_ids=None):
    """Reads one tab from Reelix and returns its slim entries, sorted A to Z. jellyfin_ids (films): Jellyfin's films
    from jellyfin_play.film_ids(), so each film Jellyfin has keeps its Jellyfin id for Play (DASH-480)."""
    from .mediaservers.jellyfin import play as jellyfin_play
    out = []
    today = dt.date.today().isoformat()
    base = reelix["url"].rsplit("/api/v1", 1)[0]
    if tab == "films":
        for page in _pages(reelix, "/movies", {"sort": "title"}):
            for m in page:
                e = _film(m)
                jid = jellyfin_play.match(jellyfin_ids or {}, m.get("tmdb_id"), m.get("imdb_id"))
                if jid:
                    e["jf"] = jid
                out.append(e)
    elif tab == "tv":
        for page in _pages(reelix, "/series", {"sort": "title"}):
            out.extend(_series(s) for s in page)
        below = _series_below(reelix)
        for e in out:
            if e["i"] in below:
                e["cu"] = 1
    elif tab in ("books", "audiobooks"):
        fmt = "ebook" if tab == "books" else "audiobook"
        for page in _pages(reelix, "/books"):
            out.extend(e for e in (_book(b, fmt, today) for b in page) if e)
        series_names.tidy(out)  # one real series for each book: no imprints, marketing or other languages (DASH-838)
    elif tab == "music":
        for page in _pages(reelix, "/artists", {"sort": "sort_name"}):
            out.extend(_artist(a) for a in page)
    elif tab == "radio":
        try:
            for page in _pages(reelix, "/radio/shows", {"followed": "true"}):
                out.extend(_show(r, base) for r in page)
        except services.ServiceError as e:
            if e.status != 404:  # a Reelix without radio: an empty tab
                raise
    out.sort(key=lambda e: (e["l"] != "#", e["s"], e["i"]))  # # first, then A to Z, as the letter row
    return out


def _give_back():
    """Hands the memory used while reading Reelix's lists back to the system (glibc keeps it otherwise). ctypes is
    loaded here, after the first build, not when Starboard starts, so an unused Library costs nothing at idle."""
    gc.collect()
    try:
        import ctypes  # noqa: PLC0415
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (ImportError, AttributeError, OSError):
        pass  # not glibc (such as Alpine's musl): the memory is still freed for Python to use again


def _path(data_dir, tab):
    return os.path.join(data_dir, "library", f"{tab}.json")


def _write(data_dir, tab, entries, server=""):
    folder = os.path.join(data_dir, "library")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    path = _path(data_dir, tab)
    tmp = path + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump({"built": int(time.time()), "v": INDEX_VERSION, **({"ms": server} if server else {}), "items": entries}, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, path)


_warming = set()


def warm(data_dir, reelix, tab, urls, pause=0.3):
    """Fetches a library's posters that are not kept yet, one at a time with a short pause, in the background, so
    the page shows them at once instead of waiting for each (issue #5). Light: one small picture at a time, only the
    ones missing, and only once per rebuild. Skipped while posters are switched off."""
    if tab in _warming or not urls:
        return

    def run():
        try:
            try:  # read only: the running Starboard owns its settings file
                with open(os.path.join(data_dir, "config.json"), encoding="utf-8") as f:
                    if json.load(f).get("show_posters", True) is False:
                        return
            except (OSError, ValueError, AttributeError):
                pass
            for url in urls:
                path = os.path.join(data_dir, "posters", "library", hashlib.sha256(small(url, "wall").encode()).hexdigest()[:32] + ".img")
                if os.path.exists(path):
                    continue
                if poster(data_dir, url, reelix, "wall") is BUSY:
                    time.sleep(5)  # the image site is busy: slow down
                time.sleep(pause)
        finally:
            _warming.discard(tab)

    _warming.add(tab)
    threading.Thread(target=run, name=f"posters-{tab}", daemon=True).start()


def build_and_write(data_dir, reelix, tab):
    """Reads one tab from Reelix and writes its index file: {"count", "posters"}. The running server does this in a
    short-lived process (child.py, DASH-79), so the memory used reading Reelix's lists is given back when it ends."""
    from .mediaservers.jellyfin import play as jellyfin_play
    server, ids = jellyfin_play.index_ids(data_dir) if tab == "films" else ("", None)
    entries = build(reelix, tab, ids)
    _write(data_dir, tab, entries, server)
    return {"count": len(entries), "posters": [e["p"] for e in entries if isinstance(e, dict) and e.get("p")]}


def refresh(data_dir, reelix, tab):
    """Builds one tab's index now. Only one build per tab runs at a time; a second caller waits for it."""
    from . import child
    with _locks[tab], _one_build:
        started = time.time()
        try:
            got = child.run("library", {"data_dir": data_dir, "reelix": reelix, "tab": tab}, timeout=1800)
        except services.ServiceError as e:
            with _state_lock:
                _state["errors"][tab] = str(e)
            raise
        _drop_kept(_path(data_dir, tab))
        _limit.pop(data_dir, None)
        warm(data_dir, reelix, tab, got["posters"])
        _give_back()
        with _state_lock:
            _state["errors"].pop(tab, None)
        logs.detail("library", f"{LABELS[tab]} index: {got['count']} items in {round((time.time() - started) * 1000)} ms")
        return got["count"]


def _refresh_quietly(data_dir, reelix, tab):
    """Builds the tab; when something was added while it ran (`_again`), builds once more, so an item added during a
    build is never left out until the half-hourly rebuild (DASH-1029)."""
    while True:
        try:
            refresh(data_dir, reelix, tab)
        except Exception as e:  # noqa: BLE001 - a background refresh must never stop the server; the error is shown on the page
            logs.detail("library", f"{LABELS[tab]} index not refreshed: {e}")
        with _state_lock:
            if tab in _again:
                _again.discard(tab)
                continue
            _building.discard(tab)
            return


def _background(data_dir, reelix, tab):
    with _state_lock:
        if tab in _building:
            _again.add(tab)  # a build is running and may have read Reelix before the change: build once more after it
            return
        _building.add(tab)
    threading.Thread(target=_refresh_quietly, args=(data_dir, reelix, tab), daemon=True, name=f"library-{tab}").start()


def _keeper(data_dir, get_reelix):
    """Every few minutes while the Library is in use: rebuild the tabs used in the last hour every 30 minutes.
    Ends itself an hour after the Library was last opened, so nothing runs when nobody uses it."""
    while True:
        time.sleep(120)
        with _state_lock:
            idle = time.time() - _state["used"] > IN_USE
            tabs = [t for t, used in _state["tabs"].items() if time.time() - used < IN_USE]
            if idle:
                _state["thread"] = None
                return
        reelix = get_reelix()
        if not reelix:
            continue
        for tab in tabs:
            try:
                age = time.time() - os.path.getmtime(_path(data_dir, tab))
            except OSError:
                age = REFRESH
            if age >= REFRESH:
                _background(data_dir, reelix, tab)


def used(data_dir, tab, get_reelix):
    """Marks the Library as in use, and starts the keeper thread if it is not running."""
    with _state_lock:
        _state["used"] = time.time()
        if tab:
            _state["tabs"][tab] = time.time()
        if _state["thread"] is None:
            _state["thread"] = threading.Thread(target=_keeper, args=(data_dir, get_reelix), daemon=True, name="library-keeper")
            _state["thread"].start()


def load(data_dir, reelix, tab):
    """The tab's index: from disk, built first when there is none, refreshed in the background when stale."""
    path = _path(data_dir, tab)
    try:
        age = time.time() - os.path.getmtime(path)
    except OSError:
        age = None
    if age is None:
        refresh(data_dir, reelix, tab)
    elif age > STALE:
        _background(data_dir, reelix, tab)
    index = _read_index(path)
    if age is not None and age <= STALE and index.get("v") != INDEX_VERSION:
        _background(data_dir, reelix, tab)  # built by an older Starboard: served now, rebuilt with the new facts
    return index


def forget(data_dir):
    """Removes the index files, so the next visit builds them again (after Reelix changes)."""
    for tab in TABS:
        try:
            os.remove(_path(data_dir, tab))
        except OSError:
            pass
    _drop_kept()


# Walls -----------------------------------------------------------------------------------------------------

def _for_server(index, data, data_dir, reelix, tab):
    """The films index with Play ids only when they came from the media server in use (DASH-566). After a switch the ids are
    the old server's, so they are left out and the index is built again in the background, from the new one."""
    from . import mediaserver
    now = mediaserver.active_id(data)
    if (index.get("ms") or mediaserver.DEFAULT) == now or not any(isinstance(e, dict) and e.get("jf") for e in index.get("items") or []) and now == "":
        return index
    _background(data_dir, reelix, tab)
    return {**index, "items": [{k: v for k, v in e.items() if k != "jf"} if isinstance(e, dict) else e for e in index.get("items") or []]}


def _card(tab, e):
    word = STATUS.get(e["w"], ("", "muted"))
    return {"id": e["i"], "title": e["t"], "meta": e.get("m", ""), "count": e.get("c", ""), "letter": e["l"],
            "status": word[0], "tone": word[1], "have": e["w"] in ("in_library", "partly"),  # not had: a faded cover
            "poster": e["pu"] if e.get("pu") else f"/api/library/poster?tab={tab}&id={e['i']}" if e.get("p") else "", **({"jf": e["jf"]} if e.get("jf") else {})}


def wall(index, tab, q="", chip="", sort="az", group="", offset=0, limit=40, until="", by="", arrived=None):
    """One page of a wall: the covers, the letters there are, the chips with counts and how many match."""
    items = index["items"]
    total = len(items)
    if tab == "books" and group and by != "authors":  # an opened series lists only the books you own (17 December 2026)
        items = [e for e in items if e.get("w") == "in_library"]
    if group:
        g = group.lower()
        if by == "authors":
            items = [e for e in items if e.get("au", "").lower() == g]
        elif by == "narrators":  # a narrator's page: everything they read (DASH-261)
            items = [e for e in items if any(x.lower() == g for x in e.get("na") or [])]
        else:
            items = [e for e in items if any(x.lower() == g for x in e.get("g") or [])]
    if q:
        hits = {id(e) for e in _matching(index, fold(q).split())}
        items = [e for e in items if id(e) in hits]
    counts = {key: sum(1 for e in items if key in e["f"]) for key, _ in CHIPS.get(tab, [])}
    if chip:
        items = [e for e in items if chip in e["f"]]
    if sort == "added":  # what arrived last (Reelix's imports), then when Reelix listed it (DASH-303), as Search's start
        arrived = arrived or {}
        items = sorted(items, key=lambda e: -max(arrived.get((tab, e["i"]), 0), e.get("a") or 0))
    elif sort == "year":
        items = sorted(items, key=lambda e: -(int(e.get("y") or 0)))
    letters = sorted({e["l"] for e in items}) if sort == "az" else []
    if until and sort == "az":  # the A to Z list: start the page at the letter's first title
        rank = (lambda x: "" if x == "#" else x)  # # sorts before A
        offset = next((n for n, e in enumerate(items) if rank(e["l"]) >= rank(until)), len(items))
    limit = min(limit, WALL_MAX)
    page = items[offset:offset + limit]
    return {"items": [_card(tab, e) for e in page], "offset": offset, "shown": len(items), "total": total,
            "letters": letters, "built": index.get("built"),
            "chips": [{"key": k, "label": label, "count": counts[k]} for k, label in CHIPS.get(tab, [])]}


# Groups drawn as banners with a completion ring (owner, 12 November 2026): Films, Collections, and Audiobooks, Series
# and Authors.
BANNER_TABS = ("films", "audiobooks", "books")  # Books since 12 November 2026


def groups(index, tab, kind=""):
    """The groups of a tab (collections, networks, stations, book series, authors) with how many items each."""
    found = {}
    for e in index["items"]:
        if tab == "books" and kind != "authors" and e.get("w") != "in_library":  # the Series page: only books you own (17 December 2026)
            continue
        names = [e.get("au", "")] if kind == "authors" else e.get("na") or [] if kind == "narrators" else e.get("g") or []
        for name in names:
            if name:
                g = found.setdefault(name.lower(), {"name": name, "count": 0, "have": 0, "poster": ""})
                g["count"] += 1
                g["have"] += e["w"] == "in_library"
                if not g["poster"] and e.get("p"):
                    g["poster"] = f"/api/library/poster?tab={tab}&id={e['i']}"
                if tab in BANNER_TABS:  # banners (12 November 2026): each item, in release order
                    g.setdefault("_films", []).append(e)
    out = sorted(found.values(), key=lambda g: sort_key(g["name"]))
    for g in out:
        g["letter"] = letter(sort_key(g["name"]))
        films = sorted(g.pop("_films", []), key=lambda e: (str(e.get("y") or "9999"), sort_key(e.get("t") or "")))
        if films:
            years = [str(e["y"]) for e in films if e.get("y")]
            g["years"] = (years[0] if years[0] == years[-1] else f"{years[0]} to {years[-1]}") if years else ""
            g["films"] = [{"title": e.get("t") or "", "year": str(e.get("y") or ""), "have": e["w"] == "in_library",
                           "poster": f"/api/library/poster?tab={tab}&id={e['i']}" if e.get("p") else ""} for e in films[:6]]
    return out


def find(index, item_id):
    return next((e for e in index["items"] if e["i"] == item_id), None)


# Item pages ------------------------------------------------------------------------------------------------

def _minutes(n):
    if not n:
        return ""
    h, m = divmod(int(n), 60)
    return f"{h} h {m} min" if h else f"{m} min"


def _date(text):
    try:
        d = dt.date.fromisoformat(str(text)[:10])
        return f"{d.day} {d:%B} {d.year}"
    except ValueError:
        return ""


def _fact(label, value):
    """One fact on an item's summary; Narrated by links each narrator to their page (DASH-261)."""
    fact = {"label": label, "value": str(value)}
    if label == "Narrated by":
        fact["links"] = [{"text": n, "href": f"/library-audiobooks.html?group={urllib.parse.quote(n)}&by=narrators"}
                         for n in narrators(value)]
    return fact


def _row(number, title, when, status, poster="", href="", note="", **extra):
    word = STATUS.get(status, ("", "muted"))
    return {"number": number, "title": title or "Untitled", "date": _date(when) if when else "", "status": word[0],
            "tone": word[1], "poster": poster, "href": href, "note": note, **extra}


def _queue(reelix):
    """What Reelix is downloading now: {("movie", id) or ("episode", id)}, for Downloading on item pages."""
    try:
        answer = services._api(reelix, "/queue", timeout=10) or []
    except services.ServiceError:
        return set()
    items = answer.get("items") if isinstance(answer, dict) else answer
    out = set()
    for q in items or []:
        media = q.get("media") or {}
        if media.get("kind") == "movie":
            out.add(("movie", media.get("id")))
        for ep in q.get("episodes") or []:
            out.add(("episode", ep.get("id")))
    return out


def _open(reelix, path):
    return {"label": "Open in Reelix", "href": reelix["link"].rstrip("/") + path}


def _seasons(seasons):
    """Episodes grouped by season, numbered seasons first, then Specials (season 0). The newest season opens; the
    page shows the others closed, so a long series is not one long list."""
    order = sorted(n for n in seasons if n) + ([0] if 0 in seasons else [])
    newest = max((n for n in seasons if n), default=0)
    out = []
    for n in order:
        rows = seasons[n]
        have = sum(1 for r in rows if r["status"] == STATUS["in_library"][0])
        wanted = sum(1 for r in rows if r.get("can_get"))
        jf = [r for r in rows if r.get("jf")]
        out.append({"heading": f"Season {n}" if n else "Specials", "season": n, "missing": wanted,
                    "watched": {"watched": all(r["watched"] for r in jf), "ids": [r["jf"] for r in jf]} if jf else None,
                    "meta": f"{have:,} of {len(rows):,} in your library", "open": n == newest, "rows": rows})
    return out


def item(data_dir, reelix, tab, item_id, cfg=None):
    """One item's page: header, facts and its list (episodes, reading order, albums, collection). With cfg, films and
    series also say what you have watched, from Jellyfin (watched.py, DASH-276)."""
    from .mediaservers.jellyfin import watched as _watched
    item_id = int(item_id)
    today = dt.date.today().isoformat()
    poster = f"/api/library/poster?tab={tab}&id={item_id}&size=page"
    if tab == "films":
        m = services._api(reelix, f"/movies/{item_id}") or {}
        e = _film(m)
        facts = [("Year", m.get("year")), ("Length", _minutes(m.get("runtime_minutes"))), ("Certificate", m.get("certification")),
                 ("Studio", m.get("studio")), ("Genres", ", ".join(m.get("genres") or [])),
                 ("In cinemas", _date(m.get("in_cinemas"))), ("Digital release", _date(m.get("digital_release"))),
                 ("Quality", ((m.get("movie_file") or {}).get("quality_name") or "")),
                 ("Collection", (m.get("collection") or {}).get("title"))]
        downloading = ("movie", item_id) in _queue(reelix)
        out = {"title": m.get("title"), "meta": [x for x in (str(m.get("year") or ""), _minutes(m.get("runtime_minutes")),
                                                             m.get("certification") or "") if x],
               "overview": m.get("overview") or "", "status": "downloading" if downloading else e["w"], "progress": None,
               "open": _open(reelix, f"/movies/{item_id}"),
               # DASH-276, DASH-206: what Starboard can do with it here.
               "can": {"get": not m.get("has_file") and not downloading, "follow": bool(m.get("monitored")), "delete": True, "change": True,
                       "has_file": bool(m.get("has_file"))}}
        w = _watched.film(cfg, m.get("tmdb_id")) if cfg else None
        out["watched"] = {"watched": w["watched"], "ids": [w["id"]], "user": w["user"]} if w else None
        out["jf"] = w["id"] if w else ""  # Play in Jellyfin (DASH-480): the same lookup gives its Jellyfin id
        lists = []
        coll = m.get("collection") or {}
        if coll.get("id"):
            found = next((c for c in services.cached("library-collections", 600, lambda: services._api(reelix, "/collections") or [])
                          if c.get("id") == coll["id"]), None)
            if found:
                rows = [_row(str(x.get("year") or ""), x.get("title"), "", "in_library" if x.get("has_file") else
                             "wanted" if x.get("movie_id") else "not_monitored",
                             href=f"/library-film.html?id={x['movie_id']}" if x.get("movie_id") else "",
                             note="" if x.get("movie_id") else "Not added") for x in found.get("movies") or []]
                lists.append({"key": "collection", "label": "Collection", "heading": found.get("title"), "rows": rows})
    elif tab == "tv":
        s = services._api(reelix, f"/series/{item_id}") or {}
        episodes = services._api(reelix, f"/series/{item_id}/episodes") or []
        e = _series(s)
        st = s.get("statistics") or {}
        have, total = int(st.get("episode_file_count") or 0), int(st.get("episode_count") or 0)
        rows, seasons = [], {}
        busy = _queue(reelix)
        w = _watched.series(cfg, s.get("tmdb_id")) if cfg else None
        seen = (w or {}).get("episodes") or {}
        for ep in sorted(episodes, key=lambda x: (x.get("season_number") or 0, x.get("episode_number") or 0)):
            aired = ep.get("air_date") or ""
            status = "in_library" if ep.get("has_file") else "downloading" if ("episode", ep.get("id")) in busy else \
                "not_released" if (not aired or aired > today) else "wanted" if ep.get("monitored", True) else "not_monitored"
            jf = seen.get((int(ep.get("season_number") or 0), int(ep.get("episode_number") or 0)))
            row = _row(f"E{ep.get('episode_number', 0)}", ep.get("title"), aired, status, id=ep.get("id"),
                       can_get=status in ("wanted", "not_monitored"),
                       watched=jf["watched"] if jf else None, jf=jf["id"] if jf else None,
                       has_file=bool(ep.get("has_file")))
            rows.append(row)
            seasons.setdefault(int(ep.get("season_number") or 0), []).append(row)
        out = {"title": s.get("title"), "meta": [x for x in (s.get("network") or "", e["m"].split(" · ")[-1] if e["m"] else "",
                                                             {"continuing": "Continuing", "ended": "Ended", "upcoming": "Not released"}.get(s.get("status"), ""))
                                                 if x],
               "overview": s.get("overview") or "", "status": e["w"],
               "progress": {"have": have, "total": total, "text": f"{have:,} of {total:,} episodes in your library"} if total else None,
               "open": _open(reelix, f"/series/{item_id}"),
               "can": {"get": any(r.get("can_get") for r in rows), "follow": bool(s.get("monitored")), "delete": True, "change": True,
                       "has_file": have > 0}}
        from . import networks  # DASH-264: the network's logo beside its name, when one is known
        if s.get("network") and networks.logo_of(data_dir, s["network"]):
            out["network_logo"] = {"name": s["network"], "src": f"/api/library/network-logo?tab=tv&name={urllib.parse.quote(s['network'])}",
                                   "tone": networks.tone_of(data_dir, s["network"])}
        have_jf = [r for r in rows if r.get("jf")]
        out["watched"] = {"watched": bool(have_jf) and all(r["watched"] for r in have_jf), "ids": [r["jf"] for r in have_jf],
                          "user": w["user"]} if have_jf else None
        facts = [("Network", s.get("network")), ("First aired", _date(s.get("first_aired"))), ("Last aired", _date(s.get("last_aired"))),
                 ("Next airing", _date(s.get("next_airing"))), ("Seasons", st.get("season_count")),
                 ("Genres", ", ".join(s.get("genres") or [])), ("Certificate", s.get("certification"))]
        lists = [{"key": "episodes", "label": "Episodes", "heading": "Episodes", "rows": rows, "groups": _seasons(seasons)}]
    elif tab in ("books", "audiobooks"):
        b = services._api(reelix, f"/books/{item_id}") or {}
        fmt = "ebook" if tab == "books" else "audiobook"
        e = _book(b, fmt, today) or _entry(item_id, b.get("title"), "", b.get("year"), "", "not_monitored", "", 0, [])
        both = [label for key, label in (("ebook_file", "ebook"), ("audiobook_file", "audiobook")) if b.get(key)]
        out = {"title": b.get("title"), "meta": [x for x in (b.get("author_name") or "", str(b.get("year") or "")) if x],
               "overview": b.get("overview") or "", "status": e["w"], "progress": None,
               "open": _open(reelix, f"/books/book/{item_id}"),
               # DASH-206: follow, Get it and delete for this tab's format.
               "can": {"get": not b.get(f"{fmt}_file"), "follow": bool(b.get(f"monitored_{fmt}")), "delete": True}}
        f = b.get(f"{fmt}_file") or {}
        facts = [("Author", b.get("author_name")), ("Published", _date(b.get("release_date"))), ("Pages", b.get("page_count")),
                 ("In your library as", " and ".join(both) or "Neither yet"), ("Narrated by", ", ".join(narrators((b.get("audiobook_file") or {}).get("narrator")))),
                 ("Quality", f.get("quality_name")), ("ISBN", b.get("isbn13"))]
        lists = []
        try:
            index = load(data_dir, reelix, tab)
        except (OSError, ValueError, services.ServiceError):
            index = {"items": []}
        by_id = {x["i"]: x for x in index["items"]}
        allseries = services.cached("library-bookseries", 600, lambda: services._api(reelix, "/bookseries") or [])
        for link in b.get("series") or []:
            found = next((x for x in allseries if x.get("id") == link.get("id")), None)
            if not found:
                continue
            rows, have = [], 0
            for position, book_id in found.get("books") or []:
                x = by_id.get(book_id)
                have += bool(x and x["w"] == "in_library")
                rows.append(_row(f"Book {position}" if position else "", x["t"] if x else "Not in this format",
                                 "", x["w"] if x else "not_monitored",
                                 href=f"/library-{'book' if tab == 'books' else 'audiobook'}.html?id={book_id}" if x else ""))
            lists.append({"key": f"series-{found['id']}", "label": "Reading order", "heading": found.get("title"), "rows": rows})
            if out["progress"] is None and rows:
                out["progress"] = {"have": have, "total": len(rows), "text": f"{have:,} of {len(rows):,} books in your library"}
    elif tab == "music":
        a = services._api(reelix, f"/artists/{item_id}") or {}
        albums = (services._api(reelix, "/albums", {"artist_id": item_id, "page_size": 0}) or {}).get("items") or []
        e = _artist(a)
        st = a.get("statistics") or {}
        have, total = int(st.get("track_file_count") or 0), int(st.get("track_count") or 0)
        rows = []
        for al in albums:
            ast = al.get("statistics") or {}
            h, t = int(ast.get("track_file_count") or 0), int(ast.get("track_count") or 0)
            released = not al.get("release_date") or al["release_date"] <= today
            rows.append(_row(str(al.get("release_date") or "")[:4], al.get("title"), "",
                             "in_library" if t and h >= t else "partly" if h else "wanted" if released else "not_released",
                             note=f"{h} of {t} tracks" if t else ""))
        out = {"title": a.get("name"), "meta": [x for x in (a.get("artist_type") or "", a.get("country") or "",
                                                            _plural(len(albums), "album", "albums")) if x],
               "overview": a.get("overview") or "", "status": e["w"],
               "progress": {"have": have, "total": total, "text": f"{have:,} of {total:,} tracks in your library"} if total else None,
               "open": _open(reelix, f"/music/artists/{item_id}"),
               # DASH-206: follow the artist, Get it searches its wanted albums, delete.
               "can": {"get": total > have, "follow": bool(a.get("monitored")), "delete": True}}
        facts = [("Type", a.get("artist_type")), ("Country", a.get("country")), ("Genres", ", ".join(a.get("genres") or []))]
        lists = [{"key": "albums", "label": "Albums", "heading": "Albums", "rows": rows}]
    elif tab == "radio":
        r = services._api(reelix, f"/radio/shows/{item_id}") or {}
        data = services._api(reelix, f"/radio/shows/{item_id}/episodes") or {}
        base = reelix["url"].rsplit("/api/v1", 1)[0]
        e = _show(r, base)
        series_no = {x.get("id"): x.get("number") for x in data.get("series") or []}
        st = r.get("statistics") or {}
        rows = []
        for ep in sorted(data.get("episodes") or [], key=lambda x: str(x.get("first_broadcast") or ""), reverse=True):
            sn, en = series_no.get(ep.get("series_id")), ep.get("number")
            number = f"S{sn} E{en}" if sn and en else f"E{en}" if en else ""
            rows.append(_row(number, ep.get("title"), ep.get("first_broadcast"), ep.get("status") or "not_released"))
        have, count = int(st.get("in_library_count") or 0), int(st.get("episode_count") or 0)
        out = {"title": r.get("title"), "meta": [x for x in (r.get("station_name") or "", r.get("author") or "",
                                                             _plural(count, "episode", "episodes") if count else "") if x],
               "overview": r.get("synopsis") or "", "status": e["w"],
               "progress": {"have": have, "total": count, "text": f"{have:,} of {count:,} episodes in your library"} if count else None,
               "open": _open(reelix, f"/radio/shows/{item_id}"),
               "listen": {"label": "Listen in Audiobookshelf", "href": r["abs_web_url"]} if str(r.get("abs_web_url") or "").startswith(("http://", "https://")) else None,
               "following": r.get("follow") or "none",
               # Keep (DASH-319): how many of the newest episodes stay; only when this Reelix can (RFX-106).
               "keep": ({"value": r.get("keep_episodes") or "all", "choices": list(KEEP)} if "keep_episodes" in r else None)}
        facts = [("Station", r.get("station_name")), ("Presented by", r.get("author")),
                 ("Following", {"all": "Every episode", "from_now_on": "New episodes", "none": "Not following"}.get(r.get("follow"), "")),
                 ("Series", st.get("series_count")), ("Episodes", count), ("Wanted", st.get("wanted_count"))]
        lists = [{"key": "episodes", "label": "Episodes", "heading": "Episodes, newest first", "rows": rows}]
    else:
        raise ValueError("No such Library tab")
    word = STATUS.get(out.pop("status"), ("", "muted"))
    out.update({"id": item_id, "tab": tab, "status": word[0], "tone": word[1], "poster": poster if e.get("p") else "",
                "facts": [_fact(k, v) for k, v in facts if v not in (None, "", 0)], "lists": lists})
    out.setdefault("listen", None)
    if tab in ("films", "tv") and cfg:  # Play in Jellyfin (DASH-480): where Play links go, or that no address is set yet
        from .mediaservers.jellyfin import play as jellyfin_play
        out["play"] = jellyfin_play.address_for(cfg.data)
    return out


# Changing things from the Library (DASH-276, DASH-206) --------------------------------------------------------

ARTIST_FIND_MAX = 100  # albums searched in one go from an artist's page
ACTIONS = ("get", "follow", "unfollow", "delete", "keep")
KEEP = (5, 10, 25, 50, 100)  # Keep (DASH-319): the newest this many episodes of a podcast


def change(reelix, tab, item_id, profile_id=None, folder_id=None, move_files=True):
    """DASH-206: a film's or a series' quality and folder, moving its files when the folder changes."""
    item_id = int(item_id)
    body = {}
    if profile_id not in (None, ""):
        body["quality_profile_id"] = int(profile_id)
    if folder_id not in (None, ""):
        body["root_folder_id"] = int(folder_id)
        body["move_files"] = bool(move_files)
    if not body:
        raise ValueError("Choose a quality or a folder")
    if tab not in ("films", "tv"):
        raise ValueError("Quality and folder can be changed for films and series")
    services._api(reelix, f"/{'movies' if tab == 'films' else 'series'}/{item_id}", method="PUT", body=body)
    said = []
    if "quality_profile_id" in body:
        said.append("Quality changed")
    if "root_folder_id" in body:
        said.append("folder changed" + ("; Reelix moves its files" if body["move_files"] else "; its files stay where they are"))
    return ", ".join(said)[:1].upper() + ", ".join(said)[1:]


def change_choices(reelix, tab, item_id):
    """The quality profiles and folders a film or series can move to, with the ones it has now."""
    if tab not in ("films", "tv"):
        raise ValueError("Quality and folder can be changed for films and series")
    now = services._api(reelix, f"/{'movies' if tab == 'films' else 'series'}/{int(item_id)}") or {}
    profiles = [p for p in services._api(reelix, "/qualityprofiles") or [] if p.get("family") in (None, "", "video")]
    kind = "movie" if tab == "films" else "series"
    folders = [f for f in services._api(reelix, "/rootfolders") or [] if f.get("media_kind") in (None, kind)]
    folder_id = now.get("root_folder_id")
    if folder_id is None and now.get("path"):  # older items have no folder id: the folder whose path holds it
        holds = [f for f in folders if f.get("path") and str(now["path"]).startswith(str(f["path"]).rstrip("/") + "/")]
        folder_id = max(holds, key=lambda f: len(str(f["path"])))["id"] if holds else None
    return {"profile_id": now.get("quality_profile_id"), "folder_id": folder_id, "path": now.get("path"),
            "profiles": [{"id": p["id"], "name": p.get("name")} for p in profiles if p.get("id")],
            "folders": [{"id": f["id"], "path": f.get("path"), "free": f.get("free_space")} for f in folders if f.get("id")]}


BULK_ONE_BY_ONE = {"music": ("artist", "artists"), "books": ("book", "books"), "audiobooks": ("audiobook", "audiobooks"),
                   "radio": ("show", "shows")}
BULK_ONE_BY_ONE_MAX = 100


def _bulk_one_by_one(reelix, tab, ids, action, delete_files):
    """Several artists, books, audiobooks or radio shows at once: Reelix has no bulk route for them, so each is done on its
    own with the same call as its page, and the answer says how many worked."""
    if action not in ("follow", "unfollow", "delete"):
        raise ValueError("Choose Follow, Stop following or Delete")
    if action == "delete" and tab == "radio":
        raise ValueError("A radio show cannot be deleted here")
    one, many = BULK_ONE_BY_ONE[tab]
    done = failed = 0
    for item_id in ids:
        try:
            act(reelix, tab, item_id, action, delete_files=delete_files)
            done += 1
        except (services.ServiceError, ValueError):
            failed += 1
    verb = {"follow": "follows", "unfollow": "no longer follows", "delete": "deleted"}[action]
    said = (f"Deleted {done} {one if done == 1 else many}" + (", with their files" if delete_files else "; their files stay")
            if action == "delete" else f"Reelix {verb} {done} {one if done == 1 else many}")
    if failed:
        said += f". {failed} could not be changed"
    return said


def bulk(reelix, tab, ids, action, delete_files=False):
    """DASH-206, several at once: follow, stop following or delete films or series in one go."""
    ids = sorted({int(i) for i in ids if str(i).isdigit()})[:500]
    if not ids:
        raise ValueError("Tick at least one")
    if tab in BULK_ONE_BY_ONE:  # music, books, audiobooks and radio: one request to Reelix for each, 100 at most
        return _bulk_one_by_one(reelix, tab, ids[:BULK_ONE_BY_ONE_MAX], action, delete_files)
    if tab not in ("films", "tv"):
        raise ValueError("Choose a Library tab")
    base = "/movies/bulk" if tab == "films" else "/series/bulk"
    what = f"{len(ids)} " + ("series" if tab == "tv" else "film" if len(ids) == 1 else "films")
    if action == "delete":
        services._api(reelix, base, method="DELETE", body={"ids": ids, "delete_files": bool(delete_files)})
        return f"Deleted {what}" + (", with their files" if delete_files else "; their files stay")
    if action not in ("follow", "unfollow"):
        raise ValueError("Choose Follow, Stop following or Delete")
    services._api(reelix, base, method="PUT", body={"ids": ids, "edit": {"monitored": action == "follow"}})
    return f"Reelix {'follows' if action == 'follow' else 'no longer follows'} {what}"


def act(reelix, tab, item_id, action, scope="item", season=None, episode=None, delete_files=False):
    """Get it (follow and search now), follow, stop following or delete, for a film, or a series, one of its seasons or
    one episode. Uses Reelix's own routes with Starboard's manager key. Returns a sentence of what was done."""
    item_id = int(item_id)
    if action not in ACTIONS:
        raise ValueError("Choose Get it, Follow, Stop following or Delete")
    if action == "keep" and tab != "radio":
        raise ValueError("Keep is for radio shows and podcasts")
    on = action in ("get", "follow")
    if tab == "films":
        if action == "delete":
            services._api(reelix, f"/movies/{item_id}", {"delete_files": "true" if delete_files else "false"}, method="DELETE")
            return "Deleted from your library" + (", with its files" if delete_files else "; its files stay")
        services._api(reelix, f"/movies/{item_id}", method="PUT", body={"monitored": on})
        if action == "get":
            services._api(reelix, "/search", method="POST", body={"kind": "movie", "ids": [item_id]})
            return "Reelix is searching for it now"
        return "Reelix follows it" if on else "Reelix no longer follows it"
    if tab == "tv":
        if action == "delete":
            services._api(reelix, f"/series/{item_id}", {"delete_files": "true" if delete_files else "false"}, method="DELETE")
            return "Deleted from your library" + (", with its files" if delete_files else "; its files stay")
        if scope == "episode":
            ep = int(episode)
            services._api(reelix, "/episodes/monitor", method="PUT", body={"episode_ids": [ep], "monitored": on})
            if action == "get":
                services._api(reelix, "/search", method="POST", body={"kind": "episode", "ids": [ep]})
        elif scope == "season":
            n = int(season)
            services._api(reelix, "/seasons/monitor", method="PUT", body={"series_id": item_id, "season_number": n, "monitored": on})
            if action == "get":
                services._api(reelix, "/search", method="POST", body={"kind": "season", "ids": [item_id], "season": n})
        else:
            services._api(reelix, f"/series/{item_id}", method="PUT", body={"monitored": on})
            if action in ("get", "unfollow"):  # the whole series: every season follows the series
                episodes = services._api(reelix, f"/series/{item_id}/episodes") or []
                for n in sorted({int(e.get("season_number") or 0) for e in episodes if e.get("season_number")}):
                    services._api(reelix, "/seasons/monitor", method="PUT", body={"series_id": item_id, "season_number": n, "monitored": on})
            if action == "get":
                services._api(reelix, "/search", method="POST", body={"kind": "series", "ids": [item_id]})
        what = {"episode": "this episode", "season": f"season {season}", "item": "the series"}.get(scope, "it")
        if action == "get":
            return f"Reelix is searching for {what} now"
        return f"Reelix follows {what}" if on else f"Reelix no longer follows {what}"
    if tab in ("books", "audiobooks"):  # DASH-206: a book, in this tab's format
        fmt = "ebook" if tab == "books" else "audiobook"
        word = "ebook" if fmt == "ebook" else "audiobook"
        if action == "delete":
            services._api(reelix, f"/books/{item_id}", {"delete_files": "true" if delete_files else "false"}, method="DELETE")
            return "Deleted from your library" + (", with its files" if delete_files else "; its files stay")
        services._api(reelix, "/books/monitor", method="PUT", body={"book_ids": [item_id], "format": fmt, "monitored": on})
        if action == "get":
            services._api(reelix, "/books/search", method="POST", body={"kind": "item", "ids": [item_id], "format": fmt})
            return f"Reelix is searching for the {word} now"
        return f"Reelix follows the {word}" if on else f"Reelix no longer follows the {word}"
    if tab == "music":  # DASH-206: the artist, or one album (scope "album", its id in `season`)
        if scope == "album":
            album = int(season)
            if action == "delete":
                services._api(reelix, f"/albums/{album}", {"delete_files": "true" if delete_files else "false"}, method="DELETE")
                return "Album deleted from your library" + (", with its files" if delete_files else "; its files stay")
            services._api(reelix, "/albums/monitor", method="PUT", body={"album_ids": [album], "monitored": on})
            if action == "get":
                services._api(reelix, f"/albums/{album}/search", method="POST", body={})
                return "Reelix is searching for the album now"
            return "Reelix follows the album" if on else "Reelix no longer follows the album"
        if action == "delete":
            services._api(reelix, f"/artists/{item_id}", {"delete_files": "true" if delete_files else "false"}, method="DELETE")
            return "Deleted from your library" + (", with its files" if delete_files else "; its files stay")
        services._api(reelix, f"/artists/{item_id}", method="PUT", body={"monitored": on})
        if action == "get":
            albums = (services._api(reelix, "/albums", {"artist_id": item_id, "page_size": 0}) or {}).get("items") or []
            wanted = [a["id"] for a in albums if a.get("monitored") and int((a.get("statistics") or {}).get("track_file_count") or 0) == 0]
            # One request for the lot, 100 at most, so Reelix paces them itself (the owner's limit, 26 November 2026).
            # More than that says so, where it used to stop at 20 and say nothing.
            sent = wanted[:ARTIST_FIND_MAX]
            if sent:
                services._api(reelix, "/music/search", method="POST", body={"kind": "item", "ids": sent})
            word = "album" if len(sent) == 1 else "albums"
            if len(wanted) > len(sent):
                return (f"Reelix is searching for {len(sent)} of {len(wanted)} albums now. "
                        f"It searches {ARTIST_FIND_MAX} at a time, so use the button again for the other {len(wanted) - len(sent)}")
            return f"Reelix is searching for {len(sent)} {word} now"
        return "Reelix follows the artist" if on else "Reelix no longer follows the artist"
    if tab == "radio" and action == "keep":  # DASH-319: the newest N episodes, or all
        keep = None if scope in ("all", "", None) else int(scope)
        if keep is not None and keep not in KEEP:
            raise ValueError("Choose how many episodes to keep")
        services._api(reelix, f"/radio/shows/{item_id}", method="PUT", body={"keep_episodes": keep})
        return "Reelix keeps every episode" if keep is None else f"Reelix keeps the newest {keep} episodes and deletes older ones"
    if tab == "radio" and action == "get":  # Find wanted episodes: Reelix searches this show's wanted episodes (job radio_episode_search)
        services._api(reelix, f"/radio/shows/{item_id}/search", method="POST", body={})
        return "Reelix is searching for this show's wanted episodes now"
    if tab == "radio" and action in ("follow", "unfollow"):
        # DASH-158: Every episode, New episodes from now on, or Not following.
        choice = scope if scope in ("all", "from_now_on", "none") else ("all" if action == "follow" else "none")
        services._api(reelix, f"/radio/shows/{item_id}", method="PUT", body={"follow": choice, "monitored": choice != "none"})
        return {"all": "Reelix follows every episode", "from_now_on": "Reelix follows new episodes from now on",
                "none": "Reelix no longer follows this show"}[choice]
    raise ValueError("Changing these from the Library comes later; open it in Reelix for now")


# Choose a download (DASH-159) ---------------------------------------------------------------------------------

def releases(reelix, tab, item_id, scope="item", season=None, episode=None):
    """What Reelix finds on its sites for a film, a season or an episode, best first, each with whether Reelix would
    take it and why not. An interactive search: it asks every site, so it can take a minute."""
    params = {}
    if tab == "films":
        params["movie_id"] = int(item_id)
    elif tab == "tv" and scope == "episode":
        params["episode_id"] = int(episode)
    elif tab == "tv" and scope == "season":
        params.update(series_id=int(item_id), season=int(season))
    else:
        raise ValueError("Choose a film, a season or an episode")
    found = services._api(reelix, "/releases", params, timeout=120) or []
    out = []
    for r in sorted(found, key=lambda x: (not x.get("accepted"), x.get("rank") or 9999))[:40]:
        q = (r.get("quality") or {}).get("quality") or ""
        out.append({"guid": r.get("guid"), "indexer_id": r.get("indexer_id"), "title": r.get("title") or "", "site": r.get("indexer") or "",
                    "protocol": r.get("protocol") or "", "size": r.get("size") or 0, "age_minutes": r.get("age_minutes"),
                    "seeders": r.get("seeders"), "quality": q if isinstance(q, str) else str(q),
                    "languages": [x.get("name") if isinstance(x, dict) else str(x) for x in r.get("languages") or []][:3],
                    "score": r.get("format_score") or 0, "accepted": bool(r.get("accepted")),
                    "why_not": [x.get("reason") for x in r.get("rejections") or [] if x.get("reason")][:3]})
    return out


def grab(reelix, guid, indexer_id, force=False):
    """Sends one release to the download app, as Get this one; force takes one Reelix would have turned down."""
    if not guid or not str(indexer_id).isdigit():
        raise ValueError("Choose a release from the list")
    services._api(reelix, "/releases/grab", method="POST", body={"guid": str(guid)[:2000], "indexer_id": int(indexer_id), "force": bool(force)},
                  timeout=60)
    return "Sent to the download app. It shows in Downloads in a moment"


# Search ----------------------------------------------------------------------------------------------------

def _search_queue(reelix):
    """{(tab, id)} that Reelix is downloading now, for Search's Downloading filter. Kept for a minute; a short wait
    at most, and nothing when Reelix does not answer."""
    def ask():
        answer = services._api(reelix, "/queue", timeout=5) or []
        items = answer.get("items") if isinstance(answer, dict) else answer
        out = set()
        for x in items or []:
            media = (x or {}).get("media") or {}
            tab = {"movie": "films", "series": "tv", "artist": "music", "author": None}.get(media.get("kind"))
            if tab and media.get("id"):
                out.add((tab, media["id"]))
            book = (x or {}).get("book") or {}
            if book.get("id"):
                out.update({("books", book["id"]), ("audiobooks", book["id"])})
        return out
    try:
        return services.cached("library-search-queue", 60, ask)
    except Exception:  # noqa: BLE001 - Search must never fail because the queue did not answer
        return set()


def _found(tab, e, downloading):
    """A Search card with the facts its filters use (DASH-301), in short keys."""
    card = _card(tab, e)
    status = []
    if e["w"] in ("in_library", "partly"):
        status.append("have")
    if e["w"] in ("wanted", "partly") or "missing" in e.get("f", []):
        status.append("missing")
    if (tab, e["i"]) in downloading:
        status.append("downloading")
    if e.get("cu"):
        status.append("below")
    fx = {"s": status}
    for short, key in (("y", "y"), ("g", "ge"), ("la", "la"), ("ce", "ce"), ("r", "rl"), ("so", "so"), ("fo", "fo")):
        if e.get(key) not in (None, "", []):
            fx[short] = e[key]
    if "r" not in fx and e["w"] == "not_released":
        fx["r"] = "coming"
    card["fx"] = fx
    return card


def search_library(data_dir, q, limit=8, reelix=None):
    """The Library first: matches per tab from the indexes already built, best first. With reelix, Search's own
    call: up to SEARCH_MAX of each kind with their filter facts, and what is downloading now (DASH-301)."""
    words = fold(q).split()
    if not words:
        return []
    downloading = _search_queue(reelix) if reelix else set()
    if reelix:
        limit = SEARCH_MAX
    out = []
    for tab in TABS:
        try:
            hits = _matching(_read_index(_path(data_dir, tab)), words)
        except (OSError, ValueError, KeyError):
            continue
        whole = " ".join(words)
        hits.sort(key=lambda e: (fold(e["t"]) != whole, not e["s"].startswith(whole), e["s"]))
        if hits:
            cards = [_found(tab, e, downloading) if reelix else _card(tab, e) for e in hits[:limit]]
            out.append({"tab": tab, "label": LABELS[tab], "count": len(hits), "items": cards})
    return out


def _arrivals(reelix):
    """{(tab, id): unix time} of the newest import of each film, series, book or artist: what actually arrived, so a
    new episode moves its series to the front (owner, 10 November 2026: a library brought in at once never changed,
    DASH-303). Kept for ten minutes; nothing when Reelix cannot be asked."""
    tabs = {"movie": "films", "series": "tv", "book": "books", "audiobook": "audiobooks", "author": "audiobooks", "artist": "music"}

    def ask():
        got = services._api(reelix, "/history", {"event_type": "imported", "page_size": 200}) or {}
        out = {}
        for r in got.get("items") or []:
            m = r.get("media") or {}
            tab = tabs.get(m.get("kind"))
            if not tab or not m.get("id"):
                continue
            try:
                when = dt.datetime.fromisoformat(str(r.get("date", "")).replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            key = (tab, m["id"])
            out[key] = max(out.get(key, 0), when)
        return out
    try:
        return services.cached("library-arrivals", 600, ask)
    except services.ServiceError:
        return {}


def overview(data_dir, reelix=None):
    """Before anything is typed: recently added across the Library, then each tab with its count. Recently added is
    ordered by what arrived last (Reelix's imports), then by when Reelix listed it."""
    arrived = _arrivals(reelix) if reelix else {}
    recent, tabs = [], []
    for tab in TABS:
        try:
            items = _read_index(_path(data_dir, tab))["items"]
        except (OSError, ValueError, KeyError):
            tabs.append({"tab": tab, "label": LABELS[tab], "count": None})
            continue
        tabs.append({"tab": tab, "label": LABELS[tab], "count": len(items), "noun": NOUNS[tab]})
        when = lambda e: max(arrived.get((tab, e["i"]), 0), e.get("a") or 0)  # noqa: E731
        newest = sorted(items, key=lambda e: -when(e))[:12]
        recent.extend((when(e), tab, e) for e in newest)
    recent.sort(key=lambda x: -x[0])
    return {"recent": [dict(_card(tab, e), tab=tab) for _, tab, e in recent[:12]], "tabs": tabs}


LOOKUPS = {  # kind: (path, query name, Starboard's label)
    "films": ("/movies/lookup", "term"),
    "tv": ("/series/lookup", "term"),
    "books": ("/books/lookup", "term"),
    "music": ("/artists/lookup", "term"),
    "radio": ("/radio/search", "q"),
}


# How long Reelix may take for each kind (DASH-1033): music and radio ask outside services that can be slow or busy, so they
# give up sooner and the page does not wait on them.
LOOKUP_WAIT = {"music": 6, "radio": 6}


def _lookup_one(reelix, kind, q):
    path, name = LOOKUPS[kind]
    items = services._api(reelix, path, {name: q}, timeout=LOOKUP_WAIT.get(kind, 15)) or []
    rows = []
    for x in items[:12]:
        if kind in ("films", "tv"):
            key = f"tmdb:{x.get('tmdb_id')}" if x.get("tmdb_id") else f"tvdb:{x.get('tvdb_id')}" if x.get("tvdb_id") else ""
            rows.append({"key": key, "title": x.get("title"), "year": x.get("year"), "detail": "",
                         "image": x.get("poster") or "", "overview": (x.get("overview") or "")[:300],
                         "library_id": x.get("library_id") if x.get("in_library") else None})
        elif kind == "books":
            rows.append({"key": f"olw:{x.get('openlibrary_work_id')}", "title": x.get("title"), "year": x.get("year"),
                         "detail": x.get("author_name") or "", "image": x.get("cover") or "", "overview": "",
                         "library_id": x.get("book_id")})
        elif kind == "music":
            rows.append({"key": f"mb:{x.get('musicbrainz_id')}", "title": x.get("name"), "year": None,
                         "detail": " · ".join(y for y in (x.get("artist_type") or "", x.get("country") or "", x.get("disambiguation") or "") if y),
                         "image": x.get("image") or "", "overview": "", "library_id": x.get("artist_id")})
        else:
            rows.append({"key": f"radio:{x.get('provider')}:{x.get('external_id')}", "title": x.get("title"), "year": None,
                         "detail": " · ".join(y for y in (x.get("station_name") or "", x.get("author") or "") if y),
                         "image": "", "overview": (x.get("synopsis") or "")[:300], "library_id": x.get("show_id")})
    this_year = dt.date.today().year
    for r in rows:  # pictures come through Starboard, like the Library's own
        r["image"] = f"/api/library/lookup-poster?src={urllib.parse.quote(small(r['image']), safe='')}" if poster_allowed(small(r["image"])) else ""
        r["kind"] = kind
        # Search's filters (DASH-301): Reelix's lookups give the year only, so that and released or coming soon.
        fx = {"s": [], "fo": 0}
        if str(r.get("year") or "").isdigit():
            fx["y"] = int(r["year"])
            fx["r"] = "coming" if fx["y"] > this_year else "released"
        if kind == "radio":
            fx["so"] = radio_source(r["key"].split(":")[1] if r["key"].count(":") >= 2 else "")
        r["fx"] = fx
    return [r for r in rows if r["key"] and not r["key"].endswith(":None")]


def lookup(reelix, q, only="", data_dir=None):
    """Not in your library: Reelix's own lookups, for one kind (the page asks for each kind on its own, so a slow
    one does not hold up the others) or every kind at once. One kind failing does not hide the others."""
    q = q.strip()[:120]
    if len(q) < 2:
        return {"groups": [], "errors": []}
    kinds = [only] if only in LOOKUPS else list(LOOKUPS)
    one = lambda kind: services.cached(f"library-lookup-{kind}-{fold(q)}", 300, lambda: _lookup_one(reelix, kind, q))  # noqa: E731
    futures = [(kind, services.POOL.submit(one, kind)) for kind in kinds]
    groups_out, errors = [], []
    for kind, future in futures:
        try:
            rows = future.result(timeout=LOOKUP_WAIT.get(kind, 15) + 3)
        except services.ServiceError as e:
            if e.status == 503:
                errors.append({"kind": kind, "message": f"Reelix cannot find {LABELS[kind].lower()} until it has a TMDB key."})
            elif e.status == 429 or "rate limited" in str(e).lower():
                errors.append({"kind": kind, "message": f"The {LABELS[kind].lower()} search is busy. Try again in a minute."})
            elif e.status != 404:
                errors.append({"kind": kind, "message": f"Reelix could not find {LABELS[kind].lower()}: {e}"})
            continue
        except Exception:  # noqa: BLE001 - one kind failing must not hide the others
            errors.append({"kind": kind, "message": f"Reelix did not answer for {LABELS[kind].lower()}."})
            continue
        rows = [r for r in rows if not r["library_id"] or _held(data_dir, kind, r)]
        if rows:
            groups_out.append({"kind": kind, "label": LABELS[kind], "items": rows})
    return {"groups": groups_out, "errors": errors}


def _held(data_dir, kind, row):
    """True for a result Reelix already has but the Library's copy of its list does not yet: it stays in the results as
    Waiting for Reelix, never as Not in your library with Add (DASH-1031). One the Library holds shows in the Library's
    own results, greyed when it is only wanted, so it is left out here. A book held in one format only stays in the results
    with `have` naming the format, so the other can be added (DASH-1032)."""
    tabs = ("books", "audiobooks") if kind == "books" else (kind,)
    found = []
    if data_dir:
        for tab in tabs:
            try:
                if find(_read_index(_path(data_dir, tab)), row["library_id"]):
                    found.append(tab)
            except (OSError, ValueError, KeyError):
                continue
    if kind == "books" and len(found) == 1:
        row["have"] = "ebook" if found[0] == "books" else "audiobook"
        return True
    if found:
        return False
    row["held"] = {"word": STATUS["pending"][0], "tone": STATUS["pending"][1], "href": f"/{ITEM_PAGES[kind]}?id={row['library_id']}"}
    return True


ITEM_PAGES = {"films": "library-film.html", "tv": "library-tv-show.html", "music": "library-artist.html", "radio": "library-radio-show.html",
              "books": "library-book.html", "audiobooks": "library-audiobook.html"}


def forget_lookups(kind):
    """Drops the kept lookups of one kind, so a search after an Add does not offer Add again (DASH-1031)."""
    with services._cache_lock:
        for key in [k for k in services._cache if isinstance(k, str) and k.startswith(f"library-lookup-{kind}-")]:
            del services._cache[key]


def add_options(reelix, kind):
    """What the Add slide-out offers: quality profiles and folders for that kind. Books also carry the audiobook
    profiles and folders (`audio_profiles`, `audio_folders`), because Reelix keeps a quality profile and a folder for
    each format of a book (DASH-1005)."""
    if kind in ("films", "tv"):
        profiles = services._api(reelix, "/qualityprofiles", {"kind": "video"}) or []
        folders = [f for f in services._api(reelix, "/rootfolders") or [] if f.get("media_kind") == ("movie" if kind == "films" else "series")]
    elif kind == "books":
        profiles = services._api(reelix, "/qualityprofiles", {"kind": "ebook"}) or []
        folders = services._api(reelix, "/bookrootfolders") or []
    elif kind == "music":
        profiles = services._api(reelix, "/qualityprofiles", {"kind": "music"}) or []
        folders = services._api(reelix, "/musicrootfolders") or []
    else:
        return {"profiles": [], "folders": []}
    shape = lambda ps: [{"id": p["id"], "name": p.get("name", "")} for p in ps]  # noqa: E731
    places = lambda fs: [{"id": f["id"], "path": f.get("path", ""), "free": f.get("free_space")} for f in fs]  # noqa: E731
    out = {"profiles": shape(profiles), "folders": places(f for f in folders if f.get("kind", "") != "audiobook")}
    if kind == "books":
        out["audio_profiles"] = shape(services._api(reelix, "/qualityprofiles", {"kind": "audiobook"}) or [])
        out["audio_folders"] = places(f for f in folders if f.get("kind", "") == "audiobook")
    return out


def _book_choices(reelix, choice, formats):
    """The quality profile and folder for each format asked for, the first of each when the person chose none."""
    opts = add_options(reelix, "books")
    body = {}
    for fmt, profile_key, folder_key, profiles, folders, field, root in (
            ("ebook", "profile_id", "folder_id", "profiles", "folders", "quality_profile_id", "root_folder_id"),
            ("audiobook", "audio_profile_id", "audio_folder_id", "audio_profiles", "audio_folders", "audio_quality_profile_id", "audio_root_folder_id")):
        if fmt not in formats:
            continue
        profile = choice.get(profile_key) or (opts[profiles][0]["id"] if opts[profiles] else None)
        folder = choice.get(folder_key) or (opts[folders][0]["id"] if opts[folders] else None)
        if not profile or not folder:
            raise services.ServiceError(f"Reelix has no {fmt} {'quality profile' if not profile else 'folder'} yet. Add one in Settings, Reelix")
        body[field], body[root] = int(profile), int(folder)
    return body


def add(data_dir, reelix, kind, key, choice):
    """Adds one thing to Reelix (or follows a radio show). The key comes from a lookup; nothing else is passed through."""
    search = bool(choice.get("search", True))
    profile = choice.get("profile_id")
    folder = choice.get("folder_id")
    if kind in ("films", "tv", "music") and (not profile or not folder):
        opts = add_options(reelix, kind)
        profile = profile or (opts["profiles"][0]["id"] if opts["profiles"] else None)
        folder = folder or (opts["folders"][0]["id"] if opts["folders"] else None)
        if not profile or not folder:
            raise services.ServiceError("Reelix has no folder for this kind yet. Add one in Settings, Reelix")
    prefix, _, value = key.partition(":")
    if kind == "films" and prefix == "tmdb" and value.isdigit():
        body = {"tmdb_id": int(value), "quality_profile_id": int(profile), "root_folder_id": int(folder), "monitor": "movie_only",
                "minimum_availability": "released", "tags": [], "search_on_add": search}
        done = services._api(reelix, "/movies", method="POST", body=body)
        title = (done or {}).get("title")
    elif kind == "tv" and prefix in ("tmdb", "tvdb") and value.isdigit():
        body = {f"{prefix}_id": int(value), "quality_profile_id": int(profile), "root_folder_id": int(folder), "monitor": "all",
                "series_type": "standard", "season_folder": True, "monitor_new_items": "all", "tags": [], "search_on_add": search}
        done = services._api(reelix, "/series", method="POST", body=body)
        title = (done or {}).get("title")
    elif kind == "books" and prefix == "olw" and isinstance(choice.get("book_id"), int) and choice["book_id"] > 0:
        # DASH-1032: Reelix already has the book in its other format; this one is monitored and searched for
        formats = [f for f in choice.get("formats") or [] if f in ("ebook", "audiobook")]
        if not formats:
            raise ValueError("Choose ebook, audiobook or both")
        for fmt in formats:
            services._api(reelix, "/books/monitor", method="PUT", body={"book_ids": [choice["book_id"]], "format": fmt, "monitored": True})
            if search:
                services._api(reelix, "/books/search", method="POST", body={"kind": "item", "ids": [choice["book_id"]], "format": fmt})
        done = services._api(reelix, f"/books/{choice['book_id']}") or {}
        title = done.get("title")
    elif kind == "books" and prefix == "olw" and re.match(r"^OL\d+W$", value):
        formats = [f for f in choice.get("formats") or ["ebook", "audiobook"] if f in ("ebook", "audiobook")] or ["ebook"]
        body = {"openlibrary_work_id": value, "formats": formats, **_book_choices(reelix, choice, formats),
                "tags": [], "search_on_add": search}
        try:
            done = services._api(reelix, "/books", method="POST", body=body)
        except services.ServiceError as e:
            if "no author" in str(e).lower():  # DASH-1036: Reelix needs an author to file a book under
                raise services.ServiceError("Open Library has no author for this edition, so Reelix cannot add it. "
                                            "Search again and choose another edition of the book that shows an author.") from None
            raise
        title = (done or {}).get("title")
    elif kind == "music" and prefix == "mb" and re.match(r"^[0-9a-f-]{36}$", value):
        body = {"musicbrainz_id": value, "quality_profile_id": int(profile), "metadata_profile_id": 1, "root_folder_id": int(folder),
                "monitored": True, "monitor": "all", "monitor_new_items": "all", "tags": [], "search_on_add": search}
        done = services._api(reelix, "/artists", method="POST", body=body)
        title = (done or {}).get("name")
    elif kind == "radio" and prefix == "radio":
        provider, _, external = value.partition(":")
        if not re.match(r"^[a-z0-9_]{1,20}$", provider) or not external or len(external) > 500:
            raise ValueError("That show cannot be followed")
        follow = choice.get("follow") if choice.get("follow") in ("all", "from_now_on") else "all"
        done = services._api(reelix, "/radio/shows", method="POST", body={"provider": provider, "external_id": external,
                                                                          "follow": follow, "monitored": True, "tags": []})
        title = (done or {}).get("title")
    else:
        raise ValueError("That cannot be added")
    tab = {"films": "films", "tv": "tv", "books": "books", "music": "music", "radio": "radio"}[kind]
    shown = [tab] if kind != "books" else [t for t, f in (("books", "ebook"), ("audiobooks", "audiobook")) if f in formats]
    if isinstance(done, dict):  # it shows at once as Waiting for Reelix, until the index holds it (DASH-1030)
        for t in shown:
            note_added(data_dir, t, done.get("id"), title or done.get("name"), done.get("year") if kind in ("films", "tv", "books") else None,
                       str(choice.get("image") or "")[:600], choice.get("detail"))
    forget_lookups(kind)
    _background(data_dir, reelix, tab)  # so it shows on the wall soon
    if kind == "books":
        _background(data_dir, reelix, "audiobooks")
    return {"title": title or "It", "tab": tab}


# Saved views -----------------------------------------------------------------------------------------------
# The account's default way to show each tab (sort, Covers or List, size, chip), saved on the server so it follows
# the account to every browser. Reset in Settings, General.

VIEW_KEYS = {"sort": ("az", "added", "year"), "layout": ("covers", "list"), "size": ("small", "medium", "large"), "chip": None}


def _views_path(data_dir):
    return os.path.join(data_dir, "library", "views.json")


def views(data_dir):
    try:
        with open(_views_path(data_dir), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_view(data_dir, tab, view):
    if tab not in TABS:
        raise ValueError("No such Library tab")
    clean = {}
    for k, allowed in VIEW_KEYS.items():
        v = view.get(k)
        if v is None or v == "":
            continue
        if allowed is None:
            if k == "chip" and v in [c for c, _ in CHIPS.get(tab, [])]:
                clean[k] = v
        elif v in allowed:
            clean[k] = v
    data = views(data_dir)
    data[tab] = clean
    os.makedirs(os.path.dirname(_views_path(data_dir)), mode=0o700, exist_ok=True)
    tmp = _views_path(data_dir) + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, _views_path(data_dir))
    return data


def reset_views(data_dir):
    try:
        os.remove(_views_path(data_dir))
    except OSError:
        pass
    return {}


# Search's filters, remembered for the account (DASH-301): Starboard has one account, so on the server, beside the
# saved Library views, and the same on every device.
SEARCH_FILTERS = {"where": ("all", "in", "out"), "kind": ("all", "films", "tv", "music", "radio", "books", "audiobooks"),
                  "release": ("", "released", "coming"), "followed": ("", "yes", "no")}
SEARCH_TEXT = ("decade", "genre", "language", "rating", "source")
SEARCH_STATUS = ("have", "missing", "downloading", "below")


def _search_filters_path(data_dir):
    return os.path.join(data_dir, "library", "search-filters.json")


def search_filters(data_dir):
    try:
        with open(_search_filters_path(data_dir), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_search_filters(data_dir, given):
    if not isinstance(given, dict):
        raise ValueError("Send the filters")
    clean = {}
    for key, allowed in SEARCH_FILTERS.items():
        if given.get(key) in allowed and given.get(key) != allowed[0]:
            clean[key] = given[key]
    for key in SEARCH_TEXT:
        value = str(given.get(key) or "").strip()[:60]
        if value and all(c.isprintable() for c in value):
            clean[key] = value
    status_on = [x for x in SEARCH_STATUS if x in (given.get("status") or [])]
    if status_on:
        clean["status"] = status_on
    if given.get("more") is True:
        clean["more"] = True
    folder = os.path.join(data_dir, "library")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    path = _search_filters_path(data_dir)
    with open(os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(clean, f)
    os.replace(path + ".tmp", path)
    return clean


def status(data_dir):
    """For Settings: how big each index is and when it was built."""
    out = []
    for tab in TABS:
        try:
            st = os.stat(_path(data_dir, tab))
            out.append({"tab": tab, "label": LABELS[tab], "bytes": st.st_size, "built": int(st.st_mtime)})
        except OSError:
            out.append({"tab": tab, "label": LABELS[tab], "bytes": 0, "built": None})
    with _state_lock:
        errors = dict(_state["errors"])
    return {"tabs": out, "errors": errors}


# Requests --------------------------------------------------------------------------------------------------

def _q(h):
    return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(h.path).query).items()}


def _by(q, tab):
    """How a tab's groups are made: by author, by narrator (audiobooks only, DASH-261), or its own groups."""
    by = q.get("by", "")
    return by if by == "authors" or (by == "narrators" and tab == "audiobooks") else ""


def _int(value, default, low, high):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def handle(h, method, path):
    """Every /api/library request (the server has signed the browser in already)."""
    cfg = h.app.config
    data_dir = cfg.data_dir
    q = _q(h)
    get_reelix = lambda: reelix_of(cfg.data["services"])  # noqa: E731
    if path == "/api/library/views" and method == "GET":
        return h.json(200, {"views": views(data_dir)})
    if path == "/api/library/views" and method == "POST":
        b = h.body()
        return h.json(200, {"views": save_view(data_dir, str(b.get("tab", "")), b.get("view") or {})})
    if path == "/api/library/views" and method == "DELETE":
        return h.json(200, {"views": reset_views(data_dir)})
    if path == "/api/library/search-filters" and method == "GET":  # DASH-301: remembered for the account
        return h.json(200, {"filters": search_filters(data_dir)})
    if path == "/api/library/search-filters" and method == "POST":
        try:
            return h.json(200, {"filters": save_search_filters(data_dir, h.body().get("filters") or {})})
        except ValueError as e:
            return h.error(400, str(e))
    if path == "/api/library/lookup-poster" and method == "GET":
        found = poster(data_dir, q.get("src", "")) if cfg.data["show_posters"] else None
        if not found:
            return picture_cache.missing(h.send, found is BUSY)
        return h.send(200, found[0], found[1], {"Cache-Control": picture_cache.cache_control()})
    reelix = get_reelix()
    if not reelix:
        return h.error(409, "Add Reelix in Settings, Manage apps, with its key, to show your library here", reelix=False)
    tab = q.get("tab", "")
    if path == "/api/library/overview" and method == "GET":
        used(data_dir, "", get_reelix)
        for t in TABS:  # tabs never opened yet are built in the background, so the counts fill in
            if not os.path.exists(_path(data_dir, t)):
                _background(data_dir, reelix, t)
        return h.json(200, overview(data_dir, reelix))
    if path == "/api/library/search" and method == "GET":
        used(data_dir, "", get_reelix)
        return h.json(200, {"library": search_library(data_dir, q.get("q", "")[:120], reelix=reelix)})
    if path == "/api/library/lookup" and method == "GET":
        return h.json(200, lookup(reelix, q.get("q", ""), q.get("kind", ""), data_dir))
    if path == "/api/library/add-options" and method == "GET":
        if q.get("kind") not in LOOKUPS:
            return h.error(400, "Choose films, tv, books, music or radio")
        return h.json(200, add_options(reelix, q["kind"]))
    if path == "/api/library/add" and method == "POST":
        b = h.body()
        kind, key = str(b.get("kind", "")), str(b.get("key", ""))[:600]
        if kind not in LOOKUPS:
            return h.error(400, "Choose films, tv, books, music or radio")
        done = add(data_dir, reelix, kind, key, b.get("options") or {})
        logs.event("info", "library", f"Added {str(done['title'])[:80]} to Reelix from Search")
        return h.json(200, done)
    if path == "/api/library/status" and method == "GET":
        return h.json(200, status(data_dir))
    if tab not in TABS:
        return h.error(400, "Choose a Library tab")
    if path == "/api/library/refresh" and method == "POST":
        refresh(data_dir, reelix, tab)
        return h.json(200, {"ok": True})
    if path == "/api/library/poster" and method == "GET":
        found = None
        if cfg.data["show_posters"]:
            try:
                with open(_path(data_dir, tab), encoding="utf-8") as f:
                    e = find(json.load(f), _int(q.get("id"), 0, 0, 10 ** 12))
            except (OSError, ValueError):
                e = None
            if e and e.get("p"):
                found = poster(data_dir, e["p"], reelix, "page" if q.get("size") == "page" else "wall")
        if not found:
            # A busy image site is tried again at the next look; only a real "no picture" is kept for an hour.
            return picture_cache.missing(h.send, found is BUSY)
        return h.send(200, found[0], found[1], {"Cache-Control": picture_cache.cache_control()})
    used(data_dir, tab, get_reelix)
    if path == "/api/library/wall" and method == "GET":
        index = load(data_dir, reelix, tab)
        if tab == "films":
            index = _for_server(index, cfg.data, data_dir, reelix, tab)
        if tab in ("audiobooks", "books") and q.get("group"):  # an opened series (12 November 2026)
            from . import group_complete
            index = group_complete.tag_audiobooks(index, cfg.data["services"])
        sort = q.get("sort") if q.get("sort") in ("az", "added", "year") else "az"
        until = q.get("until", "") if re.match(r"^[A-Z#]$", q.get("until", "")) else ""
        out = wall(index, tab, q.get("q", "")[:120], q.get("chip", ""), sort, q.get("group", "")[:200],
                   _int(q.get("offset"), 0, 0, 10 ** 6), _int(q.get("limit"), 40, 1, WALL_MAX), until,
                   _by(q, tab), arrived=_arrivals(reelix) if sort == "added" else None)
        with _state_lock:
            out["error"] = _state["errors"].get(tab, "")
            out["refreshing"] = tab in _building
        out["view"] = views(data_dir).get(tab, {})
        if tab == "films":  # Play in Jellyfin (DASH-480): where Play links go, or that no address is set yet
            from .mediaservers.jellyfin import play as jellyfin_play
            out["play"] = jellyfin_play.address_for(cfg.data)
        return h.json(200, out)
    if path == "/api/library/network-logo/tone" and method == "POST":
        # A browser measured a logo (12 November 2026): kept for everyone, so no logo is measured twice. Networks and
        # radio stations ("kind": "station").
        from . import networks, station_logos
        body = h.body()
        try:
            (station_logos if body.get("kind") == "station" else networks).set_tone(data_dir, str(body.get("name") or "")[:200], str(body.get("tone") or ""))
        except LookupError as e:
            return h.error(404, str(e))
        except ValueError as e:
            return h.error(400, str(e))
        return h.json(200, {"ok": True})
    if path == "/api/library/group-detail" and method == "GET":  # an opened collection or series, complete
        from . import group_complete
        try:
            got = group_complete.detail(reelix, cfg.data["services"], tab, q.get("group", "")[:200])
        except services.ServiceError as e:
            return h.error(502, f"Reelix did not answer: {e}")
        return h.json(200, got or {"name": q.get("group", ""), "total": 0, "have": 0, "missing": 0, "items": []})
    if path == "/api/library/group-missing" and method == "POST":  # Add the rest
        from . import group_complete
        body = h.body()
        try:
            out = group_complete.add_missing(data_dir, reelix, cfg.data["services"], tab, str(body.get("group") or "")[:200])
        except LookupError as e:
            return h.error(404, str(e))
        return h.json(200, out)
    if path.startswith("/api/library/series-missing") and tab in ("books", "audiobooks"):  # the books a series is missing (DASH-788)
        from . import series_missing
        if path == "/api/library/series-missing" and method == "GET":
            try:
                return h.json(200, series_missing.check(data_dir, reelix, cfg.data["services"], tab, q.get("group", "")[:200]))
            except services.ServiceError as e:
                return h.error(502, f"Reelix did not answer: {e}")
        if path == "/api/library/series-missing" and method == "POST":
            try:
                body = h.body()
                return h.json(200, series_missing.start(data_dir, reelix, cfg.data["services"], tab, body.get("ids") or [], str(body.get("group") or "")[:200]))
            except ValueError as e:
                return h.error(409, str(e))
            except services.ServiceError as e:
                return h.error(502, f"Reelix did not answer: {e}")
        if path == "/api/library/series-missing/progress" and method == "GET":
            return h.json(200, series_missing.progress())
    if path == "/api/library/discover" and method == "GET":  # Discover by area (12 November 2026)
        from . import discover_feeds
        try:
            out = discover_feeds.rows(reelix, tab)
        except services.ServiceError as e:
            return h.error(502, f"Reelix did not answer: {e}")
        out["rows"] = discover_feeds.arrange(out["rows"], discover_feeds.layout(data_dir).get(tab))  # DASH-303
        out["filters"] = discover_feeds.filters(data_dir)  # DASH-301: with the rows, so the page asks once
        return h.json(200, out)
    if path == "/api/library/discover-filters":  # DASH-301: the filters on Discover's rows, remembered for the account
        from . import discover_feeds
        if method == "GET":
            return h.json(200, {"filters": discover_feeds.filters(data_dir)})
        if method == "POST":
            try:
                return h.json(200, {"filters": discover_feeds.save_filters(data_dir, h.body().get("filters") or {})})
            except ValueError as e:
                return h.error(400, str(e))
    if path == "/api/library/discover-layout":  # DASH-303: which rows Discover shows and their order, in Settings
        from . import discover_feeds
        try:
            listed = discover_feeds.rows(reelix, tab)["rows"]
        except services.ServiceError as e:
            return h.error(502, f"Reelix did not answer: {e}")
        try:
            if method == "GET":
                return h.json(200, discover_feeds.describe(data_dir, listed, tab))
            if method == "POST":
                b = h.body()
                return h.json(200, discover_feeds.save_layout(data_dir, listed, tab, b.get("order"), b.get("hidden")))
            if method == "DELETE":
                return h.json(200, discover_feeds.reset_layout(data_dir, listed, tab))
        except ValueError as e:
            return h.error(400, str(e))
    if path == "/api/library/discover-row" and method == "GET":
        from . import discover_feeds
        try:
            return h.json(200, discover_feeds.row(reelix, tab, q.get("row", "")))
        except ValueError as e:
            return h.error(400, str(e))
        except services.ServiceError as e:
            return h.error(502, f"Reelix did not answer: {e}")
    if path == "/api/library/discover-radio-search" and method == "GET":  # DASH-339: radio search across every source
        from . import discover_feeds
        try:
            return h.json(200, discover_feeds.radio_search(reelix, q.get("q", ""), q.get("stations") == "1", q.get("feeds") == "1"))
        except ValueError as e:
            return h.error(400, str(e))
        except services.ServiceError as e:
            return h.error(502, f"Reelix did not answer: {e}")
    if path == "/api/library/radio-logos" and method == "GET":  # Settings, Radio, Station logos (12 November 2026)
        from . import station_logos
        stations = [g["name"] for g in groups(load(data_dir, reelix, "radio"), "radio")]
        return h.json(200, station_logos.summary(data_dir, stations))
    if path == "/api/library/radio-logos" and method == "POST":
        from . import station_logos
        length = h.content_length()
        if length > 60 * 1024 * 1024:
            return h.error(413, "That zip is larger than 60 MB")
        raw = h.rfile.read(length) if length else b""
        h._body_read = True
        try:
            return h.json(200, station_logos.add_zip(data_dir, raw))
        except ValueError as e:
            return h.error(400, str(e))
    if path == "/api/library/station-logo" and method == "GET":
        # The owner's own station logos (12 November 2026), from data/library/station-logos/.
        from . import station_logos
        found = station_logos.picture(data_dir, q.get("name", "")[:200])
        if not found:
            return h.send(404, b"", "text/plain; charset=utf-8", {"Cache-Control": "private, max-age=600"})
        return h.send(200, found[0], found[1], {"Cache-Control": "private, max-age=86400"})
    if path == "/api/library/network-logo" and method == "GET":
        from . import networks
        url = networks.logo_of(data_dir, q.get("name", "")[:200])
        found = poster(data_dir, url, size="wall") if url and cfg.data["show_posters"] else None
        if not found:
            return picture_cache.missing(h.send, found is BUSY)
        return h.send(200, found[0], found[1], {"Cache-Control": picture_cache.cache_control()})
    if path == "/api/library/groups" and method == "GET":
        index = load(data_dir, reelix, tab)
        from . import group_complete
        if tab in ("audiobooks", "books"):  # series from Audiobookshelf (12 November 2026)
            index = group_complete.tag_audiobooks(index, cfg.data["services"])
        found = groups(index, tab, _by(q, tab))
        if tab in ("films", "audiobooks", "books") and not _by(q, tab):
            try:  # whole collections and series, with what is missing (12 November 2026)
                found = group_complete.banners(tab, found, reelix, cfg.data["services"], cfg.data.get("series_groups"))
            except Exception:  # noqa: BLE001 - the groups still show what you have
                pass
        if tab == "radio" and not q.get("by"):  # station logos, from the owner's own files (12 November 2026)
            from . import station_logos
            for g in found:
                logo = station_logos.logo_of(data_dir, g["name"])
                g["logo"] = f"/api/library/station-logo?tab=radio&name={urllib.parse.quote(g['name'])}" if logo else ""
                g["logo_tone"] = logo.get("tone", "") if logo else ""
                g["logo_kind"] = "station"
        if tab == "tv":  # DASH-264: network logos, looked up in the background the first time
            from . import networks
            networks.refresh(data_dir, reelix, index)
            have = networks.known(data_dir)
            for g in found:
                g["logo"] = f"/api/library/network-logo?tab=tv&name={urllib.parse.quote(g['name'])}" if (have.get(g["name"].lower()) or {}).get("url") else ""
                g["logo_tone"] = (have.get(g["name"].lower()) or {}).get("tone", "") if g["logo"] else ""
        extra = {}
        if tab in ("audiobooks", "books") and not _by(q, tab):  # the folders that are groups, for Settings (DASH-826)
            extra["folders"] = group_complete.group_folders(group_complete.abs_series(cfg.data["services"]), cfg.data.get("series_groups"))
        return h.json(200, {"groups": found, **extra,
                            "label": GROUPS.get(f"{tab}-{_by(q, tab)}" if _by(q, tab) else tab, "Group")})
    if path == "/api/library/watched" and method == "POST":
        from .mediaservers.jellyfin import watched as _watched
        b = h.body()
        item_id = _int(b.get("id"), 0, 1, 10 ** 12)
        try:
            n = _watched.mark(cfg, b.get("ids"), bool(b.get("watched")))
        except ValueError as e:
            return h.error(400, str(e))
        except services.ServiceError as e:
            from . import mediaserver
            return h.error(502, f"{(mediaserver.active(cfg.data) or mediaserver.ADAPTERS[mediaserver.DEFAULT]()).name} said no: {e}")
        services.forget(f"library-item-{tab}-{item_id}")
        said = ("Marked as watched" if b.get("watched") else "Marked as not watched") + (f" ({n} episodes)" if n > 1 else "")
        return h.json(200, {"said": said, "item": item(data_dir, reelix, tab, item_id, cfg)})
    if path in ("/api/library/releases", "/api/library/grab"):
        try:
            if method == "GET":
                return h.json(200, {"releases": releases(reelix, tab, _int(q.get("id"), 0, 1, 10 ** 12), q.get("scope", "item"),
                                                          q.get("season"), q.get("episode"))})
            b = h.body()
            said = grab(reelix, b.get("guid"), b.get("indexer_id"), bool(b.get("force")))
            logs.event("info", "library", f"Chose a download: {str(b.get('title', ''))[:120]}")
            services.forget("queue")
            return h.json(200, {"said": said})
        except ValueError as e:
            return h.error(400, str(e))
        except services.ServiceError as e:
            return h.error(502, f"Reelix said no: {e}")
    if path == "/api/library/act" and method == "POST":
        b = h.body()
        item_id = _int(b.get("id"), 0, 1, 10 ** 12)
        try:
            said = act(reelix, tab, item_id, str(b.get("action", "")), str(b.get("scope") or "item"), b.get("season"),
                       b.get("episode"), bool(b.get("delete_files")))
        except ValueError as e:
            return h.error(400, str(e))
        except services.ServiceError as e:
            return h.error(502, f"Reelix said no: {e}")
        logs.event("info", "library", f"{tab} {item_id}: {said}")
        services.forget(f"library-item-{tab}-{item_id}")
        if b.get("action") in ("delete",):
            _background(data_dir, reelix, tab)  # the wall loses it
        return h.json(200, {"said": said, "item": None if b.get("action") == "delete" else item(data_dir, reelix, tab, item_id, cfg)})
    if path == "/api/library/change" and method in ("GET", "POST"):  # DASH-206: quality and folder
        try:
            if method == "GET":
                return h.json(200, change_choices(reelix, tab, _int(q.get("id"), 0, 1, 10 ** 12)))
            b = h.body()
            item_id = _int(b.get("id"), 0, 1, 10 ** 12)
            said = change(reelix, tab, item_id, b.get("profile_id"), b.get("folder_id"), b.get("move_files", True))
        except ValueError as e:
            return h.error(400, str(e))
        except services.ServiceError as e:
            return h.error(502, f"Reelix said no: {e}")
        logs.event("info", "library", f"{tab} {item_id}: {said}")
        services.forget(f"library-item-{tab}-{item_id}")
        return h.json(200, {"said": said, "item": item(data_dir, reelix, tab, item_id, cfg)})
    if path == "/api/library/extras" and method in ("GET", "POST"):  # DASH-209: item page extras
        from . import item_extras as ex
        try:
            if method == "GET":
                item_id = _int(q.get("id"), 0, 1, 10 ** 12)
                part = q.get("part", "")
                if part == "files":
                    return h.json(200, {"files": ex.files(reelix, tab, item_id)})
                if part == "rename":
                    return h.json(200, {"changes": ex.rename_preview(reelix, tab, item_id)})
                if part == "history":
                    return h.json(200, {"history": ex.history(reelix, tab, item_id)})
                return h.error(400, "Ask for files, rename or history")
            b = h.body()
            item_id = _int(b.get("id"), 0, 1, 10 ** 12)
            action = str(b.get("action", ""))
            if action in ("refresh", "rescan"):
                said = ex.refresh(reelix, tab, item_id, rescan=action == "rescan")
            elif action == "rename":
                said = ex.rename(reelix, tab, item_id, b.get("file_ids"))
            elif action == "delete-file":
                said = ex.delete_file(reelix, tab, _int(b.get("file_id"), 0, 1, 10 ** 12))
            else:
                return h.error(400, "Choose Refresh, Rescan, Rename or Delete this file")
        except ValueError as e:
            return h.error(400, str(e))
        except services.ServiceError as e:
            return h.error(502, f"Reelix said no: {e}")
        logs.event("info", "library", f"{tab} {item_id}: {said}")
        services.forget(f"library-item-{tab}-{item_id}")
        return h.json(200, {"said": said})
    if path == "/api/library/bulk" and method == "POST":  # DASH-206: several at once
        b = h.body()
        try:
            said = bulk(reelix, tab, b.get("ids") or [], str(b.get("action", "")), bool(b.get("delete_files")))
        except ValueError as e:
            return h.error(400, str(e))
        except services.ServiceError as e:
            return h.error(502, f"Reelix said no: {e}")
        logs.event("info", "library", f"{tab}: {said}")
        _background(data_dir, reelix, tab)
        return h.json(200, {"said": said})
    if path == "/api/library/match" and method == "GET":  # Change match: what it could be (11 November 2026)
        from . import rematch
        try:
            return h.json(200, {"results": rematch.search(reelix, tab, q.get("q", ""))})
        except (ValueError, services.ServiceError) as e:
            return h.error(400, str(e))
    if path == "/api/library/match" and method == "POST":
        from . import rematch
        body = h.body()
        try:
            out = rematch.change(reelix, tab, body.get("id"), body.get("key"))
        except (ValueError, services.ServiceError) as e:
            return h.error(400, str(e))
        services.forget(f"library-item-{tab}-{body.get('id')}")
        _background(data_dir, reelix, tab)  # the tab's list reads Reelix again
        logs.event("info", "library", f"Change match ({tab}): {out['said']}")
        return h.json(200, out)
    if path == "/api/library/item" and method == "GET":
        item_id = _int(q.get("id"), 0, 0, 10 ** 12)
        return h.json(200, services.cached(f"library-item-{tab}-{item_id}", ITEM_SECONDS,
                                           lambda: item(data_dir, reelix, tab, item_id, cfg)))
    return h.error(404, "Not found")
