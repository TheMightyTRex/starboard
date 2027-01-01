"""A made-up Reelix library for the screenshots and journeys (the Library and Search, DASH-163 and DASH-162).

Nothing real: titles are made from word lists, and each poster is a small picture of two colours drawn here, served
from the made-up Reelix's own address so Starboard fetches it like a real poster. example_server.py answers with
answer(path, query) for GET and add(path, body) for POST under /reelix/api/v1.
"""
import datetime as dt
import os
import random
import struct
import zlib

rnd = random.Random(2026)
TODAY = dt.date.today()
WORDS_A = ["Harbour", "Northern", "Copper", "Midnight", "Quiet", "Paper", "Salt", "Winter", "Glass", "Small", "Tide",
           "Long", "Lantern", "Hidden", "Silver", "Wild", "Distant", "Golden", "Iron", "Velvet"]
WORDS_B = ["Street", "Line", "Valley", "Garden", "Coast", "Planets", "Marsh", "Map", "Orchard", "Hours", "Water",
           "Field", "Keepers", "Station", "Island", "River", "Signal", "Crossing", "Archive", "Bridge"]
PALETTE = [(31, 79, 102), (50, 58, 119), (19, 92, 46), (107, 47, 90), (138, 90, 31), (122, 46, 59), (47, 93, 80), (91, 63, 122)]


def _titles(n, seed):
    r = random.Random(seed)
    out, seen = [], set()
    while len(out) < n:
        t = f"{r.choice(['', '', 'The ', 'A '])}{r.choice(WORDS_A)} {r.choice(WORDS_B)}"
        if r.random() < 0.08:
            t = f"{r.randint(2, 99)} {r.choice(WORDS_B)}"
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def png(n, w=92, h=138):
    """A poster-shaped picture: two colours from the palette, top to bottom, with a lighter band."""
    top, bottom = PALETTE[n % len(PALETTE)], PALETTE[(n * 3 + 1) % len(PALETTE)]
    rows = []
    for y in range(h):
        t = y / (h - 1)
        c = [int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)]
        if h * 0.62 < y < h * 0.7:
            c = [min(255, v + 60) for v in c]
        rows.append(b"\x00" + bytes(c) * w)
    raw = zlib.compress(b"".join(rows))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")


BASE = os.environ.get("EXAMPLE_REELIX_BASE", "")  # set by example_server: http://127.0.0.1:PORT/reelix


def _poster(n):
    return f"{BASE}/posters/{n}.png" if n % 7 else None  # a few have no poster, as in real libraries


def _added(n):
    return (dt.datetime(2026, 1, 1) + dt.timedelta(days=(n * 37) % 300)).isoformat() + "Z"


# Search's filters (DASH-301): a mix of genres, languages, ratings, followed or not and below the quality wanted.
GENRES = ["Drama", "Comedy", "Thriller", "Family", "Science Fiction", "Documentary"]
FILMS = []
for i, t in enumerate(_titles(64, 1), 1):
    year = 2027 if i in (13, 41) else 1975 + (i * 7) % 52  # two coming soon
    status = "announced" if year > 2026 else "released"
    FILMS.append({"id": i, "tmdb_id": 7000 + i, "title": t, "sort_title": "", "year": year, "status": status, "has_file": status == "released" and i % 5 != 0,
                  "monitored": i % 11 != 0, "runtime_minutes": 85 + i % 70, "certification": ["U", "PG", "12A", "15"][i % 4],
                  "images": {"poster": _poster(i)}, "added": _added(i), "overview": "A made-up film for the preview.",
                  "studio": "Example Pictures", "genres": [GENRES[i % 6]] + ([GENRES[(i + 2) % 6]] if i % 3 == 0 else []),
                  "original_language": ["en", "en", "en", "fr", "ja", "es"][i % 6],
                  "movie_file": {"id": 5000 + i, "cutoff_met": i % 4 != 1} if status == "released" and i % 5 != 0 else None,
                  "collection": {"id": 1, "title": "The Harbour Films"} if i in (3, 9, 27) else None})
