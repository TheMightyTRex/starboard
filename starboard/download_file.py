"""Downloads, From a link, A torrent or newsgroup file (DASH-677): a .torrent or .nzb file chosen on the page is checked
here and handed to the download app that is installed for that kind: qBittorrent for a .torrent, NZBGet or SABnzbd for
an .nzb. The file is held in memory only: it is never written to a disk, and it is gone as soon as the answer is sent.

Nothing is added to the public API. Only the standard library is used."""
import base64
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from xml.parsers import expat

from . import services

MAX_TORRENT = 5 * 1024 * 1024      # real torrent files are a few hundred kilobytes; a very large one is a few megabytes
MAX_NZB = 25 * 1024 * 1024         # a big NZB is a few megabytes of text
MAX_NZB_ELEMENTS = 500_000          # a 25 MB NZB holds well under this many elements
LIMITS = {"torrent": MAX_TORRENT, "nzb": MAX_NZB}
WORDS = {"torrent": "a torrent file (.torrent)", "nzb": "a newsgroup file (.nzb)"}
APPS = {"torrent": ("qbittorrent",), "nzb": ("nzbget", "sabnzbd")}  # the order is the order Starboard prefers
NAMES = {"torrent": "qBittorrent", "nzb": "NZBGet or SABnzbd"}


class FileProblem(ValueError):
    """Said to the person as it is: it is the reason the file was not sent."""


def kind_of(name):
    """torrent or nzb, from the file's name (the content is checked after)."""
    lower = str(name or "").lower()
    if lower.endswith(".torrent"):
        return "torrent"
    if lower.endswith(".nzb"):
        return "nzb"
    raise FileProblem("Choose a torrent file (.torrent) or a newsgroup file (.nzb)")


def clean_name(name):
    """A short, plain file name: no folders, no control characters, no quotes."""
    base = re.split(r"[\\/]", str(name or ""))[-1]
    base = re.sub(r"[\x00-\x1f\x7f\"<>|:*?]", "", base).strip(" .")
    return base[:120] or "download"


def size_words(n):
    return f"{n / 1048576:.0f} MB" if n >= 1048576 * 10 else f"{n / 1048576:.1f} MB" if n >= 1048576 else f"{max(1, round(n / 1024))} KB"


def limit_words(kind):
    return f"{WORDS[kind][0].upper()}{WORDS[kind][1:]} can be up to {LIMITS[kind] // 1048576} MB"


# A .torrent is bencoded text: integers i42e, strings 3:abc, lists l...e and dictionaries d...e. It is read strictly
# and no deeper than 16 levels, so a crafted file cannot use up the memory or the stack.

def _bdecode(data, at=0, depth=0):
    if depth > 16 or at >= len(data):
        raise FileProblem("That is not a real torrent file")
    c = data[at:at + 1]
    if c == b"i":
        end = data.find(b"e", at)
        text = data[at + 1:end] if end > 0 else b""
        if not re.fullmatch(rb"-?\d{1,18}", text):
            raise FileProblem("That is not a real torrent file")
        return int(text), end + 1
    if c == b"l" or c == b"d":
        at += 1
        items = []
        while data[at:at + 1] != b"e":
            if at >= len(data):
                raise FileProblem("That is not a real torrent file")
            item, at = _bdecode(data, at, depth + 1)
            items.append(item)
        if c == b"l":
            return items, at + 1
        if len(items) % 2 or not all(isinstance(k, bytes) for k in items[::2]):
            raise FileProblem("That is not a real torrent file")
        return dict(zip(items[::2], items[1::2])), at + 1
    if c.isdigit():
        colon = data.find(b":", at)
        text = data[at:colon] if colon > 0 else b""
        if not re.fullmatch(rb"\d{1,10}", text):
            raise FileProblem("That is not a real torrent file")
        start = colon + 1
        end = start + int(text)
        if end > len(data):
            raise FileProblem("That is not a real torrent file")
        return data[start:end], end
    raise FileProblem("That is not a real torrent file")


