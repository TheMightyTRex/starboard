# Testing and system use

How Starboard is tested, how to run each test, and what Starboard uses on a server. Lightweight comes first
(README, Design principles), so system use is measured, not guessed, and checked again before each release.

Latest results: 9 December 2026 (Starboard 0.43.0). Security has its own page: [Security: how Starboard protects you, and how it
was tested](SECURITY-AND-TESTS.md).

## What Starboard uses

| | Measured | How |
|---|---|---|
| Memory, idle | 15 to 27 MB | `docker stats` on fresh installs in test VMs (Ubuntu 24.04, Debian 12, Fedora 42, 64-bit ARM). Docker's figure includes some file cache, so it varies between runs. |
| Memory, idle, 1.1.1 | 14.62 MiB, 0.04% of one processor core | `docker stats` on 2 January 2027 (release gate): a bare container with empty data and no plug-ins, read-only, 512 MB limit, 18 readings over 3 minutes after 150 seconds (highest 15.61 MiB); processor from the control group over 120 seconds. The image is 123 MB. |
| Memory, idle, 1.1.0 | 14.61 MiB, 0.08% of one processor core | `docker stats` on 1 January 2027 (release gate): a bare container with empty data and no plug-ins, read-only, 512 MB limit, 18 readings over 3 minutes after 150 seconds (highest 15.83 MiB); processor from the control group over 120 seconds. The image is 123 MB. 1.0.0 read 14.59 MiB. |
| Idle comparison, 15, 16 and 26 December 2026 | Starboard 14.4 MiB (1.0.0 on 26 December: 14.59 MiB, start-up 0.431 s), Reelix Lite 15.2 (15.0 to 15.4), Reelix full 26.6 (16 December; on 15 December 15.0, 16.3 and 26.5); Sonarr, Radarr, Lidarr, Prowlarr and Seerr 605.0 together | Each app alone in Docker, empty library, 18 readings over 3 minutes after 150 seconds. The readings and the scripts are in `tools/bench/2026-12-15`. Whole-stack totals are not published: Docker's figure counts file cache and moved by up to twice between runs. |
| Memory, idle, 0.45.0 | about 15 MB on its own, about 30 MB with typical use | `docker stats` on 14 December 2026. A bare container with empty data and no plug-ins, read-only, 512 MB limit: 14.5 MiB (five readings, median; 0.44.0 was 21.7 MiB). The live server, with 9 plug-in cards, live data and a main-branch build, read about 34 MiB on 14 December 2026, so typical use is about 30 MB or a little more. The 15 to 27 MB above was measured on 0.16.5 to 0.26.0. |
| Memory, idle, 0.44.0 (before the memory work in 0.45.0) | about 22 MB on its own, about 30 MB with typical use | `docker stats` on 11 December 2026. A bare container with empty data and no plug-ins: 22 MiB (peak 32 MB resident), about 0.05% of one processor core. The live container, with real data and plug-ins attached: 30 MiB (peak 38 MB). The 15 to 27 MB above was measured on 0.16.5 to 0.26.0. |
| Memory, at its busiest | 37 MB | The example server with 20 apps, while `tools/journeys.sh` opened every page (peak resident memory). |
| Least memory it runs in | 24 MB | The published image under a Docker memory limit, with 20 apps and 45 page and API requests. At 16 MB it is stopped for lack of memory. |
| Processor | 2 seconds | Processor time for the whole journey run, which opens every page. Close to nothing while no page is open. |
| Disk | 117 MB image, about 3 MB of data | `docker image ls`, and `du` of a server's `data` folder. |
| Download | 29 MB (amd64, arm64), 21 MB (arm/v7) | The layer sizes of the published image for each platform. |

For a person choosing a computer, the help centre turns these into advice:
[What you need to run Starboard](help/topics/what-you-need.md).

Settings, General, Performance shows Starboard's own use on a running server, and what each piece of background work
costs.

## The tests

