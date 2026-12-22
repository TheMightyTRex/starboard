"""Container updates: which image each app runs, whether its registry has a newer one, and updating it.

Optional. It works only when the Docker socket is mounted into Starboard (STARBOARD_DOCKER, default
/var/run/docker.sock), which the installer asks about. Access to the socket is full control of Docker.

- apps(services): every app on the Apps page, in the same order, with the container it runs in. The container is
  the one the app names in Settings, or else one whose name or Compose service matches the app's ID or name.
- check(): asks each image's registry whether its tag now points at a newer build, and reads that build's
  version label. Only a few small JSON documents are downloaded. An image pinned to a version (such as v1.4.2)
  is offered the newest higher stable version instead.
- update(ids): pulls each new image, then runs `docker compose up -d` for its Compose project in a short-lived
  docker:cli container, so anything that depends on it is recreated too. For a pinned image, the Compose file is
  copied and its tag changed first. If the project folder has `starboard-before-update/<service>.sh`, that
  runs first (a database backup, for example); if it fails, nothing changes.
"""

import http.client
import json
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

# docker:27-cli, pinned to one exact build: it gets the Docker socket, so a changed tag must not change what runs.
HELPER_IMAGE = "docker@sha256:851f91d241214e7c6db86513b270d58776379aacc5eb9c4a87e5b47115e3065c"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
PINNED = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)([-+.].+)?$")  # a version tag, or a test build such as v0.4.9-dev.6
ACCEPT = ", ".join(["application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json",
                    "application/vnd.docker.distribution.manifest.v2+json", "application/vnd.oci.image.manifest.v1+json"])

_lock = threading.Lock()
_state = {"check": {}, "checked_at": None, "job": None, "restored": False, "loaded": False}
_tokens = {}
# A LinuxServer.io tag: <branch>-<version>-ls<build>, such as libtorrentv1-5.3.0_v1.2.20-ls138, or <version>-ls<build>
# (v1.6.2-ls373) when the image has no branches. The branch is a lower-case word before a version that starts with a digit.
LS_TAG = re.compile(r"^(?:([a-z][a-z0-9]*)-)?(v?\d[^\s]*?)-ls(\d+)$")
CHECK_FILE = "app-check.json"  # the last look at the apps' registries, so a restart does not forget it (DASH-548)
BUSY_WORDS = "The registry is busy, try again"
data_dir = None  # set once by the server (use_data_dir); the tests that never set it keep the look in memory only
_sleep = time.sleep


class DockerError(Exception):
    pass


class RegistryBusy(DockerError):
    """A registry answered 429 twice (DASH-548). Its words are for the owner as they are."""


class ImageMissing(DockerError):
    """An image Starboard runs itself is not on this computer and could not be downloaded (DASH-438). Its words are
    for the owner as they are."""


def socket_path():
    return os.environ.get("STARBOARD_DOCKER", "/var/run/docker.sock")


def available():
    path = socket_path()
    return os.path.exists(path) and os.access(path, os.R_OK | os.W_OK)


# Docker Engine API over the unix socket ------------------------------------------

class _UnixConnection(http.client.HTTPConnection):
    def __init__(self, timeout=900):
        super().__init__("localhost", timeout=timeout)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(socket_path())


DOCKER_READ_LIMIT = 64 * 1024 * 1024  # an answer bigger than this is refused, not read into memory


def docker(method, path, body=None, raw=False, timeout=30, limit=DOCKER_READ_LIMIT):
    c = _UnixConnection(timeout)
    try:
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={"Content-Type": "application/json"} if body is not None else {})
        r = c.getresponse()
        data = r.read(limit + 1)
        if len(data) > limit:
            raise DockerError("Docker's answer was too big to read")
    except OSError as e:
        raise DockerError(f"Cannot reach Docker: {e}") from None
    finally:
        c.close()
    if r.status >= 400:
        raise DockerError(f"Docker answered {r.status}: {data[:200].decode('utf-8', 'replace')}")
    if raw:
        return data
    return json.loads(data) if data else None


def put_file(container_name, path, data, mode=0o644):
    """Writes one small file into a container (Docker's archive upload), keeping the owner of the folder it goes in.
    Used once, to give Tdarr the API key Starboard keeps (DASH-306)."""
    import io
    import os
    import tarfile
    env = dict(e.split("=", 1) for e in ((docker("GET", f"/containers/{container_name}/json") or {}).get("Config") or {}).get("Env") or [] if "=" in e)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        info = tarfile.TarInfo(os.path.basename(path))
        info.size, info.mode = len(data), mode
        # The app's own user (PUID and PGID, as LinuxServer and Tdarr images use), so it can still change the file
        info.uid = int(env.get("PUID", "1000")) if str(env.get("PUID", "1000")).isdigit() else 1000
        info.gid = int(env.get("PGID", "1000")) if str(env.get("PGID", "1000")).isdigit() else 1000
        tar.addfile(info, io.BytesIO(data))
    c = _UnixConnection(60)
    try:
        c.request("PUT", f"/containers/{container_name}/archive?path={urllib.parse.quote(os.path.dirname(path))}", body=buf.getvalue(),
                  headers={"Content-Type": "application/x-tar"})
        r = c.getresponse()
        r.read()
    except OSError as e:
        raise DockerError(f"Cannot reach Docker: {e}") from None
    finally:
        c.close()
    if r.status >= 400:
        raise DockerError(f"Docker answered {r.status}")


