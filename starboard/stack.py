"""Install apps: the first-install guide that sets up a media server stack, in groups you tick.

Only when asked, and nothing runs in the background. Starboard writes a Compose file and a .env file into
data/stack, shows both, and starts them only when you press Start (with Docker access and your password).
Without Docker access it gives you the one command to run yourself. Images come from this list only; the
folders you choose are checked, and ports already in use move to the next free one.

Each app: name, groups, image, ports ("host:inside", host ports move when taken), volumes, environment, and
optional extras: "later" (needs its own settings file first, so it is left out of `up -d` until you add it),
"vpn" (runs through Gluetun when the VPN group is on), "db" (a database that comes with it), "notes".
"""

import base64
import json
import os
import platform
import re
import secrets
import socket
import threading
import time

from . import app_logs, containers

# The groups and apps ticked by default are the recommended install, Basics (DASH-83, owner 4 and 7 November 2026), so
# "Let me choose" starts from the same apps as Basics in both set-ups; a test keeps them the same.
GROUPS = [
    # key, name, what it is for, kind ("media", "core" or "extras"), on by default
    ("movies", "Films", "Find, download and sort films", "media", True),  # "films", never "movies", on screen (RFX-36)
    ("tv", "TV", "Find, download and sort series", "media", True),
    ("music", "Music", "Albums and artists", "media", True),
    ("ebooks", "Ebooks", "Books to read", "media", True),
    ("audiobooks", "Audiobooks", "Books to listen to, with progress on every device", "media", True),
    ("radio", "Radio", "Radio shows and podcasts, followed in Reelix and played in Audiobookshelf", "media", True),
    ("comics", "Comics", "Comics and graphic novels", "media", False),
    ("watching", "Watching", "Play everything, with friends invited", "core", True),
    ("downloads", "Downloads", "The apps Reelix sends downloads to", "core", True),
    ("vpn", "VPN", "Send downloads through a VPN", "core", True),
    ("subtitles", "Subtitles", "Subtitles for films and series", "core", True),
    ("tidy", "Tidy-up", "Clear stuck downloads and old media, sync quality settings", "extras", False),
    ("livetv", "Live TV", "Free TV channels and guides", "extras", False),
    ("logs", "Logs", "Read every container's log in the browser", "extras", False),
    ("transcoding", "Transcoding", "Convert the library to save space", "extras", False),
    ("network", "Network", "Keep a home address pointing at this server", "extras", False),  # No-IP (DASH-170)
]

LSIO = {"PUID": "${PUID}", "PGID": "${PGID}", "TZ": "${TZ}"}
CFG = "${CONFIG_DIR}"
DATA = "${DATA_DIR}"

# Live TV fix (DASH-169, 8 November 2026): Jellyfin's FFmpeg refuses HLS segments whose address has no file ending,
# so 107 Samsung TV Plus and Amagi channels would not play. Jellyfin runs FFmpeg through a small wrapper
# (starboard/ffmpeg-wrap.sh) that adds -extension_picky 0 for Live TV inputs only. Starting the apps puts it in
# Jellyfin's settings folder as ffmpeg-wrap/ffmpeg, with ffprobe as a link to it (stack._start and install.sh).
FFMPEG_WRAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ffmpeg-wrap.sh")
FFMPEG_PATH = "/config/ffmpeg-wrap/ffmpeg"
JELLYFIN_CONFIG = f"{CFG}/jellyfin:/config"
# Jellyfin's metadata outside its settings folder (DASH-431, owner, 14 November 2026: "Move the metadata and make sure
# its set properly for new installs"). Jellyfin watches its own settings folder, so a large metadata store there used up
# the computer's folder-watch limit before Films and TV. New installs mount CONFIG_DIR/jellyfin-metadata at /metadata
# and the set-up sets MetadataPath to it (app_setup.jellyfin_first_run); an install made before keeps its Compose file
# as it was until Starboard moves its metadata (jellyfin_metadata.py), which adds the volume.
JELLYFIN_METADATA = f"{CFG}/jellyfin-metadata:/metadata"

# Storyarr was retired on 11 November 2026 (its work goes on in Reelix): it is no longer offered or installed
# (RETIRED, below), but an install that has it keeps it, pinned to a version, so System, Apps, Updates still offers
# each newer one (with a database backup first) until it is taken away. STARBOARD_STORYARR_IMAGE chooses another
# image for such an install.
STORYARR_IMAGE = "ghcr.io/themightytrex/storyarr:v0.7.0"

# Jellystat version 2 and its database, each pinned by digest (checked 19 December 2026: Jellystat 2.0.3.0, PostgreSQL 18).
JELLYSTAT_V2_IMAGE = "ghcr.io/jellystat/jellystat-api-core@sha256:20fb0c6d4a2cfcb8032846f3979f9f470b067eac3efeb89aa4f7eefd7a79ae57"
JELLYSTAT_V2_DB_IMAGE = "postgres@sha256:5bf055c7e002b432aea71501b03b09c53097f68e4456a87529efb48637fae579"

# Reelix Lite (the fork's lite image of Reelix) is the one media manager for new installs (owner, 6 November 2026):
# films, series, books, audiobooks, music and radio, with its own sites to search and requests. STARBOARD_REELIX_IMAGE
# chooses another image (such as upstream's ghcr.io/mvanhare/reelix:latest).
REELIX_IMAGE = "ghcr.io/themightytrex/reelix:lite"
# The full version of Reelix adds YouTube and Spotify downloads (yt-dlp, Deno and Debian's full FFmpeg, about 600 MB
# more on disk). Lite is the default (owner, 6 November 2026); the full version is a choice, and Settings, Reelix
# switches between the two either way. The fork's full image comes first: it is built from the fork's main branch, so
# it has the same fixes as Lite (7 November 2026). Upstream's own image is the fallback. STARBOARD_REELIX_FULL_IMAGE
# chooses another.
REELIX_FULL_IMAGES = ["ghcr.io/themightytrex/reelix:full", "ghcr.io/demonzoned/reelix:latest"]
REELIX_EDITIONS = {
    "lite": {"name": "Reelix", "extra_mb": 0,
             "about": "Films, series, books, audiobooks, music and radio. The smaller download, for most servers."},
    "full": {"name": "Reelix with YouTube and Spotify downloads", "extra_mb": 600,
             "about": "Everything in Reelix, and downloads straight from YouTube and Spotify. About 600 MB more disk."},
}
_pullable = {}
# The apps Reelix replaces. They are no longer offered for new installs, but a stack written with them before still
# builds, so nothing someone already runs breaks.
# Apps that are no longer offered at all, kept only so an install that has them still builds (stack.offered).
RETIRED = {"storyarr", "jellystat"}  # "jellystat" is version 1, archived upstream: kept for installs that have it (JELLYSTAT_V2)
REPLACED_BY_REELIX = {"radarr", "sonarr", "lidarr", "bookshelf", "prowlarr", "seerr", "profilarr", "decluttarr", "unpackerr",
                      "janitorr"}
