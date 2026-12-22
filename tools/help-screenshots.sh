#!/usr/bin/env bash
# Takes the help centre's screenshots from made-up data, marked up with annotate.js, into docs/help/images:
#   tools/help-screenshots.sh [topic,topic,picture.png...]     (all of tools/screenshots/help_shots.json and help_shots.d/*.json
#                                                   when none is given)
# manage-downloads-8-finished.png needs two apps with a history: EXAMPLE_FINISHED=1 tools/help-screenshots.sh manage-downloads-8-finished.png
# Look at every picture before committing (docs/help/HOW-THIS-HELP-IS-WRITTEN.md, Screenshots).
# KEEP_FAILED=1 keeps the pictures that fail the mark-up check, to look at, in KEEP_FAILED_DIR (default /tmp/help-shots-failed).
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/ports.sh  # PORT: free ports picked at run time, or SHOTS_PORT when set
reserve_ports "${SHOTS_PORT:-}"
PLAYWRIGHT="1.63.0"
# Playwright's node modules from a cache folder when there is one (PLAYWRIGHT_NPM_CACHE), so a run needs no download.
cache="${PLAYWRIGHT_NPM_CACHE:-/mnt/pool/build-cache/npm-playwright-1.63}"
[ -d "$cache/node_modules/playwright" ] || cache=""
work="$(mktemp -d)"
trap 'kill "$server" 2>/dev/null || true; rm -rf "$work"' EXIT
EXAMPLE_CONTAINERS=1 EXAMPLE_FINISHED="${EXAMPLE_FINISHED:-}" EXAMPLE_VPN_LOCATION=1 EXAMPLE_PLUGIN_PERMISSIONS=1 python3 tools/screenshots/example_server.py "$work/data" "$PORT" > "$work/server.log" 2>&1 &
server=$!
for _ in $(seq 1 30); do grep -q READY "$work/server.log" 2>/dev/null && break; sleep 1; done
grep -q READY "$work/server.log" || { cat "$work/server.log"; echo "The example server did not start" >&2; exit 1; }
mkdir -p "$work/out"
status=0
docker run --rm --memory 3g --memory-swap 3g --cpus 4 --network host -u "$(id -u):$(id -g)" -e HOME=/tmp -e ONLY="${1:-}" -e KEEP_FAILED="${KEEP_FAILED:-}" \
  -e BASE="http://127.0.0.1:$PORT" -e PASSWORD_FILE=/work/data/password -e OUT=/work/out \
  -v "$work:/work" -v "$PWD/tools/screenshots:/shots:ro" \
  ${cache:+-v "$cache:/cache:ro"} "mcr.microsoft.com/playwright:v$PLAYWRIGHT-noble" \
  sh -c "mkdir -p /tmp/s && cp -r /shots/help_shoot.mjs /shots/help_shots.json /shots/help_shots.d /shots/annotate.js /shots/terminal /tmp/s/ && cd /tmp/s && if [ -d /cache/node_modules/playwright ]; then ln -s /cache/node_modules node_modules; else npm init -y >/dev/null && { npm i --no-audit --no-fund playwright@$PLAYWRIGHT >/tmp/npm.log 2>&1 || { echo \"The npm install in the Playwright image failed (playwright@$PLAYWRIGHT):\" >&2; tail -n 40 /tmp/npm.log >&2; exit 3; }; }; fi && node help_shoot.mjs" || status=$?
mkdir -p docs/help/images
# Only this run's pictures are made smaller, so pictures already in the help are not written again.
if command -v pngquant >/dev/null; then pngquant --force --ext .png --quality 70-90 "$work"/out/*.png 2>/dev/null || true; else python3 tools/screenshots/shrink_pictures.py "$work"/out/*.png || true; fi
cp "$work"/out/*.png docs/help/images/ 2>/dev/null || true
[ -d "$work/out/failed" ] && { mkdir -p "${KEEP_FAILED_DIR:-/tmp/help-shots-failed}"; cp "$work"/out/failed/*.png "${KEEP_FAILED_DIR:-/tmp/help-shots-failed}/"; echo "Pictures that failed the mark-up check: ${KEEP_FAILED_DIR:-/tmp/help-shots-failed}"; } || true
echo "Written to docs/help/images. Look at each one before committing."
exit $status
