"""Updates for a plug-in from its own GitHub repository (DASH-939, owner, 29 December 2026).

A plug-in added from a zip file is in no catalogue, so no catalogue ever offers its next version. When its manifest's
homepage is a public GitHub repository (https://github.com/<owner>/<repo>), Starboard reads that repository's latest
release: the zip file attached to it and the zip's own .sha256 file. A newer version is kept in data/plugins/.repo
(the zip, checked against its sha256) and listed with the catalogue updates (plugin_life.updates_known), so Updates,
Plug-ins shows it with its new permissions and big-change holds. It installs through plugin_zip.start_update: the
same build, copy first, health check and way back as a zip the owner uploads.

Least surprise: only a plug-in whose homepage is such an address is ever looked up; one catalogue already lists is
left to the catalogue; nothing is sent but the repository's name; no token is stored or sent, so a private
repository answers "not found" and is simply not checked; each plug-in is looked up every 6 hours at most (Check now
may look again, never twice within 10 minutes); a plug-in's update from here never installs by itself.
"""
import hashlib
import json
import os
import re
import shutil
import threading
import time
import urllib.request

from . import logs, outside, plugin_zip
from . import plugins_admin as pa

EVERY = 6 * 3600  # one look per plug-in, seconds
MANUAL_GAP = 10 * 60  # Check now looks again, but never twice within this
MAX_API = 256 * 1024
MAX_SHA = 4 * 1024
HOMEPAGE = re.compile(r"^https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?$")
ASSET_HOST = re.compile(r"^https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9._-]+/releases/download/[^\s?#]+$")
_lock = threading.Lock()


def repository_of(manifest):
    """'owner/repo' when the manifest's homepage is a GitHub repository, else ''."""
    m = HOMEPAGE.match(str((manifest or {}).get("homepage") or ""))
    return f"{m.group(1)}/{m.group(2)}" if m else ""


def enabled(data):
    return data.get("plugin_repo_updates", True) is not False


def _file(data_dir):
    return os.path.join(pa.root(data_dir), ".repo-updates.json")


def _zip_path(data_dir, pid):
    return os.path.join(pa.root(data_dir), ".repo", f"{pid}.zip")


def _load(data_dir):
    return pa._read(_file(data_dir), {}) or {}


def _save(data_dir, data):
    os.makedirs(pa.root(data_dir), mode=0o700, exist_ok=True)
    pa._write(_file(data_dir), data)


def known(data_dir):
    """{id: {version, changelog, manifest, sha256, permissions, released, source, repository}} for each plug-in whose
    kept zip is newer than the installed version. Reads only Starboard's own files, so it is cheap to call."""
    out = {}
    have = {p["id"]: p for p in pa.basics(data_dir)}
    for pid, e in _load(data_dir).items():
        p = have.get(pid)
        k = e.get("found") if isinstance(e, dict) else None
        if not (p and k) or p.get("builtin"):
            continue
        from . import plugin_life
        if plugin_life._newer(k.get("version"), p.get("version") or "0") and os.path.isfile(_zip_path(data_dir, pid)):
            out[pid] = {**k, "manifest": "", "source": "repo"}
    return out


def _get(url, limit, accept, opener=None, timeout=10):
    outside.check_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": "Starboard", "Accept": accept})  # no token, ever
    with (opener or outside.guarded_opener()).open(req, timeout=timeout) as r:  # checked above and on redirects  # nosec B310
        raw = r.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("The answer was larger than Starboard reads")
    return raw


def latest_release(repo, opener=None):
    """The repository's latest release as {tag, notes, released, zip_url, zip_name, sha_url}, or None when there is
    none, the repository is private or gone, or the release has no zip with its .sha256."""
    try:
        raw = _get(f"https://api.github.com/repos/{repo}/releases/latest", MAX_API, "application/vnd.github+json", opener)
    except OSError as e:  # 404 is a private or missing repository, or no release: not checked, quietly
        if getattr(e, "code", None) in (403, 404, 410):
            return None
        raise
    rel = json.loads(raw.decode("utf-8", "replace"))
    if not isinstance(rel, dict) or rel.get("draft") or rel.get("prerelease"):
        return None
    assets = {str(a.get("name")): str(a.get("browser_download_url") or "") for a in rel.get("assets") or [] if isinstance(a, dict)}
    for name, url in sorted(assets.items()):
        if name.endswith(".zip") and ASSET_HOST.match(url) and ASSET_HOST.match(assets.get(name + ".sha256", "")):
            from . import plugin_life
            return {"tag": str(rel.get("tag_name") or "")[:60], "notes": plugin_life.whole_words(rel.get("body"), 600),
                    "released": str(rel.get("published_at") or "")[:10], "zip_url": url, "zip_name": name, "sha_url": assets[name + ".sha256"]}
    return None


def _sha_of(text):
    m = re.match(r"^\s*([0-9a-fA-F]{64})\b", text)
    if not m:
        raise ValueError("Its .sha256 file does not hold a sha256")
    return m.group(1).lower()


