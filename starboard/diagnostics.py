"""One sanitised diagnostics bundle for a bug report (S-DIAG, 19 December 2026).

System, Logs, Report a problem copies it or downloads it as one file. It holds what a person fixing a problem asks for
first, and nothing personal:

- versions: Starboard, the plug-in API, Python and the system, and each app's version as the app gave it
- reachability: whether each app answered, and how long it took. Apps are named by kind and number (Sonarr 1), never by
  the name, address or key you gave them
- the last error Starboard logged
- each plug-in: its id, version, state, and why it failed or its last job failed when one did
- the recent problems and detailed entries from the log

Every line goes through logs.redact (S-SECRETS), so keys, cookies, secret headers, addresses, e-mail addresses and the
names you gave Starboard are removed. Nothing runs at rest: it is built only when someone asks for it, and the apps are
asked at most once in 15 seconds (the same answer the dashboard uses).
"""
import os
import platform
import socket
import time

from . import logs

KIND_WORDS = {"up": "answered", "down": "did not answer", "unknown": "not checked"}


def _apps(cfg):
    from . import services
    listed = [s for s in cfg.get("services", []) if s.get("enabled", True)]
    try:
        results = {r["id"]: r for r in services.cached("status", 15, lambda: services.status_all(cfg["services"]))}
    except Exception as e:  # noqa: BLE001  the bundle is still made when the apps cannot be asked
        results, why = {}, f"{type(e).__name__}"
    else:
        why = ""
    counts, out = {}, []
    for s in listed:
        kind = s.get("type") or "link"
        counts[kind] = counts.get(kind, 0) + 1
        r = results.get(s["id"], {})
        out.append({"app": f"{kind} {counts[kind]}", "state": r.get("state", "unknown"), "ms": r.get("ms"),
                    "version": str(r.get("version") or "")[:40], "message": str(r.get("message") or "")[:200]})
    return out, why


def _plugins(data_dir):
    from . import plugin_life, plugins_admin
    out = []
    root = os.path.join(data_dir, "plugins")
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return out
    for pid in names:
        where = os.path.join(root, pid)
        m = plugins_admin._read_kept(os.path.join(where, "manifest.json"))
        if pid.startswith(".") or not m:
            continue
        st = plugins_admin._read_kept(os.path.join(where, "state.json"), {}) or {}
        try:
            status = plugin_life.status(data_dir, pid, m, st)
            failed = plugin_life.last_failure(data_dir, pid)
        except Exception as e:  # noqa: BLE001  one plug-in that cannot be read never stops the bundle
            status, failed = {"state": "unreadable", "sentence": type(e).__name__}, {}
        out.append({"id": pid, "version": str(m.get("version", ""))[:30], "state": status.get("state", ""),
                    "note": status.get("sentence", "") if status.get("state") in ("failed", "not-supported", "unreadable") else "",
                    "jobs_failed": {str(k)[:40]: str(v)[:200] for k, v in (failed or {}).items()}})
    return out


def bundle(app):
    """The bundle as a dict, with personal details and secrets removed."""
    from . import plugins
    cfg = app.config.data
    words = [cfg.get("site_name", ""), cfg.get("server_name", ""), socket.gethostname()]
    clean = lambda text: logs.redact(text, words)  # noqa: E731
    apps, apps_why = _apps(cfg)
    log = getattr(app, "log", None)
    last = (log.read("problems", limit=50) if log else [])
    last_error = next((e for e in last if e.get("level") == "error"), None)
    return {
        "made": time.strftime("%Y-%m-%d %H:%M:%S"),
        "versions": {"starboard": str(app.version), "plugin_api": plugins.API_VERSION, "python": platform.python_version(),
                     "system": f"{platform.system()} {platform.machine()}",
                     "runs_in": "a container" if os.path.exists("/.dockerenv") else "a native install"},
        "apps": [{**a, "message": clean(a["message"])} for a in apps],
        "apps_not_asked": apps_why,
        "last_error": ({"when": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(last_error.get("t", 0))),
                        "area": clean(last_error.get("area", ""))[:60], "message": clean(last_error.get("message", ""))[:600]}
                       if last_error else None),
        "plugins": [{**p, "note": clean(p["note"]), "jobs_failed": {k: clean(v) for k, v in p["jobs_failed"].items()}}
                    for p in _plugins(app.data_dir)],
    }


def text(b):
    """The bundle as Markdown, for an issue."""
    v = b["versions"]
    lines = ["## Diagnostics", "", f"Made {b['made']}. Personal details and secrets are removed.", "",
             "### Versions", "", f"- Starboard {v['starboard']}, plug-in API {v['plugin_api']}",
             f"- Python {v['python']} on {v['system']}, in {v['runs_in']}", "", "### Apps", ""]
    if b["apps_not_asked"]:
        lines.append(f"- The apps could not be asked ({b['apps_not_asked']})")
    for a in b["apps"]:
        said = KIND_WORDS.get(a["state"], a["state"])
        extra = [f"{a['ms']} ms" if a.get("ms") is not None else "", f"version {a['version']}" if a["version"] else "", a["message"]]
        lines.append(f"- {a['app']}: {said}" + "".join(f"; {x}" for x in extra if x))
    if not b["apps"] and not b["apps_not_asked"]:
        lines.append("- No apps added")
    lines += ["", "### Last error", ""]
    e = b["last_error"]
    lines.append(f"- {e['when']}, {e['area']}: {e['message']}" if e else "- None logged")
    lines += ["", "### Plug-ins", ""]
    for p in b["plugins"]:
        lines.append(f"- {p['id']} {p['version']}: {p['state']}" + (f"; {p['note']}" if p["note"] else ""))
        lines += [f"  - Job {k} last failed: {why}" for k, why in sorted(p["jobs_failed"].items())]
    if not b["plugins"]:
        lines.append("- No plug-ins added")
    return "\n".join(lines) + "\n"