| Test | Command | Covers | Time |
|---|---|---|---|
| Unit and API tests | `python3 -m unittest discover -s tests` | 2,848 tests in 277 files: the server and its API, security findings, backup and restore, moving history from other apps, storage, logs, Install apps, discovery, copying app settings | 25 seconds |
| Browser journeys | `tools/journeys.sh` | Every page (88) and the main journeys in a real browser against example data | 2 minutes |
| Install tests in VMs | `tools/vm/vm.sh test <system>` | 17 checks of a fresh install on a clean system | 15 to 60 minutes each |
| API and plug-ins | `bash tools/check-api.sh` | The API description and reference are up to date, the API contract tests, the plug-in tests, and each example plug-in run against this build (needs Docker and the starboard-plugins repository) | 2 minutes |
| Help centre | `python3 tools/check-help.py` | Links, layout and writing rules of `docs/help` | 1 second |
| Security scans | `tools/security-scan.sh` (`--full` adds ZAP's active scan) | Trivy, ZAP, Gitleaks, Bandit, ShellCheck, Hadolint ([Security](SECURITY-AND-TESTS.md)) | 10 minutes, or about an hour with `--full` |
| Code and writing checks | `tools/checks.sh` (`--file PATH` for one file, `--coverage` for the unit tests under coverage.py) | Ruff and Biome for likely bugs in the Python, JavaScript and CSS; Vale for the writing rules (no em dashes, no contractions, British spelling, no Title Case headings); typos for misspellings; actionlint and zizmor for the GitHub workflows. All in one small image (`tools/checks/Dockerfile`), with no network | 15 seconds, or about 10 minutes with `--coverage`. Runs weekly on GitHub, not on every release |
| Private details | `tools/check-private.sh` | Addresses, keys, email addresses and private words in tracked files | 1 second |
| Screenshots | `tools/screenshots.sh` | Retakes the README pictures and fails if a page scrolls sideways | 2 minutes |

### Unit and API tests

Python's own `unittest`, with no packages to install. Apps such as Sonarr, Jellyfin, Plex and Audiobookshelf
are small made-up servers inside the tests. The tests build a Plex database from scratch, so nothing real is
needed.

There are 2,848 tests in 277 files. The files with the most tests:

| File | Tests | What it keeps working |
|---|---|---|
| `test_cloud_connect.py` | 61 | Connecting a cloud drive for backups: the sign-in code, the address it ends on and every message |
| `test_signin.py` | 54 | Sign-in, the two-step code, lock-out, set-up codes and the messages beside each field |
| `test_people.py` | 45 | The people who use your apps, their accounts and what each can open |
| `test_terminal_setup_rules.py` | 39 | The questions, order and help of the terminal set-up, in step with the browser set-up |
| `test_reelix_admin.py` | 37 | Setting Reelix up over its API |
| `test_server.py` | 37 | Sign-in, set-up, sessions, every API route, limits, settings and backup routes |
| `test_plugin_api_115.py` | 35 | The plug-in API from version 1.15 |
| `test_api_v1.py` | 32 | The public API and its description |
| `test_terminal_setup.py` | 32 | The terminal set-up from start to finish |
| `test_queue_files.py` | 30 | Sending a torrent file or a newsgroup file, and refusing a bad one |

`python3 -m unittest discover -s tests -v` lists every test. The results table at the end of
[Security](SECURITY-AND-TESTS.md) has the count for each release.

### Hidden tabs (DASH-694)

A hidden tab asks for nothing. A timer that polls checks `document.hidden`, or goes through `whenVisible()` or
`await visible()` in `web/js/common.js`, which wait for the tab, then run once. Two checks keep it so:

- `python3 tools/check_polls.py` (also in `tests/test_check_polls.py`) fails any `setInterval`, and any `setTimeout` of one
  second or more, in `web/js` that has no guard. Two kinds of timer go in `tools/polls-allowed.txt` with a reason.
  One makes no request. The other is a short wait after a click that stops soon. `--report` lists every timer and its state.
- `tools/hidden-polls.sh` opens 32 pages in a real browser with a fake clock and hides the tab for a minute. A page that
  asks Starboard for anything fails. The dashboard, Downloads and System monitor must refresh once when the tab shows.

### Browser journeys

`tools/journeys.sh` starts the example server (`tools/screenshots/example_server.py`, made-up data only) and
runs `tools/journeys/journeys.mjs` in the Playwright image. It needs Docker. It checks:

- every page script parses;
- adding, changing, testing and removing an app through the page;
- an error shows beside what it belongs to (renaming a category to a name in use). The next try clears it;
- an error with nothing on the page to belong to becomes an error toast;
- the Updates button says Check until the first check;
- Send feedback (Snaglist) appears when turned on, and the content policy lets its styles in. A report saved
  in Starboard is listed in Settings, General. Send feedback is gone when turned off;
- after signing in, the `next` address cannot send you to another site;
- names, categories, descriptions and saved reports that look like code are shown as text, and nothing runs;
- the content security policy is on all 88 pages and blocks nothing;
- a saved API key appears in no page or answer;
- no page scrolls sideways at 375 pixels wide;
- no page has a script error.

### Install tests in VMs

`tools/vm/vm.sh` makes throwaway virtual machines with plain QEMU: no root, nothing on the home network. Run
`prepare` once for each system, then `test` as often as you like; each test starts from a clean copy.

```bash
tools/vm/vm.sh prepare ubuntu
tools/vm/vm.sh test ubuntu
```

The supported systems are `mint` (Linux Mint 22.3), `debian13`, `ubuntu2604` (Ubuntu Server 26.04) and `pios`
(Raspberry Pi OS, 64-bit). The older `ubuntu`, `debian`, `fedora` and `arm64` systems are still there. `VM_MEMORY=512` sets the memory, for example to match a Raspberry Pi Zero 2 W. The arm64 system
needs the `qemu-system-arm` and `qemu-efi-aarch64` packages. Without hardware speed-up (KVM) the PC systems are
about ten times slower. arm64 is always emulated.

The 17 checks cover five things:

- The installer with every question answered No: it starts, the first visit goes to set-up, and there is a set-up code.
  The `.env` file and `data` folder stay private, and there is no Docker socket. The API refuses without signing in, and it refuses
  another host name.
- The installer run again with Docker access. It keeps the set-up code and mounts the socket.
- This computer only. It answers inside the VM and refuses from outside.
- `./update.sh --check`.
- The published image starts and prints the set-up code.

## Latest results

Starboard 0.43.0 (9 December 2026). The done check (`tools/done-check.sh`, with `FULL=1`, against v0.42.0) passed
every step on the release branch.
Those steps are the unit and API tests, browser journeys, axe and reading order. They also include keyboard tasks,
large text layout, hidden tabs, the help check and the privacy check.

The six security scanners passed. Trivy, Gitleaks, Bandit, ShellCheck and Hadolint found 0. ZAP's baseline signed out
passed 59, and its active scan signed in passed 111. The end-to-end update test passed from v0.42.0.

We ran no virtual
machine install tests, as the owner asked for none. The table at the end of [Security](SECURITY-AND-TESTS.md) has
every release.

## Test plans for each system

From 6 November 2026, we build and test Starboard for four systems. They are Linux Mint 22.3 (recommended),
Debian 13, Ubuntu Server 26.04 and Raspberry Pi OS (64-bit), or later versions of each.
[Systems Starboard supports](test-plans/systems.md) gives the minimum and recommended hardware for each.

Every step of the start is tested on each, in
[Test plan: the Run first script](test-plans/setup.md) and
[Test plan: the installer and the set-up wizards](test-plans/install.md).

## Not tested by machine

Left for people: real apps and a real Plex, Windows and Mac, and a physical Raspberry Pi. Also keyboard-only and screen
reader passes, and how pages look and read. Send feedback (Settings, General, Backup/Logs) records
problems found while testing by hand, as GitHub issues or saved in Starboard.

## Starboard 0.16.0: the first-time set-up on fresh virtual machines (10 November 2026)

Four runs of `tools/vm/vm.sh new mint` (KVM, a bare system with no Docker). The script `tools/vm/drive.py` and a browser drove
them from Run first or `./install.sh` to the end of the browser set-up. The Run first window was closed.

Faults found and fixed before release:

- `./install.sh` crashed when it installed Docker (a job before the first page; MENU_RIGHT unset): fixed, with a test
  in a pretend terminal.
- The guide's first step showed Install apps' Start step (the same step id).
- Reading apps' keys never ran (a route answered first) and needed Docker access Starboard does not have: the set-up
  helper reads them.
- A second set-up dropped the apps Starboard had installed and stopped them.
- A VPN that did not connect was not named as the reason the apps did not start.
- Make the change now never finished: the installer restarted the helper that ran it.
- Jellyfin and Audiobookshelf were set up too soon after starting and never again: their first runs now wait.
- Smaller: lines past 80 columns, Picture quality not on HD by default, a stray /dev/tty line, the bar's style.

- After the fixes, a single straight run on a fresh VM set up everything, Jellyfin and Audiobookshelf included.
  It set every app's key and closed Jellyfin's start-up wizard. The tester typed only the Starboard password, and the
  VPN details from the provider when choosing the VPN. Disk health asks for one sudo command, by design.