def put_archive(container, dest, files, uid, gid):
    """Writes small files into a container, created or stopped ones too (Docker's archive upload): files maps a path
    relative to dest to (bytes, mode); the folders on the way are made, all owned by uid:gid. Janitorr's settings
    file (DASH-867), which holds keys, so it is written readable by Janitorr's own user only."""
    import io
    import tarfile
    buf = io.BytesIO()
    now = int(time.time())
    with tarfile.open(fileobj=buf, mode="w") as tar:
        made = set()
        for rel, (data, mode) in files.items():
            parts = rel.strip("/").split("/")
            for i in range(1, len(parts)):
                d = "/".join(parts[:i])
                if d not in made:
                    info = tarfile.TarInfo(d)
                    info.type, info.mode, info.uid, info.gid, info.mtime = tarfile.DIRTYPE, 0o750, uid, gid, now
                    tar.addfile(info)
                    made.add(d)
            info = tarfile.TarInfo("/".join(parts))
            info.size, info.mode, info.uid, info.gid, info.mtime = len(data), mode, uid, gid, now
            tar.addfile(info, io.BytesIO(data))
    c = _UnixConnection(60)
    try:
        c.request("PUT", f"/containers/{urllib.parse.quote(container, safe='')}/archive?path={urllib.parse.quote(dest)}",
                  body=buf.getvalue(), headers={"Content-Type": "application/x-tar"})
        r = c.getresponse()
        r.read()
    except OSError as e:
        raise DockerError(f"Cannot reach Docker: {e}") from None
    finally:
        c.close()
    if r.status >= 400:
        raise DockerError(f"Docker answered {r.status}")


def get_file(container, path, limit=1024 * 1024):
    """One small file out of a container (running or not), as bytes; None when it is not there."""
    import io
    import tarfile
    try:
        raw = docker("GET", f"/containers/{urllib.parse.quote(container, safe='')}/archive?path={urllib.parse.quote(path)}",
                     raw=True, limit=limit + 64 * 1024)
    except DockerError as e:
        if "404" in str(e):
            return None
        raise
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        member = next((m for m in tar.getmembers() if m.isfile()), None)
        if member is None or member.size > limit:
            return None
        return tar.extractfile(member).read()


def docker_to_file(path, dest, limit=2 * 1024 ** 3, timeout=120):
    """A GET whose answer goes straight to a file, 1 MB at a time, so a large one (an app's database) never sits in
    memory. Refused past `limit` bytes; the file is removed then."""
    c = _UnixConnection(timeout)
    try:
        c.request("GET", path)
        r = c.getresponse()
        if r.status >= 400:
            raise DockerError(f"Docker answered {r.status}: {r.read(200).decode('utf-8', 'replace')}")
        total = 0
        with open(dest, "wb") as f:
            while True:
                chunk = r.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > limit:
                    raise DockerError("Docker's answer was too big to copy")
                f.write(chunk)
    except OSError as e:
        raise DockerError(f"Cannot reach Docker: {e}") from None
    except DockerError:
        try:
            os.remove(dest)
        except OSError:
            pass
        raise
    finally:
        c.close()


def _label_version(labels):
    m = re.search(r"version:-\s*(\S+)", labels.get("build_version", ""))  # linuxserver.io images
    if m:
        return m.group(1)
    for k in ("org.opencontainers.image.version", "version", "org.label-schema.version"):
        if labels.get(k):
            return labels[k]
    return ""


def version_of(labels, env=None):
    v = _label_version(labels or {})
    if v and not re.search(r"python|alpine|debian|ubuntu", v, re.I):  # base-image labels say nothing about the app
        return v
    for e in env or []:
        k, _, val = e.partition("=")
        if k in ("APP_VERSION", "NGINX_VERSION", "PG_VERSION", "VERSION") and val:
            return val
    return ""


# What Docker says of each image, by image ID: the Apps and Updates pages asked Docker about every container's image
# on each visit, one request each (optimisation review, 16 November 2026). An image ID is the hash of the image's
# settings, so its labels, environment and date never change; only its registry digests can (a pull of the same
# image under another name), so the update check reads them fresh (fresh=True). Kept only for images in use.
_images = {}


def _image(image_id, fresh=False):
    hit = None if fresh else _images.get(image_id)
    if hit is None:
        try:
            hit = docker("GET", f"/images/{urllib.parse.quote(image_id, safe='')}/json")
        except DockerError:
            return {}  # asked again next time
        _images[image_id] = hit = {"Config": {k: (hit.get("Config") or {}).get(k) for k in ("Labels", "Env")},
                                   "Created": hit.get("Created"), "RepoDigests": hit.get("RepoDigests")}
    return hit


def containers(light=False, fresh=False):
    """Every container. light=True: names and IDs only, with no request per image (for Monitor's names). fresh=True:
    each image's registry digests read from Docker again, for the update check."""
    out = []
    listed = docker("GET", "/containers/json?all=1")
    if light:
        return [{"id": c["Id"], "name": c["Names"][0].lstrip("/")} for c in listed]
    for gone in set(_images) - {c.get("ImageID") for c in listed}:
        _images.pop(gone, None)
    for c in listed:
        labels = c.get("Labels") or {}
        image = c["Image"]
        if image.startswith("sha256:"):
            continue  # no tag to compare with
        ref = image if ":" in image.split("/")[-1] or "@" in image else image + ":latest"
        info = _image(c["ImageID"], fresh)
        conf = info.get("Config") or {}

        def own(key):
            # Labels can come from the image itself (Compose stamps the images it builds), so they are only trusted
            # after _compose checks every name, the folder and the files; a made-up label can then at most name a
            # Compose project already on this computer, never run a command.
            return labels.get(key, "")
        tag = parse_ref(ref)[2]
        version = version_of(conf.get("Labels"), conf.get("Env")) or (tag if tag != "latest" else "")
        out.append({
            "id": c["Id"], "name": c["Names"][0].lstrip("/"), "image": ref, "image_id": c["ImageID"],
            "state": c.get("State", ""), "status": c.get("Status", ""),
            "version": version, "created": (info.get("Created") or "")[:10],
            "digests": info.get("RepoDigests") or [],
            **_compose(own("com.docker.compose.service"), own("com.docker.compose.project"),
                       own("com.docker.compose.project.working_dir"), own("com.docker.compose.project.config_files")),
        })
    return out


