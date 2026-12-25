# Develop Starboard

Running Starboard from a checkout, its tests and tools, and keeping your own details out of the repository.

## Keep your details out of the repository

Settings, API keys, sessions and backups live in `./data`, `./backups` and `.env`, which git ignores. Before
contributing, run `tools/install-hooks.sh`. After that, a check on every commit looks for home network addresses,
dynamic DNS names, email addresses and keys. It also looks for the words you list in `.private-words` (git ignores that file too).

## Run and test it

```bash
STARBOARD_DATA=./data python3 -m starboard     # http://127.0.0.1:8095
python3 -m unittest discover -s tests
python3 tools/run-tests.py                     # the same tests, one file per process, 8 at once: about a fifth of the time
bash tools/check-api.sh                        # after any change: the API contract, plug-in tests and smoke test
tools/checks.sh                                # likely bugs, the writing rules, spelling and the workflows (15 seconds)
python3 tools/apply_shell.py                   # after adding a page to the menu (starboard/shell.py)
tools/screenshots.sh                           # retake the README screenshots from example data
tools/journeys.sh                              # browser journeys against example data
tools/hidden-polls.sh                          # a hidden tab makes no request (about 4 minutes); HIDDEN_PAGES=a.html retests one page
python3 tools/check_polls.py --report          # every timer in web/js and whether it stops while the tab is hidden
python3 tools/check-help.py                    # the help centre's links, layout and writing rules
tools/vm/vm.sh test ubuntu                     # a fresh install on a clean system (also debian, fedora, arm64)
```

What each test covers, and the latest results, are in [docs/TESTING.md](TESTING.md).

These checks run once a week on GitHub (Actions, Code and writing checks), with the unit tests under coverage.py.
You can also run them there by hand at any time. They do not run on every push or release.

Claude Code also checks each file it
edits in this repository with `tools/checks.sh --file` (`.claude/settings.json`), which takes about 2 seconds.
The rules are in `ruff.toml`, `biome.jsonc`, `_typos.toml` and `tools/checks/vale`. Each rule that is switched off says why.

The header, menus and Display panel are in `starboard/shell.py`. The server fills them into each page when it first
serves it. So the page files hold only the shell markers (`tools/apply_shell.py` adds those). Design tokens are in
`web/css/tokens.css`; the five designs in `web/css/designs.css`.


## App adapters and the shared pages

Each app that Starboard runs gets one adapter in `starboard/app_adapters/`. The adapter says which shared ideas the app
supports, and how it reads and changes each one. The shared pages draw every idea once, for every app:

| Idea | Read | Changes |
|---|---|---|
| `playing` | what is on screen now | `stop` |
| `people` | accounts, rights and state | `pause`, `resume`, `admin`, `not_admin`, `remove` |
| `libraries` | name, kind, folders and items | `scan`, `refresh` |
| `tasks` | name, when it runs, its last result | `run` |
| `backups` | the app's own backups | `make` |
| `devices` | devices that have signed in | `sign_out` |
| `keys` | the app each key was made for, never the key | `revoke` |

To add an app:

1. Write a class on `app_adapters.AppAdapter` with `id`, `name`, `service_type` and `page`. A read is a method named after
   the idea, such as `libraries(services)`. A change is `<idea>_<action>(services, ids, how)` and gives
   `{changed, skipped, done}`. The page offers an idea only when its read is there, and an action only when its change is.
2. Give each row the keys in `app_adapters.ROW_KEYS`. Skip what has gone, with a reason, or refuse a bad id in words.
3. Add it to `app_adapters.ADAPTERS`. Media servers need nothing: the media server adapter offers what their capabilities say.
4. Add a test class with recorded answers that mixes in `tests/app_adapter_contract.py`.
5. Put `<div class="settings-sections" data-shared-app="<app>" aria-busy="true"></div>` on the app's page, with
   `list-table.js` and `shared-pages.js`. The page then shows the Version row and every part the adapter offers.

The server holds the safety rules (`app_adapters.RISK`). A risky change needs a confirmation, and a delete also needs the
Starboard password. Every change is written to the audit log, read back and said with its old and new state. Nothing is
read until a person asks: the adapter is imported on the first request.

## The help centre

We write the help in Markdown in `docs/help`, to the rules in `docs/help/HOW-THIS-HELP-IS-WRITTEN.md`. The design system's help centre builder
makes its web pages, with the settings in `help-centre.json`. When a change reaches main, `.github/workflows/help.yml`
publishes them on GitHub Pages. To build them here:

```bash
python3 tools/check-help.py
../design-system/tools/help_centre/build.sh _site      # then open _site/help/index.html
```
