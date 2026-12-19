"""Moving an install from Jellystat version 1 to version 2 (DASH-870, owner, 19 December 2026).

Version 1 (cyfershepard/jellystat) is archived. The maintained Jellystat (Jellystat/Jellystat, image
ghcr.io/jellystat/jellystat-api-core) is a rewrite: new settings, a new PostgreSQL 18 database and a new sign-in. An
install that has version 1 keeps it, unchanged, until the person accepts the move here. The move:

1. asks version 1 for a backup with its own backup feature and keeps a copy in data/holding/jellystat-v1;
2. starts version 2 beside version 1, with a new database (version 1 keeps its port, version 2 takes the next free one);
3. sets version 2 up (the admin, Jellyfin, a key for Starboard), uploads the backup and starts its restore. Only the
   watch history comes across: Jellystat accounts, settings and keys are made again;
4. waits. Version 1 is stopped only when the person says version 2 works ("finish"), and its folders are never deleted.

The state is in data/stack/jellystat-move.json (owner only, it holds Starboard's key for version 2).
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
import uuid

from . import app_setup, stack, tls

STATE_FILE = "jellystat-move.json"
V1, V2 = "jellystat", "jellystat2"
TIMEOUT = 120

KEPT = ["Your watch history, brought into the new Jellystat from a backup of the old one.",
        "The old Jellystat and its database, left exactly as they are. Starboard never deletes them: when you finish, "
        "the old one only stops, and its folders stay in your settings folder (jellystat and jellystat-db).",
        "A copy of the backup, in Starboard's holding folder."]
LOST = ["Jellystat accounts, settings and API keys do not come across. Starboard sets up the new Jellystat with your "
        "Starboard sign-in and connects it to Jellyfin; anything else you set in the old one, you set again.",
        "Users, libraries and items are read from Jellyfin again, which takes a while on a large library."]


class MoveError(ValueError):
    pass


def _path(data_dir):
    return os.path.join(stack.folder(data_dir), STATE_FILE)


def read(data_dir):
    try:
        with open(_path(data_dir), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data_dir, state):
    path = _path(data_dir)
    with os.fdopen(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(path + ".new", path)


def holding(data_dir):
    return os.path.join(data_dir, "holding", "jellystat-v1")


def offer(data_dir):
    """What Settings, Apps and Updates show. Nothing changes until the person accepts: an install with version 1 only
    gets this offer, in words. `state`: none (no offer), offer, started (version 2 runs beside version 1), done."""
    keys = stack.chosen_keys(data_dir)
    state = read(data_dir)
    if V1 not in keys and not state.get("state"):
        return {"state": "none"}
    if state.get("state") == "done" or (V1 not in keys and V2 in keys):
        return {"state": "done", "words": "Jellystat now runs as the new, maintained version. The old one has stopped; its folders are kept."}
    if V2 in keys and state.get("state") in ("started", "restoring"):
        return {"state": "started", "v2_url": state.get("v2_url"), "backup": state.get("backup"), "note": state.get("note", ""),
                "words": "The new Jellystat runs beside the old one. Open it, check your figures, then choose Finish the move "
                         "to stop the old one. Until then nothing of the old one changes."}
    if V1 in keys and V2 not in keys:
        return {"state": "offer", "title": "Move to the maintained Jellystat",
                "words": "The Jellystat Starboard installed (version 1) is no longer developed. The maintained version 2 is a "
                         "new program with its own new database. Starboard can move you across, and leaves the old one "
                         "running and unchanged until you say the new one works.",
                "kept": KEPT, "lost": LOST}
    return {"state": "none"}


# Talking to the two versions ------------------------------------------------------------------------------------

def _open(req, opener=None):
    try:
        with (opener or tls.opener()).open(req, timeout=TIMEOUT) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise MoveError(f"{e.code} from {req.get_method()} {req.full_url.split('?')[0]}") from None
    except (urllib.error.URLError, OSError) as e:
        raise MoveError(f"no answer from {req.full_url.split('?')[0]}: {getattr(e, 'reason', e)}") from None


def v1_backup(base, key, data_dir, opener=None, now=None):
    """Version 1's own backup, copied to the holding folder. Returns the path of the copy."""
    head = {"x-api-token": key}
    _open(urllib.request.Request(base.rstrip("/") + "/backup/beginBackup", headers=head), opener)
    files = json.loads(_open(urllib.request.Request(base.rstrip("/") + "/backup/files", headers=head), opener) or b"[]")
    files = [f for f in files if isinstance(f, dict) and re.match(r"^[\w.\- ]+\.jsonl?$", str(f.get("name", "")))]
    if not files:
        raise MoveError("The old Jellystat made no backup file, so nothing was changed")
    newest = max(files, key=lambda f: str(f.get("datecreated") or ""))["name"]
    body = _open(urllib.request.Request(base.rstrip("/") + "/backup/files/" + urllib.request.quote(newest), headers=head), opener)
    if not body:
        raise MoveError("The old Jellystat's backup is empty, so nothing was changed")
    os.makedirs(holding(data_dir), exist_ok=True)
    dest = os.path.join(holding(data_dir), f"{time.strftime('%Y-%m-%d-%H%M%S', time.localtime(now))}-{os.path.basename(newest)}")
    with os.fdopen(os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(body)
    return dest


def _multipart(name, filename, data):
    boundary = uuid.uuid4().hex
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n").encode()
    return boundary, head + data + f"\r\n--{boundary}--\r\n".encode()


def v2_restore(base, password, backup_path, opener=None, user=app_setup.ADMIN):
    """Uploads the old Jellystat's backup to version 2 (Settings, Backups) and starts its restore."""
    sign = json.dumps({"username": user, "password": password}).encode()
    token = json.loads(_open(urllib.request.Request(base.rstrip("/") + "/auth/Login", sign, {"content-type": "application/json"}), opener)).get("token")
    if not token:
        raise MoveError("The new Jellystat did not give Starboard a sign-in")
    auth = {"Authorization": f"Bearer {token}"}
    name = os.path.basename(backup_path)
    name = re.sub(r"[^\w.\-]", "_", name)
    with open(backup_path, "rb") as f:
        data = f.read()
    boundary, payload = _multipart("file", name, data)
    _open(urllib.request.Request(base.rstrip("/") + "/Tasks/UploadBackup", payload,
                                 {**auth, "content-type": f"multipart/form-data; boundary={boundary}"}), opener)
    _open(urllib.request.Request(base.rstrip("/") + "/Tasks/RestoreTask?FileName=" + urllib.request.quote(name), headers=auth), opener)
    return name


# The two steps the server runs --------------------------------------------------------------------------------

def start_backup(data_dir, v1_base, v1_key, opener=None, now=None):
    """Step 1: the backup, before anything changes. Raises MoveError (and changes nothing) when it cannot be made."""
    if V1 not in stack.chosen_keys(data_dir) or V2 in stack.chosen_keys(data_dir):
        raise MoveError("There is nothing to move: this install has no old Jellystat, or already has the new one")
    if not v1_key:
        raise MoveError("Starboard has no key for the old Jellystat, so it cannot ask it for a backup. Add its key in "
                        "Settings, Apps, Manage apps, or make a backup in Jellystat, Settings, Backup, and tell Starboard")
    path = v1_backup(v1_base, v1_key, data_dir, opener, now)
    _save(data_dir, {"state": "backing", "backup": path, "time": int(now or time.time())})
    return path


def set_up_v2(data_dir, v2_base, password, jellyfin_key, opener=None, wait=None):
    """Step 3, once version 2 answers: admin, Jellyfin, a key for Starboard, then the backup. Saves and returns the state."""
    state = read(data_dir)
    key, lines, _ = app_setup.jellystat2_first_run(v2_base, password, jellyfin_key, opener=opener)
    note = ""
    try:
        v2_restore(v2_base, password, state["backup"], opener)
        note = "The old watch history is being brought in. It shows in the new Jellystat when its restore task ends."
    except (MoveError, KeyError) as e:
        note = f"The backup is not in the new Jellystat yet ({e}). Upload it in Jellystat, Settings, Backups: it is kept in Starboard's holding folder."
    state.update(state="started", v2_url=v2_base, v2_key=key, note=note, steps=lines)
    _save(data_dir, state)
    return state


def finish(data_dir):
    """The person said version 2 works: records it. The server then takes version 1 out of the stack (it stops; its
    folders stay) and points the dashboard card at version 2."""
    state = read(data_dir)
    if state.get("state") != "started":
        raise MoveError("The new Jellystat is not running beside the old one yet")
    state["state"] = "done"
    state["finished"] = int(time.time())
    _save(data_dir, state)
    return state