APPS = {
    "reelix": {"name": "Reelix", "groups": ["movies", "tv", "music", "ebooks", "audiobooks", "radio"],
               "image": os.environ.get("STARBOARD_REELIX_IMAGE") or REELIX_IMAGE, "ports": ["7700:7700"],
               "volumes": [f"{CFG}/reelix:/config", f"{DATA}:/data"], "env": {**LSIO, "UMASK": "002"}, "memory": 100,
               "notes": "One app for films, series, books, audiobooks, music and radio, with requests and its own sites to search."},
    "radarr": {"name": "Radarr", "groups": ["movies"], "image": "lscr.io/linuxserver/radarr:latest",
               "ports": ["7878:7878"], "volumes": [f"{CFG}/radarr:/config", f"{DATA}:/data"], "env": LSIO, "memory": 200},
    "sonarr": {"name": "Sonarr", "groups": ["tv"], "image": "lscr.io/linuxserver/sonarr:latest",
               "ports": ["8989:8989"], "volumes": [f"{CFG}/sonarr:/config", f"{DATA}:/data"], "env": LSIO, "memory": 200},
    "lidarr": {"name": "Lidarr", "groups": ["music"], "image": "lscr.io/linuxserver/lidarr:latest",
               "ports": ["8686:8686"], "volumes": [f"{CFG}/lidarr:/config", f"{DATA}:/data"], "env": LSIO, "memory": 200},
    "bookshelf": {"name": "Bookshelf", "groups": ["ebooks"], "image": "ghcr.io/pennydreadful/bookshelf:softcover",
                  "ports": ["8787:8787"], "volumes": [f"{CFG}/bookshelf:/config", f"{DATA}:/data"], "env": LSIO, "memory": 200,
                  "notes": "A maintained version of Readarr."},
    "storyarr": {"name": "Storyarr", "groups": ["ebooks", "audiobooks"], "image": os.environ.get("STARBOARD_STORYARR_IMAGE") or STORYARR_IMAGE,
                 "ports": ["8000:8000"], "volumes": [f"{CFG}/storyarr:/config", f"{DATA}:/data"], "memory": 250,
                 "env": {**LSIO, "DB_HOST": "storyarr-db", "DB_PORT": "5432", "DB_NAME": "storyarr", "DB_USER": "storyarr",
                         "DB_PASSWORD": "${STORYARR_DB_PASSWORD}"},
                 "db": {"service": "storyarr-db", "image": "postgres:18", "volume": f"{CFG}/storyarr-db:/var/lib/postgresql",
                        "env": {"POSTGRES_DB": "storyarr", "POSTGRES_USER": "storyarr", "POSTGRES_PASSWORD": "${STORYARR_DB_PASSWORD}"},
                        "secret": "STORYARR_DB_PASSWORD"},
                 "default": False, "notes": "Ebooks and audiobooks in one place, with series and reading lists."},
    # Kavita (owner, 12 November 2026: "Add Kavita"): the ebook reader, for books, comics and PDFs in the browser and in
    # reading apps (OPDS), with progress kept. It reads the media folder only; Reelix keeps adding the books.
    "kavita": {"name": "Kavita", "groups": ["ebooks"], "image": "lscr.io/linuxserver/kavita:latest", "ports": ["5000:5000"],
               "volumes": [f"{CFG}/kavita:/config", f"{DATA}/media:/media:ro"], "env": LSIO, "memory": 200,
               "default": False, "notes": "Read your ebooks, comics and PDFs in the browser or a reading app, with your place kept."},
    "audiobookshelf": {"name": "Audiobookshelf", "groups": ["audiobooks", "radio"], "image": "ghcr.io/advplyr/audiobookshelf:latest",
                       "ports": ["13378:80"], "env": {"TZ": "${TZ}"}, "memory": 150,
                       "volumes": [f"{CFG}/audiobookshelf/config:/config", f"{CFG}/audiobookshelf/metadata:/metadata", f"{DATA}/media:/media"]},
    "kapowarr": {"name": "Kapowarr", "groups": ["comics"], "image": "mrcas/kapowarr:latest", "ports": ["5656:5656"], "memory": 100,
                 "volumes": [f"{CFG}/kapowarr:/app/db", f"{DATA}/downloads/comics:/app/temp_downloads", f"{DATA}/media/comics:/comics-1",
                              # DASH-863: the same folder where qBittorrent sees it, so Kapowarr finds what qBittorrent downloads
                              f"{DATA}/downloads/comics:/data/downloads/comics"]},
    "jellyfin": {"name": "Jellyfin", "groups": ["watching"], "image": "lscr.io/linuxserver/jellyfin:latest",
                 "ports": ["8096:8096"], "volumes": [f"{CFG}/jellyfin:/config", f"{CFG}/jellyfin-metadata:/metadata", f"{DATA}/media:/data/media"],
                 "env": LSIO, "memory": 600},
    # Plex and Emby (DASH-566, owner, 26 November 2026): installable beside Jellyfin so all three can be run and tried. Each has
    # its own port and folders (Emby's own port is 8097 because Jellyfin has 8096), the media folder is mounted read only, and a
    # cap on memory and on processors (`limits`, written by build as mem_limit and cpus) so a test server cannot starve the rest.
    # Only one is the active media server (Settings, Apps, the media server tab); the others are "installed, not in use".
    "plex": {"name": "Plex", "groups": ["watching"], "image": "lscr.io/linuxserver/plex:latest", "ports": ["32400:32400"],
             "volumes": [f"{CFG}/plex:/config", f"{DATA}/media:/data/media:ro"],
             "env": {**LSIO, "VERSION": "docker", "PLEX_CLAIM": "${PLEX_CLAIM:-}"}, "memory": 500,
             "limits": {"memory": "2g", "cpus": 4}, "default": False,
             "notes": "A media server to try beside Jellyfin. It asks for a Plex account the first time you open it."},
    "emby": {"name": "Emby", "groups": ["watching"], "image": "lscr.io/linuxserver/emby:latest", "ports": ["8097:8096"],
             "volumes": [f"{CFG}/emby:/config", f"{DATA}/media:/data/media:ro"], "env": LSIO, "memory": 400,
             "limits": {"memory": "2g", "cpus": 4}, "default": False,
             "notes": "A media server to try beside Jellyfin. Its own port is 8097, because Jellyfin uses 8096."},
    "seerr": {"name": "Seerr", "groups": ["watching"], "image": "ghcr.io/seerr-team/seerr:latest", "ports": ["5055:5055"],
              "volumes": [f"{CFG}/seerr:/app/config"], "env": {"TZ": "${TZ}"}, "memory": 200,
              "notes": "People ask for films and series; it sends them to Radarr and Sonarr."},
    "jellystat": {"name": "Jellystat (version 1)", "groups": ["watching"], "image": "cyfershepard/jellystat:latest", "ports": ["3000:3000"],
                  "env": {"POSTGRES_USER": "jellystat", "POSTGRES_PASSWORD": "${JELLYSTAT_DB_PASSWORD}", "POSTGRES_IP": "jellystat-db",
                          "POSTGRES_PORT": "5432", "JWT_SECRET": "${JELLYSTAT_JWT_SECRET}", "TZ": "${TZ}"},
                  "volumes": [f"{CFG}/jellystat/backup:/app/backend/backup-data"], "memory": 200, "default": False,
                  "db": {"service": "jellystat-db", "image": "postgres:15.2", "volume": f"{CFG}/jellystat-db:/var/lib/postgresql/data",
                         "env": {"POSTGRES_DB": "jfstat", "POSTGRES_USER": "jellystat", "POSTGRES_PASSWORD": "${JELLYSTAT_DB_PASSWORD}"},
                         "secret": "JELLYSTAT_DB_PASSWORD", "secret2": "JELLYSTAT_JWT_SECRET"}},
    # Jellystat version 2 (DASH-870, owner, 19 December 2026): version 1 (cyfershepard/jellystat) is archived. The maintained
    # project, Jellystat/Jellystat, is a rewrite with its own image, settings and a new PostgreSQL 18 database. Its host
    # port is 3000 as before (the next free one while version 1 still runs beside it, during the move: jellystat_move.py).
    "jellystat2": {"name": "Jellystat", "groups": ["watching"], "image": JELLYSTAT_V2_IMAGE, "ports": ["3000:8080"],
                   "env": {"DB_HOST": "jellystat2-db", "DB_PORT": "5432", "DB_NAME": "jellystat", "DB_USERNAME": "jellystat",
                           "DB_PASSWORD": "${JELLYSTAT2_DB_PASSWORD}", "JWT_KEY": "${JELLYSTAT2_JWT_KEY}", "TZ": "${TZ}",
                           "PUID": "${PUID}", "PGID": "${PGID}"},
                   "volumes": [f"{CFG}/jellystat2/backups:/app/backups"], "memory": 250, "default": False,
                   "notes": "Watch statistics for Jellyfin. The maintained Jellystat, with its own new database.",
                   "db": {"service": "jellystat2-db", "image": JELLYSTAT_V2_DB_IMAGE, "shm_size": "1g", "healthy": True,
                          "volume": f"{CFG}/jellystat2-db:/var/lib/postgresql",
                          "env": {"POSTGRES_DB": "jellystat", "POSTGRES_USER": "jellystat", "POSTGRES_PASSWORD": "${JELLYSTAT2_DB_PASSWORD}"},
                          "secret": "JELLYSTAT2_DB_PASSWORD", "secret2": "JELLYSTAT2_JWT_KEY"}},
    "wizarr": {"name": "Wizarr", "groups": ["watching"], "image": "ghcr.io/wizarrrr/wizarr:latest", "ports": ["5690:5690"],
               "volumes": [f"{CFG}/wizarr:/data/database"], "env": {"TZ": "${TZ}"}, "memory": 100, "default": False,
               "notes": "Invite friends to Jellyfin with a link. An add-on: after it starts, one short step in Wizarr."},
    "qbittorrent": {"name": "qBittorrent", "groups": ["downloads"], "image": "lscr.io/linuxserver/qbittorrent:latest",
                    "ports": ["8080:8080", "6881:6881", "6881:6881/udp"], "volumes": [f"{CFG}/qbittorrent:/config", f"{DATA}:/data"],
                    # Its sign-in is made up here and written into its first settings file as a hash (qbittorrent_seed,
                    # DASH-232), so nobody reads a temporary password from its log.
                    "env": {**LSIO, "WEBUI_PORT": "8080"}, "vpn": True, "memory": 150, "secrets": ["QBITTORRENT_PASS"]},
    # NZBGet is the default Usenet app (owner, 7 November 2026): written in C++, it uses far less memory and processor
    # than SABnzbd. Its sign-in is made up here (NZBGET_PASS in .env), so Starboard and Reelix can use it.
    "nzbget": {"name": "NZBGet", "groups": ["downloads"], "image": "lscr.io/linuxserver/nzbget:latest", "ports": ["6789:6789"],
               "volumes": [f"{CFG}/nzbget:/config", f"{DATA}:/data"],
               "env": {**LSIO, "NZBGET_USER": "starboard", "NZBGET_PASS": "${NZBGET_PASS}"}, "secrets": ["NZBGET_PASS"],
               "vpn": True, "memory": 40, "notes": "For Usenet, which needs a paid provider. Lighter than SABnzbd."},
    # SABnzbd listens on 8085, not its usual 8080: through the VPN it shares Gluetun's network with qBittorrent, which
    # has 8080. Its first settings file (sabnzbd_seed) sets that, the names Reelix reaches it by, the media folder
    # and an API key Starboard made up, so Starboard and Reelix can use it without reading its files.
    "sabnzbd": {"name": "SABnzbd", "groups": ["downloads"], "image": "lscr.io/linuxserver/sabnzbd:latest", "ports": ["8085:8085"],
                "volumes": [f"{CFG}/sabnzbd:/config", f"{DATA}:/data"], "env": LSIO, "vpn": True, "memory": 150, "default": False,
                "secrets": ["SABNZBD_API_KEY"],
                "notes": "For Usenet, in place of NZBGet. A choice in Full install and Everything."},
    "prowlarr": {"name": "Prowlarr", "groups": ["downloads"], "image": "lscr.io/linuxserver/prowlarr:latest", "ports": ["9696:9696"],
                 "volumes": [f"{CFG}/prowlarr:/config"], "env": LSIO, "vpn": True, "memory": 150,
                 "notes": "One list of sites to search, shared with every app."},
    "flaresolverr": {"name": "FlareSolverr", "groups": ["downloads"], "image": "ghcr.io/flaresolverr/flaresolverr:latest",
                     "ports": ["8191:8191"], "env": {"TZ": "${TZ}"}, "vpn": True, "memory": 300, "default": False,
                     "notes": "Gets past browser checks on some search sites."},
    "unpackerr": {"name": "Unpackerr", "groups": ["downloads"], "image": "ghcr.io/hotio/unpackerr:latest",
                  "volumes": [f"{CFG}/unpackerr:/config", f"{DATA}:/data"], "env": LSIO, "memory": 50, "default": False, "later": True,
                  "notes": "Unpacks downloads. Needs the API keys of your apps in its settings file first."},
    # The No-IP updater (DASH-170): keeps a No-IP address pointing at this server. Its sign-in is in noip.env next to
    # the Compose file (never in Starboard's settings), written from System, Network.
    "noip-duc": {"name": "No-IP updater", "groups": ["network"], "image": "ghcr.io/noipcom/noip-duc:latest", "memory": 10,
                 "env": {"NOIP_CHECK_INTERVAL": "5m"}, "env_file": "./noip.env", "default": False,
                 "notes": "Keeps your No-IP address pointing at this server. Add your DDNS key in System, Network."},
    # Soulseek through slskd (DASH-94): music and books from other people's shares, through the VPN when there is
    # one. Its API key and its own sign-in are made up here; the Soulseek name and password are the person's, typed
    # in slskd (a new name makes a free account), so its settings can be changed from its own page.
    "slskd": {"name": "Soulseek (slskd)", "groups": ["downloads"], "image": "slskd/slskd:latest", "ports": ["5030:5030", "50300:50300"],
              "volumes": [f"{CFG}/slskd:/app", f"{DATA}:/data"], "vpn": True, "memory": 150, "default": False,
              "env": {"TZ": "${TZ}", "SLSKD_API_KEY": "${SLSKD_API_KEY}", "SLSKD_USERNAME": "starboard",
                      "SLSKD_PASSWORD": "${SLSKD_WEB_PASS}", "SLSKD_REMOTE_CONFIGURATION": "true",
                      "SLSKD_DOWNLOADS_DIR": "/data/downloads/soulseek", "SLSKD_INCOMPLETE_DIR": "/data/downloads/soulseek/incomplete"},
              "secrets": ["SLSKD_API_KEY", "SLSKD_WEB_PASS"],
              "notes": "Music and books from the Soulseek network. Enter your Soulseek name and password in slskd; download hours pause it."},
    "gluetun": {"name": "Gluetun", "groups": ["vpn"], "image": "qmcgaw/gluetun:v3", "memory": 50, "gluetun": True,
                "env": {"TZ": "${TZ}", "VPN_SERVICE_PROVIDER": "${VPN_SERVICE_PROVIDER}", "VPN_TYPE": "${VPN_TYPE}",
                        "WIREGUARD_PRIVATE_KEY": "${WIREGUARD_PRIVATE_KEY}", "WIREGUARD_ADDRESSES": "${WIREGUARD_ADDRESSES}",
                        "OPENVPN_USER": "${OPENVPN_USER}", "OPENVPN_PASSWORD": "${OPENVPN_PASSWORD}", "SERVER_COUNTRIES": "${SERVER_COUNTRIES}",
                        # DASH-678: the location can be a country, a city or (for a few providers) a region
                        "SERVER_CITIES": "${SERVER_CITIES}", "SERVER_REGIONS": "${SERVER_REGIONS}",
                        # Reelix sends only its searches through the VPN, by Gluetun's HTTP proxy (reelix_sites.py)
                        "HTTPPROXY": "on",
                        # DASH-233: Gluetun's control server answers Starboard only with this made-up key (the VPN's
                        # state, public address and forwarded port on Apps, Network and Downloads).
                        "HTTP_CONTROL_SERVER_AUTH_DEFAULT_ROLE": '{"auth":"apikey","apikey":"${GLUETUN_API_KEY}"}',
                        # Port forwarding, for the providers that offer it (port_forwarding_env); Starboard keeps
                        # qBittorrent's listening port the same as the forwarded one (vpn_ports.sync).
                        "VPN_PORT_FORWARDING": "${VPN_PORT_FORWARDING:-off}"},
                "ports": ["8000:8000"], "secrets": ["GLUETUN_API_KEY"],
                "volumes": [f"{CFG}/gluetun:/gluetun"], "notes": "Your VPN details go in the .env file, never in Starboard's settings."},
    # Bazarr starts with an API key Starboard made up (bazarr_seed), so Starboard can point it at Reelix (DASH-182).
    "bazarr": {"name": "Bazarr", "groups": ["subtitles"], "image": "lscr.io/linuxserver/bazarr:latest", "ports": ["6767:6767"],
               "volumes": [f"{CFG}/bazarr:/config", f"{DATA}/media:/data/media"], "env": LSIO, "memory": 150,
               "secrets": ["BAZARR_API_KEY"]},
    "decluttarr": {"name": "Decluttarr", "groups": ["tidy"], "image": "ghcr.io/manimatter/decluttarr:latest", "memory": 50,
                   "volumes": [f"{CFG}/decluttarr:/app/config"], "env": {"TZ": "${TZ}"}, "later": True,
                   "notes": "Removes stuck downloads. Needs a settings file with your apps' API keys first."},
    "profilarr": {"name": "Profilarr", "groups": ["tidy"], "image": "santiagosayshey/profilarr:latest", "ports": ["6868:6868"],
                  "volumes": [f"{CFG}/profilarr:/config"], "env": {"TZ": "${TZ}"}, "memory": 100,
                  "notes": "Shares quality settings between Radarr and Sonarr."},
    "janitorr": {"name": "Janitorr", "groups": ["tidy"], "image": "ghcr.io/schaka/janitorr:jvm-stable", "memory": 250, "later": True,
                 "volumes": [f"{CFG}/janitorr:/config", f"{DATA}:/data"], "default": False,
                 "notes": "Deletes media nobody watches. Needs application.yml in its settings folder first."},
    "dispatcharr": {"name": "Dispatcharr", "groups": ["livetv"], "image": "ghcr.io/dispatcharr/dispatcharr:latest",
                    "ports": ["9191:9191"], "volumes": [f"{CFG}/dispatcharr:/data"], "env": {"TZ": "${TZ}"}, "memory": 300,
                    "notes": "For paid IPTV, backup streams or full channel control. Starboard's own Live TV covers free channels."},
    "dozzle": {"name": "Dozzle", "groups": ["logs"], "image": "amir20/dozzle:latest", "ports": ["9999:8080"], "memory": 30,
               "volumes": ["/var/run/docker.sock:/var/run/docker.sock:ro"],
               "notes": "An add-on: reads Docker's logs with no sign-in, so it reads every container's log. Starboard's System, Logs shows app logs too."},
    "tdarr": {"name": "Tdarr", "groups": ["transcoding"], "image": "ghcr.io/haveagitgat/tdarr:latest", "ports": ["8265:8265", "8266:8266"],
              "volumes": [f"{CFG}/tdarr/server:/app/server", f"{CFG}/tdarr/configs:/app/configs", f"{CFG}/tdarr/logs:/app/logs",
                          f"{DATA}/media:/media", f"{CFG}/tdarr/cache:/temp"],
              "env": {**LSIO, "serverIP": "0.0.0.0", "serverPort": "8266", "webUIPort": "8265", "internalNode": "true", "nodeName": "starboard"},  # Tdarr's own setting inside its container  # nosec B104
              "memory": 500, "notes": "Uses a lot of processor time while it converts."},
}

