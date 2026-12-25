#!/usr/bin/env python3
"""Changelog fragments (DASH-897): each pull request adds one file in changelog.d/ instead of editing CHANGELOG.md,
so two pull requests never clash on the same lines. The release joins them.

A fragment is named after its task, for example changelog.d/DASH-897.md. It holds one or more sections, each a
heading from the changelog's types and its lines, written as they will read in CHANGELOG.md:

    ### Added
    - **Changelog fragments (DASH-897):** each pull request adds a file in changelog.d/.

    python3 tools/changelog.py check [--base origin/main]   the fragments are well formed, and CHANGELOG.md is not
                                                             changed outside a release (a change that also changes VERSION)
    python3 tools/changelog.py preview                       print the Unreleased section with the fragments joined in
    python3 tools/changelog.py release X.Y.Z ["4 November 2026"]
                                                             join the fragments into CHANGELOG.md as release X.Y.Z, add a
                                                             new empty Unreleased and the compare links, and remove the
                                                             fragments with git rm (they stay in the history)
"""
import argparse
import datetime
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHANGELOG = ROOT / "CHANGELOG.md"
FRAGMENTS = ROOT / "changelog.d"
TYPES = ["Added", "Changed", "Deprecated", "Removed", "Fixed", "Security"]
REPO = "https://github.com/TheMightyTRex/starboard"
NAME = re.compile(r"^[A-Z][A-Z0-9]*-\d+[a-z0-9-]*\.md$")  # DASH-897.md, S-560.md, DASH-897-two.md


def fragments():
    """The fragment files, newest task first (the changelog lists the newest first)."""
    files = [p for p in FRAGMENTS.glob("*.md") if p.name != "README.md"] if FRAGMENTS.is_dir() else []

    def key(p):
        m = re.search(r"-(\d+)", p.name)
        return (int(m.group(1)) if m else 0, p.name)
    return sorted(files, key=key, reverse=True)


def parse_sections(text, where):
    """{type: [lines]} from '### Type' headings and their lines. Raises ValueError with what is wrong."""
    out, current = {}, None
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        m = re.match(r"^### (\S+)\s*$", line)
        if m:
            if m.group(1) not in TYPES:
                raise ValueError(f"{where}:{n}: '{m.group(1)}' is not a changelog type ({', '.join(TYPES)})")
            current = out.setdefault(m.group(1), [])
            continue
        if line.startswith("#"):
            raise ValueError(f"{where}:{n}: only '### Type' headings belong in a fragment")
        if current is None:
            raise ValueError(f"{where}:{n}: a line before the first '### Type' heading")
        if not (line.startswith("- ") or line.startswith("  ")):
            raise ValueError(f"{where}:{n}: each entry starts with '- ' (a line under it starts with two spaces)")
        current.append(line.rstrip())
    if not any(out.values()):
        raise ValueError(f"{where}: no entries")
    return out


def read_fragments():
    joined, problems = {t: [] for t in TYPES}, []
    for p in fragments():
        if not NAME.match(p.name):
            problems.append(f"changelog.d/{p.name}: name it after its task, for example DASH-897.md")
        try:
            for t, lines in parse_sections(p.read_text(encoding="utf-8"), f"changelog.d/{p.name}").items():
                joined[t] += lines
        except ValueError as e:
            problems.append(str(e))
    return joined, problems


def split_changelog(text):
    """(head, the Unreleased section's body, the rest from the next '## [' heading on)."""
    m = re.search(r"^## \[Unreleased\][^\n]*\n", text, re.M)
    if not m:
        raise SystemExit("CHANGELOG.md has no '## [Unreleased]' heading")
    nxt = re.search(r"^## \[", text[m.end():], re.M)
    end = m.end() + (nxt.start() if nxt else len(text) - m.end())
    return text[:m.end()], text[m.end():end], text[end:]


def merged_body(body, joined):
    """The Unreleased body with the fragments' lines first in each type, the types in the changelog's order."""
    have = parse_sections(body, "CHANGELOG.md [Unreleased]") if body.strip() else {}
    parts = []
    for t in TYPES:
        lines = joined.get(t, []) + have.get(t, [])
        if lines:
            parts.append(f"### {t}\n" + "\n".join(lines) + "\n")
    return "\n" + "\n".join(parts) + ("\n" if parts else "")


def changed(base):
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode:
        out = subprocess.run(["git", "diff", "--name-only", base], cwd=ROOT, capture_output=True, text=True)
    return [f for f in out.stdout.splitlines() if f]


def check(base):
    _, problems = read_fragments()
    files = changed(base)
    if "CHANGELOG.md" in files and "VERSION" not in files:
        problems.append("CHANGELOG.md changed outside a release: put the lines in changelog.d/<task id>.md instead "
                        "(CONTRIBUTING.md). Only the release, which also changes VERSION, edits CHANGELOG.md.")
    for p in problems:
        print(p)
    print(f"{len(fragments())} fragments, {len(problems)} problems")
    return 1 if problems else 0


def release(version, date):
    joined, problems = read_fragments()
    if problems:
        print("\n".join(problems))
        return 1
    text = CHANGELOG.read_text(encoding="utf-8")
    head, body, rest = split_changelog(text)
    body = merged_body(body, joined)
    if not body.strip():
        print("Nothing to release: the Unreleased section and changelog.d/ are empty")
        return 1
    head = head.replace("## [Unreleased]", f"## [Unreleased]\n\n## [{version}] ({date})", 1)
    text = head + body + rest
    prev = re.search(r"^\[Unreleased\]: \S+/compare/v([\d.]+)\.\.\.HEAD$", text, re.M)
    if prev:
        text = text.replace(prev.group(0), f"[Unreleased]: {REPO}/compare/v{version}...HEAD\n"
                            f"[{version}]: {REPO}/compare/v{prev.group(1)}...v{version}", 1)
    CHANGELOG.write_text(text, encoding="utf-8")
    gone = [str(p.relative_to(ROOT)) for p in fragments()]
    if gone:
        subprocess.run(["git", "rm", "-q", "--", *gone], cwd=ROOT, check=True)
    print(f"CHANGELOG.md: release {version} ({date}), {len(gone)} fragments joined and removed with git rm")
    return 0


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = a.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--base", default="origin/main")
    sub.add_parser("preview")
    r = sub.add_parser("release")
    r.add_argument("version")
    r.add_argument("date", nargs="?", default=datetime.date.today().strftime("%-d %B %Y"))
    args = a.parse_args()
    if args.cmd == "check":
        return check(args.base)
    if args.cmd == "preview":
        joined, problems = read_fragments()
        if problems:
            print("\n".join(problems))
            return 1
        print("## [Unreleased]" + merged_body(split_changelog(CHANGELOG.read_text(encoding="utf-8"))[1], joined))
        return 0
    return release(args.version.lstrip("v"), args.date)


if __name__ == "__main__":
    sys.exit(main())
