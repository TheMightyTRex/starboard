#!/usr/bin/env python3
"""Fails a page or style sheet that sets its own table or list row colours, or uses a table class outside the standard.

Owner decision, 28 November 2026 (docs/LIBRARY.md, Data lists): every table and list row has one hover, chosen, focus,
rule and header colour, the --list-* tokens in tokens.css, and every list that is a table is .table.table--fixed.table--list
in .table-wrap[data-stack] (or the plain .table for a short one-off). It finds, in style sheets:
  1. a row rule (a selector with tr, .row, .setting, li, [role="option"], .sortable__row ...) that sets a background
     with a colour written out (#hex, rgb(), hsl()) or a colour token other than --list-*, when the selector is a
     :hover, :focus, :focus-within, [aria-selected], [aria-current] or :nth-child state (the states the standard owns);
  2. a literal colour in the resting background of a row rule (use a token);
and, in markup and in scripts that write markup:
  3. a table class that is not in the standard set (table, table--fixed, table--middle, table--list, table--summary,
     table-wrap, table-wrap--scroll), including the retired updates-table.
A line, rule or class that must stay is named in tools/lists-allowed.txt with its reason: a pattern for the path, a tab, the reason.

Run: python3 tools/check_lists.py [files or folders]. With none, it checks the whole repository. It prints each hit as
path:line and exits 1 when there is one. Copy this file and the allowed list into an app to use it there."""
import fnmatch
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", "vendor", "out", "done-check-out", "archive", "palettes", "resources"}
SUFFIXES = {".css", ".html", ".js", ".mjs"}
ROW_SELECTOR = re.compile(r"(\btr\b|\.row\b|\.setting\b|\.rows\b.*\bli\b|\[role=[\"']?option|\.sortable__row|\.list-)")
STATE = re.compile(r":hover|:focus|:nth-child|\[aria-selected|\[aria-current|\[aria-checked")
LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(|\bcolor-mix\(|\boklch\(")
BACKGROUND = re.compile(r"(?<![\w-])background(?:-color)?\s*:\s*([^;}]+)")
STANDARD = {"table", "table--fixed", "table--middle", "table--list", "table--summary", "table-wrap", "table-wrap--scroll", "table--calendar"}
CLASS_USE = re.compile(r"""class(?:Name)?\s*[=:]\s*(?:\\?["'`])([^"'`\\]*)""")


def allowed_rules():
    here = pathlib.Path(__file__).resolve().parent / "lists-allowed.txt"
    rules = []
    if here.exists():
        for line in here.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                pattern, _, reason = line.partition("\t")
                if not reason.strip():
                    print(f"lists-allowed.txt: {pattern!r} has no reason")
                    sys.exit(1)
                rules.append(pattern.strip())
    return rules


def files(args):
    for a in args or [str(root)]:
        p = pathlib.Path(a).resolve()
        if p.is_file():
            yield p
        else:
            for f in sorted(p.rglob("*")):
                if f.suffix in SUFFIXES and f.is_file() and not (SKIP_DIRS & set(f.relative_to(p).parts)):
                    yield f


def css_hits(text):
    """(line, why) for each row rule that owns a state colour or writes a colour out."""
    out = []
    text = re.sub(r"/\*.*?\*/", lambda c: re.sub(r"[^\n]", " ", c.group(0)), text, flags=re.S)  # comments, keeping the lines
    for m in re.finditer(r"([^{}@]+)\{([^{}]*)\}", text):
        selector, body = m.group(1).strip(), m.group(2)
        if not ROW_SELECTOR.search(selector) or "list-colour: allowed" in body:
            continue
        bg = BACKGROUND.search(body)
        if not bg:
            continue
        value = bg.group(1).strip()
        line = text.count("\n", 0, m.start(2) + bg.start()) + 1
        if value.startswith(("none", "transparent", "inherit", "initial", "unset", "var(--list-")):
            continue
        if LITERAL.search(value):
            out.append((line, f"`{selector[:60]}` writes a colour out ({value}); use a --list-* token"))
        elif STATE.search(selector) and "--list-" not in value:
            out.append((line, f"`{selector[:60]}` sets its own state colour ({value}); use --list-hover-bg or --list-selected-bg"))
    return out


def markup_hits(text):
    out = []
    for m in CLASS_USE.finditer(text):
        names = [c for c in m.group(1).split() if "$" not in c and "{" not in c]  # a template's own parts are not names
        bad = [c for c in names if (c.startswith("table--") or c == "updates-table" or c.startswith("updates-table")) and c not in STANDARD]
        if bad and ("table" in names or "updates-table" in names or any(c.startswith("table--") for c in names)):
            out.append((text.count("\n", 0, m.start()) + 1, f"table class outside the standard: {', '.join(bad)}"))
    return out


def main(argv):
    rules = allowed_rules()
    found = 0
    for f in files(argv):
        rel = f.relative_to(root).as_posix() if f.is_relative_to(root) else f.as_posix()
        if any(fnmatch.fnmatch(rel, r) for r in rules):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        hits = css_hits(text) if f.suffix == ".css" else markup_hits(text)
        for line, why in hits:
            print(f"{rel}:{line}: {why}")
            found += 1
    if found:
        print(f"\n{found} problem{'s' if found != 1 else ''}. See docs/LIBRARY.md, Data lists.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