# Folders made inside the data folder, so downloads and the library share one disk and moves are instant.
DATA_FOLDERS = {"movies": ["media/movies"], "tv": ["media/tv"], "music": ["media/music"], "ebooks": ["media/books"],
                "audiobooks": ["media/audiobooks"], "radio": ["media/radio"], "comics": ["media/comics", "downloads/comics"],
                # The download apps' category folders (DASH-258): Reelix's qBittorrent categories are movies-reelix and
                # tv-reelix under the save path, NZBGet's are movies and tv under completed. Made before the apps
                # start, so Reelix does not warn they cannot be reached and suggest a remote path mapping.
                "downloads": ["downloads/torrents", "downloads/torrents/movies-reelix", "downloads/torrents/tv-reelix",
                              "downloads/torrents/audiobooks", "downloads/torrents/radio",  # DASH-812
                              "downloads/usenet", "downloads/usenet/completed/movies", "downloads/usenet/completed/tv",
                              "downloads/usenet/completed/audiobooks", "downloads/usenet/completed/radio",
                              "downloads/direct",  # YouTube and Spotify with the full version of Reelix (DASH-216)
                              "downloads/soulseek", "downloads/soulseek/incomplete"]}  # Soulseek (DASH-94)

PROJECT = "media-stack"
_SAFE_PATH = re.compile(r"^/[A-Za-z0-9._/-]{1,200}$")
_SYSTEM = ("/bin", "/boot", "/dev", "/etc", "/lib", "/proc", "/root", "/run", "/sbin", "/sys", "/usr", "/var/run", "/var/lib/docker",
           "/var/spool")
# Folders that hold others: fine to put media under, never to use (or hand to an app's user) themselves.
_TOP = ("/home", "/var", "/var/lib", "/opt", "/srv", "/mnt", "/media", "/tmp")  # nosec B108: folders refused, not used


def clean_folder(path, what):
    path = str(path or "").strip().rstrip("/")
    if not _SAFE_PATH.match(path) or "/../" in path + "/" or "/./" in path + "/" or "//" in path:
        raise ValueError(f"The {what} must be a full path such as /srv/media, with letters, numbers, dots, dashes and underscores")
    if path == "" or path in _TOP or any(path == s or path.startswith(s + "/") for s in _SYSTEM):
        raise ValueError(f"The {what} cannot be a system folder")
    if re.match(r"^/home/[^/]+$", path):  # a home folder itself: its owner's files, keys and settings
        raise ValueError(f"The {what} cannot be a home folder itself; use a folder inside it, such as {path}/media")
    return path


def _port_free(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) != 0


def defaults_for(app):
    return app.get("default", True)


def existing_media():
    """Host folders other containers already use for media or downloads (with Docker access): offered as the
    data folder, so new apps use your media where it is. Nothing is moved."""
    if not containers.available():
        return []
    found = {}
    try:
        for c in containers.docker("GET", "/containers/json?all=1"):
            name = c["Names"][0].lstrip("/")
            if (c.get("Labels") or {}).get("com.docker.compose.service") == "starboard":
                continue
            for m in c.get("Mounts") or []:
                src, dst = m.get("Source", ""), m.get("Destination", "")
                if m.get("Type") != "bind" or not _SAFE_PATH.match(src or ""):
                    continue
                if re.search(r"/(config|database|db|appdata|metadata)(/|$)", src, re.I):
                    continue  # an app's own settings, not media
                if re.search(r"^/(data|media|movies|tv|music|books|audiobooks|comics|downloads|library)(/|$)", dst):
                    found.setdefault(src, set()).add(name)
    except containers.DockerError:
        return []
    # Outermost folders only: a folder inside another one adds its apps to the outer one.
    outer = {}
    for path in sorted(found, key=len):
        top = next((o for o in outer if path.startswith(o + "/")), None)
        outer.setdefault(top or path, set()).update(found[path])
    return [{"path": p, "used_by": sorted(n)} for p, n in sorted(outer.items())]


def offered(replaced=False):
    """Apps with an image to install. The apps Reelix replaces, and retired apps such as Storyarr, are left out unless
    `replaced` (writing or checking a stack that has them already)."""
    return {k: a for k, a in APPS.items() if a["image"] and a["image"] != "none"
            and (replaced or (k not in REPLACED_BY_REELIX and k not in RETIRED))}


# What each app needs to work. A tuple means "one of these"; the first is added when none is chosen. A database that
# comes with an app (APPS[...]["db"]) is part of that app, so it is not listed. Both set-ups add these for you.
NEEDS = {
    "reelix": [("qbittorrent", "nzbget", "sabnzbd")],
    "kapowarr": [("qbittorrent", "nzbget", "sabnzbd")],
    "storyarr": [("qbittorrent", "nzbget", "sabnzbd")],
    "gluetun": [("qbittorrent", "nzbget", "sabnzbd")],
    "flaresolverr": ["reelix"],
    "bazarr": ["reelix"],
    "jellystat": ["jellyfin"], "jellystat2": ["jellyfin"],
    "wizarr": ["jellyfin"],
    "dispatcharr": ["jellyfin"],
}

# The three installs both set-ups offer first (owner, 7 November 2026, from the install choices page): Basics is
# built on Reelix Lite, Full install on the full Reelix, and All is everything. Disk health is the installer's own
# check, not an app. "Choose myself" keeps the groups and app-by-app ticks. NZBGet is the Usenet app in all three;
# Full install and Everything may use SABnzbd instead (USENET_APPS).
INSTALLS = {
    "basics": {"name": "Basics", "reelix_edition": "lite", "disk_health": False,
               "about": "Reelix Lite, Jellyfin, Audiobookshelf, subtitles, and torrent and Usenet downloads through a VPN.",
               "apps": ["reelix", "qbittorrent", "jellyfin", "audiobookshelf", "bazarr", "gluetun", "nzbget"],
               "usenet_choice": False},
    "full": {"name": "Full install", "reelix_edition": "full", "disk_health": True,
             "about": "Everything in Basics with the full Reelix (YouTube and Spotify downloads), plus disk health, "
                      "watch statistics, FlareSolverr and Tdarr. App logs are on System, Logs.",
             # Wizarr and Dispatcharr are add-ons in Install apps since 9 November 2026 (DASH-230, DASH-222):
             # invitations are not standard on a small home server, and Starboard's own Live TV is every install's.
             "apps": ["reelix", "qbittorrent", "jellyfin", "audiobookshelf", "bazarr", "gluetun", "nzbget",
                      "flaresolverr", "jellystat2", "tdarr"], "usenet_choice": True},  # Dozzle: an add-on since DASH-223
    "all": {"name": "Everything", "reelix_edition": "full", "disk_health": True,
            "about": "Every app Starboard offers, Kapowarr included.", "apps": None, "usenet_choice": True},
}
USENET_APPS = ("nzbget", "sabnzbd")


def with_needs(keys):
    """`keys` and everything they need (NEEDS), in catalogue order. Returns (keys, added)."""
    chosen = list(dict.fromkeys(keys))
    added = []
    i = 0
    while i < len(chosen):
        for need in NEEDS.get(chosen[i], []):
            options = need if isinstance(need, tuple) else (need,)
            if not any(o in chosen for o in options):
                chosen.append(options[0])
                added.append(options[0])
        i += 1
    order = list(APPS)
    return sorted(chosen, key=lambda k: order.index(k) if k in order else len(order)), added


def install_choice(key, installed_keys=(), check=None, usenet="nzbget"):
    """The apps, groups and answers for one of INSTALLS. Apps already running are left out. The full Reelix falls back
    to Lite when it cannot be downloaded, and says so. `usenet` picks NZBGet or SABnzbd where the install allows it."""
    if key not in INSTALLS:
        raise ValueError("Choose Basics, Full install or Everything")
    spec = INSTALLS[key]
    if usenet not in USENET_APPS or not spec["usenet_choice"]:
        usenet = "nzbget"
    apps = [k for k in (spec["apps"] or offered()) if k in offered()]
    if any(k in USENET_APPS for k in apps):  # one Usenet app: the chosen one
        apps = [k for k in apps if k not in USENET_APPS] + [usenet]
    apps, _ = with_needs(apps)
    edition, note = spec["reelix_edition"], ""
    if edition == "full":
        try:
            reelix_image("full", check)
        except ValueError:
            edition, note = "lite", "Reelix with YouTube and Spotify downloads cannot be downloaded at the moment, so this installs Reelix Lite. Switch later in Settings, Reelix."
    keys = [k for k in apps if k not in installed_keys]
    missing = no_image_here(keys, check)  # DASH-114: an app with no version for a Raspberry Pi is left out, and said
    keys = [k for k in keys if k not in missing]
    if missing:
        note = (note + " " if note else "") + ("Left out, with no version for this computer's processor (64-bit ARM): "
                                               + ", ".join(APPS[k]["name"] for k in missing) + ".")
    groups = sorted({g for k in keys for g in APPS[k]["groups"]})
    return {"key": key, "name": spec["name"], "about": spec["about"], "apps": keys, "groups": groups,
            "usenet": usenet, "usenet_choice": spec["usenet_choice"],
            "reelix_edition": edition, "disk_health": spec["disk_health"], "note": note, "left_out": missing,
            "memory": sum(APPS[k].get("memory", 100) for k in keys), "memory_advice": memory_advice(keys)}


# This computer, for the advice in both set-ups (DASH-114, test plans WIZ-31 to WIZ-33) ------------------------------

# What Linux and Starboard itself use besides the apps, kept free when the apps' memory is added up.
MEMORY_KEPT_MB = 700
# Never suggested for leaving out: without them the server does nothing.
MEMORY_CORE = {"reelix", "qbittorrent", "nzbget", "sabnzbd", "gluetun"}
# Suggested last: the players, which most people want.
MEMORY_LAST = {"jellyfin", "audiobookshelf"}
_arm64_images = {}


