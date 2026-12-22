#!/usr/bin/env bash
# Card alignment check (the card-alignment rule, 9 December 2026): tools/card-align.sh
# Starts tools/screenshots/example_server.py (nothing real is read) and runs the design system's
# tools/check_card_align.mjs in the Playwright image: in every row of cards, the buttons, bands, titles and descriptions
# sit at the same height, at 100% and 150% text and at 375 and 1280 px wide, in each of the five Apps designs.
# Left out on purpose: dashboard.html (the dashboard's cards are different sizes by design, the owner's decision).
# Prints "FAIL <page and row>: <what is out of line>" for each row, then "== N passed, M failed". Needs Docker.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
. tools/ports.sh  # PORT: free ports picked at run time, or CARDS_PORT when set
reserve_ports "${CARDS_PORT:-}" || exit 1
PLAYWRIGHT="1.63.0"
LIB="${STARBOARD_DESIGN_SYSTEM:-$HOME/src/design-system}"
[ -f "$LIB/tools/check_card_align.mjs" ] || { echo "The design system's tools/check_card_align.mjs is not at $LIB (STARBOARD_DESIGN_SYSTEM)" >&2; exit 1; }
cache="${PLAYWRIGHT_NPM_CACHE:-/mnt/pool/build-cache/npm-playwright-1.63}"
[ -d "$cache/node_modules/playwright" ] || cache=""
work="$(mktemp -d)"
trap 'kill "$server" 2>/dev/null || true; rm -rf "$work"' EXIT
EXAMPLE_CONTAINERS=1 python3 tools/screenshots/example_server.py "$work/data" "$PORT" > "$work/server.log" 2>&1 &
server=$!
for _ in $(seq 1 30); do grep -q READY "$work/server.log" 2>/dev/null && break; sleep 1; done
grep -q READY "$work/server.log" || { cat "$work/server.log"; echo "The example server did not start" >&2; exit 1; }
password="$(cat "$work/data/password")"
run() {  # run <env...>: the design system's script, in the image
  docker run --rm --memory 3g --memory-swap 3g --cpus 3 --network host -u "$(id -u):$(id -g)" -e HOME=/tmp \
    -e BASE="http://127.0.0.1:$PORT" -e LOGIN_PASSWORD="$password" -e WIDTHS=375,1280 "$@" \
    -v "$LIB/tools/check_card_align.mjs:/j/check_card_align.mjs:ro" ${cache:+-v "$cache:/cache:ro"} \
    "mcr.microsoft.com/playwright:v$PLAYWRIGHT-noble" \
    sh -c "mkdir -p /tmp/s/tools && cp /j/check_card_align.mjs /tmp/s/tools/ && cd /tmp/s && if [ -d /cache/node_modules/playwright ]; then ln -s /cache/node_modules node_modules; else npm init -y >/dev/null && { npm i --no-audit --no-fund playwright@$PLAYWRIGHT >/tmp/npm.log 2>&1 || { echo \"The npm install in the Playwright image failed (playwright@$PLAYWRIGHT):\" >&2; tail -n 40 /tmp/npm.log >&2; exit 3; }; }; fi && node tools/check_card_align.mjs"
}
runs=0
for design in board command health shelf tiles; do
  run -e PAGES="index.html" -e DISPLAY_JSON="{\"design\":\"$design\"}" > "$work/out.$design" 2>&1; runs=$((runs + 1))
done
run -e PAGES="settings-plugins.html,settings-plugins-catalogue.html,install-apps.html,library-films.html,system-disks.html" > "$work/out.pages" 2>&1; runs=$((runs + 1))
cat "$work"/out.* | grep -h ' cards): ' | sed 's/^/FAIL /' || true
measured="$(cat "$work"/out.* | grep -h 'card rows measured' | awk '{n += $1} END {print n + 0}')"
failed="$(cat "$work"/out.* | grep -hc ' cards): ' | awk '{n += $1} END {print n + 0}')"
[ "$measured" -gt 0 ] || { echo "FAIL nothing measured: the check did not run"; cat "$work"/out.* | tail -5; failed=1; }
echo "== $((measured - failed)) passed, $failed failed ($measured card rows measured in $runs runs)"
[ "$failed" -eq 0 ]