def _compose(service, project, folder, files):
    """The Compose details Starboard may use, or blanks: every name strictly checked, the folder a real project
    folder (never /), and every Compose file inside it."""
    import posixpath
    blank = {"service": "", "project": "", "folder": "", "files": []}
    if not (NAME_RE.match(service or "") and NAME_RE.match(project or "")):
        return blank
    folder = folder or ""
    if not folder.startswith("/") or posixpath.normpath(folder) != folder or folder.count("/") < 2:
        return blank
    names = [f for f in (files or "").split(",") if f]
    for f in names:
        if posixpath.normpath(f) != f or not f.startswith(folder + "/") or not f.endswith((".yml", ".yaml")) or "'" in f:
            return blank
    return {"service": service, "project": project, "folder": folder, "files": names}


def _simple(text):
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def match(service, found):
    """The container an app runs in: the one named in its settings, or one whose name matches."""
    by_name = {c["name"]: c for c in found}
    if service.get("container"):
        return by_name.get(service["container"])
    wanted = {_simple(service["id"]), _simple(service["name"])}
    for c in found:
        if _simple(c["name"]) in wanted or (c["service"] and _simple(c["service"]) in wanted):
            return c
    return None


# Restart (owner, 12 November 2026) ------------------------------------------------------------------------


def demux(raw):
    """Docker's log and exec stream as text: an 8-byte header before each chunk."""
    if not isinstance(raw, (bytes, bytearray)):
        return ""
    chunks, i = [], 0
    while i + 8 <= len(raw):
        n = int.from_bytes(raw[i + 4:i + 8], "big")
        chunks.append(raw[i + 8:i + 8 + n])
        i += 8 + n
    return b"".join(chunks).decode("utf-8", "replace")


_PLACE = re.compile(r"\[ip getter\] Public IP address is \S+ \(([^)]*?)(?: - source:[^)]*)?\)")
_where = {"at": 0.0, "key": None, "value": None}


def vpn_place(name="gluetun", now=None):
    """{country, region, city} that Gluetun wrote in its own log when it last found its public address ("Public IP
    address is ... (Netherlands, North Holland, Amsterdam ...)"), for a Gluetun whose control port Starboard cannot
    ask (DASH-678: the dashboard card was blank for such a one). Only the place is kept, never the address. Read at
    most once a minute, and only the end of the log. {} when there is none."""
    now = time.time() if now is None else now
    if _where["key"] == name and now - _where["at"] < 60:
        return _where["value"]
    place = {}
    try:
        raw = docker("GET", f"/containers/{urllib.parse.quote(name, safe='')}/logs?stdout=1&stderr=1&tail=400", raw=True, timeout=5)
        found = _PLACE.findall(demux(raw))
        if found:
            parts = [p.strip() for p in found[-1].split(",") if p.strip()]
            if len(parts) >= 3:
                place = {"country": parts[0], "region": parts[1], "city": parts[2]}
            elif len(parts) == 2:
                place = {"country": parts[0], "city": parts[1]}
            elif parts:
                place = {"country": parts[0]}
    except (DockerError, OSError):
        return {}
    _where.update(at=now, key=name, value=place)
    return place


def vpn_from_container(name="gluetun"):
    """The VPN's state read from its container, for a Gluetun that Starboard has no connection entry for (one kept
    from an earlier set-up, whose control port is not open; found on the owner's server, 22 November 2026). Gluetun's
    own health check says whether the tunnel is up. None when there is no such container or Docker cannot be asked.
    `state` is connected, connecting or disconnected, and the place comes from Gluetun's log (DASH-678)."""
    try:
        state = ((docker("GET", f"/containers/{name}/json", timeout=5) or {}).get("State")) or {}
    except DockerError:
        return None
    health = (state.get("Health") or {}).get("Status", "")
    running = bool(state.get("Running")) and health in ("healthy", "")
    word = ("connecting" if state.get("Restarting") or (state.get("Running") and health == "starting")
            else "connected" if running else "disconnected")
    out = {"name": "Gluetun", "running": running, "status": health or state.get("Status", ""), "from": "container", "state": word}
    if running:
        out.update(vpn_place(name))
    return out


def exec_output(name, command, timeout=60):
    """Runs a command in a running container and returns its output as text. Raises DockerError."""
    made = docker("POST", f"/containers/{urllib.parse.quote(name, safe='')}/exec",
                  {"Cmd": list(command), "AttachStdout": True, "AttachStderr": False, "Tty": False}, timeout=10)
    raw = docker("POST", f"/exec/{made['Id']}/start", {"Detach": False, "Tty": False}, raw=True, timeout=timeout, limit=8 * 1024 * 1024)
    return demux(raw)


def restart(name, wait=20):
    """Restarts one container by name, giving it `wait` seconds to stop cleanly. Raises DockerError."""
    docker("POST", f"/containers/{urllib.parse.quote(name, safe='')}/restart?t={int(wait)}", timeout=wait + 60)