def machine(meminfo="/proc/meminfo"):
    """This computer's processor and memory. Inside Starboard's container, /proc/meminfo is the computer's."""
    mem = 0
    try:
        with open(meminfo, encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    mem = int(line.split()[1]) // 1024
                    break
    except (OSError, ValueError, IndexError):
        pass
    arch = platform.machine().lower()
    return {"arm64": arch in ("aarch64", "arm64"), "memory_mb": mem}


def memory_advice(keys, total_mb=None):
    """When the apps chosen need more memory than this computer has to spare: what to leave out, heaviest first,
    never Reelix, a download app or the VPN. None when they fit, or when the memory is not known."""
    total_mb = machine()["memory_mb"] if total_mb is None else total_mb
    apps = [k for k in keys if k in APPS]
    need = sum(APPS[k].get("memory", 100) for k in apps)
    room = total_mb - MEMORY_KEPT_MB
    if not total_mb or need <= room:
        return None
    leave, left = [], need
    for k in sorted((k for k in apps if k not in MEMORY_CORE), key=lambda k: (k in MEMORY_LAST, -APPS[k].get("memory", 100))):
        if left <= room:
            break
        leave.append(k)
        left -= APPS[k].get("memory", 100)
    names = [APPS[k]["name"] for k in leave]
    text = (f"These apps need about {need:,} MB of memory, and this computer has {total_mb:,} MB, with about "
            f"{MEMORY_KEPT_MB} MB kept for Linux and Starboard.")
    if names:
        text += " Leave out " + (", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]) + " to fit."
    else:
        text += " Choose Basics, or fewer kinds of media."
    return {"text": text, "leave_out": leave, "need_mb": need, "total_mb": total_mb}


def has_arm64_image(ref, check=None):
    """Whether an image has a version for 64-bit ARM (asked of its registry, remembered for a day). When the registry
    cannot be asked, it is taken as yes, so a lost connection never hides an app."""
    seen = _arm64_images.get(ref)
    if seen and time.time() - seen[1] < 86400:
        return seen[0]
    try:
        ok = "arm64" in (check or containers.platforms)(ref)
    except Exception:  # noqa: BLE001  any registry, network or parsing failure: do not hide the app
        ok = True
    _arm64_images[ref] = (ok, time.time())
    return ok


def no_image_here(keys, check=None, arm64=None):
    """The apps with no version for this computer's processor: only a 64-bit ARM computer (a Raspberry Pi) asks."""
    arm64 = machine()["arm64"] if arm64 is None else arm64
    if not arm64:
        return []
    return [k for k in keys if k in APPS and APPS[k].get("image") and not has_arm64_image(APPS[k]["image"], check)]


NO_IMAGE_WORDS = "No version for this computer's processor (64-bit ARM), so it cannot be installed here."


def catalogue(installed_keys):
    """Groups and apps for the guide; apps found running are marked and left unticked."""
    apps = []
    missing = set(no_image_here(list(offered())))  # only asked on a 64-bit ARM computer (DASH-114, WIZ-33)
    for key, a in offered().items():
        ports = []
        for p in a.get("ports", []):
            host = int(p.split(":")[0])
            ports.append({"port": host, "free": key in installed_keys or _port_free(host)})
        apps.append({"key": key, "name": a["name"], "groups": a["groups"], "image": a["image"], "notes": a.get("notes", ""),
                     "default": defaults_for(a) and key not in missing, "later": bool(a.get("later")), "memory": a.get("memory", 100),
                     "installed": key in installed_keys, "ports": ports, "no_image": NO_IMAGE_WORDS if key in missing else ""})
    used = {g for a in apps for g in a["groups"]}  # a group with no app left (Tidy-up, now in Reelix) is not shown
    return {"machine": machine(),
            "groups": [{"key": k, "name": n, "about": t, "kind": kind, "default": d} for k, n, t, kind, d in GROUPS if k in used],
            "apps": apps, "needs": {k: [list(n) if isinstance(n, tuple) else [n] for n in v] for k, v in NEEDS.items()},
            "installs": [{"key": k, "name": v["name"], "about": v["about"], "recommended": k == "basics",
                          "usenet_choice": v["usenet_choice"]} for k, v in INSTALLS.items()]}


def _yaml_value(v):
    v = str(v)
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


_ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,80}$")


def _kept_env(keep, kept_vars):
    """An app's own settings from before Starboard took it over (takeover.py), as Compose environment lines. Each is
    {"value", "var"}: with a .env name (its secrets), the value goes in .env and Compose reads ${name}; without one,
    the value is written as it is (Compose's $ doubled), as it was in the old Compose file."""
    out = {}
    for name, spec in (keep.get("env") or {}).items():
        if not _ENV_NAME.match(name) or not isinstance(spec, dict) or "value" not in spec:
            continue
        var = spec.get("var")
        if var and _ENV_NAME.match(var):
            kept_vars[var] = spec["value"]
            out[name] = _yaml_value("${" + var + "}")
        else:
            out[name] = _yaml_value(str(spec["value"]).replace("$", "$$"))
    return out


def _with_kept_volumes(volumes, kept):
    """Starboard's volumes for an app, with the ones it had before Starboard took it over: a kept volume replaces
    Starboard's for the same place inside the container, and the others are added."""
    def inside(v):
        parts = v.split(":")
        return parts[1] if len(parts) > 1 else parts[0]
    kept = [v for v in kept if isinstance(v, str) and v]
    places = {inside(v) for v in kept}
    return [v for v in volumes if inside(v) not in places] + kept


def compose_ports(data_dir):
    """The host ports data/stack/compose.yaml already maps. Writing that file again treats them as free: they are
    Starboard's own apps, which keep their ports instead of moving to the next one up."""
    try:
        with open(os.path.join(folder(data_dir), "compose.yaml"), encoding="utf-8") as f:
            return sorted({int(m) for m in re.findall(r'(?m)^\s+- "(\d{2,5}):\d{2,5}(?:/udp)?"', f.read())})
    except OSError:
        return []


def _next_free(port, used, own=()):
    while port in used or (port not in own and not _port_free(port)):
        port += 1
    used.add(port)
    return port


def can_download(ref, check=None):
    """Whether an image can be downloaded without signing in (asked of its registry; remembered for an hour)."""
    seen = _pullable.get(ref)
    if seen and time.time() - seen[1] < 3600:
        return seen[0]
    try:
        (check or containers.remote)(ref)
        ok = True
    except Exception:  # noqa: BLE001  any registry, network or parsing failure means it cannot be downloaded now
        ok = False
    _pullable[ref] = (ok, time.time())
    return ok


def reelix_image(edition, check=None):
    """The image for "lite" or "full". The full one is the first of REELIX_FULL_IMAGES that can be downloaded."""
    if edition not in REELIX_EDITIONS:
        raise ValueError("Choose Reelix or Reelix with YouTube and Spotify downloads")
    if edition == "lite":
        return APPS["reelix"]["image"]
    own = os.environ.get("STARBOARD_REELIX_FULL_IMAGE")
    for ref in [own] if own else REELIX_FULL_IMAGES:
        if can_download(ref, check):
            return ref
    raise ValueError("Reelix with YouTube and Spotify downloads cannot be downloaded at the moment. Choose Reelix for "
                     "now: you can switch later in Settings, Reelix")


def reelix_editions(check=None):
    """Both versions for the set-ups and Settings, with whether each can be downloaded now."""
    out = []
    for key, e in REELIX_EDITIONS.items():
        try:
            reelix_image(key, check)
            available = True
        except ValueError:
            available = False
        out.append({"key": key, **e, "available": available, "recommended": key == "lite"})
    return out


def edition_of(image):
    """"lite" or "full" for a Reelix image, or None for an image Starboard does not know."""
    if not image:
        return None
    tag = image.rsplit(":", 1)[-1] if ":" in image.split("/")[-1] else ""
    # lite, 0.8.6-lite (older version tags) and lite-0.8.7-trex.1 (the fork's version tags since DASH-419)
    if image == APPS["reelix"]["image"] or tag == "lite" or tag.endswith("-lite") or tag.startswith("lite-"):
        return "lite"
    if image in REELIX_FULL_IMAGES or image == os.environ.get("STARBOARD_REELIX_FULL_IMAGE") or "/reelix:" in image:
        return "full"
    return None


_REELIX_IMAGE_LINE = re.compile(r"^(  reelix:\n    image: )(\S+)$", re.M)


def reelix_in_stack(data_dir):
    """The image Reelix runs from in data/stack/compose.yaml, or None when Starboard did not install it."""
    try:
        with open(os.path.join(folder(data_dir), "compose.yaml"), encoding="utf-8") as f:
            m = _REELIX_IMAGE_LINE.search(f.read())
    except OSError:
        return None
    return m.group(2) if m else None


def _version(ref, check=None):
    """The (major, minor, patch) an image's version label gives, or None."""
    try:
        v = str(((check or containers.remote)(ref) or {}).get("version") or "")
    except Exception:  # noqa: BLE001  unknown is fine: the switch then goes ahead
        return None
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)", v)
    return tuple(int(x) for x in m.groups()) if m else None


def switch_reelix(data_dir, edition, check=None):
    """Changes Reelix's image in data/stack/compose.yaml to the other version; the old file is kept next to it.
    Reelix keeps its settings folder, so its library, users and settings stay. Returns (old image, new image)."""
    path = os.path.join(folder(data_dir), "compose.yaml")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = _REELIX_IMAGE_LINE.search(text)
    if not m:
        raise ValueError("Reelix was not installed by Install apps, so Starboard cannot change it. Change its image in "
                         "your own Compose file instead")
    new = reelix_image(edition, check)
    if m.group(2) == new:
        raise ValueError("Reelix is that version already")
    # Reelix updates its database when a newer version starts, and an older one cannot read it after that. So the
    # switch waits when the other version is behind (Lite follows each release within a day).
    have, want = _version(m.group(2), check), _version(new, check)
    if have and want and want < have:
        raise ValueError(f"{REELIX_EDITIONS[edition]['name']} is on {'.'.join(map(str, want))} and you run "
                         f"{'.'.join(map(str, have))}. It cannot go back to an older version, so try again once it has "
                         "caught up, usually within a day")
    os.replace(path, path + f".before-{time.strftime('%Y%m%d-%H%M%S')}")
    keep_recent_copies(path)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644), "w", encoding="utf-8") as f:
        f.write(text[:m.start(2)] + new + text[m.end(2):])
    return m.group(2), new


RENDER_NODE = "/dev/dri/renderD128"
VENDORS = {"0x8086": "intel", "0x1002": "amd"}


def graphics_chip(node=RENDER_NODE, sys_root="/sys/class/drm"):
    """The graphics chip Jellyfin can convert video with (DASH-82): {"vendor": "intel"|"amd"|"other", "gid": the
    render group's number}, or None when this computer has none (a Raspberry Pi, a server without one). Read from
    the device itself, so it needs nothing installed."""
    try:
        gid = os.stat(node).st_gid
    except OSError:
        return None
    try:
        with open(os.path.join(sys_root, os.path.basename(node), "device", "vendor"), encoding="utf-8") as f:
            vendor = VENDORS.get(f.read().strip().lower(), "other")
    except OSError:  # Starboard in Docker sees the device but not /sys: the installer read the maker (DASH-82)
        vendor = VENDORS.get(os.environ.get("STARBOARD_GRAPHICS_VENDOR", "").strip().lower(), "other")
    return {"vendor": vendor, "gid": gid}


