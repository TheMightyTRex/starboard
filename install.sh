#!/usr/bin/env bash
# Install Starboard, or change what it can access. Run from the folder you cloned:  ./install.sh
#
# It says what it is going to do before each step, and asks before giving Starboard any access to this
# computer. Run it again at any time to change your answers; your settings and password stay.
#
#   --native              Run with this computer's Python as a systemd user service, without Docker
#   --port 8095           Port to listen on
#   --local-only          Only this computer can open it (default: your home network too; change it in Settings)
#   --docker              Let Starboard check and install app updates (full control of Docker)
#   --no-docker           Take that away
#   --disk Name=/path     Show free space for a folder on System, Storage (read-only; repeat for more)
#   --no-disks            Show no folders
#   --app-use             Show processor and memory use for each app on System, Monitor (read-only)
#   --no-app-use          Take that away
#   --livetv-folder PATH  Live TV: the folder Jellyfin reads its Live TV playlists and guides from (read-write)
#   --no-livetv           Take that away
#   --disk-health         Set up Disk health reports (installs a timer with sudo; asks for your password)
#   --no-disk-health      Stop reading Disk health reports (and say how to remove the timer)
#   --timezone ZONE       Set this computer's time zone, and Starboard's, such as Europe/London (sudo asks for
#                         your password)
#   --keyboard ID         Set this computer's keyboard layout, such as gb, ie, us, de or fr (the ids in
#                         starboard/places.py; sudo asks for your password)
#   --pool                Set up Drive pools: the pool helper, which joins drives into one folder and looks after
#                         backup drives (installs it with sudo; asks for your password)
#   --no-pool             Stop using the pool helper (and say how to remove it)
#   --no-starter          Do not run the set-up helper (starter.sh), which starts the apps and makes the set-up's
#                         changes for the browser; without it, the Run first window or a command does that.
#                         It stays off, updates included, until --starter
#   --main                Follow the main branch, with changes not released yet (for testing); saved in .env, so
#                         ./update.sh follows it too. A first install otherwise gets the newest release (DASH-416)
#   --releases            Follow releases again after --main (the next ./update.sh installs the newest release)
#   --yes                 Do not ask: use the options above, and your last answers (or No) for the rest
#   --start-apps          Download and start the apps the set-up wrote in data/stack, then stop
#   --terminal            Finish set-up here in the terminal (password, apps, download hours), with no browser:
#                         for a server with no desktop. Run it again later with: python3 -m starboard.terminal_setup
#   --plain               Plain lines with no boxes, colour or redrawing, for software that reads text aloud
#                         (the same as STARBOARD_PLAIN=1)
#
# In a terminal it is drawn like the Run first script and the terminal set-up (lib/terminal-frame.sh, the rules in
# the design system's docs/TERMINAL.md): a heading box and progress bar, one question at a time with numbered
# answers, a bar for each job, help with ?, feedback with f, and plain lines for screen readers. Every way it can
# stop has an error number (IN-01 and so on), explained on the help page Run first and installer error numbers.
# Your settings go in ./data and .env, which git ignores.
set -uo pipefail

ERR_URL="https://themightytrex.github.io/starboard/help/topics/run-first-errors.html"
# How this run stopped, for the Run first script (DASH-147): the error number, or "stopped" when the person chose to
# stop (the frame's q and Ctrl+C), so Run first ends on this number rather than adding RF-40 of its own. The terminal
# set-up writes there too. Without Run first it is a file of our own, so the terminal set-up can still say.
STOP_FILE="${STARBOARD_ERROR_FILE:-}"
# The address goes on a line of its own, so it is never cut and copies whole (TERMINAL.md, Questions).
err() {
  printf 'Error %s. What it means and how to fix it:\n%s#%s\n' "$1" "$ERR_URL" "$(printf '%s' "$1" | tr 'A-Z' 'a-z')"
  [ -z "$STOP_FILE" ] || printf '%s\n' "$1" > "$STOP_FILE" 2>/dev/null || true
}
cd "$(dirname "$(readlink -f "$0")")" || { echo "Stopped: the Starboard folder cannot be opened" >&2; err IN-35 >&2; exit 1; }

MODE=docker
PORT=8095
NETWORK=1
ASK=1
DOCKER=""
HEALTH=""
TIMEZONE=""  # DASH-259: the location and keyboard the set-up chose, when this computer has others
KEYBOARD=""
POOL=""
STARTER=1
STARTER_SAID=0  # --starter or --no-starter given this time; otherwise an earlier --no-starter (data/starter-off) stands
APPUSE=""
LIVETV="-"
TERMINAL=0
DISKS_GIVEN=0
DISKS=()
START_APPS=0
CHANNEL=""  # DASH-416: release (the default) or main, from --main and --releases, else .env's STARBOARD_CHANNEL
ARGS=("$@")
while [ $# -gt 0 ]; do
  case "$1" in
    --native) MODE=native ;;
    --port) PORT="${2:?--port needs a number}"; shift ;;
    --local-only) NETWORK=0 ;;
    --docker) DOCKER=1 ;;
    --no-docker) DOCKER=0 ;;
    --disk) DISKS+=("${2:?--disk needs Name=/path}"); DISKS_GIVEN=1; shift ;;
    --no-disks) DISKS=(); DISKS_GIVEN=1 ;;
    --livetv-folder) LIVETV="${2:?--livetv-folder needs a folder}"; shift ;;
    --no-livetv) LIVETV="" ;;
    --app-use) APPUSE=1 ;;
    --no-app-use) APPUSE=0 ;;
    --disk-health) HEALTH=1 ;;
    --timezone) TIMEZONE="${2:?--timezone needs a time zone such as Europe/London}"; shift ;;
    --keyboard) KEYBOARD="${2:?--keyboard needs a keyboard such as gb}"; shift ;;
    --no-disk-health) HEALTH=0 ;;
    --pool) POOL=1 ;;
    --no-pool) POOL=0 ;;
    --no-starter) STARTER=0; STARTER_SAID=1 ;;
    --starter) STARTER=1; STARTER_SAID=1 ;;
    --yes) ASK=0 ;;
    --terminal) TERMINAL=1 ;;
    --start-apps) START_APPS=1 ;;
    --plain) export STARBOARD_PLAIN=1 ;;
    --main) CHANNEL=main ;;
    --releases) CHANNEL=release ;;
    -h|--help) sed -n '2,38p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; err IN-01 >&2; exit 2 ;;
  esac
  shift
done
[ -t 0 ] || ASK=0
[ "$TERMINAL" = 0 ] || [ -t 0 ] || { echo "Stopped: --terminal needs a terminal to enter answers in" >&2; err IN-02 >&2; exit 2; }
[ "$(id -u)" -ne 0 ] || { echo "Stopped: run this as your normal user, not root" >&2; err IN-04 >&2; exit 1; }

# DASH-416: a first install (no .env yet) from a clone of the main branch gets the newest release, as ./update.sh
# installs it, so it never runs changes that are not released yet; --main keeps main, for testing. After the first
# install only ./update.sh moves the version. The newest release's own install.sh then runs, from the start: this
# function is read whole before the checkout changes the file.
[ -n "$CHANNEL" ] || CHANNEL="$( [ -f .env ] && sed -n 's/^STARBOARD_CHANNEL=//p' .env | tail -n 1)"
[ "$CHANNEL" = main ] || CHANNEL=release
# newest-release-begin (tests/test_release_checkout.py runs it on its own)
newest_release() {
  local tag
  [ ! -f .env ] && [ "$CHANNEL" = release ] && [ -z "${STARBOARD_RELEASE_PICKED:-}" ] && [ -d .git ] || return 0
  command -v git >/dev/null || return 0
  git fetch -q --tags origin 2>/dev/null || true  # offline: the tags the clone already has
  tag="$(git tag -l 'v[0-9]*' --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | head -n 1)"
  [ -n "$tag" ] || return 0
  [ "$(git rev-parse HEAD)" != "$(git rev-parse "refs/tags/$tag^{commit}")" ] || return 0
  if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "Files in this folder have been changed, so the installer stays on this version instead of release $tag."
    return 0
  fi
  echo "Getting release $tag, the newest (run ./install.sh --main to test the main branch instead)."
  git -c advice.detachedHead=false checkout -q "$tag" || { echo "Release $tag could not be checked out, so this version is installed."; return 0; }
  STARBOARD_RELEASE_PICKED=1 exec bash "$0" "${ARGS[@]+"${ARGS[@]}"}"
}
# newest-release-end
newest_release

# Added to the docker group a moment ago (by Run first, say) but this sign-in does not know it yet: start again with
# that group, as Run first does, rather than stop with IN-22 and ask for a sign-out. Newer systems may have no sg.
if [ "$MODE" = docker ] && [ -z "${STARBOARD_REGROUPED:-}" ] && command -v docker >/dev/null 2>&1 \
   && ! docker info >/dev/null 2>&1 \
   && id -nG "$(id -un)" 2>/dev/null | tr ' ' '\n' | grep -qx docker \
   && ! id -nG | tr ' ' '\n' | grep -qx docker; then
  export STARBOARD_REGROUPED=1
  if command -v sg >/dev/null 2>&1; then
    exec sg docker -c "$(printf '%q ' "$0" "${ARGS[@]+"${ARGS[@]}"}")"
  elif [ -t 0 ] || sudo -n true 2>/dev/null; then
    # sudo's own prompt says nothing about why: say it first, wrapped to the window (TERMINAL.md, Questions).
    if ! sudo -n true 2>/dev/null; then
      width="$(tput cols 2>/dev/null || echo 80)"; [ "$width" -gt 20 ] 2>/dev/null || width=80
      printf '%s\n' "Your user is now allowed to use Docker. To use that now, without signing out, sudo asks for the password you use to sign in to this computer, once (nothing shows as you type)." \
        | fold -s -w $(( width - 1 ))
    fi
    # The settings go by name through env: sudo-rs (Ubuntu 26.04) ignores --preserve-env, and without
    # STARBOARD_REGROUPED, STARBOARD_PLAIN and STARBOARD_ERROR_FILE the second run loses accessible mode and its
    # error number.
    keep=(); for v in $(compgen -e); do case "$v" in STARBOARD_*|TERM|COLORTERM|NO_COLOR|LANG|LC_*|PATH|HOME) keep+=("$v=${!v}") ;; esac; done
    exec sudo -u "$(id -un)" -g docker -- env "${keep[@]}" "$0" "${ARGS[@]+"${ARGS[@]}"}"
  fi
