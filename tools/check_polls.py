#!/usr/bin/env python3
"""Polling audit (DASH-694): a page that polls must stop while its browser tab is hidden.

Every setInterval, and every setTimeout that waits one second or more (or whose delay cannot be read), in web/js must
do one of these, or be named in tools/polls-allowed.txt with the reason:
  1. check document.hidden (or visibilityState) in its callback, or in the named function it calls;
  2. go through whenVisible() or visible() in web/js/common.js, which wait for the tab to come back, then run once;
  3. be a loop that sleeps (await new Promise(... setTimeout(r, N))) with `await visible()` straight after the sleep.
It also reports an EventSource or WebSocket, and a requestAnimationFrame that calls itself, without a guard.

The allow list is for timers that are not live monitors: a short wait tied to a user action that stops within a bounded
time (toasts, hold timers, one request after a click), and timers that never touch the network. Each line is a path
pattern, a tab, a regular expression that matches the line of the call, a tab and the one-line reason.

Run: python3 tools/check_polls.py [--report] [web/js]. It prints each unguarded timer as path:line and exits 1 when there
is one. --report prints every timer with its state (guarded, allowed, unguarded)."""
import fnmatch
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
ALLOWED = root / "tools" / "polls-allowed.txt"
GUARD = re.compile(r"document\.hidden|visibilityState|whenVisible\(|\bvisible\(\)")
CALL = re.compile(r"\b(setInterval|setTimeout)\s*\(")
LIVE = re.compile(r"\b(EventSource|WebSocket)\s*\(")
RAF = re.compile(r"\brequestAnimationFrame\s*\(\s*([A-Za-z_$][\w$]*)\s*\)")
SLEEP = {"r", "res", "resolve", "done"}  # the callback of `new Promise((r) => setTimeout(r, N))`


