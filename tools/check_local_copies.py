#!/usr/bin/env python3
"""Lists local copies of design system parts in an app (DESIGN-SYSTEM.md, "Use the part"; DASH-703).

The guard from the pattern audit of 9 December 2026. It finds, in an app's own style sheets and scripts:
  dead     a local rule with the same selector and the same declarations as a library rule (delete it)
  near     a local rule with five or more declarations, 90 per cent or more of them equal to a library rule under
           another name (use the library class)
  family   a local class named for a job the library has a part for (chip, badge, notice, banner, callout, toast, empty,
           crumbs, tab, card, tile, dialog, sheet, bar, saved, reset), with the part to use
  helper   a script function named like a shared helper (toast, saved note, ask dialog, copy, bytes, time ago)
It keeps a ratchet baseline, tools/local-copies-baseline.txt in the app: the findings there when the guard came in.
Only a finding that is not in the baseline fails. A baseline line that no longer matches also fails, so the list can
only shrink: remove the line with the fix. The 90 per cent threshold is deliberate; at 75 per cent generic flex rows
matched by chance.

Run in an app (sync.py copies this file into Starboard's tools/):
  python3 tools/check_local_copies.py             check against the baseline; exits 1 on a new or a stale line
  python3 tools/check_local_copies.py --shrink    rewrite the baseline without its stale lines (never adds one)
  python3 tools/check_local_copies.py --start     write the first baseline from today's findings (once per app)
Options: --root DIR (the app; default the folder above tools/), --css, --js and --library globs under it.
"""
import argparse
import pathlib
import re
import sys

STARBOARD = {  # Starboard's layout: its own sheets and scripts, and the library copies sync.py writes
    "css": ["web/css/*.css"], "js": ["web/js/*.js"],
    "library": ["web/css/components.css", "web/css/parts/*.css", "web/css/tokens.css"],
    "skip": {"components.css", "tokens.css", "palettes.css", "components.js", "snaglist.js", "common.js"},
}
FAMILY = {  # a name word, and the library part for that job
    "chip": "chip", "badge": "chip", "notice": "notice", "banner": "notice or page-banner", "callout": "notice",
    "toast": "toast", "empty": "empty", "crumbs": "breadcrumbs", "tab": "tabs", "tabs": "tabs", "card": "card",
    "tile": "card", "dialog": "dialog", "sheet": "side-panel", "bar": "progress or meter", "saved": "saved-note",
    "reset": "inherit-row",
}
HELPERS = {  # a function name pattern, and the library function to use
    r"toast|showSettingsMessage": "SharedComponents.toast", r"saved\w*|showSaved": "SharedComponents.savedHere",
    r"\w+Dialog|\w*[aA]skPassword": "SharedComponents.askDialog", r"copy\w*": "SharedComponents.copyText",
    r"(format|nice|log)Bytes": "a shared bytes helper", r"ago|timeAgo": "a shared time-ago helper",
}


def strip_comments(text):
    return re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)


def parse_css(text):
    """(selector, {property: value}) for every rule, walking into @media and @layer; @keyframes and @font-face skipped."""
    out, stack, cur = [], [], ""
    for ch in strip_comments(text):
        if ch == "{":
            sel = cur.strip().split(";")[-1].strip()
            skip = bool(stack and stack[-1][0] == "skip")
            if sel.startswith("@"):
                at = re.sub(r"\s+", " ", sel)
                stack.append(["skip" if skip or re.match(r"@(-webkit-)?(keyframes|font-face|property)", sel) else "at", at])
            else:
                # the @media or @supports a rule sits in is part of its selector here (@layer is not: it only orders)
                ctx = " ".join(e[1] for e in stack if e[0] == "at" and not e[1].startswith("@layer"))
                stack.append(["skip"] if skip else ["rule", (ctx + " " + sel).strip() if ctx else sel, ""])
            cur = ""
        elif ch == "}":
            if stack:
                e = stack.pop()
                if e[0] == "rule":
                    out.append((e[1], e[2]))
            cur = ""
        elif stack and stack[-1][0] == "rule":
            stack[-1][2] += ch
        elif not (stack and stack[-1][0] == "skip"):
            cur += ch
    rules = []
    for sel, body in out:
        decls = {}
        for d in re.split(r";(?![^(]*\))", body):
            if ":" in d:
                k, v = d.split(":", 1)
                decls[k.strip().lower()] = re.sub(r"\s+", " ", v.strip().lower())
        if decls:
            rules.append((re.sub(r"\s+", " ", sel), decls))
    return rules