def check_torrent(data):
    """The torrent's name and how many files it holds, or a FileProblem."""
    if not data.startswith(b"d"):
        raise FileProblem("That is not a real torrent file")
    top, end = _bdecode(data)
    if end != len(data) or not isinstance(top, dict):
        raise FileProblem("That is not a real torrent file")
    info = top.get(b"info")
    if not isinstance(info, dict) or not isinstance(info.get(b"name"), bytes):
        raise FileProblem("That torrent file has no list of what to download")
    files = info.get(b"files")
    if isinstance(files, list):
        if not files or not all(isinstance(f, dict) and isinstance(f.get(b"length"), int) for f in files):
            raise FileProblem("That torrent file has no list of what to download")
        count = len(files)
    elif isinstance(info.get(b"length"), int) and info[b"length"] > 0:
        count = 1
    elif isinstance(info.get(b"file tree"), dict):  # version 2 torrents
        count = 1
    else:
        raise FileProblem("That torrent file has no list of what to download")
    return {"title": info[b"name"].decode("utf-8", "replace")[:120], "files": count}


def check_nzb(data):
    """The NZB's name and how many files it names, or a FileProblem. The XML is read only when it has no DOCTYPE, so
    nothing it says can pull in another file or grow without limit."""
    if data[:2] == b"\x1f\x8b":
        raise FileProblem("That newsgroup file is packed. Unpack it and choose the .nzb inside")
    head = data[:4096].lstrip(b"\xef\xbb\xbf \t\r\n")
    if not head.startswith(b"<"):
        raise FileProblem("That is not a real newsgroup file")
    files, titles, segments = _read_nzb(data)
    if not files or not segments:
        raise FileProblem("That newsgroup file does not name anything to download")
    return {"title": (titles[0] if titles else files[0])[:120], "files": len(files)}


def _read_nzb(data):
    """Reads the NZB with the expat parser directly, so nothing is built from the XML and a DOCTYPE, an entity or too
    many elements stops the read at once. Returns the file subjects, the title meta values and the segment count."""
    files, titles, state = [], [], {"elements": 0, "segments": 0, "depth": 0, "root": None, "meta": None}

    def refuse(*_):
        raise FileProblem("That newsgroup file uses features that are not allowed")

    def start(name, attrs):
        name = name.rsplit("}", 1)[-1] if "}" in name else name
        state["elements"] += 1
        if state["elements"] > MAX_NZB_ELEMENTS:
            raise FileProblem("That newsgroup file is too big to read")
        if state["root"] is None:
            state["root"] = name.lower()
            if state["root"] != "nzb":
                raise FileProblem("That is not a real newsgroup file")
        state["depth"] += 1
        if name == "file" and state["depth"] == 2:
            files.append(attrs.get("subject") or "")
        elif name == "segment":
            state["segments"] += 1
        elif name == "meta" and (attrs.get("type") or "").lower() == "title":
            state["meta"] = []

    def end(name):
        state["depth"] -= 1
        if state["meta"] is not None:
            text = "".join(state["meta"]).strip()
            if text:
                titles[:] = [text]  # the last title wins
            state["meta"] = None

    def chars(text):
        if state["meta"] is not None:
            state["meta"].append(text)

    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartDoctypeDeclHandler = refuse
    parser.EntityDeclHandler = refuse
    parser.ExternalEntityRefHandler = refuse
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    try:
        parser.Parse(data, True)
    except expat.ExpatError:
        raise FileProblem("That is not a real newsgroup file") from None
    if state["root"] is None:
        raise FileProblem("That is not a real newsgroup file")
    return files, titles, state["segments"]


def check(kind, data):
    if not data:
        raise FileProblem("That file is empty")
    if len(data) > LIMITS[kind]:
        raise FileProblem(f"{limit_words(kind)}. This one is {size_words(len(data))}")
    return check_torrent(data) if kind == "torrent" else check_nzb(data)


def apps_for(kind, all_services):
    """The apps that can take this kind of file, the first the one Starboard uses: enabled, with an address and a key."""
    found = [s for s in all_services if s.get("enabled", True) and s.get("url") and s.get("api_key") and s["type"] in APPS[kind]]
    return sorted(found, key=lambda s: APPS[kind].index(s["type"]))


