# Security: how Starboard protects you, and how it was tested

Starboard sits on your home network next to apps that hold your media and their keys. We built it to give away as
little as possible and to need as little access as possible. This page says how it does that. It also says what the
security review in November 2026 found and fixed, and which security tests pass today.

To report a problem, see [SECURITY.md](../SECURITY.md). For every other kind of test, see
[Testing and system use](TESTING.md).

Latest results: 9 December 2026 (Starboard 0.43.0). The table at the end has every release.

## How Starboard protects you

**Signing in**
- One password of at least 10 characters, stored only as a PBKDF2-SHA256 hash with 600,000 rounds.
- The first password needs a one-time set-up code that only someone with access to the server can read. It
  stops working once used.
- Five wrong attempts lock an address out for 15 minutes. At most two password checks run at once, so Starboard
  counts guesses sent all together too.
- Sign-in cookies are `HttpOnly` and `SameSite=Strict`, and can be HTTPS-only behind a reverse proxy.
- Changing the password, or **Sign out everywhere**, signs out every other browser.
- A forgotten password is reset only on the server itself (`./reset-password.sh`), which also signs everyone out.
- **Two-step code (TOTP) and single sign-on (OpenID Connect), both off until set up** in Settings, Security, Sign-in methods
  (DASH-512).

  The code is 6 digits, checked in constant time over a 90 second window, and a used code is never accepted
  again. Starboard limits wrong codes to 5 in 15 minutes from one address and 10 from anywhere. A half-finished sign-in
  (the password was right) allows 5 tries, for 5 minutes, from the address that made it. The 8 recovery codes are shown once
  and kept only as PBKDF2 hashes.

  Single sign-on uses the authorisation code flow with PKCE (S256). The state is
  single-use, and a cookie ties it to the browser that started it. Starboard checks the nonce and the ID token's
  issuer, audience, expiry and RS256 signature.

  It checks the signature against the provider's published keys (2048
  bits or more). Standard library code builds the expected padding and compares in constant time. Only the
  one owner's verified email, or a claim the owner chose, gets in.

  Starboard checks the provider's address like any address it calls. It allows no link-local or
  metadata addresses, and it needs https (http only for this computer itself, for testing). It looks the address up
  once and connects to it, with a 15 second limit. It never follows a redirect with the client secret.

  Secrets
  live in the settings file under `auth`, never in a settings backup. Starboard never sends them to the browser and
  never writes them to a log or the audit log. Each change asks for the password again.

  The password works unless you turn it off on
  purpose, which needs single sign-on on and tested. `./reset-sign-in.sh` on the server turns both off.
- Send feedback (Snaglist) sends its reports without cookies, so **Save in Starboard** carries a key instead. Starboard
  gives the key only to a signed-in browser. It works only while that sign-in does and while Send feedback is active,
  and it needs Starboard's own header and `Origin` like every other change. A report is at most 512 KB.

**Requests**
- Every change needs a header only Starboard's own pages send, and a matching `Origin`, so another website
  cannot make your browser change anything.
- Starboard answers only to its own addresses and names, which stops DNS rebinding (another website reaching it
  through its own domain name).
- Requests of the wrong shape, impossible sizes and path tricks get a plain refusal. Slow or idle connections
  close after 30 seconds, and at most 64 requests run at once.

**Your keys**
- API keys stay in `data/config.json`, readable by your user only, and are never sent to the browser.
- A saved key goes only to the server it was saved for. Change an app's address and the key must be typed
  again, and keys are dropped if an app redirects to another server.
- The log removes personal details, such as email addresses and the names you give Starboard, before anything
  is written.

**Pages**
- A strict content security policy on every page: no inline scripts, nothing loaded from other sites except
  cover pictures. The one inline stylesheet allowed is Snaglist's, by its SHA-256 hash, worked out when
  Starboard starts.
- Pages build everything as text, never as HTML, so a name containing code is shown, never run.

**Your computer**
- The container runs as your user, read-only, with every Linux capability dropped and no new privileges.
- It is capped at 512 MB of memory and 200 processes, so a fault cannot take the whole server's.
- Every kind of access is optional and off unless you say yes: Docker, folders, per-app use, disk health,
  Live TV. **Settings, Updates, Update settings** lists each one and how to change it.
- Data files are `0600` and data folders `0700`.
- The set-up helper (`starter.sh`, a user service, 0.16.0) runs as your user, never as root, and cannot use sudo. It
  runs only `./install.sh --start-apps`, and the installer with the set-up's own answers (disk health, the media
  folder, the Live TV folder), each folder checked first. **Make the change now** needs the Starboard password; the
  browser cannot send the server any other command. `./install.sh --no-starter` removes it.
- Pages that open inside Starboard's slide-outs (the upgrade guide and the Still to set up steps) may be framed only
  by Starboard itself (`frame-ancestors 'self'`). Every other page refuses any frame.
- **Home network** can be switched off, so nothing else on the network can connect at all.

### Where secrets are kept and where they go (S-SECRETS, 19 December 2026)

An audit of every secret Starboard holds, and every way out of Starboard: the logs, the problem report, the API, error
answers and the exports.

| Secret | Kept in | Settings backup | Logs, problem report, error answers |
|---|---|---|---|
| Jellyfin, Reelix and other apps' API keys, NZBGet's user and password | `config.json` (`services[].api_key`), readable by Starboard only (0600) | Yes, so a restore works; the backup holds keys and is kept like the settings | Never: each saved key is removed wherever it turns up, even when an app repeats it back |
| Indexer and download app passwords | In the apps themselves; Starboard keeps only the app's key | No | Removed by name (`password=`, `credentials=`) and as a saved key |
| Plug-in secret settings and plug-in keys | `plugins/<id>/settings.json` and `state.json` (0600) | Never: a secret setting is left out | Never |
| VPN keys and passwords | The Install apps files on the server | Never | Never |
| Sign-in password, recovery codes, two-step and single sign-on secrets | `config.json` under `auth`, as hashes where possible | Never | Never |
| Session cookies | Only their SHA-256 hashes, in `sessions.json` | Never | `Cookie` and `Set-Cookie` lines lose their whole value |

What changed with the audit:
- Every line Starboard writes, and the problem report, lose the whole value of a secret header. These are `Cookie`,
  `Set-Cookie`, `Authorization`, `X-Emby-Authorization`, `X-Emby-Token`, `X-MediaBrowser-Token`, `X-Api-Key` and
  `Proxy-Authorization`.
- They also lose a password in an address (`http://user:password@host`), quoted tokens (`Token="..."`), passphrases,
  session ids, credentials and every app key saved in Starboard.
- Error answers from Starboard's own API lose the same secrets. Addresses and names stay in them, because the person
  reading an error is signed in to their own server.

### A known risk: Starboard's user is as strong as root (issue #187, accepted 19 November 2026)

Starboard updates and runs your apps through Docker. The installer therefore gives it Docker's control socket, and
your own account is usually in the `docker` group too. Docker access is the same as full control of the computer.

Anything that runs as Starboard's user, or as your account, could start a container that mounts any disk and erases
it. So a check only on the pool helper (the root helper that erases and adds disks) would not make the server safer.
Anything that could forge a pool request could already do the same another way. To close that gap, we would have to
remove disk erasing from the page.

What Starboard does instead:
- **Protect the user.** Treat Starboard's user, the Docker group and your account as you would root. Never run
  programs you do not trust as them, and keep Starboard's password and API keys private.
- **Never silent.** The helper reports every pool job it finishes, however someone asked for it. Starboard writes
  it to its log (a warning when a disk was erased). It also sends it as the `disk.changed` event, which the Notifications
  plug-in turns into an alert.

  An erase you did not start reaches you at once.
- **The page's own checks stay.** They are your Starboard password and the last 4 characters of the disk's serial
  number for every erase. A plan runs out after 15 minutes, and a second check of the disk's fingerprint comes before
  any change.

### Plug-ins and the Docker host (issues #558, #559, #560 and #570)

Starboard manages Docker for you, and by default it uses host networking. Both are a trade-off for a home server.
The Docker socket is full control of the computer, as the known risk above says. Host networking lets Starboard reach
your apps at `127.0.0.1` and choose who can connect.

What keeps plug-ins on their side of that line:

- **Every plug-in container** runs as a user other than root, with a read-only system. Starboard drops every Linux
  capability, allows no new privileges and caps its processes, memory, processor share and log. The container gets
  only its own data folder, the media folders its permissions name and its own key for Starboard's API. Starboard
  refuses, before install, a manifest that asks for the Docker socket, Starboard's settings or keys, the host's
  network or another container's network.
- **A build from a zip** has no network unless its container says `"build_network": "internet"`. That build runs
  on a network of its own, with no route out and no address on this computer, beside Starboard's checked proxy. The
  proxy allows ports 80 and 443 to public addresses only, never this computer, your home
  network or cloud metadata. Starboard logs each site it let through or turned away.
- **A build may write up to 6 GB.** Starboard checks it every second and stops a build that goes over. It removes
  what a failed, stopped or timed-out build made, and reports a full disk in plain words.

**The least-access profile.** `compose.bridge.yaml` runs Starboard with no Docker socket and its own network instead
of the host's. Nothing in Starboard can then control Docker, so a stolen password cannot take over the computer. You
give up Apps, Updates, plug-ins with a container and finding apps by themselves. Starboard reaches your apps by this
computer's address or `host.docker.internal`, and the published port decides who can connect.

CI starts this profile on every change and checks it has no socket and no host network.

**Tests.** The unit tests in `tests/test_plugin_adversarial.py` hold the hostile manifests, zips and Dockerfiles, and
check every container Starboard writes. The script `tools/plugin-boundary-tests.py` runs the hostile builds and a
plug-in container against real Docker, in a CI job of its own (adversarial). The job's summary lists each
threat, its control and its result, needs no secrets and touches only what it makes.

