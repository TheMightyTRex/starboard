"""Search the sites directly (DASH-213): a free search across the sites Reelix searches, and Get this one.

Reelix's own Search page does the same (GET /indexers/search, POST /releases/grab with the release's own link, which
Reelix calls a raw grab). Both need only Reelix's Manage library right, so Starboard's manager key is enough and no
password is asked. A raw grab is not tied to a film or an episode: the download is followed in the queue, and Reelix
waits for someone to say what it is when it finishes (Activity, Downloads).

The release links (which can hold a private site's key) stay on the server: the browser gets the results without
them and a token, and Get this one sends the token and the row's number back. The last few searches are kept in
memory for 30 minutes, then dropped (lightweight rule). 13 November 2026.
"""
import re
import secrets
import threading
import time
import unicodedata

from . import services

KINDS = {"all": "basic", "films": "movie", "tv": "tv", "books": "book", "audiobooks": "book", "music": "music"}
# Reelix's search has no audiobook kind: it is the book kind with its `format` filter (DASH-835). It has no radio kind
# at all, so Radio is not offered here; Discover, Radio searches the radio directories instead.
FORMATS = {"audiobooks": "audiobook"}
KEEP_FOR = 1800  # seconds a search's results can still be got
KEEP_AT_MOST = 5  # searches kept at once
SHOWN = 100  # results asked of Reelix
FLAGS = {"freeleech": "Free to download", "halfleech": "Half counts", "double_upload": "Double upload", "internal": "Site's own release",
         "scene": "Scene", "nuked": "Nuked", "free_upload_slot": "Free upload slot"}
# Words that do not count when a title is matched against what was searched (DASH-839). Kept short on purpose.
STOPWORDS = frozenset("a an and the of in on at to for by with from or is are".split())
# A title that says it is spoken. Used for the Audiobooks kind, together with the site's own 3000 to 3999 categories.
SPOKEN = re.compile(r"audio\s?books?|\bm4b\b|unabridged|\bread by\b|\bnarrated\b|\bnarrator\b", re.I)
# Audiobooks are asked of the AudioBookBay (cached) plug-in first (DASH-840, 17 December 2026): its own copy of the site's
# listings, searched on this computer. Only when it has nothing for the words, or is not turned on or not answering, does
# the search go to Reelix's sites as before, and the page says so.
CACHE_PLUGIN = "audiobookbay"
CACHE_PATH = "/search"  # the plug-in's POST route: {q, limit} answers {source, total, results}
CACHE_SHOWN = 100
CACHE_SOURCE = "AudioBookBay (cached)"
FALLBACK = "Not in the cache; searched the sites through Reelix"
_kept = {}
_lock = threading.Lock()


def _reelix(svcs):
    found = services.reelix_native(svcs)
    if not found:
        raise ValueError("Reelix is not on your dashboard with its key. Add it in Settings, Manage apps")
    return found[0]


def _forget_old(now):
    for k in [k for k, v in _kept.items() if now - v[0] > KEEP_FOR]:
        del _kept[k]
    while len(_kept) >= KEEP_AT_MOST:
        del _kept[min(_kept, key=lambda k: _kept[k][0])]


def _words(text):
    """Lower case words without accents or apostrophes, so Man's and Mans match and dots in a release name split."""
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", text.replace("'", ""))


def _judge(release, wanted, kind):
    """(hidden reason or "", full match). Some sites answer a book search with their latest items whatever the words
    were, and the audiobook filter does not remove every ebook category (DASH-839). Books and Audiobooks need every
    word searched; the other kinds hide a release only when it shares none of them."""
    title = str(release.get("title") or "")
    have = set(_words(title))
    full = all(w in have for w in wanted)
    if kind == "audiobooks":
        cats = [c for c in release.get("categories") or [] if isinstance(c, int) and not isinstance(c, bool)]
        if cats and not any(3000 <= c < 4000 for c in cats) and not SPOKEN.search(title):
            return "kind", full
    if kind in ("books", "audiobooks"):
        if not full:
            return "words", full
    elif wanted and not any(w in have for w in wanted):
        return "words", full
    return "", full


def _cache_ready(data_dir):
    """The cache plug-in's manifest when it is turned on and has a container, else None."""
    from . import plugin_discover, plugins_admin
    listed = {p["id"]: p["state"] for p in plugins_admin.basics(data_dir)}
    if listed.get(CACHE_PLUGIN) != "enabled":
        return None
    m = plugin_discover._manifest(data_dir, CACHE_PLUGIN)
    return m if m.get("containers") else None