fi

# The frame: answers come from the terminal; with --yes, or with no terminal, nothing is asked and plain lines are
# written (the Run first window keeps them in its log).
IN=""; [ "$ASK" = 1 ] && IN=/dev/tty
# With --yes there are no questions, but a real window still gets the boxed frame and its job bars.
TTY=""; [ -t 1 ] && [ -r /dev/tty ] && { : < /dev/tty; } 2>/dev/null && TTY=/dev/tty
PLAIN="${STARBOARD_PLAIN:+1}"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/starboard-install.XXXXXX")" || { echo "Stopped: no temporary folder" >&2; err IN-36 >&2; exit 1; }
[ -n "$STOP_FILE" ] || STOP_FILE="$WORK/stopped-with"
LOG="$WORK/install.log"
: > "$LOG"
APP_VERSION="$(cat VERSION 2>/dev/null || echo unknown)"
STEPS=1
TITLES=("" "Starboard installer")
FEEDBACK_WHO="Installer"
# Starboard's own feedback flow (starboard/terminal_setup.py --feedback), used by the shared frame's f and r keys once
# Starboard is on this computer; before that, the frame shows a link instead.
app_feedback() {
  local dir="${FEEDBACK_DIR:-.}" extra=()
  command -v python3 >/dev/null && [ -f "$dir/starboard/terminal_setup.py" ] || return 1
  finish
  [ -z "$1" ] || extra+=(--problem "$1")
  [ "$FANCY" = 1 ] || extra+=(--plain)
  ( cd "$dir" && python3 -m starboard.terminal_setup --feedback "$FEEDBACK_WHO|$STEP|${TITLES[$STEP]}" "${extra[@]}" < "$IN" )
  return 0
}
# shellcheck source=lib/terminal-frame.sh
. lib/terminal-frame.sh

# fail CODE "reason": stops here, before or between jobs, with the reason and its error number.
fail() {
  finish
  echo
  printf 'Stopped: %s\n' "$2" | fold -s -w $(( COLS > 20 ? COLS - 1 : 79 ))
  err "$1"
  exit 1
}
# stop CODE "reason": inside a job (a subshell). The reason goes to the job's caller, which shows it under the bar.
stop() { printf '%s|%s\n' "$1" "$2" > "$WORK/reason"; echo "Stopped: $2"; exit 1; }
# job "name" function: runs one job with its bar; when it fails, its reason and error number go under the bar, with
# Try again (recommended), Show the details or Stop.
JOB_N=0
JOB_OF=1
JOBS_INTRO=""
# progress_note "state" "name": one line for the browser's pop-up, when the Run first window asked for it
# (STARBOARD_PROGRESS names the file). Written whole each time, so the page never reads half a line.
progress_note() {
  [ -n "${STARBOARD_PROGRESS:-}" ] || return 0
  local name="${2//\\/}"; name="${name//\"/}"
  printf '{"state": "%s", "n": %s, "of": %s, "name": "%s"}\n' "$1" "$JOB_N" "$JOB_OF" "$name" > "$STARBOARD_PROGRESS.new" \
    && mv -f "$STARBOARD_PROGRESS.new" "$STARBOARD_PROGRESS"
}
job() {
  local name="$1" fn="$2" code reason
  JOB_N=$(( JOB_N + 1 ))
  while :; do
    rm -f "$WORK/reason"
    progress_note running "$name"
    work "$name" "$fn" "$JOB_N" "$JOB_OF" && { progress_note ok "$name"; return 0; }
    progress_note failed "$name"
    code="IN-29"; reason="Something went wrong while ${name,}."
    if [ -s "$WORK/reason" ]; then IFS='|' read -r code reason < "$WORK/reason"; fi
    job_failed "$name" "${reason^}" "" "$code"
    [ "$FANCY" = 1 ] && { jobs_page "$STEP" "$JOBS_INTRO"; say ""; }
  done
}

env_value() {
  if [ -f .env ]; then sed -n "s/^$1=//p" .env | tail -n 1; fi
}
yes_or_no() { if [ "$1" = 1 ]; then echo 1; else echo 2; fi; }  # the answer number for a yes (1) or no (2) value
last() { [ "$1" = "$2" ] && printf ' (your last answer)'; }

