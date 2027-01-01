#!/usr/bin/env bash
# Layout shift on every page (DASH-950): tools/layout-shift.sh [label]. Starts the example server (made-up data) and
# measures the layout shift of each page in the Playwright image; results in $OUT/shift-<label>.json (default: ./shift-out).
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/ports.sh
reserve_ports "${JOURNEYS_PORT:-}"
PLAYWRIGHT="1.63.0"
label="${1:-run}"; out="${OUT:-$PWD/shift-out}"; mkdir -p "$out"
cache="${PLAYWRIGHT_NPM_CACHE:-/mnt/pool/build-cache/npm-playwright-1.63}"
[ -d "$cache/node_modules/playwright" ] || cache=""
work="$(mktemp -d)"
trap 'kill "$server" 2>/dev/null || true; cp "$work"/shift-*.json "$out"/ 2>/dev/null || true; rm -rf "$work"' EXIT
cp tools/layout-shift-pages.txt "$work/pages.txt"
EXAMPLE_CONTAINERS=1 EXAMPLE_FINISHED=1 EXAMPLE_VPN_LOCATION=1 python3 tools/screenshots/example_server.py "$work/data" "$PORT" > "$work/server.log" 2>&1 &
server=$!
for _ in $(seq 1 30); do grep -q READY "$work/server.log" 2>/dev/null && break; sleep 1; done
grep -q READY "$work/server.log" || { cat "$work/server.log"; echo "The example server did not start" >&2; exit 1; }
docker run --rm --memory 3g --memory-swap 3g --cpus 4 --network host -u "$(id -u):$(id -g)" -e HOME=/tmp -e LABEL="$label" \
  -e BASE="http://127.0.0.1:$PORT" -e PASSWORD_FILE=/work/data/password \
  -v "$work:/work" -v "$PWD/tools/layout-shift.mjs:/j/layout-shift.mjs:ro" \
  ${cache:+-v "$cache:/cache:ro"} "mcr.microsoft.com/playwright:v$PLAYWRIGHT-noble" \
  sh -c "mkdir -p /tmp/j && cp /j/layout-shift.mjs /tmp/j/ && cd /tmp/j && ln -s /cache/node_modules node_modules && node layout-shift.mjs"