def build(choice):
    """The Compose file and .env for the ticked apps. choice: {apps, config_dir, data_dir, puid, pgid, tz, vpn,
    reelix_edition ("lite", the default, or "full")}.
    Returns {compose, env, env_shown, folders, moved, later}."""
    keys = [k for k in choice.get("apps", []) if k in offered(replaced=True)]
    keys, _ = with_needs(keys)  # what the chosen apps need comes too
    if not keys:
        raise ValueError("Tick at least one app to install")
    config_dir = clean_folder(choice.get("config_dir"), "settings folder")
    data_dir = clean_folder(choice.get("data_dir"), "media folder")
    puid, pgid = int(choice.get("puid", 1000)), int(choice.get("pgid", 1000))
    if not (0 < puid < 65536 and 0 < pgid < 65536):
        raise ValueError("The user and group numbers must be between 1 and 65535")
    if "reelix" in keys:
        from . import reelix_sites
        reelix_sites.clean_choice(choice.get("sites"))  # a wrong address is said at the Check step, not after starting
    tz = str(choice.get("tz") or "Etc/UTC")
    if not re.match(r"^[A-Za-z0-9_+/-]{1,40}$", tz):
        raise ValueError("Choose a time zone such as Europe/London")
    vpn = "gluetun" in keys
    vpn_choice = choice.get("vpn") or {}
    env = {"PUID": str(puid), "PGID": str(pgid), "TZ": tz, "CONFIG_DIR": config_dir, "DATA_DIR": data_dir}
    graphics = choice.get("graphics") if "jellyfin" in keys else None  # DASH-82: found by graphics_chip()
    if graphics:
        env["RENDER_GID"] = str(int(graphics["gid"]))
        env["GRAPHICS_VENDOR"] = graphics.get("vendor") if graphics.get("vendor") in ("intel", "amd") else "other"
    shown = dict(env)
    if vpn:
        provider = str(vpn_choice.get("provider", "")).strip().lower()
        kind = str(vpn_choice.get("type", "wireguard")).strip().lower()
        if not re.match(r"^[a-z0-9 _-]{2,40}$", provider) or kind not in ("wireguard", "openvpn"):
            raise ValueError("Choose your VPN provider, and WireGuard or OpenVPN")
        vals = {"VPN_SERVICE_PROVIDER": provider, "VPN_TYPE": kind, "SERVER_COUNTRIES": str(vpn_choice.get("countries", "")),
                "SERVER_CITIES": str(vpn_choice.get("cities", "")), "SERVER_REGIONS": str(vpn_choice.get("regions", "")),
                "VPN_PORT_FORWARDING": "on" if provider in PORT_FORWARDING else "off"}
        # Only the fields for the chosen connection go in, and those are needed.
        needed = {"wireguard": {"WIREGUARD_PRIVATE_KEY": "WireGuard private key", "WIREGUARD_ADDRESSES": "WireGuard address"},
                  "openvpn": {"OPENVPN_USER": "OpenVPN user name", "OPENVPN_PASSWORD": "OpenVPN password"}}[kind]
        for f, label in needed.items():
            vals[f] = str(vpn_choice.get(f.lower(), "")).strip()
            if not vals[f]:
                raise ValueError(f"Enter the {label} from your VPN provider")
        for k, v in vals.items():
            if "\n" in v or "\r" in v or "'" in v or len(v) > 300:
                raise ValueError("A VPN detail has a line break or a ' mark, or is too long. Add it to the .env file by hand instead")
            env[k] = v
            shown[k] = "(hidden)" if v and k in ("WIREGUARD_PRIVATE_KEY", "OPENVPN_PASSWORD") else v
    used, moved, later = set(), [], []
    own_ports = set(choice.get("own_ports") or [])  # set by Starboard itself from the file it is replacing
    lines = ["# Written by Starboard's Install apps guide. Change it by hand if you like; Starboard does not overwrite",
             "# it unless you run the guide again. Your settings and secrets are in .env next to it.", "services:"]
    vpn_ports = []
    keep_all = choice.get("keep") or {}
    kept_vars = {}
    for key in keys:
        a = APPS[key]
        keep = keep_all.get(key) or {}
        through_vpn = vpn and (keep["vpn"] if isinstance(keep.get("vpn"), bool) else a.get("vpn"))
        image = keep.get("image") or (reelix_image(choice.get("reelix_edition") or "lite") if key == "reelix" else a["image"])
        lines += [f"  {key}:", f"    image: {image}", f"    container_name: {key}", "    restart: unless-stopped",
                  *app_logs.compose_logging()]  # each app's own log capped (DASH-451)
        if a.get("later"):
            lines.append('    profiles: ["later"]  # needs its own settings file first: docker compose --profile later up -d')
            later.append(a["name"])
        if a.get("limits"):  # a cap on memory and processors (DASH-566): never more processors than this computer has
            lines += [f"    mem_limit: {a['limits']['memory']}", f"    cpus: {min(int(a['limits']['cpus']), os.cpu_count() or 1)}"]
        devices = (["/dev/net/tun:/dev/net/tun"] if a.get("gluetun") else []) + list(keep.get("devices") or [])
        if key == "jellyfin" and graphics:  # the graphics chip converts video instead of the processor (DASH-82)
            devices.append("/dev/dri:/dev/dri")
        if a.get("gluetun"):
            lines += ["    cap_add:", "      - NET_ADMIN"]
        if devices:
            lines += ["    devices:"] + [f"      - {_yaml_value(d)}" for d in dict.fromkeys(devices)]
        if key == "jellyfin" and graphics:
            lines += ["    group_add:", '      - "${RENDER_GID}"']
        if a.get("env_file"):  # a sign-in kept in its own file next to compose.yaml (No-IP, DASH-170)
            lines.append(f"    env_file: {a['env_file']}")
        ports = []
        port_map = keep.get("port_map") or {}
        for p in a.get("ports", []):
            host, inside = p.split(":", 1)
            if inside in (keep.get("unpublished") or []):
                continue
            if str(port_map.get(inside, "")).isdigit():  # the port it had before Starboard took it over: never moved
                used.add(int(port_map[inside]))
                ports.append(f"{int(port_map[inside])}:{inside}")
                continue
            new = _next_free(int(host), used, own_ports) if "/udp" not in inside else int(host)
            if new != int(host):
                moved.append(f"{a['name']} uses port {new}, because {host} is taken")
            ports.append(f"{new}:{inside}")
        for p in keep.get("ports") or []:  # ports the app had before Starboard took it over, kept as they were
            used.add(int(p.split(":", 1)[0]))
            ports.append(p)
        depends = (["gluetun"] if through_vpn else []) + ([a["db"]["service"]] if a.get("db") else [])
        if key == "reelix" and vpn and "gluetun" in keys:
            # Reelix searches through Gluetun's proxy, so it starts once the VPN is up: after a restart its sites
            # failed for five minutes while Gluetun connected (reboot test, 9 November 2026; DASH-262).
            lines += ["    depends_on:", "      gluetun:", "        condition: service_healthy"]
        elif depends and a.get("db", {}).get("healthy"):
            # The app waits until its database answers (Jellystat 2 stops, and starts again, if it asks too early).
            lines += ["    depends_on:"] + [f"      {d}:\n        condition: service_healthy" if d == a["db"]["service"] else f"      {d}:\n        condition: service_started"
                                           for d in depends]
        elif depends:
            lines += ["    depends_on:"] + [f"      - {d}" for d in depends]
        if through_vpn or a.get("gluetun"):  # Gluetun's own ports (its control server) join the ones it carries
            if through_vpn:
                lines.append('    network_mode: "service:gluetun"')
            vpn_ports += ports
        elif ports:
            lines.append("    ports:")
            lines += [f"      - {_yaml_value(p)}" for p in ports]
        app_env = {k: _yaml_value(v) for k, v in (a.get("env") or {}).items()}
        app_env.update(_kept_env(keep, kept_vars))
        volumes = _with_kept_volumes(a.get("volumes") or [], keep.get("volumes") or [])
        if key == "jellyfin" and choice.get("jellyfin_metadata") is False:  # not moved yet (DASH-431)
            volumes = [v for v in volumes if v != JELLYFIN_METADATA]
        if key == "jellyfin" and "linuxserver/jellyfin" in image and JELLYFIN_CONFIG in volumes:
            # Only where Starboard knows /config is Jellyfin's own settings folder, so the wrapper is put there.
            app_env.setdefault("FFMPEG_PATH", _yaml_value(FFMPEG_PATH))
        if app_env:
            lines.append("    environment:")
            lines += [f"      {k}: {v}" for k, v in app_env.items()]
        if volumes:
            lines.append("    volumes:")
            lines += [f"      - {_yaml_value(v)}" for v in volumes]
        kept_vars.update(keep.get("vars") or {})
        db = a.get("db")
        for name in a.get("secrets", []):  # made up once per write; the app reads it from .env
            env[name] = secrets.token_hex(16) if name.endswith("_API_KEY") else secrets.token_urlsafe(18)
            shown[name] = "(made up for you)"
        if db:
            for s in ("secret", "secret2"):
                if db.get(s):
                    env[db[s]] = secrets.token_urlsafe(36 if db[s].endswith("_JWT_KEY") else 24)  # a JWT key needs 32 or more
                    shown[db[s]] = "(made up for you)"
            dkeep = keep_all.get(db["service"]) or {}
            lines += [f"  {db['service']}:", f"    image: {dkeep.get('image') or db['image']}",
                      f"    container_name: {db['service']}", "    restart: unless-stopped", *app_logs.compose_logging()]
            if db.get("shm_size"):
                lines.append(f"    shm_size: {db['shm_size']}")
            if db.get("healthy"):
                lines += ["    healthcheck:", f'      test: ["CMD-SHELL", "pg_isready -U {db["env"]["POSTGRES_USER"]} -d {db["env"]["POSTGRES_DB"]}"]',
                          "      interval: 5s", "      timeout: 5s", "      retries: 12"]
            lines.append("    environment:")
            db_env = {k: _yaml_value(v) for k, v in db["env"].items()}
            db_env.update(_kept_env(dkeep, kept_vars))
            lines += [f"      {k}: {v}" for k, v in db_env.items()]
            lines += ["    volumes:"] + [f"      - {_yaml_value(v)}" for v in _with_kept_volumes([db["volume"]], dkeep.get("volumes") or [])]
            kept_vars.update(dkeep.get("vars") or {})
    # Values an app had before Starboard took it over (takeover.py): its database password, its VPN details. They
    # replace what was made up, so the app and its database still match.
    for name, value in kept_vars.items():
        env[name] = str(value)
        shown[name] = "(kept from your old set-up)"
    if vpn and vpn_ports:
        i = lines.index("  gluetun:") + 1
        while i < len(lines) and lines[i].startswith("    "):
            i += 1
        lines[i:i] = ["    ports:  # apps that go through the VPN are reached on Gluetun's ports"] + [f"      - {_yaml_value(p)}" for p in vpn_ports]
    folders = [f"{config_dir}/{k}" for k in keys] + [f"{data_dir}/{f}" for g in {g for k in keys for g in APPS[k]["groups"]}
                                                     for f in DATA_FOLDERS.get(g, [])]
    env_text = "# Starboard's Install apps guide. Keep this file private: it holds passwords.\n" + \
        "".join(f"{k}={_env_value(v)}\n" for k, v in env.items())
    hooks = {k: before_update(APPS[k]) for k in keys if APPS[k].get("db")}
    return {"compose": "\n".join(lines) + "\n", "env": env_text, "env_shown": shown, "folders": sorted(set(folders)),
            "moved": moved, "later": later, "hooks": hooks}


def before_update(app):
    """A database backup that System, Apps, Updates runs before it changes this app (containers.py runs
    starboard-before-update/<service>.sh from the Compose folder). If the backup fails or is empty, the update stops."""
    db = app["db"]
    name = db["env"]["POSTGRES_DB"]
    return ("#!/bin/sh\n# Written by Starboard's Install apps: backs up the database before System, Apps, Updates changes the app.\n"
            "set -eu\nset -o pipefail\nmkdir -p starboard-before-update/backups\n"
            f"out=starboard-before-update/backups/{name}-db-$(date +%Y-%m-%d-%H%M).sql.gz\n"
            f"docker exec {db['service']} pg_dump -U {db['env']['POSTGRES_USER']} {name} | gzip > \"$out\"\n"
            "test -s \"$out\"\necho \"Database backed up to $out\"\n")


def _env_value(v):
    v = str(v)
    return v if re.match(r"^[A-Za-z0-9_./:@,+-]*$", v) else f"'{v}'"  # single quotes: taken as written


# Writing and starting -----------------------------------------------------------------------------------------

_lock = threading.Lock()
_job = {}


def folder(data_dir):
    return os.path.join(data_dir, "stack")


KEEP_BEFORE = 10  # older copies of the set-up files that Starboard keeps in data/stack


def keep_recent_copies(target, keep=KEEP_BEFORE):
    """Removes all but the newest `keep` "<file>.before-<date>" copies, so changes do not pile them up."""
    folder_, name = os.path.split(target)
    old = sorted(f for f in os.listdir(folder_) if f.startswith(name + ".before-"))
    for f in old[:-keep] if keep else old:
        try:
            os.remove(os.path.join(folder_, f))
        except OSError:
            pass


