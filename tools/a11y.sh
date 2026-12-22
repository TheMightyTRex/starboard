#!/usr/bin/env bash
# Accessibility check of every page against made-up data: tools/a11y.sh
# Starts tools/screenshots/example_server.py (nothing real is read) and runs tools/a11y/a11y.mjs in the Playwright
# image with axe-core. Writes tools/a11y/a11y.json. ORDER=1 checks reading order instead (tools/a11y/order.mjs);
# TASKS=1 walks the main tasks by keyboard (tools/a11y/tasks.mjs, then every wizard path in tools/a11y/wizards.mjs, which
# WIZARDS=1 runs alone); LAYOUT=1 checks the side menu and header at large
# text, wide spacing and in short windows (tools/a11y/layout.mjs). The standard accessibility test runs all four.
# SHOTS=1 (with LAYOUT=1) saves layout screenshots to tools/a11y/shots instead, named SHOTS_TAG-*.png.
# Needs Docker and network access the first time. A failed npm install ends with exit 3 and the last 40 lines of npm's
# own output (B8: it used to print nothing, so a failed install left an empty log).
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/ports.sh  # PORT: free ports picked at run time, or A11Y_PORT when set
reserve_ports "${A11Y_PORT:-}"
PLAYWRIGHT="1.63.0"
AXE_VERSION="4.14.0"
work="$(mktemp -d)"
trap 'kill "$server" 2>/dev/null || true; rm -rf "$work"' EXIT
EXAMPLE_CONTAINERS=1 EXAMPLE_FINISHED=1 EXAMPLE_VPN_LOCATION=1 EXAMPLE_LIVETV_INSIDE="${EXAMPLE_LIVETV_INSIDE:-}" python3 tools/screenshots/example_server.py "$work/data" "$PORT" > "$work/server.log" 2>&1 &
server=$!
for _ in $(seq 1 30); do grep -q READY "$work/server.log" 2>/dev/null && break; sleep 1; done
grep -q READY "$work/server.log" || { cat "$work/server.log"; echo "The example server did not start" >&2; exit 1; }
status=0
docker run --rm --memory 3g --memory-swap 3g --cpus 4 --network host -u "$(id -u):$(id -g)" -e HOME=/tmp -e BASE="http://127.0.0.1:$PORT" -e PASSWORD_FILE=/work/data/password \
  -e PAGES="${PAGES:-}" -e OUT=/work/a11y.json -v "$work:/work" -v "$PWD/tools/a11y/a11y.mjs:/j/a11y.mjs:ro" -v "$PWD/tools/a11y/order.mjs:/j/order.mjs:ro" -v "$PWD/tools/a11y/tasks.mjs:/j/tasks.mjs:ro" -v "$PWD/tools/a11y/layout.mjs:/j/layout.mjs:ro" -v "$PWD/tools/a11y/voice.mjs:/j/voice.mjs:ro" -v "$PWD/tools/a11y/kit.mjs:/j/kit.mjs:ro" -v "$PWD/tools/a11y/wizards.mjs:/j/wizards.mjs:ro" -e ORDER="${ORDER:-}" -e TASKS="${TASKS:-}" -e LAYOUT="${LAYOUT:-}" -e WIZARDS="${WIZARDS:-}" -e SHOTS="${SHOTS:-}" -e SHOTS_TAG="${SHOTS_TAG:-shot}" -v "$PWD/web:/web:ro" \
  "mcr.microsoft.com/playwright:v$PLAYWRIGHT-noble" \
  sh -c "mkdir -p /tmp/a && cp /j/a11y.mjs /j/order.mjs /j/tasks.mjs /j/layout.mjs /j/voice.mjs /j/kit.mjs /j/wizards.mjs /tmp/a/ && cd /tmp/a && npm init -y >/dev/null && { npm i --no-audit --no-fund playwright@$PLAYWRIGHT axe-core@$AXE_VERSION >/tmp/npm.log 2>&1 || { echo \"The npm install in the Playwright image failed (playwright@$PLAYWRIGHT, axe-core@$AXE_VERSION):\" >&2; tail -n 40 /tmp/npm.log >&2; exit 3; }; } && if [ -n \"\$LAYOUT\" ]; then node layout.mjs; elif [ -n \"\$WIZARDS\" ]; then node wizards.mjs; elif [ -n \"\$TASKS\" ]; then node tasks.mjs; a=\$?; node wizards.mjs; b=\$?; [ \$a -eq 0 -a \$b -eq 0 ]; elif [ -n \"\$ORDER\" ]; then OUT=/work/order.json node order.mjs; else node a11y.mjs; fi" || status=$?
cp "$work"/a11y.json "$work"/order.json "$work"/layout.json tools/a11y/ 2>/dev/null || true
cp "$work"/server.log tools/a11y/server.log 2>/dev/null || true  # the example server's log, to find what a failed check hit
if [ -d "$work/shots" ]; then mkdir -p tools/a11y/shots && cp "$work"/shots/*.png tools/a11y/shots/; fi
exit $status