def stale_sharers():
    """Running containers that share another container's network (Gluetun's VPN) but started before it last did.
    Such a container keeps the network from before that restart, which has nothing in it: no addresses can be
    looked up and nothing can be reached (Bazarr and FlareSolverr, 12 November 2026)."""
    out = []
    listed = docker("GET", "/containers/json")
    started = {}

    def started_at(ref):
        if ref not in started:
            try:
                info = docker("GET", f"/containers/{urllib.parse.quote(ref, safe='')}/json")
                started[ref] = ((info.get("State") or {}).get("StartedAt") or "", info.get("Name", "").lstrip("/"))
            except DockerError:
                started[ref] = ("", "")
        return started[ref]
    for c in listed:
        mode = (c.get("HostConfig") or {}).get("NetworkMode") or ""
        if not mode.startswith("container:"):
            continue
        host_at, host_name = started_at(mode.split(":", 1)[1])
        own_at, _ = started_at(c["Id"])
        if not host_at:  # the container it shares no longer exists: Gluetun was made again, with a new ID (13 November 2026)
            labels = c.get("Labels") or {}
            out.append({"name": c["Names"][0].lstrip("/"), "shares": "", "gone": True,
                        **_compose(labels.get("com.docker.compose.service", ""), labels.get("com.docker.compose.project", ""),
                                   labels.get("com.docker.compose.project.working_dir", ""),
                                   labels.get("com.docker.compose.project.config_files", ""))})
        elif own_at and own_at < host_at:  # RFC 3339 times in UTC sort as text
            out.append({"name": c["Names"][0].lstrip("/"), "shares": host_name})
    return out


def rejoin():
    """Restarts each container that shares a network it lost (stale_sharers). Returns the names restarted."""
    done = []
    for c in stale_sharers():
        try:
            if c.get("gone"):
                # A restart keeps the old ID, so the container is made again by its Compose project (each project once).
                if c.get("folder") and c.get("files") and c["project"] not in {d.get("project") for d in done if isinstance(d, dict)}:
                    _helper(c["folder"], f"docker compose -p {_quote(c['project'])} "
                            + " ".join(f"-f {_quote(f)}" for f in c["files"]) + " up -d --force-recreate --no-deps "
                            + " ".join(_quote(x["service"]) for x in stale_sharers() if x.get("gone") and x.get("project") == c["project"] and x.get("service")) + " 2>&1")
                    done.append({"project": c["project"]})
                continue
            restart(c["name"])
            done.append(c["name"])
        except DockerError:
            pass
    return [d for d in done if isinstance(d, str)] + [f"{d['project']} (made again)" for d in done if isinstance(d, dict)]


def sharers(name):
    """Running containers that use `name`'s network, by name."""
    try:
        target = docker("GET", f"/containers/{urllib.parse.quote(name, safe='')}/json").get("Id", "")
    except DockerError:
        return []
    return [c["Names"][0].lstrip("/") for c in docker("GET", "/containers/json")
            if (c.get("HostConfig") or {}).get("NetworkMode") in (f"container:{target}", f"container:{name}")]


# Registries (OCI distribution API, anonymous pull tokens) ---------------------------

def parse_ref(ref):
    name, tag = ref.rsplit(":", 1) if ":" in ref.split("/")[-1] else (ref, "latest")
    parts = name.split("/")
    if len(parts) > 1 and ("." in parts[0] or ":" in parts[0] or parts[0] == "localhost"):
        return parts[0], "/".join(parts[1:]), tag
    return "registry-1.docker.io", name if "/" in name else f"library/{name}", tag


def _retry_after(e):
    """How long a 429 asks to wait, in seconds: its Retry-After (when it is a number), else 2; never more than 10."""
    try:
        wait = float(e.headers.get("Retry-After", "")) if e.headers else 2.0
    except (TypeError, ValueError):
        wait = 2.0
    return max(0.0, min(wait, 10.0))


def _registry(reg, repo, path, accept=ACCEPT):
    url = f"https://{reg}/v2/{repo}/{path}"
    signed_in = busy = False
    while True:
        headers = {"Accept": accept, "User-Agent": "Starboard"}
        if _tokens.get((reg, repo)):
            headers["Authorization"] = f"Bearer {_tokens[(reg, repo)]}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:  # a registry address Starboard builds, always https  # nosec B310
                return r.headers, r.read(4_000_000)
        except urllib.error.HTTPError as e:
            if e.code == 429:  # rate limited (lscr.io does this): one more try after a short pause, then say so
                if busy:
                    raise RegistryBusy(BUSY_WORDS) from None
                busy = True
                _sleep(_retry_after(e))
                continue
            if e.code != 401 or signed_in:
                raise
            signed_in = True
            params = dict(re.findall(r'(\w+)="([^"]*)"', e.headers.get("WWW-Authenticate", "")))
            if not params.get("realm", "").startswith("https://"):
                raise
            q = urllib.parse.urlencode({"service": params.get("service", ""), "scope": params.get("scope", f"repository:{repo}:pull")})
            try:
                with urllib.request.urlopen(f"{params['realm']}?{q}", timeout=20) as t:  # the realm is checked to start with https:// above  # nosec B310
                    j = json.load(t)
            except urllib.error.HTTPError as te:
                if te.code != 429:
                    raise
                if busy:
                    raise RegistryBusy(BUSY_WORDS) from None
                busy = True
                _sleep(_retry_after(te))
                signed_in = False
                continue
            _tokens[(reg, repo)] = j.get("token") or j.get("access_token")


def remote(ref):
    return remote_tag(*parse_ref(ref))