def reelix_url(data_dir):
    """Reelix's address on this computer, from the port data/stack/compose.yaml maps to its 7700; None when Install
    apps did not install it. Never taken from the dashboard's entries, which a signed-in session can edit."""
    try:
        with open(os.path.join(folder(data_dir), "compose.yaml"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    block = re.search(r"(?ms)^  reelix:\n(.*?)(?=^  \S|\Z)", text)
    port = re.search(r'"(\d{2,5}):7700"', block.group(1)) if block else None
    return f"http://127.0.0.1:{port.group(1)}" if port else None


def app_url(data_dir, key, inside):
    """An app's address on this computer, from the port data/stack/compose.yaml maps to its own port inside (the
    port on Gluetun's block when the app runs through the VPN); None when Install apps did not install it."""
    try:
        with open(os.path.join(folder(data_dir), "compose.yaml"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    block = re.search(rf"(?ms)^  {re.escape(key)}:\n(.*?)(?=^  \S|\Z)", text)
    if not block:
        return None
    where = block.group(1)
    if 'network_mode: "service:gluetun"' in where:
        vpn = re.search(r"(?ms)^  gluetun:\n(.*?)(?=^  \S|\Z)", text)
        where = vpn.group(1) if vpn else ""
    port = re.search(rf'"(\d{{2,5}}):{int(inside)}"', where)
    return f"http://127.0.0.1:{port.group(1)}" if port else None


def env_values(data_dir):
    """The values in data/stack/.env, for Starboard's own use (NZBGet's sign-in)."""
    try:
        with open(os.path.join(folder(data_dir), ".env"), encoding="utf-8") as f:
            return {k: v.strip().strip("'\"") for k, v in (l.split("=", 1) for l in f.read().splitlines()
                                                         if "=" in l and not l.startswith("#"))}
    except OSError:
        return {}


def nzbget_key(data_dir):
    """NZBGet's sign-in as Starboard keeps it ("user:password"), when Install apps made it; else None."""
    pw = env_values(data_dir).get("NZBGET_PASS")
    return f"{APPS['nzbget']['env']['NZBGET_USER']}:{pw}" if pw else None


# Your install: what runs now, and changing it (Settings, Your install) ------------------------------------------

# Providers whose port forwarding Gluetun can use (Gluetun's wiki, VPN server port forwarding). Proton needs a key or
# user name made with port forwarding (NAT-PMP) on, which its set-up page offers.
PORT_FORWARDING = {"private internet access", "protonvpn", "perfect privacy", "privatevpn"}

VPN_ENV = {"VPN_SERVICE_PROVIDER": "provider", "VPN_TYPE": "type", "SERVER_COUNTRIES": "countries",
           "SERVER_CITIES": "cities", "SERVER_REGIONS": "regions",
           "WIREGUARD_PRIVATE_KEY": "wireguard_private_key", "WIREGUARD_ADDRESSES": "wireguard_addresses",
           "OPENVPN_USER": "openvpn_user", "OPENVPN_PASSWORD": "openvpn_password"}


def current_choice(data_dir):
    """The Install apps choice that wrote data/stack, read back from compose.yaml and .env; None when there is none."""
    keys = chosen_keys(data_dir)
    env = env_values(data_dir)
    if not keys or not env.get("CONFIG_DIR"):
        return None
    image = reelix_in_stack(data_dir)
    choice = {"apps": [k for k in keys if k in APPS], "config_dir": env["CONFIG_DIR"], "data_dir": env["DATA_DIR"],
              "puid": int(env.get("PUID", 1000)), "pgid": int(env.get("PGID", 1000)), "tz": env.get("TZ", "Etc/UTC"),
              "reelix_edition": edition_of(image) or "lite"}
    if str(env.get("RENDER_GID", "")).isdigit():
        choice["graphics"] = {"gid": int(env["RENDER_GID"]), "vendor": env.get("GRAPHICS_VENDOR") or "other"}
    vpn = {field: env[name] for name, field in VPN_ENV.items() if env.get(name)}
    if vpn:
        choice["vpn"] = vpn
    keep = read_keep(data_dir, env)
    if keep:
        choice["keep"] = keep
    return choice


KEEP_FILE = "kept.json"


def save_keep(data_dir, keep):
    """Keeps what each taken-over app had before (takeover.py) in data/stack/kept.json, so every later change keeps it
    too. Secret values are not in this file: only their .env names, and .env holds the values."""
    out = {}
    for service, k in (keep or {}).items():
        entry = {f: k[f] for f in ("image", "vpn", "ports", "port_map", "unpublished", "devices", "volumes") if k.get(f) not in (None, [], "", {})}
        env = {}
        for name, spec in (k.get("env") or {}).items():
            env[name] = {"var": spec["var"]} if spec.get("var") else {"value": spec.get("value", "")}
        if env:
            entry["env"] = env
        if k.get("vars"):
            entry["vars"] = sorted(k["vars"])
        out[service] = entry
    path = os.path.join(folder(data_dir), KEEP_FILE)
    os.makedirs(folder(data_dir), mode=0o700, exist_ok=True)
    with os.fdopen(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    os.replace(path + ".new", path)


def keep_image(data_dir, old, new):
    """After an app pinned to a tag was updated (or put back): kept.json names `new` where it named `old`, so a later
    change to Your install does not write the old tag back (DASH-547). Returns the services changed; nothing when
    there is no kept.json or no service has that image."""
    path = os.path.join(folder(data_dir), KEEP_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return []
    changed = [k for k, v in (saved.items() if isinstance(saved, dict) else []) if isinstance(v, dict) and v.get("image") == old]
    if not changed:
        return []
    for k in changed:
        saved[k]["image"] = new
    with os.fdopen(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(saved, f, indent=1)
    os.replace(path + ".new", path)
    return changed


def read_keep(data_dir, env=None):
    """data/stack/kept.json with the secret values filled in from .env, ready for build(); {} when there is none."""
    try:
        with open(os.path.join(folder(data_dir), KEEP_FILE), encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return {}
    env = env_values(data_dir) if env is None else env
    keep = {}
    for service, k in (saved or {}).items():
        if not isinstance(k, dict):
            continue
        entry = {f: k[f] for f in ("image", "vpn", "ports", "port_map", "unpublished", "devices", "volumes") if f in k}
        entry["env"] = {name: ({"var": s["var"], "value": env.get(s["var"], "")} if s.get("var") else {"value": s.get("value", "")})
                        for name, s in (k.get("env") or {}).items() if isinstance(s, dict)}
        entry["vars"] = {name: env[name] for name in k.get("vars") or [] if name in env}
        keep[service] = entry
    return keep


def which_install(apps, edition=None):
    """"basics", "full" or "all" when the apps are one of INSTALLS (with either Usenet app where allowed), else "custom".
    The Reelix version is not part of it, and nor is the VPN: Basics without a VPN is still Basics (DASH-440)."""
    have = set(apps) - RETIRED  # Storyarr kept from before does not make an install "custom"
    if "gluetun" not in have:
        have.add("gluetun")  # every install has the VPN unless the person chose to go without one
    for key in ("all", "full", "basics"):
        for usenet in USENET_APPS:
            spec = INSTALLS[key]
            want = [k for k in (spec["apps"] or offered()) if k in offered()]
            if any(k in USENET_APPS for k in want):
                want = [k for k in want if k not in USENET_APPS] + [usenet if spec["usenet_choice"] else "nzbget"]
            want, _ = with_needs(want)
            if set(want) == have:  # which Reelix runs is shown on its own: Full falls back to Lite when it must
                return key
    return "custom"


def own_services(data_dir):
    """Services someone added to data/stack/compose.yaml by hand (not Starboard's apps or their databases), as the
    text of each block, so a change keeps them. Raises ValueError when the file has other top-level sections, which
    Starboard would not know how to keep."""
    try:
        with open(os.path.join(folder(data_dir), "compose.yaml"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    ours = set(APPS) | {a["db"]["service"] for a in APPS.values() if a.get("db")}
    tops = re.findall(r"^([A-Za-z_][\w-]*):", text, re.M)
    if any(t != "services" for t in tops):
        raise ValueError("Your set-up file (data/stack/compose.yaml) has sections Starboard did not write ("
                         + ", ".join(t for t in tops if t != "services") + "), so it changes nothing. Move them to "
                         "their own Compose file first")
    blocks = re.split(r"(?m)^(?=  [A-Za-z0-9_.-]+:\s*$)", text.split("services:", 1)[1]) if "services:" in text else []
    out = []
    for b in blocks:
        m = re.match(r"  ([A-Za-z0-9_.-]+):", b)
        if m and m.group(1) not in ours:
            out.append(b.rstrip() + "\n")
    return out


def plan_change(data_dir, install=None, usenet=None, edition=None, check=None, outside=(), add=(), drop=()):
    """What changing to another install, Usenet app or Reelix means: the new choice, and the apps added and taken
    away. Raises ValueError when Install apps did not write this server's apps. `outside` are apps running from the
    person's own Compose file (takeover.found): never added as new, empty apps under the same container names; they
    join when they are taken over (DASH-250), and are listed in "outside"."""
    now = current_choice(data_dir)
    if not now:
        raise ValueError("Install apps did not set up the apps here, so Starboard cannot change them. Use Install apps first")
    apps = list(now["apps"])
    usenet_now = next((k for k in USENET_APPS if k in apps), None)
    if install:
        c = install_choice(install, check=check, usenet=usenet or usenet_now or "nzbget")
        apps = c["apps"]
        edition = edition or c["reelix_edition"]
    if usenet and usenet in USENET_APPS and usenet != next((k for k in USENET_APPS if k in apps), usenet):
        apps = [usenet if k in USENET_APPS else k for k in apps]
    apps = [k for k in apps if k not in drop] + [k for k in add if k not in apps]  # one app added or taken away (jellystat_move.py)
    apps, _ = with_needs(apps)
    left_out = [k for k in apps if k in set(outside) and k not in now["apps"]]
    apps = [k for k in apps if k not in left_out]
    if "gluetun" not in now["apps"]:
        # Downloading without a VPN was a choice (DASH-440): another install keeps it. The VPN is added in Settings,
        # Downloads, VPN, with its details.
        apps = [k for k in apps if k != "gluetun"]
    choice = {**now, "apps": apps, "reelix_edition": edition or now["reelix_edition"], "own_ports": compose_ports(data_dir)}
    if drop and "jellystat2" in apps:
        # Version 1 stops and version 2 stays where it is: it keeps its port instead of taking version 1's (the two would
        # fight for it while Docker swaps them), so the address the person tested stays the same.
        held = re.search(r":(\d+)$", app_url(data_dir, "jellystat2", 8080) or "")
        if held:
            keep = {**(choice.get("keep") or {})}
            keep["jellystat2"] = {**(keep.get("jellystat2") or {}), "port_map": {"8080": held.group(1)}}
            choice["keep"] = keep
    if choice["reelix_edition"] == "full" and "reelix" in apps:
        reelix_image("full", check)  # raises when the full Reelix cannot be downloaded
    return {"choice": choice, "own": own_services(data_dir), "add": [k for k in apps if k not in now["apps"]],
            "remove": [k for k in now["apps"] if k not in apps],
            "reelix": (now["reelix_edition"], choice["reelix_edition"]) if "reelix" in apps else None,
            "usenet": (usenet_now, next((k for k in USENET_APPS if k in apps), None)), "outside": left_out}


# Downloading without a VPN (DASH-440) ---------------------------------------------------------------------------------
# Both set-ups ask first whether downloads go through a VPN; going without one is a choice made after a warning. The
# choice is recorded in data/stack/vpn-choice.json ({vpn, chosen, from, hidden_until}); Settings, Downloads, VPN adds a
# VPN later or removes it, with the same warning. While there is none, Downloads and the dashboard's VPN card say so
# quietly, and the reminder can be hidden for 90 days. There are no notifications about it.
VPN_CHOICE_FILE = "vpn-choice.json"
REMINDER_DAYS = 90
PEER_APPS = ("qbittorrent", "slskd")  # apps whose downloads show your address to other people
DOWNLOAD_APPS = ("qbittorrent", "nzbget", "sabnzbd", "slskd", "prowlarr", "flaresolverr")


def vpn_choice(data_dir):
    """What was chosen about the VPN, and when: {} when nothing was recorded (installs before DASH-440)."""
    try:
        with open(os.path.join(folder(data_dir), VPN_CHOICE_FILE), encoding="utf-8") as f:
            out = json.load(f)
        return out if isinstance(out, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_vpn_choice(data_dir, record):
    path = os.path.join(folder(data_dir), VPN_CHOICE_FILE)
    os.makedirs(folder(data_dir), mode=0o700, exist_ok=True)
    with os.fdopen(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(record, f)
    os.replace(path + ".new", path)


def record_vpn_choice(data_dir, vpn, where, now=None):
    """Records a VPN choice: True when downloads go through one, False when the person chose to go without one after
    the warning. `where` is "browser", "terminal" or "settings". A new choice shows the reminder again."""
    if where not in ("browser", "terminal", "settings"):
        where = "browser"
    record = {"vpn": bool(vpn), "chosen": int(now or time.time()), "from": where}
    _write_vpn_choice(data_dir, record)
    return record


def hide_vpn_reminder(data_dir, days=REMINDER_DAYS, now=None):
    """Hides "Downloading without a VPN" for `days` days. Starboard has one account, so this is that account's."""
    record = vpn_choice(data_dir)
    record["hidden_until"] = int((now or time.time()) + days * 86400)
    _write_vpn_choice(data_dir, record)
    return record["hidden_until"]


def vpn_state(data_dir, now=None):
    """{on, downloads, peers, chosen, reminder, hidden_until} for Downloads, the dashboard and Settings. `reminder` is
    True when apps that share with other people download without a VPN and the reminder is not hidden."""
    keys = set(chosen_keys(data_dir) or [])
    on = "gluetun" in keys
    record = vpn_choice(data_dir)
    hidden = int(record.get("hidden_until") or 0)
    peers = any(k in keys for k in PEER_APPS)
    return {"on": on, "downloads": any(k in keys for k in DOWNLOAD_APPS), "peers": peers,
            "installed": bool(keys), "chosen": record.get("chosen"), "chosen_from": record.get("from"),
            "reminder": bool(keys) and not on and peers and hidden <= (now or time.time()),
            "hidden_until": hidden if hidden > (now or time.time()) else None}


def plan_vpn(data_dir, on, vpn=None):
    """Adding a VPN to an install without one, or taking it away: the new choice and the apps added and removed, in
    the shape plan_change gives. Adding needs the VPN's details (checked by build, as in the set-ups)."""
    now = current_choice(data_dir)
    if not now:
        raise ValueError("Install apps did not set up the apps here, so Starboard cannot change the VPN. Use Install apps first")
    apps = [k for k in now["apps"] if k != "gluetun"]
    if on:
        if not any(k in apps for k in DOWNLOAD_APPS):
            raise ValueError("Your install has no download app to send through a VPN")
        apps, _ = with_needs(apps + ["gluetun"])
    elif "gluetun" not in now["apps"]:
        raise ValueError("Your install has no VPN")
    choice = {**now, "apps": apps, "own_ports": compose_ports(data_dir)}
    if on:
        choice["vpn"] = dict(vpn or {})
    else:
        choice.pop("vpn", None)
    usenet = next((k for k in USENET_APPS if k in apps), None)
    return {"choice": choice, "own": own_services(data_dir), "add": [k for k in apps if k not in now["apps"]],
            "remove": [k for k in now["apps"] if k not in apps], "reelix": None, "usenet": (usenet, usenet), "outside": [],
            "vpn": (("gluetun" in now["apps"]), on)}


def keep_made_up(env_text, old_text, shown):
    """Values made up for this write (database passwords, NZBGet's sign-in) keep their earlier value when the old .env
    had one: a database and the apps using it already know the old one."""
    old = dict(line.split("=", 1) for line in (old_text or "").splitlines() if "=" in line and not line.startswith("#"))
    out = []
    for line in env_text.splitlines():
        key = line.split("=", 1)[0] if "=" in line and not line.startswith("#") else None
        if key and shown.get(key) == "(made up for you)" and old.get(key):
            line = f"{key}={old[key]}"
        out.append(line)
    return "\n".join(out) + "\n"


SABNZBD_PORT = 8085


def sabnzbd_seed(api_key):
    """SABnzbd's first settings file. SABnzbd fills in the rest when it starts. Used only when it has none yet."""
    return ("[misc]\n"
            f"port = {SABNZBD_PORT}\n"
            "host_whitelist = sabnzbd, gluetun, localhost\n"
            "download_dir = /data/downloads/usenet/incomplete\n"
            "complete_dir = /data/downloads/usenet/completed\n"
            f"api_key = {api_key}\n")


def bazarr_seed(api_key):
    """Bazarr's first settings file: only its API key; Bazarr fills in the rest when it starts."""
    return f"auth:\n  apikey: {api_key}\n"


def qbittorrent_seed(password, salt=None):
    """qBittorrent's first settings file (DASH-232): the sign-in admin with the made-up password as qBittorrent's own
    PBKDF2 hash, downloads in the shared media folder, and categories in their own folders (Reelix's movies-reelix
    and tv-reelix). qBittorrent fills in the rest when it starts."""
    import base64
    import hashlib
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, 100000, 64)
    b64 = lambda b: base64.b64encode(b).decode()  # noqa: E731
    return ("[BitTorrent]\n"
            "Session\\DefaultSavePath=/data/downloads/torrents\n"
            "Session\\TempPathEnabled=false\n"
            "Session\\DisableAutoTMMByDefault=false\n"
            "Session\\Port=6881\n"
            "\n[Preferences]\n"
            "WebUI\\Username=admin\n"
            f'WebUI\\Password_PBKDF2="@ByteArray({b64(salt)}:{b64(digest)})"\n'
            "WebUI\\Port=8080\n")


def qbittorrent_password(data_dir):
    """qBittorrent's sign-in password as Install apps made it up (data/stack/.env), or None (an older install)."""
    return env_values(data_dir).get("QBITTORRENT_PASS") or None


def bazarr_key(data_dir):
    """Bazarr's API key as Install apps made it up (data/stack/.env), or None."""
    return env_values(data_dir).get("BAZARR_API_KEY") or None


def slskd_key(data_dir):
    """slskd's API key as Install apps made it up (data/stack/.env), or None (DASH-94)."""
    return env_values(data_dir).get("SLSKD_API_KEY") or None


def sabnzbd_key(data_dir):
    """SABnzbd's API key as Install apps made it up (data/stack/.env), or None."""
    return env_values(data_dir).get("SABNZBD_API_KEY") or None


def _service_block(text, name):
    """(start, end) of a service's lines in a Compose file Starboard wrote, or None."""
    lines = text.split("\n")
    start = next((i for i, l in enumerate(lines) if l == f"  {name}:"), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].strip() and not lines[i].startswith("    ")), len(lines))
    return start, end


def has_jellyfin_metadata(text):
    """True when the Compose file gives Jellyfin a /metadata volume (DASH-431)."""
    block = _service_block(text or "", "jellyfin")
    if not block:
        return False
    return any(re.search(r':/metadata"?\s*$', l) for l in text.split("\n")[block[0]:block[1]])


def compose_has_jellyfin_metadata(data_dir):
    try:
        with open(os.path.join(folder(data_dir), "compose.yaml"), encoding="utf-8") as f:
            return has_jellyfin_metadata(f.read())
    except OSError:
        return False


def metadata_as_before(old, new):
    """An install whose Jellyfin had no /metadata keeps it that way when its Compose file is written again: its
    metadata is still in the settings folder until Starboard moves it (DASH-431)."""
    if not _service_block(old or "", "jellyfin") or has_jellyfin_metadata(old):
        return new
    line = f"      - {_yaml_value(JELLYFIN_METADATA)}"
    return "\n".join(l for l in new.split("\n") if l != line)


def add_jellyfin_metadata(text):
    """The Compose file with Jellyfin's /metadata volume added (DASH-431); ValueError when its layout is not one
    Starboard wrote."""
    if has_jellyfin_metadata(text):
        return text
    block = _service_block(text, "jellyfin")
    if not block:
        raise ValueError("Jellyfin is not in Starboard's Compose file")
    lines = text.split("\n")
    at = next((i for i in range(block[0], block[1]) if lines[i] == "    volumes:"), None)
    if at is None:
        raise ValueError("Jellyfin's part of the Compose file has no volumes list Starboard can add to")
    end = at + 1
    while end < block[1] and lines[end].startswith("      - "):
        end += 1
    lines.insert(end, f"      - {_yaml_value(JELLYFIN_METADATA)}")
    return "\n".join(lines)


def write(data_dir, built):
    path = folder(data_dir)
    os.makedirs(path, mode=0o700, exist_ok=True)
    try:
        with open(os.path.join(path, ".env"), encoding="utf-8") as f:
            built = {**built, "env": keep_made_up(built["env"], f.read(), built.get("env_shown", {}))}
    except OSError:
        pass
    if re.search(r"(?m)^  noip-duc:", built["compose"]):
        from . import noip
        noip.ensure_file(data_dir)  # Compose needs the file to exist; the updater waits for a DDNS key
    built = {**built, "compose": with_plugin_ports(built["compose"], plugin_vpn_ports(data_dir))[0]}  # plug-ins' ports stay
    try:  # Jellyfin's /metadata stays as it was until its metadata is moved (DASH-431)
        with open(os.path.join(path, "compose.yaml"), encoding="utf-8") as f:
            built = {**built, "compose": metadata_as_before(f.read(), built["compose"])}
    except OSError:
        pass
    for name, text, mode in (("compose.yaml", built["compose"], 0o644), (".env", built["env"], 0o600)):
        target = os.path.join(path, name)
        if os.path.exists(target):
            os.replace(target, target + f".before-{time.strftime('%Y%m%d-%H%M%S')}")  # the old one is kept
            keep_recent_copies(target)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
        with os.fdopen(fd, "w") as f:
            f.write(text)
    # Every folder the apps use, for the installer to make before they start (Reelix needs its library folders to exist).
    with open(os.path.join(path, "folders.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(built.get("folders", [])) + "\n")
    # First settings files, for the installer to put in an app's settings folder when that app has none yet.
    seed = os.path.join(path, "seed")
    key = next((l.split("=", 1)[1].strip().strip("'\"") for l in built["env"].splitlines() if l.startswith("SABNZBD_API_KEY=")), "")
    if key and re.fullmatch(r"[0-9a-f]{32}", key):
        os.makedirs(os.path.join(seed, "sabnzbd"), mode=0o700, exist_ok=True)
        with os.fdopen(os.open(os.path.join(seed, "sabnzbd", "sabnzbd.ini"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(sabnzbd_seed(key))
    key = next((l.split("=", 1)[1].strip().strip("'\"") for l in built["env"].splitlines() if l.startswith("BAZARR_API_KEY=")), "")
    if key and re.fullmatch(r"[0-9a-f]{32}", key):
        # Bazarr keeps its settings in config/config.yaml: "__" in a seed's name is a folder (install.sh, sa_seed).
        os.makedirs(os.path.join(seed, "bazarr"), mode=0o700, exist_ok=True)
        with os.fdopen(os.open(os.path.join(seed, "bazarr", "config__config.yaml"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(bazarr_seed(key))
    pw = next((l.split("=", 1)[1].strip().strip("'\"") for l in built["env"].splitlines() if l.startswith("QBITTORRENT_PASS=")), "")
    if pw and re.fullmatch(r"[A-Za-z0-9_-]{16,64}", pw):
        # linuxserver's qBittorrent keeps its settings in /config/qBittorrent/qBittorrent.conf.
        os.makedirs(os.path.join(seed, "qbittorrent"), mode=0o700, exist_ok=True)
        with os.fdopen(os.open(os.path.join(seed, "qbittorrent", "qBittorrent__qBittorrent.conf"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(qbittorrent_seed(pw))
    hooks = os.path.join(path, "starboard-before-update")
    for key, script in (built.get("hooks") or {}).items():
        os.makedirs(hooks, mode=0o700, exist_ok=True)
        target = os.path.join(hooks, f"{key}.sh")
        if not os.path.exists(target):  # one you changed is kept
            with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o700), "w") as f:
                f.write(script)
    return path


def host_folder(data_dir):
    """Where data/stack is on the computer itself: from Starboard's own container (Docker sees host paths)."""
    if not containers.available():
        return None
    try:
        # Its own container first (Docker names the host after the container's id), so a second Starboard on the same
        # computer, such as a test one, never finds the other's folder.
        me = os.environ.get("HOSTNAME", "")
        if re.match(r"^[0-9a-f]{12,64}$", me):
            try:
                own = containers.docker("GET", f"/containers/{me}/json")
                for m in own.get("Mounts") or []:
                    if m.get("Destination") == data_dir.rstrip("/") and _SAFE_PATH.match(m.get("Source", "")):
                        return m["Source"] + "/stack"
            except containers.DockerError:
                pass
        for c in containers.docker("GET", "/containers/json"):
            if (c.get("Labels") or {}).get("com.docker.compose.service") != "starboard":
                continue
            for m in c.get("Mounts") or []:
                if m.get("Destination") == data_dir.rstrip("/") and _SAFE_PATH.match(m.get("Source", "")):
                    return m["Source"] + "/stack"
    except containers.DockerError:
        return None
    return None if os.path.exists("/.dockerenv") else os.path.abspath(folder(data_dir))


def chosen_keys(data_dir):
    """The apps in data/stack/compose.yaml, by their container names (which are the catalogue's keys)."""
    try:
        with open(os.path.join(folder(data_dir), "compose.yaml"), encoding="utf-8") as f:
            return re.findall(r"^    container_name: ([A-Za-z0-9._-]+)$", f.read(), re.M)
    except OSError:
        return []


def chosen_groups(data_dir):
    """The kinds of media the installed apps look after (films, series, books and so on), from compose.yaml."""
    return sorted({g for k in chosen_keys(data_dir) if k in APPS for g in APPS[k].get("groups", [])})


def choice_image(choice):
    """The Reelix image a choice installs: the full version's for reelix_edition "full"."""
    return (REELIX_FULL_IMAGES[0] if REELIX_FULL_IMAGES else "ghcr.io/themightytrex/reelix:full") if choice.get("reelix_edition") == "full" \
        else APPS["reelix"]["image"]


def note_reelix(data_dir, choice, built):
    """When the stack has Reelix, notes what its set-up needs (server.reelix_after_start, reelix_setup): its address
    with the port it was given, what was chosen, and how qBittorrent is reached. The installer adds the one-time
    set-up token and qBittorrent's first password once they have started. Removed when Reelix is not in the stack."""
    target = os.path.join(folder(data_dir), "reelix-setup.json")
    apps = set(choice.get("apps") or [])
    if "reelix" not in apps:
        try:
            os.remove(target)
        except FileNotFoundError:
            pass
        return
    port = re.search(r'"(\d+):7700"', built["compose"])
    vpn = "gluetun" in apps
    info = {"url": f"http://127.0.0.1:{port.group(1) if port else 7700}",
            "groups": [g for g in (choice.get("groups") or APPS["reelix"]["groups"]) if g in APPS["reelix"]["groups"]],
            "qbittorrent_host": "gluetun" if vpn and "qbittorrent" in apps else "qbittorrent",
            "sabnzbd": "sabnzbd" in apps,
            "usenet": next((k for k in USENET_APPS if k in apps), None),
            "usenet_host": ("gluetun" if vpn else next((k for k in USENET_APPS if k in apps), "nzbget")),
            "vpn": vpn, "edition": edition_of(choice_image(choice)) if "reelix" in apps else None,
            "slskd_host": ("gluetun" if vpn else "slskd") if "slskd" in apps else None}
    from . import reelix_sites
    sites = reelix_sites.clean_choice(choice.get("sites"))  # chosen in either set-up; added once Reelix runs
    if sites["builtin"] or sites["own"]:
        info["sites"] = sites
    from . import setup_answers
    tmdb = setup_answers.clean_tmdb(choice.get("tmdb"))  # DASH-178: written into Reelix once it runs
    if tmdb:
        info["tmdb"] = tmdb
    info["language"] = setup_answers.clean_language(choice.get("language", "English"))  # DASH-189
    fd = os.open(target + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(info, f)
    os.replace(target + ".new", target)


def want_adopted(data_dir, keys, until):
    """Keeps the apps still to add to Starboard (server.adopt_started_apps), or none."""
    target = os.path.join(folder(data_dir), "adopt.json")
    if not keys:
        try:
            os.remove(target)
        except FileNotFoundError:
            pass
        return
    os.makedirs(folder(data_dir), mode=0o700, exist_ok=True)
    with open(target + ".new", "w", encoding="utf-8") as f:
        json.dump({"keys": list(keys), "until": until}, f)
    os.replace(target + ".new", target)


def adopting(data_dir):
    """(keys, until) for the apps still to add, or None when there are none or the time is up."""
    try:
        with open(os.path.join(folder(data_dir), "adopt.json"), encoding="utf-8") as f:
            data = json.load(f)
        keys = [k for k in data.get("keys", []) if isinstance(k, str)]
        until = float(data.get("until", 0))
    except (OSError, ValueError, TypeError, AttributeError):
        return None
    return (keys, until) if keys and until > time.time() else None


STARTING_FOR = 900  # seconds after apps are started in which an app that does not answer is "still starting"


def seconds_since_start(data_dir):
    """Seconds since Starboard, the Run first window or the installer last started the apps, or None when unknown:
    the start job's own time, else when data/stack/adopt.json was written (the terminal set-up)."""
    times = [_job["started"]] if _job.get("started") else []
    try:
        times.append(os.path.getmtime(os.path.join(folder(data_dir), "adopt.json")))
    except OSError:
        pass
    return time.time() - max(times) if times else None


def job(data_dir=None):
    with _lock:
        if _job.get("via") and not _job.get("finished"):
            _starter_result(_job)
        out = {k: v for k, v in _job.items() if k not in ("via", "request")}
    # How far it has got, from Docker itself ("5 of 12 installed", then "12 of 12 running"): the helper's own output
    # only arrives at the end. Left out when Docker cannot be asked (the Run first window starts the apps then).
    if data_dir and out.get("started"):
        counts = progress(data_dir)
        if counts:
            out["progress"] = counts
    return out


def _services(data_dir):
    """(name, image) for each app in data/stack/compose.yaml that starts now: not the "later" ones."""
    try:
        with open(os.path.join(folder(data_dir), "compose.yaml"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    found, inside = [], False
    for line in text.splitlines():
        if re.match(r"^\S", line):
            inside = line.startswith("services:")
            continue
        if not inside:
            continue
        m = re.match(r"^  ([\w.-]+):\s*$", line)
        if m:
            found.append({"name": m.group(1), "image": "", "later": False})
        elif found and (m := re.match(r"^    image:\s*(\S+)", line)):
            found[-1]["image"] = m.group(1).strip("'\"")
        elif found and line.startswith("    profiles:") and "later" in line:
            found[-1]["later"] = True
    return [(f["name"], f["image"]) for f in found if f["image"] and not f["later"]]


def _tagged(image):
    """An image name as Docker lists it: with :latest when it has no tag."""
    return image if "@" in image or ":" in image.rsplit("/", 1)[-1] else image + ":latest"


def progress(data_dir):
    """{total, installed, running} for the apps being started, or None when Docker cannot be asked."""
    services = _services(data_dir)
    if not services:
        return None
    try:
        images = containers.docker("GET", "/images/json", timeout=5)
        query = containers.urllib.parse.quote(json.dumps({"label": [f"com.docker.compose.project={PROJECT}"], "status": ["running"]}))
        running = containers.docker("GET", f"/containers/json?filters={query}", timeout=5)
    except (containers.DockerError, OSError):
        return None
    have = set()
    for img in images or []:
        have.update(img.get("RepoTags") or [])
        have.update(img.get("RepoDigests") or [])
    up = {(c.get("Labels") or {}).get("com.docker.compose.service") for c in running or []}
    return {"total": len(services),
            "installed": sum(_tagged(i) in have or any(d.endswith(i.split("@", 1)[-1]) for d in have if "@" in i) for _, i in services),
            "running": sum(n in up for n, _ in services)}


# Without Docker access, the Run first window can start the apps (run-first.sh, starter): Starboard leaves a request
# in data/stack and reads the result the window leaves next to it. data/starter, touched every few seconds by that
# window, says it is open.
STARTER_FRESH = 15  # seconds


def starter_waiting(data_dir):
    try:
        return time.time() - os.path.getmtime(os.path.join(data_dir, "starter")) < STARTER_FRESH
    except OSError:
        return False


def start_via_starter(data_dir):
    with _lock:
        if _job and not _job.get("finished"):
            raise ValueError("The apps are already starting")
        request = f"{time.time():.3f}"
        path = folder(data_dir)
        for name in ("start-result.json",):
            try:
                os.remove(os.path.join(path, name))
            except FileNotFoundError:
                pass
        target = os.path.join(path, "start-request")
        with open(target + ".new", "w", encoding="utf-8") as f:
            f.write(request)
        os.replace(target + ".new", target)
        _job.clear()
        _job.update(started=time.time(), finished=False, ok=None, log="", via=path, request=request)
    return job()


def _starter_result(j):
    """Called with _lock held: the window's result, or a problem when the window closed before it answered."""
    try:
        with open(os.path.join(j["via"], "start-result.json"), encoding="utf-8") as f:
            result = json.load(f)
    except (OSError, ValueError):
        result = None
    if isinstance(result, dict) and result.get("request") == j["request"]:
        j.update(ok=bool(result.get("ok")), log=str(result.get("log", ""))[-6000:], finished=True, ended=time.time())
    elif not starter_waiting(os.path.dirname(j["via"])) and time.time() - j["started"] > STARTER_FRESH:
        j.update(ok=False, finished=True, ended=time.time(),
                 log="The Run first window closed before the apps started. Run ./install.sh --start-apps in the Starboard folder.")


def ffmpeg_wrap_text():
    with open(FFMPEG_WRAP, encoding="utf-8") as f:
        return f.read()


def ffmpeg_wrap_script(cfg, puid, pgid):
    """Shell for the helper: when compose.yaml points Jellyfin at the Live TV wrapper, writes it into Jellyfin's
    settings folder (replacing an older copy, as it is Starboard's file, not a setting), with ffprobe as a link."""
    q = containers._quote
    wrap = f"{cfg}/jellyfin/ffmpeg-wrap"
    data = base64.b64encode(ffmpeg_wrap_text().encode()).decode()
    return (f"if grep -q {q('FFMPEG_PATH: ' + _yaml_value(FFMPEG_PATH))} compose.yaml; then "
            f"mkdir -p {q(wrap)} && echo {data} | base64 -d > {q(wrap + '/ffmpeg')} && chmod 755 {q(wrap + '/ffmpeg')} "
            f"&& ln -sfn ffmpeg {q(wrap + '/ffprobe')} && chown -h {puid}:{pgid} {q(cfg + '/jellyfin')} {q(wrap)} "
            f"{q(wrap + '/ffmpeg')} {q(wrap + '/ffprobe')}; fi")


def start(host_stack, built_env):
    """Makes the folders (owned by PUID:PGID) and runs `docker compose up -d`, in a short-lived helper."""
    env = dict(line.split("=", 1) for line in built_env.splitlines() if "=" in line and not line.startswith("#"))
    for k in ("CONFIG_DIR", "DATA_DIR"):
        clean_folder(env.get(k, "").strip("'"), "folder")
    with _lock:
        if _job and not _job.get("finished"):
            raise ValueError("The apps are already starting")
        _job.clear()
        _job.update(started=time.time(), finished=False, ok=None, log="")
    threading.Thread(target=_start, args=(host_stack, env), name="stack", daemon=True).start()
    return job()


def seed_script(cfg, data, puid, pgid):
    """The browser's start does what the installer's sa_seed and folders do: every folder in folders.txt that is
    inside the settings or media folder, then each first settings file (seed/<app>/<file>, "__" a folder) in the
    app's settings folder only when it has none yet, so your own settings are never replaced. Run in the helper,
    in data/stack."""
    q = containers._quote
    return (f"if [ -f folders.txt ]; then while IFS= read -r d; do case \"$d\" in {q(cfg)}/*|{q(data)}/*) "
            f"case \"$d\" in *..*) ;; *) [ -d \"$d\" ] || {{ mkdir -p \"$d\" && chown {puid}:{pgid} \"$d\"; }} ;; esac ;; esac; done < folders.txt; fi; "
            f"for s in seed/*/*; do [ -f \"$s\" ] || continue; a=\"$(basename \"$(dirname \"$s\")\")\"; "
            f"n=\"$(basename \"$s\" | sed 's#__#/#g')\"; case \"$a/$n\" in *..*) continue ;; esac; "
            f"t={q(cfg)}/\"$a/$n\"; [ -e \"$t\" ] && continue; mkdir -p \"$(dirname \"$t\")\" && cp \"$s\" \"$t\" && chmod 600 \"$t\" "
            f"&& chown {puid}:{pgid} {q(cfg)}/\"$a\" \"$(dirname \"$t\")\" \"$t\"; done; true")


def _start(host_stack, env):
    q = containers._quote
    cfg, data = env["CONFIG_DIR"].strip("'"), env["DATA_DIR"].strip("'")
    script = " && ".join([
        f"mkdir -p {q(cfg)} {q(data)}",
        f"chown {int(env['PUID'])}:{int(env['PGID'])} {q(cfg)} {q(data)}",
        ffmpeg_wrap_script(cfg, int(env["PUID"]), int(env["PGID"])),
        # DASH-431: Jellyfin's metadata folder, made and owned by PUID before Docker would make it as root
        f"{{ grep -q {q('jellyfin-metadata:/metadata')} compose.yaml && mkdir -p {q(cfg + '/jellyfin-metadata')} "
        f"&& chown {int(env['PUID'])}:{int(env['PGID'])} {q(cfg + '/jellyfin-metadata')} || true; }}",
        seed_script(cfg, data, int(env["PUID"]), int(env["PGID"])),
        f"docker compose -p {PROJECT} --env-file .env -f compose.yaml pull 2>&1 | tail -n 20",
        # --remove-orphans: an app taken out of compose.yaml (a smaller install, NZBGet in place of SABnzbd) stops and
        # goes; its settings folder stays.
        f"docker compose -p {PROJECT} --env-file .env -f compose.yaml up -d --remove-orphans 2>&1",
        # Not a database's folder (jellystat-db, storyarr-db): the database owns it, and changing it while the
        # database sets itself up leaves it unfinished ("no pg_hba.conf entry for host").
        f"for d in {q(cfg)}/* {q(data)}/media {q(data)}/downloads; do case \"$d\" in *-db) continue ;; esac; "
        f"[ -d \"$d\" ] && chown {int(env['PUID'])}:{int(env['PGID'])} \"$d\"; done; true",
    ])
    try:
        code, text = containers._helper(host_stack, script, extra_binds=[f"{cfg}:{cfg}", f"{data}:{data}"])
        with _lock:
            _job.update(ok=code == 0, log=text[-6000:])
    except containers.DockerError as e:
        with _lock:
            _job.update(ok=False, log=str(e))
    finally:
        with _lock:
            _job.update(finished=True, ended=time.time())

def plugin_vpn_ports(data_dir):
    """Ports of plug-in containers on the VPN that ask to be reached from the home network (publish, plug-in API 1.8):
    they go on Gluetun, as the VPN apps' own ports do. Only active plug-ins count."""
    import json as _json
    out, root = [], os.path.join(data_dir, "plugins")
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return out
    for pid in names:
        try:
            with open(os.path.join(root, pid, "manifest.json"), encoding="utf-8") as f:
                m = _json.load(f)
            with open(os.path.join(root, pid, "state.json"), encoding="utf-8") as f:
                state = (_json.load(f) or {}).get("state")
        except (OSError, ValueError):
            continue
        if state != "enabled":
            continue
        for c in m.get("containers") or []:
            if isinstance(c, dict) and c.get("publish") is True and c.get("network") == "vpn" and isinstance(c.get("port"), int):
                out.append(f"{c['port']}:{c['port']}")
    return sorted(set(out))


def with_plugin_ports(compose, ports):
    """The Compose text with each of `ports` on Gluetun (added once; nothing else changes). Returns (text, changed)."""
    lines = compose.split("\n")
    try:
        i = lines.index("  gluetun:") + 1
    except ValueError:
        return compose, False
    end = i
    while end < len(lines) and (lines[end].startswith("    ") or not lines[end].strip()):
        end += 1
    block = lines[i:end]
    have = set(re.findall(r'- "?(\d+:\d+)"?', "\n".join(block)))
    missing = [p for p in ports if p not in have]
    if not missing:
        return compose, False
    at = next((j for j, l in enumerate(block) if l.startswith("    ports:")), None)
    new = [f"      - {_yaml_value(p)}  # a plug-in's port on the home network" for p in missing]
    if at is None:
        block = block + ["    ports:  # apps that go through the VPN are reached on Gluetun's ports"] + new
    else:
        k = at + 1
        while k < len(block) and block[k].startswith("      - "):
            k += 1
        block = block[:k] + new + block[k:]
    return "\n".join(lines[:i] + block + lines[end:]), True


def publish_plugin_ports(data_dir, helper=None):
    """Puts the active plug-ins' published ports on Gluetun in the apps' Compose file and restarts Gluetun when that
    changed. Returns True when it changed anything."""
    path = os.path.join(folder(data_dir), "compose.yaml")
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False
    text, changed = with_plugin_ports(text, plugin_vpn_ports(data_dir))
    if not changed:
        return False
    os.replace(path, path + f".before-{time.strftime('%Y%m%d-%H%M%S')}")
    keep_recent_copies(path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    from . import containers
    try:
        g = next((c for c in containers.containers() if c["name"] == "gluetun"), None)
        if g and g["folder"] and g["files"]:  # Gluetun again with the new ports; the apps on it are started again too
            run = helper or containers._helper
            run(g["folder"], f"docker compose -p {containers._quote(g['project'])} "
                + " ".join(f"-f {containers._quote(f)}" for f in g["files"]) + " up -d gluetun 2>&1")
            time.sleep(5)
            containers.rejoin()
    except containers.DockerError:
        pass  # the file is right; Gluetun takes the port when it next starts
    return True
