#!/usr/bin/env python3
"""Writes the core media types from starboard/media-types.json into web/js/media-types.js (between the CORE markers), so
the pages draw at once with no request. --check exits 1 when the copy differs (tests/test_media_types.py runs it)."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "starboard", "media-types.json")
DEST = os.path.join(ROOT, "web", "js", "media-types.js")
BLOCK = re.compile(r"(/\* CORE \*/)\n.*?\n(/\* END CORE \*/)", re.S)


def block():
    with open(SRC, encoding="utf-8") as f:
        core = json.load(f)["core"]
    lines = ",\n".join("  " + json.dumps(t, ensure_ascii=False, separators=(", ", ": ")) for t in core)
    return f"/* CORE */\nconst MEDIA_CORE = [\n{lines},\n];\n/* END CORE */"


def main(argv):
    with open(DEST, encoding="utf-8") as f:
        text = f.read()
    new = BLOCK.sub(lambda m: block(), text, count=1)
    if "--check" in argv:
        if new != text:
            print("web/js/media-types.js is out of date: run python3 tools/media_types_sync.py")
            return 1
        return 0
    with open(DEST, "w", encoding="utf-8") as f:
        f.write(new)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