def remote_tag(reg, repo, tag):
    headers, body = _registry(reg, repo, f"manifests/{tag}")
    digest = headers.get("Docker-Content-Digest", "")
    manifest = json.loads(body)
    if "manifests" in manifest:  # one image per platform: read the linux/amd64 one
        pick = next((m for m in manifest["manifests"] if (m.get("platform") or {}).get("architecture") == "amd64"
                     and (m.get("platform") or {}).get("os") == "linux"), manifest["manifests"][0])
        _, body = _registry(reg, repo, f"manifests/{pick['digest']}", accept=pick.get("mediaType", ACCEPT))
        manifest = json.loads(body)
    version = ""
    config_digest = (manifest.get("config") or {}).get("digest")
    if config_digest:
        try:
            _, blob = _registry(reg, repo, f"blobs/{config_digest}", accept="*/*")
            conf = json.loads(blob).get("config") or {}
            version = version_of(conf.get("Labels"), conf.get("Env"))
        except (urllib.error.URLError, ValueError, DockerError):
            pass
    return {"digest": digest, "version": version}


def _numbers(text):
    return tuple(int(x) for x in re.findall(r"\d+", text))


def shown(tag):
    """What a tag is called on the page: a LinuxServer.io tag without its branch (5.3.0_v1.2.20-ls144 for
    libtorrentv1-5.3.0_v1.2.20-ls144); any other tag as it is."""
    m = LS_TAG.match(tag or "")
    return f"{m.group(2)}-ls{m.group(3)}" if m else tag


def _newer_linuxserver(reg, repo, tag, m):
    """For a LinuxServer.io build tag, the same branch's newest build, or None. The branch's own tag (libtorrentv1, or
    latest where the image has no branches) is asked for its version label: one small answer, where the tag list may
    not reach the newest tags (lscr.io returns the first 1,000 of thousands). The branch never changes, so a libtorrent
    v1 install is never offered the v2 build (DASH-547)."""
    branch, version, build = m.groups()
    try:
        label = remote_tag(reg, repo, branch or "latest")["version"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    found = LS_TAG.match(label or "")
    if not found or found.group(1):  # no label, or one that names another branch
        return None
    if (_numbers(found.group(2)), int(found.group(3))) <= (_numbers(version), int(build)):
        return None
    target = f"{branch}-{label}" if branch else label
    try:
        _registry(reg, repo, f"manifests/{target}")  # the build is really there to pull
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return target


def newer_pinned(ref):
    """For an image pinned to a version tag, the newest higher stable tag in its registry, or None. A test build
    (v0.4.9-dev.6) counts as older than its release, so v0.4.9 itself is offered too. A LinuxServer.io build tag
    (libtorrentv1-5.3.0_v1.2.20-ls138) is offered the newest build of its own branch."""
    reg, repo, tag = parse_ref(ref)
    ls = LS_TAG.match(tag)
    if ls:
        return _newer_linuxserver(reg, repo, tag, ls)
    now = PINNED.match(tag)
    if not now:
        return None
    current, test_build = tuple(int(x) for x in now.groups()[:3]), bool(now.group(4))
    _, body = _registry(reg, repo, "tags/list?n=1000", accept="application/json")
    best = None
    for name in json.loads(body).get("tags") or []:
        m = SEMVER.match(name)
        if m and name.startswith("v") == tag.startswith("v"):
            key = tuple(int(x) for x in m.groups())
            if (key > current or (test_build and key == current)) and (not best or key > best[0]):
                best = (key, name)
    return best[1] if best else None


def _major(v):
    m = re.match(r"v?(\d+)", v or "")
    return m.group(1) if m else None


def _pinned_answer(c, target):
    """What an image pinned to a tag shows when a newer tag is offered: the build as the page names it, and the whole
    tag to pull and write in the Compose file."""
    return {"latest": shown(target), "target_tag": target, "update": True, "unknown": False, "pinned": True,
            "big_change": _major(c["version"] or shown(parse_ref(c["image"])[2])) != _major(shown(target))}


def _check_one(c):
    try:
        r = remote(c["image"])
        local = {d.split("@", 1)[1] for d in c["digests"] if "@" in d}
        out = {"latest": r["version"], "update": bool(r["digest"] and local and r["digest"] not in local),
               "unknown": not local, "big_change": bool(_major(c["version"]) and _major(r["version"])
                                                        and _major(c["version"]) != _major(r["version"]))}
        target = newer_pinned(c["image"])
        if target:
            out = _pinned_answer(c, target)
        return out
    except RegistryBusy as e:
        return {"latest": "", "update": False, "unknown": True, "error": str(e)}
    except urllib.error.HTTPError as e:
        if e.code == 404:
            # A local or test build (v0.4.9-dev.6) is not in the registry, but a newer release may be.
            try:
                target = newer_pinned(c["image"])
            except RegistryBusy as busy:
                return {"latest": "", "update": False, "unknown": True, "error": str(busy)}
            except (urllib.error.URLError, OSError, ValueError, KeyError, DockerError):
                target = None
            if target:
                return _pinned_answer(c, target)
        message = ("This tag is not in its registry, so it may be a local or test build" if e.code == 404
                   else f"The registry answered with error {e.code}")
        return {"latest": "", "update": False, "unknown": True, "error": message}
    except (urllib.error.URLError, OSError, ValueError, KeyError, DockerError):
        return {"latest": "", "update": False, "unknown": True, "error": "Cannot reach the image's registry"}


# The page --------------------------------------------------------------------------

def use_data_dir(path):
    """Names the folder where the last look is kept (the server does this once, at start)."""
    global data_dir
    data_dir = path
    with _lock:
        _state.update(loaded=False)


def _file():
    return os.path.join(data_dir, CHECK_FILE) if data_dir else None


def _save():
    """Writes the last look to data/app-check.json: a small file, replaced whole (written aside, then renamed), so a
    stop half way never leaves half a file. A folder that cannot be written is not an error: the look stays in memory."""
    path = _file()
    if not path:
        return
    with _lock:
        body = {"version": 1, "checked_at": _state["checked_at"], "check": _state["check"]}
    try:
        tmp = f"{path}.{os.getpid()}.new"
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(body, f)
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError):
        pass


