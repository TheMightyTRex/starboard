#!/usr/bin/env python3
"""What Starboard controls (DASH-869, the version 1 gate): writes the help topic
docs/help/topics/what-starboard-controls.md from the registries Starboard already has, plus tools/controls.json for
the rest, so the page cannot drift from the code.

From the code, read each time:
- the media servers' administration rows (`admin_coverage_rows` in starboard/mediaserver.py and mediaservers/);
- the shared ideas each app adapter offers (starboard/app_adapters), for an adapter that is not a media server;
- the settings pages drawn from a schema (starboard/settings_schemas/<app>.<page>.json, with their titles);
- the app operations a plug-in may ask Starboard to run (starboard/app_operations.json).

By hand, in tools/controls.json: every other app in stack.APPS, and every plug-in in the catalogue. A row there can
name the batch that builds it ("batch"): `--pending` lists those, to check before 1.0 that each one merged.

tests/test_controls_page.py fails when an app, adapter, settings page, operation or plug-in has no place on the page,
or when the page is out of date.

    python3 tools/controls_page.py              write the page
    python3 tools/controls_page.py --check      exit 1 when the page is out of date or something is missing
    python3 tools/controls_page.py --catalogue ../starboard-plugins/catalogue.json   also check the full catalogue
    python3 tools/controls_page.py --pending    rows still waiting for a batch to merge
"""
import argparse
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DATA = ROOT / "tools" / "controls.json"
PAGE = ROOT / "docs" / "help" / "topics" / "what-starboard-controls.md"
CATALOGUE = ROOT / "plugins" / "catalogue.json"
OPERATIONS = ROOT / "starboard" / "app_operations.json"
SCHEMAS = ROOT / "starboard" / "settings_schemas"
BUILT_IN = ROOT / "plugins"  # plugins/<id>/starboard-plugin.json: the plug-ins that come with Starboard

WHO = {"starboard": "In Starboard", "app": "In the app", "later": "Not in Starboard yet", "no": "Nobody can"}
COVERAGE_WHO = {"starboard": "starboard", "server": "app", "later": "later", "no": "no"}


def load():
    return json.loads(DATA.read_text())


def stack_name(app_id):
    from starboard import stack
    return stack.APPS.get(app_id, {}).get("name", app_id)


def media_servers():
    from starboard import mediaserver
    return mediaserver.all_adapters()


def adapters():
    from starboard import app_adapters
    return app_adapters


def schema_pages():
    """{app id on this page: [(title, about)]} for every settings page drawn from a schema."""
    data = load()
    out = {}
    for path in sorted(SCHEMAS.glob("*.json")):
        schema = json.loads(path.read_text())
        app = path.name.split(".")[0]
        if app in data.get("own_schemas", []):
            continue
        app = data.get("schema_apps", {}).get(app, app)
        out.setdefault(app, []).append((schema.get("title", ""), schema.get("about", "")))
    return out


def operations():
    return json.loads(OPERATIONS.read_text())


def built_in_plugins():
    return sorted(p.parent.name for p in BUILT_IN.glob("*/starboard-plugin.json"))


def catalogue_ids(path=CATALOGUE):
    return [p["id"] for p in json.loads(pathlib.Path(path).read_text()).get("plugins", [])]


def _tab(text, name):
    return text.replace("On this tab", f"In Settings, Apps, {name}").replace("on this tab", f"in Settings, Apps, {name}")


