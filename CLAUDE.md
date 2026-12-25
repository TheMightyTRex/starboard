# Starboard: rules for AI agents

Never say a change is done, and never mark a pull request ready, until `tools/done-check.sh` passes on the final tip (run it through `/mnt/pool/build-cache/heavy-run-wt2`) and its summary (`done-check-out/summary.md`) is in the pull request.

Starboard is a lightweight, accessible dashboard for a home media server (Python standard library server, plain HTML and JavaScript pages, plug-ins in containers). Owner: TheMightyTRex. Start from `~/Documents/Claude/README.md`.

## Map

| Where | What it holds |
|---|---|
| `starboard/server.py` | The HTTP server and most routes (`do_GET`, `do_POST`). Very large: search it, do not read it whole |
| `starboard/*_route.py`, `settings_page*.py`, `shared_pages.py` | Routes and pages split out by area |
| `starboard/shell.py` | The header, the menu (`MENU`) and the Display panel. After a page change run `python3 tools/apply_shell.py` |
| `starboard/api_v1.py`, `openapi.json`, `plugin-manifest.schema.json` | The plug-in API and its description |
| `starboard/plugin*.py`, `plugins/` | Plug-in install, life cycle, tester and the built-in plug-ins |
| `web/*.html`, `web/js/`, `web/css/` | Pages and scripts. `web/css/components.css` and `web/js/components.js` are copies from the design system: never edit them here |
| `web/settings-registry.json` | The settings registry: groups, pages and search for Settings |
| `docs/help/` | The help centre (topics, pictures, `llms.txt`). `help-centre.json` lists the topics |
| `docs/api/`, `docs/TESTING.md`, `docs/DEVELOP.md` | API errors, what each test covers, running from a checkout |
| `tests/` | Unit tests, one file per area, with stand-in apps (`*_stand_in.py`) |
| `tools/journeys/journeys.mjs` | The browser journeys. `tools/a11y/` holds the accessibility tools (axe, reading order, keyboard, focus, live regions) and `tools/a11y_ci.py` runs them |
| `tools/done_check.py` | The steps of the done gate. `tools/done-check-baseline.json` lists failures already on main |
| `deploy/`, `install.sh`, `update.sh`, `run-first.sh` | Install and update (browser and terminal set-ups) |

## Commands

- Run: `STARBOARD_DATA=./data python3 -m starboard` (http://127.0.0.1:8095).
- Unit tests: `python3 tools/run-tests.py -j 4` (or one file: `python3 -m unittest tests.test_x`).
- API, plug-in contract and smoke test: `bash tools/check-api.sh`.
- Lint, writing rules and spelling: `tools/checks.sh` (about 15 seconds); `python3 tools/check-help.py` for help.
- Browser journeys: `tools/journeys.sh`. Accessibility: `tools/a11y.sh`. Hidden tabs make no requests: `tools/hidden-polls.sh`.
- Done-check: `/mnt/pool/build-cache/heavy-run-wt2 tools/done-check.sh`. Run it once, on the final tip. It runs the slow steps a change's files need (`STEP_TABLE` in `tools/done_check.py`) and names the ones it leaves out. Every step runs only with `FULL=1`, before a release.
- Once: `tools/install-hooks.sh` (keeps private details out of commits).

## How to change it

- Work in your own git worktree off `origin/main` under `/mnt/pool/build-cache/wt-<name>`. Never commit in `~/src/starboard`; other sessions share it.
- Open one pull request, then merge it with: `cd /tmp; /mnt/pool/Claude/tools/sb_check_merge.sh <PR> <worktree>` in the background. Wait on its PID with `while kill -0 PID; do sleep 120; done`. Never use `pgrep` or `pkill -f`. If main moved, rebase and run it again.
- Failures already on main are in `tools/done-check-baseline.json`. Remove an item when it is fixed; never add one to hide a failure your change caused.
- Use distinct ports (`JOURNEYS_PORT`, `A11Y_PORT`, `HIDDEN_POLLS_PORT`) when another done-check is running.
- Change shared parts in the design-system repository (its own worktree), never here. Starboard takes them with its `tools/sync.py`; never pass it `--help`.
- After any change run the API contract tests and example plug-ins (`tools/check-api.sh`) before merging.
- Help pictures and README screenshots wait for the release batch; do not retake them in a feature pull request.
- Changelog: add `changelog.d/<task id>.md` (for example `changelog.d/DASH-899.md`); never change `CHANGELOG.md` outside a release (`CONTRIBUTING.md`).
- Design system copies are checked against the commit in `design-system.pin`. A sync from design-system main moves the pin, in a pull request of its own.

## Rules for every change

- One pattern, one part: reuse or extend the design system part once; never build a unique version.
- Controls side by side share one height token. Rows of cards line up (subgrid, buttons at the foot). Measure before showing the owner.
- Starboard is lightweight first: low processor and memory use. Bare Starboard stays under 20 MiB by `docker stats`. Measure before and after.
- The browser and terminal set-ups change together: same questions, order and help.
- Plug-in API changes are additive only (the developer promise in `~/Documents/Claude/design/api-compatibility.md`). Never remove or change a field, scope or route.
- Every new setting goes in `web/settings-registry.json`; every new page goes in `MENU`, with help in `docs/help`.
- Writing: British English, sentence case, no em dashes, no contractions, never "See" or "Look" in text people read (name the thing instead), short sentences. The guide is `docs/CONTENT-DESIGN.md` in the design system.
- No employer or work client names anywhere. Sign as TheMightyTRexUK (GitHub owner TheMightyTRex); never use a personal name in repositories, docs, commits or pages.
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Releases, tags and anything on the live server need the owner's OK. Never release or tag on your own.
- Take the recommended choice on a question and record it in `~/Documents/Claude/DECISIONS-WAITING.md` as `[taken: recommended]`.