def _restore():
    """Reads the last look kept before a restart, once, and only while nothing has been looked at since the start. A
    missing file, one that does not parse, one from another layout and a time in the future are all left alone."""
    path = _file()
    with _lock:
        if _state["loaded"]:
            return
        _state["loaded"] = True
        if not path or _state["checked_at"]:
            return
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        at, results = saved["checked_at"], saved["check"]
        if saved.get("version") != 1 or isinstance(at, bool) or not isinstance(at, (int, float)) or at > time.time() + 300 \
                or not isinstance(results, dict):
            return
        results = {k: v for k, v in results.items() if isinstance(k, str) and isinstance(v, dict)}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return
    with _lock:
        if not _state["checked_at"]:
            _state.update(check=results, checked_at=float(at), restored=True)


def last_check():
    """When the apps' registries were last asked, and whether that was before the last restart: {at, restored}, or None."""
    _restore()
    with _lock:
        return {"at": _state["checked_at"], "restored": bool(_state["restored"])} if _state["checked_at"] else None


def updates_waiting():
    """How many apps the last check found an update for (the widget route, DASH-767). Asks nothing new."""
    _restore()
    with _lock:
        return sum(1 for r in _state["check"].values() if isinstance(r, dict) and r.get("update"))


def apps(services):
    """Every app on the Apps page with its container and what the last check found, in the Apps order."""
    _restore()
    found = containers()
    with _lock:
        checked = dict(_state["check"])
        job = json.loads(json.dumps(_state["job"])) if _state["job"] else None
    rows = []
    for s in services:
        if not s.get("enabled", True):
            continue
        c = match(s, found)
        if not c and s.get("icon") == "reelix" and not s.get("container"):
            continue  # Reelix's films, series, books and music run in Reelix's own container, listed once as Reelix
        row = {"id": s["id"], "name": s["name"], "group": s.get("group", ""), "background": bool(s.get("background")),
               "container": None}
        if c:
            row["container"] = {k: c[k] for k in ("name", "image", "state", "status", "version", "created", "service", "project")}
            row["container"]["compose"] = bool(c["folder"] and c["files"])
            row.update(checked.get(c["name"], {}))
        rows.append(row)
    return {"available": True, "items": rows, "checked_at": _state["checked_at"],
            "restored": bool(_state["checked_at"] and _state["restored"]), "job": job,
            "containers": sorted(c["name"] for c in found)}


def check(services):
    _images.clear()  # Look for updates: each image's registry digests read from Docker again
    found = {c["name"]: c for c in containers()}
    wanted = [match(s, found.values()) for s in services if s.get("enabled", True)]
    targets = {c["name"]: c for c in wanted if c}
    import concurrent.futures as cf  # loaded when needed, not at start (DASH-750)
    with cf.ThreadPoolExecutor(8) as pool:
        results = dict(zip(targets, pool.map(_check_one, targets.values())))
    with _lock:
        _state.update(check=results, checked_at=time.time(), restored=False, loaded=True)
    _save()
    return apps(services)


def _pull(ref, item):
    """Pulls through the Docker API, adding up each layer's bytes so the page can show a real percentage."""
    _, _, tag = parse_ref(ref)
    image = ref.rsplit(":", 1)[0] if ":" in ref.split("/")[-1] else ref
    c = _UnixConnection()
    try:
        c.request("POST", f"/images/create?fromImage={urllib.parse.quote(image)}&tag={urllib.parse.quote(tag)}")
        r = c.getresponse()
        if r.status >= 400:
            raise DockerError(f"Docker answered {r.status} to the download")
        layers, buf = {}, b""
        while chunk := r.read1(65536):
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("error"):
                    raise DockerError(ev["error"])
                lid, st, pd = ev.get("id"), ev.get("status", ""), ev.get("progressDetail") or {}
                if not lid or len(lid) != 12:
                    continue
                cur = layers.setdefault(lid, [0, 0, 0])  # downloaded, total, unpacked
                if st == "Downloading" and pd.get("total"):
                    cur[0], cur[1] = pd.get("current", 0), pd["total"]
                elif st in ("Download complete", "Verifying Checksum") and cur[1]:
                    cur[0] = cur[1]
                elif st == "Extracting" and pd.get("total"):
                    cur[1] = cur[1] or pd["total"]
                    cur[0], cur[2] = cur[1], pd.get("current", 0) / pd["total"]
                elif st in ("Pull complete", "Already exists"):
                    cur[2] = 1
                    cur[0] = cur[1] or cur[0]
                total = sum(x[1] for x in layers.values())
                got = sum(x[0] for x in layers.values())
                done = sum(x[2] for x in layers.values()) / max(1, len(layers))
                pct = (85 * got / total + 15 * done) if total else 100 * done  # 85% download, 15% unpack
                with _lock:
                    item.update(pct=round(min(99, pct), 1))
    finally:
        c.close()


def _quote(text):
    return "'" + text.replace("'", "'\\''") + "'"


def _bre(text):
    """A text as a basic regular expression for grep and sed (Alpine's are BusyBox's), escaping only what means
    something there. An image such as lscr.io/linuxserver/qbittorrent:libtorrentv1-5.3.0_v1.2.20-ls138 is all plain
    characters and dots."""
    return re.sub(r"([.\[\]*^$\\#])", r"\\\1", text)


