#!/usr/bin/env bash
# The Reelix API contract Starboard relies on: tools/reelix-contract.sh (B8, the done-check step "contract").
# Runs `run_bench.py contract --json` from the Reelix fork's bench (scripts/bench-rxcat, DASH-818) against a throwaway
# Reelix container: the routes Starboard calls for packs, categories, radio, book series, authors, content import,
# attach and the radio scan must still answer as Starboard expects. Nothing real is read or changed.
#
# The bench is taken from the fork's origin/master (git archive), never from the local checkout, which may be stale.
# When the bench is already up (bench-rxcat-reelix running) it is used and left up; otherwise this starts it and takes
# it down at the end. A lock file serialises runs, since the bench has one port and fixed container names.
# Prints "Not run: <why>" and ends with 0 when it cannot run here (no Reelix checkout or no bench binary); the
# done-check shows that as a note.
#
# Environment: REELIX_SRC (default ~/src/reelix), REELIX_BRANCH (default origin/master), BENCH_TARGET and BENCH_IMAGE
# (as run_bench.py), STARBOARD_PORT_LOCKS (default /mnt/pool/build-cache/port-locks).
set -uo pipefail
src="${REELIX_SRC:-$HOME/src/reelix}"
branch="${REELIX_BRANCH:-origin/master}"
target="${BENCH_TARGET:-/mnt/pool/build-cache/reelix-target-rxhist}"
locks="${STARBOARD_PORT_LOCKS:-/mnt/pool/build-cache/port-locks}"
if ! git -C "$src" cat-file -e "$branch:scripts/bench-rxcat/run_bench.py" 2>/dev/null; then
  echo "Not run: no Reelix fork with scripts/bench-rxcat at $src ($branch)"; exit 0
fi
if [ ! -x "$target/debug/reelix" ]; then
  echo "Not run: no bench binary at $target/debug/reelix (run_bench.py build in the fork)"; exit 0
fi
mkdir -p "$locks"
exec 8>"$locks/bench-rxcat.lock"
flock -w 900 8 || { echo "The Reelix bench stayed busy for 15 minutes" >&2; exit 1; }
git -C "$src" fetch -q origin 2>/dev/null || true
work="$(mktemp -d /mnt/pool/build-cache/reelix-contract.XXXXXX)"
trap 'rm -rf "$work" 2>/dev/null || true' EXIT
git -C "$src" archive "$branch" scripts/bench-rxcat | tar -x -C "$work" || { echo "Could not export the bench from $branch" >&2; exit 1; }
bench="$work/scripts/bench-rxcat/run_bench.py"
export BENCH_DIR="$work/bench" BENCH_TARGET="$target"
mkdir -p "$BENCH_DIR"
started=0
if [ "$(docker inspect -f '{{.State.Running}}' bench-rxcat-reelix 2>/dev/null)" = "true" ] && [ -s /mnt/pool/build-cache/bench-rxcat/api-key ]; then
  export BENCH_DIR=/mnt/pool/build-cache/bench-rxcat  # someone's bench is up: use its key and leave it running
else
  python3 "$bench" down >/dev/null 2>&1 || true  # a half-made bench from a stopped run
  started=1
  # The bench needs two networks. run_bench.py makes them without checking, so when Docker's predefined address pools
  # are full ("all predefined address pools have been fully subnetted") the front network is missing and Reelix fails
  # with "network bench-rxcat-net-front not found". Make them here first, falling back to small fixed subnets outside
  # the predefined pools; run_bench.py then finds them already made, and its "down" removes them by name.
  for spec in "bench-rxcat-net --internal 10.231.231.0/28" "bench-rxcat-net-front - 10.231.231.16/28"; do
    read -r name flag subnet <<<"$spec"; [ "$flag" = - ] && flag=""
    if ! err="$(docker network create $flag "$name" 2>&1 >/dev/null)"; then
      err2="$(docker network create $flag --subnet "$subnet" "$name" 2>&1 >/dev/null)" ||
        { echo "Could not make the bench network $name: $err; with $subnet: $err2" >&2; python3 "$bench" down >/dev/null 2>&1; exit 1; }
    fi
  done
  python3 "$bench" up || { python3 "$bench" down >/dev/null 2>&1; echo "The Reelix bench did not start" >&2; exit 1; }
fi
python3 "$bench" contract; status=$?
[ "$started" = 1 ] && python3 "$bench" down >/dev/null 2>&1
exit $status