# Starting the apps the set-up wrote (data/stack) ---------------------------------------------------------------
# Starboard starts them itself only when it has Docker access, which is off unless the person says yes, so the
# installer does it: after the terminal set-up, or with --start-apps when the browser set-up asks the Run first
# window. Folders are made, and given to the apps' user, with Starboard's own helper image, the same way Starboard
# does it, so no sudo is needed.
SA_ENV=data/stack/.env
SA_FILE=data/stack/compose.yaml
sa_dirs() {
  local key dir
  SA_DIRS=()
  for key in CONFIG_DIR DATA_DIR; do
    dir="$(sed -n "s/^$key=//p" "$SA_ENV" | tail -n 1)"; dir="${dir//\'/}"
    [[ "$dir" =~ ^/[A-Za-z0-9._/-]{1,250}$ ]] && [[ "$dir/" != *"/../"* ]] || return 1
    SA_DIRS+=("$dir")
  done
  SA_PUID="$(sed -n 's/^PUID=//p' "$SA_ENV" | tail -n 1)"; SA_PGID="$(sed -n 's/^PGID=//p' "$SA_ENV" | tail -n 1)"
  [[ "$SA_PUID" =~ ^[0-9]+$ ]] || SA_PUID="$(id -u)"; [[ "$SA_PGID" =~ ^[0-9]+$ ]] || SA_PGID="$(id -g)"
  SA_HELPER="$(sed -n 's/^HELPER_IMAGE = "\(.*\)"$/\1/p' starboard/containers.py)"
  SA_TOTAL="$(grep -c '^    container_name:' "$SA_FILE" || true)"
}
helped() {  # helped "shell command": run as root in the helper, with each apps' folder's nearest existing parent
  local binds=() d top
  for d in "${SA_DIRS[@]}"; do top="$d"; while [ ! -e "$top" ]; do top="$(dirname "$top")"; done; binds+=(-v "$top:$top"); done
  docker run --rm "${binds[@]}" --entrypoint sh "$SA_HELPER" -c "$1"
}
sa_folders() {
  # Each app's own settings folder too, before it starts: an app given a folder owned by root can stop at once
  # (Seerr does: "EACCES: permission denied, mkdir '/app/config/logs/'"). And every folder the apps use inside the
  # media folder (data/stack/folders.txt, from Install apps): Reelix does not make its library folders itself.
  local subs more
  subs="$(grep -o '\${CONFIG_DIR}/[A-Za-z0-9._-]*' "$SA_FILE" | grep -v -- '-db$' | sort -u | sed "s#^\${CONFIG_DIR}#${SA_DIRS[0]}#; s#.*#'&'#" | paste -sd' ' -)"
  more="$(grep -E '^/[A-Za-z0-9._/-]{1,250}$' data/stack/folders.txt 2>/dev/null | grep -v -- '/\.\./' | grep -F -- "${SA_DIRS[1]}/" \
    | sed "s#.*#'&'#" | paste -sd' ' - || true)"
  helped "mkdir -p '${SA_DIRS[0]}' '${SA_DIRS[1]}' $subs $more && chown $SA_PUID:$SA_PGID '${SA_DIRS[0]}' '${SA_DIRS[1]}' $subs $more" \
    || stop IN-31 "Starboard could not make the apps' folders, ${SA_DIRS[*]}."
}
sa_seed() {
  # First settings files Starboard wrote (data/stack/seed/<app>/<file>, such as SABnzbd's port and folders): each
  # goes in the app's settings folder only when the app has none yet, so your own settings are never replaced.
  local seed app_dir name top sab_key
  for seed in data/stack/seed/*/*; do
    [ -f "$seed" ] || continue
    app_dir="$(basename "$(dirname "$seed")")"; name="$(basename "$seed")"
    [[ "$app_dir" =~ ^[a-z0-9-]+$ ]] && [[ "$name" =~ ^[A-Za-z0-9._-]+$ ]] || continue
    name="${name//__//}"  # "__" is a folder: config__config.yaml goes in config/config.yaml (Bazarr)
    top="${SA_DIRS[0]}/$app_dir"
    docker run --rm -i -v "${SA_DIRS[0]}:${SA_DIRS[0]}" --entrypoint sh "$SA_HELPER" -c \
      "[ -e '$top/$name' ] || { mkdir -p \"\$(dirname '$top/$name')\" && cat > '$top/$name' && chmod 600 '$top/$name' && chown $SA_PUID:$SA_PGID '$top' \"\$(dirname '$top/$name')\" '$top/$name'; }" \
      < "$seed" >/dev/null 2>&1 || echo "Could not give $app_dir its first settings; it starts with its own."
  done
  # Live TV fix (DASH-169): when compose.yaml points Jellyfin at the wrapper, it goes in Jellyfin's settings folder
  # from Starboard's own copy (starboard/ffmpeg-wrap.sh, not data/stack), replacing an older one, with ffprobe as a
  # link to it. Without it Jellyfin could not find FFmpeg, so a failure stops here.
  if grep -qF 'FFMPEG_PATH: "/config/ffmpeg-wrap/ffmpeg"' "$SA_FILE"; then
    top="${SA_DIRS[0]}/jellyfin/ffmpeg-wrap"
    docker run --rm -i -v "${SA_DIRS[0]}:${SA_DIRS[0]}" --entrypoint sh "$SA_HELPER" -c \
      "mkdir -p '$top' && cat > '$top/ffmpeg' && chmod 755 '$top/ffmpeg' && ln -sfn ffmpeg '$top/ffprobe' && chown -h $SA_PUID:$SA_PGID '${SA_DIRS[0]}/jellyfin' '$top' '$top/ffmpeg' '$top/ffprobe'" \
      < starboard/ffmpeg-wrap.sh >/dev/null 2>&1 || stop IN-34 "Starboard could not give Jellyfin its Live TV wrapper in $top."
  fi
  # SABnzbd keeps the API key in its own settings, which stay when it is taken away and added again: Starboard is
  # given the key SABnzbd really has, so Starboard and Reelix can still use it.
  if [ -f data/stack/seed/sabnzbd/sabnzbd.ini ] && grep -q '^SABNZBD_API_KEY=' "$SA_ENV"; then
    sab_key="$(docker run --rm -v "${SA_DIRS[0]}:${SA_DIRS[0]}:ro" --entrypoint sh "$SA_HELPER" -c \
      "sed -n 's/^api_key *= *//p' '${SA_DIRS[0]}/sabnzbd/sabnzbd.ini' 2>/dev/null | head -n 1" 2>/dev/null | tr -d '\r')"
    if [[ "$sab_key" =~ ^[0-9A-Za-z]{16,64}$ ]] && ! grep -qx "SABNZBD_API_KEY=$sab_key" "$SA_ENV"; then
      sed -i "s/^SABNZBD_API_KEY=.*/SABNZBD_API_KEY=$sab_key/" "$SA_ENV"
    fi
  fi
  # Settings, Set up your server, Your install moving from SABnzbd to NZBGet when Starboard has no Docker access: it cannot read
  # SABnzbd's settings itself, so they are copied for it into data/stack (only your user can read the copy), and
  # Starboard moves the Usenet servers into NZBGet, then removes the copy.
  if [ -f data/stack/want-sab-servers ]; then
    if [ -s "${SA_DIRS[0]}/sabnzbd/sabnzbd.ini" ]; then
      (umask 077; helped "cat '${SA_DIRS[0]}/sabnzbd/sabnzbd.ini'" > data/stack/sab-servers.ini) 2>/dev/null || rm -f data/stack/sab-servers.ini
    fi
    rm -f data/stack/want-sab-servers
  fi
}
# How far Downloading and starting has got, after the timer: apps whose image is on this computer, then apps
# running (the same words as the browser set-up's Start step).
sa_count() {
  local have=0 img running
  for img in $SA_IMAGES; do docker image inspect "$img" > /dev/null 2>&1 && have=$(( have + 1 )); done
  [ "${SA_NOW:-0}" -gt 0 ] || return 0
  if [ "$have" -lt "$SA_NOW" ]; then echo "$have of $SA_NOW installed"; return; fi
  running="$(docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" ps -q --status running 2>/dev/null | wc -l)"
  echo "$running of $SA_NOW running"
}
sa_up() {
  # A download that breaks off (the connection reset, a timeout) is tried again, twice, after a pause: Docker keeps
  # what it has, so each try carries on from there.
  local try status=0 running
  for try in 1 2 3; do
    status=0
    docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" up -d --quiet-pull --remove-orphans > "$WORK/up.log" 2>&1 || status=$?
    cat "$WORK/up.log"
    [ "$status" != 0 ] && [ "$try" -lt 3 ] && grep -qiE 'connection reset|timeout|timed out|TLS handshake|unexpected EOF|i/o timeout|no such host|temporary failure|503|502|429 Too Many' "$WORK/up.log" || break
    echo "The download broke off. Trying again in 20 seconds (try $(( try + 1 )) of 3)."
    sleep 20
  done
  date +%s > data/stack/started-at  # Starboard waits for this to finish a change made in Settings, Set up your server, Your install
  # Folders Docker made for the apps are owned by root: give them to the apps' user, as Starboard's helper does.
  # Not a database's folder (jellystat-db, storyarr-db): the database owns it, and changing it while the database
  # sets itself up leaves it unfinished ("no pg_hba.conf entry").
  helped "for d in '${SA_DIRS[0]}'/* '${SA_DIRS[1]}'/media '${SA_DIRS[1]}'/downloads; do case \"\$d\" in *-db) continue ;; esac; [ -d \"\$d\" ] && chown $SA_PUID:$SA_PGID \"\$d\"; done; true" || true
  reelix_tokens  # Reelix may be running even when another app is not
  # The apps running now, one name a line, for the terminal set-up: it waits for these to answer, and not for an app
  # that did not start, such as one behind a VPN that has not connected (DASH-151).
  # Look again a few seconds later (DASH-235): an app that keeps restarting, such as a VPN given a wrong key, can
  # count as running just after it starts. One still restarting then is a problem, named in IN-33.
  sleep 10
  restarting="$(docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" ps --status restarting --format '{{.Name}}' 2>/dev/null | paste -sd, - | sed 's/,/, /g')"
  docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" ps --status running --format '{{.Name}}' \
    > data/stack/running.txt 2>/dev/null || rm -f data/stack/running.txt
  # The VPN did not connect (VM test F5): the apps that download through it wait for it on purpose, so nothing leaks
  # outside it. Say so, rather than only "some did not start".
  if grep -qiE 'container gluetun is unhealthy|dependency failed to start: container gluetun' "$WORK/up.log" 2>/dev/null \
     || [[ ", $restarting," == *", gluetun,"* ]]; then
    running="$(docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" ps -q --status running 2>/dev/null | wc -l)"
    stop IN-33 "the VPN did not connect, so the apps that download through it did not start ($running of $SA_TOTAL apps are running). Check the VPN's details in the set-up's VPN step, then try again."
  fi
  if [ -n "$restarting" ] && [ "$status" = 0 ]; then
    running="$(grep -c . data/stack/running.txt 2>/dev/null || echo 0)"
    stop IN-33 "$running of $SA_TOTAL apps are running; $restarting keeps restarting. Show the details for the last lines Docker wrote, fix what they say, then try again."
  fi
  if [ "$status" != 0 ]; then
    running="$(docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" ps -q --status running 2>/dev/null | wc -l)"
    stop IN-33 "$running of $SA_TOTAL apps are running; some did not start. Show the details for the last lines Docker wrote, fix what they say, then try again."
  fi
}
# Reelix's one-time set-up token and qBittorrent's first password are only in their logs, which only Docker can read:
# they go into data/stack/reelix-setup.json (only your user can read it) for Starboard's Reelix set-up, which then
# makes Reelix's admin account and gives qBittorrent a lasting password. Starboard removes the file when it is done.
reelix_tokens() {
  local note=data/stack/reelix-setup.json token="" qb="" i
  [ -s "$note" ] || return 0
  for i in $(seq 1 40); do
    # Either of Reelix's ways of writing it: its start-up banner (setup token: X) or a later line (setup_token=X),
    # with any colour codes taken out first, as Starboard reads it (reelix_setup._TOKEN, DASH-96).
    token="$(docker logs reelix 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | grep -oE 'setup[ _]token[:=] ?[A-Za-z0-9_-]{8,200}' | tail -n 1 | sed -E 's/^setup[ _]token[:=] ?//')"
    [ -n "$token" ] && break
    sleep 3
  done
  qb="$(docker logs qbittorrent 2>&1 | grep -o 'temporary password is provided for this session: [^ ]*' | tail -n 1 | awk '{print $NF}')"
  python3 -I - "$note" "$token" "$qb" <<'PY'
import json, os, sys
path, token, qb = sys.argv[1:4]
with open(path, encoding="utf-8") as f:
    info = json.load(f)
if token:
    info["token"] = token
if qb:
    info["qbittorrent_password"] = qb
fd = os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w", encoding="utf-8") as f:
    json.dump(info, f)
os.replace(path + ".new", path)
PY
  if [ -n "$token" ]; then echo "Reelix is ready to be set up."; else echo "Reelix has not printed its set-up token yet."; fi
}
start_apps() {
  local problems running line
  STEPS=1; TITLES=("" "Start your apps" "Done")
  STEP=1
  page 1
  if [ ! -s "$SA_FILE" ] || [ ! -s "$SA_ENV" ]; then
    para "There are no apps to start: the set-up has not written them."
    finish; return 0
  fi
  sa_dirs || fail IN-30 "the apps' folder in $SA_ENV is not one Starboard can use"
  # The Starboard container can write data/stack, so the file is checked with Starboard's own rules before anything
  # starts: catalogue images only, no privileged containers or host access, folders inside the settings and media
  # folders (starboard/compose_check.py). From a terminal, a person can still choose to start what it lists.
  if ! problems="$(docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" config --format json 2>/dev/null \
      | python3 -m starboard.compose_check "$SA_ENV" 2>&1)"; then
    note "The set-up file (data/stack/compose.yaml) has things Starboard did not write:"
    while IFS= read -r line; do hang "    - " "" "$line"; done <<< "$problems"
    if [ -n "$IN" ] && [ -z "${STARTER_RUN:-}" ]; then
      until choose "Start it anyway? Only if you added these yourself." 1 \
