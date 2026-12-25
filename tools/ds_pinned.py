#!/usr/bin/env python3
"""Checks Starboard's copies of the design system against the library at the pinned commit (DASH-898).

design-system.pin names the library commit the copies came from; the design system's tools/sync.py writes it on every
sync. Comparing with that commit, not with the library's main, means a merge in the design system never fails an open
Starboard pull request. Moving the pin is a sync pull request of its own.

    python3 tools/ds_pinned.py      run the pinned library's sync.py --check against this checkout's web folder

It prints sync.py's lines ("differs <path>" for a copy that does not match), then a note (never a failure) when the
library's main is ahead of the pin. The library is the git checkout at STARBOARD_DESIGN_SYSTEM or ~/src/design-system;
the pinned commit is unpacked once into a cache folder (STARBOARD_DS_CACHE, default ~/.cache/starboard/ds-pin).
Exit codes: 0 every copy matches, 1 a copy differs, 2 the pinned library cannot be found.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
PIN = ROOT / "design-system.pin"
LIBRARY = pathlib.Path(os.environ.get("STARBOARD_DESIGN_SYSTEM") or os.path.expanduser("~/src/design-system"))
CACHE = pathlib.Path(os.environ.get("STARBOARD_DS_CACHE") or os.path.expanduser("~/.cache/starboard/ds-pin"))


def pinned():
    for line in PIN.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            return line.split()[0]
    raise SystemExit("design-system.pin names no commit")


def git(*args):
    return subprocess.run(["git", "-C", str(LIBRARY), *args], capture_output=True, text=True)


def unpacked(commit):
    """A folder holding the library at the commit, unpacked once and kept (made in a temporary folder, then moved)."""
    folder = CACHE / commit
    if (folder / "tools" / "sync.py").exists():
        return folder
    if git("cat-file", "-e", f"{commit}^{{commit}}").returncode:
        git("fetch", "-q", "origin")
    if git("cat-file", "-e", f"{commit}^{{commit}}").returncode:
        print(f"The pinned design system commit {commit[:12]} is not in {LIBRARY}, even after a fetch")
        sys.exit(2)
    CACHE.mkdir(parents=True, exist_ok=True)
    work = pathlib.Path(tempfile.mkdtemp(dir=CACHE))
    archive = subprocess.run(["git", "-C", str(LIBRARY), "archive", commit], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(work)], input=archive, check=True)
    try:
        work.rename(folder)
    except OSError:  # another run unpacked it first
        shutil.rmtree(work, ignore_errors=True)
    return folder


def main():
    if not (LIBRARY / ".git").exists():
        print(f"The design system is not on this computer ({LIBRARY})")
        return 2
    commit = pinned()
    folder = unpacked(commit)
    done = subprocess.run([sys.executable, str(folder / "tools" / "sync.py"), "--check"], capture_output=True, text=True,
                          timeout=120, env={**os.environ, "STARBOARD_WEB": str(ROOT / "web")}, cwd=folder)
    print(done.stdout + done.stderr, end="")
    mine = [line for line in done.stdout.splitlines() if line.startswith(("differs", "absent")) and str(ROOT) in line]
    ahead = git("rev-list", "--count", f"{commit}..origin/main").stdout.strip()
    if ahead and ahead != "0":
        print(f"note: design-system main is {ahead} commits ahead of the pin {commit[:12]}. "
              "A sync pull request moves it (python3 tools/sync.py in the design system).")
    print(f"pinned design system {commit[:12]}: {len(mine)} copies differ")
    return 1 if mine else 0


if __name__ == "__main__":
    sys.exit(main())