def status(all_services):
    """What the page needs to say before anything is chosen: which app takes each kind, or none."""
    out = {}
    for kind in LIMITS:
        found = apps_for(kind, all_services)
        out[kind] = {"app": found[0]["name"] if found else "", "max_mb": LIMITS[kind] // 1048576, "map": category_map(kind, all_services)}
    out["categories"] = services.category_list()  # the general set, the same words as Recently finished and the Queue
    return out


KIND_FIELDS = {"tv": "series", "movie": "film", "music": "music", "book": "book", "audiobook": "audiobook", "radio": "radio"}
ARR_KIND = {"sonarr": "series", "radarr": "film", "lidarr": "music", "readarr": "book"}


def _categories_in(client, arr_type):
    """(name, kind) pairs from one download client entry: Sonarr, Radarr, Lidarr and Readarr list them as fields such as
    tvCategory, Reelix as settings such as tv_category."""
    pairs = []
    fields = {f.get("name"): f.get("value") for f in client.get("fields") or [] if isinstance(f, dict)}
    fields.update({k: v for k, v in (client.get("settings") or {}).items()})
    for key, value in fields.items():
        low = re.sub(r"[^a-z]", "", str(key).lower())
        if not low.endswith("category") or not isinstance(value, str) or not value.strip():
            continue
        lead = low[: -len("category")]
        kind = KIND_FIELDS.get(lead) or (ARR_KIND.get(arr_type) if lead == "" else None)
        if kind:
            pairs.append((value.strip()[:80], kind))
    return pairs


def categories(kind, all_services):
    """The categories your apps already use for the download app that takes this kind of file, read from each app's own
    download app settings: [{name, kind}]."""
    found = apps_for(kind, all_services)
    mine = found[0]["type"] if found else ""
    seen, out = set(), []
    for arr in all_services:
        # A Reelix has no /downloadclient in its compatible API: it is asked below, for what it sends itself (DASH-812).
        if not arr.get("enabled", True) or arr["type"] not in ARR_KIND or not found or arr.get("icon") == "reelix":
            continue
        try:
            clients = services._api(arr, "/downloadclient", timeout=8) or []
        except services.ServiceError:
            continue
        for c in clients if isinstance(clients, list) else []:
            if not isinstance(c, dict) or mine not in re.sub(r"[^a-z]", "", str(c.get("implementation") or c.get("implementationName") or "").lower()):
                continue
            for name, k in _categories_in(c, arr["type"]):
                if name not in seen:
                    seen.add(name)
                    out.append({"name": name, "kind": k})
    # Reelix says what it sends itself, with no *arr app needed (DASH-812). An older Reelix has no such route: skipped.
    if found:
        have = {(c["name"], c["kind"]) for c in out}
        for name, k in reelix_categories(PROTOCOL[kind], all_services):
            if (name, k) not in have:
                have.add((name, k))
                out.append({"name": name, "kind": k})
    return {"categories": out}


PROTOCOL = {"torrent": "torrent", "nzb": "usenet"}  # what Reelix calls the download apps for each kind of file
REELIX_KINDS = {"movie": "film", "tv": "series", "book": "book", "audiobook": "audiobook", "music": "music", "radio": "radio"}


def reelix_categories(protocol, all_services):
    """(name, kind) pairs from each Reelix's own list of the categories it sends to its download apps
    (GET /downloadclients/categories, the manager key is enough): [(name, general kind)]. It uses `effective`, what a grab
    would send after Reelix's own fall backs, so audiobooks and radio series get the category Reelix tracks. When Reelix has
    no separate audiobook category the books one is not listed again: category_for falls back to it and the page says so.
    A Reelix that has no such route (older) or does not answer gives nothing. One small request, only when a page asks."""
    pairs = []
    for reelix in services.reelix_native(all_services):
        try:
            clients = services._api(reelix, "/downloadclients/categories", timeout=8)
        except services.ServiceError:
            continue
        for c in clients if isinstance(clients, list) else []:
            if not isinstance(c, dict) or c.get("protocol") != protocol:
                continue
            own, now = c.get("categories") or {}, c.get("effective") or {}
            for field, kind in REELIX_KINDS.items():
                name = str(now.get(field) or "").strip()[:80]
                if not name:
                    continue
                if field == "audiobook" and not str(own.get("audiobook") or "").strip():
                    continue  # no category of its own: the books one is used, and the page says so
                pairs.append((name, kind))
    return pairs


def category_map(kind, all_services):
    """The download category your apps use for each general category (services.CATEGORIES), for the app that takes this kind
    of file: {"film": "movies", "series": "tv"}. A general category with no entry has none set up."""
    found = {}
    for c in categories(kind, all_services)["categories"]:
        found.setdefault(c["kind"], c["name"])
    return found


def category_for(cmap, general):
    """The download category for one general category from category_map. Audiobooks use the books category when your apps
    have none of their own."""
    return cmap.get(general) or (cmap.get("book", "") if general == "audiobook" else "")


def _multipart(field, filename, data, content_type, extra=None):
    boundary = "starboard" + base64.b16encode(os.urandom(12)).decode().lower()
    text = b"".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (extra or {}).items())
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n").encode()
    return boundary, text + head + data + f"\r\n--{boundary}--\r\n".encode()