| Threat | Control | Test |
|---|---|---|
| A build reaches the internet, the home network, the host or Docker | no network by default (#559) | boundary tests |
| An allowed build reaches cloud metadata, the home network or the host | checked proxy, internal network (#559) | boundary tests, proxy unit tests |
| A build fills the disk | 6 GB limit, followed each second (#558) | boundary tests, unit tests |
| A failed or timed-out build leaves layers or containers behind | clean-up after every failure (#558) | boundary tests, unit tests |
| A manifest asks for the socket, the host's folders or network, root or capabilities | manifest checks | adversarial unit tests |
| A zip climbs out of its folder, holds links, or is a zip bomb | zip checks | adversarial unit tests |
| A Dockerfile mounts the host, uses the host network or another builder | Dockerfile checks | adversarial unit tests |
| A running plug-in gains root, capabilities, the socket or Starboard's keys | hardened container defaults (#560) | boundary tests |
| A running plug-in writes to read-only media, or takes all processes or memory | read-only mounts, caps (#560) | boundary tests |

**Known gaps.**
- A build has no process cap of its own: Docker's builder takes none. Its memory, processor share and time limit
  bound it.
- Starboard checks the disk limit every second, so a fast step may write a little past it before Starboard
  stops it. Docker downloads the base images that `FROM` names, and they count only towards the 3 GB image limit.
- A plug-in container on its own network can reach the services this computer offers on its address, as any app
  in a container can. Apps such as Jellystat need some of them. Turn off a plug-in you do not trust.
- With the Docker socket, Starboard itself is as strong as root (issue #187). The least-access profile is the way
  round it, at the cost above.

### A plug-in adding itself to Reelix: the security look (DASH-786, 20 December 2026)

Plug-in API 1.31 lets a plug-in offer to add itself to Reelix. It goes through the same admin gate as Reelix's settings in
Starboard, with these limits:

- Only a plug-in that has the permission `reelix:offer` and that the person turned on. Its install warning names the
  permission, at medium risk. The plug-in cannot start it: the person selects **Review**, then gives Reelix's admin
  password in the slide-out.
- Only download apps and sites to search. Never notifications, where Reelix's Custom Script could run a command, and
  never any other part of Reelix.
- Exactly what the person read: Starboard keeps a SHA-256 fingerprint of the offer it showed. When the person agrees,
  Starboard asks the plug-in again and adds nothing if the two differ. The browser sends only the fingerprint.
- Only the fields Reelix's own form names, each as the kind of value it gives. Starboard never changes one that Reelix
  already has by the same kind and name.
- The password goes in the request body and counts towards Starboard's limit on password attempts. Starboard uses it
  once to sign in, keeps nothing and signs out after the change. The plug-in never gets Reelix's key or password.
- Starboard says a secret in the offer is there, but never shows it or sends it back to the browser. It reads the
  result back from Reelix, which hides secrets itself.

What it cannot stop: a plug-in the person trusts may offer an address that is not its own. Starboard shows the address
in full before it adds anything.

### App operations: the security look (DASH-859, 22 December 2026)

Plug-in API 1.33 lets a plug-in ask Starboard to do named things in an app. Starboard makes the call with the key it
keeps, so the plug-in never holds Jellyfin's or Reelix's key. The tests are in `tests/test_plugin_api_133.py`, and
the adversarial example plug-in `plugins/examples/app-ops-tester` lists each attack in `attacks.json`. The API checks
(`tools/check-api.sh`) run them against a fake Jellyfin that counts every request.

- **Allow-list.** Only operations in Starboard's registry, which a plug-in cannot change: GET and POST, and DELETE
  only for an operation a person reviews. Starboard checks the registry too: no whole-key permission, no `..` or
  query in a path, and every path hole a required typed argument. No kept field may be named like a key, token or
  password, and notifications, users, keys, sign-in and commands are never operations.
- **404 for anything else.** An operation not approved, an unknown one or another app's; a person's key, another
  plug-in's key, a renewed key or a turned-off plug-in. A refused key counts towards the lockout as for any route.
- **Arguments.** Starboard checks each one in full against its kind before any call. It refuses `../`, `%2e%2e`,
  `%2f`, `?`, `#`, CR and LF, Unicode dots, full-width digits, long values, arrays and objects. Extra fields, a body
  over 2 KB and any method but POST fail too, and Starboard builds every path and body itself.
- **The key stays home.** Starboard reads the app's address and key at the call, never follows a redirect, and
  sends the key only to that address. The answer keeps only the listed fields, each of its kind. The masker
  hides private words, and an answer has at most 500 rows and 256 KB.
- **A person reviews risky changes.** `jellyfin.task.run` waits on the plug-in's page (at most 5, for 24 hours).
  The person agrees with Starboard's password, and the page sends back the fingerprint of what it showed. A
  different fingerprint or a changed app address runs nothing, and a request can never run twice.
- **Limits.** Each plug-in has a token bucket for each operation, such as 6 an hour for a full scan. It makes one
  call at a time. Over either, the answer is 429 with `Retry-After`.
- **Records.** One `plugin_app_call` audit line for each call and the last 50 calls in the plug-in's folder, with no
  argument value, plug-in key or app key. The tests read both back to make sure.
- **Moving off whole keys.** A manifest with `starboard_api` from 1.33 cannot ask for `jellyfin:key` or
  `reelix:key`. Older plug-ins keep them until 1.0, labelled **Has the whole key**.
- **Light.** Nothing at rest: Starboard reads the registry on each call and keeps only buckets used in the last
  hour. No thread or timer runs.

### Operations in a plug-in's own app: the security look (DASH-865, 22 December 2026)

Plug-in API 1.34 lets Starboard run named operations in the app an app plug-in installs, such as a Kavita scan.

- **Who may ask.** Only the plug-in whose id the registry names for the app, with `app:own`. Any other plug-in gets 404
  before Starboard reads a key or calls anything.
- **Where the key comes from.** The registry, never the manifest, says where the key is. A key file or database must
  be a plain file inside the plug-in's data folder. A key must look like a key (8 to 200 plain characters).
- **No links.** Starboard checks the real path and opens the file with `O_NOFOLLOW`, so the app cannot point Starboard
  at its own settings through a link. Starboard reads a database from a copy in the plug-in's folder, then removes the
  copy at once.
- **Filled arguments.** An argument of kind `from` comes from one of the same app's list operations. A caller who
  sends it is refused. Values the app gives must match the pattern in full, so a hostile app cannot steer a path.
- **Settings in env.** `{setting:<key>}` is allowed only for choice, number, switch and time settings. Text and
  secrets are refused, so a value cannot carry anything Starboard did not check.
- **Risk.** Maintainerr's collection handling can remove media, so it waits for a person to review it with Starboard's
  password, as `jellyfin.task.run` does. Maintainerr itself has no sign-in, and its own page shows the keys it holds
  to anyone on the home network. That is the app's design; its help says so.
- **Tests.** `tests/test_plugin_api_134.py` covers another plug-in, no key yet, and links to files outside. It also
  covers a key in the write-ahead log, filled arguments and a hostile list value. Last, it checks that an app with no
  sign-in gets no key, the person gate and the manifest.

### A password Starboard keeps for an app: Navidrome (DASH-886, 22 December 2026)

Plug-in API 1.36 lets Starboard keep Navidrome's admin password, because Navidrome has no API key.

- **The gate.** The password is a secret on the plug-in's settings form, so saving it asks for Starboard's password.
  The older settings route refuses it.
- **At rest.** `starboard/sealed.py` encrypts it with AES-GCM. The key is 32 random bytes in `sealed-key`, owner only,
  opened with `O_NOFOLLOW`; a link or a file of the wrong size is refused. The plug-in id and setting key are bound
  in, so a value copied elsewhere does not open. A value that does not open counts as no password.
- **In use.** Opened only for one call. Starboard sends the Subsonic token (MD5 of password and a fresh salt), never
  the password, and never follows a redirect. The user name must be plain, so it cannot add to the address.
- **Risk.** Anyone with Starboard's data folder has the key and the value together, like the other keys
  Starboard keeps; encryption keeps it out of plain view. A full backup carries both, encrypted with the backup's own
  password. The admin can change Navidrome's password at any time.
- **Tests.** `tests/test_plugin_api_136.py`.

### More processor and memory for a plug-in without its own page (DASH-885, 22 December 2026)

Plug-in API 1.35 adds the permission `resources:more`. A plug-in without `network:port` may then ask for the app
ceiling (2048 MB and 4 cores), as an app plug-in may. It adds no reach: no port, no network, no folder.

- **Risk.** Medium: a busy plug-in can slow other apps. The limits are shown before install, with the permission.
  Starboard still sets the memory, processor and process limits in Docker, so the plug-in cannot go past them.
- **Tests.** `tests/test_plugin_api_135.py` checks that the small ceiling holds without the permission, that the app
  ceiling holds with it, and that the schema knows it.

### Plug-in settings forms and tasks with progress: the security look (DASH-858, 21 December 2026)

Plug-in API 1.32 lets a plug-in describe its settings and form pages in the shared settings schema, and report the
progress of a task. Both are input from the plug-in, so Starboard checks all of it. The tests are in
`tests/test_plugin_api_132.py`.

- **No new permission.** A plug-in only describes its own settings, and only a person pressing its own button starts a
  task. The report route answers only the plug-in's own key, and only for a task id Starboard handed that plug-in. Any
  other id gets 404, and a report after the end gets 409.
- **Words, never markup.** Labels, hints and choices are one line with no `<` or `>`, and the page draws them as
  text. In task words, Starboard takes out escape codes, control characters and markup, and masks any key, token or
  address with `masker.py`. It cuts labels, details and log lines to 80, 160 and 300 characters.
- **Help links.** `help` is a topic name or one `https` address on a public site, with no user name, password or
  port. An address at home or a number address is refused.
- **The gate only goes up.** Every secret and address needs Starboard's password, whatever the plug-in says. The gate
  `app-admin` and Starboard-only parts (`levels`, `scope`, `app`, a custom preview) are refused.
- **Secrets stay with Starboard.** A secret is never sent to the browser, only whether one is set. A form's secrets
  are kept in the plug-in's `settings.json` in its 0700 folder, never taken from the plug-in's page and never sent back
  to it.
- **Saved as seen.** Every value goes through `settings_schema.clean`, which refuses unknown keys, wrong types, numbers
  out of range and bad hidden fields with the field's own error. A form's save sends back the SHA-256 fingerprint of the
  schema the person saw: Starboard asks the plug-in again and saves nothing if it changed.
- **Addresses.** They also pass Starboard's address check.
- **Limits.** The manifest check refuses a schema over 200 fields, 20 groups or 64 KB. A `pattern` is up to 120
  characters with no repeat of a repeating group and no back reference, so a match cannot run slowly. Tasks: 2 running
  for each plug-in, 1 report a second (429 with `Retry-After`), 50 steps, 100 log lines a report, the newest 500 kept.
- **Time limits.** Starboard marks a task Stopped when it does not report within its time limit. It keeps a finished
  task 10 minutes, then only its result line.
- **Audit.** One line when a task starts and one when it ends, with the plug-in, the action and the result, never the
  log. Each save on a plug-in's form adds one line with the keys that changed, never the values.
- **Nothing at rest.** Schemas are read for each request. The task store is empty until a task runs, and the page asks
  Starboard every 2 seconds only while the task's slide-out is open.

## The security review, November 2026

We made two passes on Starboard 0.3.4. One was an independent code review by a reviewer who had not seen the other
pass. The other was attacks from outside against a throwaway copy.

We found no critical issues. We found one high,
four medium and several low issues. All are fixed, and each fix has a test so it stays fixed.

| Severity | What was found | How it was fixed |
|---|---|---|
| High | A request with `Content-Length: -1`, sent without signing in, made Starboard read until the connection closed. Its memory grew from 28 MB to 337 MB. | The size must be a whole number of 0 or more; anything else is refused. Memory stays flat. |
| Medium | Password guesses sent all at once got past the 5-attempt limit. Forwarded addresses were believed from anyone when proxy trust was on. | Attempts are counted before the check, and at most 2 checks run at once. Forwarded addresses are believed only from the proxy. |
| Medium | The sign-in page's `next` address could send you to another site after signing in. | Only a page on this dashboard is used. |
| Medium | A stolen session could point an app at another server and press Test, sending the saved key there. | A saved key goes only to the server it was saved for, and never across a redirect. |
| Medium | App updates built a command from container labels, which a malicious image could abuse. | Names are limited to safe characters and quoted, folders are checked, and the helper image is pinned. |
| Low | `/css/../settings.html` showed a page's markup without signing in, to clients that do not tidy `..`. | Any path with a dot segment is refused. |
| Low | Idle or slow connections were held for ever. | They close after 30 seconds, with at most 64 at once. |
| Low | Badly shaped requests ended with an error in the log. | They get a plain refusal. |
| Low | Two uploads, or two runs of the same job, could collide. | Each claims a lock first. |
| Low | No size limits on history files or Live TV downloads. | 80 MB for history, 200 and 600 MB for Live TV, and pictures over 16 megapixels are refused. |
| Low | Live TV channel data could add lines to a playlist. | Channel data is cleaned and only web addresses are used. |
| Low | A folder name with special characters could break the installer's files. | Such names are refused. |
| Low | The disk health job, which runs as root, could be tricked into writing elsewhere. | It writes in a private folder and refuses linked folders. |
| Information | DNS rebinding could reach Starboard's open routes. | Starboard answers only to its own addresses and names. |

**Left as they are, on purpose**
- A settings backup contains your apps' keys, because that is what it is for. Downloading or restoring one asks
  for the password again.
- Once signed in, you can point Starboard at any address on your network. That is what a dashboard does; the
  answers stay on the server.
- The content policy allows `https:` pictures, so search results can show covers.
- The sign-in page shows the dashboard's name and design before you sign in.

## Security tests and results

Each check has an ID, which the test scripts print beside their results. The tests run with every change; their commands are in
[Testing and system use](TESTING.md), and they run before every release.

| ID | What is tested | How | Result |
|---|---|---|---|
| SEC-01 | Every API route refuses without signing in | Unit test; install tests on 5 systems | Pass |
| SEC-02 | A change without Starboard's header, or from another site, is refused | Unit test | Pass |
| SEC-03 | Password guessing, one at a time and 30 at once | Unit tests | Pass |
| SEC-04 | A forwarded address from anyone but the proxy is ignored | Unit test | Pass |
| SEC-05 | After signing in, `next` cannot send you to another site (3 tricks) | Browser journey | Pass |
| SEC-06 | A saved key is not sent to a new server, or across a redirect | Unit tests | Pass |
| SEC-07 | Names, categories, descriptions and notes that look like code are shown as text | Browser journey | Pass |
| SEC-08 | Path tricks such as `/css/../settings.html` | Unit tests | Pass |
| SEC-09 | A negative `Content-Length` is refused | Unit test | Pass. The 30-second time-out is in the code but has no test yet. |
| SEC-10 | A request for another host name (DNS rebinding) | Unit test; install tests on 5 systems | Pass |
| SEC-11 | Cookies are `HttpOnly` and `SameSite=Strict` | Unit test | Pass. HTTPS-only cookies have no test yet. |
| SEC-12 | The content policy is on all 26 pages and blocks nothing | Unit test; browser journey | Pass |
| SEC-13 | A saved key appears in no page or answer | Unit test; browser journey | Pass |
| SEC-14 | `.env` and data files are readable by the owner only | Install tests; unit tests | Pass |
| SEC-15 | Container labels cannot run commands | Unit test | Pass |
| SEC-16 | A history file over 80 MB is refused, before the upload | Unit test | Pass. The Live TV and picture limits have no test yet. |
| SEC-17 | The set-up code is needed, and works only once | Unit test | Pass. Guessing the code has no test yet. |
| SEC-18 | A new password signs out every other browser | Unit test | Pass |
| SEC-19 | Scan with OWASP ZAP, signed out and signed in (active) | `tools/security-scan.sh` | Pass: no failures; the warnings left are explained below |
| SEC-20 | Known issues in the image and its libraries (Trivy) | `tools/security-scan.sh` | Pass: 0 after updating Pillow (see below) |
| SEC-21 | With Docker access off, Starboard cannot reach Docker | Install tests | Pass |
| SEC-22 | With home network off, nothing outside the computer can connect | Install tests on 5 systems | Pass |
| SEC-23 | No personal details in the repository | `tools/check-private.sh` before every commit | Pass |
| SEC-24 | Save in Starboard needs a key from a signed-in session, ends with it, and only while Send feedback is active; the policy lets in only Snaglist's stylesheet | Unit test, browser journey | Pass |

The 5 systems are clean installs of Ubuntu 24.04, Debian 12 and Fedora 42. The other two are 64-bit ARM, one
with 1 GB and one with 512 MB of memory.

## Security scans, 3 November 2026

`tools/security-scan.sh` runs six free scanners, all in Docker from pinned images. ZAP scans a throwaway copy on a
private Docker network with no way out, so it can never reach other apps on the same computer.

| Scanner | What it checks | Found | Now |
|---|---|---|---|
| Trivy | Known problems in the image's system packages and Python libraries; the Dockerfile | Pillow 11.3.0 had 58 known problems (5 critical, 35 high), and pip 6 more. The system packages and the Dockerfile were clean. | 0. Pillow is 13.0.0, pip is removed from the image, and Pillow may open only the picture formats logos use. |
| OWASP ZAP | The running dashboard, signed out (baseline) and signed in (active attacks on every page and API it finds) | No failures. The sign-in form could put the password in the address if Enter was pressed before the page script loaded. Two cross-origin headers were missing. Routes starting `/api/containers` answered any longer address too. | Fixed, each with a test. The warnings left are explained below. |
| Gitleaks | Keys and passwords anywhere in the git history | One: a made-up key in the test that checks the log hides keys | Nothing real. The made-up key is listed in `.gitleaksignore`. |
| Bandit | Risky patterns in the Python code | 21 places that open web addresses or listen on the network. One was real: a Live TV stream check followed `file:` links written inside a playlist from the internet. | Fixed, with a test. The other 20 were checked by hand and each is marked with its reason. |
| ShellCheck | Mistakes in the shell scripts | 3 small warnings in test tools; the installer, updater and reset script were clean | Fixed |
| Hadolint | The Dockerfile | It suggests pinning the exact `tzdata` version | Left on purpose: Alpine removes old versions, so a pin breaks builds. Trivy covers the risk. |

**ZAP warnings left, on purpose**
- **No anti-CSRF tokens:** every change needs Starboard's own header and a matching `Origin` (SEC-02), which does the
  same job. The forms ZAP flags are the Display panel's, which send nothing to the server.
- **Wildcard in the content policy:** `img-src https:`, so search results can show covers.
- **No Cross-Origin-Embedder-Policy:** it would block those cover pictures too.
- **Information only:** comments containing the word "from", times in API answers, answers that are not cached on
  purpose, and display settings kept in the browser.
- **A private address, signed in only:** `/api/network` lists the addresses you can open Starboard from, so it
  includes the server's home network address. The signed-out scan finds none.
- **Two false alarms, checked on 7 November 2026 and left out for those addresses only:**
  - "SQL injection" on `/api/history?hours=`. Starboard only looks `hours` up in a fixed list (1, 6 or 24) and has
    no SQL database. The answers differed because the history grew between ZAP's two requests.
  - "Path traversal" on `/api/config/general`. The server name is free text that Starboard saves and shows back. It
    never uses it as a path.

## Security scans, 4 November 2026 (0.7.6)

The same six scanners. Trivy, Gitleaks, Bandit, ShellCheck, Hadolint and ZAP signed out found nothing new (ZAP
signed out: 58 passed). ZAP's active scan signed in passed 110 checks and raised two warnings across two runs, both
false alarms:

- **SQL injection (first run only):** Starboard has no database; its settings are a JSON file. The check compares
  answers to changed values, and the new server name, which refuses more than 10 characters, answers long and short
  values differently. It did not come back in the second run.
- **Path traversal on `server_name` (`PUT /api/config/general`, test value "general"):** the server name is only
  stored, sent to signed-in pages and shown as text. Nothing reads a file with it. The check is not turned off for the
  whole app, because it could find a real problem elsewhere.

`SCAN_REPORTS=folder tools/security-scan.sh --full` now keeps ZAP's reports, with each warning's address.

The full scan needs no tuning since DASH-543. It sets three things:

- ZAP gets 8 GB (`ZAP_MEMORY`). On a 16 GB server that is about half, inside the heavy-job limit of about two thirds.
- A Java option leaves `URLDecoder.decode` to the interpreter (`ZAP_JVM_EXTRA`). This works around the fault in ZAP's
  own Java that stopped the 0.28.0 run.
- A time limit of 150 minutes (`ZAP_TIME_LIMIT`). After that, the scan fails with "did not finish in time".

`tools/security-scan.sh --full --dry-run` prints the settings without starting anything.

## Security review of the set-up wizards, 5 November 2026 (0.9.0)

Two independent reviews read every set-up path. These were the Run first script, `install.sh`, the terminal set-up,
the browser set-up guide, Install apps and the routes they use. We checked each finding again in the code before we
fixed it, and each fix has a test where code can test it:

- **What the set-up hands to the installer (medium):** `data/setup-host.json` is in the data folder, which the
  container can write to. The Run first script now passes on only `--disk Media=`, `--livetv-folder` and
  `--disk-health`. It checks each folder again by the same rule as the server, and reads from a regular file only.
- **The set-up code (medium to low):** a link planted at `data/setup-token` could have sent a host file, such as an
  SSH key, to the container. The terminal set-up, `install.sh` and the Run first script now read the code only from a regular file. They never
  read it through a link, and read it only as code characters.
- **Files the scripts write (low):** the scripts write the hand-over to a new file and move it into place. Docker's
  installer and the logs use private temporary files instead of fixed names in `/tmp`.
- **Host names (low):** any name starting with the machine's name was allowed, which let DNS rebinding reach a native
  install. Now only the machine's name, alone or with a home-network ending.
- **Folders (low):** the installer's folder options must match whole and are never `/`, a system folder or a top
  folder. Install apps also refuses `/var/spool` and top folders.
- **Disk health (low, possible):** the root job's report folder now belongs to root, and `chown -h` never follows a
  link.
- **The first password (low):** checked and saved under one lock.

The scans then found nothing new. Trivy, Gitleaks, ShellCheck and Hadolint passed; Bandit flagged the refused-folder
lists (they name `/tmp` to refuse it), now marked. ZAP signed out passed 58 checks; ZAP signed in passed 109 with two
false alarms:

- **SQL injection on `/api/logs?level=`:** Starboard picks the level from a fixed list (all, problems, detail).
  Anything else counts as all, so a changed value gives the same answer. There is no database.
- **Path traversal on `server_name`:** as for 0.7.6 and 0.7.7, the name is never used as a path.

The full report, with the Reelix wizard's review, is kept with the project's notes.

## Security scans, 5 November 2026 (0.8.0)

Trivy, ShellCheck and Hadolint found nothing. ZAP signed out passed 58 checks with no warnings. Three findings, none
of them a weakness:

- **Gitleaks, a "generic API key" in `tests/test_terminal_setup.py`:** a made-up token in the test that checks a
  feedback report never holds what was typed. Added to `.gitleaksignore` with a note; Gitleaks then found nothing.
- **Bandit, B310 on the download of an app's changelog (`starboard/changes.py`):** the address only ever comes from
  Starboard's fixed table of `https://` addresses. Now also checked to start with `https://` before it is opened;
  Bandit then found nothing.
- **ZAP signed in, SQL injection on `site_name` (`PUT /api/config/general`):** a false alarm. Starboard has no
  database; its settings are a JSON file, and the answer repeats the name it was sent, so changed values give
  changed answers. ZAP passed the other 110 checks.

## Security scans, 4 November 2026 (0.7.7)

Trivy, Gitleaks, Bandit, ShellCheck and Hadolint found nothing. ZAP signed out found one new warning.

Python's own
error answer (501, for a request method Starboard does not handle) had no content policy or other security headers.
Fixed: those answers now carry the same headers, with a test; ZAP signed out then passed 58 checks with no warnings.
ZAP's active scan signed in passed 109 checks, with two warnings, both false alarms:

- **SQL injection on `/api/history?hours=3-2`:** `hours` is picked from a fixed list (1, 6 or 24), and anything else
  counts as 1. "3-2" happens to equal 1, so the answer matched; nothing is worked out, and there is no database.
- **Path traversal on `server_name`:** as for 0.7.6, the name is never used as a path.

## CodeQL on GitHub, 3 November 2026

GitHub's code scanning (CodeQL) checks the Python, JavaScript and workflow files on every push. Its first scan
raised 19 alerts:

| Alerts | What CodeQL saw | What it was |
|---|---|---|
| 1 | A slow pattern match on a saved copy's name | Real. A long name full of hyphens made the check slow. Fixed: the name is length-checked and the pattern can match only one way |
| 2 | A line break in a header value | Real, though no value could carry one today. Fixed: a header value with a line break is never sent |
| 1 | An old TLS version allowed | Real in principle. Fixed: certificate checks require TLS 1.2 or newer |
| 13 | A file name from a request used in a path | Not real: each name is checked first, by a strict pattern with no `/`, or against the list of files that exist |
| 1 | Server-side request forgery in the app check | By design: signed-in people point Starboard at their own apps, at `http://` or `https://` addresses only (see "Left as they are, on purpose") |
| 1 | A password stored in clear text | Not Starboard: the screenshot tool's made-up password for its example server |

Each fix has a test. On GitHub, the 15 alerts that need no change are dismissed with these reasons; the 4 fixed
alerts close when CodeQL scans the fix.

## Security checks for each release

Every release runs the checks below before it is tagged, and adds a row here. A release's notes list its security
fixes under Security.

| Release | Unit and API tests | Browser journeys | Security scans | CodeQL | Install tests | Notes |
|---|---|---|---|---|---|---|
| 0.7.4 (3 November 2026) | 117 passed | 19 passed | Trivy 0, ZAP no failures, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0 | First run after release: 19 alerts; 4 fixed for the next release (3 problems), 15 explained and dismissed | Ubuntu, Debian, Fedora, 64-bit ARM: 17 of 17 each | Pillow 13.0.0; see the Security section of the 0.7.4 notes |
| 0.7.5 (3 November 2026) | 123 passed | 29 passed | Trivy 0, ZAP no failures signed out (58 passed) and signed in (111 passed), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0 | 0 open: the 15 explained alerts stay dismissed; the new Snaglist file raised none | Ubuntu 24.04 and 64-bit ARM: 17 of 17 each | Docker Bench's finding fixed (memory and process limits); the 3 CodeQL problems fixed; Send feedback's key and stylesheet hash tested (SEC-24) |
| 0.7.6 (4 November 2026) | 125 passed | 29 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP no failures signed out (58 passed) and signed in (110 passed; 2 warnings, both false alarms, explained above) | 0 open | Not needed: the installer, update.sh and the image did not change | The new menu and server name; help check 71 articles, 0 problems |
| 0.7.7 (4 November 2026) | 135 passed | 29 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 1 warning fixed then 58 passed, signed in 109 passed with 2 false alarms (explained above) | 0 open | Ubuntu 24.04 and 64-bit ARM: 17 of 17 each | Keep-alive, long-lived caching, streamed Live TV guides, bytecode built into the image |
| 0.8.0 (5 November 2026) | 206 passed | 36 passed | Trivy 0, Gitleaks 0 (1 made-up test token ignored), Bandit 0 (1 fixed), ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 110 passed with 1 false alarm (explained above) | 0 open | Ubuntu 24.04 and 64-bit ARM: 17 of 17 each | Terminal set-up, drive pools and the pool helper, feedback with a QR code; help check 81 articles, 0 problems |
| 0.9.0 (5 November 2026) | 218 passed | 36 passed | Trivy 0, Gitleaks 0, Bandit 0 (refused-folder lists marked), ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 109 passed with 2 false alarms (explained above) | 0 open | Ubuntu 24.04 and 64-bit ARM: 17 of 17 each; the Run first script on bare Debian 12, Ubuntu 24.04 and Fedora 42: 12 of 12 each | Security review of every set-up wizard, its findings fixed; the Run first script; one order for both set-ups; help check 83 articles, 0 problems |
| 0.9.1 (5 November 2026) | 218 passed | 36 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed (the active scan signed in not repeated: only update.sh and the help changed) | 0 open | Ubuntu 24.04: 17 of 17, including ./update.sh --check | update.sh lists the changes without a broken pipe; help on capital letters and a 404 |
| 0.9.2 (5 November 2026) | 219 passed | 36 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, no warnings | 0 open | Ubuntu 24.04 and 64-bit ARM: 17 of 17 each; the Run first script on bare Ubuntu 24.04: 12 of 12 | Releases and Restore pages, Sign out on Settings pages, Help per page; help check 83 articles, 0 problems |
| 0.10.0 (7 November 2026) | 247 passed | 36 passed | Trivy 0, Gitleaks 0 (one made-up test key added to the ignore list), Bandit 0, ShellCheck 0 after one fix (install.sh called echo before defining it), Hadolint 0, ZAP signed out 58 passed, no warnings | 0 open | Fresh installs on Debian 13, Ubuntu 26.04, Linux Mint 22.3 and the emulated Raspberry Pi OS, terminal and browser routes (os-tests findings 1 to 22); Reelix set-up against the real Reelix Lite 0.8.6 image | Reelix route, Which Reelix and Settings, Reelix; a test move of a real stack into Reelix; help check 89 articles, 0 problems |
| 0.11.0 (8 November 2026) | 343 passed | not run (released without them, at the owner's request) | Not run for this release | 0 open | The terminal rules check on fresh Ubuntu 26.04 machines: 80x24, 80x30, 140x60, resize and browser cases passed; Debian 13 started, stopped early | Terminal frame, error numbers, help slide-outs and radio; help check 99 articles, 0 problems |
| 0.12.0 (8 November 2026) | 372 passed | 36 passed (one phone-width fault from 0.11.0 fixed) | Trivy 0 after one fix (zlib CVE-2026-4738, medium, in the base image), Gitleaks 0, Bandit 0, Hadolint 0, ZAP signed out 58 passed, no warnings; ShellCheck 12 warnings (11 unused variables, 1 SC2155) in install.sh and run-first.sh, from 0.11.0, not changed in this release | 1 open from 0.11.0 (a slow regular expression in tests/test_wizard_rules.py, py/redos), fixed in this release | Not rerun: the installer and update.sh did not change; the image change (zlib) was built and started (healthz 200). Takeover and roll back rehearsal, 98 of 98; a real server's apps moved into a test Reelix | Take over the apps you already run, move them into Reelix, roll back; help check 100 articles, 0 problems |
| 0.12.1 (8 November 2026) | 375 passed | 36 passed | Not rerun: a small change (Reelix's token read from its log, and a button); Bandit-style risks reviewed by hand: one Docker log read of two named containers, nothing new reachable | 0 open | Not needed: the installer, update.sh and the image did not change | Reelix's set-up after a start from the browser, Finish setting up Reelix; help check 100 articles, 0 problems |
| 0.12.2 (8 November 2026) | 378 passed | 36 passed | Not rerun: a small change (qBittorrent's user name read from its settings file, messages placed under each step) | 0 open | Not needed: the installer, update.sh and the image did not change | qBittorrent's user name; messages under each step; help check 100 articles, 0 problems |
| 0.13.0 (9 November 2026) | 467 passed (2 skipped) | 67 passed | Trivy 0, Gitleaks 0 (1 made-up test token ignored), Bandit 0, Hadolint 0, ShellCheck: the 11 known unused variables in install.sh (DASH-153), ZAP signed out 58 passed | 0 open | The terminal set-up ran on test machines (Debian, Ubuntu, Mint, Fedora) on night/terminal-fixes before the merge; no new run (owner: no more test machine runs unless asked) | Merges night/terminal-fixes, night/reelix-steps and night/library-search. |
| 0.13.1 (9 November 2026) | 483 passed (3 skipped) | 67 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0 (now following the shared terminal frame), Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: no test machines unless the owner asks; the installer's change (look again for apps restarting) is small | Help and README pictures paused by the owner until the backlog is done. |
| 0.13.2 (9 November 2026) | 486 passed (3 skipped) | 67 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not needed: the installer, update.sh and the image did not change | Footer from the design system; the maker mark is a fixed string set with innerHTML, never data. |
| 0.14.0 (10 November 2026) | 600 passed (3 skipped), API contract tests included | 66 passed | Trivy 0, Gitleaks 0 (two made-up test tokens listed in .gitleaksignore), Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: the owner asked for no test machines; the installer and image changed (graphics chip, add-on apps) and were covered by unit tests | New API keys, plug-in hardening, settings by risk, outside address checks and Sign out everywhere with the password; see the release's Security list. |
| 0.14.1 (10 November 2026) | 600 passed (3 skipped), API contract tests included | 66 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: the owner asked for no test machines; the installer and image did not change | The upgrade guide may be framed by Starboard's own pages only (frame-ancestors 'self' and X-Frame-Options SAMEORIGIN on that one page); every other page still refuses frames. |
| 0.15.0 (10 November 2026) | 611 passed (3 skipped), API contract tests included | 66 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: the owner asked for no test machines; Run first's change tested with a stand-in updater; the Live TV plug-in ran in a throwaway locked-down container | Built-in plug-ins may run Starboard's own image and, for Live TV only, its Live TV folder; anything else is refused. Jellyfin's key reaches the plug-in as an owner-only file. |
| 0.15.1 (10 November 2026) | 613 passed (3 skipped), API contract tests included | 66 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: the owner asked for no test machines; the Live TV folder and Jellyfin checks were read from the owner's server, read only | Jellyfin's key is sent in the Authorization header as current Jellyfin expects. |
| 0.15.2 (10 November 2026) | 622 passed (3 skipped), API contract tests included | 66 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: the owner asked for no test machines; found by checking 0.15.1 on the owner's server | Plug-in data folders are made by Starboard's helper, owned by the plug-in's user with mode 700. Send feedback is on by default; it sends nothing until the person reviews a report and chooses where it goes. |
| 0.16.5 (11 November 2026) | see the checks for this release | | | 0 open | Not run: the book import against a real Reelix (tested with stand-ins and read-only on the server) | Styles CSS is written by Starboard from checked values only; textures are CSS or an inline SVG, nothing downloaded. |
| 0.16.4 (10 November 2026) | see the checks for this release | | | 0 open | Not run: Live TV guides and radio search, tested with stand-ins | No new permissions; Live TV changes Jellyfin's guide settings only for its own guides. |
| 0.16.3 (10 November 2026) | see the checks for this release | | | 0 open | Not run: the radio import, tested with stand-ins | Connecting the radio library needs the Reelix password; bringing shows in uses the manager key. |
| 0.16.2 (10 November 2026) | 671 passed (3 skipped), API contract tests included; the same as uid 1001 | 72 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: library pages and the poster cache only | Unchanged. |
| 0.16.1 (10 November 2026) | 669 passed (3 skipped), API contract tests included; the same as uid 1001 | 72 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: a memory fix and the update's helper step, tested with stand-ins | Unchanged. |
| 0.16.0 (10 November 2026) | 665 passed (3 skipped), API contract tests included; the same as uid 1001, as GitHub runs them | 72 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Run four times on fresh Linux Mint VMs, from a bare system with no Docker to the end of the browser set-up; eight faults found and fixed (see docs/TESTING.md) | The set-up helper runs as the user and cannot use sudo; Make the change now needs the password; only set-up pages may be framed, by Starboard itself. |
| 0.17.0 (14 November 2026) | 1,195 passed (3 skipped), API contract tests and plug-in smoke test included; the same as uid 1001, as GitHub runs them | 298 passed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0 (1 high fixed: rclone's config kept 0600), ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 112 passed with no warnings | 0 open (code scanning #53 fixed; 16 false alarms dismissed with reasons) | Not run: no virtual machine tests until the owner asks; update.sh's backup fix has unit tests | Accessibility: axe 0 on 99 pages and reading order 0 after re-checking two pages on their own (a 4-pixel reflow on System, Backup and one Tab step on Library, Films, both timing effects seen on 13 November). The scanner now caps ZAP at 6 GB with a 2 GB heap and one browser: an uncapped scan beside other work ran the server out of memory on 14 November. |
| 0.18.0 (15 November 2026) | 1,275 passed, API contract tests, update smoke test and plug-in smoke test included (check-api) | 356 passed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 111 passed with no warnings (3 explained rules ignored as before) | 0 open: CodeQL raised 2 on the release code (#64 the logo address, #65 the built-in logo path), both reviewed as false alarms and dismissed with reasons | Not run: no virtual machine tests until the owner asks; update.sh's hand-over to the new version's update.sh has unit tests | Accessibility: axe on 101 pages with one known 320 pixel timing finding on System, Backup that passed on its own, reading order 0, keyboard tasks 90 passed, the new layout check 1,536 states with 0 findings, contrast 0 failures; help check 144 articles, strict help build. Updates need the password or the updates scope; plug-in logos are cleaned; jellyfin:metadata only when approved. ZAP ran alone under the shared lock, capped at 6 GB, about 2 hours 20 minutes. GitHub's Checks for the tag failed in the update smoke test only: without the plug-ins repository its made-up plug-in lacked homepage and support_url; fixed on main in 0b5b5e6, where Checks pass. |
| 0.19.0 (15 November 2026) | 1,441 passed (3 skipped); the same as uid 1001, as GitHub runs them; API contract tests (29), plug-in tests (183), update smoke test and every example plug-in, with the starboard-plugins smoke test updating each plug-in from its published version and rolling it back (check-api) | 440 passed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, Hadolint 0, ShellCheck 1 warning in the end-to-end test's wait loop (fixed, then 0), ZAP signed out 58 passed, signed in 112 passed with no warnings | 2 open after the tag: #66 and #67 py/path-injection in plugin_zip.py (the upload token must match ^[0-9a-f]{32}$ before it becomes a path inside Starboard's own uploads folder), reviewed as false alarms, waiting for the owner to dismiss | Not run: no virtual machine tests until the owner asks; the end-to-end update test (tools/update_e2e.sh, in a sealed Docker) updated v0.18.0 to this build and back, Update now's helper, an app and Reelix Lite from lite-0.8.7-trex.1 to lite-0.8.7-trex.2, all passed | Accessibility: axe on 103 pages 0 findings, reading order 0, keyboard tasks 107 passed, layout 1,536 states 0 findings; help check 371 articles. After the tag: the API contract tests and every example plug-in passed against v0.19.0 (DASH-281), and all 28 manifests in the live catalogue pass 0.19.0's checks. Found and fixed before the tag: an app update whose new version kept restarting could be judged running and kept (now it must stay running 15 seconds). Plug-ins built from a zip are checked and built with limits; library:holding only when approved; qBittorrent without a VPN checked on port 8080 (page and sign-in; a remapped port is refused by its host check). ZAP ran alone under the shared lock, capped at 6 GB, about 1 hour 40 minutes. |
| 0.19.1 (16 November 2026) | 1,446 passed (3 skipped); the same as another user, 1,446 passed (13 skipped); API contract tests, plug-in tests, update smoke test and every example plug-in (check-api) | 440 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out passed | 0 open (CodeQL, checked after the tag) | Not run: no virtual machine tests until the owner asks; the end-to-end update test (tools/update_e2e.sh) passed: v0.18.0 to this build and back, Update now's helper, an app and Reelix Lite | Accessibility: axe on 103 pages, 0 findings after the heading fix, reading order 0, keyboard tasks 107 passed, layout 1,536 states 0 findings. Found and fixed before the tag: the page's updater (BusyBox tar) made no backup, so going back after a failed update had nothing to restore; every update now checks that its backup reads back whole. After the tag: a 7 pixel sideways scroll at 320 pixels on Backup and restore (a long folder path in a heading), now repeatable on its own; fixed in the design system (headings wrap a word too long for the line) and on main, in the next release. GitHub's Image and Checks runs for the tag passed. |
| 0.20.0 (17 November 2026) | 1,570 passed (3 skipped); the same as another user, 1,570 passed (13 skipped); API contract tests, plug-in tests, update smoke test and every example plug-in with SMOKE=required (check-api) | 494 passed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed with no warnings | 6 open, each reviewed as a false alarm for the owner to dismiss: #73 (a short hash of the session in the log, not a password), #69 to #72 (Bring in media's name patterns, measured under 1 ms at 2,000 characters and capped at 512), #68 (a screenshot tool) | Not run: no virtual machine tests until the owner asks; the end-to-end update test passed: v0.18.0 to this build and back, Update now's helper, Install all updates with three apps (one updated, one went back by itself, one held back), an app and Reelix Lite | Accessibility: axe on 104 pages 0 findings, reading order 0, keyboard tasks 142 passed, layout 1,536 states 0 findings. Found and fixed before the tag: Escape inside a framed slide-out page did nothing; a click in a Still to set up step's page lost focus; Settings, Radio could stop before its script loaded; Bring in media's phone row was shown in a different order from the reading order; a night-time run let automatic updates change the example server. GitHub's Image and Checks runs for the tag passed. |
| 0.20.1 (17 November 2026) | 1,573 passed (3 skipped); the same as another user, 1,573 passed (13 skipped); API contract tests, plug-in tests, update smoke test and every example plug-in with SMOKE=required, against the plug-ins published with the Jellyfin 12 key fix (check-api) | 494 passed | Trivy 0 (image and configuration), Gitleaks 0 over all 702 commits, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed with no warnings | 6 open, the same as 0.20.0, each reviewed as a false alarm for the owner to dismiss (#68 to #73) | Not run: no virtual machine tests until the owner asks; the end-to-end update test passed, with an app and Reelix Lite going back by themselves | Accessibility: axe on 104 pages, 0 findings. Found and fixed before the tag: Gitleaks read no commits when the scan ran from a git worktree (since 10 November) and passed; it now mounts git's shared folder, and the 7 items it then found are made-up keys in tests and a placeholder in the help (.gitleaksignore). Trivy flagged the new checks image running as root; it now runs as user 10001. |
| 0.20.2 (17 November 2026) | 1,577 passed (3 skipped); the same as another user, 1,577 passed (14 skipped); API contract tests, plug-in tests, update smoke test and every example plug-in with SMOKE=required (check-api) | Not run: no page changed | Trivy 0 (image and configuration), Gitleaks 0 over all 703 commits, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed with no warnings | 6 open, the same as 0.20.1 (#68 to #73) | Not run: no virtual machine tests until the owner asks; the end-to-end update test passed. The fix itself: in the page helper's own image (BusyBox tar), with its log renamed inside data as fast as it goes, the 0.20.0 backup failed 9 times in 30 and the fixed one made 10 of 10 (tests/test_update_backup.py, RaceWithThePageHelperTest) |
| 0.21.0 (17 November 2026) | 1,606 passed (3 skipped); the same as another user, 1,606 passed (14 skipped); API contract tests, plug-in tests, update smoke test and every example plug-in with SMOKE=required, against the plug-ins published today (check-api) | 508 passed | Trivy 0 (image and configuration), Gitleaks 0 over all 695 commits, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed with no warnings | 0 open | Not run: no virtual machine tests until the owner asks; the end-to-end update test passed | Accessibility: axe on 104 pages 0 findings, reading order 0, keyboard tasks 150 passed, layout 1,536 states 0 findings. Found and fixed before the tag: ZAP could not start because old test runs had used up Docker's network address ranges; 11 unused test networks were removed and the scan passed. |
| 0.22.0 (19 November 2026) | 1,632 passed (3 skipped); the same as another user, 1,632 passed (14 skipped); API contract tests, plug-in tests and the update smoke test passed (check-api); every example plug-in passed except Direct play, which rightly kept its 10% free-space margin on this test computer, whose system disk is 91% full (DASH-483, a test set-up fault) | 543 passed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed with no warnings | 0 open | Not run: no virtual machine tests until the owner asks; the end-to-end update test passed, Reelix going back by itself included | Found and fixed before the tag: two journey checks still expected the palettes from before Mica (now Blue and six more accents), and Bandit read the address 0.0.0.0 in the Play code's list of local names as a binding (marked, nothing binds). The first update of the owner's server stopped safely at the settings backup on a removed plug-in's data in holding (DASH-484): the backup now leaves out whatever only a plug-in can read, wherever it is; unit tests (1,635), ShellCheck and the end-to-end update test passed again after the fix. Screenshots and help pictures not retaken: pictures wait until the backlog is done. |
| 0.23.0 (19 November 2026) | 1,714 passed (4 skipped); the same as another user, 1,714 passed (14 skipped); API contract tests, plug-in tests, the update smoke test and every example plug-in passed (check-api, against the published plug-ins, Direct play included) | 554 passed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed with no warnings | 0 open (Live TV alert 75 dismissed as a false positive with the reason) | Not run: no virtual machine tests until the owner asks; the end-to-end update test passed | New in it: the calendar address (read-only, hashed, constant-time, rate limited, refused by every other route), MCP (off by default, read-only keys, audited), the plug-in API socket (only /api/v1, only the plug-in's own key), and #187 accepted as a known risk with an alert. Screenshots and help pictures not retaken: pictures wait until the backlog is done. |
| 0.24.0 (19 November 2026) | 1,718 passed (4 skipped); the same as another user, 1,718 passed (14 skipped); API contract tests, plug-in tests, the update smoke test and every example plug-in passed (check-api, against the published plug-ins with Create your own TV channel 0.2.0) | 554 passed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out with no warnings | 0 open | Not run: no virtual machine tests until the owner asks; the end-to-end update test passed | New in it: plug-in pages that save in place, the file picker, and Copy issues reading Reelix again. Screenshots and help pictures not retaken: pictures wait until the backlog is done. |
| 0.25.0 (20 November 2026) | 1,779 run (4 skipped): all pass as another user in a fresh copy (tools/test-as-another-user.sh, as GitHub runs them); on this computer 6 bring-in copy tests fail the same way on main (local file system), API contract tests, update smoke test and plug-in smoke test included (check-api passed) | 572 passed | Trivy 0 (image, run with its database in memory, and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 111 passed with no warnings (3 explained rules ignored as before) | 0 open: CodeQL raised 1 on a pull request (DOM text reinterpreted as HTML in the design system's new secret field), fixed before release by escaping in the library, with the pagination noun and link and the error summary links | Not run: no virtual machine tests until the owner asks; the end-to-end update test (tools/update_e2e.sh) passed: 0.24.0 updated to this build, to a broken version that went back by itself, and from the page's helper | Help check 0 problems, privacy check 0, screenshots retaken (175) and checked. The scan's Trivy check now keeps its database in memory (it cannot open on a FUSE pool). |
| 0.26.0 (21 November 2026) | 1,779 run (4 skipped): all pass as another user in a fresh copy (tools/test-as-another-user.sh, 14 skipped); on this computer 2 failed that are not about this release: the design system copy check, as this computer's design system checkout was 2 commits behind GitHub (it passes against GitHub's main), and the cloud sign-in log test, which missed one step while the computer was busy and passed 3 times alone; the bring-in copy tests passed. API contract tests, plug-in tests and the update smoke test passed (check-api); the example plug-ins smoke test passed from a clean copy of starboard-plugins' main (two earlier runs beside the security scan each had one plug-in helper that could not take its port or answer, a different one each time) | 572 passed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 111 passed with no warnings (3 explained rules ignored as before) | 0 open | Not run: no virtual machine tests until the owner asks; the end-to-end update test (tools/update_e2e.sh) passed from 0.25.0 to this build, to a broken version that went back by itself, and from the page's helper | Help check 0 problems, privacy check 0, screenshots retaken (41) with the download queue's help pictures (7) and checked. Also in it: four GitHub Actions version updates (#230 to #233). |
| 0.27.0 (22 November 2026) | 1,845 run (3 skipped): all pass on this computer on a rerun, and as another user in a fresh copy (tools/test-as-another-user.sh, 24 skipped); the first run had 1 failure under load that did not repeat (not identified, as the full log was not kept). API contract tests (214), plug-in tests (32) and the update smoke test passed (check-api); the example plug-ins smoke test passed from a clean copy of starboard-plugins' main on a third run (the first run, beside the security scan, had the vpn-check helper not answering, and the second had line-speed's 1.0.0 not start, a different helper each time and the line-speed one already noted on main) | 596 passed (a first run had 1 timing miss in the cloud sign-in check, CLD-13, which passed on the rerun) | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 112 passed with no warnings (explained rules ignored as before) | 3 open, all explained: py/path-injection in starboard/posters.py (alerts 77 to 79, raised 22 November 2026 on the fallback posters change): the file name is made from the app's stored id, a fixed list of picture kinds and a number of at most 10 digits, never from the request, so no one can reach another path | Not run: no virtual machine tests until the owner asks; the end-to-end update test (tools/update_e2e.sh) passed from 0.26.0 to this build, to a broken version that went back by itself, and from the page's helper | Help check 0 problems, privacy check 0, screenshots retaken (39 changed, each looked at: the version, the Discord footer link and the new release notes, with example data only). |
| 0.29.0 (23 November 2026) | 1,967 run (3 skipped). On the first full run 16 tests failed (12 errors, 4 failures: test_release_checkout, test_update_handover, test_bring_in, test_full_backup_restore, test_storage and test_cloud_connect.SignInLog) because we pointed the temporary folder at the pool, a FUSE disk that cannot hard-link or clone as those tests need; the same 6 test files (110 tests) passed on the rerun in the normal temporary folder, with the known flaky cloud sign-in log test passing too. As another user in a fresh copy (tools/test-as-another-user.sh): 1,967 run, all pass (24 skipped). API contract tests (219), plug-in tests (32), the update smoke test and the example plug-ins smoke test all passed (check-api, first run). | 633 passed, 0 failed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 111 passed with no warnings (explained rules ignored as before). ZAP's active scan ran with ZAP_MEMORY=8g and the JVM option excluding URLDecoder.decode that the 0.28.0 run needed (DASH-543: tools/security-scan.sh does not set them yet) and passed on the first try, but took about 2 hours in all (12:57 to 15:00), not the 65 minutes of 0.28.0's last try | 4 open, not fixed by this release: py/path-injection in starboard/posters.py (alerts 77 to 79; task DASH-531 is still open) and py/full-ssrf in starboard/oidc.py (alert 82; task DASH-542 is still open). The reasons are as given for 0.28.0: the poster file name is made from the app's stored id, a fixed list of picture kinds and a number, never from the request, and the single sign-on address is the provider the owner types in, must be https (loopback excepted), is refused if link-local or a metadata address, and is looked up once and connected to with an overall deadline. They are not fixed or dismissed here | The end-to-end update test (tools/update_e2e.sh, FROM=v0.28.0) passed (34 checks passed, 0 failed), to a broken version that went back by itself, and from the page's helper. No virtual machine tests, as the owner has not asked for them | Help check 0 problems (407 articles), privacy check 0. Screenshots retaken: 39 changed, mostly the version in the footer and the time of the last check. The example server is a Reelix Lite install, which now starts with the shadows removed, so the first retake lost the shadows the README pictures show; the example server now keeps the shadows (Remove drop shadows off) unless EXAMPLE_SHADOWS_OFF=1, and the pictures were retaken with them (the Films wall, the series page, Search and the Display panel with the new switch off were looked at, with example data only). This release adds about 630 bytes of CSS once compressed for the cover shading; the scroll measure (236 frames over 17 ms with shadows against 180 without, 200 covers, a software-rendered browser) cannot see real graphics cost. |
| 0.31.0 (25 November 2026) | 2,046 run (3 skipped) on this computer, all pass on the first run; as another user in a fresh copy (tools/test-as-another-user.sh): 2,046 run, all pass (24 skipped). API contract tests (226), plug-in tests and the update smoke test passed, and the example plug-ins smoke test passed against the published plug-ins (check-api). Its first run found that Starboard refused an empty list of series in a sparkline card, which Uptime and status and Backups watch answer before they are set up; fixed in this release and passing after, together with the published Backups watch image, which had lacked its app. | 640 passed, 0 failed | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed with no warnings. **The full ZAP active scan did not finish on 25 November 2026**: it was stopped after the 150 minute limit because the server was under heavy load (load average 8 to 16); baseline and every other scanner passed. It is run again against the released build, and its result is recorded here when it ends. | 0 open: GitHub shows no open CodeQL alert. No alert was dismissed | Not run: no virtual machine tests; the end-to-end update test (tools/update_e2e.sh from v0.30.0) passed (34 checks), including the way back and the page's helper and Reelix Lite | The release has no security fix of its own. The new host alerts read /proc and /sys only and send nothing out. |
| 0.31.1 (27 November 2026) | 2,052 run (3 skipped) on this computer: all pass except test_every_copy_matches_the_library, which compares the copies with the design system's current main (it moved on after 0.31.0; no style or script file changed); the bridge's GitHub checks passed. API contract tests, plug-in tests, the update smoke test and the example plug-ins smoke test passed (check-api). | 640 passed, 0 failed | Not run again: the release changes only the update's words and holds; the 0.31.0 scans stand | Not checked again | Not run | The release has no security fix of its own. |
| 0.42.0 (30 November 2026) | Done check (tools/done-check.sh, FULL=1, against v0.41.0) on the release branch; each merged pull request had its own done check, with the summary in the pull request | In the done check (journeys, axe, reading order, keyboard tasks) | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP baseline signed out 59 passed, active signed in 112 passed | 0 open (CodeQL's high alert on newsgroup file parsing, from the new newsgroup file start, was fixed on main in #458 before this release) | The end-to-end update test (tools/update_e2e.sh, from v0.41.0) passed. Not run: virtual machine tests, as the owner asked for none | The newsgroup file parser now refuses DOCTYPE and entity declarations; no other fix needed |
| 0.43.0 (9 December 2026) | Done check (tools/done-check.sh, FULL=1, against v0.42.0) on the release branch: every step passed, 3509 s; each merged pull request had its own done check | In the done check (journeys, axe, reading order, keyboard tasks, large text layout, hidden tabs) | Trivy 0 (on a fresh image build; the first run used a cached base layer with 27 Alpine findings that the current packages already fix), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP baseline signed out 59 passed, active signed in 111 passed | 0 open (CodeQL is checked on the release pull request) | The end-to-end update test (tools/update_e2e.sh, from v0.42.0). Not run: virtual machine tests, as the owner asked for none | Plug-in SVG logos and TV guides are read by a strict XML reader that refuses a DOCTYPE, entities and too many parts (#462) |
| 0.44.0 (11 December 2026) | Done check (tools/done-check.sh, FULL=1, against v0.43.0) on the release branch: every step passed or known on main; one keyboard task (T-ADD, Shift+Tab) failed once and passed on its rerun; each merged pull request had its own done check | In the done check (journeys, axe, reading order, keyboard tasks, large text layout, hidden tabs) | Trivy 0 (on a fresh image build, Alpine 3.25; a cached base layer first showed 27 Alpine findings that current packages already fix), Gitleaks 0, Bandit 0, ShellCheck 0 (one warning fixed), Hadolint 0, ZAP baseline signed out 59 passed, active signed in 111 passed | 0 open (CodeQL is checked on the release pull request) | The end-to-end update test (tools/update_e2e.sh, from v0.43.0) passed, 36 checks. Not run: virtual machine tests, as the owner asked for none | No security fix needed; a ShellCheck warning in a developer script was fixed |
| 0.45.0 (14 December 2026) | Done check (tools/done-check.sh, FULL=1, against v0.44.0) on the release branch: unit tests 2,990 run, journeys 910 passed, hidden tab 40 passed, axe, reading order, layout, words, help and private passed, the rest known on main (the design system copies compare with the library's newer main). One keyboard task (T-CHOOSE, Tab jump in the Choose a download slide-out) failed once and passed on its rerun, as it did on earlier branches; each merged pull request had its own done check | In the done check (journeys, axe, reading order, keyboard tasks, large text layout, hidden tabs) | Full scan (tools/security-scan.sh --full): Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP baseline signed out 59 passed, active signed in 111 passed. The first active scan stopped when ZAP hit a 5 GB memory cap that was set for the run; it passed on the rerun at the default 8 GB | 0 open (CodeQL is checked on the release pull request) | The end-to-end update test (tools/update_e2e.sh, from v0.44.0) passed, 36 checks. Not run: virtual machine tests, as the owner asked for none. Bare idle 14.5 MiB by docker stats | No security fix needed |
| 0.46.0 (16 December 2026), release gate on main 90b50499 | Done check (tools/done-check.sh, FULL=1, against v0.45.0) passed: unit, API, journeys, hidden tab, axe, reading order, layout, words, help and private. One keyboard task (wizards.mjs waited 30 s for Switch with help) failed once and passed on its rerun | In the done check (journeys, axe, reading order, keyboard tasks, large text layout, hidden tabs) | Full scan: Trivy, Gitleaks, Bandit, ShellCheck, Hadolint and ZAP baseline all passed | 2 old alerts open (90, 88), both judged false positives, waiting for dismissal; Dependabot and secret scanning 0 open | Bare idle 14.4 MiB by docker stats on isolated containers. Not run: virtual machine tests | No security fix needed |
| 0.46.1 (16 December 2026), patch on 0.46.0 | Done check (tools/done-check.sh, FULL=1, against v0.46.0) on the release branch; the one change since 0.46.0 (series names, pull request 542) had its own done check | In the done check (journeys, axe, reading order, keyboard tasks, large text layout, hidden tabs) | The full scan of 16 December 2026 (Trivy, Gitleaks, Bandit, ShellCheck, Hadolint, ZAP baseline all passed) covered main before this change, which adds one plain Python module with no new dependency | 2 old alerts open (90, 88), both judged false positives, waiting for dismissal | Not run: virtual machine tests | No security fix; Security section empty |
| 0.46.2 (17 December 2026), patch on 0.46.1 | Done check (tools/done-check.sh, FULL=1, against v0.46.1) on the release branch; the three changes since 0.46.1 (audiobook tidy 544, Search the sites 547, plug-in Discover page 546) each had their own done check. Keyboard task T-ADD failed once on 546 and passed on its rerun | In the done check (journeys, axe, reading order, keyboard tasks, large text layout, hidden tabs) | The full scan of 16 December 2026 (Trivy, Gitleaks, Bandit, ShellCheck, Hadolint, ZAP baseline all passed) covered main before these changes; they add plain Python and one web page change with no new dependency | 2 old alerts open (90, 88), both judged false positives, waiting for dismissal | Not run: virtual machine tests | No security fix; Security section empty |
| 1.0.0 (27 December 2026), release gate | Done check (tools/done-check.sh) on each merged pull request and, with FULL=1, on the release pull request: the summaries are in the pull requests | In the done check (journeys, axe, reading order, keyboard tasks); the screen reader check is done by the owner before publishing | Full security scan (pull request 662): two test keys that looked real are now plainly made up, the image takes Alpine's fixed busybox and krb5-libs, and Bandit's one accepted finding (the Subsonic MD5 token) is in tools/bandit-baseline.json | 0 open | Bare memory 14.59 MiB by docker stats; start-up 0.431 s. Not run: virtual machine tests, as the owner asked. |
| 1.1.0 (1 January 2027), release gate | Done check (tools/done-check.sh) on each merged pull request and, with FULL=1, on the release pull request: the summaries are in the pull requests. Performance unit tests 30 passed | axe 0 findings on 122 pages; reading order 0; layout 1,536 states with 0 failing; keyboard tasks and wizards 387 passed; hidden-tab check 38 passed; layout shift 0 failing on 110 desktop and 110 phone pages. The screen reader check is done by the owner before publishing | Full security scan (`tools/security-scan.sh --full`): Gitleaks 0 over 1,794 commits, Bandit 0, ShellCheck 0, Hadolint 0, Trivy configuration 0, ZAP signed out 0 new alerts (59 passed), ZAP active scan signed in 0 new alerts (112 passed). Trivy found 2 HIGH sqlite-libs findings (CVE-2026-154739 and CVE-2026-154740) on a cached build; a fresh build takes Alpine's fixed 3.54.1-r2 and Trivy found 0, so no code change | 0 open when checked before publishing | Bare memory 14.61 MiB by docker stats, 0.08% of one processor core; image 123 MB. Not run: virtual machine tests, as the owner asked. |
| 1.1.1 (2 January 2027), release gate | Done check (tools/done-check.sh) on each merged pull request and, with FULL=1, on the release pull request: the summaries are in the pull requests. Performance unit tests 30 passed | axe 0 findings on 124 pages; reading order 0; layout 1,536 states with 0 failing; keyboard tasks and wizards 400 passed; hidden-tab check 38 passed; layout shift 0 failing on 110 desktop and 110 phone pages. The screen reader check is done by the owner before publishing | Full security scan (`tools/security-scan.sh --full`): Trivy image 0, Trivy configuration 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 0 new alerts (59 passed), ZAP active scan signed in 0 new alerts (112 passed). No security fixes | 0 open when checked before publishing | Bare memory 14.62 MiB by docker stats, 0.04% of one processor core; image 123 MB. Not run: virtual machine tests, as the owner asked. |
| 0.41.0 (29 November 2026) | Done check (tools/done-check.sh) on each merged pull request and, with FULL=1, on the release branch: the summaries are in the pull requests | In the done check (journeys, axe, reading order, keyboard tasks) | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP baseline signed out 59 passed, active signed in 112 passed | 0 open | The end-to-end update test (tools/update_e2e.sh) is in the release pull request. Not run: virtual machine tests, as the owner asked for none | One reviewed Bandit line in the masker marked and one made-up canary key listed for Gitleaks; no fix needed in Starboard |
| 0.40.0 (27 November 2026) | Done check (tools/done-check.sh) on the release branch: unit tests 2,647 run, API and plug-in checks pass. The end-to-end update test (tools/update_e2e.sh, from v0.31.1) passed, 37 checks, including the update's own warning that it cannot be undone and the settings backup first. | Journeys run in the done check; see the pull request for the result | Trivy 0 (image and configuration), Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 59 passed with no warnings, **full ZAP active scan, signed in: 111 passed, no new warnings or failures**. Gitleaks found one made-up Plex token in a test (tests/test_media_server_types.py, in the history); it is listed in .gitleaksignore with its reason and the scan then finds no leak. | See GitHub: CodeQL alerts are checked at the tag | Not run: no virtual machine tests; the manual test plan is run by the owner | Security entries in the release notes: see Security. The scan found no new problem; Escape in a More menu no longer closes the slide-out around it (an interface fix, not a security one). |
| 0.30.0 (24 November 2026) | 2,031 run (3 skipped) on this computer, all pass on the first run. As another user in a fresh copy (tools/test-as-another-user.sh): 2,031 run, all pass (24 skipped), but only on the third run: the first two had 1 failure, test_busy's made-up process number 9 was the test run's own process number in a fresh container (a real test fault from the Busy now change, not a flaky test, fixed in pull request #311 and passing after). API contract tests (226), plug-in tests (32), the update smoke test and the example plug-ins smoke test all passed (check-api, first run). | 640 passed, 0 failed. Before the first run, journey SHADOWS-01 failed on main since 0.29.0 because the example server answers the setting; fixed in pull request #310 | Trivy 0 (image and configuration), Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 112 passed with no warnings (explained rules ignored as before). ZAP's active scan ran with the defaults now built into tools/security-scan.sh (ZAP_MEMORY 8g, the URLDecoder.decode JVM option and the 150 minute limit) and passed on the first try, in about 2 hours of the scan (under the limit) | 0 open: GitHub shows alerts 77 to 79 (py/path-injection in starboard/posters.py, fixed by pull request #302) and 82 (py/full-ssrf in starboard/oidc.py, fixed by pull request #303) as fixed, and no open alert. No alert was dismissed | Not run: no virtual machine tests (the owner asked for none); the end-to-end update test (tools/update_e2e.sh from v0.29.0) passed (34 checks), including the way back and the page's helper and Reelix Lite | The Security list of the notes names the two hardening changes, #302 and #303. |
| 0.28.0 (23 November 2026) | 1,917 run (3 skipped): all pass on this computer on the first full run, and as another user in a fresh copy (tools/test-as-another-user.sh, 24 skipped). A second full run, after the last edits to the notes, had 1 failure that is not about this release: the design system copy check, because the shared design system checkout on this computer moved ahead (its Remove drop shadows change, DASH-536, merged there after the first run) and Starboard has not synced it yet; every other test passed. API contract tests (219), plug-in tests (32), the update smoke test and the example plug-ins smoke test all passed (check-api, first run). | 623 passed, 0 failed | Trivy 0 (image and configuration), Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed, signed in 112 passed with no warnings (explained rules ignored as before). Gitleaks found 1 on the first run: RFC 6238's public test secret in tests/test_signin.py (made-up, not a key); it is now in .gitleaksignore with its reason, and Gitleaks found 0 after. ZAP's active scan did not finish on its first three tries and passed on the fourth: the first was stopped by us after more than 2 hours, the second was stopped by a crash in ZAP's own Java (a fault in its compiler, not in Starboard) and the third by ZAP's container running out of its 6 GB memory cap; the fourth ran with 8 GB and a setting that avoids that Java fault, and took about 65 minutes | 4 open, not fixed by this release: py/path-injection in starboard/posters.py (alerts 77 to 79, raised 22 November 2026; task DASH-531 is still open): the file name is made from the app's stored id, a fixed list of picture kinds and a number of at most 10 digits, never from the request, so no one can reach another path. And py/full-ssrf in starboard/oidc.py (alert 82, raised 23 November 2026 after the single sign-on change was merged): the address is the provider the owner types in Settings, Security, Sign-in methods, which must be https (loopback excepted), is refused if it is a link-local or metadata address, and is looked up once and connected to with an overall deadline; calling that address is what the feature is for. It is not fixed or dismissed here | The end-to-end update test (tools/update_e2e.sh) passed from 0.27.0 to this build (34 checks passed, 0 failed), to a broken version that went back by itself, and from the page's helper. No virtual machine tests, as the owner has not asked for them | Help check 0 problems (407 articles), privacy check 0, screenshots retaken (41 changed, the ones looked at were the version, the release notes and the upgrade guide, with example data only). The sign-in work had an independent security review: its 8 hardening fixes are listed under Security in the release notes. One run of the Checks workflow on main (the merge of #275) failed on a known flaky test, test_search_filters, in its tearDown, which passed here twice. |
| 0.15.5 (10 November 2026) | 628 passed (3 skipped), API contract tests included | 68 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: the owner asked for no test machines | Send feedback in the side menu; the release image's tests no longer depend on the user running them. |
| 0.15.4 (10 November 2026) | 628 passed (3 skipped), API contract tests included | 66 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: the owner asked for no test machines | Still to set up as a wizard; links to apps use the address Starboard was opened at; Run first waits only for real updates. |
| 0.15.3 (10 November 2026) | 623 passed (3 skipped), API contract tests included | 66 passed | Trivy 0, Gitleaks 0, Bandit 0, ShellCheck 0, Hadolint 0, ZAP signed out 58 passed | 0 open | Not run: the owner asked for no test machines; found by checking 0.15.2 on the owner's server | Built-in plug-ins are set up again at each start with the same hardened defaults. |

## Other free checks you can run

These suit Starboard and cost nothing:
- **On GitHub, free for public repositories:** secret scanning with push protection and CodeQL code scanning are
  on for Starboard. Dependabot alerts add little, because Starboard has only one outside package.
- **Nmap** from another computer on your network, to confirm which ports your server has open.
- **Lynis** and **Docker Bench for Security**, to audit the server itself and its Docker set-up rather than
  Starboard.
  We ran Docker Bench on 3 November 2026. Its one finding for Starboard was that the container had no memory
  or process limit. The compose files now set 512 MB and 200 processes (and the `--native` service the same).
- **testssl.sh**, if you put Starboard behind a reverse proxy with HTTPS.

## Not tested yet

- Connection time-outs, HTTPS-only cookies, the Live TV and picture size limits, and guessing the set-up code.
  Each is in the code, and was checked by hand in the review, but has no automatic test yet.
- Windows and Mac, which Starboard does not support yet, and a physical Raspberry Pi.