"Starboard checks the apps' file before starting them, because the Starboard container can write it. Start it only if you changed it yourself and know why." \
        "No, start nothing (recommended)" "Yes, start it: I added these myself"; do :; done
      [ "$CHOICE" = 2 ] || fail IN-32 "the set-up file has things Starboard did not write, so nothing was started"
    else
      fail IN-32 "the set-up file has things Starboard did not write, so nothing was started. If you added these yourself, run ./install.sh --start-apps in a terminal to choose"
    fi
  fi
  JOBS_INTRO="Downloading $SA_TOTAL apps and starting them. On a slow connection this can take 20 minutes or more."
  para "$JOBS_INTRO"
  say ""
  JOB_N=0; JOB_OF=3
  job "Making the apps' folders" sa_folders
  job "Giving the apps their first settings" sa_seed
  # One line per app that starts now (not the "later" ones), so two apps on one image both count.
  SA_IMAGES="$(docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" config --images 2>/dev/null)"
  SA_NOW="$(printf '%s\n' "$SA_IMAGES" | grep -c . || true)"
  JOB_COUNT=sa_count
  job "Downloading and starting $SA_TOTAL apps" sa_up
  JOB_COUNT=""; COUNT_NOW=""
  running="$(docker compose -p media-stack -f "$SA_FILE" --env-file "$SA_ENV" ps -q --status running 2>/dev/null | wc -l)"
  say ""
  ok "$running of $SA_TOTAL apps are running. Open Starboard to check them."
  finish
}
# Docker is a requirement: Starboard's apps always run in it, with --native too. When it or Docker Compose is missing,
# the installer adds it, as Run first does, then carries on in the same run (owner, 10 November 2026). IN-07 and
# IN-08 are left for when installing it fails.
# shellcheck source=/dev/null
docker_os() { (. /etc/os-release 2>/dev/null; printf '%s %s\n' "${ID:-}" "${ID_LIKE:-}"); }
# dwork "name" "command": one of the Docker steps, numbered for the bar (work needs its place: n of).
DW_N=0
dwork() { DW_N=$(( DW_N + 1 )); work "$1" "$2" "$DW_N" 4; }
install_docker() {
  local os pkg=""
  os="$(docker_os)"
  command -v apt-get >/dev/null && pkg=apt
  command -v dnf >/dev/null && pkg=${pkg:-dnf}
  [ -n "$pkg" ] || fail IN-07 "Docker is needed, and this computer has neither apt nor dnf to install it with. Install Docker, then run this again"
  [ -t 0 ] || sudo -n true 2>/dev/null || fail IN-07 "Docker is needed. Run this in a terminal, so sudo can ask for your password, or install Docker first"
  para "Starboard's apps run in Docker, which is not on this computer yet, so the installer adds it now. sudo asks for the password you use to sign in to this computer, once (nothing shows as you type)."
  sudo -v || fail IN-07 "Docker is needed, and sudo did not get the password. Run this again, or install Docker first"
  if ! command -v docker >/dev/null; then
    if [ "$pkg" = apt ] && { [[ " $os " == *" linuxmint "* ]] || ! command -v curl >/dev/null; }; then
      dwork "Updating the list of software" "sudo apt-get update" || fail IN-07 "the list of software could not be updated"
      dwork "Installing Docker and Docker Compose" "sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io docker-compose-v2" \
        || fail IN-07 "Docker could not be installed"
    else
      dwork "Downloading Docker's installer" "curl -fsSL https://get.docker.com -o $WORK/get-docker.sh" || fail IN-07 "Docker's installer could not be downloaded"
      dwork "Installing Docker and Docker Compose" "sudo sh $WORK/get-docker.sh" || fail IN-07 "Docker could not be installed"
    fi
  elif ! docker compose version >/dev/null 2>&1; then
    case "$pkg" in
      apt) if [[ " $os " == *" ubuntu "* || " $os " == *" linuxmint "* ]]; then
             dwork "Installing Docker Compose" "sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y docker-compose-v2" || fail IN-08 "Docker Compose could not be installed"
           else
             dwork "Installing Docker Compose" "sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y docker-compose-plugin" || fail IN-08 "Docker Compose could not be installed"
           fi ;;
      dnf) dwork "Installing Docker Compose" "sudo dnf install -y docker-compose-plugin" || fail IN-08 "Docker Compose could not be installed" ;;
    esac
  fi
  if command -v systemctl >/dev/null; then dwork "Starting Docker" "sudo systemctl enable --now docker" || fail IN-07 "Docker could not be started"; fi
  if ! id -nG "$(id -un)" | tr ' ' '\n' | grep -qx docker; then
    dwork "Allowing your user to use Docker" "sudo usermod -aG docker $(id -un)" || fail IN-07 "your user could not be allowed to use Docker"
  fi
  ok "Docker and Docker Compose are installed."
  # This sign-in does not know the new group yet: carry on within it, as the start of this script does.
  if ! docker info >/dev/null 2>&1 && [ -z "${STARBOARD_REGROUPED:-}" ]; then
    export STARBOARD_REGROUPED=1
    finish
    if command -v sg >/dev/null 2>&1; then
      exec sg docker -c "$(printf '%q ' "$0" "${ARGS[@]+"${ARGS[@]}"}")"
    fi
    exec sudo -u "$(id -un)" -g docker env STARBOARD_REGROUPED=1 "$0" "${ARGS[@]+"${ARGS[@]}"}"
  fi
}
if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
  install_docker
fi
if [ "$START_APPS" = 1 ]; then
  start_apps
  exit $?
fi

# Checks before anything is asked -------------------------------------------------------------------------------

[[ "$PORT" =~ ^[0-9]+$ ]] && [ "$PORT" -ge 1 ] && [ "$PORT" -le 65535 ] || fail IN-03 "the port must be a number from 1 to 65535"
command -v git >/dev/null || fail IN-05 "install git first"
[ -d .git ] || fail IN-06 "run this inside a git clone of Starboard, so ./update.sh can update it later"
if [ "$MODE" = docker ]; then
  command -v docker >/dev/null || fail IN-07 "Docker could not be installed. Install it, then run this again"
  docker compose version >/dev/null 2>&1 || fail IN-08 "Docker Compose could not be installed. Install it, then run this again"
  READY="Docker and Docker Compose are installed."
else
  command -v python3 >/dev/null || fail IN-09 "install Python 3.10 or newer first"
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || fail IN-09 "Python 3.10 or newer is needed"
  command -v systemctl >/dev/null || fail IN-10 "--native needs systemd"
  READY="Python and systemd are installed."
fi

NAME=""
# The name is asked in the set-up, beside the password, in the browser and the terminal alike.
[ -f data/config.json ] || NAME="Starboard"
# A new install asks only what Starboard needs to start: the home network and Docker. Everything that depends on
# where the media goes (folders to show, Live TV, disk health) is asked in Starboard's set-up, after Storage, and
# these questions come back when you run the installer again. Drive pools are offered here when there is more
# than one extra drive, because the pool helper runs on this computer with sudo.
FIRST=0
[ -f data/config.json ] || FIRST=1
LATER=1
[ "$ASK" = 1 ] && [ "$FIRST" = 0 ] || LATER=0
# Drives besides the one the system is on.
extra_drives() {
  command -v lsblk >/dev/null || { echo 0; return; }
  lsblk -dn -o NAME,TYPE 2>/dev/null | awk '$2 == "disk" {print $1}' | while read -r d; do
    lsblk -n -o MOUNTPOINTS "/dev/$d" 2>/dev/null | grep -qxE '/|/boot(/efi)?' || echo "$d"
  done | wc -l
}

# Saved answers are the defaults; things set up by hand are left alone, and said so on the install step.
NOTES=()
[ -f data/config.json ] && [ "$NETWORK" = 0 ] && \
  NOTES+=("--local-only applies to a new install only. Starboard is already set up, so change who can open it in Settings, People and access, Who can open the dashboard. It takes effect at once.")
ASK_DOCKER=0
if [ "$MODE" = docker ]; then
  if [ -z "$DOCKER" ]; then ASK_DOCKER=$ASK; DOCKER="$(env_value STARBOARD_ALLOW_DOCKER)"; DOCKER="${DOCKER:-0}"; fi
else
  DOCKER=0
fi
ASK_APPUSE=0
if [ -z "$APPUSE" ]; then ASK_APPUSE=$LATER; APPUSE="$(env_value STARBOARD_ALLOW_APPUSE)"; APPUSE="${APPUSE:-0}"; fi
ASK_LIVETV=0
if [ "$LIVETV" = "-" ]; then ASK_LIVETV=$LATER; LIVETV="$(env_value STARBOARD_LIVETV_PATH)"; fi
ASK_DISKS=0
if [ "$DISKS_GIVEN" = 0 ]; then
  hand="$(env_value STARBOARD_DISKS)"; saved="$(env_value STARBOARD_DISK_PATHS)"
  if [ -n "$hand" ] && [ -z "$saved" ]; then
    NOTES+=("Free space: you set up folders by hand (STARBOARD_DISKS), so the installer leaves them as they are.")
    DISKS_GIVEN=skip
  else
    IFS=',' read -r -a DISKS <<< "$saved"
    ASK_DISKS=$LATER
  fi