def rows_for(app_id, entry, servers, ideas_mod, schemas):
    """[(who, job, says, batch)] for one app: from the code first, then the hand rows."""
    rows = []
    server = servers.get(app_id)
    if server is not None:
        rows += [(COVERAGE_WHO.get(who, "later"), job, _tab(says, server.name), "")
                 for job, who, says, _page in server.admin_coverage_rows]
    elif app_id in ideas_mod.ADAPTERS:
        adapter = ideas_mod.load(app_id)
        for idea, actions in adapter.ideas().items():
            label = ideas_mod.IDEAS[idea][0]
            done = ", ".join(a.replace("_", " ") for a in actions)
            rows.append(("starboard", f"{label}: read{', ' + done if done else ''}",
                         f"In Settings, Apps, {adapter.name or entry.get('name', app_id)}, on the shared pages.", ""))
    where = load().get("schema_where", {}).get(app_id, "")
    for title, about in schemas.get(app_id, []):
        rows.append(("starboard", f"Settings: {title}", f"{about} {where}.".strip(), ""))
    for row in entry.get("rows", []):
        who, job, says = row[0], row[1], row[2]
        rows.append((who, job, says, row[3] if len(row) > 3 else ""))
    return rows


def _sentence(job, says):
    job = job.rstrip(".")
    says = says.removeprefix("Not in Starboard yet. ")  # the list's own heading says it
    return f"{job}. {says}".strip() if says else f"{job}."


def _app_section(name, rows, note=""):
    out = [f"### {name}", ""]
    if note:
        out += [note, ""]
    for who in WHO:
        items = [_sentence(job, says) for w, job, says, _b in rows if w == who]
        if items:
            out += [f"**{WHO[who]}:**", ""] + [f"- {i}" for i in items] + [""]
    return out


def markdown():
    data = load()
    servers = media_servers()
    ideas_mod = adapters()
    schemas = schema_pages()
    apps = data["apps"]
    out = list(data["head"]) + [""]
    for group in data["groups"]:
        out += [f"## {group['title']}", ""]
        if group.get("about"):
            out += [group["about"], ""]
        replaced = []
        for app_id in group["apps"]:
            entry = apps[app_id]
            name = entry.get("name") or getattr(servers.get(app_id), "name", "") or stack_name(app_id)
            if entry.get("replaced"):
                replaced.append(name)
                continue
            out += _app_section(name, rows_for(app_id, entry, servers, ideas_mod, schemas), entry.get("note", ""))
        if replaced:
            out += [group["replaced_words"], ""] + [f"- {n}" for n in replaced] + [""]
    out += _plugins(data, apps, servers, ideas_mod, schemas)
    out += _operations(data)
    out += list(data["tail"])
    from importlib import util
    spec = util.spec_from_file_location("help_footer", ROOT / "tools" / "help_footer.py")
    footer = util.module_from_spec(spec)
    spec.loader.exec_module(footer)
    return footer.with_footer("\n".join(out).rstrip() + "\n")


def _plugins(data, apps, servers, ideas_mod, schemas):
    plugins = data["plugins"]
    out = list(data["plugins_head"]) + [""]
    own = sorted((p["name"] for p in plugins.values() if p.get("all") == "starboard"), key=str.lower)
    out += [data["plugins_own_words"], ""] + [f"- {n}" for n in own] + [""]
    same = sorted((p for p in plugins.values() if p.get("app")), key=lambda p: p["name"].lower())
    if same:
        out += [data["plugins_same_words"], ""]
        group_of = {a: g["title"] for g in data["groups"] for a in g["apps"]}
        out += [f"- {p['name']}: listed under {group_of[p['app']]}, {apps[p['app']].get('name') or stack_name(p['app'])}." for p in same] + [""]
    for p in sorted((p for p in plugins.values() if p.get("rows")), key=lambda p: p["name"].lower()):
        rows = [(r[0], r[1], r[2], r[3] if len(r) > 3 else "") for r in p["rows"]]
        out += _app_section(p["name"], rows, p.get("note", ""))
    return out


def _operations(data):
    ops = operations()
    out = list(data["operations_head"]) + [""]
    by_app = {}
    for op in ops["operations"]:
        by_app.setdefault(op["app"], []).append(op)
    for app_id in sorted(by_app, key=lambda a: ops["apps"][a]["name"].lower()):
        out += [f"**{ops['apps'][app_id]['name']}:**", ""]
        for op in by_app[app_id]:
            gate = data["operations_gate_words"] if op.get("gate") == "person" else ""
            out.append(f"- {op['words']}.{' ' + gate if gate else ''}")
        out.append("")
    return out


