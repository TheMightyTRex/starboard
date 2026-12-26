# shellcheck shell=bash
# Ports for an example server, picked when the run starts (B8): source this file, then call
#
#   reserve_ports "${A11Y_PORT:-}"
#
# It sets PORT. A value given (an environment variable a person set, or the port tools/done_check.py reserved for the
# step) is used as it is. With none, it picks four free ports in a row (PORT to PORT+3: the example server, its made-up
# apps, the sign-in stand-in and the stand-in for rclone's listener) between 19000 and 19999, and holds a lock file for
# them until this script and everything it started have ended, so runs at the same time never share a port.
# The lock files are in STARBOARD_PORT_LOCKS (default /mnt/pool/build-cache/port-locks, or a folder in TMPDIR when that
# cannot be written). tools/done_check.py uses the same folder and the same blocks of four.
reserve_ports() {
  if [ -n "${1:-}" ]; then PORT="$1"; return 0; fi
  local dir="${STARBOARD_PORT_LOCKS:-/mnt/pool/build-cache/port-locks}" base
  if ! { mkdir -p "$dir" 2>/dev/null && [ -w "$dir" ]; }; then
    dir="${TMPDIR:-/tmp}/starboard-port-locks"
    mkdir -p "$dir"
  fi
  for base in $(seq 19000 4 19996); do
    exec {PORT_LOCK_FD}>>"$dir/$base.lock"
    if flock -n "$PORT_LOCK_FD" && python3 -c '
import socket, sys
b = int(sys.argv[1])
held = []
for p in range(b, b + 4):
    s = socket.socket()
    s.bind(("127.0.0.1", p))
    held.append(s)
' "$base" 2>/dev/null; then
      # shellcheck disable=SC2034  # PORT is read by the script that sources this file
      PORT="$base"
      return 0
    fi
    exec {PORT_LOCK_FD}>&-
  done
  echo "No four free ports in a row between 19000 and 19999; set the port by hand" >&2
  return 1
}