fi
ASK_HEALTH=0
if [ -z "$HEALTH" ]; then
  previous="$(env_value STARBOARD_ALLOW_HEALTH)"; HEALTH="${previous:-0}"
  if [ -n "$(env_value STARBOARD_SMART_DIR)" ] && [ -z "$previous" ]; then
    NOTES+=("Disk health: you set up reports by hand (STARBOARD_SMART_DIR), so the installer leaves them as they are.")
    HEALTH=skip
  else
    ASK_HEALTH=$LATER
  fi
fi
ASK_POOL=0
if [ -z "$POOL" ]; then
  previous="$(env_value STARBOARD_ALLOW_POOL)"; POOL="${previous:-0}"
  if [ -n "$(env_value STARBOARD_POOL_DIR)" ] && [ -z "$previous" ]; then
    NOTES+=("Disk pools: you set up the pool helper by hand (STARBOARD_POOL_DIR), so the installer leaves it as it is.")
    POOL=skip
  elif [ "$ASK" = 1 ] && { [ "$FIRST" = 0 ] || [ "$(extra_drives)" -ge 2 ]; }; then
    ASK_POOL=1
  fi
fi
ASK_NETWORK=0
[ "$ASK" = 1 ] && [ "$FIRST" = 1 ] && [ "$NETWORK" = 1 ] && ASK_NETWORK=1
FROM_RUN_FIRST="${STARBOARD_FROM_RUN_FIRST:-}"

# The steps, one question each --------------------------------------------------------------------------------

step_welcome() {
  page "$STEP"
  para "This installs Starboard in this folder, or changes what it may access. In order, it:"
  hang "  1.  " "" "Checks that Docker (or, with --native, Python and systemd) is installed. It changes nothing."
  hang "  2.  " "" "Asks what Starboard may access on this computer, one question at a time, then shows your answers to check. Say no to any of them and only that part of Starboard is missing."
  hang "  3.  " "" "Writes your answers to .env and compose.access.yaml in this folder (only you can read .env)."
  hang "  4.  " "" "Builds and starts Starboard. That needs no sudo. Disk health and Disk pools are the only steps that do, and only if you say yes to them."
  say ""
  ok "$READY"
  say ""
  para "Starboard runs as your user, in a read-only container with no extra privileges, and keeps its settings in ./data. It never sends your settings anywhere."
  MENU_RIGHT="Enter: start"; [ "$FANCY" = 1 ] && menu
  ask "Press Enter to start" "" \
"Run ./install.sh again at any time to change your answers; your settings and password stay. Settings, More settings and about, About in Starboard shows what it can access now." || return $?
}

step_network() {
  page "$STEP"
  choose "Can phones and other computers on your home network open Starboard?" 1 \
"Yes: anyone on your home network can open the sign-in page, and needs your Starboard password to go further. Nothing outside your home network can reach it.

No: only this computer can open Starboard. You can change this later in Settings, People and access." \
    "Yes, with your password (recommended)|Phones, tablets and other computers at home can open it." \
    "No, only this computer|You can change this later in Settings, People and access." || return $?
  if [ "$CHOICE" = 1 ]; then NETWORK=1; else NETWORK=0; fi
}

step_docker() {
  page "$STEP"
  para "Starboard can list your apps' containers and, when you choose Update, download the new version and restart the app. For that it needs the Docker socket, which is full control of Docker, and so of this computer."
  yes_no_step "Give Starboard access to Docker?" "$DOCKER_HELP" STARBOARD_ALLOW_DOCKER "$DOCKER" \
    "Full control of Docker, and so of this computer." \
    "Apps, Updates says that updates are off, and the Run first window starts your apps. Nothing else changes." || return $?
  DOCKER=$YES
  if [ "$DOCKER" = 1 ] && [ ! -S /var/run/docker.sock ]; then fail IN-11 "there is no Docker socket at /var/run/docker.sock"; fi
}
DOCKER_HELP="Yes gives Starboard the Docker socket. It then lists your containers, updates them when you choose Update, and starts your media apps for you. Anyone who can sign in to Starboard could then control Docker, so keep your password safe.

No: Apps, Updates says that updates are off, and the Run first window starts your apps instead. Nothing else changes. Run ./install.sh again to change this."

# A yes or no question. With no earlier answer saved (KEY empty in .env), No is recommended and comes first; with
# one, Yes comes first and the earlier answer is marked "(your last answer)". Sets YES to 1 or 0.
yes_no_step() {
  local question="$1" help="$2" key="$3" now="$4" yes_about="$5" no_about="$6" def
  if [ -z "$(env_value "$key")" ]; then
    choose "$question" 1 "$help" "No (recommended)|$no_about" "Yes|$yes_about" || return $?
    if [ "$CHOICE" = 2 ]; then YES=1; else YES=0; fi
  else
    def="$(yes_or_no "$now")"
    choose "$question" "$def" "$help" "Yes$(last "$def" 1)|$yes_about" "No$(last "$def" 2)|$no_about" || return $?
    if [ "$CHOICE" = 1 ]; then YES=1; else YES=0; fi
  fi
}
step_appuse() {
  page "$STEP"
  para "System, Monitor can list each app's processor and memory use. Starboard reads two small read-only folders for that; with Docker access it also shows the apps' names, without it their short IDs."
  yes_no_step "Show each app's processor and memory use?" "No: Monitor shows the whole server only. Run ./install.sh again to change this." STARBOARD_ALLOW_APPUSE "$APPUSE" "Read-only." "Monitor shows the whole server only." || return $?
  APPUSE=$YES
}

step_livetv() {
  local def=2 folder
  [ -n "$LIVETV" ] && def=1
  page "$STEP"
  para "Starboard can build free channel playlists and TV guides for Jellyfin once a day (Settings, Watch and listen, Media server). For that it needs to write in the folder Jellyfin reads its Live TV files from, and nowhere else."
  [ -z "$LIVETV" ] || para "Now: $LIVETV"
  choose "Give Starboard a Live TV folder?" "$def" \
"No: the Live TV switch in Settings, Watch and listen, Media server says it needs this folder." \
    "Yes$(last "$def" 1)|Starboard writes only in that folder." "No$(last "$def" 2)|No Live TV playlists." || return $?
  if [ "$CHOICE" = 2 ]; then LIVETV=""; return 0; fi
  while :; do
    ask "Folder, for example /srv/jellyfin/config/iptv [$LIVETV]:" "$LIVETV" \
"The folder Jellyfin reads its Live TV playlists and guides from. Starboard writes there and nowhere else." || return $?
    folder="$ANSWER"
    if [ ! -d "$folder" ]; then para "There is a problem. No folder is called $folder. Type another, or b to go back."; continue; fi
    if [ ! -w "$folder" ]; then para "There is a problem. You cannot write in $folder. Give your user that folder first (for example: sudo chown -R $(id -un) \"$folder\"), then type it again."; continue; fi
    LIVETV="$folder"; return 0
  done
}

step_disks() {
  local def=2 line
  [ "${#DISKS[@]}" -gt 0 ] && def=1
  page "$STEP"
  para "System, Storage can show how full your folders or disks are. Starboard reads them read-only and does not open the files."
  [ "${#DISKS[@]}" = 0 ] || para "Now: ${DISKS[*]}"
  choose "Choose folders to show?" "$def" \
"Each folder is a name and a path, such as Media=/mnt/media. No: Storage shows no folders." \
    "Yes$(last "$def" 1)|One name and folder per line." "No$(last "$def" 2)|Storage shows no folders." || return $?
  if [ "$CHOICE" = 2 ]; then DISKS=(); return 0; fi
  DISKS=()
  para "Type one per line as Name=/path, such as Media=/mnt/media. An empty line finishes."
  while :; do
    ask "Folder:" "" "One per line as Name=/path, such as Media=/mnt/media. An empty line finishes." || return $?
    line="$ANSWER"
    [ -z "$line" ] && return 0
    if ! [[ "$line" =~ ^[^=,]+=/[^,]*$ ]]; then para "There is a problem. Write it as Name=/path, with no commas, such as Media=/mnt/media."; continue; fi
    if [ ! -d "${line#*=}" ]; then para "There is a problem. No folder is called ${line#*=}. Type another."; continue; fi
    DISKS+=("$line")
  done
}

step_health() {
  page "$STEP"
  para "A small script (deploy/starboard-smart.sh) runs smartctl as root every 30 minutes, through a systemd timer, and saves each disk's health report in ./smart. Starboard reads them read-only. It needs smartmontools."
  yes_no_step "Set up Disk health reports?" "Setting it up runs deploy/install-smart.sh with sudo, so you are asked for this computer's password. No: System, Disk health says reports are not set up." STARBOARD_ALLOW_HEALTH "$HEALTH" "sudo asks for your password." "Disk health says reports are not set up." || return $?
  HEALTH=$YES
}

step_pool() {
  page "$STEP"
  para "A pool joins several disks into one folder, /mnt/pool, and a backup disk protects it. The pool helper (deploy/install-pool.sh) does that work as root; Starboard only asks it, and every change needs your Starboard password and is checked first. It needs mergerfs, rsync and gdisk (and snapraid for a parity disk)."
  yes_no_step "Set up Disk pools?" "Setting it up runs sudo, so you are asked for this computer's password. No: System, Storage, Pool says the helper is not set up." STARBOARD_ALLOW_POOL "$POOL" "sudo asks for your password." "Pool says the helper is not set up." || return $?
  POOL=$YES
}