def _from_cache(data_dir, q):
    """(rows, problem): the cache's matches for the words. The problem is "" when the cache answered (even with nothing),
    else one sentence saying why it could not be asked."""
    from . import plugin_discover
    m = _cache_ready(data_dir)
    if m is None:
        return [], "The AudioBookBay cache is not turned on"
    try:
        got = plugin_discover._ask(data_dir, CACHE_PLUGIN, m, CACHE_PATH, {"q": q, "limit": CACHE_SHOWN})
    except ValueError as e:
        return [], str(e)
    rows = [r for r in got.get("results") or [] if isinstance(r, dict) and str(r.get("id") or "").strip()]
    return rows, ""


def _cache_row(i, r):
    size = r.get("size")
    return {"hidden": "", "full": True, "n": i, "title": str(r.get("title") or ""), "site": CACHE_SOURCE, "site_id": None, "source": "cache",
            "protocol": "torrent", "size": size if isinstance(size, int) and not isinstance(size, bool) else None, "seeders": None,
            "peers": None, "grabs": None, "published": r.get("published"), "flags": [], "info_url": _safe_url(r.get("info_url")),
            "can_get": True}


def _keep(releases, kind):
    """Keeps a search's results for Get this one and returns its token."""
    now = time.time()
    token = secrets.token_urlsafe(12)
    with _lock:
        _forget_old(now)
        _kept[token] = (now, releases, kind)
    return token


def search(svcs, q, kind="all", site=None, data_dir=None):
    """Audiobooks: the cache first when data_dir is given and no one site is chosen; Reelix's sites otherwise or on a fallback."""
    q = " ".join(str(q or "").split())
    if len(q) < 2 or len(q) > 200:
        raise ValueError("Type at least 2 letters to search for")
    if kind not in KINDS:
        raise ValueError("Choose what to search for from the list")
    asked = kind == "audiobooks" and data_dir is not None and site in (None, "", "all")
    problem = ""
    if asked:
        cached, problem = _from_cache(data_dir, q)
        if cached:
            rows = [_cache_row(i, r) for i, r in enumerate(cached)]
            releases = [{"cache_id": str(r["id"]), "title": row["title"]} for r, row in zip(cached, rows)]
            token = _keep(releases, kind)
            return {"token": token, "q": q, "kind": kind, "results": rows, "source": "cache", "fallback": False,
                    "note": "From the AudioBookBay cache. Get this one sends it to Reelix as an audiobook.",
                    "sites": [{"id": None, "name": CACHE_SOURCE, "count": len(rows), "seconds": 0.0, "error": ""}],
                    "hidden": {"words": 0, "kind": 0}}
    params = {"q": q, "kind": KINDS[kind], "limit": SHOWN}
    if kind in FORMATS:
        params["format"] = FORMATS[kind]
    if site not in (None, "", "all"):
        try:
            params["ids"] = str(int(site))
        except (TypeError, ValueError):
            raise ValueError("Choose a site from the list") from None
    reelix = _reelix(svcs)
    try:
        answer = services._api(reelix, "/indexers/search", params, timeout=90) or {}
    except services.ServiceError as e:
        raise ValueError(f"Reelix could not search: {e}") from None
    releases = [r for r in answer.get("releases") or [] if isinstance(r, dict) and r.get("guid") and r.get("indexer_id") is not None]
    wanted = [w for w in _words(q) if w not in STOPWORDS] or _words(q)
    rows = []
    for i, r in enumerate(releases):
        hidden, full = _judge(r, wanted, kind)
        rows.append({"hidden": hidden, "full": full, "n": i, "title": str(r.get("title") or ""), "site": str(r.get("indexer") or ""), "site_id": r.get("indexer_id"), "source": "reelix",
                     "protocol": "usenet" if r.get("protocol") == "usenet" else "torrent", "size": r.get("size"),
                     "seeders": r.get("seeders"), "peers": r.get("peers"), "grabs": r.get("grabs"), "published": r.get("publish_date"),
                     "flags": [FLAGS[f] for f in r.get("indexer_flags") or [] if f in FLAGS], "info_url": _safe_url(r.get("info_url")),
                     "can_get": bool(r.get("download_url") or r.get("magnet_url"))})
    outcome = [{"id": o.get("indexer_id"), "name": str(o.get("name") or ""), "count": int(o.get("count") or 0),
                "seconds": round((o.get("elapsed_ms") or 0) / 1000, 1), "error": str(o.get("error") or "")}
               for o in answer.get("indexers") or [] if isinstance(o, dict)]
    token = _keep(releases, kind)
    note = (FALLBACK + (f". {problem}." if problem else "")) if asked else ""
    return {"token": token, "q": q, "kind": kind, "results": rows, "sites": outcome, "source": "reelix", "fallback": asked, "note": note,
            "hidden": {k: sum(1 for r in rows if r["hidden"] == k) for k in ("words", "kind")}}