SERIES = []
for i, t in enumerate(_titles(30, 2), 1):
    total = 6 + i % 20
    SERIES.append({"id": i, "tmdb_id": 7100 + i, "title": t, "sort_title": "", "year": 2000 + i % 25, "status": "upcoming" if i == 7 else "continuing" if i % 3 else "ended",
                   "network": ["BBC One", "Channel 4", "ITV1", "Sky Atlantic"][i % 4], "last_aired": f"{2001 + i % 25}-03-01",
                   "images": {"poster": _poster(i + 100)}, "added": _added(i + 3), "overview": "A made-up series for the preview.",
                   "statistics": {"episode_file_count": total if i % 4 else total // 2, "episode_count": total, "season_count": 2},
                   "first_aired": f"{2000 + i % 25}-01-10", "genres": [GENRES[(i + 1) % 6]], "monitored": i % 9 != 0,
                   "original_language": ["en", "en", "da", "ko"][i % 4], "certification": ["12", "15", "PG", "18"][i % 4]})
AUTHORS = ["Mara Ellison", "Owen Brightwater", "Lise Moreau", "Tomas Ferrand", "J. Okafor"]
NARRATORS = ["Sam Oduya", "Priya Lane", "Hugh Calder", "Sam Oduya, Priya Lane"]  # narrator pages (DASH-261)
BOOKS = []
for i, t in enumerate(_titles(40, 3), 1):
    BOOKS.append({"id": i, "title": t, "sort_title": "", "year": 1990 + i % 36, "release_date": f"{1990 + i % 36}-05-01",
                  "author_name": AUTHORS[i % 5], "images": {"poster": _poster(i + 200)}, "added": _added(i + 5),
                  "monitored_ebook": i % 3 != 0, "monitored_audiobook": i % 2 == 0, "ebook_file": {"id": i, "quality_name": "EPUB"} if i % 4 or i == 4 else None,  # book 4 is owned, so its series lists on Series (17 December 2026)
                  "audiobook_file": {"id": i, "narrator": NARRATORS[(i // 6) % 4], "cutoff_met": i != 18} if i % 6 == 0 else None,
                  "overview": "A made-up book for the preview.", "genres": [["Fantasy", "Mystery", "History", "Science fiction"][i % 4]],
                  "language": ["eng", "eng", "fre", "ger"][i % 4],
                  "series": [{"id": 1, "title": "The Glass Harbour", "position": str(i // 4 + 1)}] if i % 4 == 0 else []})
# Series groups (DASH-824, EXAMPLE_SERIES_GROUPS=1): a made-up folder of 20 series that becomes a Group card, 4 series from a
# small folder and 3 loose ones, as Audiobookshelf lists them (ABS_SERIES, for the example server's /abs). The names follow
# the real pattern of a publisher's ranges. One series is new from Reelix: in an author's folder, with its publisher named.
GROUP_FOLDER = "Big Finish"
GROUP_RANGES = ["Doctor Who - Main Range", "Doctor Who - Short Trips", "Doctor Who - The Companion Chronicles", "Bernice Summerfield", "Torchwood",
                "Doctor Who - The Fourth Doctor Adventures", "Jago & Litefoot", "Doctor Who - The Eighth Doctor Adventures", "Gallifrey",
                "Doctor Who - The Lost Stories", "UNIT - The New Series", "The Diary of River Song", "Iris Wildthyme", "Dalek Empire",
                "Counter-Measures", "The War Master", "Vienna", "Graceless", "Sarah Jane Smith", "The Churchill Years"]
SMALL_FOLDER = ("Terry Pratchett", ["Discworld - Witches", "Discworld - Death", "Discworld - City Watch", "Discworld - Rincewind"])
LOOSE = [("Rivers of London", "Ben Aaronovitch"), ("The Murderbot Diaries", "Martha Wells"), ("Hercule Poirot", "Agatha Christie")]
NEW_FROM_REELIX = ("Doctor Who - Time Lord Victorious", "Alan Barnes", "Big Finish Productions")
ABS_SERIES = []
if os.environ.get("EXAMPLE_SERIES_GROUPS") == "1":
    plan = [(r, GROUP_FOLDER + "/" + r, "Big Finish Cast", "") for r in GROUP_RANGES]
    plan += [(n, SMALL_FOLDER[0] + "/" + n, SMALL_FOLDER[0], "") for n in SMALL_FOLDER[1]]
    plan += [(n, a + "/" + n, a, "") for n, a in LOOSE]
    plan += [(NEW_FROM_REELIX[0], NEW_FROM_REELIX[1] + "/" + NEW_FROM_REELIX[0], NEW_FROM_REELIX[1], NEW_FROM_REELIX[2])]
    for k, (name, rel, author, maker) in enumerate(plan):
        books = []
        for n in (1, 2):
            bid = 1000 + k * 2 + n
            title = f"{name}: Part {n}"
            BOOKS.append({"id": bid, "title": title, "sort_title": "", "year": 2000 + k, "release_date": f"{2000 + k}-05-01", "author_name": author,
                          "images": {"poster": _poster(bid)}, "added": _added(bid), "monitored_ebook": False, "monitored_audiobook": True,
                          "ebook_file": None, "audiobook_file": {"id": bid, "narrator": NARRATORS[k % 4], "cutoff_met": True},
                          "overview": "A made-up audiobook for the preview.", "genres": ["Science fiction"], "language": "eng", "series": []})
            books.append({"relPath": f"{rel}/{title}", "sequence": str(n), "media": {"metadata": {
                "title": title, "authorName": author, "seriesName": f"{name} #{n}", "publisher": maker}}})
        ABS_SERIES.append({"name": name, "books": books})
ARTISTS = [{"id": i, "name": t, "sort_name": "", "images": {"poster": _poster(i + 300)}, "added": _added(i + 7), "country": "GB",
            "genres": [["Folk", "Jazz", "Electronic"][i % 3]], "monitored": i % 7 != 0,
            "statistics": {"album_count": 1 + i % 4, "track_count": 10 + i, "track_file_count": 10 + i if i % 3 else 6}}
           for i, t in enumerate(_titles(20, 4), 1)]
SHOWS = [{"id": i, "title": t, "sort_title": "", "station_name": ["BBC Radio 4", "BBC Radio 4 Extra", "BBC 6 Music"][i % 3], "provider": "bbc",
          "has_artwork": False, "added_at": _added(i + 9), "synopsis": "A made-up radio show for the preview.", "follow": "all",
          "statistics": {"in_library_count": 4 + i % 9, "wanted_count": i % 3, "episode_count": 6 + i % 9, "series_count": 2}}
         for i, t in enumerate(["The Example Hour", "Sample Science Weekly"] + _titles(10, 5), 1)]
for _i, _t in enumerate(["The Made-Up Podcast", "Pretend History", "Imaginary Interviews"], len(SHOWS) + 1):  # podcasts (DASH-319)
    SHOWS.append({"id": _i, "title": _t, "sort_title": "", "station_name": None, "provider": "podcastindex", "feed_url": "https://example.invalid/feed",
                  "author": "Example Media", "has_artwork": False, "added_at": _added(_i), "synopsis": "A made-up podcast for the preview.",
                  "follow": "from_now_on", "statistics": {"in_library_count": 8, "wanted_count": 0, "episode_count": 30, "series_count": 1}})
for _s in SHOWS:
    _s.setdefault("keep_episodes", None)  # as Reelix with RFX-106
SHOWS[0]["abs_item_id"] = "li_example"  # its podcast in Audiobookshelf, with files that match no episode (DASH-212)


def _paged(items, q):
    size = int(q.get("page_size", "0") or 0)
    page = int(q.get("page", "1") or 1)
    chosen = items[(page - 1) * size: page * size] if size else items
    return {"items": chosen, "total": len(items), "page": page, "page_size": size}


# Folders on disk that the made-up Reelix does not know yet (DASH-186), for Library, Bring them in.
ON_DISK = [("Arrival (2016)", "Arrival", 2016, 329865), ("The Farewell (2019)", "The Farewell", 2019, 565310),
           ("home movies", "home movies", None, None)]


def _candidate(name, title, year, tmdb, lookup):
    return {"folder": {"name": name, "path": f"/data/media/movies/{name}"}, "parsed_title": title, "parsed_year": year,
            "file_count": 1, "size": 4 * 10**9,
            "suggestions": [{"tmdb_id": tmdb, "title": title, "year": year}] if lookup and tmdb else [],
            "lookup_error": None}


# Artist folders on disk that the made-up Reelix does not know yet (DASH-282), for Library, Music, Bring them in: one
# sure match, two artists of the same name to choose from, and one folder that matches nothing.
MUSIC_ON_DISK = {
    "Harbour Lights Quartet": [{"musicbrainz_id": "00000000-0000-4000-8000-0000000000a1", "name": "Harbour Lights Quartet",
                                "artist_type": "Group", "country": "GB", "disambiguation": "made-up jazz quartet"}],
    "The Lanterns": [{"musicbrainz_id": "00000000-0000-4000-8000-0000000000b1", "name": "The Lanterns", "artist_type": "Group",
                      "country": "GB", "disambiguation": "made-up folk band"},
                     {"musicbrainz_id": "00000000-0000-4000-8000-0000000000b2", "name": "The Lanterns", "artist_type": "Group",
                      "country": "US", "disambiguation": "made-up rock band"}],
    "field recordings": [],
}
MUSIC_ADDED = []
# Folders brought in with the person's own details (DASH-322). The made-up Reelix has Reelix RFX-90's route, so the
# choice shows; EXAMPLE_NO_OWN_DETAILS=1 shows the screens as with today's Reelix, which has not.
OWN_ADDED = []


def _artist_candidate(name, lookup):
    return {"folder": name, "path": f"/data/media/music/{name}", "guessed_artist": name,
            "suggestions": MUSIC_ON_DISK[name] if lookup else [], "lookup_error": None}


# Releases a delay profile is holding back (DASH-210), for Activity, Downloads, Held downloads: one waiting for the
# delay, one for the preferred kind of download, one an episode.
def _held(hours, **kw):
    import datetime as dt
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    return {"added": (now - dt.timedelta(hours=1)).isoformat(), "release_at": (now + dt.timedelta(hours=hours)).isoformat(), **kw}


HELD = [_held(2, id=31, title="Iron.Valley.1982.1080p.BluRay.x264-SAMPLE", media={"kind": "movie", "id": 3, "title": "Iron Valley", "year": 1982},
              episodes=[], quality={"quality": "Bluray-1080p"}, indexer="Example Torrents", protocol="torrent", reason="delay"),
        _held(5, id=32, title="43.Planets.S02E04.720p.WEB.H264-MADEUP", media={"kind": "series", "id": 8, "title": "43 Planets", "year": 2019},
              episodes=[{"id": 204, "season_number": 2, "episode_number": 4}], quality={"quality": "WEBDL-720p"},
              indexer="Harbour Usenet", protocol="usenet", reason="delay"),
        _held(26, id=33, title="The.Farewell.2019.2160p.WEB-DL-EXAMPLE", media={"kind": "movie", "id": 4, "title": "The Farewell", "year": 2019},
              episodes=[], quality={"quality": "WEBDL-2160p"}, indexer="Example Torrents", protocol="torrent", reason="preferred_protocol")]


# Bring in media (DASH-455): what the made-up lookup knows of the titles on the example disks (made-up names).
BRING_IN_TITLES = {f"{t.lower()} {y}" if y else t.lower(): v for t, y, v in (
    ("Harbour Lights", 2019, [("Harbour Lights", 2019)]), ("The Long Field", 2021, [("The Long Field", 2021)]),
    ("Paper Planets", 2017, [("Paper Planets", 2017)]), ("Glass Orchard", 2015, [("Glass Orchard", 2015)]),
    ("Northern Line", 2023, [("Northern Line", 2023)]), ("Quiet Coast", 2010, [("Quiet Coast", 2010)]),
    ("Tidewater", None, [("Tidewater", 2012), ("Tidewater", 2020)]),
    ("Copper Valley", 2018, [("Copper Valley", 2018)]), ("Saltmarsh", None, [("Saltmarsh", 2016)]),
    ("Little Lanterns", None, [("Little Lanterns", 2022)]))}


def answer(path, q):
    """The made-up Reelix's answer for one GET, or None when this module does not know the path."""
    if path.startswith("/posters/"):
        return None
    if path == "/pending":
        return HELD
    if path == "/openapi.json":  # Reelix's own API description: Starboard looks for RFX-90's route in it (DASH-322)
        import os
        own = not os.environ.get("EXAMPLE_NO_OWN_DETAILS")
        return {"openapi": "3.1.0", "paths": {"/api/v1/customitems": {"post": {}}} if own else {}}
    if path == "/rootfolders":
        return [{"id": 1, "path": "/data/media/movies", "media_kind": "movie", "accessible": True,
                 "unmapped_folders": [{"name": n, "path": f"/data/media/movies/{n}"} for n, *_ in ON_DISK
                                      if f"/data/media/movies/{n}" not in OWN_ADDED]}]
    if path == "/libraryimport/scan":
        return [_candidate(*f, lookup=False) for f in ON_DISK if f"/data/media/movies/{f[0]}" not in OWN_ADDED]
    if path == "/issues/count":  # Issues (DASH-208)
        return {"total": 2, "open": sum(1 for i in ISSUES if i["status"] == "open"), "resolved": sum(1 for i in ISSUES if i["status"] == "resolved")}
    if path == "/issues":
        rows = [i for i in ISSUES if q.get("status", "all") in ("all", i["status"])]
        return {"items": rows, "total": len(rows), "page": 1, "page_size": 50}
    if path.startswith("/issues/") and path.split("/")[2].isdigit():
        return next((i for i in ISSUES if i["id"] == int(path.split("/")[2])), None)
    parts = path.strip("/").split("/")
    if len(parts) == 3 and parts[0] == "movies" and parts[1].isdigit() and parts[2] == "files":  # item extras (DASH-209)
        film = next((f for f in FILMS if f["id"] == int(parts[1])), None)
        if not film or not film["has_file"] or int(parts[1]) in CHANGED.setdefault("deleted_files", set()):
            return []
        return [{"file": {"id": 5000 + film["id"], "relative_path": f"{film['title']}.{film['year']}.1080p.WEB-DL.mkv", "size": 4_200_000_000 + film["id"],
                          "quality_name": "WEBDL-1080p", "release_group": "MADEUP"}}]
    if path == "/episodefiles":
        sid = int(q.get("series_id") or 0)
        return [{"id": 7000 + sid * 10 + n, "relative_path": f"Season 1/Show.S01E0{n + 1}.720p.HDTV.mkv", "size": 900_000_000, "season_number": 1,
                 "quality_name": "HDTV-720p", "release_group": "MADEUP"} for n in range(3)]
    if path == "/rename/preview":
        mid = int(q.get("movie_id") or 0)
        film = next((f for f in FILMS if f["id"] == mid), None)
        if film and not CHANGED.get("renamed"):
            return [{"kind": "movie", "media_id": mid, "file_id": 5000 + mid, "existing_path": f"{film['title']}.{film['year']}.1080p.WEB-DL.mkv",
                     "new_path": f"{film['title']} ({film['year']}) WEBDL-1080p.mkv"}]
        return []
    if path == "/history":  # History (DASH-159)
        kinds = ["grabbed", "imported", "download_failed", "grabbed", "imported", "renamed"]
        rows = [{"id": n, "event_type": kinds[n % 6], "date": (TODAY - dt.timedelta(hours=5 * n)).isoformat() + "T12:00:00Z",
                 "media": {"kind": "movie", "id": FILMS[n]["id"], "title": FILMS[n]["title"], "year": FILMS[n]["year"]}, "episode": None,
                 "source_title": f"Made.Up.Release.{n}.1080p.WEB-DL", "quality": {"quality": "WEBDL-1080p"}, "indexer": "Example Torrents",
                 "data": {"message": "The download app stopped answering" if kinds[n % 6] == "download_failed" else "", "is_upgrade": n == 4}} for n in range(12)]
        if q.get("event_type"):
            rows = [r for r in rows if r["event_type"] == q["event_type"]]
        if q.get("movie_id"):
            rows = [r for r in rows if r["media"]["id"] == int(q["movie_id"])] or rows[:3]
        return {"items": rows, "total": len(rows), "page": 1, "page_size": 50}
    if path == "/blocklist":
        return {"items": [{"id": n, "media": {"kind": "movie", "id": FILMS[n]["id"], "title": FILMS[n]["title"], "year": FILMS[n]["year"]},
                           "source_title": f"Bad.Release.{n}.CAM", "quality": {"quality": "CAM"}, "indexer": "Example Torrents",
                           "message": "Fake file", "date": TODAY.isoformat() + "T09:00:00Z"} for n in range(2) if n not in CHANGED.get("unblocked", set())],
                "total": 2, "page": 1, "page_size": 50}
    if path == "/releases":  # Choose a download (DASH-159)
        return [{"guid": f"made-up-{n}", "indexer_id": 1 + n % 2, "indexer": ["Example Torrents", "Example Usenet"][n % 2],
                 "title": f"Made.Up.Release.{2020 + n}.1080p.WEB-DL", "protocol": ["torrent", "usenet"][n % 2], "size": (3 + n) * 10 ** 9,
                 "age_minutes": 60 * 24 * (n + 1), "seeders": None if n % 2 else 40 - 9 * n, "quality": {"quality": "WEBDL-1080p"},
                 "languages": [{"name": "English"}], "format_score": 10 - n, "accepted": n < 3, "rank": n,
                 "rejections": [] if n < 3 else [{"reason": "Not wanted in this profile: 720p", "kind": "permanent", "spec": "quality"}]}
                for n in range(5)]
    if path == "/albums/wanted":  # All wanted (DASH-759): a long list that one followed "Various Artists" fills
        page = max(1, int(q.get("page") or 1))
        items = [{"id": 3000 + n, "title": f"{WORDS_A[n % len(WORDS_A)]} {WORDS_B[(n * 3) % len(WORDS_B)]} Hits", "year": 1990 + n % 30,
                  "artist_name": "Robert Miles" if n % 25 == 0 else "Various Artists", "artist_id": 2 if n % 25 == 0 else 40,
                  "album_type": "Compilation"} for n in range((page - 1) * 50, min(page * 50, 4271))]
        return {"items": items, "total": 4271, "page": page, "page_size": 50}
    if path == "/books/wanted":
        n_all = 3 if q.get("format") == "audiobook" else 5
        items = [{"id": 4000 + n, "title": f"The {WORDS_A[n]} {WORDS_B[n]}", "year": 2019 + n, "author_name": AUTHORS[n % len(AUTHORS)],
                  "author_id": 1 + n % len(AUTHORS)} for n in range(n_all)] if q.get("kind") == "missing" else []
        return {"items": items, "total": len(items), "page": 1, "page_size": 50}
    if path in ("/wanted/missing", "/wanted/cutoff"):  # Wanted (DASH-207)
        films = [f for f in FILMS if (not f["has_file"]) == (path == "/wanted/missing") and f["id"] not in CHANGED.get("unfollowed", ())][:12]
        if q.get("kind") == "episode":
            items = [{"kind": "episode", "id": 500 + n, "series_id": 8, "title": "43 Planets", "season_number": 2, "episode_number": n + 1,
                      "episode_title": f"{WORDS_A[n]} {WORDS_B[n]}", "date": (TODAY - dt.timedelta(days=7 * n)).isoformat(),
                      "quality": "SDTV" if path.endswith("cutoff") else None, "cutoff": "HD-1080p"} for n in range(6)
                     if CHANGED["episodes"].get(500 + n, True)]
        else:
            items = [{"kind": "movie", "id": f["id"], "movie_id": f["id"], "title": f["title"], "year": f["year"],
                      "date": f"{f['year']}-05-01", "quality": "HD-720p" if path.endswith("cutoff") else None, "cutoff": "HD-1080p"} for f in films]
        return {"items": items, "total": len(items), "page": 1, "page_size": 50}
    if path == "/movies":
        return _paged(FILMS, q)
    if path == "/series":
        return _paged(SERIES, q)
    if path == "/books":
        return _paged(BOOKS, q)
    if path == "/artists":
        return _paged(ARTISTS, q)
    if path == "/radio/shows" and q.get("page_size") != "20":  # Coming up asks for 20; the Library for every page
        return _paged(SHOWS, q)
    parts = path.strip("/").split("/")
    if len(parts) == 2 and parts[1].isdigit():
        found = {"movies": FILMS, "series": SERIES, "books": BOOKS, "artists": ARTISTS}.get(parts[0])
        if found:
            return next((x for x in found if x["id"] == int(parts[1])), {})
    if len(parts) == 3 and parts[:2] == ["radio", "shows"] and parts[2].isdigit():
        return next((x for x in SHOWS if x["id"] == int(parts[2])), {})
    if len(parts) == 3 and parts[0] == "series" and parts[2] == "episodes":
        s = next((x for x in SERIES if x["id"] == int(parts[1])), None)
        if not s:
            return []
        have = s["statistics"]["episode_file_count"]
        return [{"id": n, "season_number": 1 + n // 8, "episode_number": 1 + n % 8, "title": f"{WORDS_A[n % 20]} {WORDS_B[n % 19]}",
                 "air_date": (TODAY - dt.timedelta(days=(s["statistics"]["episode_count"] - n) * 7)).isoformat(),
                 "has_file": n < have, "monitored": CHANGED["episodes"].get(n, True)} for n in range(s["statistics"]["episode_count"])]
    if path == "/albums":
        a = int(q.get("artist_id", "1"))
        return {"items": [{"id": a * 10 + n, "title": f"{WORDS_A[(a + n) % 20]} {WORDS_B[n]}", "release_date": f"{2010 + n * 3}-06-01",
                           "statistics": {"track_count": 10, "track_file_count": 10 if n else 6}} for n in range(1 + a % 4)], "total": 1 + a % 4}
    if path == "/bookseries/missing":  # DASH-788: books a series is missing (made up; followed ones drop off the list)
        gone = CHANGED.setdefault("followed_books", set())
        want = int(q["series_id"]) if q.get("series_id") else None
        made = [(1, "The Glass Harbour", [(1001, "The Lantern Keepers", "Ada North", "11", ["ebook", "audiobook"]),
                                         (1002, "The Salt Archive", "Ada North", "12", ["ebook", "audiobook"]),
                                         (1003, "The Last Tide", "Ada North", "13", ["ebook"], True)]),
                (2, "Northern Signals", [(1011, "Quiet Signal", "Ben Hale", "2", ["ebook", "audiobook"]),
                                         (1012, "Distant Signal", "Ben Hale", "3", ["audiobook"])])]
        out = [{"id": sid, "title": t, "books": [{"book_id": b, "title": n, "author_name": au, "position": pos, "release_date": "2027-05-01" if nr else "2024-05-01", "not_released": bool(nr), "formats": f}
                                                for b, n, au, pos, f, *nr in rows if b not in gone]} for sid, t, rows in made if want in (None, sid)]
        out = [x for x in out if x["books"]]
        return {"series": out, "book_count": len({b["book_id"] for x in out for b in x["books"]}), "series_count": len(out),
                "left_out": {"author_not_monitored": 0, "box_sets": 1, "no_position": 2, "not_released": 1, "duplicates": 1}}
    if path == "/bookseries":
        return [{"id": 1, "title": "The Glass Harbour", "books": [[str(n + 1), (n + 1) * 4] for n in range(10)]}]
    if path == "/collections":
        return [{"id": 1, "title": "The Harbour Films", "movies": [{"title": FILMS[k - 1]["title"], "year": FILMS[k - 1]["year"], "movie_id": k, "tmdb_id": 7000 + k,
                                                                     "has_file": FILMS[k - 1]["has_file"]} for k in (3, 9, 27)]
                 + [{"title": "Harbour Lights Returns", "year": 2027, "movie_id": None, "tmdb_id": 7999, "has_file": False},
                    {"title": "Harbour at Midnight", "year": 2024, "movie_id": None, "tmdb_id": 7998, "has_file": False}],
                 "quality_profile_id": 1, "root_folder_id": 1}]
    # Discover by area (12 November 2026): made-up feeds, so the pages can be shown
    if path == "/discover/genres/movie":  # TMDB's film genres, as Reelix passes them on (DASH-395 makes each a row)
        return [{"id": n, "name": g} for n, g in ((28, "Action"), (12, "Adventure"), (16, "Animation"), (35, "Comedy"), (80, "Crime"),
                                                   (99, "Documentary"), (18, "Drama"), (10751, "Family"), (14, "Fantasy"), (36, "History"),
                                                   (27, "Horror"), (10402, "Music"), (9648, "Mystery"), (10749, "Romance"),
                                                   (878, "Science Fiction"), (10770, "TV Movie"), (53, "Thriller"), (10752, "War"), (37, "Western"))]
    if path == "/discover/genres/tv":  # TMDB's series genres
        return [{"id": n, "name": g} for n, g in ((10759, "Action & Adventure"), (16, "Animation"), (35, "Comedy"), (80, "Crime"),
                                                   (99, "Documentary"), (18, "Drama"), (10751, "Family"), (10762, "Kids"), (9648, "Mystery"),
                                                   (10763, "News"), (10764, "Reality"), (10765, "Sci-Fi & Fantasy"), (10766, "Soap"),
                                                   (10767, "Talk"), (10768, "War & Politics"), (37, "Western"))]
    if path == "/discover/genres/radio":  # as Reelix with RFX-93 and 94: shared genres, BBC stations, each source's categories
        genres = [("comedy", "Comedy"), ("drama", "Drama"), ("scifi", "Science fiction and fantasy"), ("crime", "Crime"),
                  ("documentaries", "Documentaries"), ("history", "History"), ("music", "Music")]
        stations = [("bbc_radio_four", "BBC Radio 4", "national"), ("bbc_radio_four_extra", "BBC Radio 4 Extra", "national"),
                    ("bbc_radio_scotland", "BBC Radio Scotland", "nations"), ("bbc_radio_wales", "BBC Radio Wales", "nations"),
                    ("bbc_radio_kent", "BBC Radio Kent", "local"), ("bbc_radio_york", "BBC Radio York", "local")]
        return {"rows": [{"id": "bbc-popular", "name": "Popular on BBC Sounds", "provider": "bbc", "provider_name": "BBC"},
                         {"id": "apple-top", "name": "Top podcasts", "provider": "apple", "provider_name": "Apple Podcasts"}],
                "categories": [{"id": f"all-genre-{i}", "name": n, "provider": "all", "provider_name": "Every source", "group": "Genres"} for i, n in genres]
                + [{"id": f"bbc-network-{i}", "name": n, "provider": "bbc", "provider_name": "BBC", "group": f"BBC stations: {g}"} for i, n, g in stations]
                + [{"id": f"bbc-category-{c.lower()}", "name": c, "provider": "bbc", "provider_name": "BBC", "group": g}
                   for c, g in (("Sitcoms", "Comedy"), ("Satire", "Comedy"), ("Thrillers", "Drama"), ("Readings", "Drama"))]
                + [{"id": f"apple-genre-{n}", "name": c, "provider": "apple", "provider_name": "Apple Podcasts"} for n, c in ((1303, "Comedy"), (1487, "History"))]}
    if path.startswith("/discover/content/"):
        kind, row = path.split("/")[3], path.split("/")[4]
        names = _titles(12, f"{kind}-{row}")
        if kind == "radio":
            return {"results": [{"kind": "radio", "foreign_id": f"bbc:ex{n}", "title": t, "subtitle": "Example Radio 4",
                                 "availability": "monitored" if n == 1 else "unknown"} for n, t in enumerate(names)]}
        if kind == "album":
            return {"results": [{"kind": "music", "foreign_id": f"rg{n}", "title": t, "subtitle": AUTHORS[n % len(AUTHORS)],
                                 "subtitle_id": f"00000000-0000-4000-8000-{n:012d}", "year": 2026} for n, t in enumerate(names)]}
        return {"results": [{"kind": "book", "foreign_id": f"OL{700 + n}W", "title": t, "subtitle": AUTHORS[n % len(AUTHORS)], "year": 1990 + n,
                             "availability": "available" if n == 2 else "unknown"} for n, t in enumerate(names)]}
    if path.startswith("/discover/"):
        names = _titles(12, path)
        # Years across decades, some not out yet and three languages, so the rows' filters have something to tell apart (DASH-301).
        return {"results": [{"kind": "movie", "tmdb_id": 8000 + n, "title": t, "year": 2027 if n % 6 == 1 else 2026 - (n % 5) * 7, "overview": "A made-up result for the preview.",
                             "release_date": (TODAY + dt.timedelta(days=40)).isoformat() if n % 6 == 1 else f"{2026 - (n % 5) * 7}-03-01",
                             "original_language": ["en", "fr", "en", "ja"][n % 4],
                             "poster": None, "availability": "available" if n == 3 else "monitored" if n == 5 else "unknown"}
                            for n, t in enumerate(names)]}
    if path in ("/movies/lookup", "/series/lookup"):
        term = q.get("term", "")
        # Bring in media (DASH-455): the made-up titles on the example disks match exactly; Tidewater has two.
        if term.lower() == "robert miles" and path == "/movies/lookup":  # media types (DASH-756): a film named after an artist
            return [{"tmdb_id": 9100, "title": "Robert Miles - Dreamland", "year": 1996, "overview": "A made-up concert film for the preview.",
                     "poster": None, "in_library": False},
                    {"tmdb_id": 9101, "title": "Miles Apart", "year": 2008, "overview": "", "poster": None, "in_library": False}]
        known = BRING_IN_TITLES.get(term.lower())
        if known is not None:
            return [{"tmdb_id": 7000 + n, "title": t, "year": y, "overview": "A made-up result for the preview.", "poster": None,
                     "in_library": False} for n, (t, y) in enumerate(known)]
        return [{"tmdb_id": 9000 + n, "title": f"{term.title()} {['Rising', 'at Dawn', 'Returns'][n]}", "year": [2019, 2008, 2027][n],
                 "overview": "A made-up result for the preview.", "poster": None, "in_library": False} for n in range(3)]
    if path == "/books/lookup":
        return [{"openlibrary_work_id": f"OL{900 + n}W", "title": f"The {q.get('term', '').title()} Book {n + 1}", "author_name": AUTHORS[n],
                 "year": 2001 + n, "cover": None} for n in range(2)]
    if path == "/artists/lookup":
        if q.get("term", "").lower() == "robert miles":  # the artist matches the words exactly, so Music comes first (DASH-756)
            return [{"musicbrainz_id": "00000000-0000-4000-8000-000000000101", "name": "Robert Miles", "artist_type": "Person", "country": "IT"},
                    {"musicbrainz_id": "00000000-0000-4000-8000-000000000102", "name": "Robert Miles Band", "artist_type": "Group", "country": "US"}]
        return [{"musicbrainz_id": "00000000-0000-4000-8000-000000000001", "name": f"{q.get('term', '').title()} Quartet",
                 "artist_type": "Group", "country": "GB"}]
    if path == "/radio/search":  # as Reelix with RFX-101: each show's broadcaster, and only theirs with from_stations
        word = q.get("q", "").title()
        hits = [{"provider": "bbc", "external_id": "b000test", "title": f"{word} Hour", "station_name": "BBC Radio 4", "broadcaster": "BBC",
                 "synopsis": "A made-up radio show for the preview."},
                {"provider": "apple", "external_id": "1000001", "title": f"The {word} Podcast", "author": "Example Studios",
                 "feed_url": "https://feeds.example.com/one.xml", "synopsis": "A made-up podcast with no broadcaster."},
                {"provider": "apple", "external_id": "1000002", "title": f"{word} at Breakfast", "author": "Times Radio", "broadcaster": "Times Radio",
                 "feed_url": "https://feeds.example.com/two.xml", "synopsis": "A made-up radio station's podcast."}]
        return [h for h in hits if h.get("broadcaster")] if q.get("from_stations") == "true" else hits
    if path.startswith("/qualityprofiles"):
        if q.get("kind") == "audiobook":  # DASH-1005: audiobooks have their own profiles
            return [{"id": 21, "name": "Audiobook: M4B"}, {"id": 22, "name": "Audiobook: Any"}]
        if q.get("kind") == "ebook":
            return [{"id": 11, "name": "Ebook: Any"}, {"id": 12, "name": "Ebook: EPUB"}]
        return [{"id": 1, "name": "HD-1080p"}, {"id": 2, "name": "Ultra-HD"}]
    if path in ("/rootfolders",):
        return [{"id": 1, "path": "/data/media/movies", "media_kind": "movie", "free_space": 4 * 10 ** 12},
                {"id": 2, "path": "/data/media/series", "media_kind": "series", "free_space": 4 * 10 ** 12}]
    if path == "/musicrootfolders":
        return [{"id": 5, "path": "/data/media/music", "kind": "music", "accessible": True, "free_space": 4 * 10 ** 12,
                 "unmapped_folders": [{"name": n, "path": f"/data/media/music/{n}"} for n in MUSIC_ON_DISK
                                      if n not in MUSIC_ADDED and f"/data/media/music/{n}" not in OWN_ADDED]}]
    if path == "/musicimport/scan":
        return [_artist_candidate(n, False) for n in MUSIC_ON_DISK if n not in MUSIC_ADDED and f"/data/media/music/{n}" not in OWN_ADDED]
    if path == "/metadataprofiles":
        return [{"id": 1, "name": "Standard"}]
    if path in ("/bookrootfolders",):
        return [{"id": 3, "path": "/data/media/books", "kind": "ebook", "free_space": 4 * 10 ** 12},
                {"id": 4, "path": "/data/media/audiobooks", "kind": "audiobook", "free_space": 4 * 10 ** 12}]
    return None


CHANGED = {"episodes": {}}  # made-up changes from Library actions: episode id -> monitored
ISSUES = [{"id": 1, "kind": "series", "title": "43 Planets", "year": 2019, "issue_type": "audio", "status": "open", "season": 2, "episode": 3,
           "message": "No sound after ten minutes.", "reported_by": {"display_name": "Sam"}, "comment_count": 1,
           "comments": [{"user": {"display_name": "Alex"}, "message": "Same here on the TV.", "created_at": "2026-11-09T10:00:00Z"}],
           "created_at": "2026-11-08T20:00:00Z"},
          {"id": 2, "kind": "movie", "title": "Iron Valley", "year": 1982, "issue_type": "subtitles", "status": "open",
           "message": "The subtitles are a few seconds late.", "reported_by": {"display_name": "Jo"}, "comment_count": 0, "comments": [],
           "created_at": "2026-11-09T08:00:00Z"}]


def _jf_id(n):
    return f"{n:032x}"


def jellyfin_items(q):
    """A made-up Jellyfin's films and series, for Watched and Play in Jellyfin (DASH-276, DASH-480): every film with its
    file except every seventh (Lantern Marsh is not in Jellyfin yet), and every series with episodes."""
    films = [{"Id": _jf_id(f["tmdb_id"]), "Name": f["title"], "Type": "Movie", "ProviderIds": {"Tmdb": str(f["tmdb_id"])},
              "UserData": {"Played": f["id"] % 3 == 0}} for f in FILMS if f["has_file"] and f["id"] % 7]
    series = [{"Id": _jf_id(s["tmdb_id"]), "Name": s["title"], "Type": "Series", "ProviderIds": {"Tmdb": str(s["tmdb_id"])}}
              for s in SERIES if s["statistics"]["episode_file_count"]]
    want = q.get("AnyProviderIdEquals", "")
    if want.startswith("Tmdb."):
        found = [x for x in films + series if x["ProviderIds"]["Tmdb"] == want[5:] and x["Type"] == q.get("IncludeItemTypes", x["Type"])]
        return {"Items": found, "TotalRecordCount": len(found)}
    start, limit = int(q.get("StartIndex", 0)), int(q.get("Limit", 1000))
    return {"Items": films[start:start + limit], "TotalRecordCount": len(films)}


def jellyfin_episodes(series_jf_id):
    """The episodes Jellyfin has of a made-up series: those with their files, except the newest file of A Distant
    Field (series 4), which Jellyfin has not added yet."""
    s = next((x for x in SERIES if _jf_id(x["tmdb_id"]) == series_jf_id), None)
    if not s:
        return {"Items": []}
    have = s["statistics"]["episode_file_count"] - (1 if s["id"] == 4 else 0)
    return {"Items": [{"Id": _jf_id(s["tmdb_id"] * 1000 + n), "ParentIndexNumber": 1 + n // 8, "IndexNumber": 1 + n % 8,
                       "UserData": {"Played": n < 2}} for n in range(have)]}


def change(method, path, body, q):
    """A made-up PUT or DELETE from Library actions (DASH-276, DASH-206): follow, stop following, delete."""
    parts = path.strip("/").split("/")
    if len(parts) == 2 and parts[1].isdigit() and parts[0] in ("movies", "series"):
        items = FILMS if parts[0] == "movies" else SERIES
        found = next((x for x in items if x["id"] == int(parts[1])), None)
        if not found:
            return None
        if method == "DELETE":
            items.remove(found)
            return {}
        found["monitored"] = bool((body or {}).get("monitored", found.get("monitored")))
        return found
    if len(parts) == 2 and parts[0] in ("moviefiles", "episodefiles") and parts[1].isdigit() and method == "DELETE":  # DASH-209
        CHANGED.setdefault("deleted_files", set()).add(int(parts[1]) - 5000)
        return {}
    if path in ("/movies/bulk", "/series/bulk"):  # several at once (DASH-206)
        items = FILMS if path == "/movies/bulk" else SERIES
        ids = set(body.get("ids") or [])
        if method == "DELETE":
            items[:] = [x for x in items if x["id"] not in ids]
        else:
            for x in items:
                if x["id"] in ids:
                    x["monitored"] = bool((body.get("edit") or {}).get("monitored"))
                    if path == "/movies/bulk" and not x["monitored"]:  # Wanted, Stop following (DASH-524): it leaves the lists
                        CHANGED.setdefault("unfollowed", set()).add(x["id"])
        return {}
    if path == "/books/monitor":  # DASH-788
        CHANGED.setdefault("followed_books", set()).update(body.get("book_ids") or [])
        return []
    if path == "/episodes/monitor":
        for e in body.get("episode_ids") or []:
            CHANGED["episodes"][e] = bool(body.get("monitored"))
        return []
    if path == "/seasons/monitor":
        return {}
    if len(parts) == 3 and parts[:2] == ["radio", "shows"] and parts[2].isdigit() and method == "PUT":  # DASH-158
        show = next((x for x in SHOWS if x["id"] == int(parts[2])), None)
        if show:
            show["follow"] = body.get("follow", show.get("follow"))
            if "keep_episodes" in body:
                show["keep_episodes"] = body["keep_episodes"]
        return show
    if len(parts) == 2 and parts[0] == "pending" and parts[1].isdigit() and method == "DELETE":  # Remove a held download (DASH-210)
        found = next((h for h in HELD if h["id"] == int(parts[1])), None)
        if found:
            HELD.remove(found)
        return {} if found else None
    if len(parts) == 2 and parts[0] == "blocklist" and parts[1].isdigit() and method == "DELETE":
        CHANGED.setdefault("unblocked", set()).add(int(parts[1]))
        return {}
    return None


def add(path, body):
    """A made-up add: answers as Reelix does, with the title."""
    if path in ("/search", "/music/search", "/books/search"):
        return {"queued": True}
    parts = path.strip("/").split("/")
    if len(parts) == 3 and parts[0] == "issues" and parts[1].isdigit():
        issue = next((i for i in ISSUES if i["id"] == int(parts[1])), None)
        if issue and parts[2] == "comments":
            issue["comments"].append({"user": {"display_name": "You"}, "message": body.get("message", ""), "created_at": "2026-11-09T12:00:00Z"})
            issue["comment_count"] += 1
        elif issue and parts[2] in ("resolve", "reopen"):
            issue["status"] = "resolved" if parts[2] == "resolve" else "open"
        return issue
    if len(parts) == 3 and parts[0] in ("movies", "series") and parts[2] in ("refresh", "rescan"):  # DASH-209
        return {"queued": True}
    if path == "/rename":
        CHANGED["renamed"] = True
        return {"renamed": len(body.get("file_ids") or [])}
    if path == "/releases/grab":
        return {"queue_id": 1, "download_client": "qBittorrent", "download_id": "made-up"}
    if path == "/libraryimport/match":
        return [_candidate(*f, lookup=True) for f in ON_DISK if f"/data/media/movies/{f[0]}" in body.get("paths", [])]
    if path == "/libraryimport":
        return {"added": list(range(len(body.get("items") or []))), "errors": []}
    if len(parts) == 3 and parts[0] == "pending" and parts[1].isdigit() and parts[2] == "grab":  # Get it now (DASH-210)
        found = next((h for h in HELD if h["id"] == int(parts[1])), None)
        if not found:
            return None
        HELD.remove(found)
        return {"queue_id": 60 + found["id"], "download_client": "NZBGet" if found["protocol"] == "usenet" else "qBittorrent", "download_id": f"ex-held-{found['id']}"}
    if path == "/customitems":  # a folder with the person's own details (DASH-322, Reelix RFX-90)
        OWN_ADDED.append(body.get("path") or body.get("abs_item_id") or "")
        return {"id": 900 + len(OWN_ADDED), "kind": body.get("kind"), "title": body.get("title"), "path": body.get("path")}
    if path == "/musicimport/match":
        return [_artist_candidate(n, True) for n in MUSIC_ON_DISK if f"/data/media/music/{n}" in body.get("paths", [])]
    if path == "/musicimport":
        names = [str(i.get("path", "")).rsplit("/", 1)[-1] for i in body.get("items") or []]
        MUSIC_ADDED.extend(n for n in names if n in MUSIC_ON_DISK)
        return {"added": list(range(len(names))), "errors": []}
    title = {"/movies": "Added film", "/series": "Added series", "/books": "Added book", "/artists": "Added artist",
             "/radio/shows": "Added show"}.get(path)
    return {"id": 999, "title": title, "name": title} if title else None