CLASS = re.compile(r"\.(-?[a-zA-Z_][\w-]*)")


def classes_of(sel):
    return CLASS.findall(re.sub(r"\[[^\]]*\]|:not\([^)]*\)", "", sel))


def files(root, globs, skip=()):
    seen = []
    for g in globs:
        seen += [p for p in sorted(root.glob(g)) if p.name not in skip and p not in seen]
    return seen


def findings(root, cfg):
    lib = [r for p in files(root, cfg["library"]) for r in parse_css(p.read_text(encoding="utf-8"))]
    lib_by_sel = {}
    for s, d in lib:
        lib_by_sel.setdefault(s, {}).update(d)
    lib_classes = {c for s, _ in lib for c in classes_of(s)}
    sig = lambda d: frozenset((k, v) for k, v in d.items() if not k.startswith("--"))
    big = [(s, sig(d)) for s, d in lib if len(sig(d)) >= 5]
    found = set()
    for p in files(root, cfg["css"], cfg["skip"]):
        rel = p.relative_to(root).as_posix()
        for s, d in parse_css(p.read_text(encoding="utf-8")):
            if s in lib_by_sel and all(lib_by_sel[s].get(k) == v for k, v in d.items()):
                found.add(("dead", rel, s, "delete it: the library has the same rule"))
                continue
            mine = sig(d)
            if len(mine) >= 5:
                for ls, lsig in big:
                    if ls != s and len(mine & lsig) / max(len(mine), len(lsig)) >= 0.9:
                        found.add(("near", rel, s, f"use {ls}"))
                        break
            for c in classes_of(s):
                if c in lib_classes:
                    continue
                words = set(re.split(r"[-_]+", c.lower()))
                part = next((FAMILY[w] for w in sorted(words) if w in FAMILY), None)
                if part:
                    found.add(("family", rel, "." + c, f"use the {part} part, or add a modifier to it"))
    for p in files(root, cfg["js"], cfg["skip"]):
        rel = p.relative_to(root).as_posix()
        text = p.read_text(encoding="utf-8")
        for name in re.findall(r"^(?:async\s+)?function\s+([A-Za-z_$][\w$]*)|^const\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(", text, re.M):
            name = name[0] or name[1]
            for pat, use in HELPERS.items():
                if re.fullmatch(pat, name):
                    found.add(("helper", rel, name + "()", f"use {use}"))
                    break
    return found


def key(f):
    return "\t".join(f[:3])


def main(argv):
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--css", nargs="*")
    ap.add_argument("--js", nargs="*")
    ap.add_argument("--library", nargs="*")
    ap.add_argument("--shrink", action="store_true")
    ap.add_argument("--start", action="store_true")
    a = ap.parse_args(argv)
    root = pathlib.Path(a.root)
    cfg = {**STARBOARD, **{k: v for k, v in (("css", a.css), ("js", a.js), ("library", a.library)) if v is not None}}
    now = {key(f): f[3] for f in findings(root, cfg)}
    base_file = root / "tools" / "local-copies-baseline.txt"
    lines = base_file.read_text(encoding="utf-8").splitlines() if base_file.exists() else []
    base = {l.split("  #")[0].rstrip() for l in lines if l.strip() and not l.startswith("#")}
    head = [l for l in lines if l.startswith("#")] or [
        "# Local copies of design system parts when the guard came in (DASH-703). Only new findings fail; this list may",
        "# only shrink: remove a line with the fix that ends it. Written by tools/check_local_copies.py --start.",
        "# kind<TAB>file<TAB>name  # what to do"]
    if a.start or a.shrink:
        keep = sorted(now) if a.start else sorted(base & set(now))
        base_file.write_text("\n".join(head + [f"{k}  # {now[k]}" for k in keep]) + "\n", encoding="utf-8")
        print(f"{base_file}: {len(keep)} lines ({len(base) - len(keep)} removed)" if a.shrink else f"{base_file}: {len(keep)} lines")
        return 0
    new = sorted(set(now) - base)
    stale = sorted(base - set(now))
    for k in new:
        kind, file, name = k.split("\t")
        print(f"NEW {kind}: {file} {name}: {now[k]}")
    for k in stale:
        print(f"FIXED, remove from the baseline: {k.replace(chr(9), ' ')}  (python3 tools/check_local_copies.py --shrink)")
    print(f"Local copies: {len(now)} found, {len(base)} in the baseline, {len(new)} new, {len(stale)} fixed.")
    return 1 if new or stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