def _what_it_is(release, searched):
    """What a raw grab says about the release so Reelix files it in the right download category (DASH-812): `content_kind`
    (ebook, audiobook or music; the search has no radio kind) when it is certain, and the site's own `categories`, which
    Reelix reads only to infer a kind. Films and series get no `content_kind`: Reelix's movie category is what they have
    always used. A Reelix from before 15 December 2026 ignores both."""
    cats = [int(c) for c in release.get("categories") or [] if isinstance(c, int) and not isinstance(c, bool) and 0 < c < 1_000_000][:20]
    out = {"categories": cats} if cats else {}
    if 3030 in cats or searched == "audiobooks":
        out["content_kind"] = "audiobook"
    elif any(7000 <= c < 8000 for c in cats) or searched == "books":
        out["content_kind"] = "ebook"
    elif searched == "music" or 3040 in cats:
        out["content_kind"] = "music"
    return out


def _safe_url(url):
    """A release's page on its site, for a link: only http and https, never a magnet or a script."""
    url = str(url or "")
    return url if url.startswith(("https://", "http://")) and len(url) < 2000 else ""


def grab(svcs, token, n, data_dir=None):
    with _lock:
        _forget_old(time.time())
        kept = _kept.get(str(token or ""))
    if not kept:
        raise ValueError("These results are too old to get from. Search again")
    try:
        r = kept[1][int(n)]
    except (TypeError, ValueError, IndexError):
        raise ValueError("Choose a result from the list") from None
    if r.get("cache_id") is not None:  # a cache row: the plug-in gives the link and Reelix gets it, as Discover's Add does
        from . import plugin_discover
        if data_dir is None:
            raise ValueError("The cache is not reachable from here. Search again")
        out = plugin_discover.add(data_dir, svcs, CACHE_PLUGIN, r["cache_id"])
        return {"done": out["done"], "title": out["title"], "client": out["client"], "queue_id": None}
    link = r.get("download_url") or r.get("magnet_url")
    if not link:
        raise ValueError("This site gave no link to download it with")
    body = {"guid": str(r["guid"]), "indexer_id": int(r["indexer_id"]), "download_url": link, "title": str(r.get("title") or "")}
    body.update(_what_it_is(r, kept[2]))
    try:
        out = services._api(_reelix(svcs), "/releases/grab", method="POST", body=body, timeout=60) or {}
    except services.ServiceError as e:
        raise ValueError(f"Reelix did not get it: {e}") from None
    services.forget("queue")
    client = out.get("download_client") or "the download app"
    return {"done": f"Sent to {client}", "title": body["title"], "client": client, "queue_id": out.get("queue_id")}


def route(handler, method, path):
    """GET /api/reelix/sites/search?q=&kind=&site= and POST /api/reelix/sites/grab {token, n}."""
    import urllib.parse
    from . import logs
    svcs = handler.app.config.data["services"]
    try:
        if path == "/api/reelix/sites/search" and method == "GET":
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(handler.path).query))
            return handler.json(200, search(svcs, q.get("q"), q.get("kind") or "all", q.get("site"), data_dir=handler.app.data_dir))
        if path == "/api/reelix/sites/grab" and method == "POST":
            body = handler.body()
            out = grab(svcs, body.get("token"), body.get("n"), data_dir=handler.app.data_dir)
            logs.event("info", "reelix", f"Search the sites: {out['done'].lower()}: {out['title']}")
            return handler.json(200, out)
    except ValueError as e:
        return handler.error(400, str(e))
    return handler.error(404, "Not found")