# The jobs ---------------------------------------------------------------------------------------------------------

safe_value() { case "$1" in *[\|\&\\\"\'\$\`]*|*$'\n'*) return 1 ;; esac; return 0; }
set_env() {
  if grep -q "^$1=" .env; then sed -i "s|^$1=.*|$1=$2|" .env; else echo "$1=$2" >> .env; fi
}
job_save() {
  local d i paths="" inside="" target origin repo
  # Values go into .env and compose.access.yaml: refuse characters that would break those files.
  if [ -n "$LIVETV" ] && ! safe_value "$LIVETV"; then stop IN-14 "the Live TV folder's name has a character Starboard cannot use (| & \\ \" ' \$ \`)"; fi
  if ! safe_value "$PWD"; then stop IN-14 "this folder's path has a character Starboard cannot use (| & \\ \" ' \$ \`); move it"; fi
  if [ -n "$LIVETV" ] && [ ! -d "$LIVETV" ]; then stop IN-12 "there is no folder $LIVETV"; fi
  if [ -n "$LIVETV" ] && [ ! -w "$LIVETV" ]; then stop IN-13 "you cannot write in $LIVETV; give your user that folder first (for example: sudo chown -R $(id -un) \"$LIVETV\")"; fi
  if [ "$DISKS_GIVEN" != skip ]; then
    for d in "${DISKS[@]+"${DISKS[@]}"}"; do
      safe_value "$d" || stop IN-14 "a folder name has a character Starboard cannot use (| & \\ \" ' \$ \`): $d"
      [[ "$d" =~ ^[^=,]+=/[^,]*$ ]] || stop IN-15 "write each folder as Name=/path, with no commas: $d"
      [ -d "${d#*=}" ] || stop IN-15 "there is no folder ${d#*=}"
    done
  fi
  if [ "$APPUSE" = 1 ] && [ ! -d /sys/fs/cgroup/system.slice ]; then
    echo "This computer has no /sys/fs/cgroup/system.slice (cgroup v2 with systemd), so per-app use stays off."
    APPUSE=0
  fi
  [ -f .env ] || (umask 077 && cp example.env .env)
  set_env STARBOARD_MODE "$MODE"
  set_env STARBOARD_CHANNEL "$CHANNEL"  # DASH-416: what ./update.sh follows
  set_env STARBOARD_PORT "$PORT"
  set_env STARBOARD_NETWORK "$NETWORK"
  if [ -n "$NAME" ]; then set_env STARBOARD_NAME "\"$NAME\""; fi
  set_env STARBOARD_UID "$(id -u)"
  set_env STARBOARD_GID "$(id -g)"
  set_env STARBOARD_ALLOW_DOCKER "$DOCKER"
  set_env STARBOARD_ALLOW_APPUSE "$APPUSE"
  set_env STARBOARD_LIVETV_PATH "$LIVETV"
  set_env STARBOARD_HOST_HOME "$HOME"  # so a folder typed as ~/media is understood (DASH-240)
  # The apps' time zone (DASH-259): the one the set-up chose, else this computer's, which the Run first script set.
  # An earlier answer stays unless it is the example's Etc/UTC or a new one is given.
  local tz="$TIMEZONE"
  [ -n "$tz" ] || tz="$(timedatectl show -p Timezone --value 2>/dev/null || true)"
  [ -n "$tz" ] || tz="$(cat /etc/timezone 2>/dev/null || true)"
  if [[ "$tz" =~ ^[A-Za-z0-9_+/-]{1,40}$ ]] && { [ -n "$TIMEZONE" ] || ! grep -q '^TZ=.' .env || grep -qx 'TZ=Etc/UTC' .env; }; then
    set_env TZ "$tz"
  fi
  # This computer's keyboard, which Starboard in Docker cannot read itself, so both set-ups recommend the same.
  set_env STARBOARD_HOST_KEYBOARD "${KEYBOARD:-$(python3 -I -c 'import sys; sys.path.insert(0, "."); from starboard import places; print(places.read_computer()["keyboard"])' 2>/dev/null || true)}"
  # The graphics chip's maker (0x8086 Intel, 0x1002 AMD), which Starboard in Docker cannot read itself (DASH-82).
  set_env STARBOARD_GRAPHICS_VENDOR "$(cat /sys/class/drm/renderD128/device/vendor 2>/dev/null || true)"
  if [ -n "$LIVETV" ]; then
    if [ "$MODE" = docker ]; then set_env STARBOARD_IPTV_DIR /iptv; else set_env STARBOARD_IPTV_DIR "$LIVETV"; fi
  else
    set_env STARBOARD_IPTV_DIR ""
  fi
  if [ "$APPUSE" = 1 ]; then
    if [ "$MODE" = docker ]; then set_env STARBOARD_CGROUP /host-cgroup; else set_env STARBOARD_CGROUP /sys/fs/cgroup; fi
  else
    set_env STARBOARD_CGROUP ""
  fi
  if [ "$HEALTH" != skip ]; then set_env STARBOARD_ALLOW_HEALTH "$HEALTH"; fi
  if [ "$POOL" != skip ]; then set_env STARBOARD_ALLOW_POOL "$POOL"; fi
  if ! grep -q '^STARBOARD_REPO=.\+' .env; then
    origin="$(git remote get-url origin 2>/dev/null || true)"
    repo="$(printf '%s' "$origin" | sed -nE 's#.*github\.com[:/]([^/]+/[^/.]+)(\.git)?$#\1#p')"
    if [ -n "$repo" ]; then set_env STARBOARD_REPO "$repo"; fi
  fi
  mkdir -p data backups
  chmod 700 data backups
  # compose.access.yaml: the mounts your answers need. Rewritten on every run.
  {
    echo "# Written by ./install.sh from your answers. Run ./install.sh again to change them."
    echo "services:"
    echo "  starboard:"
    if [ "$DOCKER" = 1 ]; then
      echo "    group_add:"
      echo "      - \"$(stat -c %g /var/run/docker.sock)\"  # the group that owns the Docker socket"
    fi
    echo "    volumes:"
    echo "      - ./data:/data"
    if [ "$DOCKER" = 1 ]; then echo "      - /var/run/docker.sock:/var/run/docker.sock  # app updates"; fi
    if [ "$APPUSE" = 1 ]; then echo "      - /sys/fs/cgroup:/host-cgroup:ro  # per-app use"; fi
    if [ -n "$LIVETV" ]; then echo "      - \"$LIVETV:/iptv\"  # Live TV for Jellyfin (read-write)"; fi
    if [ -e /dev/dri/renderD128 ]; then echo "      - /dev/dri:/dev/dri:ro  # the graphics chip, so the set-up can give it to Jellyfin"; fi
    if [ "$DISKS_GIVEN" != skip ]; then
      i=0
      for d in "${DISKS[@]+"${DISKS[@]}"}"; do
        i=$((i + 1))
        echo "      - \"${d#*=}:/disks/$i:ro,rslave\"  # free space: ${d%%=*}"
      done
    fi
    if [ "$HEALTH" = 1 ]; then
      echo "      - ./smart:/smart:ro  # Disk health reports"
      echo "      - ./smart/requests:/smart/requests  # the one place Starboard writes: Read disks now"
    fi
    if [ "$POOL" = 1 ]; then
      echo "      - ./pool/status:/pool/status:ro  # Disk pools: the pool helper's answers"
      echo "      - ./pool/requests:/pool/requests  # Disk pools: the one place Starboard asks the helper"
    fi
  } > compose.access.yaml
  if [ "$DISKS_GIVEN" != skip ]; then
    i=0
    for d in "${DISKS[@]+"${DISKS[@]}"}"; do
      i=$((i + 1))
      paths="${paths:+$paths,}$d"
      # Docker sees each folder at /disks/N; the native service reads it where it is.
      if [ "$MODE" = docker ]; then target="/disks/$i"; else target="${d#*=}"; fi
      inside="${inside:+$inside,}${d%%=*}=$target"
    done
    set_env STARBOARD_DISK_PATHS "$paths"
    set_env STARBOARD_DISKS "$inside"
  fi
  if [ "$HEALTH" = 1 ]; then
    if [ "$MODE" = docker ]; then set_env STARBOARD_SMART_DIR /smart; else set_env STARBOARD_SMART_DIR "$PWD/smart"; fi
  elif [ "$HEALTH" = 0 ]; then
    set_env STARBOARD_SMART_DIR ""
  fi
  if [ "$POOL" = 1 ]; then
    if [ "$MODE" = docker ]; then set_env STARBOARD_POOL_DIR /pool; else set_env STARBOARD_POOL_DIR "$PWD/pool"; fi
  elif [ "$POOL" = 0 ]; then
    set_env STARBOARD_POOL_DIR ""
  fi
  # Your own extra mounts go in compose.override.yaml, which this installer never changes once it exists.
  if [ ! -f compose.override.yaml ]; then
    printf '# Your own changes for Starboard. Ignored by git; ./install.sh and ./update.sh leave it alone.\nservices:\n  starboard: {}\n' > compose.override.yaml
  fi
  set_env COMPOSE_FILE "compose.yaml:compose.access.yaml:compose.override.yaml"
  chmod 600 .env
  echo "Saved .env and compose.access.yaml."
}
job_health() {
  if [ -f /etc/systemd/system/starboard-smart.timer ]; then echo "The Disk health timer is already installed."; return 0; fi
  # smartmontools reads each disk's health report. It lives in /usr/sbin, which is not on every user's path.
  if ! command -v smartctl >/dev/null && [ ! -x /usr/sbin/smartctl ]; then
    if command -v apt-get >/dev/null; then
      sudo -n env DEBIAN_FRONTEND=noninteractive apt-get install -y -q smartmontools \
        || { sudo -n apt-get update -q && sudo -n env DEBIAN_FRONTEND=noninteractive apt-get install -y -q smartmontools; }
    elif command -v dnf >/dev/null; then
      sudo -n dnf install -y -q smartmontools
    else
      false
    fi || stop IN-17 "smartmontools did not install. Install it yourself (for example: sudo apt install smartmontools), then run ./install.sh again"
  fi
  mkdir -p smart/requests
  sudo -n deploy/install-smart.sh "$PWD/smart" || stop IN-18 "Disk health did not set up. Show the details to find out why."
  echo "Disk health is set up. Starboard reads each disk's report from $PWD/smart."
}
job_pool() {
  if [ -f /etc/systemd/system/starboard-pool.path ] && cmp -s starboard/pool_helper.py /usr/local/bin/starboard-pool; then
    echo "The pool helper is already installed."; return 0
  fi
  mkdir -p pool/requests pool/status
  sudo -n deploy/install-pool.sh "$PWD/pool" || stop IN-19 "the pool helper did not install. Show the details to find out why."
  echo "The pool helper is installed."
}
job_build() {
  docker compose up -d --build && return 0
  case "$(tail -n 40 "$LOG")" in
    *"no space left"*|*"No space left"*) stop IN-20 "the disk is full. Free some space, then try again." ;;
    *"Could not resolve"*|*"dial tcp"*|*"TLS handshake"*|*"i/o timeout"*) stop IN-21 "this computer could not reach the internet to download what Starboard is built from. Check the network, then try again." ;;
    *"permission denied"*) stop IN-22 "your user is not allowed to use Docker yet. Sign out and back in, then run this again." ;;
    *) stop IN-23 "building Starboard did not work. Show the details for the last lines of the build." ;;
  esac
}
# While Starboard builds, the bar says which of the build's steps it is on (Docker writes "[3/8]" in its log).
build_detail() {
  local s
  s="$(grep -oE '\[[0-9]+/[0-9]+\]' "$LOG" 2>/dev/null | tail -n 1 | tr -d '[]')"
  [ -z "$s" ] || printf 'step %s of %s' "${s%/*}" "${s#*/}"
}
job_service() {
  local unit_dir="$HOME/.config/systemd/user"
  mkdir -p "$unit_dir"
  sed -e "s|@DIR@|$PWD|g" -e "s|@PORT@|$PORT|g" deploy/starboard.service > "$unit_dir/starboard.service"
  systemctl --user daemon-reload && systemctl --user enable --now starboard.service && systemctl --user restart starboard.service \
    || stop IN-23 "the Starboard service did not start. Show the details to read what systemd said."
}
# The set-up helper (owner, 10 November 2026: nothing to configure outside Starboard): a user service running
# starter.sh. Not a stop when it cannot be installed: the Run first window, or the command the browser shows, does
# the same work.
job_starter() {
  local unit_dir="$HOME/.config/systemd/user"
  # Run by the helper itself (Make the change now): restarting its own service would stop this installer part-way
  # (VM test N1), so it is left running as it is.
  if [ -n "${STARBOARD_FROM_HELPER:-}" ]; then
    echo "The set-up helper is running."
    return 0
  fi
  if [ "$STARTER_SAID" = 0 ] && [ -e data/starter-off ]; then STARTER=0; fi
  if [ "$STARTER" = 1 ]; then rm -f data/starter-off; fi
  if [ "$STARTER" != 1 ]; then
    : > data/starter-off  # ./update.sh leaves it off too
    systemctl --user disable --now starboard-starter.service >/dev/null 2>&1 || true
    rm -f "$unit_dir/starboard-starter.service"
    echo "The set-up helper is off."
    return 0
  fi
  if ! command -v systemctl >/dev/null || ! systemctl --user show-environment >/dev/null 2>&1; then
    echo "No systemd user session here, so the set-up helper is not installed. The Run first window or a command does its work."
    return 0
  fi
  mkdir -p "$unit_dir"
  local was=""
  [ -f "$unit_dir/starboard-starter.service" ] && was="$(cat "$unit_dir/starboard-starter.service")"
  sed -e "s|@DIR@|$PWD|g" deploy/starboard-starter.service > "$unit_dir/starboard-starter.service"
  # It keeps running after you sign out and starts with the computer.
  loginctl enable-linger "$(id -un)" >/dev/null 2>&1 || sudo -n loginctl enable-linger "$(id -un)" >/dev/null 2>&1 || true
  # Started, and restarted only when its unit file changed, so a run of the installer never stops it for nothing.
  if systemctl --user daemon-reload && systemctl --user enable --now starboard-starter.service \
     && { [ "$was" = "$(cat "$unit_dir/starboard-starter.service")" ] || systemctl --user restart starboard-starter.service; }; then
    echo "The set-up helper is running."
  else
    echo "The set-up helper did not start; the Run first window or a command does its work."
  fi
  return 0
}
job_wait() {
  local _
  for _ in $(seq 1 30); do
    python3 -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:$PORT/healthz', timeout=2)" 2>/dev/null && return 0
    sleep 2
  done
  stop IN-24 "Starboard did not start. For the reason, run: docker compose logs starboard (or journalctl --user -u starboard)"
}