def _download(url, to, want, opener=None):
    """The zip, at most MAX_ZIP bytes, kept only when its sha256 is the release's own."""
    outside.check_url(url)
    os.makedirs(os.path.dirname(to), mode=0o700, exist_ok=True)
    part = to + ".part"
    h = hashlib.sha256()
    size = 0
    req = urllib.request.Request(url, headers={"User-Agent": "Starboard", "Accept": "application/octet-stream"})
    try:
        with (opener or outside.guarded_opener()).open(req, timeout=60) as r, open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:  # nosec B310
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                size += len(chunk)
                if size > plugin_zip.MAX_ZIP:
                    raise ValueError("The release's zip is larger than 50 MB")
                h.update(chunk)
                f.write(chunk)
        if h.hexdigest() != want:
            raise ValueError("The release's zip does not match its .sha256, so Starboard did not use it")
        os.replace(part, to)
    finally:
        try:
            os.remove(part)  # nosec: Starboard's own partial copy
        except OSError:
            pass


def look(data_dir, pid, installed, manifest, now=None, opener=None):
    """One plug-in's look: records what was found (and when) in .repo-updates.json. Returns a line for the log or ''."""
    now = now or time.time()
    repo = repository_of(manifest)
    book = _load(data_dir)
    entry = {"repository": repo, "checked": now}
    if book.get(pid, {}).get("found"):
        entry["found"] = book[pid]["found"]  # a look that fails keeps what the last one found
    try:
        rel = latest_release(repo, opener)
        if rel:
            from . import plugin_life
            version = rel["tag"].lstrip("vV")
            if not plugin_life._newer(version, installed or "0"):
                entry.pop("found", None)
                return ""
            have = entry.get("found") or {}
            if have.get("version") == version and os.path.isfile(_zip_path(data_dir, pid)):
                return ""  # already kept: not downloaded again
            sha = _sha_of(_get(rel["sha_url"], MAX_SHA, "text/plain", opener).decode("utf-8", "replace"))
            _download(rel["zip_url"], _zip_path(data_dir, pid), sha, opener)
            new, _report = plugin_zip.read(_zip_path(data_dir, pid))
            if new.get("id") != pid or not plugin_life._newer(new.get("version"), installed or "0"):
                os.remove(_zip_path(data_dir, pid))  # nosec: Starboard's own kept copy
                raise ValueError("The release's zip is not a newer version of this plug-in")
            entry["found"] = {"version": str(new["version"]), "changelog": rel["notes"], "sha256": sha, "released": rel["released"],
                              "permissions": list(new.get("permissions") or []), "repository": repo}
            return f"{new.get('name') or pid} {new['version']} is out in {repo}"
    except (OSError, ValueError, plugin_zip.ZipProblem) as e:
        entry["error"] = str(e)[:200]
    finally:
        with _lock:
            _save(data_dir, {**_load(data_dir), pid: entry})
    return ""


def check(app, force=False, now=None, opener=None):
    """Looks in the repository of every plug-in that names one, each at most every 6 hours (a forced look: every 10
    minutes). Never raises. Returns the lines worth logging."""
    if not enabled(app.config.data):
        return []
    now = now or time.time()
    said = []
    try:
        book = _load(app.data_dir)
        for p in pa.basics(app.data_dir):
            if p.get("builtin"):
                continue
            pid = p["id"]
            manifest = pa._read(os.path.join(pa.folder(app.data_dir, pid), "manifest.json"), {}) or {}
            if not repository_of(manifest) or _in_a_catalogue(pid):
                continue
            last = (book.get(pid) or {}).get("checked", 0)
            if now - last < (MANUAL_GAP if force else EVERY):
                continue
            line = look(app.data_dir, pid, p.get("version"), manifest, now, opener)
            if line:
                said.append(line)
                logs.event("info", "plug-ins", line)
    except Exception as e:  # noqa: BLE001  a look that fails is said on the page, never stops the caller
        logs.event("warning", "plug-ins", f"The plug-in repositories were not read: {str(e)[:160]}")
    return said


def _in_a_catalogue(pid):
    return any(e.get("id") == pid for hit in list(pa._catalogues.values()) for e in hit.get("items") or [])


def last_look(data_dir):
    """{plugin id: {repository, checked, error}} for the page's 'last looked' words."""
    return {pid: {k: e.get(k) for k in ("repository", "checked", "error")} for pid, e in _load(data_dir).items() if isinstance(e, dict)}


def token_for(data_dir, pid):
    """Puts the kept zip where the zip update reads it (an upload) and returns its token, checking its sha256 again."""
    import secrets
    k = known(data_dir).get(pid)
    if not k:
        raise LookupError("No newer version is known in its repository. Use Check now")
    kept = _zip_path(data_dir, pid)
    with open(kept, "rb") as f:
        if hashlib.sha256(f.read(plugin_zip.MAX_ZIP + 1)).hexdigest() != k["sha256"]:
            os.remove(kept)  # nosec: Starboard's own kept copy
            raise ValueError("The kept zip changed, so Starboard did not use it. Use Check now")
    os.makedirs(plugin_zip.uploads(data_dir), mode=0o700, exist_ok=True)
    token = secrets.token_hex(16)
    shutil.copyfile(kept, os.path.join(plugin_zip.uploads(data_dir), f"{token}.zip"))
    os.chmod(os.path.join(plugin_zip.uploads(data_dir), f"{token}.zip"), 0o600)
    return token


def start(app, pid):
    """The update: the kept zip through the zip update (copy first, health check, way back)."""
    return plugin_zip.start_update(app, pid, token_for(app.data_dir, pid))


def manifest_of(data_dir, pid):
    """The new version's manifest, read from the kept zip, for the preview and the checks."""
    return plugin_zip.manifest_of(data_dir, token_for(data_dir, pid))[0]