def swap_image_steps(files, old, new, svc="", note="", stamp=""):
    """Shell steps that change `image: <old>` to `image: <new>` in each Compose file that names it. With `note` a copy
    of the file is kept first, beside it, as <file>.bak-<service>-<note>-<stamp>."""
    steps = []
    for f in files:
        copy = f"cp {_quote(f)} {_quote(f + '.bak-' + svc + '-' + note + '-' + stamp)} && " if note else ""
        end = r"\([[:space:]]\|$\)"  # the end of the tag: ls138 is not ls1380
        steps.append(f"if grep -q {_quote('image: ' + _bre(old) + end)} {_quote(f)}; then {copy}"
                     f"sed -i {_quote('s#image: ' + _bre(old) + end + '#image: ' + new + chr(92) + '1#')} {_quote(f)}; fi")
    return steps


HELPER_MISSING = ("Starboard could not download its Docker helper image (docker:27-cli, about 70 MB), which it needs to "
                  "start apps and plug-ins and to install updates. Check that this computer can reach Docker Hub, then try again")


def ensure_image(ref=None, timeout=600):
    """Makes sure an image Starboard runs itself is on this computer: the pinned helper by default (DASH-438: a tidy
    of unused images can remove it while nothing runs on it). One local check when it is there; a download when it is
    not. Returns True when it was downloaded. Raises DockerError in words for the owner when it cannot be."""
    ref = ref or HELPER_IMAGE
    where = f"/images/{urllib.parse.quote(ref, safe='')}/json"
    try:
        docker("GET", where)
        return False
    except DockerError as e:
        if "404" not in str(e):
            raise
    said = ""
    try:
        # Docker answers 200 and puts a failure in the stream, so the stream is read for "error".
        out = docker("POST", f"/images/create?fromImage={urllib.parse.quote(ref, safe='')}", raw=True, timeout=timeout)
        found = re.findall(rb'"error"\s*:\s*"([^"]*)"', out or b"")
        said = found[-1].decode("utf-8", "replace") if found else ""
        docker("GET", where)
        return True
    except DockerError as e:
        said = said or str(e)
    message = (HELPER_MISSING if ref == HELPER_IMAGE else
               f"Starboard could not download the image {ref.split('@')[0]}. Check that this computer can reach its registry, then try again")
    raise ImageMissing(f"{message}. Docker said: {said[:200]}" if said else message)


def _helper(folder, script, extra_binds=()):
    """Runs a shell script in a short-lived docker:cli container that can see the project folder (and, for
    Install apps, the settings and media folders it makes). The helper image is downloaded first if it is missing."""
    ensure_image()
    body = {"Image": HELPER_IMAGE, "Cmd": ["sh", "-c", script], "WorkingDir": folder, "Labels": {"starboard.updater": "1"},
            "HostConfig": {"Binds": ["/var/run/docker.sock:/var/run/docker.sock", f"{folder}:{folder}", *extra_binds]}}
    cid = docker("POST", f"/containers/create?name=starboard-updater-{int(time.time() * 1000)}", body)["Id"]
    try:
        docker("POST", f"/containers/{cid}/start")
        code = docker("POST", f"/containers/{cid}/wait", timeout=1800).get("StatusCode", 1)
        raw = docker("GET", f"/containers/{cid}/logs?stdout=1&stderr=1&tail=80", raw=True)
    finally:
        try:
            docker("DELETE", f"/containers/{cid}?force=1")
        except DockerError:
            pass
    text, i = b"", 0
    while i + 8 <= len(raw):  # Docker's log stream: an 8-byte header before each chunk
        n = int.from_bytes(raw[i + 4:i + 8], "big")
        text += raw[i + 8:i + 8 + n]
        i += 8 + n
    return code, text.decode("utf-8", "replace")


def job():
    """The last update job, or None."""
    with _lock:
        return json.loads(json.dumps(_state["job"])) if _state["job"] else None


def forget_old(image_id):
    """Removes an image kept by keep_old, once nothing uses it (after an automatic update proved healthy)."""
    if image_id in {c["image_id"] for c in containers()}:
        return
    try:
        docker("DELETE", f"/images/{image_id}")
    except DockerError:
        pass


def go_back(before, old_image):
    """After an update kept the old image (keep_old) and the new version was not healthy: the tag points at the old
    image again and the app starts on it (reelix_updates.py, and the update API for any app, DASH-424). `before` is
    the container as containers() listed it before the update."""
    ref = before["image"]
    repo, _, tag = ref.rpartition(":") if ":" in ref.split("/")[-1] else (ref, "", "latest")
    docker("POST", f"/images/{old_image}/tag?" + "&".join([f"repo={urllib.parse.quote(repo, safe='/:.')}", f"tag={urllib.parse.quote(tag)}"]))
    svc = before.get("service") or before["name"]
    return _helper(before["folder"], f"docker compose -p {_quote(before['project'])} " +
                   " ".join(f"-f {_quote(f)}" for f in before["files"]) + f" up -d {svc if re.match(r'^[A-Za-z0-9_.-]+$', svc) else _quote(svc)} 2>&1")


def go_back_pinned(before, new_ref):
    """After an update of an image pinned to a tag was not healthy: the Compose file names the old tag again and the
    app starts on it. The old image was kept (keep_old), so nothing is downloaded. `new_ref` is the image the update
    wrote into the file."""
    svc = before.get("service") or before["name"]
    steps = ["set -e", *swap_image_steps(before["files"], new_ref, before["image"]),
             f"docker compose -p {_quote(before['project'])} " + " ".join(f"-f {_quote(f)}" for f in before["files"])
             + f" up -d {svc if re.match(r'^[A-Za-z0-9_.-]+$', svc) else _quote(svc)} 2>&1"]
    return _helper(before["folder"], " && ".join(steps))