def _qbit_add(service, filename, data, category=""):
    boundary, body = _multipart("torrents", filename, data, "application/x-bittorrent", {"category": category} if category else None)
    req = urllib.request.Request(service["url"].rstrip("/") + "/api/v2/torrents/add", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {service.get('api_key', '')}", "User-Agent": services.USER_AGENT,
                                          "Content-Type": f"multipart/form-data; boundary={boundary}"})
    answer = services._fetch(service, req, 20)
    if isinstance(answer, str) and answer.strip().lower().startswith("fail"):
        raise services.ServiceError(f"{service['name']} did not take it. It may already be in the list, or the file is not one it can use")


def _nzbget_add(service, filename, data, category=""):
    # append(NZBFilename, NZBContent, Category, Priority, AddToTop, AddPaused, DupeKey, DupeScore, DupeMode, PPParameters)
    made = services.nzbget(service, "append", [filename, base64.b64encode(data).decode(), category, 0, False, False, "", 0, "SCORE", []], timeout=30)
    if not isinstance(made, int) or made <= 0:
        raise services.ServiceError(f"{service['name']} did not take it. It may already be in the queue, or the file is not one it can use")


def _sab_add(service, filename, data, category=""):
    boundary, body = _multipart("name", filename, data, "application/x-nzb")
    query = urllib.parse.urlencode({"apikey": service.get("api_key", ""), "output": "json", "mode": "addfile", **({"cat": category} if category else {})})
    base = service["url"].rstrip("/")
    error = None
    for path in ("/api", "/sabnzbd/api"):  # as services.sab: SABnzbd 4 answers on /api, an older one or a URL base on /sabnzbd/api
        req = urllib.request.Request(f"{base}{path}?{query}", data=body, method="POST",
                                     headers={"User-Agent": services.USER_AGENT, "Content-Type": f"multipart/form-data; boundary={boundary}"})
        try:
            answer = services._fetch(service, req, 30)
        except services.ServiceError as e:
            if str(e).startswith("Cannot reach"):
                raise
            error = error or e
            continue
        if isinstance(answer, dict):
            if answer.get("status") is True:
                return
            raise services.ServiceError(f"{service['name']} did not take it: {str(answer.get('error') or 'it said no')[:120]}")
    raise error or services.ServiceError(f"{service['name']} did not answer as expected")


ADD = {"qbittorrent": _qbit_add, "nzbget": _nzbget_add, "sabnzbd": _sab_add}


def hand_over(kind, filename, data, all_services, category=""):
    """Checks the file and sends it to the app. Returns {"said", "app", "title", "files"} or raises FileProblem (the file is
    wrong), LookupError (no app is installed for it) or services.ServiceError (the app did not take it)."""
    info = check(kind, data)
    found = apps_for(kind, all_services)
    if not found:
        raise LookupError(f"No download app is installed for {WORDS[kind]}. Add {NAMES[kind]} to send it")
    app = found[0]
    # The person chooses one of the general categories; the name sent to the app is the one worked out here from the
    # apps' own settings, never text from the page.
    general = str(category or "other")
    words = dict(services.CATEGORIES)
    if general not in words:
        raise FileProblem("Choose Films, Series, Music, Books, Audiobooks, Radio series or Other")
    category = category_for(category_map(kind, all_services), general) if general != "other" else ""
    ADD[app["type"]](app, clean_name(filename), data, category)
    what = f"“{info['title']}”" if info["title"] else "the file"
    return {"app": app["name"], "title": info["title"], "files": info["files"],
            "category": general, "sent_category": category,
            "said": f"Sent {what} to {app['name']}"
                    + (f" in the category {category}" if category else " with no category" + (f", because your apps have none set up for {words[general].lower()}" if general != "other" else ""))
                    + f". Follow it in {app['name']}"}
