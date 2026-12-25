#!/usr/bin/env bash
# The API and plug-in checks in one command (DASH-281). Run it after every change, before a merge and before a
# release; a change that breaks one is fixed, or becomes a new API version with a deprecation note.
#
#   bash tools/check-api.sh
#
# 1. starboard/openapi.json is what tools/make_openapi.py writes from the route table (nothing undescribed).
# 2. docs/help/developers/api-reference.md is what tools/make_api_reference.py writes from that description.
# 2b. docs/help/llms-full.txt is what tools/make_llms_full.py writes from the developer pages.
# 3. The contract tests: every /api/v1 route against its description, with its scope, right and errors.
# 4. The plug-in tests: manifests, permissions and key scopes, cards, the life cycle and the tester.
# 5. The update smoke test (DASH-424): an example plug-in updated with a settings migration, rolled back, and
#    updated to a version whose health check fails, which goes back by itself. No Docker needed.
# 6. The example plug-ins' smoke test, from the starboard-plugins repository, against this copy of Starboard.
#    It needs Docker and that repository (STARBOARD_PLUGINS, by default ../starboard-plugins or
#    ~/src/starboard-plugins). Without them it says it was not run; SMOKE=required makes that a failure.
#    (DASH-685) It runs on its own clean copy of the repository's main (a temporary git worktree, removed afterwards;
#    STARBOARD_PLUGINS_REF picks another ref), never on the shared checkout, which may be on someone's feature branch.
#    Setting STARBOARD_PLUGINS yourself uses that folder as it is. The test picks its own free ports and container
#    names, so runs at the same time do not clash; SMOKE_STUB_PORT and SMOKE_FIRST_PORT set them by hand.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
cd "$here"

step() { printf '\n== %s\n' "$1"; }

step "API description is up to date"
python3 tools/make_openapi.py --check
step "API reference page is up to date"
python3 tools/make_api_reference.py --check
step "AI-readable developer pages (llms-full.txt) are up to date"
python3 tools/make_llms_full.py --check
step "API compatibility: nothing taken away, older plug-in manifests still pass (DASH-603)"
python3 tools/api_compat.py --check
python3 tools/api_compat.py --frozen
step "Public API: nothing breaking since the last release (oasdiff, DASH-603; says Not run when oasdiff is not installed)"
bash tools/oasdiff-check.sh
step "API contract tests"
python3 -m unittest tests.test_api_v1
step "Plug-in tests"
python3 -m unittest tests.test_plugins tests.test_plugins_admin tests.test_plugin_cards tests.test_plugin_life \
  tests.test_plugin_custom tests.test_plugin_files tests.test_plugin_groups tests.test_plugin_catalogues tests.test_plugin_api_114 tests.test_plugin_api_115 tests.test_plugin_api_115_holding tests.test_plugin_api_117 tests.test_plugin_api_125 tests.test_plugin_api_132 tests.test_plugin_api_133 tests.test_plugin_api_135 tests.test_plugin_api_136 tests.test_plugin_api_137 tests.test_plugin_api_138 tests.test_plugin_api_134 tests.test_card_titles tests.test_old_manifests \
  tests.test_plugin_update tests.test_reelix_updates tests.test_developer_docs

step "Update smoke test: a plug-in from one version to the next and back, with a settings migration and a failing health check"
python3 tools/update_smoke.py

step "Example plug-ins smoke test"
plugins="${STARBOARD_PLUGINS:-}"
if [ -z "$plugins" ]; then
  for d in "$here/../starboard-plugins" "$HOME/src/starboard-plugins"; do
    if [ -f "$d/tools/smoke_test.py" ]; then plugins="$d"; break; fi
  done
fi
if [ -n "$plugins" ] && [ -f "$plugins/tools/smoke_test.py" ] && command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  clean=""; shared="$plugins"
  if [ -z "${STARBOARD_PLUGINS:-}" ]; then
    base="/mnt/pool/build-cache"; [ -d "$base" ] || base="${TMPDIR:-/tmp}"
    clean="$(mktemp -d "$base/smoke-plugins-XXXXXX")"
    git -C "$plugins" fetch -q origin 2>/dev/null || echo "Could not fetch starboard-plugins; using the main it already has."
    if git -C "$plugins" worktree add -q --detach "$clean/plugins" "${STARBOARD_PLUGINS_REF:-origin/main}"; then
      echo "Plug-in smoke test runs on a clean copy of starboard-plugins ${STARBOARD_PLUGINS_REF:-origin/main} ($(git -C "$clean/plugins" rev-parse --short HEAD))."
      plugins="$clean/plugins"
    else
      echo "Could not make a clean copy of starboard-plugins; using $plugins as it is." >&2
    fi
  fi
  rc=0
  (cd "$plugins" && STARBOARD_SRC="$here" python3 tools/smoke_test.py) || rc=$?
  if [ -n "$clean" ]; then
    git -C "$shared" worktree remove --force "$clean/plugins" 2>/dev/null || true
    rmdir "$clean" 2>/dev/null || true
  fi
  [ "$rc" -eq 0 ] || exit "$rc"
elif [ "${SMOKE:-}" = "required" ]; then
  echo "The smoke test could not run: it needs Docker and the starboard-plugins repository (STARBOARD_PLUGINS)." >&2
  exit 1
else
  echo "Not run: it needs Docker and the starboard-plugins repository (set STARBOARD_PLUGINS). Run it before a release."
fi

printf '\nThe API and plug-in checks passed.\n'