def missing(extra_catalogue=None):
    """Every registry entry with no place on the page, in words. Empty when the page covers everything."""
    from starboard import settings_pages, stack
    data = load()
    apps = data["apps"]
    plugins = data["plugins"]
    problems = []
    grouped = [a for g in data["groups"] for a in g["apps"]]
    for a in sorted(set(grouped)):
        if grouped.count(a) > 1:
            problems.append(f"{a} is in more than one group")
        if a not in apps:
            problems.append(f"group lists {a}, which has no entry under apps")
    for a in apps:
        if a not in grouped:
            problems.append(f"{a} is in no group, so it is not on the page")
    for a in stack.APPS:
        if a not in apps:
            problems.append(f"stack.APPS has {a}, missing from tools/controls.json apps")
    for a in list(adapters().ADAPTERS) + list(media_servers()):
        if a not in apps:
            problems.append(f"the app adapter {a} is missing from tools/controls.json apps")
    schema_apps = data.get("schema_apps", {})
    own = set(data.get("own_schemas", []))  # Starboard's own settings pages, not an app's
    for a in settings_pages.ADAPTERS:
        if a not in own and schema_apps.get(a, a) not in apps:
            problems.append(f"the settings pages of {a} are missing from tools/controls.json apps")
    for path in SCHEMAS.glob("*.json"):
        a = path.name.split(".")[0]
        if a not in own and schema_apps.get(a, a) not in apps:
            problems.append(f"settings_schemas/{path.name} belongs to no app in tools/controls.json")
    for a in schema_pages():
        if a not in data.get("schema_where", {}):
            problems.append(f"settings pages of {a} need a place in schema_where (where a person finds them)")
    for a in operations()["apps"]:
        if a not in apps and a not in plugins:
            problems.append(f"app_operations.json names {a}, missing from tools/controls.json apps and plugins")
    ids = set(catalogue_ids()) | set(built_in_plugins())
    if extra_catalogue:
        ids |= set(catalogue_ids(extra_catalogue))
    ids -= set(data.get("plugins_not_listed", {}))
    for p in sorted(ids):
        if p not in plugins and p not in apps:
            problems.append(f"the plug-in {p} is missing from tools/controls.json plugins")
    for pid, p in plugins.items():
        kinds = [k for k in ("all", "app", "rows") if p.get(k)]
        if len(kinds) != 1:
            problems.append(f"plug-in {pid} needs exactly one of all, app or rows")
        if p.get("app") and p["app"] not in apps:
            problems.append(f"plug-in {pid} points at {p['app']}, which is not an app")
    for owner, entry in list(apps.items()) + list(plugins.items()):
        for row in entry.get("rows", []):
            if row[0] not in WHO:
                problems.append(f"{owner}: '{row[0]}' is not one of {', '.join(WHO)}")
    return problems


def pending():
    data = load()
    out = []
    for kind in ("apps", "plugins"):
        for owner, entry in data[kind].items():
            for row in entry.get("rows", []):
                if len(row) > 3 and row[3]:
                    out.append(f"{owner}: {row[1]} ({WHO[row[0]]}) waits for {row[3]}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--catalogue")
    ap.add_argument("--pending", action="store_true")
    args = ap.parse_args()
    if args.pending:
        print("\n".join(pending()) or "Nothing waits for a batch.")
        return 0
    problems = missing(args.catalogue)
    for p in problems:
        print(p)
    text = markdown()
    if args.check:
        if PAGE.exists() and PAGE.read_text() == text and not problems:
            print("What Starboard controls is up to date.")
            return 0
        if not PAGE.exists() or PAGE.read_text() != text:
            print(f"{PAGE.relative_to(ROOT)} is out of date: run python3 tools/controls_page.py")
        return 1
    PAGE.write_text(text)
    print(f"Wrote {PAGE.relative_to(ROOT)}{' with ' + str(len(problems)) + ' problems' if problems else ''}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