def _run(names, keep_old=False):
    job = _state["job"]
    try:
        found = {c["name"]: c for c in containers()}
        with _lock:
            targets = {n: r["target_tag"] for n, r in _state["check"].items() if r.get("target_tag")}
        old_images = {found[n]["image_id"] for n in names if n in found}
        for name in names:
            item = job["items"][name]
            with _lock:
                item.update(phase="downloading", pct=0)
            try:
                ref = found[name]["image"]
                if name in targets:
                    ref = ref.rsplit(":", 1)[0] + ":" + targets[name]
                _pull(ref, item)
                with _lock:
                    item.update(phase="downloaded", pct=100)
            except (DockerError, OSError, KeyError) as e:
                with _lock:
                    item.update(phase="failed", error=str(e)[:200])
        ready = [n for n in names if job["items"][n]["phase"] == "downloaded"]
        projects = {}
        for n in ready:
            projects.setdefault((found[n]["project"], found[n]["folder"]), []).append(n)
        log = []
        for (project, folder), group in projects.items():
            with _lock:
                for n in group:
                    job["items"][n].update(phase="installing")
            files = found[group[0]]["files"]
            steps = ["set -e"]
            stamp = time.strftime("%Y-%m-%d-%H%M")
            for n in group:
                svc = found[n]["service"]
                hook = _quote(f"starboard-before-update/{svc}.sh")
                steps.append(f"if [ -f {hook} ]; then sh {hook}; fi")
                if n in targets:
                    old = found[n]["image"]
                    new = old.rsplit(":", 1)[0] + ":" + targets[n]
                    steps += swap_image_steps(files, old, new, svc, targets[n], stamp)
            steps.append(f"docker compose -p {_quote(project)} " + " ".join(f"-f {_quote(f)}" for f in files) + " up -d 2>&1")
            try:
                code, text = _helper(folder, " && ".join(steps)) if folder and files else (1, "Not started by Docker Compose")
            except DockerError as e:
                code, text = 1, str(e)
            log.append(text)
            now = {c["name"]: c for c in containers()}
            with _lock:
                for n in group:
                    ok = code == 0 and now.get(n, {}).get("state") == "running"
                    job["items"][n].update(phase="done" if ok else "failed", version=now.get(n, {}).get("version", ""),
                                           **({} if ok else {"error": "The restart did not finish. The log says why."}))
        with _lock:
            job["log"] = "\n".join(log)[-4000:]
            done = [n for n, i in job["items"].items() if i.get("phase") == "done"]
            failed = [n for n, i in job["items"].items() if i.get("phase") == "failed"]
        from . import logs
        if done:
            logs.event("info", "updates", f"Updated {', '.join(done)}")
        if failed:
            logs.event("error", "updates", f"Update did not finish for {', '.join(failed)}", log="\n".join(log)[-2000:])
        # Remove only the images these apps used before, if nothing uses them now. An automatic update keeps them
        # until the new version proves healthy (reelix_updates.py).
        in_use = {c["image_id"] for c in containers()}
        for image_id in (set() if keep_old else old_images - in_use):
            try:
                docker("DELETE", f"/images/{image_id}")
            except DockerError:
                pass
    except DockerError as e:
        with _lock:
            job["log"] = str(e)
        from . import logs
        logs.event("error", "updates", f"Updates stopped: {e}")
    finally:
        with _lock:
            job.update(finished=True, ended=time.time())
            # Only what was updated is looked at again: the rest keep their last look, so Install all updates
            # (DASH-454, found by the end-to-end test) still knows the next app has a newer version.
            for name in names:
                _state["check"].pop(name, None)
        _save()


def update(services, ids, keep_old=False):
    found = containers()
    by_id = {s["id"]: s for s in services}
    names = []
    for i in ids:
        c = match(by_id[i], found) if i in by_id else None
        if c and c["name"] not in names:
            names.append(c["name"])
    if not names:
        raise ValueError("Choose an app that runs in a container")
    with _lock:
        if _state["job"] and not _state["job"].get("finished"):
            raise ValueError("An update is already running. Wait for it to finish")
        _state["job"] = {"started": time.time(), "finished": False, "log": "",
                         "items": {n: {"phase": "queued", "pct": 0} for n in names}}
    # The helper image is downloaded by _helper if it is missing (DASH-438); a failure shows in the job's log.
    threading.Thread(target=_run, args=(names, keep_old), name="updates", daemon=True).start()
    return apps(services)


def platforms(ref):
    """The processors an image has a version for, such as {"amd64", "arm64"} (DASH-114: apps with no version for a
    Raspberry Pi are left out there). One registry call for a multi-platform image, two for a single one."""
    reg, repo, tag = parse_ref(ref)
    _, body = _registry(reg, repo, f"manifests/{tag}")
    manifest = json.loads(body)
    if "manifests" in manifest:
        return {(m.get("platform") or {}).get("architecture", "") for m in manifest["manifests"]
                if (m.get("platform") or {}).get("os", "linux") == "linux"} - {"", "unknown"}
    config_digest = (manifest.get("config") or {}).get("digest")
    if not config_digest:
        return set()
    _, blob = _registry(reg, repo, f"blobs/{config_digest}", accept="*/*")
    return {json.loads(blob).get("architecture", "")} - {""}