# The location and keyboard the set-up chose (DASH-259): the same commands as the Run first script's.
place_layout() {
  python3 -I -c 'import sys; sys.path.insert(0, "."); from starboard import places; k = places.keyboard(sys.argv[1]); print(k[2], k[3]) if k else sys.exit(1)' "$1"
}
job_place() {
  local lv
  if [ -n "$TIMEZONE" ]; then
    sudo -n timedatectl set-timezone "$TIMEZONE" || stop IN-39 "the time zone $TIMEZONE could not be set. Check the name, such as Europe/London"
    echo "The time zone is $TIMEZONE."
  fi
  if [ -n "$KEYBOARD" ]; then
    lv="$(place_layout "$KEYBOARD")" || stop IN-39 "there is no keyboard called $KEYBOARD. Use one of the ids in starboard/places.py, such as gb"
    # shellcheck disable=SC2086  # the layout and its variant (which may be empty) are two words on purpose
    sudo -n localectl set-x11-keymap ${lv%% *} pc105 ${lv#* } || stop IN-39 "the keyboard could not be set"
    if command -v setupcon >/dev/null; then sudo -n setupcon -k --force >/dev/null 2>&1 || true; fi
    echo "The keyboard layout is ${lv%% *}${lv#* }."
  fi
}
needs_sudo() {
  [ -n "$TIMEZONE$KEYBOARD" ] || \
  { [ "$HEALTH" = 1 ] && [ ! -f /etc/systemd/system/starboard-smart.timer ]; } || \
  { [ "$POOL" = 1 ] && ! { [ -f /etc/systemd/system/starboard-pool.path ] && cmp -s starboard/pool_helper.py /usr/local/bin/starboard-pool; }; }
}
# Check your answers (docs/WIZARD.md section 10, TERMINAL.md section 4): before anything is written, one numbered line
# for each question asked. A number asks that question again, then comes back here; n writes nothing; Enter installs.
yes_no_words() { if [ "$1" = 1 ]; then printf 'Yes'; else printf 'No'; fi; }
CHECK_STEP=0
BACK_TO_CHECK=0
GOTO=0
step_check() {
  local i s label value action rows=() steps=()
  page "$STEP"
  BACK_TO_CHECK=0
  for i in "${!LIST[@]}"; do
    s="${LIST[$i]}"
    case "$s" in
      network) label="Home network"; if [ "$NETWORK" = 1 ]; then value="Yes, with your password"; else value="No, only this computer"; fi ;;
      docker) label="Docker access"; value="$(yes_no_words "$DOCKER")" ;;
      appuse) label="Each app's use"; value="$(yes_no_words "$APPUSE")" ;;
      livetv) label="Live TV"; value="${LIVETV:-No}" ;;
      disks) label="Folders to show"; if [ "${#DISKS[@]}" -gt 0 ]; then value="$(IFS=,; printf '%s' "${DISKS[*]}" | sed 's/,/, /g')"; else value="No"; fi ;;
      health) label="Disk health"; value="$(yes_no_words "$HEALTH")" ;;
      pool) label="Disk pools"; value="$(yes_no_words "$POOL")" ;;
      *) continue ;;
    esac
    rows+=("$label|$value"); steps+=("$(( i + 1 ))")
  done
  if [ "$FIRST" = 1 ]; then action="install Starboard"; else action="save your answers and start Starboard"; fi
  for i in "${!rows[@]}"; do
    if [ "$i" = 0 ]; then card "Check your answers" "$(( i + 1 )). ${rows[$i]%%|*}" "${rows[$i]#*|}"
    else card_row "$(( i + 1 )). ${rows[$i]%%|*}" "${rows[$i]#*|}"; fi
  done
  card_end
  say ""
  para "Nothing has been written yet. Enter a number to change that answer, n to write nothing and stop, or b to go back."
  while :; do
    # The menu's right side names what Enter does. (The frame's ask says "Enter: carry on" for a line that starts
    # "Press Enter", so this one starts "Enter".)
    MENU_RIGHT="Enter: $action"; [ "$FANCY" = 1 ] && menu
    ask "Enter to $action, or a number from 1 to ${#rows[@]} to change that answer:" "" \
