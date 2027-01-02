[Help centre](../README.md) · Developers
<!-- help: dev / api -->

# API changelog

What changed in Starboard's API and in the plug-in API, newest first. Each entry is tagged Added, Changed,
Deprecated, Removed, Fixed or Security. Within version 1, changes only add: nothing you rely on is taken away
without warning. A field that will go is marked deprecated first and removed no sooner than 6 months later, in
the next major version.

## Two version numbers

- **Starboard's API** (`/api/v1`): its description, `starboard/openapi.json`, has `info.version`, and
  `GET /api/v1/` answers `api_version`.
- **The plug-in API**: `API_VERSION` in `starboard/plugins.py`. A plug-in names the versions it works with in
  `starboard_api`. Read [What each API version added](plugin-manifest-reference.md#what-each-api-version-added).

## Plug-in API 1.42.0 and Starboard API 1.19.0, 2 January 2027

- **Added:** `setup_wizard` in the manifest: a first-run wizard a plug-in declares as steps of one question, with detection, checks and what each step saves. Starboard draws it with the shared wizard in a slide-out.
- **Added:** Starboard offers the wizard after install and on the plug-in's page. Each step is saved, so the person can resume or skip, and a resting plug-in is never woken to draw it. Read [A setup wizard](plugin-manifest-reference.md#a-setup-wizard-setup_wizard).
- **Added:** shared setup results: `share` (what a plug-in publishes, who may read and who may write) and `uses` (what it reads or writes of another's). A result bound to a setting is that setting. The install panel lists each use.
- **Added:** when a plug-in that another needs was never set up, its steps marked `essential_for` come first in the same wizard. Starboard saves those answers for it.
- **Added:** `GET /api/plugins/<id>/setup`, `/setup/step`, `/setup/finish`, `/setup/skip`, `/setup/reset` and `GET /api/plugins/setup` for Starboard's own pages, and `POST /api/v1/plugin/setup/read` and `/write` (Starboard API 1.19.0) for a plug-in's own key.
- **Added:** the capability `setup-wizard`, and `setup` in each plug-in's listing.
- Nothing was taken away. A plug-in with no `setup_wizard` works as before. Name `>=1.42` in `starboard_api` to use it.

## Plug-in API 1.41.0, 31 December 2026

- **Added:** a `needs_plugins` entry may carry a version range after the id, such as `radio >=0.3.0`. A bare id still works as in 1.21. `needs` (built-in apps) does not change.
- **Added:** Starboard now acts on it. The install confirm step names the plug-ins Starboard adds too, and Starboard installs them first from the catalogue (manifest checked by SHA-256). An update must keep every need true. Starboard will not remove a plug-in that another added plug-in needs: `POST /api/plugins/<id>/remove` answers `409` with `error` and `needed_by`.
- **Added:** `requires` in the plug-in preview (`install`, `have`, `problems`, `sentence`) and `needs_plugins` in each plug-in's listing. Read [What Starboard does with a requirement](plugin-manifest-reference.md#what-starboard-does-with-a-requirement-api-141).
- Nothing was taken away. A manifest with plain ids works as before. Name `>=1.41` in `starboard_api` to use a range.

## Plug-in API 1.40.0, 28 December 2026

- **Added:** `discover.toggles`, up to three ticks on a plug-in's Discover page, each with an `id` and a `label`. Starboard draws each as a tick box beside **Show**. It sends the ticks that are on, as `toggles`, in every request, so a tick combines with each view and with search.
- **Added:** `links` on a Discover item, up to four. Each has a `label`, a `view` (a view's id, or `search`) and a `key` or `q`. It shows as a quiet button that opens that view or search. A link has no address.
- **Added:** the capability `discover-links`. Read [A Discover page](plugin-api-reference.md#a-discover-page-api-129).
- Nothing was taken away. A page with no `toggles`, and an answer with no `links`, work as before. Name `>=1.40` in `starboard_api` to use them.

## Plug-in API 1.39.0, 25 December 2026

- **Added:** `settings_group`, the Settings group a plug-in's settings show in: `setup`, `find`, `watch`, `apps`,
  `people`, `look`, `health` or `adv`. Starboard lists the plug-in in that group, on the Settings home and in its
  search. Read [Where its settings go](plugin-manifest-reference.md#where-its-settings-go-settings_group).
- **Added:** the capability `settings-group`, and `group` on each plug-in in `GET /api/session`.
- **Added:** **Settings by plug-in** on the **Plug-ins** page, a list of every plug-in and the group of its settings.
- **Changed:** a plug-in has no tab of its own in the **Plug-ins** menu. Its page and its address are the same.
- Nothing was taken away. A manifest without `settings_group` still works, and its settings show in Apps and plug-ins.

## Plug-in API 1.38.0, 24 December 2026

- **Added:** the capability `jellyfin-operations-more` and seven Jellyfin operations. Read [App operations](plugin-api-reference.md#app-operations-api-133).
- **Added:** with `jellyfin:refresh` a plug-in tells Jellyfin a file or folder changed (`jellyfin.media.updated`). It also refreshes the Live TV guide (`jellyfin.guide.refresh`) and adds Live TV's own channel lists and guides.
- **Added:** with `jellyfin:read` a plug-in lists Live TV's lists and guides and a library's items, 500 at a time.
- **Added:** `jellyfin.tasks.list` also keeps each task's `Key`.
- **Changed:** Live TV no longer uses `jellyfin:key`. It asks for `jellyfin:refresh` and `jellyfin:read`. An added Live TV moves to them by itself, since the whole key it had covered them. Starboard removes its `jellyfin.json`.
- **Changed:** Library clean-up and On demand can now tell Jellyfin what changed and read a library's items. They move off the key in their own releases. `jellyfin:key` stays for plug-ins from elsewhere until Starboard 1.0.
- **Security:** a path is kept whole only when it is a path, never an address, so a channel list's address with a password is dropped. Live TV may add only its own file names, in one folder, with no `..`. Starboard finds the guide task itself: the plug-in cannot name another task.

## Plug-in API 1.37.0, 24 December 2026

- **Added:** the capability `download-operations` and the permission `downloads:control`. A plug-in pauses, resumes and rechecks downloads in qBittorrent, SABnzbd and NZBGet through Starboard. Read [Download apps](plugin-api-reference.md#download-apps-api-137).
- **Added:** `jellyfin:manage` also lists and changes a library's options and reads and changes one setting of a Jellyfin plug-in. Read [Jellyfin settings](plugin-api-reference.md#jellyfin-settings-api-137).
- **Security:** a change to Jellyfin's settings waits for a person to review it. Starboard reads what Jellyfin has now and lays only the reviewed change over it. It never reads out or changes a setting whose name suggests a key or password. The plug-in never gets the download apps' keys or qBittorrent's sign-in.

## Plug-in API 1.36.0, 22 December 2026

- **Added:** the capability `own-app-password` and the operation `navidrome.library.scan`. An own app with no API key, such as Navidrome, signs in with its admin's user name and password. Read [An app that signs in with a password](plugin-api-reference.md#an-app-that-signs-in-with-a-password-api-136).
- **Security:** the password is given on the plug-in's settings form, with Starboard's password, and kept encrypted. Starboard sends a salted token, never the password.

## Plug-in API 1.35.0, 22 December 2026

- **Added:** the capability `more-resources` and the permission `resources:more`. A plug-in without its own page, such as Convert, may ask for the app ceiling of 2048 MB and 4 processor cores. Before, only a plug-in with `network:port` could. Read [Resources](plugin-manifest-reference.md#resources).

## Plug-in API 1.34.0, 22 December 2026

- **Added:** the capability `own-app-operations` and the permission `app:own`. An app plug-in, such as Kavita or Wizarr, gets named operations in its own app, run by Starboard with the app's key. Read [Operations in its own app](plugin-api-reference.md#operations-in-its-own-app-api-134).
  - Starboard reads the app's key from the plug-in's data folder, a secret it made, or a secret setting. The plug-in never gets it.
  - An action may name an `operation` with `args` instead of a `path`. Starboard runs it when a person selects the button.
- **Added:** `{setting:<key>}` in a container's `env`, for a choice, number, switch or time setting.
- **Security:** a key file that is a link, or a path that leaves the data folder, is refused. An argument Starboard fills from the app's own list is never taken from the caller.

## Plug-in API 1.33.0 and Starboard API 1.18.0, 22 December 2026

- **Added:** the capability `app-operations`, six permissions and `POST /api/v1/plugin/apps/<app>/<operation>` (Starboard API 1.18.0). Starboard runs a named operation in Jellyfin or Reelix for the plug-in, with the key it keeps. Read [App operations](plugin-api-reference.md#app-operations-api-133).
  - Only operations in Starboard's registry, each with its permission, its limit and checked arguments.
  - A risky change waits for a person to review it on the plug-in's page with Starboard's password.
- **Deprecated:** `jellyfin:key` and `reelix:key`. A new plug-in, with `starboard_api` from 1.33, cannot ask for them. Plug-ins that have them keep them, labelled **Has the whole key**. They stop no sooner than 22 December 2027, and only in plug-in API 2.0.
- **Security:** the plug-in never gets the app's key, Starboard never follows a redirect, and the answer has only the fields the operation keeps, masked.

## Plug-in API 1.32.0 and Starboard API 1.17.0, 21 December 2026

- **Added:** the capability `settings-schema`. A plug-in's settings can use the shared settings schema. It adds properties such as `help`, `show_if` and `test`, and five new kinds. Read [Settings in the shared settings schema](plugin-manifest-reference.md#settings-in-the-shared-settings-schema-api-132).
  - A custom page may answer `{"type": "form"}` with a schema. Starboard draws it, checks every value and sends a save to the plug-in only after that. Read [Settings and form pages](plugin-api-reference.md#settings-and-form-pages-api-132).
  - Every secret and address asks for the Starboard password. A plug-in can raise the gate, never lower it.
- **Added:** the capability `task-progress`, the action fields `task` and `time_limit_minutes`, and `POST /api/v1/plugin/tasks/<id>` (Starboard API 1.17.0). Read [Tasks with progress](plugin-api-reference.md#tasks-with-progress-api-132).
- **Changed:** Starboard sends `form` in `X-Starboard-Can`.
- Nothing went. Name `>=1.32` in `starboard_api` to use them.

## Plug-in API 1.31.0, 20 December 2026

- **Added:** the permission `reelix:offer` and the manifest field `reelix_offer`. A plug-in may offer to add itself to Reelix as a download app or a site to search. Read [Adding itself to Reelix](plugin-manifest-reference.md#adding-itself-to-reelix-reelix_offer) and [how Starboard asks the plug-in](plugin-api-reference.md#adding-itself-to-reelix-api-131).
  - Starboard shows the person exactly what it would add. It adds it only after they agree and give Reelix's admin password. The plug-in never gets Reelix's key.
- Starboard's API (`/api/v1`) did not change, and nothing went. Name `>=1.31` in `starboard_api` to use it.

## Plug-in API 1.30.0, 19 December 2026

- **Added:** the container field `build_network`, `none` or `internet`, for a container built from a zip. Read [Built from a zip file](plugin-manifest-reference.md#built-from-a-zip-file).
- **Changed:** a build from a zip now has no network by default. A build that downloads packages needs `"build_network": "internet"`, which uses Starboard's checked proxy to public sites only.
- **Changed:** a build may write up to 6 GB to disk. Starboard stops a build that goes over and removes what it made.
- Starboard's API (`/api/v1`) did not change. Name `>=1.30` in `starboard_api` to use `build_network`.

## Starboard API 1.16.0 (19 December 2026)

- **Added:** `GET /api/v1/widget` (scope `apps`): five counts for Homepage and Homarr. It names no app.
- `apps_up` and `apps_down` count the apps that answer and the apps that do not.
- `updates_waiting` counts the app updates that the last check on Apps, Updates found.
- `downloads_active` counts the download queue.
- `jellyfin_streams` counts the streams playing. It is `null` when Jellyfin is not set up.
- Starboard's API did not otherwise change. Nothing was taken away.

## Plug-in API 1.29.0 (Starboard 0.46.1), 16 December 2026

- **Added:** the manifest field `discover`: a Discover page of the plug-in's own, with views, search and Add. Read [A Discover page](plugin-manifest-reference.md#a-discover-page-discover) and [how Starboard asks the plug-in](plugin-api-reference.md#a-discover-page-api-129).
  - Starboard draws the page and serves the covers from the hosts the manifest names. It sends Add to Reelix itself, so the plug-in never gets Reelix's key.
- Starboard's API (`/api/v1`) did not change. Nothing was taken away. Name `>=1.29` in `starboard_api` to use it.

## Plug-in API 1.28.0 and Starboard API 1.15.0 (Starboard 0.46.0), 16 December 2026

- **Added:** the manifest field `media_types`: up to four more media types for Starboard's list, each with `id`, `label`, `plural`, `icon` and `capabilities`. Read [Adding a media type](plugin-manifest-reference.md#adding-a-media-type-media_types).
  - Starboard's six types (Films, TV, Music, Radio, Books and Audiobooks) cannot be replaced. Starboard keeps the first plug-in's id and ignores a repeat.
  - An unknown kind gets its words and a generic icon, and every filter keeps working.
- **Added:** `GET /api/v1/media-types` (scope `library`), the media types with `core`, `plugin` and `capabilities`. Starboard's own pages use `GET /api/media-types`.
- Starboard took nothing away. Name `>=1.28` in `starboard_api` to use the manifest field.

## Plug-in API 1.27.0 (Starboard 0.45.0), 13 December 2026

- **Added:** the manifest field `provides`, with the value `media-server`, and the block `media_server`. A plug-in with its own container can be Starboard's media server.
  - It answers the media server contract over HTTP at `/media-server/` on its first container's port. Read [A media server in its own container](plugin-manifest-reference.md#a-media-server-in-its-own-container-provides-and-media_server).
  - It needs the permission `slot:media-server`, which is no longer only for plug-ins that come with Starboard.
  - Starboard cuts text to length, caps lists at 200 rows and refuses an answer over 256 KB.
- Jellyfin, Emby and Plex stay built in and need no change. Starboard draws and checks a plug-in that does not use these fields as before.
- Starboard's API (`/api/v1`) did not change. `GET /api/media-server` lists an added media server plug-in with the built-in ones.
- Nothing was taken away. Name `>=1.27` in `starboard_api` to use it.

## Starboard API 1.14.1 (Starboard 0.45.0), 12 December 2026

- **Changed, not breaking:** `GET /api/v1/extras` lists `livetv` only on an install where Live TV still runs inside Starboard. Everywhere else Live TV is the Live TV plug-in, with its own status card.
- **Changed, not breaking:** `POST /api/v1/extras/livetv/run` runs the Live TV plug-in's own **Run Live TV now** while the plug-in is active. It answers `404` when Live TV is not added. `404` was already one of its answers.
- Starboard took away no route, field or scope. The plug-in API stayed at 1.26 for this change: no manifest field changed.

## Starboard API 1.14.0 (Starboard 0.41.0), 28 November 2026

- **Added:** the MCP tool `read_logs` reads Starboard's log or one app's log, newest first, up to 200 lines, masked. It needs the `logs` scope.
- **Added:** the MCP tools `list_apps_and_updates` and `explain_error`. `explain_error` takes one problem from `app_health` by its `id`. It gives the log lines about the app and the help topic. Read [MCP tools](mcp-tools.md).
- **Added:** every MCP answer starts with `untrusted: true`, a `source` and a `notice`. Starboard hides private values before an answer leaves: keys, tokens, emails, addresses, host names, folders and private names. `hidden` counts what it hid.
- **Added:** the three marks sit at the top of an answer. The fields an answer had before stay as they were. An app name or title that held an address or a folder now shows `[address 1]` or `[path 1]`.
- **Added:** each problem in `app_health` has an `id`. `explain_error` takes it.
- **Added:** audit log lines `key_used`, `mcp_error`, `mcp_refused`, `mcp_turned_on` and `mcp_turned_off`.
- **Added:** `mcp_call` adds the key's name, the outcome, a count of hidden values and the answer's size.
- **Added:** `key_created` adds the scopes, the end date and its source. `key_revoked` adds the key's name. No line holds a key, a password, a question or an answer.
- **Changed, not breaking:** a tool that does not exist, or that the key may not use, answers the same `-32602` as before. The words no longer repeat the name you sent.
- **Changed, not breaking:** a pattern in a tool's arguments now ends at the end of the text. `0123456789ab\n` no longer fits `^[0-9a-f]{12}$`.
- Starboard took away or changed no route, route field or scope. A key with no scopes still lists every tool that needs no explicit scope.
  Starboard API 1.13.0 is plug-in API 1.25 (`fetch`).
## Plug-in API 1.26.0 (Starboard 0.41.0), 28 November 2026

- **Added:** a custom page may answer with the one shared wizard, `{"type": "wizard"}`.
  - It has steps with one question each and a preview on each option.
  - It has **Current** and **Recommended** tags, and `mode: "again"` for a set-up run a second time. The summary then lists only what changes.
  - A step marked `optional` says **(optional)** and has **Skip this step**. A step marked `required` shows the error summary.
  - The end is **Check your answers**. Starboard sends the answers as `{"action": "wizard", "answers": {...}}`.
- **Added:** `{"type": "sentence"}`, a setting read as one sentence with a select in each gap. Starboard saves a change at once with
  `{"action": "choose", "id", "value"}`.
- **Added:** on a list, `layout: "media"` with `media` on an item draws media cards. A card has a picture, its length and a short preview.
  Starboard fetches both from your `<choices>/media` path, and plays the preview only when pressed.
- **Added:** on a list, `more_switch` with `more` on items adds **Show more settings**.
- **Added:** on a list, `preview` shows a picture or a drawing made of styles, never video.
- **Added:** on a list, `desktop_only` shows a plain notice on narrow screens.
- Starboard names what it draws in `X-Starboard-Can`: `wizard`, `sentence`, `media`, `more` and `desktop`. An older plug-in sends none of these,
  and Starboard draws its page as before.
- Nothing was taken away. Name `>=1.26` in `starboard_api` to use any of them. Read
  [Pages made of the shared parts](plugin-api-reference.md#pages-made-of-the-shared-parts-api-126).
## Plug-in API 1.25.0 and Starboard API 1.13.0 (Starboard 0.41.0), 28 November 2026

- **Added:** the permission `fetch` and the manifest field `fetch`, up to 12 site names such as `api.openverse.org`. A plug-in on its own
  network (no way out) asks Starboard to fetch an https address from one of its sites with `POST /api/v1/plugin/fetch`. Read
  [Fetching from named sites](plugin-api-reference.md#fetching-from-named-sites-api-125).
- **Added:** limits Starboard enforces on a fetch. It refuses other sites and non-public addresses. It follows at most 3 redirects to
  listed sites and stops at 25 MB and 30 seconds. It runs one fetch at a time.
- **Added:** a record of every fetch, shown under **What it fetched** on the plug-in's page: time, site, what for, size and result.
  It keeps the last 200 and never a path, a key or an answer.
- **Added:** the permissions `handoff:send` and `handoff:receive` and the volumes `handoff/<kind>:send` and `handoff/<kind>:receive`.
  They give one shared folder for one kind of thing, such as `tv-pack`. One plug-in puts files in it and another uses them. Read
  [Handing files to another plug-in](plugin-api-reference.md#handing-files-to-another-plug-in-api-125).
- **Added:** the capabilities `fetch` and `handoff` in `GET /api/v1/`.
- Nothing was taken away. Name `>=1.25` in `starboard_api` to use any of these.

## Plug-in API 1.24.0 and Starboard API 1.12.0 (Starboard 0.40.0), 27 November 2026

- **Added:** the permission `power:hold` and `POST /api/v1/plugin/hold`. With them a plug-in such as UPS and power asks
  Starboard to hold its heavy automatic work while the computer runs on battery. During a hold, Starboard does not start
  its background jobs, scheduled backups or other plug-ins' scheduled jobs by itself. It pauses downloads as Download hours
  does.

  The background jobs are Live TV, watch history, listening progress and the automatic updates. A hold ends by itself after 10 minutes unless the plug-in asks again (30 at most), and what was due starts at the next
  check. Anything a person starts themselves still runs. Read
  [Holding heavy jobs](plugin-api-reference.md#holding-heavy-jobs-api-124).
- **Added:** the setting type `time`, one time of day such as `22:00`, drawn as a time box that saves when you leave it.
- **Added:** `held` in the answers of `/api/v1/download-hours`: whether a plug-in holds heavy work now, why, until when and by whom.
- Nothing was taken away. Plug-in API 1.18 was left for this change; the next additive version is 1.24 (1.23 is taken by DASH-585 and DASH-604). Name `>=1.24` in
  `starboard_api` to use either addition.

## Plug-in API 1.23.0 (Starboard 0.40.0), 27 November 2026

- **Added:** `replaces_or_adds`, one line (up to 140 characters) on what a plug-in replaces or adds to, in the manifest and in a
  catalogue entry. Also `icon`, the name of one icon in Starboard's set for the plug-in's tab in Settings, Plug-ins. Read
  [What it replaces or adds to](plugin-manifest-reference.md#what-it-replaces-or-adds-to-replaces_or_adds) and
  [The tab icon](plugin-manifest-reference.md#the-tab-icon-icon).
- **Changed:** nothing a plug-in relies on. A plug-in that does not use the new fields works as before. The route
  `GET /api/session` lists each added plug-in with `icon`. It is empty when the plug-in names none, or one Starboard does not have.

## Plug-in API 1.21.0 (Starboard 0.40.0), 27 November 2026

- **Added:** `needs_plugins`, the plug-ins a plug-in needs, and `switch`, the setting that is a plug-in's main switch. Turning off a
  plug-in, or saving its switch as inactive, asks first when other active plug-ins need it.

  The route answers `409` with the words to show and the plug-ins' names. The same request with `confirm_dependents`
  set to `true` turns them off too. Read
  [Plug-ins that need another plug-in](plugin-manifest-reference.md#plug-ins-that-need-another-plug-in-needs_plugins-and-switch).
- **Changed:** nothing a plug-in relies on. `POST /api/plugins/<id>/disable` and `PUT /api/plugins/<id>/settings` may now answer `409`
  for a plug-in that others list in `needs_plugins`; none does today. A plug-in that does not use the new fields is drawn as before.
## Plug-in API 1.22.0 and Starboard API 1.11.0 (Starboard 0.40.0), 27 November 2026

- **Added:** `starboard_tested`, the newest plug-in API version a plug-in was tested with. Also `capabilities`, the optional
  parts it needs or uses by name, and `GET /api/v1/` answers `capabilities`, the names this Starboard has. A plug-in that needs a
  name that is not there is not added. A catalogue version with `capabilities_needed` that this Starboard lacks is not
  offered, as [Capabilities](plugin-manifest-reference.md#capabilities-api-122) says.
- **Changed:** the plug-in tester warns when `starboard_api` has no top end or reaches past the next major version. It also
  warns when it starts lower than the version a field you use came in at. The tester also says when `starboard_tested` is missing.
- **Added (Starboard API 1.11.0, DASH-566):** `GET /api/v1/` answers `media_server`, with `id`, `name` and `capabilities`. The
  `id` is `jellyfin`, `plex`, `emby`, or empty when none is in use. The `capabilities` are the jobs Starboard can do with that
  server (`play`, `watched`, `restart` and the rest).

  A plug-in that works with more than one media server can read it to draw only what the server in use can do. It is read from
  Starboard's settings alone, so asking costs nothing. Plex and Emby now offer `play` and `watched`.
- **Added:** a plug-in that uses a manifest part that is going shows a warning on its page and in the plug-in tester. The
  warning gives the day it stops, and becomes an error once it has been removed. Starboard counts, on this computer, which key still calls a route that is going.
- Nothing was taken away. Name `>=1.22` in `starboard_api` to use either field.

## Starboard API 1.10.0 (Starboard 0.40.0), 26 November 2026

- **Added:** `deprecations` in `GET /api/v1/`: the features that are going, each with `method`, `path`, `deprecated` and `sunset`
  (dates), `replacement` and `removed`. It is empty until something is deprecated.
- **Added:** every answer from a route that is going carries `Deprecation: @<Unix time>` ([RFC 9745](https://www.rfc-editor.org/rfc/rfc9745))
  and `Sunset: <date>` ([RFC 8594](https://www.rfc-editor.org/rfc/rfc8594)). It also has a `Link` with `rel="deprecation"` to the page about the change.
  Once it is removed it answers [`410 gone`](../../api/errors.md#gone), never a bare not found.
- **Added:** an entry in `deprecations` may name a part of a plug-in's manifest, in `manifest` (such as `permission:jellyfin:key`), instead of
  `method` and `path`.
- Nothing was taken away: every 1.9.0 address answers as before.

## Plug-in API 1.20.0 (Starboard 0.40.0), 26 November 2026

- **Changed:** a plug-in that this Starboard cannot run is now stopped when Starboard starts, and shows **Needs an update**.
  Before, it showed **Not supported** and kept running. It cannot run when its `starboard_api` leaves out this API. Nor can it
  run when it uses a field, permission, card type, setting type, event or container option that no longer exists.

  Its settings, data
  and key are kept, the page says why in words, and **Check for an update** or **Roll back** work as before. No 1.x
  release removes anything, so this changes nothing for a plug-in that fits.
- **Changed (security):** a plug-in's own key is new each time the plug-in starts or updates, and the old one is revoked. A
  key ends 30 days after it was last used, so a copied key stops working.

  A plug-in must read `/run/starboard/key` for each call, as Starboard's helper does. The key of a plug-in with no container on the `lan` network works on its socket only. Keys made
  before get 30 days from the first start of this version and stay the same until the plug-in next starts.
- **Added:** `first_sign_in`, a password Starboard makes for an app plug-in and shows once on its page. The app then does
  not start with a default one that everyone knows. The manifest names the sign-in name and the `{secret:name}` the app
  reads from its environment. It also names a file the app's start-up writes once it has set the password.

  Starboard offers
  **Show the password** only after that file is there, asks for the Starboard password, shows it once and keeps only
  the date. Read [A first sign-in shown once](plugin-manifest-reference.md#a-first-sign-in-shown-once-first_sign_in).
- **Changed:** nothing a plug-in relies on. A plug-in that does not use it is drawn as before. Name `>=1.20` in
  `starboard_api` to use it, so an older Starboard offers the earlier version instead of one whose password nobody is shown.

## Plug-in API 1.19.0 (Starboard 0.40.0), 25 November 2026

- **Added:** `requires`, the system a plug-in needs, as a list of up to four needs: `"jellyfin"`, `"jellyfin only"`,
  `"plex or emby"`, `"reelix"`. Starboard shows it as a tag in words on the Catalogue, the plug-in's page, Manage and
  Ready to update. It says why when the system is not on this Starboard. An empty list says it needs nothing, as
  [What it needs](plugin-manifest-reference.md#what-it-needs-requires) explains.
- **Changed:** nothing a plug-in relies on. A manifest without `requires` gets its tag from the permissions it already
  asks for. The permissions `jellyfin:key`, `jellyfin:metadata` and `jellyfin:libraries` mean Jellyfin. The permission
  `reelix:key` means Reelix and `usenet:servers` means SABnzbd or NZBGet.

  No plug-in is stopped, refused or failed because its system is missing.
- Version 1.18 is kept for the `power:hold` permission and the time setting type (DASH-572). Name `>=1.19` in
  `starboard_api` to use `requires`.

## Plug-in API 1.17.0, Starboard 0.31.0, 25 November 2026

- **Fixed:** a `sparkline` card for a plug-in that is not set up yet may answer an empty list of `series`. It adds a
  `note` that says why. Before, Starboard refused it although the dashboard already showed the note.

## Plug-in API 1.17.0 and Starboard API 1.8.0 (Starboard 0.25.0), 20 November 2026

- **Added:** the `sparkline` card type. Each of up to 8 `series` has a `title` and 1 to 96 `points`
  (numbers of 0 or more, `null` for a gap). Each may have a `unit` and `detail`, and the card a `note`.

  Starboard draws a
  small line for each series, hidden from screen readers, and the latest, lowest and highest value in words, which
  everyone reads. Read [Sparkline cards](plugin-api-reference.md#sparkline-cards-api-117).
- **Added:** the `alerts:send` permission (low risk, no key scope) and `POST /api/v1/plugin/alerts`. A plug-in raises
  and clears its own alerts with `key`, `state` (`raised` or `cleared`), `title`, `message` and `level`. Each is sent
  once until cleared, only while alerts are on. It goes through the same channel, `alert.raised` and `alert.cleared`
  events and log as Starboard's own.

  The answer is `{"ok": true, "sent": true}`, or `false` when nothing was sent. Only the plug-in's own key works, while
  the plug-in is active and approved `alerts:send`; any other key gets `404 not_found`. Each plug-in may send up to 30
  new alerts an hour, then gets `429 rate_limited` with `Retry-After`. Read
  [Sending alerts](plugin-api-reference.md#sending-alerts-api-117).
- **Added:** `GET /api/v1/logs/limits` answers `show_lines` (50, 100, 200, 500 or 1000; 200 by default), `show_lines_choices`
  and `alerts_only` (errors and warnings only). The route `POST /api/v1/logs/limits` sets them. They change what System,
  Logs, Copy and Download show, not what is stored.
- **Changed:** in `openapi.json`, `x-right` may be `plugin`, for an address answered only to a plug-in's own key.
- Nothing was taken away: every earlier address and card answers as before. Name `>=1.17` in `starboard_api` to use
  either.

## Starboard API 1.7.0 (Starboard 0.23.0), 19 November 2026

- **Added:** `POST /mcp`, for AI assistants that speak the Model Context Protocol (MCP), over its Streamable HTTP
  transport. One JSON-RPC 2.0 message goes in and one JSON answer comes back, never a stream. It takes `initialize`,
  `ping`, `tools/list` and `tools/call`; a notification gets `202`.

  It is off until the owner turns on **AI assistants** in Settings, Security, API keys (`403 mcp_off`). It works only
  with a **Read only** key (`403 read_key_needed`). Its tools only read, each through the same route and scope as the
  address it is named after. Each call is written to the audit log, as [MCP tools](mcp-tools.md) says.
- **Added:** `links.mcp` in `GET /api/v1/`.
- Nothing was taken away: every earlier address answers as before.

## Plug-in API 1.16.0, Starboard 0.24.1, 19 November 2026

- **Changed:** a file streamed to a plug-in's `choices` path plus `/file` may be up to 100 MB, not 60 MB. A plug-in
  can then take larger files such as a TV channel's holding slide. A plug-in still refuses what is too big for it.

## Plug-in API 1.16.0 (Starboard 0.23.0 and 0.24.0), 19 November 2026

- **Added (Starboard 0.24.0):** custom pages that save in place, choose several and come in cards (19 November 2026). Starboard sends
  `X-Starboard-Can: partial,picker,cards` with every call to a custom page. A plug-in may then answer an action with
  `"partial": {"menus": [ids]}` and only those menus and their items.

  It may give an item a `picker` and `pick` in its `actions`, for a slide-out. The slide-out sends `browse` for each
  page and `pick` with the ticked `ids`. It may send
  `"layout": "cards"` and `hints`, and give an item an `image` and its `attach` a `detach_label`.

  Read
  [Save in place, choose several, cards and pictures](plugin-api-reference.md#save-in-place-choose-several-cards-and-pictures-api-116).
  An older Starboard sends no header, and a plug-in that gets none answers as before.
- **Changed (Starboard 0.24.0):** a link on a custom page's item may go to the plug-in's own published port. It now opens at the
  address the page was opened with, as Its web page does.

- **Added:** the `disk.changed` event, with the `system:read` permission. It reports a pool job the root helper finished
  (`action`, `state`, `disk`, `erased`, `result`), however it was asked for. A notifications plug-in can then say when a
  disk is erased, added to the pool or taken out of it. Name `>=1.16` in `starboard_api` to use it.

- **Fixed:** a plug-in on its own network (`default`) or the VPN can reach Starboard's API again (DASH-482). Starboard
  runs on the server's own network, so it could never join the plug-in's network, and `http://starboard:8095` did not
  answer there.
- **Added:** `STARBOARD_API_SOCKET`, `/run/starboard/api.sock`, in every plug-in container: a Unix socket Starboard
  keeps in the plug-in's run folder while the plug-in is active. Send the usual HTTP requests to it, with the path
  from `STARBOARD_API` and the plug-in's own key. It answers only `/api/v1`, and refuses any other key with `401`.

  The plug-in's own network stays internal. Read
  [Settings and key files](plugin-api-reference.md#settings-and-key-files).
- **Changed:** Starboard no longer tries to join each plug-in's network when it starts one.
- **Added:** `STARBOARD_HOME_ADDRESS` for a container with `publish` on the `lan` network: its own address on the
  home network, such as `http://192.168.1.20:8790`. Create your own TV channel gives it to Jellyfin's Live TV.
- **Changed:** a custom page's `add` box and an item's `attach` form take plain text, not only a web address. A
  plug-in can then ask for a name or a number. Check what you are sent: the browser no longer checks it is an address.
- **Changed:** Starboard turns on a plug-in once it is installed, from a catalogue, an address or a zip file. One
  with `setup_required` or required settings stays waiting until they are saved, as before. Plan for your first
  start to come straight after the install.
- Nothing was taken away: every 1.15 plug-in works as before, and `STARBOARD_API` is as before.

## Starboard API 1.6.0 (Starboard 0.20.0), 16 November 2026

- **Added:** `GET /backup/copies`, with the `system` scope and a read key. It says where copies of full backups go off
  this computer (another disk, a share or a cloud service) and how many are kept there. It also gives the last copy and
  the last Test connection, never a password, key or rclone config. Read [the API reference](api-reference.md#get-apiv1backupcopies).
- **Added:** `POST /backup/copies/test`, with the `system` scope and a manage key: Test connection, as the button on
  Settings, General, Backup/Logs. In 2 minutes at most, it reaches the place, writes a small file, reads it back and
  removes it. It checks there is room for the newest backup, and keeps the result.

  It answers `409 not_set_up` when no place is set up, and `409 cannot_test` when a test is already running. An
  `error` that starts `SIGNIN|` means a cloud service no longer accepts the sign-in.
- Nothing was taken away: every earlier address answers as before.

## Starboard API 1.5.0 (Starboard 0.20.0), 16 November 2026

- **Added:** Install all updates, for keys that ticked `updates`. The route `GET /updates/all` says what would install,
  in the order it runs: the other apps, Jellyfin's plug-ins, Starboard's plug-ins, Reelix, then Starboard last. It says
  what is held back with `why`. These are plug-ins asking for new permissions or coming as a zip file, new major
  versions, or anything Starboard cannot update from here.

  With a manage key, `POST /updates/all` starts them as one batch, one at a time, each with its own copy, check and
  way back. Send `{"targets": [...]}` to run only the ones you showed someone. It answers 202 with the batch's run,
  which `GET /updates/runs/{id}` follows.

  The run's steps are the updates, with the states `went-back` and `held` too. The batch ends `updated`,
  `some-updated`, `went-back` or `failed`. Read [the API reference](api-reference.md#post-apiv1updatesall).
- **Added:** `big_change` on apps and Reelix in `GET /updates`.
- Nothing was taken away: every 1.4.0 address answers as before.

## Starboard API 1.4.0 (Starboard 0.20.0), 16 November 2026

- **Added:** the log limits, for keys that ticked `logs`. The route `GET /logs/limits` says how long Starboard keeps
  its logs (`keep_days`, 30 by default) and the most they may take together (`max_mb`, 50 by default). It also says
  what they take now, what the limits cover, and the apps' own limit read from Docker (`apps`).

  With a manage key, `POST /logs/limits` with `{"keep_days": 14, "max_mb": 25}` changes them, from the same choices
  as the page. Older days go at once. Read [the API reference](api-reference.md#post-apiv1logslimits).
- **Added:** `POST /logs/delete` with `{"confirm": true}` and a manage key that ticked `logs`: Delete all logs, as on
  Settings, General, Backup/Logs. Today's file and the audit log are emptied, not removed, and the first new
  line says which key deleted them.
- **Changed:** a manage key with `logs` may change these two settings and delete the logs. It is the second exception
  to "a key never changes settings", after `updates`. A key with no scopes still has neither.
- Nothing was taken away: every 1.3.0 address answers as before.

## Starboard API 1.3.0 (Starboard 0.19.0), 15 November 2026

- **Added:** `GET /downloads/issues`, with the `downloads` scope and a read key. It lists every download in the queue
  that needs attention or failed. Each has its app, download client, the app's own state, every message, size,
  progress and age. It also has the indexer, paths inside the container, the ids in Reelix or the app, the download
  client's ids and what Starboard already tried.

  The `markdown` field holds the same as Markdown, with a short prompt at the top for an AI helper. Each app's queue
  is asked only when you call it, at most every 10 seconds. Keys, passwords, tokens, private addresses and full
  download addresses are taken out. Read [the API reference](api-reference.md#get-apiv1downloadsissues).
- **Fixed:** an update run's `kind` in `GET /updates/runs` can be `jellyfin-plugins` (Jellyfin's own plug-ins updated by
  Starboard, DASH-422), which the description now lists.
- Nothing was taken away: every 1.2.0 address answers as before.

## Starboard API 1.2.0, 14 November 2026

- **Added:** updates, for keys that ticked the new `updates` scope. As with `logs`, a key with no scopes does not have
  it. The route `GET /updates` lists what can be updated (Starboard, Reelix, the other apps and the plug-ins). It uses
  what Starboard already knows, and shows the update running now.

  The route `POST /updates` with `{"target": "plugin:direct-play"}` starts an update to the newest version Starboard
  knows, and answers `202` with the run. The routes `GET /updates/runs` and `GET /updates/runs/{id}` give each
  update's steps and how it ended. The route `POST /updates/rollback` rolls a plug-in back to the version kept before.
  Read [the API reference](api-reference.md#updates).
- **Added:** each update has the same backup, health check and way back as on the pages. It writes `update_started`
  and `update_finished` lines in the audit log, and the `api_write` line. One update runs at a time. Never from an
  address the key gives.
- **Added:** the errors [`update_running`](../../api/errors.md#update_running) and
  [`cannot_update`](../../api/errors.md#cannot_update), both `409`.
- **Changed:** the API reference says that `logs` and `updates` are only for keys that ticked them.
- Nothing was taken away: every 1.1.0 address answers as before, and a key made before keeps what it had.

## Starboard API 1.1.0, 13 November 2026

- **Added:** reads for the rest of the pages: `/calendar` (with `?month=`), `/requests`, `/transfer`,
  `/download-hours`, `/history`, `/library`, `/library/search` and `/library/status`. Also `/uptime`, `/app-updates`,
  `/numbers`, `/containers`, `/version`, `/system/history` and `/extras`.
- **Added:** the `manage` right (**Read and manage**, keys `sb_manage_...`) and the everyday actions, each a `POST`.
  They are `/downloads/actions`, `/download-hours`, `/requests/{id}/approve` and `/decline`, `/library/refresh`,
  `/containers/check`, `/alerts/test` and `/extras/{name}/run`. A read key gets `403`
  [`right_needed`](../../api/errors.md#right_needed). Bodies are JSON of up to 64 KB, `Idempotency-Key` makes a retry
  safe, and every change is in the audit log.
- **Added:** `/events`, Server-Sent Events: apps going down and coming back, alerts, new items, finished downloads
  and playback starting. Each is heard only by keys whose scopes cover it.
- **Added:** the scopes `library` and `requests`, and scopes and the right chosen in **Make a key**.
- **Added:** `/logs`, Starboard's log with addresses, names and keys taken out, for the `logs` scope only: a key with
  no scopes does not read it. For AI assistants, read [Connect an AI assistant](connect-an-ai-assistant.md).
- **Added:** each write in the description has `x-right: manage`; the errors `not_set_up`, `app_failed`,
  `too_large` and `too_many_streams`.
- **Changed:** a `Link` header for the next page keeps the other query parameters, such as `limit`.
- Nothing was taken away: every 1.0.0 address answers as before, and a read key works as it did.

## Plug-in API 1.15.0 (Starboard 0.19.0), 15 November 2026

- **Added:** `build` on a container (DASH-414), for a private plug-in with no registry, such as On demand. Starboard
  builds its image from the `Dockerfile` in the plug-in's zip file and tags it `local/<id>:<version>`.

  It is installed with **Settings**, **Plug-ins**, **Add a plug-in**, **Upload a zip file**, and updated with
  **Update from a zip file** on its page. **Roll back** works as for any plug-in, and the zip and the Dockerfile are
  checked first. The build is limited to 2 GB of memory, 2 processor cores, 20 minutes and an image of up to 3 GB. Read
  [Built from a zip file](plugin-manifest-reference.md#built-from-a-zip-file).
- **Added:** `jellyfin_libraries` and the permission `jellyfin:libraries` (medium risk, DASH-430): Jellyfin libraries
  for folders the plug-in fills. Starboard adds them each time the plug-in is turned on. Real-time monitoring stays off unless
  the plug-in sets `realtime_monitor`. Read
  [Jellyfin libraries](plugin-manifest-reference.md#jellyfin-libraries).
- **Changed:** a manifest with `build` from an address or a catalogue is refused, with words that point to the zip.
- **Added:** the permission `library:holding` (high risk) with the volume `media:holding`: the media folder, read and
  write, at `/media`. A plug-in can then move films and series into the holding folder inside it,
  `media/.holding/<plug-in id>/`, keeping their folders, and put them back. A container that mounts it may
  run as `"user": "media"`, as
  [The holding folder in the media folder](plugin-manifest-reference.md#the-holding-folder-in-the-media-folder) explains.
  (DASH-406, for Library clean-up)
- **Added:** `restore` in a custom setting item's `actions`, drawn as a **Put back** button on the row and sent as
  `{"action": "restore", "id"}`. (DASH-406)
- **Added:** `titles` on a card (DASH-443): a title for each card size (`small`, `medium`, `half`, `wide`, `full`).
  Each is the card's heading on its own, on one line, at that size; the plug-in's name follows it for screen readers.

  Each is limited to what fits on one line in that size: small 17, medium 28, half 22, wide 43 and full 45
  characters. A longer title is refused by the manifest check and named by the plug-in tester. A size left out shows
  the plug-in's name with the card's `title`, as before. Read
  [A title for each size](plugin-manifest-reference.md#a-title-for-each-size-api-115).
- **Changed:** on a small card the band's status chip shows only its icon; its words are still read to screen readers.
- Nothing was taken away: a plug-in made for 1.14 works as before.

## Plug-in API 1.14.0 (Starboard 0.18.0), 14 November 2026

- **Added:** a card's own refresh time, `refresh_seconds`, from 10 to 3600 seconds, in the manifest and in the card's
  answer. The answer wins, so a plug-in setting can change it. 10 seconds is the quickest: a smaller value in an answer is
  raised to 10, and one in a manifest is an error. Read
  [How often a card is asked](plugin-api-reference.md#how-often-a-card-is-asked-api-114).
- **Added:** the dashboard asks cards due at the same time in one request, and nothing while the tab is hidden.
- **Added:** `recommended` on an entry in Starboard's own catalogue, shown in **Recommended** at the top of the
  Catalogue with a chip. Adding stays a choice, with what it may do and the password.
- **Added:** `logo` (DASH-428): a small SVG or PNG beside the manifest, with `alt`, checked and cleaned by Starboard.
  An SVG is up to 16 KB with no scripts, styles, pictures, event handlers or outside links. A PNG is square, 32 to 256
  pixels, up to 32 KB.

  It shows in **Manage**, the **Catalogue**, the plug-in's page and its cards; without one, the initials show. A
  catalogue entry may carry it as `logo` (a data address) and `logo_alt`. Read
  [Logo](plugin-manifest-reference.md#logo).
- **Added:** the card band (DASH-428, design 2). Every plug-in card has a grey band with the logo and the plug-in's
  name as the heading. It also has a status chip and when it last updated, from `status`, `status_label` and `updated`
  in the card's answer. Read [The card band](plugin-api-reference.md#the-card-band-api-114).
- **Added:** a job on a schedule from the plug-in's settings (DASH-432). A setting of type `schedule` holds every day,
  every week on a day, or every month on a date, at a time. A job names it in its `schedule`, and it is shown in
  **System**, then **Jobs**, with when it runs next and **Run now**. Read
  [A job on a schedule from its settings](plugin-manifest-reference.md#a-job-on-a-schedule-from-its-settings).
- **Added:** the permission `jellyfin:metadata` (medium risk) and the volumes `jellyfin-metadata` and
  `jellyfin-metadata:ro`: Jellyfin's metadata folder at `/metadata`, mounted only when granted, and `"user": "media"`
  with it. Read [Jellyfin's metadata folder](plugin-manifest-reference.md#jellyfins-metadata-folder).
- **Added:** `update` (DASH-424): a `before` step on the installed version and an `after` step on the version
  running at the end. Each is a `POST` with a time limit of 5 to 300 seconds; a failing `before` stops the update with
  nothing changed.

  The field `health_wait_seconds` takes 10 to 600, 60 by default. After every update Starboard waits for the new
  version's `health` path, and goes back to the version before by itself when it does not answer. The field
  `migrations` holds `rename`, `remove` and new `defaults` for saved settings, by version, kept for Roll back. Read
  [Updates](plugin-manifest-reference.md#updates) and [Write a plug-in that updates safely](update-a-plugin-safely.md).
- **Added:** **What is new since** the installed version, from the new version's `changes`, in the warning before an
  update. It shows the settings that move and how the update is kept safe.
- **Changed:** an update and a Roll back run as steps in a dialog, followed with `GET /api/updates/runs/{id}/job` on
  Starboard's own pages. The routes `POST /api/plugins/{id}/update` and `/rollback` answer with the run.
- **Changed:** the plug-in tester warns when `changes` has nothing for the manifest's own version. It gives a tip when
  a plug-in with jobs has no `before` step.
- **Changed:** the plug-in tester reports a logo that fails its checks, and a `status` Starboard does not know in a
  card's `example`. It suggests a logo and a status where there is none.
- **Changed:** `GET /api/plugins` and `GET /api/plugins/cards` (Starboard's own pages) give each plug-in's `logo`,
  `{url, alt}` or `null`; `GET /api/plugins/{id}/logo` serves the cleaned copy; a card's answer has `asked`. The
  public `/api/v1` did not change.
- Nothing changed for a card without `refresh_seconds`: it is asked once a minute, or every `refresh_minutes`.
- A plug-in without `update` is updated as before, with one addition. When it has a `health` path, Starboard waits up
  to 60 seconds for it after the update. It goes back by itself if it does not answer.
- Nothing was taken away: a manifest that worked with 1.13 works the same. Its cards gain the band with its
  initials and when Starboard last asked it.

## Plug-in API 1.13.0, 13 November 2026

- **Added:** app plug-ins (DASH-411), a whole app kept out of the main install, such as Jellystat with its
  database. Read [App plug-ins](plugin-manifest-reference.md#app-plug-ins).
- **Added:** the permission `network:port`, and `publish` on the `lan` network with `host_port`. They put the app's own
  web page on the home network, at a port Starboard chooses and keeps.
- **Added:** `{secret:<name>}`, `{jellyfin:url}` and `{jellyfin:key}` in `env`; `tmpfs`; `data:<path>`,
  `data/<folder>:<path>` and `media/<one folder>:ro` in `volumes`; `pids` in `resources`, up to 1024.
- **Added:** `adopt`, which copies an app the main install already runs into the plug-in, never moving or changing
  its folders.
- **Added:** removing a plug-in asks where its folder goes: kept in `data/plugins/.removed`, or the holding folder.
- **Added:** `rest` in a catalogue entry, the memory and processor an app uses at rest.
- **Changed:** `env` names may have lower case letters, such as `serverIP`.
- Nothing was taken away: a manifest that worked with 1.12 works the same.

## Plug-in API 1.12.0, 13 November 2026

- **Added:** `"user": "media"` on a container that mounts a `media/<one folder>` volume. It runs as the media folder's
  owner (the apps' user from **Install apps**), so the files it adds are the person's own. Starboard makes each
  missing `media/<one folder>`, owned by the user the container runs as, and leaves one that is there already as it
  is.

  People read that it runs as the media folder's owner before they add it. Read
  [Containers](plugin-manifest-reference.md#containers).
- **Added:** `link` on a custom setting's item, `{"url", "label"}`. It is a link that opens in a new tab, such as a
  search for the title on another site. Only `http` and `https` addresses are kept. Read
  [Custom pages](plugin-api-reference.md#custom-pages).
- **Added:** `state_label` on a custom setting's item: the plug-in's own words for its state, such as `Added`. They
  show in place of **Works** or **Not answering**, in the state's colour.
- **Added:** `file_only` on a custom setting's `add`: only the file picker is shown, for a plug-in that takes files and
  never an address.
- An older Starboard refuses `"user": "media"`, so set `starboard_api` to `>=1.12` when you use it. It ignores `link`
  and `file_only` (it shows the add box's address field too).

## Plug-in API 1.11.0, 13 November 2026

- **Added:** four events, each from a check Starboard already makes every 5 minutes. They are `request.available`
  (with `media:read`), `download.failed` (with `downloads:read`), `disk.nearly_full` (with `system:read`) and
  `update.available` (with `apps:read`). Read [Events](plugin-api-reference.md#events).
- **Added:** `readonly` on a custom setting's list with `"layout": "folds"`: tables to read, with no tick boxes, states or
  buttons. Read [Tables to read only](plugin-api-reference.md#tables-to-read-only-api-111).
- An older Starboard refuses a manifest that lists the new events, so set `starboard_api` to `>=1.11` when you use
  them. It ignores `readonly`.

## Plug-in API 1.10.0, 13 November 2026

- **Added:** `changes`, an optional list of the plug-in's own changes by version, in Keep a Changelog's types
  (`added`, `changed`, `deprecated`, `removed`, `fixed`, `security`). After an update, a Roll back or an update from
  an address, the plug-in's **State** shows **What is new**. It lists the changes between the two versions, until
  someone chooses **Got it**.

  Nothing is fetched: Starboard reads them from the manifest it already has. Read
  [Changes](plugin-manifest-reference.md#changes).
- A plug-in without `changes` still works. Its **State** shows the catalogue's line about the version, or says its
  maker did not list what changed.
- An older Starboard refuses a manifest with `changes`, so set `starboard_api` to `>=1.10` when you use it.

## Plug-in API 1.9.0, 13 November 2026

- **Added:** `publish` on a container with `network: vpn` and a `port`. Starboard puts that port on Gluetun, so the
  home network can reach the container, and restarts Gluetun once when the plug-in starts. Use it only when
  something outside the server must open the container's address. An example is a TV app that plays a stream
  address Jellyfin hands it, as [Containers](plugin-manifest-reference.md) explains.
- An older Starboard refuses a manifest with `publish`, so set `starboard_api` to `1.9` when you use it.

## Plug-in API 1.7.0, 13 November 2026

- **Added:** a custom setting's list may have sub menus in `menus`, each with a `parent` for the level it opens from.
  Each item and switch has a `menu`. Read [Sub menus](plugin-api-reference.md#sub-menus).
- **Changed:** **Test all** shows only on a list whose items can be tested, or that has none yet.
- **Changed:** a plug-in's **State** says its version, for plug-ins built into Starboard too.
- Nothing in the manifest changes, so `starboard_api` can stay as it is. An older Starboard leaves `menus` out and
  shows every item in one list.

## Plug-in API 1.5.0, 12 November 2026

- **Added:** a setting may have a `group`. Each group is its own section of the plug-in's page in Settings.
- **Added:** a choice may be `{"value": ..., "label": ...}`, so people choose by name. `settings.json` still holds
  the value.
- **Changed:** the plug-in's page follows Starboard's settings patterns. Numbers save as soon as they change,
  the plug-in's buttons are in an Actions section, and nothing shows a toast for a saved setting.
- A manifest that uses either needs `">=1.5 <2.0"` in `starboard_api`. An older Starboard refuses it.

## Plug-in API 1.6.0, 12 November 2026

- **Added:** the `reelix:key` permission, with Reelix's address and key in `/run/starboard/reelix.json`.
- **Added:** the `usenet:servers` permission, with the active news servers from NZBGet or SABnzbd in
  `/run/starboard/usenet.json`. Both are high risk and shown as new in an update's warning.

## Plug-in API 1.4.0, fixes, 12 November 2026

- **Fixed:** what a plug-in reads comes as the folder `/run/starboard`, readable by any container user. Before,
  only a container running as Starboard's own user could read it, and a running plug-in kept the settings it
  started with. Older plug-ins change over when Starboard starts.
- **Fixed:** a button without an `id` runs. It is known by its place in the list.
- **Fixed:** `health` is asked by Starboard for every plug-in, not only those built into Starboard.
- **Fixed:** `start: when_needed` and `idle_stop_minutes` work, for the first container. Read
  [Resting when idle](plugin-api-reference.md#resting-when-idle).
- **Added:** **Update from an address** on a plug-in's own page, in **Versions**.

## Starboard API, description 1.0.0 again, 12 November 2026

- **Fixed:** the description's `info.version` is 1.0.0 again, the same as `api_version`. It became 1.1.0 by
  mistake on 11 November. A test now keeps them the same.
- **Added:** each route in the description has `x-scope`, the scope a key needs for it (`null` for none).

## Plug-in API 1.4.0, 12 November 2026

- **Added:** settings may be `required`, and a plug-in may set `setup_required`. Until it is set up, it is in the
  `needs-setup` state and cannot be turned on.
- **Added:** `notices`, `p2p` and `adult`, shown with the install warning.
- **Added:** `events`: `item.added`, `download.finished`, `app.down`, `app.up` and `playback.started`, sent as a
  POST to `/events`. Each needs the read permission that covers what it tells.
- **Added:** `jobs`, up to eight, run by Starboard's clock: `daily`, `every_hours` or `at_start`, with
  `time_limit_minutes` and `quiet_hours`. They show in **System**, then **Jobs**.
- **Added:** card `refresh_minutes`, from 1 to 1440.
- **Added:** catalogue versions, each with `starboard_api` and `manifest_sha256`. Starboard offers the newest version
  that fits, and refuses a manifest whose SHA-256 does not match.
- **Added:** **Update to** a newer version and **Roll back** to the one before, and the `not-supported` and
  `failed` states with one button each.
- **Added:** catalogues added from a link, up to 10.

## Plug-in API 1.3.0, 12 November 2026

- **Added:** a `folder` setting is a folder inside the media folders the plug-in mounts (`media:ro` or
  `media/<one folder>`), chosen with Browse. A `folder` setting without such a mount is refused.

## Plug-in API 1.2.0, 12 November 2026

- **Added:** styles may also set card, button, border, tab, header, side menu and chip styles.
- **Changed:** a plug-in may list up to 32 styles, up from 16.

## Plug-in API 1.1.0, 11 November 2026

- **Added:** styles may set more colours (status, side menu, panel, chart and logo), a heading font and weight,
  the focus width, and two more shadows.

## Starboard API, description 1.1.0, 11 November 2026

- **Changed:** the description's `info.version` became 1.1.0, released with plug-in API 1.1. No address or answer
  changed, and `GET /api/v1/` still answers `api_version` 1.0.0.

## Starboard API 1.0.0, 10 November 2026

- **Added:** version 1 of the API, read only, at `/api/v1`: `/`, `/me`, `/openapi.json`, `/apps`, `/apps/{id}`,
  `/status`, `/health`, `/downloads`, `/recent`, `/playing` and `/system`.
- **Added:** keys of its own, `sb_read_...`, made and revoked in **Settings**, **Security** with the password. Each
  is shown once and kept only as SHA-256, with optional scopes and an end date.
- **Security:** keys are read only from the `Authorization: Bearer` header. Wrong keys count towards the sign-in
  lockout for each address, and every key made, revoked or refused is written to the audit log.
- **Added:** problem details for errors, `limit` and `cursor` for lists, and `ETag` and `304`. Also 120 requests a
  minute for each key with `RateLimit` headers, and `X-Request-Id` on every answer.
- **Fixed:** each error's `type` links to its entry in the [list of API errors](../../api/errors.md).

## Plug-in API 1.0.0, 10 November 2026

- **Added:** the manifest, version 1, with its JSON Schema and a check that says what is wrong.
- **Added:** permissions in plain words with their risk, and an API key for each plug-in with exactly the scopes of
  its read permissions.
- **Added:** the Compose file Starboard writes for each plug-in, with defaults the plug-in cannot change. It runs
  read only, with no extra rights, not root, memory and processor limits, its own network and only its own folders.
- **Added:** settings, cards (`stat`, `list` and `status`), actions, `health`, `needs` and styles, and the plug-in
  tester.
- **Added**, 11 November 2026: `custom` settings, a list the plug-in describes and Starboard draws.

## Find out more

- [Plug-in manifest reference](plugin-manifest-reference.md)
- [API reference](api-reference.md)
- [API quickstart](api-quickstart.md)
- [Plug-in API reference](plugin-api-reference.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
