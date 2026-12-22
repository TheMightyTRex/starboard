#!/usr/bin/env bash
# A hidden tab asks for nothing (DASH-694): tools/hidden-polls.sh. Runs tools/journeys/hidden-polls.mjs in the Playwright image, as tools/journeys.sh does.
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/ports.sh  # PORT: free ports picked at run time, or HIDDEN_POLLS_PORT when set
reserve_ports "${HIDDEN_POLLS_PORT:-${JOURNEYS_PORT:-}}"
PLAYWRIGHT="1.63.0"
# Playwright's node modules from a cache folder when there is one (PLAYWRIGHT_NPM_CACHE), as tools/screenshots.sh does.
cache="${PLAYWRIGHT_NPM_CACHE:-/mnt/pool/build-cache/npm-playwright-1.63}"
[ -d "$cache/node_modules/playwright" ] || cache=""
work="$(mktemp -d)"
trap 'kill "$server" 2>/dev/null || true; rm -rf "$work"' EXIT

EXAMPLE_CONTAINERS=1 EXAMPLE_FINISHED=1 EXAMPLE_VPN_LOCATION=1 python3 tools/screenshots/example_server.py "$work/data" "$PORT" > "$work/server.log" 2>&1 &
server=$!
for _ in $(seq 1 30); do grep -q READY "$work/server.log" 2>/dev/null && break; sleep 1; done
grep -q READY "$work/server.log" || { cat "$work/server.log"; echo "The example server did not start" >&2; exit 1; }

docker run --rm --memory 3g --memory-swap 3g --cpus 4 --network host -u "$(id -u):$(id -g)" -e HOME=/tmp \
  -e BASE="http://127.0.0.1:$PORT" -e HIDDEN_PAGES="${HIDDEN_PAGES:-}" -e PASSWORD_FILE=/work/data/password \
  -v "$work:/work" -v "$PWD/tools/journeys/hidden-polls.mjs:/j/hidden-polls.mjs:ro" -v "$PWD/web/js:/web-js:ro" \
  ${cache:+-v "$cache:/cache:ro"} "mcr.microsoft.com/playwright:v$PLAYWRIGHT-noble" \
  sh -c "mkdir -p /tmp/j && cp /j/hidden-polls.mjs /tmp/j/ && cd /tmp/j && if [ -d /cache/node_modules/playwright ]; then ln -s /cache/node_modules node_modules; else npm init -y >/dev/null && { npm i --no-audit --no-fund playwright@$PLAYWRIGHT >/tmp/npm.log 2>&1 || { echo \"The npm install in the Playwright image failed (playwright@$PLAYWRIGHT):\" >&2; tail -n 40 /tmp/npm.log >&2; exit 3; }; }; fi && node hidden-polls.mjs"