"Each line is one of your answers. Enter its number to ask that question again; you then come back to these answers.

Nothing is written until you press Enter here: then the installer saves your answers to .env and compose.access.yaml and starts Starboard.

n writes nothing and stops. Run ./install.sh again at any time." || return $?
    case "$ANSWER" in
      "") return 0 ;;
      n|N|no|No) finish; echo; echo "Nothing was written. Run ./install.sh again at any time."; stopped_by_person; exit 1 ;;
    esac
    if [[ "$ANSWER" =~ ^[0-9]+$ ]] && [ "$ANSWER" -ge 1 ] && [ "$ANSWER" -le "${#rows[@]}" ]; then
      GOTO="${steps[$(( ANSWER - 1 ))]}"; BACK_TO_CHECK=1; return 12
    fi
    say "  There is a problem. Enter a number from 1 to ${#rows[@]}, or press Enter to $action."
  done
}

step_install() {
  local n
  page "$STEP"
  FIRST_BACK=$STEP  # files are written from here: earlier answers are changed by running the installer again
  JOBS_INTRO="Setting up Starboard and starting it…"
  [ "$FIRST" = 1 ] && JOBS_INTRO="Your media folder, the folders Starboard shows, Live TV and disk health come next, in Starboard's set-up. First, setting up Starboard and starting it…"
  for n in "${NOTES[@]+"${NOTES[@]}"}"; do note "$n"; done
  if needs_sudo && ! sudo -n true 2>/dev/null; then
    # A password is not a question of choice: with --yes in a real window (Run first applying the set-up's
    # changes), sudo still asks for it there.
    local pw_in="${IN:-$TTY}"
    if [ -z "$pw_in" ]; then fail IN-16 "Disk health and Disk pools need sudo, and there is no terminal to enter the password in. Run ./install.sh in a terminal"; fi
    para "sudo asks for the password you use to sign in to this computer, once (nothing shows as you type)."
    say ""
    KEYS="Ctrl+C"; MENU_RIGHT="Enter: send the password"; [ "$FANCY" = 1 ] && menu
    # shellcheck disable=SC2024  # the input is for sudo itself: it reads the password from the terminal
    sudo -v < "$pw_in" || fail IN-16 "sudo did not accept the password"
    ( while sleep 50; do sudo -n -v 2>/dev/null || exit; done ) &
    KEEP=$!
    KEYS="? f q"; MENU_RIGHT=""; [ "$FANCY" = 1 ] && menu
  fi
  para "$JOBS_INTRO"
  say ""
  JOB_N=0
  JOB_OF=4; [ "$HEALTH" = 1 ] && JOB_OF=$(( JOB_OF + 1 )); [ "$POOL" = 1 ] && JOB_OF=$(( JOB_OF + 1 ))
  [ -n "$TIMEZONE$KEYBOARD" ] && JOB_OF=$(( JOB_OF + 1 ))
  if [ -n "$TIMEZONE$KEYBOARD" ]; then job "Setting the time zone and keyboard" job_place; fi
  job "Saving your answers" job_save
  if [ "$HEALTH" = 1 ]; then job "Setting up Disk health" job_health; fi
  if [ "$POOL" = 1 ]; then job "Setting up Disk pools" job_pool; fi
  if [ "$MODE" = docker ]; then
    JOB_DETAIL=build_detail
    job "Building and starting Starboard" job_build
    JOB_DETAIL=""
  else
    job "Installing the Starboard service" job_service
  fi
  job "Waiting for Starboard to answer" job_wait
  job "Starting the set-up helper" job_starter
  return 0
}

step_done() {
  local lan code
  page "$STEP"
  lan="$(hostname -I 2>/dev/null | awk '{print $1}')"
  LAN="$lan"
  ok "Starboard is running."
  say ""
  card "Open Starboard" "On this computer" "http://localhost:$PORT"
  if [ "$NETWORK" = 1 ] && [ -n "$lan" ]; then card_row "On other devices" "http://$lan:$PORT"; fi
  code="$( { [ -f data/setup-token ] && [ ! -L data/setup-token ] && head -c 64 data/setup-token; } 2>/dev/null | tr -cd 'A-Za-z0-9_-' || true)"
  if [ -n "$code" ] && [ "$TERMINAL" = 0 ]; then card_row "Set-up code" "$code"; fi
  card_row "Ask again" "./install.sh"
  card_row "Update" "./update.sh"
  card_end
  # INS-07 (DASH-114): with the firewall active, other devices may need its port opened. ufw.conf can be read
  # without sudo; Starboard never changes the firewall itself.
  if [ "$NETWORK" = 1 ] && grep -qsx 'ENABLED=yes' /etc/ufw/ufw.conf; then
    note "The firewall (ufw) is active. If phones and other computers cannot open Starboard, let them reach its port with: sudo ufw allow $PORT/tcp"
  fi
  if [ "$HEALTH" = 0 ] && [ -f /etc/systemd/system/starboard-smart.timer ]; then
    note "Starboard no longer reads Disk health reports. The timer is still installed; to remove it, run: sudo deploy/install-smart.sh --remove"
  fi
  if [ "$POOL" = 0 ] && [ -f /etc/systemd/system/starboard-pool.path ]; then
    note "Starboard no longer uses the pool helper. It is still installed; to remove it, run: sudo deploy/install-pool.sh --remove"
  fi
  [ "$MODE" = native ] && note "To keep it running after you sign out: loginctl enable-linger $USER"
  if [ -n "$code" ] && [ "$TERMINAL" = 0 ]; then
    para "You need the set-up code once, to choose your password. No browser here? Finish in the terminal instead: python3 -m starboard.terminal_setup --port $PORT"
  fi
  para "What Starboard can access, and how to change it: Settings, More settings and about, About."
  if [ "$TERMINAL" = 1 ]; then
    ask "Press Enter to set up the rest here: your password, your apps and download hours" "" \
"The terminal set-up asks the same questions as the set-up in a browser. Run it again later with: python3 -m starboard.terminal_setup" || true
  fi
}

# Run it ----------------------------------------------------------------------------------------------------------

LIST=()
[ "$ASK" = 1 ] && [ -z "$FROM_RUN_FIRST" ] && LIST+=(welcome)
[ "$ASK_NETWORK" = 1 ] && LIST+=(network)
[ "$ASK_DOCKER" = 1 ] && LIST+=(docker)
[ "$ASK_APPUSE" = 1 ] && LIST+=(appuse)
[ "$ASK_LIVETV" = 1 ] && LIST+=(livetv)
[ "$ASK_DISKS" = 1 ] && LIST+=(disks)
[ "$ASK_HEALTH" = 1 ] && LIST+=(health)
[ "$ASK_POOL" = 1 ] && LIST+=(pool)
# Check your answers when the installer asked anything (not for the welcome alone).
for s in "${LIST[@]+"${LIST[@]}"}"; do [ "$s" = welcome ] || { LIST+=(check); CHECK_STEP=${#LIST[@]}; break; }; done
LIST+=(install)
STEPS=${#LIST[@]}
TITLES=("")
for s in "${LIST[@]}"; do
  case "$s" in
    welcome) TITLES+=("What the installer does") ;;
    network) TITLES+=("Your home network") ;;
    docker) TITLES+=("App updates") ;;
    appuse) TITLES+=("Each app's use") ;;
    livetv) TITLES+=("Live TV") ;;
    disks) TITLES+=("Folders to show") ;;
    health) TITLES+=("Disk health") ;;
    pool) TITLES+=("Disk pools") ;;
    check) TITLES+=("Check your answers") ;;
    install) TITLES+=("Install Starboard") ;;
  esac
done
TITLES+=("Done")
[ "$SMALL" = 1 ] && para "This window is $COLS by $ROWS characters, so the installer shows plain lines. For the box layout, make it at least 60 columns wide and 20 lines high, and run this again."
STEP=1
while [ "$STEP" -le "$STEPS" ]; do
  "step_${LIST[$(( STEP - 1 ))]}"; rc=$?
  case "$rc" in
    # A changed answer goes back to Check your answers, not on through the steps in between.
    0) if [ "$BACK_TO_CHECK" = 1 ] && [ "$STEP" -lt "$CHECK_STEP" ]; then STEP=$CHECK_STEP; else STEP=$(( STEP + 1 )); fi; CAME_BACK=0 ;;
    10) STEP=$(( STEP - 1 )); [ "$STEP" -ge 1 ] || STEP=1; CAME_BACK=1 ;;
    12) STEP=$GOTO; CAME_BACK=1 ;;
    *) ;;
  esac
done
STOP_WORDS="Stopped. Starboard is installed and running."
step_done
finish
if [ "$TERMINAL" = 1 ]; then
  # The rest of set-up, here: the password, the apps and download hours (starboard/terminal_setup.py), in its own frame.
  # It says how it stopped in STOP_FILE: an error number (shown with its address already), or "stopped" when the
  # person chose to. Anything else, such as Python stopping on a fault of its own, is IN-38.
  status=0
  : > "$STOP_FILE"
  STARBOARD_ERROR_FILE="$STOP_FILE" STARBOARD_STARTS_APPS=1 \
    python3 -m starboard.terminal_setup --port "$PORT" --data data --address "${LAN:-}" || status=$?
  if [ "$status" != 0 ] && ! grep -qE '^(stopped|[A-Z]{2}-[0-9]{2})$' "$STOP_FILE" 2>/dev/null; then
    echo
    echo "Stopped: the terminal set-up stopped on a fault of its own. The last lines say what it was."
    err IN-38
  fi
  exit "$status"
fi
exit 0