def mask(src):
    """The source with comments and the insides of strings blanked, so brackets and commas in them do not count."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i)); i = j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("".join(ch if ch == "\n" else " " for ch in src[i:j])); i = j
        elif c in "'\"`":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            j = min(j + 1, n)
            out.append(c + "".join(ch if ch == "\n" else "_" for ch in src[i + 1:j - 1]) + c if j - i >= 2 else c); i = j
        else:
            out.append(c); i += 1
    return "".join(out)


def args_of(masked, start):
    """The text inside the brackets that open just before `start`, and where they close."""
    depth, i = 1, start
    while i < len(masked) and depth:
        depth += masked[i] in "([{"
        depth -= masked[i] in ")]}"
        i += 1
    return masked[start:i - 1], i


def split_top(text):
    parts, depth, cur = [], 0, []
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return [p.strip() for p in parts]


def milliseconds(expr):
    expr = (expr or "0").strip()  # no delay at all means as soon as it can
    if re.fullmatch(r"[\d\s*+.]+", expr):
        try:
            return eval(expr, {"__builtins__": {}})  # digits, spaces, * and + only
        except Exception:
            return None
    return None


def body_of(masked, name):
    m = re.search(r"(?:\b(?:const|let|var)\s+|\bfunction\s+(?:\*\s*)?|\basync\s+function\s+)" + re.escape(name) + r"\b", masked)
    if not m:
        return ""
    brace = masked.find("{", m.end())
    if brace < 0 or brace - m.end() > 120:  # an arrow function with no braces: a short stretch is enough
        return masked[m.start():m.start() + 400]
    return masked[m.start():brace] + args_of(masked, brace + 1)[0]


def load_allowed(path=ALLOWED):
    rows = []
    if path.exists():
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if line.strip() and not line.startswith("#"):
                bits = line.split("\t")
                if len(bits) != 3 or not bits[2].strip():
                    raise SystemExit(f"{path}:{n}: want a path pattern, a tab, a pattern for the line, a tab and the reason")
                rows.append((bits[0], re.compile(bits[1]), bits[2]))
    return rows


def audit(files, base, allowed):
    """Every timer: (path, line, kind, state, text). state is guarded, allowed, short or unguarded."""
    found = []
    for path in files:
        rel = path.relative_to(base).as_posix()
        src = path.read_text(errors="replace")
        masked = mask(src)
        lines = src.splitlines()
        line_of = lambda pos: masked.count("\n", 0, pos) + 1  # noqa: E731
        for m in CALL.finditer(masked):
            kind = m.group(1)
            inner, end = args_of(masked, m.end())
            real = src[m.start():end]
            parts = split_top(inner)
            cb, delay = parts[0], (parts[1] if len(parts) > 1 else "")
            ms = milliseconds(delay)
            ln = line_of(m.start())
            text = lines[ln - 1] if ln <= len(lines) else ""
            if kind == "setTimeout" and ms is not None and ms < 1000:
                found.append((rel, ln, kind, "short", text)); continue
            guarded = bool(GUARD.search(masked[m.start():end]))
            if not guarded and re.fullmatch(r"[A-Za-z_$][\w$.]*", cb) and cb not in SLEEP:
                guarded = bool(GUARD.search(body_of(masked, cb.split(".")[-1])))
            if not guarded and cb in SLEEP:  # a sleeping loop: the guard comes on the next lines
                guarded = bool(re.search(r"\bvisible\(\)|document\.hidden", masked[end:end + 160]))
            state = "guarded" if guarded else None
            if state is None:
                for pat, rx, _why in allowed:
                    if fnmatch.fnmatch(rel, pat) and (rx.search(text) or rx.search(real)):
                        state = "allowed"; break
            found.append((rel, ln, kind, state or "unguarded", text))
        for m in LIVE.finditer(masked):
            ln = line_of(m.start())
            text = lines[ln - 1]
            ok = any(fnmatch.fnmatch(rel, pat) and rx.search(text) for pat, rx, _ in allowed) or bool(GUARD.search(masked))
            found.append((rel, ln, m.group(1), "guarded" if ok else "unguarded", text))
        seen = set()
        for m in RAF.finditer(masked):
            name = m.group(1)
            if name in seen:
                continue
            seen.add(name)
            if re.search(r"requestAnimationFrame\s*\(\s*" + re.escape(name) + r"\s*\)", body_of(masked, name)[len(name):]):
                ln = line_of(m.start())
                ok = bool(GUARD.search(body_of(masked, name)))
                found.append((rel, ln, "requestAnimationFrame loop", "guarded" if ok else "unguarded", lines[ln - 1]))
    return found


def js_files(folder):
    return sorted(p for p in pathlib.Path(folder).rglob("*.js") if "node_modules" not in p.parts)


def main(argv):
    report = "--report" in argv
    argv = [a for a in argv if a != "--report"]
    folder = pathlib.Path(argv[0]) if argv else root / "web" / "js"
    found = audit(js_files(folder), folder.parent.parent if folder.name == "js" else folder, load_allowed())
    bad = [f for f in found if f[3] == "unguarded"]
    if report:
        for rel, ln, kind, state, text in found:
            if state != "short":
                print(f"{state:9} {rel}:{ln} {kind} {text.strip()[:110]}")
    for rel, ln, kind, _state, text in bad:
        print(f"{rel}:{ln}: {kind} does not stop while the tab is hidden: {text.strip()[:120]}")
    if bad:
        print(f"\n{len(bad)} timer(s) keep running in a hidden tab. Guard each with document.hidden or whenVisible() (web/js/common.js),"
              "\nor name it in tools/polls-allowed.txt with the reason. The rule is at the top of tools/check_polls.py.")
        return 1
    print(f"PASS every timer in web/js stops while the tab is hidden, or is allowed ({sum(f[3] == 'guarded' for f in found)} guarded, "
          f"{sum(f[3] == 'allowed' for f in found)} allowed, {sum(f[3] == 'short' for f in found)} under one second)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
