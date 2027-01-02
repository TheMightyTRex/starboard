# Changelog

All notable changes to Starboard are listed here, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), with dates written as in the TRex Design System.
Version numbers follow [Semantic Versioning](https://semver.org/) loosely: before version 1.0.0, a patch release may also
add features.

## [Unreleased]

## [1.1.1] (2 January 2027)

### Added
- **Search all on All wanted (DASH-1050).** Search all sits beside Search again for everything. It searches every wanted item with no limit of 100, and a card with more than 100 wanted has its own. A warning says it may reach the request limit of an app or site.
- Starboard searches 10 at a time with a minute between groups. It waits as long as a busy app asks, and stops if the app keeps asking.
- A results window shows a waiting mark, a bar and the count, such as "Searching 120 of 840", read out politely. Stop ends it. The window then lists what was found, what found nothing yet, what was already searching, what failed and why, and what was not reached.
- The results live only while the window is open. Closing it asks first while it runs, then stops the search and frees the results. Leaving the page does the same. Nothing is saved.
- **Add a setup wizard to your plug-in (DASH-1049):** a new developer guide for plug-in API 1.42. It covers asking, detecting, testing, sharing and applying.
- **Plug-in setup wizard (DASH-1047, plug-in API 1.42):** a plug-in can declare a first-run wizard. Starboard offers it after install and on the plug-in's page, tests each step and fills in what it can find. A plug-in that needs Radio sets Radio up first, and plug-ins can share setup results. New calls: `/api/plugins/<id>/setup` and `/api/v1/plugin/setup/read` and `write`.
- **Just added shows at once (DASH-1030):** after Add, the item shows in the Library and in Search. It is greyed and marked "Waiting for Reelix" until the next Library update. The Add button says "Adding" while Reelix answers. Starboard keeps one small file of at most 50 items.
- **Keep pictures on this server (DASH-1028):** Starboard saves posters, covers and logos on the server, on by default for new and existing installs. Settings, Keep it healthy, Performance, Pictures has a switch and a size limit from 50 MB to 2 GB (250 MB by default). The oldest pictures go first when it is full, and browsers keep each picture for a month.

### Changed
- **The Add message says what happens (DASH-1034):** it no longer promises the item appears "within a few minutes". It says the item shows in its place now, marked Waiting for Reelix, then as Wanted until a file arrives.

### Fixed
- **Jellyfin's plug-ins say what the check found (DASH-1026):** Settings, Updates kept saying "Not checked" for Jellyfin's plug-ins after Check for updates. It could not tell "none found" from "not checked". The row now says "Up to date" with when it was checked, "Update available", or "Not responding" with Jellyfin's reason.
- **A book with no author on Open Library says why (DASH-1036):** Reelix cannot add an edition that Open Library lists without an author. The Add panel now shows a notice that says so and asks you to choose another edition.
- **Search no longer waits on slow lookups (DASH-1033):** music and radio lookups now give up after 6 seconds, not 15. Results show as each type answers, with "Still searching for" for the ones still being asked. A busy music search says "The music search is busy. Try again in a minute."
- **Add the other format of a book (DASH-1032):** a book held only as an audiobook, or only as an ebook, was left out of Search. It now shows "In your library as an audiobook" with Add for the missing format. Reelix then monitors and searches for it.
- **Search shows what Reelix has (DASH-1031):** a wanted item, or one just added, could show under "Not in your library" with Add. It now shows greyed with its state and opens its page. Wanted items in "In your library" are greyed too.
- **Added items show sooner (DASH-1029):** an item added while the Library was being built was left out of that build. It seemed to vanish although Reelix had it. Now one more build runs straight after.
- **Posters that only showed after a refresh (DASH-1028):** when an image site was slow, Starboard remembered "no picture" and never asked again. Busy answers are no longer kept. Starboard fetches six pictures at a time, and a page asks again twice before it shows the plain tile.
- **Coming up under Films and TV (DASH-1027):** Films, Coming up showed TV shows and TV, Coming up opened the Films menu. Films and TV now each have their own Coming up page with only their own releases, each in its own menu group.

## [1.1.0] (1 January 2027)

### Added
- **A plug-in can need another plug-in (DASH-997, plug-in API 1.41):** a manifest may add a version range to a `needs_plugins` entry (`radio >=0.3.0`). Install shows "This plug-in needs Radio. It will be installed too, first." and installs Radio first from the catalogue.
- Starboard checks an update against every need, and will not remove a plug-in that another needs. It names the plug-in. It also says in plain words when a needed plug-in is missing, too old or in a circle.
- **About has tabs (DASH-972):** About is five topics, from What Starboard can access to Affiliate links and copyright.
- **Plug-in updates from GitHub (DASH-939):** a plug-in added from a zip file, such as On demand, now finds its updates by itself. Its manifest's homepage must be a public GitHub repository. Starboard then checks that repository's latest release, its zip file and its `.sha256`, every 6 hours at most. Check now looks again, never twice within 10 minutes.
- The new version shows in Updates, Plug-ins like any other, with its new permissions and big-change holds. It installs through the same zip build, with a copy first and a way back. It never installs by itself or in Install all updates.
- Nothing is sent but the repository's name, no token is stored, and a private repository is not checked. The setting Plug-ins: check their GitHub repositories turns it off.
- **Add a site step by step (DASH-936, DASH-934):** Settings, Indexers has **Add a site step by step**. It asks which site you want and whether you have an account. For a cookie site it shows how to copy the cookie in your browser, from the site's own set-up.
- **A site is saved only after a passing test (DASH-936):** the wizard runs three checks first: reached the site, signed in and searched the site. An empty cookie can no longer pause a site. Usenet and Torznab sites skip the account and cookie steps.
- **Sites to search show each site's state (DASH-936):** **Working**, **Paused until** a time, or **Needs your attention**, with the reason in words.
- **Reset and retry (DASH-936):** a paused or stuck site has a button that clears Reelix's back-off at once. An older Reelix without the route says to update Reelix.
- **Test and Set up again (DASH-936):** each site has **Test**, with the same three checks as the wizard. **Set up again** opens the add a site wizard on that site.
- **Plug-in Discover pages: ticks and links (DASH-932, plug-in API 1.40):** a plug-in may name up to three ticks that combine with its views and search. It may also give each item up to four links that open a view or a search, such as an author. A plug-in that uses neither works as before.
- **Where a plug-in setting comes from (DASH-704):** a plug-in setting with a default shows Default or Changed beside its name. A Reset named for the setting puts the default back, with Undo. It is the design system's inheritance row, the same on every plug-in.
- **A guard against local copies of design system parts (DASH-703):** `tools/check_local_copies.py` runs with the unit tests. Its baseline may only shrink, and the pull request template asks for "Use the part".

### Changed
- **Side menu:** a group's dot holds no number. The page count stays in the group's name for screen readers.
- **Settings, Releases and About are easier to move around (DASH-969 to 971):** Settings home and each group page have a strip of the eight groups. Releases has a tab for each major version. Plug-in row menus list Move up and Move down first and Remove last, as on Apps.
- **One set of tabs (DASH-953):** the menu under the header, settings topics and tabs inside a page share one part and one look. Tabs that do not fit move to a More menu. The icons-only menu is gone.
- **Pages jump less while they load (DASH-950):** a block that is still loading keeps a minimum height. The footer waits until the page has loaded. Lists that a script fills keep room, and a hidden Select all keeps its place.
- Of the 110 example pages, 55 moved by more than 0.1 while loading at desktop width, and now 19 do. On a phone it fell from 80 to 39. `tools/layout-shift.sh` measures this.
- **A new side menu and header (DASH-943, DASH-966):** every page is in one side menu. The groups are Home, Your media, Find more, Downloads, Your server and Settings. One group opens at a time, the menu folds to icons, and Search is at the top. On a phone it is a drawer.
- **One order for media types (DASH-966):** Films, TV, Music, Radio, Books and Audiobooks, in Your media and in Discover.
- **Discover is one item (DASH-966):** its six media pages are tabs. Coming up is a tab on Films and TV. On demand history is a tab on History.
- **A new header (DASH-943):** the header has the server name, Help, Plug-in store, Feedback, Display and Your settings. The footer and its links stay on every page.
- **Design system update (DASH-943):** the type cards on Wanted wrap their buttons at large text. No other page changes.
- **Design system update (DASH-943):** the side menu may grow to a quarter of the window at large text. No page changes until the new menu lands.
- **Design system update (DASH-943):** the side menu stops growing at large text. On phones the header buttons wrap to a second line. No page changes until the new menu lands.
- **Design system update (DASH-943):** the side menu part scrolls instead of squeezing its groups together in a short window. Nothing on the pages changes until the new menu lands.
- **Design system update (DASH-943):** the shared parts now include the side menu, the tabs that do not fit (a More tab) and three new icons. Nothing on the pages changes until the new menu lands.
- **Plug-in Discover pages show items in a grid (DASH-932):** items wrap into rows of covers with their buttons in line, not one row that scrolls. The group buttons in Categories show no bullet points.
- **Reset display (DASH-712):** the Reset button in Display and accessibility is named for what it resets.
- **One ask dialog (DASH-711):** every confirm and password dialog is built by the design system's `askDialog`; Starboard adds only its focus keeper. Nothing looks different.
- **One saved notice (DASH-705):** every settings page says "Saved at 16:31" through the design system's `savedHere`, which took in Starboard's own `savedBeside` and `settingSaved`. Nothing looks different.

### Removed
- **Style rules equal to the design system (DASH-706):** seven rules in dashboard.css and app.css repeated the design system in the same place. Nothing looks different.

### Fixed
- **Add a book as an audiobook (DASH-1005):** with only Audiobook ticked, Add now offers the audiobook quality and folder. Reelix accepts the book.
- **Both formats:** Add offers a quality and a folder for the ebook and for the audiobook.
- **Missing audiobooks of a series:** Add uses the audiobook quality and folder for them.
- **Design system sync (DASH-1004):** tabs fit again when the text size changes. A first tab wider than the room is shortened.
- **Large text and phones:** fields, stacks, cards and settings sections no longer grow wider than their column. Long words in hints and page summaries wrap.
- **Dashboard, Still to set up (DASH-945):** the card shows the first three items and a Show all button. A long list no longer pushes the other cards down. Show all adds the rest to the same list. Focus moves to the first new item, and a screen reader hears how many are shown.
- **A to Z strip and lone links (DASH-944):** on a wide screen the library letters sit in two even rows. X, Y and Z are no longer out of sight. A narrow screen still scrolls sideways, with a soft edge on the side that has more. Library titles and Release notes links are at least 24 px high, as WCAG 2.2 asks.
- **Audiobooks in the Queue's Category filter (DASH-937):** audiobooks that Reelix is downloading now count under Audiobooks, not Books, and Reelix radio downloads under Radio series. The filter already had these names, but it sorted every download by the app that held it. Nothing changes for other apps.
- **Menu group names:** a group with one page is now read as "1 page", not "1 pages".

## [1.0.0] (27 December 2026)

### Added
- **Changelog fragments (DASH-897):** each pull request adds a file in `changelog.d/`, named after its task, instead of changing CHANGELOG.md. The release joins them, so two pull requests no longer clash on the changelog.
- **Media server extras (DASH-783):** a new page under Settings, More settings and about. It links to the media server settings that are rarely changed, such as importing watch history, Live TV and series groups.
- **Plug-in settings by job (DASH-781, plug-in API 1.39):** a plug-in names the Settings group of its settings in `settings_group`. Starboard lists it there, on the Settings home and in its search, with a Plug-in tag. **Settings by plug-in**, on the Plug-ins page, lists every plug-in and its group. A manifest without the field still works, and its settings show in Apps and plug-ins.
- **Plug-ins can pause downloads and change Jellyfin settings, through Starboard (DASH-883, plug-in API 1.37):**
  - With the new permission `downloads:control`, a plug-in can pause, resume and recheck downloads in qBittorrent, SABnzbd and NZBGet. Starboard keeps their keys. An older qBittorrent with no API key signs in with the password Install apps made up.
  - With `jellyfin:manage`, a plug-in can also change a library's options and one setting of a Jellyfin plug-in. Each change waits on the plug-in's page until you review it with your Starboard password. Starboard changes only that setting and keeps the rest as Jellyfin has it.
  - Starboard never reads out or changes a setting whose name suggests a key or password.
- **Wizarr's invitations and people, and Seerr's people, jobs and notifications, from Starboard (DASH-864):** both plug-in pages have **Administration**.
  - Wizarr: make an invitation, with how long the link works, for one person or many, how long access lasts and which libraries.
  - Wizarr: remove an invitation, set when a person's access ends, or remove the person.
  - Seerr: add people from Jellyfin and change what each can do. Starboard never changes Seerr's owner.
  - Seerr: run a job or change when it runs.
  - Seerr: set up Discord, Slack, Telegram, Pushover, Gotify, ntfy or a webhook, and send a test message. A change needs your Starboard password, and Starboard never shows a token again.
  - The Tdarr plug-in's page shows Tdarr's Administration too. Tried on a real Wizarr v2026.10.1 and Seerr 3.5.2.
- **Where requests go (DASH-892):** Settings, Apps, Reelix, **Requests** has the folder and quality profile for each kind of request. It is under **More settings**.
  - The kinds are films, 4K films, series, 4K series, books, audiobooks and music.
  - The choices are Reelix's own folders and profiles for that kind. With none chosen, Reelix uses its first one. Tags stay as Reelix has them.
- **Bazarr's tasks with Run now (DASH-890):** Settings, Apps, Reelix, **Subtitles** links to **Bazarr tasks**. It lists each of Bazarr's tasks, how often it runs and when it runs next, with **Run now**, such as **Search for Missing Movies Subtitles**.
  - When each task runs, Bazarr's other options and its wanted lists stay in Bazarr.
- **Change when Emby's tasks run (DASH-888):** Emby's **Administration**, **Scheduled tasks** has **Change when**, as Jellyfin has. Starboard tried it on a real Emby 4.10.
- **Navidrome Scan now (DASH-886, plug-in API 1.36):** Starboard keeps Navidrome's admin password, encrypted, and runs **Scan now** for the Navidrome plug-in. You give the password on the plug-in's settings, with your Starboard password. Starboard never sends the password itself, only a salted token.
- **More processor for heavy plug-ins (DASH-885, plug-in API 1.35):** a plug-in such as Convert may use up to 4 cores and 2 GB. It needs the new permission `resources:more`. You read the permission and the limits before you add it.
- **Clean-up rules for Janitorr, with a preview first (DASH-867):** Settings has **Clean-up rules** when Janitorr is on the server. Janitorr deletes files, so it starts on preview only.
  - **Change the rules** sets how many days films and series seasons stay. Janitorr acts whenever something reaches that age, or only while free space is low.
  - It always keeps anything with one of your Reelix keep tags. It also keeps Jellyfin favourites: everyone's, or only those of the people you choose (DASH-891).
  - **Make a preview** runs a copy of Janitorr once on preview only, with the media folder read only. It lists each film and season Janitorr says it would remove, and changes nothing.
  - **Remove files** needs a preview of the same rules from the last day and Reelix's recycle bin. It then says what will happen and asks for your Starboard password.
  - Janitorr then deletes only the files, which go to Reelix's recycle bin. The film or series stays in Reelix, no longer followed. Jellyfin is never asked to delete anything.
  - Changing the rules puts Janitorr back on preview only. Starboard writes Janitorr's whole settings file and keeps one you wrote yourself beside it.
- **Kavita's libraries and tasks from Starboard (DASH-863):** the Kavita plug-in's page has **Administration** with **Libraries** and **Scheduled tasks**.
  - Libraries: scan one or every library, add a library, change its name and folders, or remove it. Starboard checks that Kavita can reach each folder first.
  - Scheduled tasks: run the scan, backup, clean-up, cache clearing or file reading now, and set how often the first three run.
  - Starboard reaches Kavita as plug-in API 1.34 does, with the key read from Kavita's own database, never handed to the plug-in. Tried on a real Kavita 0.9.1.4.
- **SABnzbd and NZBGet from Starboard (DASH-861):** Settings, Downloads, **Usenet** sets the app's finished, in progress and watched folders.
  - **News servers** adds, changes and removes a server, with **Test** before you save and beside each saved server. You give your Starboard password to add, change or remove one. A server's password is never shown.
  - **Categories and their folders** works as it does for qBittorrent.
  - Starboard sends SABnzbd's key and a server's password in the body of the request, never in an address.
- **Start and stop the VPN from Starboard (DASH-861):** Settings, Downloads, VPN has **Start and stop**.
  - Stopping the VPN stops every download that goes through it at once, and they never use your own address instead. It asks first and needs your Starboard password.
  - Starting asks for neither. Starboard reads Gluetun's state back and says it, including when Gluetun starts the VPN again by itself.
- **Pause SABnzbd when the disk is nearly full (DASH-889):** the SABnzbd folders page has one new number, **Pause when free space is under**, in GB. 0 means it never pauses.
- **qBittorrent's settings from Starboard (DASH-861):** Settings, Downloads, **qBittorrent** has its folders, queueing and seeding limits.
  - Folders: the downloads folder and the folder for downloads in progress. Queueing: how many torrents run at once. Seeding limits: a share ratio, a time, and what qBittorrent does then.
  - **Administration**, **Categories and their folders** adds a category with its folder, gives one another folder, and removes one with your Starboard password.
  - Each change is written into qBittorrent, read back and said in words. A folder qBittorrent did not take is said too.
- **Tdarr's scans, pause and failed files, and Dispatcharr's backups, from Starboard (DASH-864):** Settings, Apps, Tdarr and Dispatcharr have **Administration**.
  - Tdarr: scan one or every library for new and changed files, and pause or resume its work. What is running finishes.
  - Tdarr: put files that failed back in the queue with **Try failed files again**.
  - Dispatcharr: its own backups with **Back up now**, and when the backup runs and how many are kept. Tried on a real Tdarr 3.08.00 and Dispatcharr.
  - A row of the shared **Scheduled tasks** list shows only the buttons that fit it, so a paused task offers **Resume** and not **Pause**.
- **Audiobookshelf's libraries, scans and backups from Starboard (DASH-863):** Settings, Apps, Audiobookshelf has **Administration** with **Libraries**, **Scheduled tasks** and **Backups**.
  - Libraries: scan one or every library, add a library, change its name and folders, or remove it. Starboard checks that Audiobookshelf can reach each folder first.
  - Scheduled tasks: the backup and each library's scan. Run one now, or set when it runs and how many backups are kept.
  - Backups: Audiobookshelf's own backups, with **Back up now**. Tried on a real Audiobookshelf 3.0.0.
  - After a change on a row, focus goes back to the same button on that row, for Jellyfin, Plex and Emby too.
- **Kapowarr's Comic Vine key and download app from Starboard (DASH-863):** Settings, Apps has a **Kapowarr** tab.
  - **Comic Vine API key:** Kapowarr needs one before it can find any comic. Kapowarr checks it with Comic Vine and keeps it. Saving it asks for your Starboard password.
  - **Send torrents to qBittorrent:** Kapowarr tries signing in to Starboard's qBittorrent, then uses it and its download folder. Kapowarr cannot use NZBGet or SABnzbd.
  - Kapowarr now has its own type in Manage apps. Starboard asks Kapowarr for its key while it has no password of its own. An older install's Kapowarr changes over the first time the tab opens.
  - Kapowarr also sees the comics download folder as /data/downloads/comics, where qBittorrent sees it. An existing install gets this the next time it is applied in Your install. Tried on a real Kapowarr 1.3.2.
- **What Starboard controls (DASH-869):** a help topic lists, for every app and plug-in, what you change in Starboard and what stays in the app. Settings, Apps, Manage apps links to it. It is made from Starboard's own lists (`tools/controls_page.py`), and a test fails when an app or plug-in is missing from it.
  - Decided at the version 1 gate: Jellyfin's video conversion options, custom style and backup restore, and Emby's own plug-ins, stay in the app. Starboard runs Plex's database backup.
- **Subtitles for Reelix and Bazarr in one place (DASH-862):** Settings, Apps, Reelix has a **Subtitles** section: languages, kinds, OpenSubtitles.com and Stremio add-ons. When Bazarr runs beside Reelix, it also gives Bazarr those languages, the OpenSubtitles.com account and its sources, and keeps Bazarr's other settings.
- **Tasks in the apps that plug-ins install (DASH-865):** plug-in API 1.34 adds buttons that run tasks in the app.
  - Kavita, Seerr, Maintainerr, Tdarr and Wizarr use them on their plug-in page.
  - For example, scan Kavita's libraries, pause Tdarr or make a Wizarr invitation.
  - Starboard reads each app's key itself and keeps it. The plug-in never gets it.
- **Add, change and remove a library from Starboard (DASH-860):** Settings, Apps, Jellyfin, **Administration**, **Libraries** has **Add a library**, and **Change** and **Remove** beside each library.
  - Add a library asks for its name, what it holds and its folder. Change sets its name and folders. Each opens in a slide-out with the shared settings form.
  - Adding or changing a library asks first. Removing one needs your Starboard password. The files in its folders stay on the disk.
  - Each change is read back from Jellyfin and said in words, with the old and the new name and folders.
- **Plug-in API 1.33: app operations (DASH-859):** a plug-in can ask Starboard to do named things in Jellyfin and Reelix, such as refreshing a library. It never gets the app's key. Each operation has its own permission, limit and checked arguments, and a risky one waits on the plug-in's page for your review. New plug-ins can no longer ask for the whole Jellyfin or Reelix key.
- **Change what each person can use, and when tasks run (DASH-860):** Jellyfin's **Administration** has **Change access** under **People** and **Change when** beside each scheduled task.
  - Access sets the libraries each person can use and the highest rating they can watch. It also sets download and delete rights, and the streams at once.
  - Starboard changes only these and leaves the rest of the account as it is. It asks first.
  - Change when runs a task at a set time on every day or one day a week, or every few hours. It can also run at start, or only when you run it.
  - Each change is read back from Jellyfin and said in words, with the old and the new access or time.
- **Stop a stream and run maintenance on Plex (DASH-860):** Plex's **Administration** now has **Now playing**, with **Stop**, which asks first and needs Plex Pass.
  - **Libraries** has **Empty the trash** beside each library and for every library. Plex forgets items whose files have gone. It asks first.
  - **Scheduled tasks** adds **Clean old bundles now** and **Optimise the database now**, beside Plex's own maintenance tasks.
- **Emby's libraries, people and devices (DASH-860, DASH-887):** tried on a real Emby 4.10, so they are on for Emby too.
  - **Libraries** has **Add a library**, **Change** and **Remove**. Emby changes a library by its id, so Starboard asks it that way.
  - **People** has pause, resume, make or end an administrator, **Change access** and remove. The last administrator who can sign in is always kept.
  - **Devices** lists each device with its app and last use, and signs one out.
- **Media server tab, easier with a screen reader (DASH-887):**
  - A screen reader no longer reads a whole list out each time Starboard draws it again.
  - It hears each result once, and **Read** says how many it found.
  - When **Add a library** closes, focus goes back to it.
- **Plug-in API 1.32: settings forms and tasks with progress (DASH-858):** plug-in settings and pages can use the settings form Starboard's own pages use. Starboard checks every value and asks for your password before a secret or address changes. A plug-in button can also be a task, with its steps, progress and log in a slide-out. The changes are in [Plug-in API 1.32](docs/help/developers/api-changelog.md#plug-in-api-1320-and-starboard-api-1170-21-december-2026).
- **App adapters for the shared pages (DASH-857):** each app gets one adapter. It says which shared ideas the app supports, such as People, Libraries, Backups and Now playing. Jellyfin is the first. One route, `/api/shared/<app>`, reads each idea only when you open it.
  - A change is read back from the app and said in words, with the old and the new state.
  - Removing a person or revoking a key needs your Starboard password. Stopping a stream, signing out a device and other risky changes ask first.
  - Every app has a Version row: the version its container runs and what the last update check found.
  - Settings, Apps, your media server, **Administration** now draws these parts from the shared pages, for Jellyfin, Emby and Plex alike. Jellyfin adds **Now playing**, with **Stop**, and the **Version** row.
  - The old routes for these parts under `/api/media-server/admin` (`users`, `devices`, `keys`, `backups`, `scan`, `run` and their reads) are removed. Activity, logs and the few settings stay there.
- **A plug-in can add itself to Reelix, when you agree (DASH-786):** a plug-in that offers it has **Add to Reelix** on its page. **Review** lists exactly what it would add, with any key hidden. Starboard adds it only after you give Reelix's admin password, then shows what Reelix has now. Plug-in API 1.31.0.
- **The maintained Jellystat, and a guided move (DASH-870, issue #596):** Jellystat version 1 is archived. New installs get version 2 (`ghcr.io/jellystat/jellystat-api-core`, pinned by digest) with its own new PostgreSQL 18 database.
  - An install that has version 1 keeps it, unchanged. Apps, Updates offers the move in words.
  - Starboard asks the old Jellystat for a backup, starts the new one beside it and brings the watch history across.
  - The old one stops only when you say the new one works. Nothing is deleted.
- **A widget route for Homepage and Homarr (DASH-767):** `GET /api/v1/widget` answers a read key with the apps scope. It gives five counts: apps up, apps down, updates waiting, downloads active and Jellyfin streams playing. It names no app. Starboard API 1.16.0.

### Changed
- **A faster done-check (DASH-899):** a pull request runs the slow browser steps only when its files need them. They run side by side in the three heavy-job slots, and the summary names each step left out. Every step still runs before a release, with `FULL=1`.
- **The design system is pinned (DASH-898):** `design-system.pin` names the design system commit the copies came from, and the copies check compares with that commit. A design system change no longer fails open pull requests; a sync moves the pin.
- **Help pictures (DASH-833):** 29 help topics that had no pictures now have three each, marked up with outlines and step numbers. These include installing Linux and Docker, connecting with SSH, backing up the server and putting Starboard behind a reverse proxy. Most help pictures and README screenshots were taken again for 1.0.0.
- **The set-ups name the new Settings places (DASH-782):** the browser set-up wizard, `install.sh` and the terminal set-up say where to change each answer later. They use the same words, such as Settings, Find and download, VPN. The help names the new places too.
- **One Updates page (DASH-780):** Settings, Updates has three tabs: Starboard, Apps and Plug-ins. Restore is on Backups, and Logs and feedback is its own page. About, What Starboard can access and How lean Starboard is moved to More settings and about. Old addresses open the new place.
- **Settings by job (DASH-779):** the Settings menu is now the eight groups of the Settings home. Indexers, Download apps, Language and picture quality, Media folders and Reelix extras are pages of their own. Settings, Reelix lists where each of Reelix's settings is now. Old addresses open the new place.
- **One place each (DASH-779):** Download hours and Usenet providers are one page each, and Long lists is on Appearance.
- **Reelix's password once for each visit (DASH-779):** Starboard keeps the Reelix sign-in, never the password, for 15 minutes unused and an hour at most. Signing out, Sign out everywhere, a new password and Lock Reelix's settings end it.
- **No plug-in tabs (DASH-781):** a plug-in has no tab of its own in the Plug-ins menu. Its page and address are the same, and its breadcrumbs name its group.
- **Plainer words everywhere (DASH-593):** help, guides, pages and messages now use sentences of 25 words or fewer. Paragraphs have 4 sentences or fewer, with no filler. Every fact and warning stays.
- **Whole keys stay for older plug-ins (DASH-603):** `jellyfin:key` and `reelix:key` are now listed as going. The plug-in's page and the tester warn about them. They stop no sooner than 22 December 2027, and only in plug-in API 2.0, as the developer promise says.
- **One standard for dates, waiting lines, progress bars, empty states, filters, Check now and Display (DASH-601).** Each of these now comes from one shared builder, so every page shows it the same way.
  - The design system writes every date and time, in one of its named styles. The year shows only when it is not this year.
  - Every wait shows the waiting ring and says what is loading. Empty state titles are no longer headings.
  - A check from an earlier day says "checked yesterday at 21:04". Display on Set up now opens the slide-out, as on every other page.
- **Adding a place for backups and restoring your settings are now wizards (DASH-630):** one question a step, then Check your answers. Nothing changes before the last button, such as Add this place or Restore this copy.
  - The browser's Back button goes step to step, and a missing answer shows There is a problem.
  - On Backup/Logs, Restore from a file and Restore this copy open the restore wizard.
- **Switch media server and Connect a cloud service end with Check your answers (DASH-630):** each answer has Change. The last button names what it does, such as Switch to Plex.
  - The browser's Back button goes step to step while the slide-out is open, and a missing answer shows There is a problem.
  - Connect a cloud service asks how many backups to keep as its own step, and tests a changed folder again before the answers.
- **Live TV no longer holds Jellyfin's key (DASH-882, plug-in API 1.38):** it asks Starboard to act in Jellyfin, with `jellyfin:refresh` and `jellyfin:read`. Starboard adds its channel lists and guides and refreshes the guide. Starboard keeps the key.
  - An added Live TV moves by itself, with nothing to approve, since the whole key it had covered these. Its copy of the key is removed.
  - Plug-ins can also tell Jellyfin a file or folder changed, and read a library's items, through Starboard. Library clean-up and On demand need these to move off the key in their own releases.
  - No plug-in built into Starboard uses `jellyfin:key` now. The permission stays for plug-ins from elsewhere until Starboard 1.0, so nothing else changes for them.
- **One settings form for Starboard's own settings (DASH-868):** Settings, General uses it for Names, Coming up and the log limits. Security uses it for how long Remember me lasts, and People for a person's details. Starboard checks each value, and what you saved before keeps its meaning. Changing the password, signing out everywhere, API keys and forgetting a person still ask for your password.
- **One renderer for Tdarr, Dispatcharr and Jellyfin (DASH-856):** Tdarr, Dispatcharr's IPTV source and two Jellyfin sections now come from schemas. A changed Dispatcharr address or password asks for your Starboard password first. The old routes `PUT /api/tdarr` and `PUT /api/dispatcharr` are gone. The pages, their addresses and their help are the same.
- **One settings renderer, starting with Reelix (DASH-856):** Reelix's Information, Files, Requests, Books and Music settings each come from one schema, drawn by the settings form. One server checker (`settings_schema.py`) checks every value. Choices save at once, typed boxes save with Save changes, and keys show Saved and Replace. The page, its address and its help stay the same.
- **Tdarr leaves Settings, Apps (DASH-584):** Settings, Apps has a tab for Reelix and one for your media server (Jellyfin, Plex or Emby). Tdarr is a plug-in, so its choices are on its own page under Settings, Plug-ins. Older links to the Tdarr page still open it.
- **Turn on says what a plug-in may do (S-PERM):** turning a plug-in on again now shows the install warning's plain words first. It says what the plug-in can read, change and reach, such as the network, folders and Jellyfin. It also says what it runs, such as containers and background jobs, and what it can never reach.
- **The problem report holds the diagnostics (S-DIAG):** **Copy the details** in System, Logs, Report a problem now starts with the diagnostics. These are the versions, whether each app answered, the last error and each plug-in's state. **Download the details** saves the same as one file to attach to an issue. Secrets and personal details are removed from all of it.
- **A progress bar in each row of Downloads, From a link (DASH-802):** the links queue now has columns, as the download queue has. They are Link, Progress, Done and State. Every bar starts and ends in the same place. Cancel and Try again sit with the state.
- **Design system brought up to date (19 December 2026):** text now meets the preferred 7:1 contrast in every theme and style. Secondary text, links and status words are stronger, and accents are lighter in the dark themes. Each moving part follows Reduce motion on its own, and collection cards line up. In Windows Contrast themes the focus ring uses the system highlight colour.
- **Design in Settings changes your own design (issue #283):** in Settings, General, Appearance, **Design** changes the Apps page for you at once. Tick **Make it the default design** to use it for everyone who has not chosen their own.
- **Search the sites asks the AudioBookBay cache first (DASH-840):** under **Audiobooks**, the search asks the AudioBookBay (cached) plug-in first and names its source. If it has nothing, is off or does not answer, the search goes to Reelix's sites as before. The page then says "Not in the cache; searched the sites through Reelix". A cache result is sent to Reelix through the plug-in's own link, as Discover's Add does.
- Books > Series shows only the books you own. Wanted books are left out of the Series page and of an opened series; the Books library tab and the wish list are unchanged.

### Fixed
- **Reelix contract check (DASH-833):** the check now starts when Docker has no network ranges left. It no longer stops with "network bench-rxcat-net-front not found".
- **The footer's About and Updates links (DASH-783):** the footer has an About link to the About page and an Updates link to the Updates page. Before, About and updates opened Updates only.
- **Restore your settings from Settings search (DASH-783):** the search result opens the Restore part of the Backups page.
- **Larger breadcrumb links (DASH-782):** the breadcrumb links in Settings are 24px tall, so they are easier to tap and click.
- **Focus after the browser's Back button in the backup place wizard (DASH-895).** On a page opened at an address with #part, focus goes to the step's question. The fix is now in the shared wizard part, so every wizard has it.
- **A wrong number at a numbered question in the installers starts "There is a problem." (DASH-895),** as their other refusals do.
- **Focus after Run now (DASH-890):** a task's Run now button is off while the task runs. Focus now moves to the next button on its row, or to **Read the scheduled tasks**. It used to be lost.
- **The longest a task may run (DASH-888):** Change when keeps the longest time a task may run, when Jellyfin or Emby sets one.
- **System, Jobs shows a plug-in task's last result (DASH-859):** a plug-in action that reports its progress now has its own line in System, Jobs. It says whether it worked, what it said and when it finished. To run it again, open the plug-in's page.
- **Secrets stay out of logs and error messages (S-SECRETS):** Starboard's log, the problem report and its error messages now remove more secrets. These are the whole of a cookie or sign-in header, a password written in an address, quoted tokens and every app key saved in Starboard. Starboard removes an app key even when an app repeats it back. Docs, Security lists where Starboard keeps each secret and where each can go.
- **Plug-in help matches what the plug-ins do (DASH-581):** Library health, Most watched and Watching now say they need Jellyfin. VPN check says it needs Gluetun.
  - Line speed tests at 04:00 unless you choose another hour; it does not wait for download hours. Library cleanup works without Reelix. The default for Tdarr's What Tdarr does is Save space.
- **Discover pages from plug-ins load (DASH-840):** a plug-in's Discover page, such as AudioBookBay's, said "This page did not load, Not found". Starboard did not send /api/plugin-discover to the plug-in routes.

### Security
- **Release gate security scan (DASH-833):** two test keys that looked real are now plainly made up. The secret scan now lists the made-up test keys. The image takes Alpine's fixed busybox (1.38.0-r13) and krb5-libs (1.22.5-r0) when it is built without a cache.
- **Bandit (DASH-833):** the Navidrome sign-in token keeps MD5, which the Subsonic API requires. The security scan now records this as the one accepted Bandit finding, with its reason.
- **Signed webhooks (DASH-768):** with a token, a webhook alert carries `X-Starboard-Timestamp` and `X-Starboard-Signature`. The signature is an HMAC-SHA256 of the time and the body. A receiver can check it came from Starboard and refuse one more than 5 minutes old.
- **Plug-in builds have no network by default (issue #559):** a plug-in built from a zip now builds with no network at all. A build that must download packages asks with `"build_network": "internet"` (plug-in API 1.30). It then reaches public sites on ports 80 and 443 only, through Starboard's checked proxy, never this computer, the home network or cloud metadata addresses. The install warning says so, and each site the build reached goes in the log.
- **A hard disk limit for plug-in builds (issue #558):** a build from a zip may write up to 6 GB in all. Starboard checks it every second and stops a build that goes over. Starboard removes what a failed, timed-out or stopped build made. A full disk is reported in plain words.
- **Plug-in boundary tests and a least-access profile (issues #560 and #570):** hostile manifests, zips, Dockerfiles and builds are now regression tests. A CI job runs them against real Docker and lists each threat and its result. The new file `compose.bridge.yaml` runs Starboard with no Docker socket and no host networking, and CI starts it on every change. The security page explains what plug-ins can reach, and the known gaps.
- **Poster pictures come only from public image sites (CodeQL #91).** Starboard fetches a library poster or a plug-in's Discover cover only over https, from an image site or a site name the plug-in lists. That name must point to public addresses, never this computer, the home network or cloud metadata. Redirects go only to public image sites.
- **The plug-in build proxy listens only on the build network (CodeQL #93).** It no longer listens on every network. Other containers on Docker's default network cannot use it.
- **Sign-in for every device (S-EXPOSE):** a new install opens on your home network, and every device needs your password, the server itself too. An existing install keeps its choice. Settings, Security and its help topic say so, and list the few addresses open before sign-in. A new test keeps that list fixed.

## [0.46.3] (17 December 2026)

### Fixed
- **Audiobook series are right (T1713):** Space Odyssey is no longer dropped from the Series page, and The Forever War is named as Audiobookshelf names it.

## [0.46.2] (17 December 2026)

### Fixed
- **Search the sites gives matching results (DASH-839):** a search for "star trek" under **Audiobooks** listed about a hundred ebooks and courses. They had nothing to do with the words. Some sites answer with their newest items, and the audiobook filter does not remove every ebook category.
  - **Audiobooks** keeps a release from a spoken-word category, or one named audiobook, M4B, unabridged, read by or narrated. **Audiobooks** and **Books** keep a release only when its name has every word you searched for. Films, TV and Music hide a release only when it has none of them.
  - The page says how many results it hid and why, with **Show them** to list them. **Best match first** is the new default order.

### Added
- **Tidy new audiobooks (DASH-837):** `python3 -m starboard.audiobook_tidy` cleans the details of books added to Audiobookshelf since a date, through its own API.
  - It removes store codes, years and "Unabridged" from titles, and subtitles that only repeat the series. It gives each author one spelling and fills in the language, the narrator and a series when the book states its own number.
  - It shows what it would change first, keeps a list of every change and can put the old values back.
  - It never moves, renames or tags a file and never starts a scan, so a book that is still downloading or seeding is safe.
  - `starboard/audiobook_meta.py` holds the rules as plain functions for the Reelix import and plug-ins to share.
- **A Discover page from a plug-in (DASH-840, plug-in API 1.29):** a plug-in may name a page of its own in `discover`. Starboard draws it from the plug-in's answers and sends Add to Reelix, so the plug-in never has Reelix's key. The first to use it is the AudioBookBay (cached) plug-in. Read [A Discover page](docs/help/developers/plugin-manifest-reference.md#a-discover-page-discover).

## [0.46.1] (16 December 2026)

### Fixed
- **One real series for each book (DASH-838):** the Series page no longer lists a publisher, an edition, an award or a sales label. Names in other languages and the author's own name are gone too. Each book keeps one real series, such as Discworld or Miss Marple.
  - Marketing and award labels, such as Best seller, are no longer shown as genre chips either.
  - Each Library tab is rebuilt once in the background the first time you open it. Nothing in your files or settings changes.

## [0.46.0] (16 December 2026)

### Added
- **Audiobooks on Search the sites.** The kind choice now has **Audiobooks**, which asks Reelix for audiobooks only. **Books** still lists both. The choice stays in the address, and Get this one tells Reelix it is an audiobook.
  - Reelix cannot search the sites for radio, so the page points to Discover, Radio. An older Reelix may ignore the filter and list ebooks too (DASH-835).
- **One list of media types, and room for a plug-in to add more.** Starboard now defines Films, TV, Music, Radio, Books and Audiobooks once (`starboard/media-types.json`). The Library, Search, Add, All wanted, Settings and item pages read that list, not nine copies. A page draws an unknown kind with its words and a puzzle piece, not as a film.
  - Where a type cannot apply, the page says so. Requests takes films and series only, Radio has no Wanted page, and Bring in has no radio.
  - Plug-in API 1.28.0: the manifest field `media_types` adds up to four types (`id`, `label`, `plural`, `icon`, `capabilities`). The six core types cannot be replaced, and a taken id is left out.
  - Starboard API 1.15.0: `GET /api/v1/media-types` (scope `library`) and `GET /api/media-types`.
  - A test fails when the pages' copy differs from the server's list, or a menu lacks a type that applies (DASH-836).
- **Audiobooks and radio series have their own download categories with Reelix.** From a link now asks Reelix which category it sends for each kind. **Audiobooks** and **Radio series** then use the categories of Reelix's download app, with Reelix alone and no Sonarr or Readarr.
  - An older Reelix cannot answer. Starboard then keeps the old fall back: the books category for audiobooks, none for radio series.
  - A new Reelix install set up by Starboard, in the browser or the terminal, fills in `audiobooks` and `radio` for qBittorrent, NZBGet and SABnzbd. It also makes their folders.
  - An install that exists keeps what its owner set.
  - Get this one, in a search of the sites, tells Reelix what a book, audiobook or album is. Reelix then files it in the right category. An older Reelix ignores this.
  - There is no new request in the background and no new route in Starboard's API (DASH-812).
- **A saved check of every route Starboard asks a Reelix.** `tests/test_reelix_compat_routes.py` lists each Sonarr, Radarr, Readarr and Lidarr style call Starboard makes. It checks each against Reelix's compatible routes, so a missing one fails a test and not a page.
  - Known gaps are listed with their reasons: author and artist lookup and add, the Readarr and Lidarr calendar, and Copy settings between two Reelix apps.
  - When Reelix closes a gap, the test fails until the gap is taken off the list (DASH-823, #521).
- **How light is it, on the README and in the help centre.** On 15 December 2026, each app alone, idle, with an empty library, used: Starboard 0.45.0 15.0 MiB, Reelix Lite 16.3 and the full Reelix 26.5. Sonarr, Radarr, Lidarr, Prowlarr and Seerr used 605.0 together.
  - Starboard and Reelix Lite idle in about 31 MiB, in 2 containers. The five apps need about 19 times as much, in 5 containers.
  - It has a chart, the figures for Jellyfin, Emby, Bazarr and the downloaders, and the plug-ins' idle memory.
  - Whole-stack totals are not published, because Docker's figure includes file cache. They will be measured again after the next release, on a quiet server.
  - The readings and scripts are in `tools/bench/2026-12-15` (DASH-791).
- **Indexers are easy to find.** The sites Reelix searches are now called **Indexers (sites to search)** on the Reelix tab, in its list, buttons and help. A search for "indexer", "torrent site" or "Usenet site" finds them. **Settings**, **General** has **Open indexers (sites to search)**, which goes straight to the list (DASH-775).
- **A dead indexer says so.** One that has failed five or more searches in a row shows **Not working**, with how many times and why, and a **Turn off** button. It uses what Starboard already reads with your Reelix password and adds no background work. Reelix would need to share its failure counts for the Apps card to name the dead one (DASH-776).
- **A Settings home.** Settings now opens on a home with a search box, a side menu and a card for each of eight groups. The groups follow the order of the set-up guide.
  - The first four are Set up your server, Find and download, Watch and listen, and Apps and plug-ins.
  - The last four are People and access, Display and alerts, Keep it healthy, and More settings and about.
  - The side menu keeps the levels: a group, then its settings. Each card lists the settings people change most, and every group has a page of its own.
  - Nothing moved. Each setting opens the page it was on, and the old addresses and the row of areas work as before (DASH-777).
- **Search in Settings.** Enter a word such as `vpn`, `hours` or `indexers` and the list narrows as you enter it, with the number of matches said aloud. It searches names, other words people use and the plug-ins you have added. A setting under **More settings** says so, and opening it from a result turns **More settings** on (DASH-778, finishing DASH-225).
- **Breadcrumbs on every Settings page.** A trail such as Settings / Find and download / VPN sits before the heading. The first two parts link back to the Settings home and to the group (DASH-777).
- The list behind the home is one file, `web/settings-registry.json`. The server reads it once for the breadcrumbs. The browser reads it for the home and search. There is no new work in the background.
- **A folder of many series is one Group card on the Series pages.** In Library, Audiobooks and Books, a folder in Audiobookshelf with 8 or more series shows as one **Group** card above **Other series**. Select it to show its series. A search also finds series inside a group.
  - A series Reelix adds later joins by its Audiobookshelf publisher, or by a name list.
  - Settings, Apps, Audiobookshelf, **Series groups** turns grouping off, sets the number of series, renames a group and adds series by name.
  - No new request: the groups come from the series list Starboard already reads (DASH-824, 826, 827).
- **Add the books a series is missing (DASH-788).** On **Library**, **Books** or **Audiobooks**, **Series**, **Add missing books in every series** finds the gaps in your series. An opened series has **Add missing books in this series**. These replace **Add the rest** on a series page; **Add the rest** stays for film collections.
  - Reelix's own series are used first. Books Reelix does not know come from Audible, through your Audiobookshelf series, as **Add the rest** did, and are looked up and added.
  - A list opens with every book ticked, grouped by series. Each book says where it came from, **from Reelix** or **from Audible**, and **Not out yet** with its date. It also says how many books were left out and why. Untick any you do not want, then select **Add to Wanted**.
  - The books join **Wanted** for the format of the tab you are on. Books that are out are searched for in groups of 10, a minute apart, up to 100 a run, without waiting for Download hours. Books not out yet are followed, and Reelix searches when a release appears.
  - The page shows how far it has got and carries on if you leave it. With an older Reelix the page says to update Reelix and changes nothing.

### Changed
- **Memory figures brought up to date.** About shows the readings of 16 December 2026 on 0.45.0. The README and help use the release gate readings. Starboard and Reelix Lite take about 30 MiB together (DASH-833).
- An app that answers with a web page now says so plainly. For a Reelix it suggests an update. It no longer says 'sent something that is not JSON' (DASH-823).
- **Help figures brought up to date.** Four help topics now give the 15 December 2026 readings: How lean Starboard is, What you need, What is Reelix and What each install has. They replace older readings (DASH-791).
- **The download queue has its progress bar on the same line as the name.** Activity, Downloads, Queue is now a list with columns: Name, Progress, Done, Size, Time left and State (DASH-793).
  - Every bar starts and ends in the same place instead of sitting under the row. It uses the design system's new Rows with columns part.
  - Ticking, opening a download, bulk actions and live updates work as before.
- **README and help brought up to date for the next release.** The README describes Search the sites, series groups, All wanted, the Settings home and Indexers. The help centre, the API changelog and the plug-in manifest reference match plug-in API 1.28.0 and Starboard API 1.15.0 (DASH-833).

### Deprecated
- **`waiting_for_hours` in the Find all wanted status is always `false`.** Nothing waits for download hours now. The field stays so older pages keep working, and will go in a later release (DASH-787).

### Fixed
- **Recently finished says what is wrong with an older Reelix.** An older Reelix has no finished list for books and music, and the page said "sent something that is not JSON". It now shows a notice titled "Reelix needs an update", and the other apps still list. An app that answers a web page is told to check its address in Settings (DASH-820).
- **Find all wanted and Search again no longer wait for download hours.** On the Library tabs, Activity, Wanted and Search again for everything, a search used to wait for download hours to open. Searches cost almost nothing, so they now always run. Anything they find waits in the download app's own queue, which download hours pause, and starts when the hours open (DASH-787).
- **From a link now has Audiobooks and Radio series in its Category list.** Downloads, From a link, **A torrent file or a newsgroup file** offered only Films, Series, Music, Books and Other (DASH-774, issue #505).
  - **Audiobooks** uses the audiobook category from your apps. If they have none, it uses the books category.
  - **Radio series** uses a radio category if an app has one. If none has, Starboard sends the file with no category.
  - The line under the list names the download category Starboard sends, and says Books and Audiobooks are separate choices.
  - Recently finished and the Queue use the same list. The public API is unchanged.

## [0.45.0] (14 December 2026)

### Added
- **Plug-ins that open a web page are on the Apps page.** Kavita and the TV channel, for example, now have a card in a **Plug-ins** group. It shows the status, the address and **Open**. The address is the one phone apps and e-readers need: your server's address and the plug-in's port.
  - Starboard works the list out from the enabled plug-ins and saves nothing in your apps. Turn a plug-in off or remove it and its card goes.
  - An app you added yourself on the same port is not listed twice. The slide-out has **Manage plug-in** in place of Edit (DASH-771).
- **People in Jellyfin's Administration.** On Settings, Apps, Jellyfin, search by name, tick people, then choose **Pause**, **Resume**, **Make administrator**, **End administrator** or **Remove**. Starboard refuses a change that would lock everyone out, and logs each change with no key. Emby has the same code, off until you try it on a real Emby.
- **Works with filter in the plug-in catalogue.** Choose Everything, What I use, Jellyfin, Plex or Emby, and each plug-in says which system it works with (DASH-567).
- **Run more of your media server from Starboard.** Settings, Apps, Jellyfin, Administration now also has video conversion, network and remote access, the server name and sign-in message, devices, API keys and backups (DASH-568).
  - Each setting applies at once, risky ones ask first, and every change is in the audit log with no key. Starboard never shows an API key and will not revoke its own.
  - Backups need Jellyfin 10.11 or later and are untried on a real 10.11. Emby has the same code, off until tried. Plex says why for each part.
- **Plug-in API 1.27: a media server in its own container.** A plug-in with `provides: "media-server"` and a `media_server` block can be your media server, next to the built-in Jellyfin, Emby and Plex. It answers the same contract over HTTP, and Starboard cleans every answer. Nothing was taken away, and a plug-in that does not use it is unchanged.
- One shared test suite every media server must pass (Jellyfin, Emby and Plex from recorded answers, and a stand-in container).
- **Reelix links to Emby and Plex too.** Settings, Reelix, Media servers offers **Connect Emby** and **Connect Plex** with the key or token Starboard already has. Starboard links only the media server in use on its own, so Reelix does not tell one you have left. **Import lists** offers **Add the Plex watchlist** with the same token, which Starboard never shows.

### Changed
- **A media server is in the menu only while its plug-in is added.** Remove the media server plug-in and its Settings tab, the dashboard panel, Play and Watched go. Your media server and its data are never touched, and its address and key stay saved. Add the plug-in again and everything comes back (#296).
- **Store links.** Each plug-in the Stallboard plug-in store lists has a **Store page** link in Settings, Plug-ins, Manage and Catalogue. It opens in a new tab, and its name says which plug-in. A plug-in with no listing shows no link, and the footer has **Plug-in store** (DASH-761).
- **All wanted.** Wanted now opens on All wanted, with a card for each type: Films, TV, Music, Books, Audiobooks and Radio. Each card says how many are wanted, when it was last searched and what the last search did, with Search again. Under the cards are the three searched longest ago in each type.
  - Search again for everything searches every type in one run.
  - On the type pages each row says when it was last searched, and Find on a row is now Search again.
  - When one artist or author makes up most of a list, such as a followed Various Artists, the card and the page say so (DASH-759).
- **One search for everything wanted.** Starboard can search again for what every type wants in one run. A run still covers 100 at most, now shared fairly between the types, and the ones searched longest ago go first.
  - Each run leaves a note for each type: when, how many searched, how many sent to the download app, how many still wanted.
  - Search times are kept for 30 days instead of one, and a search from a row counts too. Nothing new runs between searches (DASH-758).
- **Search says what type each result is.** Every result has its type, such as Film, Series, Music artist, Book or Radio show. Each type is a group with its count and where it goes, such as Adds to Music. The type that best matches the words comes first, set once every type has answered, so nothing moves while results arrive (DASH-756).
- **Add names the type and the place.** The Add panel says what you are adding and where it goes, such as Add the artist Robert Miles and Add the artist to Music. A film can share its name with an artist: the panel then says so and offers Add the artist instead. The message after Add names the type and the place, with Open Music (DASH-757).
- **Live TV is only its plug-in.** Without the plug-in, Starboard loads none of Live TV's code and shows nothing of it. Add the plug-in and its tab, card and Run Live TV now come back. An install that uses Live TV keeps it, with the same channels and guides (DASH-752).
  - Choosing Live TV in the set-up adds the plug-in.
  - Where Starboard cannot run containers, Live TV keeps running inside Starboard as before.
- **Parts of Starboard load when first used.** Each area of the web server (sign-in, the Library, moves, set-ups and the rest) loads the first time a page or job needs it. So do a few large parts of Python, and idle memory falls by about 3 MB more (measured on 12 December 2026). A first visit to an area after a start is a few milliseconds slower (DASH-750).
- **Start-up jobs with nothing to do are not loaded.** Five jobs run at start: carrying on a copy, an update or a full backup, the cloud sign-in tidy and the Live TV move. Each now checks first whether it has anything to do, and loads its code only then. Idle memory on its own falls by about 0.8 MB more, measured on 12 December 2026 (DASH-749).
- **Starboard uses less memory at idle.** The image now holds its Python files ready-compiled in the smaller form Starboard runs. Every secure (https) request shares one set of security settings, made when the first one is needed. Idle memory on its own falls from about 21.7 MB to about 18.4 MB, measured on 12 December 2026 (DASH-748).
- **The idle memory figure is up to date.** The README, help and Testing page now give about 15 MB idle on its own and about 30 MB in typical use.

### Security
- **No security problem found.** The full scan (Trivy, Gitleaks, Bandit, ShellCheck, Hadolint and ZAP signed out and signed in) found nothing to fix in Starboard.

## [0.44.0] (11 December 2026)

### Changed
- **The newest-version message is a chip.** On Settings, Updates, "You have the newest version" now sits to the right of the title. A newer version, or a check that did not work, is still a notice under it (11 December 2026).
- The Backup places and Manage apps blocks come from the design system's folds and places parts, not local copies in `settings.css` (DASH-734).
- **Rows of cards line up (standing rule, 9 December 2026).** In a row of cards, the pictures, names, descriptions and status lines start at the same height on every card. The button sits on the same line at the foot of every card, at normal and large text and at any width.
  - This covers the Apps cards (Health first, Tiles and Command), the Styles gallery, the dashboard's stat tiles and the Disks page meter panels.
  - The Styles gallery now uses the design system's card.
  - The done-check has a new step, "Rows of cards line up". Dashboard cards keep their different heights on purpose.
- The topic tabs now come from the shared design system part (page-topics) instead of a copy in `app.css`. Pages without `settings.css` had a 24 px gap between sections; they now have 32 px, as in the design system.
- Sign out in the side menu, the Bring in order badges and the media-library select box follow the large text size (DASH-734).
- App icons and the standard switch follow the large text size, from the design system's new size tokens. The icons on app cards and library rows lose their local 40 px copy (DASH-734).
- The dashboard cards come from the shared dashboard part, not a local copy; where the two differed the design system's version is used (DASH-734).
- Settings pages make and show the saved note one way, from the design system (`savedSlot` and `savedHere`), instead of two local helpers (DASH-734).
- The chart bars, the pool's disk bars and the biggest folders use the design system's bar list part instead of three local builders. Fills now use the accent colour and tones of the part (DASH-734).
- The Bring in job lines come from the design system's slide-out-wizard part, not three local rules (DASH-734).

### Fixed
- **Plug-in help copy brought up to date (11 December 2026).** The mirror has Style eras 0.2.0 and the TV channel with pictures and current text. The update tables are complete. The Single sign-on page no longer gives a full `.ts.net` example, which the private-details check refuses.
- **Help and docs brought up to date (10 December 2026).** The API changelog names the release for each API version. The dashboard step says "Saved at" and the time. Plug-in paths say Settings, Plug-ins, Catalogue and Settings, Apps.
  - The testing pages have the 0.43.0 figures. The plug-in help copy has Style eras.
  - The large text layout and the kinder sign-in are described. Six help pictures are new, and the ones that changed with the card heights are retaken.

### Security
- The full security scan found no problem in Starboard's own code. Trivy, Gitleaks, Bandit, ShellCheck, Hadolint and both ZAP scans passed.
- Every release is built on Alpine's current packages, so its BusyBox and OpenSSL fixes since 0.43.0 are in this build.
- A small developer script that checks card alignment now stops if it cannot enter its folder (a ShellCheck warning). It is not part of the running server.

## [0.43.0] (9 December 2026)

### Added
- **Real error pages (DASH-715).** Open a page Starboard does not have, while signed in, and you get a page that says **Page not found**. It has **Go to the dashboard** and **Go back**. Before, you got the bare words "Not found".
- The same page covers a refused connection (403), a page that failed (500) and a page that cannot be read (503). Each has the right status code. It shows no path and no error from inside Starboard.
- It loads only the files every page already has. The API and the files a page loads keep their plain or JSON answers. A visitor who is not signed in still gets the sign-in page. It uses the design system error page and Go back part (DASH-697).
- **Help pictures open larger (DASH-715).** In the help slide-out, select a picture to open it in the design system's picture viewer. It has **Previous**, **Next**, the arrow keys and a count in words. **Escape** closes it and focus returns to the picture.
- Without script, a picture is a link that opens it full size. Starboard fetches the viewer only when an article with pictures opens, about 10 KB before compression. Only pictures from the help centre can open in it.
- The help text cleaner now keeps the link around a picture and marks the safe ones. It gives a bare picture a link.

### Changed
- **Starboard uses the latest design system (DASH-722).** The shared styles and scripts are up to date. At 100 percent text nothing looks different. At larger text, buttons, fields, the header and spacing grow with the words.
  - At 175 percent text the header is about 94 pixels high, up from 65. A button is about 64 pixels high, up from 44. At 125 and 150 percent they grow by less.
  - Below the header, the search box folds into the Search button from 125 percent text. Its words are never cut off. Filter boxes keep room for their hints. A long hint is shortened at a word.
  - A table's hidden words no longer make a page scroll sideways.
  - A new look, **Soft dark**, is in Display, on Sign in and Set up, and in Settings, General, Appearance. It has blue-grey surfaces and softer white text. Your browser keeps it, and it shows before the page paints, so nothing flashes.
  - The plug-in tables use the design system's sort button. It has an arrow that is always there, dim until you sort the column.
  - The sign-in code for a cloud drive uses the design system's code card.
- **Less style code kept twice (DASH-722).** Starboard's own copy of the media library styles is gone. The Library, Discover and Search pages now load the design system's part instead, so the styles live in one place. About 160 identical rules were removed from Starboard's own files.

- **Sign in is kinder when something is wrong (DASH-715).** A password or code that is not right is selected, so typing replaces it. The red mark and message clear when you start to type.
- Focus still moves to the field and the message is still announced. This applies to Sign in, the two-step code and Create your password. There is no success announcement, because the page changes.
- **A hidden tab stops asking Starboard (DASH-694).** About thirty waits now stop while your browser tab is hidden and ask once when you come back. Nothing changes while the tab is showing.
  - They were the waits that follow a running job, the plug-in notice wait, the connection check and the install and set-up steps.
  - Two new checks keep it so: one reads every timer in the scripts, and one hides a tab on 32 pages and counts the requests.

### Security
- **Plug-in logos and TV guides refuse XML tricks (DASH-714).** A plug-in's SVG logo is now read by a strict reader. It stops at a DOCTYPE, an entity or too many parts, and says so in plain words.
- The TV guide reader also refuses a DOCTYPE with its own square brackets. It refuses any guide that is not plain UTF-8 text. An entity cannot hide in a long header or in another encoding.

## [0.42.0] (30 November 2026)

### Added
- **Where your VPN connects (29 November 2026, DASH-678).** The **VPN** card on the dashboard has an icon for each state and says where the VPN is connected, such as **Amsterdam, Netherlands**. It says **Connecting**, **Not connected** or **Not known** in plain words. It never shows your public address.
- If Starboard cannot ask the VPN app, it reads the place from the app's own log, at most once a minute.
- **Change location and Find best connection.** **Settings**, **Downloads**, **VPN**, **Location** lists the countries and cities your provider has in Gluetun. **Find best connection** shows which answer soonest from your server.
- Starboard warns before it changes the location, asks for your password, then restarts the VPN and the apps behind it. A live message says each step.
- Starboard asks for the list and runs the search only when you select the button. Read [Change where your VPN connects](docs/help/topics/change-where-your-vpn-connects.md). The plug-in API and the public API are unchanged.
- **Send a torrent file or a newsgroup file (DASH-677).** **Activity**, **Downloads**, **From a link** has a new section. Choose a .torrent or .nzb file, or drop it there. Starboard sends it to qBittorrent (torrent) or NZBGet or SABnzbd (newsgroup).
  - Choose **Films**, **Series**, **Music**, **Books** or **Other**. Starboard sends the file with the download category your apps already use for it, so the app can import it.
  - It checks the file first: up to 5 MB for a torrent file and 25 MB for a newsgroup file. It says which app took it and does not keep the file.
  - With no app for that kind of file, it says so and offers **Add a download app**. It works with either version of Reelix and is not on the public API.
- **Recently finished has three filters (DASH-676).** Choose when it finished (**Today**, **Last 7 days**, **Last 30 days** or **All**), the category (**Films**, **Series**, **Music**, **Books** or **Other**) and the app. The list changes at once, with a count beside each choice. The Queue has the same **Category** choices, and **Send a torrent file or a newsgroup file** uses the same set.

### Changed
- **System load is now graphs, and the text version is its own card (29 November 2026, DASH-679).** **System load** draws the processor and the memory as two small graphs of the last few minutes. The numbers are in words under each. It is the card the layouts start with.
- **Load as text** is the old card, with words only. In **Edit dashboard**, **Add a card** turns either on and **Remove** turns either off.
- A dashboard you saved before that had the text **System load** now has the graphs in its place, once. You can still choose **Load as text** in **Add a card**.
- **Network traffic** and **Disk activity** are two more graph cards, off until you add them. Starboard works out network in and out and disk reads and writes between the minute's readings, so it polls nothing new.
- The graphs keep 30 minutes in the page, in memory only, and ask for nothing new. They have no animation. The public API and the plug-in API are unchanged.
- **Edit dashboard keeps focus.** After **Add a card** adds a card, focus stays in the list. **Cancel** gives focus back to **Edit dashboard**.

### Fixed
- **The fade on Discover's rows is on the edge of the row (29 November 2026, DASH-680, Snaglist report).** On a row that scrolls sideways, such as Sci-fi and fantasy in **Discover**, **TV**, the fade started 12px inside the row. Part of the first and last cover showed without it.
- The arrows now sit on the row's edge, halfway down the covers, square covers on Radio and Music too.
- On a page read from right to left, the fade shows at the end the row can still scroll to. The arrows point the right way.
- **Recently finished was empty (DASH-676).** The menu page held only a "Coming with Reelix" note, while the Queue page listed the same finished downloads under **Finished this week**. **Recently finished** now lists them, and **Finished this week** is gone from the Queue. The public API and the dashboard list are unchanged.

### Security
- **Newsgroup files are read without XML entities (CodeQL high alert, DASH-677).** Starboard refuses a newsgroup (.nzb) file that has a DOCTYPE, an entity or far too many elements, and says so in plain words. It stops before it expands anything, so a crafted file cannot use up memory or read another file. The new newsgroup file start in 0.42.0 had this flaw on main for a short time, so no earlier release is affected.

## [0.41.0] (29 November 2026)

### Added
- **Connect an AI tool (DASH-655, Starboard API 1.14.0), release 1 of the AI assistant family.** Settings, Security, Connect an AI tool is a short wizard. It turns AI tools on and makes one named key that only reads. It shows the address and the key once.
- The wizard gives set-up for Claude Desktop, Claude Code, Goose and Jan, and any other MCP tool. It explains how to reach Starboard away from home over Tailscale Serve, and never Funnel.
- Check your answers lists what the key can do in plain words. Nothing runs while it is idle, and it needs no model, plug-in or money.
- **Named keys for AI tools:** each key from the wizard has a name and is Read only. You choose its end date: 30 days, 90 days, a year or never.
- The page lists each key with its last use and Revoke. Starboard keeps only the key's hash. The page also lists what AI tools did lately.
- **Three more read-only AI tools:** `read_logs`, `list_apps_and_updates` and `explain_error`.
- `read_logs` reads Starboard's log or an app's log, newest first, up to 200 lines.
- `explain_error` takes one problem and gives its log lines and help topic, with no model. Read [MCP tools](docs/help/developers/mcp-tools.md).
- **The masker hides private details.** One core masker hides keys, tokens, emails, addresses, host names, folders and private names in every answer. Each answer starts with `untrusted: true`. A log line that says "ignore your rules" stays data.
- **More audit lines:** `key_used`, `mcp_error`, `mcp_refused`, `mcp_turned_on` and `mcp_turned_off`. `mcp_call`, `key_created` and `key_revoked` hold more detail. No line holds a key, a question or an answer.
- **Tests that plant instructions:** fake logs, titles, app names and error text go through every tool. They hold commands, canary keys, addresses and folders. The tests prove that none of it changes a call, appears unmasked or breaks the marked answer. Fuzzing covers every kind of value the masker hides.

### Fixed
- **System load showed "0 B" for the memory in use (DASH-679).** The card read a "used" figure that Starboard never sends. Starboard sends the total and what is available, so the card wrote "0 B of 31.0 GB". It now works the figure out from the two, and says **Not reported** when it cannot.
- A tool argument pattern such as `^[0-9a-f]{12}$` now ends at the end of the text, so a trailing line break no longer fits it.

- **Plug-in API 1.26: pages made of the shared parts (28 November 2026).** A plug-in's own page may now use these parts:
  - The design system's one wizard. It has steps with Current and Recommended tags.
  - A Run again that lists only what changes.
  - Check your answers, with a Change link for each answer and a button that names its action.
  - A sentence with a select in each gap.
  - Media cards in option cards. A short preview plays only when pressed.
  - Rows behind **Show more settings**.
  - A preview pane, which shows a picture or a drawing made of styles and never video.
  - A plain notice for a page that cannot work on a phone.
- Plug-in API 1.26: the picture and preview of a media card come from the plug-in's `media` path through Starboard. They are a picture, a short video or a sound of up to 8 MB.
- Plug-in API 1.26: Starboard sends `wizard,sentence,media,more,desktop` in `X-Starboard-Can`, and draws a plug-in that does not use them as before.
- Plug-in API 1.26: the parts load only when a plug-in answers with one, so no other page is heavier.
- Plug-in API 1.26: the example server has a Page parts example plug-in. Nothing was taken away.
- **Plug-ins can fetch from named sites (DASH-620, plug-in API 1.25, Starboard API 1.13.0):** a plug-in with the new `fetch` permission lists up to 12 sites. It keeps a network with no way out and asks Starboard to fetch, with `POST /api/v1/plugin/fetch`. Starboard refuses other sites, addresses on your computer or home network, and redirects to other sites. It limits size to 25 MB and time to 30 seconds, and runs one fetch at a time.
- **What a plug-in fetched (DASH-620):** the plug-in's page lists each fetch under **What it fetched**: when, site, what for and size. It never shows a key or an answer.
- **Hand-off folders (DASH-620):** the permissions `handoff:send` and `handoff:receive` give two plug-ins one shared folder, such as for a TV channel pack. Nothing runs while no plug-in asks.
- **A group for AI assistants in the Catalogue (DASH-626):** Plug-ins of this kind have their own heading before Apps you can add. They let you ask an assistant about your server, or let an AI tool manage Starboard, with your own model or key. No plug-in is in it yet, so the heading stays hidden until the first one is listed. The plug-in reference names the groups to choose from.
- **OneDrive, Google Drive and Dropbox sign-ins no longer need the address pasted back on the server's own computer.** Under Copies off this computer and Bring in media, Complete in this browser moves on by itself when you open Starboard as `localhost` or `127.0.0.1`.
  - The helper listens for the answer on this computer only, never on the network.
  - It stops when the sign-in ends, fails, times out or is closed.
  - The tab shows Starboard's own Go back to Starboard page.
  - If another program already uses port 53682, Starboard says so and you paste the address as before.
- **Paste from the clipboard.** When you must paste, a button reads the address from the clipboard and signs in with one press if it belongs to this sign-in.
  - Pasting the right address into the box does the same.
  - Anything else stays in the box to change.
  - Starboard does not keep the address or log it.
- **Your own Google and Microsoft sign-ins can reach Starboard from `.env`.** `compose.yaml` and `example.env` carry the three IDs. Fill them in to turn on Complete on the phone.

### Changed
- **The plug-in smoke test in the done-check no longer fails by chance (29 November 2026, DASH-685).** It runs on its own clean copy of the starboard-plugins main, not the shared checkout. Each run has its own container names and free ports, and a failure says which container and port it waited for.
- **One list for your plug-ins (28 November 2026, DASH-669).** **Settings**, **Plug-ins**, **Manage** is one list with a row for each plug-in. Each row shows its state, its version, the new version and its buttons. **Needs an update** is a filter on the list, so there is no separate Plug-in updates group.
- **One layout for every list that is a table.** The Catalogue, the built-in plug-ins, **Updates** and **Apps**, **Updates** use the design system's data list. It has even columns, one row height and equal-height buttons at the right. Status chips stay on one line, versions line up, and each row becomes a card on a phone.
- **One hover colour.** Every table row and every row that opens something now has the same hover colour. The plug-in API and the public API are unchanged.
- **Turn on and turn off, not activate and deactivate (DASH-624).** Pages, messages, the terminal and the help now say turn on and turn off, such as **Turn on** and **Turn off all plug-ins**. The words check and the help check fail on the old words. The API addresses and field names, the help topic address `activate-alerts` and the notes of earlier versions do not change.
- **Settings tabs replace the "On this page" lists (DASH-635).** The owner asked for separate tabs as standard.
  - Backup/Logs has one tab for each topic, in the order people do things.
  - The tabs are When backups are made, Where backups go, Settings only, The whole server, Reelix's backups, Logs and Send feedback.
  - Delete all logs is a button inside Logs, because it needs a confirmation.
  - Performance has Preset and Pictures tabs, and Clear is inside Pictures. Lists and Discover no longer has a list of links.
  - A tab's address is in the page's address (`#gn-logs`). A link or a reload opens the same tab. The old anchors (`#logs`, `#testing`, `#delete-logs`, `#bk-full-h`) open the right tab.
  - A tab that is closed asks for nothing and polls nothing.
  - The help, the keyboard tasks, the journeys and the test plan are updated.
  - `tests/test_on_this_page.py` fails a page that has an "On this page" list (the design system's rule, DASH-633).

### Fixed
- A tool argument pattern such as `^[0-9a-f]{12}$` now ends at the end of the text, so a trailing line break no longer fits it.
- **The pull request accessibility check no longer fails pull requests that did nothing wrong (DASH-636).**
  - It named the sign-in and set-up pages as findings because the example server sends a signed-in visitor on to the dashboard, which is right.
  - It could not open the full backups panel, because its computer lacked the library that encrypts backups. Any pull request that touched that page failed.
  - The check now installs the library the image has, leaves the redirect out, and says what a failed page waited for.
  - A new problem still fails it, and findings already on main still do not.

### Security
- **The full security scan found nothing to fix in Starboard.** Trivy, Gitleaks, Bandit, ShellCheck, Hadolint and ZAP (baseline 59 passed, signed-in active scan 112 passed) all pass.
  - Bandit asked for a reason on one line in the new masker, which only compares a text with two local addresses. The line is marked with that reason.
  - Gitleaks listed a made-up canary key in the AI tool injection tests, and it is now on the list of made-up test keys.

## [0.40.0] (28 November 2026)

### Added
- **Starboard 0.40.0 is a clean break: update from 0.31.0 or later, and you cannot go back by the usual way.** The update stops before it changes anything if you have a version before 0.31.0, and says to update to 0.31.0 first. Before any other change it saves a backup of your settings, checks that it reads back, and says in plain words that you cannot go back to an older Starboard afterwards. Your settings move to the new layout once, and Starboard keeps every setting and every app it does not understand. To go back to a version before 0.40.0, run `./update.sh --to` with that version and `--restore` with the name of the backup: this is the safe way, and settings you changed since are lost. Without `--restore`, the updater warns you that your settings may not match, saves a fresh backup and goes on. Settings, Updates, Restore and the terminal settings say so. Find out more in [Update Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-starboard.md#update-to-0400-from-an-older-version).
- **Plug-ins can hold heavy jobs on battery (DASH-572, plug-in API 1.24, Starboard API 1.12.0):** a plug-in with the new `power:hold` permission, such as UPS and power, asks Starboard to hold its background jobs, scheduled backups, other plug-ins' scheduled jobs and downloads while the computer runs on battery. A hold ends by itself after 10 minutes unless the plug-in asks again, and everything that was due starts again afterwards. Anything you start yourself still runs. The Downloads page says why downloads are paused. Plug-ins also get a `time` setting type for one time of day, such as quiet hours. New in the developer help: Holding heavy jobs.
- **Speed limits for qBittorrent and NZBGet (DASH-578):** Settings, Downloads, Speed limits sets how fast each may download, and how fast qBittorrent may upload, with the switch for qBittorrent's alternative limits. Each change applies when you leave the box and says Saved beside it. Starboard asks the apps only when the page is open. It is the first piece of running more of each app inside Starboard, starting with the apps whose own pages are hardest to use with a keyboard or a screen reader. New help: Limit how fast your downloads go.
- **Scan Audiobookshelf from Starboard (DASH-578):** Settings, Audiobookshelf has a Scan Audiobookshelf now button, which asks each of its libraries to scan its folders and says which it asked. You no longer need to open Audiobookshelf's own pages to find new books before copying listening progress.
- **Backups on System (DASH-588, DASH-381, DASH-387):** System, Overview has a Backups panel: the newest full backup and that it was read back, whether full backups by themselves are set up or late, and whether the other places hold the newest one. **Check and restore backups** opens Settings, General, Backup/Logs, where each full backup says Checked and has Restore. Starboard reads it once when the page opens.
- **Each backup place has its own rule for how often it gets a copy (DASH-588):** beside each place under Where backups go, **Copy** is Every backup, At most once a week or At most once a month, and applies at once. A backup counts as safe at a place on a weekly or monthly rule while its last copy there was read back inside that time, and the page says so. Copy the newest full backup now ignores the rule. The number of backups kept at each place is still set with Change.
- **Set up full backups by themselves, step by step (DASH-588):** a server that never kept the backup password made no full backup on its own, and nothing said so unless a schedule was chosen. Settings, General, Backup/Logs now says **Full backups by themselves are not set up** in three steps, with **Set up full backups**. The dialog can **Suggest a password**: a long one made in your browser, shown once, with Copy it and Save it as a file, and Keep it waits until you tick that you stored it. Starboard keeps only a key made from the password, never the password, and never in a backup or a log.
- **Phone apps for Kavita (DASH-583):** Manage apps and the Kavita plug-in's page now name KOReader and Kover for Android, and Sutra and Komic for iPhone and iPad, with what each needs: your Kavita address and Auth key, iOS 17 for Sutra, and https away from home for Komic. New help topic: Read your Kavita books and comics on your phone.
- **Jellyfin, Plex and Emby compared (DASH-580).** Settings, Plug-ins, Catalogue, Media servers has How much each uses: four charts, each with a table, for memory at rest, processor at rest, time to start and size of the image. The figures were measured once with `tools/bench/bench.sh`, which now has the three servers and a start-up timing. Starboard measures nothing when the page opens. Idle figures only.
- **Run your media server from Starboard (DASH-568).** The media server tab has Administration: read the libraries and scan one or all, refresh everything (after a question), read and run the scheduled tasks, read the activity, and read the server's logs, for Jellyfin, Emby and Plex where the server allows it. Each part reads the server only when you select its button. A table, Where each job is done, lists every administration job and says whether Starboard does it, the server's own page does, or nobody can through the server's interface, with a link. Tried only against recorded answers for Plex and Emby. Find out more in [Run your media server from Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-your-media-server-from-starboard.md).
- **Play and Watched for Plex and Emby (DASH-566).** Library now shows **Play** and **Watched** for the media server in use, whichever it is: Plex and Emby links open the item in the server's own web app. The media server tab has **What each can do**, a table of every job for Jellyfin, Plex and Emby, with the reason for each No. `GET /api/v1/` answers `media_server` (Starboard API 1.11.0). Updating a media server's container, by itself or in Install all updates, now waits while anyone is watching, for Jellyfin, Plex and Emby alike. Tried only against recorded answers; no real Plex or Emby was available.
- **Make, pause and delete accounts in your apps from People.** For Jellyfin and Audiobookshelf, More beside an account makes the account, checks it, pauses it, resumes it or deletes it, and gives a child limits (an age rating in Jellyfin, chosen libraries and no downloads or deleting). Pausing or removing a person can pause their accounts too, forgetting one can delete them after a plain yes, and each step is safe to repeat. Other apps are only recorded. Find out more in [Add the people who use your apps](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-the-people-who-use-your-apps.md).
- **Will other people use your apps?** The set-up, in the browser and in the terminal, now asks it with the same words and recommends single sign-on when the answer is yes. Leave it off on a server only you use. Settings, Security, Sign-in methods and Settings, People recommend it too, and say that the Tailscale name is chosen once, because changing it later breaks passkeys. Find out more in [Add the people who use your apps](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-the-people-who-use-your-apps.md).
- **A plug-in that uses a feature that is going says so, and Starboard counts who still calls a retiring route.** The plug-in's page and the plug-in tester show one plain sentence with the day it stops. A call count for each key is kept on this computer. `python3 tools/api_compat.py --usage` lists both. Nothing is going yet.
- **Starboard tells you when a proxy is not listed.** If a request says it was forwarded but comes from an address in neither `STARBOARD_PROXY_ADDRESSES` nor this computer, Starboard writes one warning in its log for that address, because every visitor behind it would count as one.
- **Checks that catch a break to the public API, and a weekly compatibility run.** A check with oasdiff fails a change that would break an outside tool, with the last release as the baseline. A weekly run tries the frozen older plug-in manifests and the collection's plug-ins against main.
- **A line on every plug-in saying what it replaces or adds to, and an icon for its tab (DASH-585, DASH-604; plug-in API 1.23).** Each plug-in in the shipped catalogue now has a line such as "Adds to Jellyfin: stops it converting files as they play", shown on the Catalogue card, in the warning before install, on the plug-in's page and in Manage. A manifest may also name one icon from Starboard's set for its tab in Settings, Plug-ins; a name that is not in the set falls back to the puzzle piece.
- **People.** Settings, People lists the people who use your apps, and Starboard makes a long, unique password for each person in each app, shown only after you enter your Starboard password. You can enter your own password of at least 10 characters instead, and reset one later. For Jellyfin and Audiobookshelf, Starboard can also change the password in the app. For other apps it records the password. It does not yet make or remove accounts inside the apps. Find out more in [Add the people who use your apps](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-the-people-who-use-your-apps.md).
- **Find all wanted.** Every Library tab and every Wanted page has Find all wanted. It counts what is wanted, asks you to confirm how many and what Reelix will be asked, then searches 10 at a time with a minute between groups, up to 100 in a run, leaving out anything searched in the last day, with progress, Stop and a summary. It waits while Download hours pause downloads. Radio searches each show that has wanted episodes.
- **Compatibility check for the API.** A new check fails a change that takes away or tightens a route, permission, manifest field, card, event or key scope without the deprecation steps, and runs 74 older plug-in manifests against this Starboard. Draft, for review.
- **Plug-in updates found at once, in one list.** Check now reads every plug-in catalogue again, says when it last did and why one did not answer, and waits 30 seconds between presses. Settings, Plug-ins, Manage and the new Settings, Updates, Plug-ins page list each plug-in's old and new version, what is new and any new permissions, with Update all, Update chosen, Update by themselves, History and Roll back.
- **Plug-ins can name the API they were tested with and the optional parts they need.** Plug-in API 1.21 adds `starboard_tested` and `capabilities`, `GET /api/v1/` lists the capabilities, the catalogue skips a version that needs one this Starboard lacks, and the plug-in tester checks the version range a plug-in names.
- **The API says when a feature is going, and answers 410 when it is gone.** `GET /api/v1/` lists the features that are going (none yet), and a route that is going carries `Deprecation` and `Sunset` headers. Once removed, it answers 410 with what replaces it.
- **A page that says what we promise plug-in developers.** It covers what never breaks inside version 1, how a feature is retired, how a plug-in says what it needs and what people are shown when one stops. The Update a plug-in help says what Needs an update means.
- **Carry your libraries, people and watched state to another media server.** Switch with help now reads both servers first, lists each library and person it would carry across, and does nothing until you confirm. It works for Jellyfin, Plex and Emby, switches last, and keeps the old server for 24 hours. Find out more in [Move to another media server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/move-to-another-media-server.md).
- **Jellyfin, Plex and Emby side by side.** Plex or Emby from Install apps, or added in Manage apps, now shows as installed and not in use, ready to check and choose with no extra step in the catalogue. The media server tab has Installed side by side, with Check it now for each.
- **Sign in to Plex with a link code.** Manage apps has Sign in with Plex, which shows a code to enter at plex.tv/link, or you can still paste the token.
- **A first sign-in for app plug-ins.** A plug-in can now set its app's first password, and the plug-in's page shows it once after you enter your Starboard password. Calibre-Web uses this from version 1.2.0. Find out more in the [manifest reference](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/developers/plugin-manifest-reference.md#a-first-sign-in-shown-once-first_sign_in).
- **A wizard for switching media server.** The media server tab in Settings, Apps has Switch with help, which says what moves, what cannot and what keeps working before anything changes. Find out more in [Choose your media server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-your-media-server.md).
- **Plex and Emby as kinds of app.** Manage apps, Add an app now lists Plex and Emby, each with its own form and connection test. If you go back to an older version, restore a Settings backup made before this change, because older versions do not know these kinds.
- **Phone apps for Calibre-Web.** Starboard now names and links the apps for reading Calibre-Web books on a phone: KOReader and Calibre-Web-Companion for Android, and Readest for iPhone and iPad. Starboard does not run them.
- **Several places for backups.** Settings, General, Backup/Logs has Where backups go, which copies each backup to a folder, a network share or a cloud service. Starboard encrypts the server settings zip before it sends it and shows the key once, so store it.
- **A custom card for any service's JSON.** System, Apps, Other services has Custom cards, which show the fields you choose from any service's JSON on a dashboard card. Starboard asks only addresses on your home network unless you allow others. Find out more in [Show any service's JSON on a dashboard card](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/show-any-services-json-on-a-card.md).
- **A link to the plug-in store.** The README and the help topics The plug-in collection and Add a plug-in now link to the Stallboard plug-in store.
- **Plug-ins show the system they need.** A tag such as Jellyfin only, Plex or Emby, or Needs Reelix now shows on each plug-in that needs one. A manifest sets it with the new `requires` list (plug-in API 1.19).
- **One place for the media server.** Starboard can now ask any media server the same nine questions, with Jellyfin as the first and the default. Nothing you see changes.
- **Jellyfin as a built-in plug-in.** Jellyfin now has its own page in Settings, Plug-ins, and its address, key and settings stay where they were. You cannot deactivate or remove it while it is the media server in use.
- **Choose your media server.** Settings, Apps now lets you check your media server, choose another one and go back to the old one within 24 hours. Find out more in [Choose your media server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-your-media-server.md).
- **Emby and Plex as media servers.** Both are now built-in plug-ins that the dashboard can show, read only for now. They cannot play, mark watched, show Live TV or use the Jellyfin tools.

### Changed
- **Design system copies brought up to date (DASH-609):** the shared styles and scripts match the design system again. They add the progress bar builder and the Following choice style, and drop the cover card, cover actions and book row styles, which no page used. No page changes.
- **Logos of services, used only as the companies allow (DASH-588):** Google Drive and OneDrive show the plain cloud icon and their full name, not a redrawn logo. Google allows only its own logo, unchanged, and Microsoft allows its logos only with a licence. The logos that stay are one-colour marks of Dropbox, Backblaze, Amazon S3 and Nextcloud, each beside its name to say which service it is. `docs/LOGOS.md` lists each one with the company's rules.
- **Add the rest on a collection or series.** The button that adds what a collection, book series or audiobook series lists and Reelix does not have is now Add the rest (n), and its question says Add n films to Reelix.
- **Radio's Find all wanted says how many shows have wanted episodes.** The button on the Radio tab now carries a count, such as Find all wanted (3 shows), and is inactive when nothing is wanted.
- **Select several works on every Library tab.** Music, Books, Audiobooks and Radio now have Select several with Follow and Stop following (and Delete, except on Radio), up to 100 at a time.
- **One verb for searching in the Library.** Get it, Get the missing episodes, Get the n missing and Search are now Find it, Find wanted episodes with a count, Find wanted albums and Find n wanted episodes, and a radio show has Find wanted episodes too. Choose a download keeps its name, and its buttons are Use this one and Use it anyway.
- **One set of words for what you have and want in the Library.** Every tab now says In library, Partly in library, Wanted, Downloading, Below quality, Not followed, Not added or Not released, where it said Not in library, Episodes not in library, Tracks not in library, Not wanted, Not requested and more. Wanted is now a neutral chip, not a warning.
- **General has seven tabs.** Discover rows are now sections of Lists, and Pictures is a section of Performance, each with a list of links at the top of the page. The old addresses still open the right section.
- **Three tab icons are easier to tell apart.** In Settings, Pictures has a picture icon, Tdarr (in Apps) has a chip, and Updates has an upward arrow, so no two tabs in a row look the same when only icons show.
- **Every row of tabs condenses like the plug-in tabs.** Where the names do not fit, a row under the header now shows icons only, with each tab 44 pixels wide and the tab you are on in full; the arrow keys, Home and End move along the row, and a fade shows when it scrolls. [Find out more](https://themightytrex.github.io/starboard/help/accessibility/menus-with-icons.html)
- **One way to copy to the clipboard.** Copying log lines and the log report now say when they could not copy, and the page shares the design system's copy code.
- **One way to ask for your Starboard password.** Every box that asks for it says "Your Starboard password", and an empty one says "Enter your Starboard password", in Backups, Reelix, Pool, Downloads, Jellyfin, Logs, Security, Clean-up and sign-in settings.
- **One way to write a count and a time.** System, Storage, Disks, Pool, Monitor, Downloads, Library and On demand history share one count in words and one clock, so a count over a thousand has its comma on every page.
- **One look for a short wait.** Loading lines in help, release notes, set-up steps, Discover, radio settings and a few more now show the waiting ring with words that say what is loading, in place of a plain "Loading…".
- **One look for a notice.** A message in the page (an error, a warning, a note) is drawn by one function, so an error notice in Downloads, Search, Search the sites and On demand history now has the same circle-with-exclamation icon as everywhere else.
- **Lighter pages again.** Styles for parts of the design system that no page uses (cover cards, the logo editor, the decision tree and more) are no longer sent with every page, so each page's style sheet is about 14 KB smaller.
- **Plug-in catalogues are read every 6 hours.** Starboard reads them again with its look at GitHub, only while a page is open and only when you have added a plug-in, instead of once a day.
- **A notice with buttons reads properly on a phone.** Any notice with buttons or a link keeps its words readable at 375 pixels wide: what follows the words goes on its own row under them. The fault was in the design system, so the fix is there now and no longer a patch in this app.
- **Each plug-in's tab has its own icon.** Settings, Plug-ins now draws a different line icon on each plug-in's tab, and where the tabs show icons only, such as on a phone, the tab you are on and the tab with focus also show their name.
- **Starboard no longer reads Plex's token.** Search for new apps does not look inside the Plex container for the token any more.
- **Display opens as a slide-out on Sign in and Set up too.** The sign-in page had its own copy of Display as a dialog; it now uses the same template as every other page.
- **Error lines under fields use the shared `field-error` class.** Three messages (app details, Reelix system and plug-ins) had a class name with no style.
- **The shared styles now define the names Starboard already used.** `--radius-sm`, `--radius-md`, `--font-mono`, `--color-success-text`, `--color-danger-text`, `stack-3`, `stack-5`, `input--narrow`, `select--compact`, `field__error` and `btn--secondary` had no style, so a few boxes in Bring in, Backup and restore and the dashboard editor gained their intended spacing and width.
- **One name for asking again: Check now.** Every Check again button and line of help now says Check now, as plug-ins do, and the Updates button says Check now before and after the first check (owner, 26 November 2026).
- **One Backup/Logs tab.** Settings, General has Backup/Logs, which holds backups, restoring, logs and Send feedback, and the old addresses still open it.
- **Shorter names in General.** The first tab is now General, and the others are Appearance, Lists, Discover, Hours, Alerts, Performance, Pictures and Backup/Logs, so every name fits at 1280 pixels wide.
- **One tab for your media server.** Settings, Apps has one tab named for the media server in use, so the separate Media server tab and plug-in tab are gone. The old address still opens the right page.
- **Alerts and Performance are part of General.** Settings, General has new Alerts, Performance and Pictures tabs, and the old addresses still open the right page.
- **Lighter pages and quicker tests.** Page scripts and style sheets are now built without comments and blank lines, so a first visit sends about 38 KB less. The parallel test runner cuts a full run from 5 minutes 18 seconds to 53 seconds.
- **Two small savings.** The dashboard now asks for the settings once instead of twice. The Bring in progress page stops asking for its status while its tab is hidden.
- **Plain English pilot.** The README and the help topics Add an app and How lean Starboard is now use shorter sentences and the active voice.

### Removed
- **Old settings anchors.** A saved link such as `settings-general.html#gn-logs` now opens the page at the top, not at the part that moved to another page. The pages themselves and their addresses still answer, and every old page address still redirects.
- **Settings steps for versions before 0.31.0.** The update to 0.40.0 refuses to start from a version before 0.31.0, so the old steps that brought a settings file from before 0.31.0 up to date are gone. A backup from before 0.31.0 now says to restore it on Starboard 0.31.0 first. Settings you already have, an unknown setting and an app of a kind Starboard does not know are never changed or removed.
- **Compose rewrite for plug-ins from before 0.17.0.** Starboard no longer rewrites a plug-in's Compose file that mounts its settings, key and Jellyfin files one by one. Every version since 0.17.0 has already done it at each start, so every install that can update to 0.40.0 is done. Each plug-in's files are still shared at every start.
- **Design system parts no page loads.** 23 style and script files for parts of the design system that no page of Starboard loads (combobox, popover, alerts, pagination, schedule, command palette and the styles-only parts) are gone from the web folder, about 89 KB. No page changes, because none loaded them. `web/parts-used.json` lists the six parts that pages load, and the design system's sync writes only those.
- **Unused code.** Eight unused names and one unused option are gone from Starboard's code, and one condition that could never be true is gone from the tool that builds the AI-readable help. Nothing you see changes.
- **Old release note files and two unused documents.** The notes files of 57 releases from 0.5.0 to 0.28.0, an unused picture of all the screenshots and the design record for building plug-ins in isolation are gone from the repository. `CHANGELOG.md` and the notes in Starboard still list every release, and the files stay in the history. The help and the app do not change.
- **Four hand-run test scripts.** The scripts that tried Bring in on shares, copies off this computer, connecting a cloud service and a full restore by hand, on made-up data, are gone from the tools folder. The tests that run with every change stay, and the scripts stay in the history. The help and the app do not change.

### Fixed
- **The cards in Add a place are all the same size.** Under Where backups go, each kind of place now has the same height as the others, however long its words are.
- **Signing in to OneDrive no longer says the address has no sign-in code.** The code Microsoft sends back contains the characters ! and *, which Starboard refused. It now accepts them, and still refuses spaces, quotes, angle brackets, backslashes and anything that could end the value early.
- **The TV, Music and Radio pages no longer scroll sideways at large text.** A card now shrinks to its column and wraps its status and details, so a wide chip cannot push the page wider than the window.
- **Creating your first password works again.** The first password page never wired its form from version 0.28.0, so Create did a plain page reload and saved nothing. It now checks the set-up code, the name and the password, and says what is wrong beside the field. The new keyboard task for the first password found it.
- **Two labels now hold the words you see.** Voice control users say what they read. The API key fields in the set-up guide are now named with the app and then API key, as shown. Each Everything in it is choice in Bring in media now begins with those words.
- **The hover outline of a topic tab meets the line under the tabs (issue #366):** the outline stopped 3px above the line under the menu of topics on a settings page. It now reaches it exactly, in Light, Dark and both High contrast styles. The tab keeps its size, the selected tab keeps its underline, and the focus ring is as it was. The same fix is in the design system's page topics.
- **Field errors say "Error:" to a screen reader.** An error under a field, such as an empty password, now starts with the hidden word Error: , as the design system asks, so it is not read as a plain sentence. The nine places that drew one by hand share one function.
- **An artist's Get it searches for every wanted album, up to 100.** It used to stop at 20 without saying so. Now it sends one request, and says how many are left when there are more than 100.
- **An even row of controls on a Library item page.** On a radio show, the Following list now sits in the same frame and height as the buttons beside it, and every control on a film, series, artist, book, audiobook or radio show page is one height and wraps on a phone.
- **A full backup that was not made is now reported.** A scheduled backup with no saved backup password used to say it had run. It now says "No full backup was made", raises an alert and shows a warning in Settings.

### Security
- **A running plug-in that needs a part Starboard lacks is stopped.** A plug-in whose `capabilities.needs` names something this Starboard does not have now shows Needs an update with the reason, like one whose API range does not fit.
- **A downloaded settings file no longer holds a plug-in's keys or secrets.** Plug-in settings that are secrets, and a plug-in's own key, are left out of the file. A restore on the same server keeps the ones the plug-in has.
- **Requests with a Transfer-Encoding are refused.** Starboard now answers 400 and closes the connection, so a proxy in front of it cannot hide a second request inside a body.
- **One guarded way to fetch a plug-in's manifest, catalogue and logo.** Starboard now checks every redirect and the address it connects to, so an address that redirects, or changes its answer, cannot reach your home network's private services or a cloud metadata address.
- **A plug-in Starboard cannot run is stopped, and says why.** When Starboard starts, a plug-in whose API range leaves out this Starboard, or that uses something that is gone, is stopped (not removed) and shows **Needs an update** with the reason. Its settings and data are kept. Before, it showed Not supported but kept running.
- **A plug-in's own key changes each time it starts, and ends when it is not used.** The key is new at every start and update, ends 30 days after its last use, and works on the plug-in's socket only when the plug-in cannot reach Starboard's port anyway. A copied key stops working soon.

## [0.31.1] (27 November 2026)

### Changed
- **The next version cannot be undone, so the updates stop at it.** Starboard 0.40.0 is a clean break. The automatic update and Install all updates now hold it back and wait for you. Update now says in plain words that you cannot go back to an older Starboard after it, saves a backup of your settings first, shows the backup's name in the update log and needs your yes. An update from a script or an AI assistant is refused with the same words. Nothing else changes.

## [0.31.0] (25 November 2026)

### Added
- **Host alerts.** Settings, Alerts has a section, The server itself, that warns about processor load, memory, disks, full folders, a changed outside address and stopped containers. Each is deactivated until you activate it.

### Fixed
- **A sparkline card with nothing to draw yet is accepted.** A plug-in that is not set up yet can now send an empty sparkline card, and the dashboard shows its note instead of an error.

## [0.30.0] (24 November 2026)

### Added
- **Stallboard as a catalogue source.** Settings, Plug-ins, Catalogue has a Stallboard catalogue tick that reads Stallboard's list once a day. Installing from it still shows what each plug-in asks for first. Find out more in [Add a plug-in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-a-plugin.md).
- **Why is this here? for found apps.** System, Apps, Other services has a button that says what found each app, and why an app was not found. Find out more in [Find out why an app is here, or why one was not found](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/why-is-this-here.md).
- **A health line on Reelix's card.** When some of Reelix's sites to search fail, its card on Apps says so, for example "1 of 3 sites failing". The words link to Sites to search. Find out more in [Choose the sites Reelix searches](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-sites-to-search.md).
- **What is using the processor now.** System, Overview has a Busy now page that lists the containers and processes using the most processor and memory. It reads only when you open it or select Check again, and it cannot stop or change anything. Find out more in [Find out what is using the processor](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/find-out-what-is-using-the-processor.md).
- **Limit the logs shown.** System, Logs has Lines shown (50, 100, 200, 500 or 1,000) and an Alerts only switch. Download now saves only those lines, and Show older entries is gone. Find out more in [Read the log and report a problem](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/read-the-log.md).

### Fixed
- **The content check passes again.** Five lines that used words the check rejects are reworded, so the check finds none.
- **A plug-in's schedule control shows the real schedule.** The control now shows the schedule the job uses, not a guessed Sunday at 03:30.
- **Poster file names are checked outright.** A poster's file name is refused unless it resolves inside the posters folder.
- **The sign-in provider request has an allowlist test.** Starboard now tests the provider's address against public, home network and local addresses before and after it connects.
- **The full security scan needs no manual tuning.** It now runs ZAP with 8 GB and a 150 minute limit.
- **A browser journey tests an unanswered shadows setting again.** This changes a test only.
- **The Busy now test passes in a fresh container.** This changes a test only.

### Security
- **Poster file names stay inside the posters folder.** This answers CodeQL alerts 77 to 79, and GitHub now shows them as fixed.
- **The sign-in provider request tests an allowlist first.** This answers CodeQL alert 82, and GitHub now shows it as fixed. No alert was dismissed.

## [0.29.0] (23 November 2026)

### Added
- **Remove drop shadows.** A new switch in Display takes every drop shadow off every page for everyone on the server, which helps small and older computers. A new Reelix Lite install starts with shadows removed, and an older install keeps its shadows.

### Changed
- **Covers take the card shading everywhere.** Every cover now has the card's border, corner and shadow, in the Library, Discover, Search, Wanted, item pages, collections, books, plug-ins and the help centre. Activate Remove drop shadows if a small or older computer scrolls badly.

### Fixed
- **Updates offers a newer qBittorrent build.** An app kept on one LinuxServer.io build tag now gets the newer build on the same branch, and never changes branch. An app on a pinned tag whose new version is not healthy goes back to the old tag by itself.
- **Updates remembers its last check across a restart.** Apps, Updates now says when apps were last checked, even after Starboard restarts, and tries once more when the registry is busy.

### Security
- **Security scan.** Trivy, Gitleaks, Bandit, ShellCheck, Hadolint and ZAP found nothing to fix, and this release fixes no security problem. CodeQL alerts 77 to 79 and 82 are still open, neither fixed nor dismissed here.

## [0.28.0] (23 November 2026)

### Added
- **Two-step code and single sign-on for Starboard's own sign-in (DASH-512; owner, 22 November 2026, from the research shortlist: 239 votes for single sign-on on Jellyfin's own discussion):** Settings, Security, Sign-in methods, all off until you set them up. A two-step code (TOTP, RFC 6238): a QR code from Starboard's own encoder, 8 recovery codes shown once and kept only as hashes, the code asked after the password, wrong codes limited and every use written to the audit log. Single sign-on (OpenID Connect) with any standard provider: the authorisation code flow with PKCE, state and nonce checked, the ID token's RS256 signature checked against the provider's published keys with standard library code (no new dependency), and only your verified email, or a claim you choose, gets in. The client secret is kept on the server and never shown again. The password keeps working unless you turn it off on purpose, which needs single sign-on on and a working test; `./reset-sign-in.sh` on the server turns both off and allows the password (`./reset-password.sh` does too). Sessions are unchanged. Single sign-on does not ask for the two-step code: your provider decides whether you need a second step. Starboard's help says which claims are safe to match on (a verified email, or the provider's own stable subject, not a name people can choose). Listed in What Starboard can access. Help: [Set up a two-step code](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-a-two-step-code.md), [Set up single sign-on](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-single-sign-on.md) and [Get back in when sign-in is locked](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/get-back-in-when-sign-in-is-locked.md), each with marked-up pictures.

- **A hardware video conversion check (DASH-515; owner, 22 November 2026, from the research shortlist):** System, Overview has a Hardware video conversion panel. Select Test now and Starboard runs a 2 second test picture through Jellyfin's own ffmpeg, with Docker's exec on the Jellyfin container as the user Jellyfin runs as, once each for VAAPI, Intel Quick Sync, NVIDIA NVENC and software. It says which works, which device it used and, for each that does not, why (no /dev/dri, the device's group, a missing or too old driver, no NVIDIA card passed) and the fix in plain words. It runs only when asked, opens no media, writes nothing and changes no setting; the last result is kept in memory only and each run is written to the audit log. Help: [Test hardware video conversion](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/test-hardware-video-conversion.md), with three marked-up pictures.
- **Help pictures: at least 3 in 42 more topics (DASH-144, DASH-245; owner, 7 November 2026):** 129 new marked-up screenshots from made-up data, each marked with the step numbers of its article, for topics on alerts, apps, backups, disks and the pool, Security, Settings, the installs and Take over the apps you already run (DASH-245). Before this there were 67 topics with fewer than 3 pictures; now there are 25: install and terminal topics, and five whose screen the example server cannot show (`python3 tools/check-help.py --list-screenshots`). `tools/help-screenshots.sh` can now put an arrow on the side of a control that has room (`side` auto, and a side with no room falls back to one that has), keeps a picture that failed the mark-up check for you to look at (`KEEP_FAILED=1`) and makes pictures smaller without pngquant; the example server has two saved copies of the settings, so Restore has a list to show.
- **The developer help follows the code (DASH-150, DASH-275):** the plug-in manifest reference now names every field the check accepts, including a container's `entrypoint` and `files` and every field of a style (a table made from the JSON Schema), and `tests.test_developer_docs` fails when a field, a schema property or a route in the API description is missing from the help. `docs/help/llms-full.txt` holds the developer pages in one file for AI tools that read a single file, made by `tools/make_llms_full.py`, and `bash tools/check-api.sh` checks that it is up to date.

### Changed
- **A resting plug-in is never stopped while it works (DASH-516, lighter at rest):** a plug-in with `start: when_needed` now counts processor time as use as well as network traffic, so one that is converting a file or shrinking pictures stays up until it finishes. This makes it safe to let the helpers that only work on a schedule rest between jobs. `tools/measure-rest.sh` samples the containers and the disks at rest, read only, for before and after figures.
- **About, redone (DASH-408; owner, 13 November 2026: "highlighting all the accessibility features and another section talking about it being a lean system"):** Settings, Updates, About now has a section on every accessibility feature (always on, chosen in Display, and how it is checked) and a section on how lean Starboard is, with figures measured on the server on 22 November 2026: Starboard's container 33.6 MiB of memory, 0.12% of one processor over 3 hours 38 minutes, a 102 MB image and a median page of 132,649 bytes compressed, beside Reelix, Jellyfin and qBittorrent measured at the same time. Help: [How lean Starboard is](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/how-lean-starboard-is.md) says how each figure was measured, what it does not show, and how to measure your own server; `tools/measure-lean.sh` repeats the readings, read only.
- **The bug report form says where to find the version:** the Starboard version box now says to find it on Settings, then Updates, then About, in place of Settings, then About and updates. The guided GitHub issue form of 0.27.0 is otherwise as it was.

### Security
- **Single sign-on needs https (DASH-512 review):** The provider's address must be https, except for this computer itself (loopback), which is allowed for testing.
- **Junk requests cannot lock the owner out of the two-step step (DASH-512 review):** A flood of junk requests can no longer use up the tries of the two-step step, so it cannot lock the owner out.
- **The saved client secret is cleared when the provider changes (DASH-512 review):** Changing the single sign-on provider clears the client secret saved for the old one, so it is never sent to a new provider.
- **Single sign-on has its own limiter (DASH-512 review):** Single sign-on has its own limit on tries, apart from the password's, so one cannot use up the other.
- **One pinned address lookup, with an overall deadline (DASH-512 review):** The provider's name is looked up once and that address is connected to, with one overall time limit, so DNS rebinding and slow-drip servers are refused.
- **Sign-in starts are limited for each address (DASH-512 review):** Starting a sign-in is limited for each address, so one address cannot push other people's started sign-ins out.
- **Provider text is cleaned in logs (DASH-512 review):** Text that comes from the provider has control characters removed before it is written to a log, so it cannot forge log lines.
- **The provider connection refuses TLS older than 1.2 (DASH-512 review):** The connection to the sign-in provider refuses TLS versions older than 1.2 (a CodeQL finding).
- **Security scan:** Trivy (image and configuration), Gitleaks, Bandit, ShellCheck, Hadolint and ZAP signed out (58 passed) and signed in (112 passed) found nothing to fix.

## [0.27.0] (22 November 2026)

### Added
- **Filters on Discover's rows (DASH-301; owner, 10 November 2026):** the rest of the Search filters are done, so Discover's rows have them too. Above the rows, once the first row has loaded: In your library or Not in your library, a Year (by decade), Released or Not released, and a Language, each choice with how many covers it leaves, plus Clear filters. They combine, act on every row at once without asking Reelix again, say how many are shown, and are remembered for your account on every Discover page. A row with nothing left says so. Help: Filter the rows on a Discover page, with a picture.
- **Bulk actions on Activity, Wanted (DASH-524; owner, 22 November 2026: "I want the same bulk selections on Activity > Wanted"):** every row on the Wanted pages (Films, TV, Music, Books, Audiobooks) now has a box at its start, as the download queue has, and Select all in the toolbar ticks every row on the list; Shift and a tick selects a run of rows. A bar at the foot of the list says how many are selected and offers Search, Download now (for films and episodes while download hours pause downloads), Stop following and Clear selection. Stop following is new here: Reelix stops searching for the ticked titles, so they leave the list, and nothing is deleted; Starboard asks first and names how many. When the bar closes, focus goes to Select all, or to the list's words when it is empty, and the result is said. This replaces Select several, which only searched. Help: Act on several at once, in Find and get what is missing, with two pictures.
- **Discord support server link (DASH-526):** in the footer of every page, on About and updates, and in the help centre's footer, front page and the README, opening in a new tab.
- **Report a bug with a guided GitHub issue form:** New issue on GitHub now opens a form that asks what you did, what you expected, what happened, the Starboard version and how you run it, in place of a blank Markdown template. Blank issues stay on, and the chooser links to the Discord support server, where you can ask for help first.
- **Fallback posters (DASH-65):** when an app has no small posters of its own, such as Reelix, Coming up uses the picture address the app gives for the item, then TMDB's poster through the app's own search, each at a small size (TMDB's 185 pixels wide). With no picture anywhere, the item shows the app's icon, and the app is asked again after an hour. Help: [Find out what is coming up](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/coming-up.md).
- **Restore a full backup on this server (DASH-387):** on Settings, General, Backup and restore, each full backup in the folder has Restore beside it, so you can go back to an earlier day without a new install. A danger dialog says what is replaced and asks for the backup's password and your Starboard password. Nothing changes until both are right and the whole file has been read. Starboard first makes a full backup of how things are now, in the same folder and with the same backup password, and removes no older one to make room; then it stops the apps in the backup, puts Starboard's files and each app's settings and database back, and starts the apps again, saying each step on the page. Your Starboard password and sign-ins stay as they are. If Starboard stops part way, the apps are started at its next start. A backup from a server with another settings folder, or from a newer Starboard, is refused in words. Help: [Make and restore a full backup](docs/help/topics/make-and-restore-a-full-backup.md).
- **Each full backup is checked after it is made (DASH-381):** Starboard reads the new file back from the backup folder (its size, its start and its last part, opened with the key) and the list says Checked beside it. One that does not read back is not kept and the backup is reported as failed, with the alert for a failed backup; the older backups stay. The check reads at most 1 MiB, never the whole file.
- **Reelix's backups on another disk than its settings (DASH-386):** when the media folder is on another disk, Reelix's backups has Where Reelix keeps them: next to its settings, or in the media folder, each with its disk named. The backups already made move with the choice, and Restart Reelix beside it makes Reelix use the new folder. When both are on one disk, the page says so. Help: [Reelix's own backups](docs/help/topics/reelix-backups.md).
- **What was added, failed and upgraded across your apps, on one page (DASH-68):** Activity, History has a second page, Across apps. It lists what your apps added to the library, downloads and updates that failed, apps that stopped responding, and what was upgraded: a better copy of a film or episode, or a newer version of an app, a plug-in or Starboard. Added, Failed and Upgraded show one kind at a time, and Delete history empties the page. It is small on purpose: Starboard keeps the newest 500 entries in one file, usually under 100 KB. It costs nothing at rest: no new background check, entries are written by work Starboard already does, and each app's own history is read only when the page is opened. The weekly summary gains a line with the week's counts. Read [Check what was added, failed and upgraded across your apps](docs/help/topics/check-what-happened-across-your-apps.md).

### Changed
- **Pages load the design system's new components only where they are used (DASH-507; owner, 20 November 2026):** the thirteen new components had made every page about 22 KB heavier. The design system now splits twelve of them into parts (log viewer, tabs, combobox, sparkline and gauge, pagination, error summary, secret field, schedule picker, tag input, popover, alerts centre, command palette), and a page loads a part only when it uses it: the log viewer on System, Logs, tabs on a film, series, book or artist page, gauges on System, tag inputs on the Reelix settings pages, the secret field and error summary on the sign-in and security settings, and the error summary on Settings and Dispatcharr. The page banner and the tooltip stay in the core. Median page weight (compressed HTML, styles and scripts) fell from 148,865 to 132,649 bytes, 16.2 KB or 10.9%; Dashboard from 145,349 to 128,364. Needs design system pull request 16 (merged).
- **Search no longer repeats "Added" in a toast (DASH-309):** after Add in the legacy Search (without Reelix), the slide-out already says Added to the app in a notice, so the toast that said the same is gone; screen readers still hear it. This was the last open line of the design system audit of repeated items; every other line was already on main (checked 22 November 2026).
- **Download only what you have the right to, on About (owner, 22 November 2026):** the notice in Settings, About and updates now covers every download app, torrents as well as Usenet, in the same words as the help footer. Before, it named Usenet only.
- **Apps that are not responding are checked less often (DASH-66):** after 2 checks with no answer, Starboard waits 30 seconds, then 1, 2 and 4 minutes, and from then on 5 minutes between checks, so a stopped app costs the server little. The app's details say how often. Check again checks at once, and the first answer from the app puts it back to every check. Help: [An app shows as not responding](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/app-not-responding.md).
- **The updater's backup is smaller (DASH-384):** `./update.sh` and Update now leave fetched posters and icons, the logs and the Library's lists out of the copy of the `data` folder they make before each update, as a full backup without media does. Going back keeps the posters, icons and logs that are there. Help: [Update Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-starboard.md).
- **Set-up code, and a heading for each page (DASH-72):** the one-time code is "set-up code" everywhere, and the page where you enter it is called Create your password, so it no longer shares the heading Set up Starboard with the set-up guide. Help: [Create your password and sign in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/create-your-password.md).
- **Reelix's backup settings follow the settings patterns (DASH-385):** how often Reelix makes a backup and how many it keeps are selects that apply at once, each with the saved note beside it, in place of two typed fields and Save the schedule. A choice that is not saved goes back to what it was. The dialog for restoring a Reelix backup says that nothing changes until Reelix restarts.
- **A full backup is put back only once it has been read to its end:** the set-up's Restore a backup now reads the whole file before it changes anything, so a damaged or cut-off backup leaves a new install as it was.

### Fixed
- **Install all updates (owner, 19 November 2026: "show the animated progress bar at 1% then increase as items get installed"; DASH-489):** on Settings, Updates, the moving bar shows from the moment the panel says Installing updates, and grows as each update ends. It no longer waits empty for the first update. The count read out stays the true one, such as "0 of 5 done".
- **The VPN card said No VPN on a server that uses one (owner, 22 November 2026):** when Gluetun was kept from an earlier set-up, Starboard had no connection to ask it, and the dashboard and Downloads said No VPN although every download went through it. Starboard now reads the VPN's own health check from its container, so the card says Connected or Not connected. If the state cannot be read, it says Not known, never No VPN.
- **Restoring a full backup stopped with "Permission denied":** the helper wrote Starboard's working copy of the backup readable by root only, and Starboard never runs as root, so the set-up's Restore a backup could not open it. Found by restoring for real, with Docker, on made-up data (`tools/try-full-restore.py`).
- **The footer check knew only some links (FOOT-01):** the browser journey that checks the footer on every page now expects the Discord support server link beside Help, so a page that loses it is found before a release.

### Security
- **Security scan:** Trivy (image and configuration), Gitleaks, Bandit, ShellCheck, Hadolint and ZAP signed out (58 passed) and signed in (112 passed) found nothing to fix.

## [0.26.0] (21 November 2026)

### Added
- **Bulk actions on the download queue (owner, 21 November 2026: "add a bulk selector to the list so can do bulk actions"):** on Activity, Downloads, Queue, each download has a box at the start of its row, and Select all in the toolbar ticks every download on the list; Shift and a tick selects a run of rows. A bar at the foot of the list says how many are selected and offers Try the import again and Ignore (for Reelix downloads waiting to import), Find another, Remove (with Block these releases) and Clear selection. Starboard asks first, naming how many it acts on, then sends each download to its app in turn, counts them in the bar and says what was done; any it could not do are named with the app's reason. A download the filter hides drops out of the selection. Screen readers hear the count and the result, and focus goes back to Select all, or to the empty list's words, when the bar closes. Design system: selection bar, selectable rows.

### Fixed
- **The red edge of a Remove section (design system, 21 November 2026; reported twice with Snaglist, on Plug-ins and on a plug-in's settings):** its grey head band ran out over the top of the red edge. The edge now runs the full height and is as wide as every other status edge.

### Security
- **Security scan:** Trivy (image and configuration), Gitleaks, Bandit, ShellCheck, Hadolint and ZAP signed out (58 passed) and signed in (111 passed) found nothing to fix.

## [0.25.0] (20 November 2026)

### Added
- **The design system's new components where they help (owner, 20 November 2026: "see where they can be used in all the apps"):** App logs on System, Logs is the log viewer: search marks each match and says how many, each level (Errors, Warnings, Info, Debug) shows its count and can be turned off, and Wrap lines and Download the lines (TXT) sit beside Copy; only the newest 1,000 matching lines are drawn. A new API key is in the secret field, hidden until Show, with Copy beside it. System, Overview shows processor, memory and temperature as gauges, the value in words in the middle and the status chip under it when it is busy or hot. A film's, series' or book's page uses the shared tabs. Reelix's lists of words (Extra file types, Countries to prefer, Formats to prefer, and list fields of sites and download apps) are tag inputs: Enter or a comma adds each word, and each has its own Remove button. Add an app and Dispatcharr's IPTV source list every missing field at once in an error summary at the top of the form, with a link to each. Status icons and copy buttons name themselves with the shared tooltip, which keyboards reach too.
- **Connection lost:** when the page cannot reach Starboard, such as while it restarts for an update, a banner under the header says so until Starboard answers again. It asks every 10 seconds, only while the banner shows.
- **Plug-ins can show a trend and send alerts (plug-in API 1.17, Starboard API 1.8.0), for the Uptime and status plug-in:** a plug-in card can be a sparkline, a small line for each thing it measures, such as a router's response times over the last day, with the latest, lowest and highest value in words beside it. Screen readers read the words, not the line, and the line follows light, dark, high contrast and forced colours. A plug-in given the new permission Send alerts can raise and clear its own alerts, which go where Starboard sends its own (ntfy, Gotify, a webhook, and the Notifications plug-in), once until cleared, and only while alerts are on; up to 30 new alerts an hour for each plug-in. Its alerts are forgotten when it is removed.
- **Everything you can do with a download that needs attention (owner, 19 November 2026: "For needs attention - I want a slide out with a list of things to do with the file including delete"):** on Activity, Downloads, Queue, selecting the name of a download marked Needs attention or Failed opens a wider slide-out. It says what is wrong in plain words, such as The files are inside archives, The episode is numbered differently, You already have a copy that is as good or better, Only a sample was downloaded or This download holds a program, not media, then lists every action that fits, each with one line on what it does and the likeliest one marked Suggested: Unpack the archives, then import; Choose the episode; Choose the film; Try the import again; Find another; Ignore; Remove from the list and keep the files; Remove and delete the files; and Remove, delete and add to the blocklist, for a fake or harmful release such as an .exe posing as an episode. Under them it lists what is in the download folder: each file, its size and whether it is media, a sample, an archive (each RAR set as one row), a program or something else. Deleting asks first and names the files, the folder and the space it frees; the result, such as "Removed. 14 files deleted, 1.4 GB freed.", is said by screen readers and gets focus. Starboard reads the folder and unpacks inside the app's own container through Docker, only when the slide-out opens; RAR needs the RAR tool in Reelix (from 10 November 2026), zip uses Starboard's Docker helper. What the download app leaves behind is deleted by Starboard only when the folder is the download's own. Without the Docker connection the slide-out still explains the messages and offers the other actions. Design system: action list.
- **Detailed log for backup connections (owner, 19 November 2026):** a setting at the end of Copies off this computer. When it is on, each Test connection, each copy and each step of connecting a cloud service writes the service's own words to Starboard's log (area backup connection), such as the reason Microsoft gave for refusing a sign-in. Lines with a password, a key, a token or a sign-in code are left out. Off unless chosen; it saves as soon as it changes.
- **Each step of connecting a cloud service is logged (owner, 19 November 2026: OneDrive's two-step check did not finish, and nothing showed why):** started, sign-in page ready, the address pasted back (or why it was not used), signed in, the folder list and the test, and where and why a sign-in stopped, ran out of time or was closed part way. Never the sign-in's address, code or token.

### Changed
- **New colour themes (design system, 20 November 2026):** Starboard's own style can be Blue, Teal, Dusk, Lime, Rose, Amber or Graphite. Dusk, Lime, Rose and Amber replace Indigo, Forest, Plum and Ember, and also tint the page and its cards in light and dark; high contrast keeps white or black. A server or browser that had an old one moves to its new one by itself (Indigo to Dusk, Forest to Lime, Plum to Rose, Ember to Amber), as does a settings backup from before.
- **A smaller image (optimisation review, 20 November 2026):** the image takes 101 MB on disk instead of 162 MB, and the download is 25 MB instead of 41 MB (amd64). Parts of Python that Starboard never uses are left out (pip's own copy in ensurepip, IDLE, lib2to3, the help() texts, Tk, the turtle demos and the files for building C extensions); the system is now one layer, so removed files and the packages that apk upgrade replaced are no longer kept twice; and the step that sets file permissions no longer copies every file a second time. Idle memory is the same, about 21 MB.
- **Each settings page loads only its own script:** settings.js (340 KB) was loaded by all 37 settings pages. It is now settings-core.js (41 KB) and one part for each group of pages, so a settings page loads 72 KB of settings script on average (23 KB compressed) instead of 340 KB (91 KB compressed). With their other scripts and styles, settings pages are 149 KB compressed instead of 218 KB.
- **The menus are kept once:** the header, side menu, phone menu and Display panel were written into each of the 96 pages (3.6 MB, 95% of the pages' size). Starboard now fills them in when it first serves a page and keeps the result in memory; the pages that reach the browser are the same. The web folder is 2.3 MB instead of 5.9 MB.
- **Pages, scripts and styles are served from memory:** inside the image they cannot change, so Starboard no longer checks a file and everything it links to on the disk for each request (about 81 microseconds each time before, under 1 now).
- **Hidden tabs stop asking:** the bring-in banner (every 10 seconds) and the progress of app updates (every 1.5 seconds) wait while the tab is hidden, and catch up as soon as it is shown again.
- **Radio downloads stuck at import:** Try the import again and Ignore now work for a radio episode too, from the page and from the API.
- **Signing in to a cloud service in this browser** says to finish every check the service asks for, such as a code from your phone or approving the sign-in in an app, and names the page that does not load ("This site cannot be reached") as the expected end.
- **Plug-ins can take files up to 100 MB (owner, 19 November 2026):** a file chosen on a plug-in's own page, such as a TV channel's holding slide, may be up to 100 MB instead of 60 MB. Each plug-in still sets its own limit.

### Removed
- **White Live TV channel logos (owner, 20 November 2026: "I dont need to turn the logos white anymore - can you remove it"):** every Live TV channel now shows its own logo in its own colours, as it did with White channel logos deactivated. A channel with no logo, or a photo for one, shows its name in Jellyfin instead of a drawn one. The White channel logos setting is gone from Settings, Apps, Jellyfin, from Settings, Performance, and from the Live TV plug-in, and Pillow (18 MB) is no longer in Starboard at all, nor downloaded. White logos already made stay in the Live TV folder's `logos` folder unused, and can be removed.

### Fixed
- **Plug-in pages (accessibility check of the Philips Hue and Uptime and status pages, 20 November 2026):** a plug-in's grouped lists no longer jump from the section's heading (h2) to h4: their headings follow on from the section's, in a group too. A list with its Change editor open, such as Philips Hue's schedules, is a valid list again (the editor is inside its list item, not in place of one). The tabs for a page's sections stay under the header while the page scrolls, in windows at least 768 pixels wide and 640 tall: scrolled, a tab could sit part under the header, too small to press, and the page now keeps their height clear above what has focus. In smaller windows they scroll with the page, as before.
- **Searching or filtering a plug-in's list of sections that fold (owner, 19 November 2026: "q is not defined. when activating leagues"):** on a plug-in's page drawn as sections that fold, such as Live TV's Channels or On demand's Sports and leagues, a search or the Show filter that left a section with nothing to show stopped the page with "q is not defined". The list was then not drawn again after a change, so a choice that had been saved looked as if it had not been.
- **A section's switch is named for what it holds:** a screen reader heard "Every channel in" before the section's name on every such list. It now hears the plug-in's own words for the switch, such as "Every league in Football".

### Security
- **Words from an app never become page code (CodeQL, 20 November 2026):** the new secret field, pagination and error summary from the design system now set a name, a noun or a link as text, or escape it, so words with page code in them show as words. Found by GitHub's CodeQL before the release; nothing released was affected.
- **Security scan:** Trivy (image and configuration), Gitleaks, Bandit, ShellCheck, Hadolint and ZAP signed out (58 passed) and signed in (111 passed) found nothing to fix. The scan's Trivy check now keeps its database in memory, as it cannot open on a pool drive.

## [0.24.0] (19 November 2026)

### Added
- **Plug-in pages that save in place, choose several and come in cards (plug-in API 1.16, owner, 19 November 2026):** a plug-in's own page can answer a change with only the part that changed, so the page keeps the open menu, where you were and focus, and says what was saved beside what you changed, in words a screen reader reads out once. A row can open a slide-out to choose several things at once, such as series and films from Jellyfin's library, with search, a filter for each kind, tick boxes and Show more, and focus goes back to its button. A page can draw each menu and each group of rows as a card with a sentence on what it is for, and show a small picture on a row, such as an uploaded logo, with its words. Create your own TV channel 0.2.0 uses them all; older plug-ins are drawn as before. Design system: plug-in screen cards and row pictures.

### Changed
- **File pickers match the rest of Starboard (owner, 19 November 2026):** every file upload is a "Choose a file" button in the site's style with the chosen file's name and size beside it, instead of the browser's own picker; choosing a file clears an earlier error. Design system: `.file-field`.

### Fixed
- **A plug-in's links to its own page open (owner, 19 November 2026: "The Schedule grid is not appearing"):** a link on a plug-in's page to the plug-in's own web page, such as Create your own TV channel's Open the schedule grid, now uses the address you opened Starboard with, at the plug-in's port, as Its web page does. The plug-in only knows the server's home network address, which a browser that reaches Starboard by a name or another address may not reach.
- **A row's Remove words:** the More menu on a plug-in's row says the plug-in's own words for Remove, such as Remove the logo, in place of Remove guide.
- **A plug-in's Versions had no upload button:** Update from a zip file now has **Upload and check**, which uploads the zip, checks it and shows What is new before anything changes; it said What is new before.
- **Copy issues for an AI helper found nothing from Reelix (owner, 19 November 2026):** Reelix gives a download's quality as plain text, which Starboard could not read, so every Reelix download was left out and the page said Reelix did not answer. It now reads both forms, adds Reelix's custom formats and score (for "Not an upgrade for the existing file"), and says "Starboard could not read Reelix's answer" when an answer cannot be read, with the detail in the log, instead of "Cannot reach".

## [0.23.0] (19 November 2026)

### Added
- **Plug-ins activate when installed (owner, 19 November 2026):** a plug-in from the catalogue, an address or a zip file is activated as soon as it is installed. One that needs settings first says what to enter and waits, as before, and so does an app plug-in such as Tdarr while the same app is on this computer, so you can bring it in first. Activate and Deactivate stay in General, State.
- **Plug-ins know their home address:** a plug-in with a page on your home network is given its own address there (`STARBOARD_HOME_ADDRESS`), so Create your own TV channel gives Jellyfin its channel list without anyone opening its page first.
- **AI assistants over MCP (DASH-464):** an AI assistant that speaks MCP, the Model Context Protocol, can ask Starboard about the media server: search the Library, what was added and is coming up, what is playing, downloads and their problems, requests, how each app is, and disk space. It is off until you activate Let AI assistants connect in Settings, Security, API keys, which says what it shares and gives the address to copy. Each assistant needs a Read only key, reads only what that key's scopes cover, and cannot change anything; each question is written to the audit log and counts towards the key's 120 requests a minute. Starboard speaks the protocol itself, with no new dependency, and nothing runs until an assistant asks. API 1.7.0 adds POST /api/v1/mcp. Changes from an assistant, each approved in Starboard's page first, are left for later. What Starboard can access lists AI assistants too.
- **An alert when a disk changes (issue #187):** every pool job the helper finishes, however it was asked for, is written to the log, as a warning when a disk was erased, and sent as the new `disk.changed` event (plug-in API 1.16), which the Notifications plug-in turns into an alert. The security notes explain why Starboard's user counts as root, so a check on the pool helper alone would not help.
- **Close on Install all updates (DASH-473):** when Install all updates finishes, Close takes its panel away. Focus goes to Ready to update, a screen reader hears that it closed, and the panel does not come back when the page opens again; Recent updates keeps the batch.
- **Pictures in What is new (DASH-475):** in Settings, Updates, What is new, each plug-in's own logo (or its initials), each app's and Reelix's icon and Starboard's mark sit beside its notes, as on its card.
- **Add Coming up to your calendar (DASH-67, #180):** the Coming up page has Add to your calendar, which makes an address a phone or computer calendar can subscribe to. The calendar shows the films, episodes, albums, books and radio from Coming up, from a week ago to about 8 weeks ahead: films, albums and books as all-day events on their release date, episodes and radio at the time they air. The address carries a token that opens this calendar and nothing else, never an API key or a Reelix key. Starboard keeps only its fingerprint and shows it once; Make a new address stops the old one at once, and Stop the address stops it. A refused token counts towards the lockout for that address, a good one is limited like an API key, and the calendar is kept for 15 minutes, so a calendar app that asks often costs nothing more.

### Changed
- **General on every plug-in's page (owner, 19 November 2026):** the first tab is General, with a card each for State, Versions, Jobs, What it may do and Remove. The plug-in's settings, its own pages, styles and actions keep their tabs, and a plug-in's page shows tabs from two parts. Design system: section groups.
- **Install all updates says whether it is still working (#161):** while it works, the panel says Installing updates and "4 of 5 done", and soft stripes move along the bar (still when your device asks for less motion); at the end it says All updates finished, Some updates did not install or The updates stopped. It no longer says Updates finished while updates are still installing.

### Fixed
- **Settings, Radio sometimes stopped loading:** a page could start before its own scripts had run ("startRadioSettings is not defined"); every page now waits until they all have.
- **Plug-in boxes take plain text:** a plug-in's Add box and the boxes under its rows, such as a TV channel's name, Rename and Change number, no longer refuse anything that is not a web address. Each plug-in checks what it is given.
- **Live TV's address message** says Enter rather than Type.
- **Plug-ins on their own network reach Starboard (DASH-482):** a plug-in on its own network, such as Disk forecast or Download summary, or on the VPN, now reaches Starboard's API through a socket in its own run folder, /run/starboard/api.sock, given to it as STARBOARD_API_SOCKET. Starboard runs on the server's own network, so it could not join the plug-in's network, and the plug-in could not read its figures. The plug-in's network stays closed to everything else, and the socket answers only Starboard's API and only to that plug-in's own key. There is no extra container: one waiting thread in Starboard serves every plug-in's socket. Starboard no longer tries to join each plug-in's network.
- **Three slips on the Updates and plug-in pages (DASH-474):** Settings, Updates names Apps, Updates in its words and gives Open Apps, Updates beside them, instead of "Each app's image is on ." when the link is not read; Starboard's last update result, such as "Starboard v0.20.1 is installed and answering", is no longer shown once Starboard runs a newer version; and a plug-in's What is new summary from its catalogue, on its Versions card and in Ready to update, ends at its last whole sentence or word with an ellipsis instead of stopping mid-word.

### Security
- **The disk pool helper's risk, written down (#187):** the security notes explain why Starboard's user counts as root, so a check on the helper alone would not help; every disk change is now logged and alerted instead.
- **A calendar address that can only read the calendar:** stored hashed, compared in constant time, rate limited with the API's limits, and refused by every other route.

## [0.22.0] (19 November 2026)

### Added
- **Play in Jellyfin (DASH-480):** films and episodes in the Library have a Play button that opens them in Jellyfin's web app in a new tab, ready to play: on the Films wall (covers and list), at the top of a film's page, and on each episode's row in a series. It uses the address you gave Jellyfin for your browser in Settings, Manage apps (Address to open in your browser, or Outside address when you open Starboard away from home), never an address only Starboard can reach, such as a container's name. When Jellyfin's only address is one on the server itself (http://127.0.0.1:8096, as Install apps saves it), Play uses the name you opened Starboard with and Jellyfin's port, as Starboard's other Open buttons do, so it works at home without setting anything. Something Jellyfin has not added yet has no Play button and says Not in Jellyfin yet. When no address can be made (for example Jellyfin on another computer with no address for your browser), the Library says where to add one. Starboard finds Jellyfin's films while it builds the Films list, in one list, and an item's page uses the lookup it makes already for Watched, so no row asks Jellyfin anything.
- **Restart where it is needed (DASH-470):** when Jellyfin says Restart needed, Restart Jellyfin is right there: on System, Overview, under Jellyfin's heading; on Settings, Updates, beside Jellyfin's plug-ins; and on Settings, Apps, Jellyfin, Recommended plug-ins. Beside a Reelix restore that waits for Reelix to start again, on Backup, Restart Reelix does it now. Each button shows only while a restart is needed and says what it does: anyone watching or listening is stopped and has to press play again, and Jellyfin is back in under a minute. It asks first, then follows the app until it answers again, saying how it is going, and the status updates by itself. Focus stays on the button while it works and moves to the result; a failure is said beside the button, which can be pressed again. It asks one small question every 3 seconds, only after you press it, for at most 3 minutes.
- **Cache counts in the diagnostics:** System diagnostics show how often Starboard's caches were used and emptied, with no keys or names in them.

### Changed
- **Library episode rows line up (owner, 19 November 2026):** each episode shows its name, then its status, Watched or Not watched, and Play, in fixed columns that line up down the season. On a phone they sit under the name on one line, with the status and Watched as icons only; screen readers still read their words. Status chips in any list row show their icon only on a phone, from the design system.
- **Mica is Starboard's own style (DASH-479):** calm neutral greys, 6px corners on buttons, fields, cards, panels, menus and dialogs, a light lift on cards, and a Blue accent. The dashboard card is the model for the rest: System panels, Settings sections, tables, slide-outs and dialogs wear its grey band across the top. Card edges and rules are one colour, a little darker than before. The design before it is the Classic style in the Styles plug-in (1.5.0).
- **Light unless you choose:** Starboard opens in Light for everyone who has not chosen a theme in Display; Dark and Match device stay as choices, and a choice already made is kept.
- **Glass:** the header, side menu, menus, slide-outs and dialogs are frosted layers over a soft wash of the accent colour, solid in high contrast and with Reduce transparency; cards have Mica's drop shadow.
- **Accent colour:** Settings, General, Appearance chooses the accent (Blue, Teal, Indigo, Forest, Plum, Ember or Graphite) on Mica's greys, for everyone on the server. High contrast keeps the chosen accent in a stronger shade. A server on Teal, the old default, moves to Blue once; choose Teal again to keep it.
- **A clearer hover on every menu:** the side menu, the header tabs, topic tabs and menus show a light fill with an edge at least 3:1 against the menu, in light, dark and high contrast and with every accent; the page you are on keeps its accent bar.
- **Styles from plug-ins keep their own design:** cards lift only in styles with elevated cards, headings keep their weight, and the menu hover edge is the style's secondary text colour, checked at 3:1 when a style is added.

### Fixed
- **Plug-ins added or removed no longer stop an update (DASH-484):** the settings backup before an update leaves out every folder Starboard's user cannot read, wherever a plug-in made it, such as a removed plug-in's data in holding, and going back after a failed update returns each one whole, including plug-ins added or removed after the backup. A backup interrupted by a file renamed away is tried five times instead of three.
- **Plug-ins on the home network reach Starboard (Remote access):** a plug-in on the home network is given Starboard's API on the server at host.docker.internal and Starboard's own port, which Starboard now accepts as a host name, so Remote access can read Starboard's apps.
- **Reelix listed once:** System, Apps, Updates lists Reelix once, as its films, series, books and music connections run in its one container.
- **Discover tiles:** cover tiles on Discover have the default 6px corners.

### Security
- **Live TV checks every address it opens:** each list, guide and stream address Live TV downloads, and every redirect, is checked against the same rules as app addresses, so a list cannot lead Starboard to a refused address such as cloud metadata.
- **Pinned scanner versions:** the security checks run fixed versions of their scanner image and Bandit.

## [0.21.0] (17 November 2026)

### Added
- **Check for updates (DASH-462):** Settings, Updates, Ready to update has a Check for updates button. It asks now, instead of waiting for the next scheduled check: GitHub for Starboard's newest release, each app's and Reelix's image registry, every plug-in catalogue, and Jellyfin for new versions of its plug-ins. Ready to update then says when it checked, what is ready and anything it could not reach, and focus stays on the button. Nothing is asked when the page opens.
- **What is new for every waiting update (DASH-462):** A What is new button beside Install all updates opens one slide-out with the release notes of every update ready, from the version you have to the new one: Starboard, Reelix, each plug-in, Jellyfin's plug-ins and the apps, each item's changes under Added, Changed, Fixed and Security, the version of each change in brackets when there are several, a list at the top to jump to each item, and each item's release page. An item with no notes says so and links its release page. The notes are read only when you press the button.

### Changed
- **One address for TheMightyTRexUK's Jellyfin plug-ins:** Picture shrinker for Jellyfin has moved to TheMightyTRex/jellyfin-plugins, one repository for every Jellyfin plug-in by TheMightyTRexUK. Settings, Apps, Jellyfin installs it from the new address. If your Jellyfin lists the old Picture shrinker address, Starboard replaces it with the new one the next time it offers Jellyfin plug-ins, in the same place in the list; every other repository you added stays as it is, and what is installed stays installed.
- **Words that follow the design system (design audit, 17 November 2026):** Starboard's pages, messages, terminal set-up and help no longer tell you to "see" or "look", and say "enter" rather than "type", and "disk" rather than "drive"; the switch that shows the rest of a Settings page is now More settings. Buttons are renamed to match: What it does, Check for an update, What is new, Show what it holds, Show the files, Find it, Find releases, Open Wanted and Open the report. A plug-in's install slide-out now says It can read, and its permissions are named Your apps and whether they answer, What is downloading, Your films, series and books, and Processor, memory and disks. API keys say What it may read and Reads. Messages no longer point at a place on the page ("below", "above"), and a waiting line names its job and nothing more.
- **One set of status words:** every chip, band and row takes its word and colour from one list, the design system's: Running and Not responding for apps, Healthy, Needs attention and Not working for plug-in cards, In progress, Done, Failed and Not started for jobs, Active and Inactive for settings, and Check before updating for a big change. Wanted's first tab and the Library's filter are now Not in library, and a title not out yet is Not released.
- **Square library cards:** the network and collection cards, the logo tiles and the dashboard's edit box now use the design system's square corners, its focus ring width and its type weights. The tiles behind light and dark logos take the browser's own colours instead of written-out ones.
- **What Starboard does not do:** the help article that listed plans is now the facts only, checked against Starboard 0.20.2. Its address is the same.
- **A check for banned words:** tools/checks.sh now fails on the design system's banned words in the pages, their scripts and the help, with each exception and its reason in tools/words-allowed.txt. The plug-in tester also warns about contractions, "see" and "look", "click", exclamation marks, em dashes and Title Case in a plug-in's labels, hints and confirm texts.
- **Install all updates shows from one update (DASH-462):** It used to show only when two or more updates were ready; now it shows for one, as Install 1 update, with the same order, holds and confirmation. Jellyfin plug-ins that Check for updates found are named in the list and counted.

### Fixed
- **Reading the Jellyfin plug-ins list changed Jellyfin (DASH-409, #147):** Opening Settings, Apps, Jellyfin finished the set-up of Intro Skipper and Merge Versions even when you had added them in Jellyfin yourself, which changed their settings and schedules. Starboard now finishes the set-up only for a plug-in it installed or activated for you; one you added in Jellyfin keeps its own settings, and reading the list changes nothing.
- **A plug-in job's failure said only "HTTP Error 502: Bad Gateway" (DASH-448, #145):** When a plug-in's job failed, System, Jobs and the log kept only the status line of the answer. They now keep the plug-in's own reason as well, for example "HTTP Error 403: Forbidden (the plug-in answered 502: Bad Gateway)", and Settings, Plug-ins shows that reason beside the job whose last run failed.
- **A built-in plug-in left "failed" was never started again (DASH-449, #146):** If a built-in plug-in such as Live TV failed to start once, for example because its helper image had been tidied away, Starboard left it failed for good, even while its container ran. Starboard now tries a failed built-in plug-in again each time it starts. One you made inactive stays inactive.
- **Apps a full backup stopped stayed stopped (DASH-382, #148):** A full backup stops each app for the moment it copies its settings. If Starboard itself stopped during that moment, the app was not started again. Starboard now notes each app before it stops it, and starts any app left stopped the next time Starboard starts. The backup that was cut off is marked as stopped, so you can make it again.

## [0.20.2] (17 November 2026)

### Fixed
- **Update now could stop at the backup:** Update now on the page could stop with "tar: data/self-update.log.new: No such file or directory" while backing up your settings. The page's update helper rewrites its progress log after every line, and its BusyBox tar looks each file up before it checks what to leave out, so the log being renamed away mid-read stopped it. The helper now writes the half-made log beside the data folder, not in it, and a backup that fails is tried again, up to three times. Updating from 0.20.1 or earlier still uses the installed helper: if it stops, choose Update now again, or run ./update.sh on the server.

## [0.20.1] (17 November 2026)

### Fixed
- **Jellyfin 12 refused two of Starboard's calls (DASH-458):** Jellyfin 12 with legacy authorisation off answers 401 when the key comes only in X-Emby-Token. Adding a plug-in's libraries to Jellyfin and the poster check on the Library health page now send the key in Authorization too, as Live TV and Moving in already did, and keep X-Emby-Token for older Jellyfin and Emby.
- **Release notes for 0.15.2:** Starboard's own release notes had the 0.15.2 Added entry twice, in two wordings, and showed only the second. They now have the one in this changelog.

### Security
- **Code and writing checks:** Once a week, and by hand whenever wanted, GitHub checks the code for likely bugs (Ruff and Biome), the writing rules (Vale), misspellings (typos) and the safety of the workflows (actionlint and zizmor), and runs the unit tests under coverage.py, which fails if they run less of the code than before. The workflows' actions are pinned to exact versions, and Dependabot keeps them up to date. The first run found and fixed unused code in 33 files.
- **The key check reads the whole history again:** Since 10 November, the security scan's check for keys and passwords in the git history read no commits when run from a second working copy of the code (a git worktree), and passed. It now reads them all; the 7 it found are made-up keys in tests and a placeholder in the help, now listed in `.gitleaksignore`. The checks image also runs as a user that is not root.

## [0.20.0] (17 November 2026)

### Added
- **Bring in media you already have:** An optional step in the set-up, after Storage, and on its own from Library, Bring in media, and Still to set up. It copies films, series, music, books and audiobooks from folders on this computer, another disk or a network share (SMB or NFS) into your media folder, named and placed so Reelix and Jellyfin match them. Four parts: where your media is (in order, with Move up and Move down: the place higher in the list wins when a title is in two places), what is in each (with a correction for a whole place or one folder), Check names (Matched, Needs a look and Left where it is, with the space needed) and Copy. Nothing at a source is renamed, moved or deleted: shares are mounted read only and folders are only read. Subtitles, artwork and .nfo files travel with their film or episode; samples and leftovers stay; exact copies are brought in once; a file already in the media folder is never written over. The copy runs in the background at the lowest priority, can be paused, carries on after a restart, and shows on the dashboard and in Activity; then Reelix's own library import adds each title and Reelix's rename names each file its own way. Linking films and series on the same disk, instead of copying them, is offered and off to start with. The same step in the terminal set-up. OneDrive and Google Drive too, signed in read only with Connect a cloud service's sign-in (Google Drive in this browser only, as Google allows reading existing files only then), copied down to a staging folder on the media disk that goes to the holding folder at the end.
- **The folder picker opens on places:** Every page that picks a folder opens on This computer and each disk, then one list of folders with a path bar and Back, each folder with its size and what is in it, and Use this folder (design system 7a3f938).
- **Log limits (DASH-451):** Settings, General, Logs and feedback keeps Starboard's logs for a number of days (30 by default) and no more than a total size (50 MB by default, from 10 MB to 500 MB); whichever comes first removes the oldest days. They cover Starboard's own log (with its jobs, updates and plug-ins' lines), the API's audit log and the last Starboard update's log, and the page says what the logs take now. Old days go when a new day starts, when the limits are saved, or when what was written since passes the limit, with no new timer or thread. A Starboard from before keeps the days it was set to.
- **Delete all logs (DASH-451):** In its own danger section on Settings, General, Logs and feedback, and on System, Logs: the dialog says how much goes and what stays, and asks for the password. Today's file and the audit log are emptied, not removed, so logging goes on, and the first new line says the logs were deleted, from which browser session or API key.
- **The apps' own log limit:** Logs and feedback shows what Docker keeps for each app (such as 3 files of 10 MB, from daemon.json) and lists apps with no limit. Apps and plug-ins Starboard installs get 3 files of 10 MB in their own Compose file, so a new install is capped without daemon.json; running containers keep theirs until their file is written again. The Compose check refuses a log driver that sends logs away from the computer.
- **API 1.4.0:** `GET /api/v1/logs/limits`, and with a manage key that ticked Logs, `POST /api/v1/logs/limits` and `POST /api/v1/logs/delete` (`{"confirm": true}`).
- **Install all updates (DASH-454):** When more than one update is waiting, Settings, Updates has Install all updates at the top of Ready to update, with how many ("Install all 6 updates"). One password, then a dialog lists what installs, in order, and what is held back for you with the reason: a plug-in asking for new permissions or that comes as a zip file, a big change (a new major version), or anything Starboard cannot update from here. The updates install one at a time, never in parallel: your other apps and Jellyfin's plug-ins, then Starboard's plug-ins, then Reelix, then Jellyfin restarts once for all its plug-ins (waiting while someone is watching, and saying so), then Starboard last. Each keeps its own copy, check and way back; one that does not work goes back by itself and the rest carry on. One panel shows each update's state in words and icons (Waiting, Updating, Done, Went back, Held back), how many have finished, and announces each change politely; it reconnects after Starboard restarts and shows how it ended. Recent updates lists the batch as All updates.
- **API 1.5.0:** `GET /api/v1/updates/all` (what Install all updates would do, and what is held back) and, with a manage key that ticked Updates, `POST /api/v1/updates/all` (202, followed with `/api/v1/updates/runs/{id}`). Apps and Reelix in `GET /api/v1/updates` say `big_change`.
- **Connect a cloud service:** On Settings, General, Backup and restore, Copies off this computer, **Connect a cloud service** opens a wizard in a slide-out: choose Google Drive, OneDrive, Dropbox, Backblaze B2, an S3-compatible service, Nextcloud or another WebDAV server, an SFTP server or your own rclone remote, sign in, choose or make the folder, test it (write, read back and remove a small file) and save, with how many copies to keep. You sign in on the service's own page and Starboard never sees that password. Find out more in **Copy backups to a cloud service**.
- **Complete on the phone, once switched on:** Google Drive and OneDrive can be signed in on a phone: scan a QR code, enter the code, and the wizard moves on by itself once you allow it. This choice shows only once Starboard is registered with Google and Microsoft; until then, Complete in this browser is the way. Complete in this browser works for every service that signs in on its own page: open the sign-in page, then paste back the address it ends on.
- **Test connection:** Beside the place copies go, Test connection reaches it, writes a small file, reads it back, removes it, checks there is room for the newest backup and, for a cloud service, that the sign-in still works. The result is shown in words and kept, and a sign-in the service no longer accepts offers Sign in again.
- **Monthly backups:** When backups are made has Monthly, on the 1st of each month at 03:00, keeping the newest 6. A server that was off on the 1st makes that month's backup once when it starts again.
- **API 1.6.0:** `GET /api/v1/backup/copies` and `POST /api/v1/backup/copies/test`, with the system scope.

### Changed
- **Lighter plug-in pages and checks:** The plug-ins list no longer reads and hashes every plug-in's logo on each call, and the styles, dashboard cards, System jobs, events and the idle-stop check (every minute) read only each plug-in's manifest and state. The plug-ins routes answer 1.6 to 2.8 times faster. (DASH-445)
- **Alerts card:** The log's problems are found without reading every line of every day kept as JSON: 13 ms instead of 250 ms over 60 days, each minute the dashboard is open. (DASH-445)
- **Apps and Updates pages:** Docker is asked about each image once, not on every visit; Look for updates still reads each image's registry digests fresh. (DASH-445)
- **Set-up steps:** The set-ups' words are read once for each page instead of at every step. (DASH-445)

### Fixed
- **Escape in a slide-out:** Escape closes a slide-out even while focus is inside the page shown in it, such as a step of Still to set up.
- **Clicking in a set-up step:** Clicking a field or button inside a Still to set up step's page no longer sends focus back to the step's heading.
- **Settings, Radio could stop loading:** Every page now starts once its own scripts are ready, so Settings, Radio no longer stops with "startRadioSettings is not defined".
- **No sideways scroll on narrow phones:** A long folder path in a heading, as on Backup and restore, wraps instead of pushing the page sideways at 320 pixels (design system).

### Security
- **Cloud sign-ins:** The address pasted back is checked before it is used: only this computer's own address on rclone's port, with this sign-in's own state and a code, rebuilt from those two values. The sign-in helper publishes no port, has a 10-minute limit, and is removed when the sign-in ends or the slide-out closes. Passwords and keys are read from a file inside the helper, never put on its command line, and kept as the existing rclone config is: in Starboard's own folder, never in a backup, never sent to the browser.

## [0.19.1] (16 November 2026)

### Changed
- **Backup and restore is in Settings, General:** It was under System, Backup. The page keeps its address, and Settings, Updates, Restore still restores a backup.
- **Dashboard cards keep their band on one line:** The grey band at the top of each card has the logo, the name and the status chip; when the card last updated moves to a small footer, a lighter grey, so Disk space, System load, VPN and the rest no longer wrap onto two lines. (Design system 3949689, `.card-foot`.)
- **The version in the side menu:** The version at the foot of the side menu is a link to Settings, Updates. When a newer release is out, a red dot sits just above it and pulses gently, still when Reduce motion is on; screen readers hear "update available" with the version. The word Update above the version is gone. (Design system c7c53bc.)

### Fixed
- **Help centre cards:** The plug-ins help centre shows at most three plug-in cards to a row, and banded cards no longer have a white strip above the band (design system 76983d3).
- **Update now stopped at Backing up your settings:** Updating from the page could stop with "Starboard was not updated" because the backup read Starboard's settings folder while the page's update log, and Starboard's own settings, were being rewritten there. The backup now leaves out the update log and half-written files, carries on when a file changes as it is read, and when a backup really fails, the page says why instead of "update.sh stopped without saying why". Every update now checks that its backup reads back whole before it changes anything, so going back after a failed update always has your settings to restore. Updating from 0.18.0 or earlier still uses that version's script: if Update now stops at the backup, try it again or run ./update.sh on the server.
- **Settings topic tabs:** Activating Advanced settings on a page with topic tabs, such as Settings, Reelix, no longer selects two tabs at once and shows two sections together. A section that appears gets an id no other has.
- **Search:** Each kind under Not in your library no longer ends with the word "null".

### Help
- **Pictures for 0.19:** Every help and README picture retaken from the example server's default install, and new marked-up pictures (at least 3 each) for Use the dashboard, Finish setting up, Find a setting, Coming up, Organise categories, Copy download issues, Get what is missing, Manage downloads, Download without a VPN, Set download hours, Update Starboard, Update a plug-in, Add a plug-in from a zip file, Use Starboard's API and Set up Live TV. Their steps were checked against the screens and corrected where they had changed (Settings, Updates as one page, Settings, General's pages, Discover's Search, Reelix's topic tabs and Edit buttons, Make a key as a slide-out).
- **Library clean-up's help pages** now have their pictures in the plug-ins help, mirrored here with the pictures (tools/sync-plugin-help.py copies help/images/<id>/ to docs/help/images/plugins/<id>/).
- **Help picture tools:** tools/help-screenshots.sh runs to the end: a shot that fails is listed and the rest are still taken (it stopped at change-reelix-settings-3-form.png). Each shot has a fresh page, can put back what it changed (after), and topics can keep their shots in tools/screenshots/help_shots.d/. Both picture tools use the Playwright cache folder when there is one.

## [0.19.0] (15 November 2026)

### Added
- **Download without a VPN:** Both set-ups' VPN step asks first how downloads connect: Use my VPN account (recommended) or Continue without a VPN. Going without one shows a warning in plain words first (other people sharing torrents see your home internet address, your internet provider sees what you download, and what that can lead to), with Cancel as the default; the choice is recorded. The apps are then installed without Gluetun, with qBittorrent on its own network and ports and Reelix reaching it by its name. (DASH-440)
- **Add or remove a VPN later:** Settings, Downloads, VPN adds a VPN to an install without one (Gluetun is installed, the download apps move behind it and Reelix follows), or removes it after the same warning. Without one, Downloads says Downloading without a VPN with Add a VPN, hidden for 90 days with Hide for 90 days, and the dashboard's VPN card says No VPN. No alerts are sent about it. A new help topic, Download without a VPN. (DASH-440)
- **Automatic updates for everything:** Settings, Updates, Update by themselves lets each part update by itself: Starboard, Reelix, your other apps, Starboard's plug-ins (from a catalogue or their own address) and Jellyfin's plug-ins. Each is deactivated until you activate it, here or in either set-up. They update once a day in the hours you choose (your download hours, or always 01:00 to 06:00), one at a time, each with a copy first, a check afterwards and the way back by itself (Jellyfin's plug-ins cannot go back by themselves, so a copy of their folder is kept and you are told). A plug-in version that asks for new permissions always waits for you, and a version that did not work is not tried again until you update it yourself. (DASH-422)
- **One place for updates:** Settings, Updates now lists everything that can be updated, with Update now on each, the same password dialog and progress for Starboard, Reelix, an app and Jellyfin's plug-ins, how each part is kept safe, and Recent updates with what each did. Apps, Updates points to it. (DASH-420)
- **A copy of an app's settings before its update:** An app updated from Starboard has its settings folder copied first (without caches), as Reelix's is. (DASH-422)
- **Alerts when an update waits:** One alert for each plug-in or app version that waits for you, and one "Updated by itself" alert with what is new after an automatic update. Nothing is checked for them. (DASH-420, DASH-421)
- **Copy issues for an AI helper:** Activity, Downloads, Queue has Copy issues for an AI helper and Download as Markdown. They gather every download that needs attention or failed, with its app, download app, state and the app's own state, every message, size, progress, age, indexer, paths inside the container, its ids in Reelix or the app, the download's id and what Starboard already tried, under a short prompt asking the AI helper to diagnose each one, say the likely cause, the fix to try and what to check. Keys, passwords, tokens, private addresses and full download addresses are taken out. Each app is asked only when you select a button. A new help topic, Copy download issues for an AI helper. (DASH-434)
- **Starboard's API 1.3.0:** GET /api/v1/downloads/issues gives the same, with a read key and the downloads scope. (DASH-434)
- **Plug-ins from a zip file:** Settings, Plug-ins, Catalogue has Upload a zip file, for a private plug-in with no address such as On demand. Starboard checks the zip (up to 50 MB, starboard-plugin.json at the top, no links or names outside it), shows what the plug-in may do and asks for your password, then builds its container from the zip's Dockerfile with limits (2 GB of memory, 2 processor cores, 20 minutes) and installs it, step by step. Its page has Update from a zip file; Roll back works as for any plug-in. A new help topic, Add a plug-in from a zip file. (DASH-414)
- **Plug-ins that tidy the library:** A new permission lets a plug-in such as Library clean-up move films and series into a holding folder inside your media folder, media/.holding, keeping their folders, and put them back. It is said plainly before you add it, with a high risk, as the plug-in is given your whole media folder. A plug-in's list can now have a Put back button on each row. (DASH-406)
- **Jellyfin libraries for plug-ins:** A plug-in that fills folders, such as On demand, can have Starboard add its libraries to Jellyfin each time it is activated, with real-time monitoring deactivated, after you approve the jellyfin:libraries permission (medium risk). (DASH-430)
- **Plug-in API 1.15:** For plug-in makers: `build` on a container, for an image Starboard builds from the plug-in's zip file (`local/<id>:<version>`); `jellyfin_libraries` with the `jellyfin:libraries` permission; the `library:holding` permission with the `media:holding` volume; and `restore` on a custom setting's item, drawn as Put back. Built from a zip file, Jellyfin libraries and The holding folder in the media folder are in the manifest reference, with the AI prompts. Plug-ins made for earlier versions work as before. (DASH-414, DASH-430, DASH-406)
- **Jellyfin's pictures and details outside its settings folder:** New installs give Jellyfin a /metadata folder (jellyfin-metadata beside its settings) and set it at set-up, so Jellyfin watches far fewer folders. Settings, Jellyfin has Pictures and details, which moves an older install's the same way, with a link at the old address so every picture still shows and a count of Jellyfin's folder watches afterwards; it also runs after Starboard takes Jellyfin over. (DASH-431)
- **Picture shrinker inside Jellyfin:** Settings, Apps, Jellyfin can offer Picture shrinker for Jellyfin 10.11 and 12, which shrinks posters and photos inside Jellyfin with a backup of each original. It is offered once its first version for your Jellyfin is released; until then it says Not released yet. Starboard's own Picture shrinker plug-in stays idle while it is installed. (DASH-433)
- **Which Reelix you run:** Starboard notes the exact Reelix build it installed (its version tag, such as lite-0.8.7-trex.2, version, commit and digest) after an install, a switch, an update or a way back, with the 20 before it. GET /api/reelix/editions gives it. (DASH-419)
- **Help for every plug-in in the collection:** The help centre's Plug-ins area has the same eight pages for each plug-in in the Starboard plug-ins collection (what it does, install and remove, settings, its dashboard card, updates and roll back, accessibility, problems with a flow chart, and for developers), each with its logo, mirrored from the collection's own help centre by tools/sync-plugin-help.py and checked by check-help.py. (DASH-426)
- **A title for each card size (plug-in API 1.15):** a plug-in card can have its own title for each size in Edit dashboard (small, medium, half, wide and full), each short enough to fit on one line in that size: up to 17, 28, 22, 43 and 45 characters. The manifest check refuses a longer one and the plug-in tester names it with its limit. Picture shrinker's card in the example pictures has one for each size. (DASH-443)

### Changed
- **Dashboard cards:** Every card on the dashboard now has the grey band that plug-in cards have: a logo, the card's name as the heading, and at the right a status chip and when it was updated where the card has something to say, such as Nearly full on Disk space or Not responding on Service health. A card about one app shows that app's own logo, the same as on the Apps page: Jellyfin's on Now playing, Reelix's on Downloads, Coming up and Recently added when Reelix is the only source, and so on. Starboard's own cards, and cards that combine several apps, show a Starboard icon. (DASH-442)
- **A new install gets the newest release:** Run first and the installer now install the newest release, as ./update.sh does, instead of the main branch, which can have changes not released yet. For testing, Run first and ./install.sh take --main, which ./update.sh then follows too; ./install.sh --releases goes back to releases. Update in Run first, for a Starboard already installed, now uses ./update.sh, with its backup and way back. (DASH-416)
- **Help, simplest first:** Set up your dashboard is rewritten around the default install (Starboard, Reelix Lite and its apps), with Add more apps and Advanced options as their own sections, and moves to Get started. Install apps, the terminal set-up and the quick start keep the default install first and the other installs apart; examples use Jellyfin rather than Sonarr. (DASH-439)
- **AI prompts for developers:** One prompt each for a card plug-in, an app plug-in and a plug-in that converts files like Direct play, each with the checklist the assistant must follow (permissions, memory limits, accessibility, updates, card refresh times and the content rules), for plug-in API 1.15. llms.txt lists the developer pages and the plug-ins help centre. check-help.py fails when Starboard's plug-in API is newer than these pages describe. (DASH-426)
- **Examples for a new install:** Add an app's example address is Jellyfin's, http://127.0.0.1:8096, and the Install apps summary says Starboard connects Bazarr to Reelix rather than asking you to connect Sonarr and Radarr. The screenshots' example server shows the default install; the older set-up with Sonarr and Radarr is kept for Copy app settings.
- **Clearer words on the way to updating:** The set-up's summary says Activated or Deactivated, not On or Off, and so does Reelix's task list. (DASH-420)
- **Update checks in every release:** The release checklist has an update step: tools/update_e2e.sh updates Starboard from the release before to this build and back, Update now's own helper, an app and Reelix (from one version tag to another with REELIX_FROM and REELIX_TO), all in a sealed Docker in a container; the plug-in tester takes --previous to rehearse a plug-in's update and Roll back. (DASH-418, DASH-423)
- **Still to set up and small cards:** Go through them sits at the right of the Still to set up card's grey band, and focus comes back to it when the slide-out closes. On a small card (a quarter of the width) the band's status chip shows only its icon; screen readers still hear its words. (DASH-443)

### Fixed
- **The Docker helper image:** Starboard downloads its pinned Docker helper image when it is missing, such as after unused images were removed, before it starts or updates apps or plug-ins, makes backups or looks in folders. If it cannot, it says so plainly: check that this computer can reach Docker Hub, then try again. Before, activating a plug-in could fail with "No such image". (DASH-438)
- **Plug-in buttons that ask first:** A plug-in button with a confirm, such as Line speed's Test now, asks first in the standard confirm box, which starts on Cancel; Escape cancels. Before, the question was never asked. (DASH-441)
- **Plug-in list settings:** A list setting, such as Outside services' Addresses to check or Home Assistant's What to show, is a box with one value a line, saved as a list. Before, it was a one-line box and saving said "give a list". (DASH-441)
- **Removing an app plug-in:** Its entry on Apps goes with it (the one it added, or the app it took over), and Settings, Tdarr says Tdarr is not installed, with a link to add its plug-in, instead of offering to connect it. (DASH-427)
- **An app update that keeps restarting goes back:** After an app update, Starboard now waits until the new version has stayed running for 15 seconds without starting again. Before, a version that exited at once and was started again by its restart policy could be caught running for a moment and kept. Found by the end-to-end update test before this release.

### Security
- **Plug-ins from a zip are built with limits:** Only a zip can install a plug-in that is built on your computer; its Dockerfile is checked first (no outside builders, mounts, network or security options, no downloads with ADD, no images from your computer), the build cannot reach your home network, folders, Docker or apps, and it has limits on memory, processor, time and size. (DASH-414)
- **The holding folder only when you approve:** Only a plug-in with the library:holding permission, approved when you add it with its high risk said plainly, can reach your whole media folder. (DASH-406)
- **Downloading without a VPN is your informed choice:** The warning says what others can see before anything is installed without a VPN, with Cancel as the default. (DASH-440)
- **Copy issues leaves secrets out:** Keys, passwords, tokens, private addresses and full download addresses are taken out of what is copied for an AI helper. (DASH-434)
- **Checks:** The unit tests, the browser journeys, the accessibility checks (axe, reading order, keyboard tasks and the layout check), the API contract tests and example plug-ins, the end-to-end update test, the help check, the private details check and the security scans ran on this release.

## [0.18.0] (15 November 2026)

### Added
- **Update now and automatic updates:** Settings, Updates has Update now, which asks for your Starboard password and installs the newest release, with its progress step by step, and Install Starboard updates automatically (deactivated by default), which installs a new release by itself in quiet hours and does not try a version again after it did not install. Reelix's automatic updates wait for quiet hours too, and both set-ups ask about updates after Download hours. (DASH-417)
- **Recommended plug-ins:** The Catalogue starts with Recommended: Direct play, Notifications and Disk forecast, each with a Recommended chip. Nothing is added until you choose it, with what it may do and your password as before. (DASH-425)
- **Plug-in logos:** A plug-in can have a small logo, which Starboard checks and cleans before it shows it in Manage, the Catalogue, the plug-in's page and its dashboard cards. A plug-in without one shows its initials. (DASH-428)
- **Plug-in jobs on your schedule:** A plug-in's job can run when you choose in its settings: every day, every week on a day, or every month on a date (the last day in a shorter month), at a time. System, Jobs shows when it runs next, with Run now. (DASH-432)
- **Plug-ins for Jellyfin's pictures:** A new permission lets a plug-in read and change Jellyfin's metadata folder (its posters, photos and details), said plainly before you add it, with a medium risk. Nothing else gets the folder. (DASH-432)
- **Plug-in updates you can trust:** Before a plug-in updates, its warning shows What is new since your version, which of your settings move, and how the update is kept safe. The update then runs as steps you can follow: the plug-in is asked to finish its work first, your settings move to the new version, and Starboard waits for the new version to answer. If it does not start or answer, Starboard goes back to the version you had by itself, with your settings as they were, and says why. Roll back runs as steps too and puts your settings back. (DASH-424)
- **Starboard's API 1.2.0, updates:** A key with Updates ticked (never given unless ticked) can list what can be updated (Starboard, Reelix, your apps and plug-ins), start an update to the version Starboard already found, follow its steps and roll a plug-in back, with Read and manage, an Idempotency-Key and a line in the audit log. One update runs at a time, each with the same backup, health check and way back as the pages; an app updated this way goes back by itself if it does not run within two minutes. (DASH-424)
- **Help for updating:** New topics, Update a plug-in and roll it back, and Update Starboard from its page with Update now and automatic updates; going back for Reelix, apps and plug-ins; and for developers, Write a plug-in that updates safely, with the references, the API changelog, the API reference and AI prompts for a safe new version and an update script. (DASH-424)
- **Plug-in API 1.14:** A card's own refresh time (10 seconds at the quickest, cards due together asked in one request, nothing while the tab is hidden), recommended entries in the catalogue, logos, the card band with a status and when it updated, job schedules from settings, the jellyfin:metadata permission, and update tools: a step before and after an update with time limits, a health wait with an automatic Roll back, settings migrations kept for Roll back, and What is new before an update. The developer help, the manifest schema, the plug-in tester and the AI prompts are brought up to date, and check-api updates an example plug-in with a settings migration and a failing health check. Plug-ins made for earlier versions work as before, and gain the health wait when they have a health path. (DASH-424, DASH-425, DASH-428, DASH-432)
- **A new help centre:** The help has a home page with the journey from first install to everyday use, a side menu of areas and groups on every page, the newest change, and a problem solver that asks what is wrong and leads to the answer. Every Fix a problem topic starts with a flow chart, with each answer in its own section. (DASH-436)
- **Accessibility in the help:** The help has its own Accessibility section: an overview; Change it for you (text size and spacing, light, dark and high contrast, reduce motion, underline links); Ways to use it (a keyboard, a screen reader, zoom and large screens, a phone or tablet); and How we check it (how Starboard is tested, the latest results, limits and known gaps, and how to tell us about a problem), each with marked-up pictures. (DASH-435)

### Changed
- **Plug-in cards:** Every plug-in card on the dashboard has a grey band across the top with the plug-in's logo, its name as the heading, and at the right a status chip and when it last updated, so they all look the same. (DASH-428)
- **Updates:** update.sh hands over to the new version's own update.sh when it updates to a newer version, so a fix to it helps in the very update that brings it. Going back keeps the running copy. (DASH-429)
- **Upgrade guide:** What is new fills the slide-out's width on wide screens. (Design system 10584ca)

### Fixed
- **Large text in the side menu:** At 125% to 175% text, and with wider spacing, the side menu grows wider, so Starboard no longer breaks in the middle of the word and Feedback no longer runs past its edge. (DASH-437, design system e3334ef)
- **Large text in the header:** When the header has too little room, it gives way in steps: icons only, then the Search button, then Help and Display as icons, then the menu under Menu. It refits when the text size or spacing changes in Display, so nothing is cut off and the search box is never squeezed to a few letters. (DASH-437)
- **Short windows:** In a window about 600 pixels tall, the side menu items no longer overlap: they sit a little closer, and the menu scrolls on its own when they still do not fit. (DASH-437)
- **Reduce motion Off:** Off now brings back all movement even when your device asks for reduced motion; Match device follows the device and On always reduces it. (DASH-437)
- **Phones at large text:** Held downloads and long buttons, such as Sort, no longer push Downloads sideways at 150% and 175% text. (DASH-437)

### Security
- **Updates need your password or their own scope:** Update now asks for your Starboard password, and an API key can start updates only when Updates was ticked when it was made; each update is in the audit log. (DASH-417, DASH-424)
- **Logos are cleaned before they show:** A plug-in's logo is checked and cleaned by Starboard (no scripts, links or outside files) before any page shows it. (DASH-428)
- **Jellyfin's pictures only when you approve:** Only a plug-in with the jellyfin:metadata permission, approved when you add it, can reach Jellyfin's metadata folder. (DASH-432)
- **Checks:** The unit tests, the browser journeys, the accessibility checks (with the new layout check), the API contract tests and example plug-ins, the help check, the private details check and the full security scans, with CodeQL, ran on this release.

## [0.17.0] (14 November 2026)

### Added
- **Starboard's API 1.1.0:** The API now reads everything the pages show (Coming up, requests, speeds, download hours, history, the Library and its search, uptime, app updates, containers and more), and a second right, Read and manage, covers the everyday actions: approve or decline a request, pause or resume downloads, remove or block a download, build a Library tab again, look for container updates, run a Jellyfin job and send a test alert. /api/v1/events streams app changes and alerts as they happen. Make a key asks what each key may do and what it may see. (DASH-274)
- **Developer help and AI assistants:** The help has a Developers section with the plug-in and API references (the API reference built from the API description), a quick start, a page listing what the API covers for every action on the pages, and Connect an AI assistant, which gives an assistant its own Read only key with the fewest scopes. /api/v1/logs gives Starboard's log with addresses, names and keys taken out, only to keys with Logs ticked. (DASH-150, DASH-275, DASH-246, DASH-76)
- **App plug-ins:** A whole app can now come as a plug-in, kept apart from the main install, such as Jellystat with its database: it gets its own page on your home network at a port Starboard chooses, its own passwords made once for your server, and Remove asks where its folder goes. A plug-in can also copy an app you already run, such as Tdarr, into itself, without removing the old one. The Catalogue has a group, Apps you can add. (DASH-411)
- **Plug-ins you can trust and update:** Adding a plug-in first shows what it can see, change and reach, with Install and Cancel; its menu items appear only once it is added. Settings, Plug-ins has Manage, the Catalogue (sources can be added from a link) and a page for each plug-in. Catalogue versions are checked against their checksums, State shows each plug-in's version and What is new after an update, and Update, Roll back and Update from an address are on Versions. A plug-in that stops answering says Not answering, and one that is idle rests until it is needed. (DASH-318, DASH-330, DASH-357, DASH-360, DASH-393)
- **Plug-ins can do more (plug-in API 1.2 to 1.13):** Plug-ins may now restyle the whole of Starboard (up to 32 styles), use a folder inside the media folders they mount, set up before they are activated, hear events and run jobs, lay out their settings in sections, use Reelix's key and your news server when you approve it, draw their own screens with menus, folding tables, filters, links and file uploads, put a VPN app's port on Gluetun for your home network, add files to your media folders as the media folder's owner (never as root) and run whole apps. Plug-ins made for API 1.0 and 1.1 work as before.
- **Discover by area:** Discover has a page each for Films, TV, Music, Radio, Books and Audiobooks, from Reelix's own lists. Settings, General, Discover rows chooses each area's rows and their order, including a row for each genre (such as Comedy or Science fiction) for films, series and radio. Recently added follows what arrived, so new episodes come first, On demand history shows what you started watching, with Add to wanted and Remove, and pictures are kept for four weeks, with Clear the picture cache in Settings, Performance. (DASH-303, DASH-324, DASH-395, DASH-396)
- **Discover, Radio:** One search across every radio source, with From radio stations and Podcast feeds only; the genres the sources share as chips; every BBC station in a picker by group; and each source's own categories under More categories. (DASH-339)
- **Search filters and Search the sites:** Search filters results by whether they are in your library, kind, year or decade, genre, status (Have it, Missing, Downloading, Below the quality wanted), released or coming soon, followed or not, language, rating and radio source, and remembers them for your account. Search the sites is its own page: one search across the sites Reelix searches, to compare size, seeders and age, with Get this one. (DASH-301, DASH-213)
- **Complete collections and series:** An opened film collection shows every film in it, and audiobook and book series come from Audiobookshelf with the missing books from Audible, each with Add missing. Books, Series and Authors are banners like audiobooks, covers of anything not in your library yet are faded behind a dashed outline, and Library, Audiobooks, Narrators lists everyone who reads your audiobooks, with a page each. (DASH-261)
- **More in the Library:** Books, music and podcasts have their actions: Quality and folder, Select several, Files and history, and Podcasts and Keep. Change match searches for the right title and moves the item in Reelix with its files kept, or puts the old match back. Library, Radio, Stations is a square grid like TV networks. (DASH-206, DASH-209, DASH-319, DASH-321)
- **Bring in music, and folders nobody lists:** Library, Music brings in the artist folders already on disk, as films, series, books and audiobooks do, each artist following only the albums you have. A folder with no match, such as a home video, can come in with your own title, year, description and picture once Reelix can take it (Reelix task RFX-90). (DASH-282, DASH-322)
- **Downloads and Wanted:** Activity, Downloads lists Held downloads, the releases a delay profile is holding back, with Get it now and Remove; Choose the episode handles files Reelix refused for their episode number; and paused unpacking in NZBGet is said, with Resume unpacking. Wanted has an item for each media type with Missing and Below the quality wanted, and each film or episode has Details with what Reelix last did and See what Reelix can find. History has Keep history for and Delete history. (DASH-210, DASH-304, DASH-305)
- **More of Reelix in Settings:** Settings, Reelix has Tags, Path mappings and Site list updates; Reelix's health shows a broken yt-dlp or FFmpeg, an expired Spotify sign-in and YouTube downloads that keep failing. Settings, Radio has Your podcast library (files Reelix has not matched, with Match by hand), Add a show from a link, and a Catch-up downloads switch for each source that has catch-up. (DASH-204, DASH-212, DASH-218)
- **Live TV, your own channel lists:** Live TV takes your own M3U or JSON channel lists and XMLTV guides, by address or as a file up to 60 MB, each with Activate, Deactivate, Test and Remove, and adds them to Jellyfin as one more tuner. Channels fold into sections by list, region and section, each with its own switch and a table to sort, filter and tick several; a list longer than 2,000 channels says only the first 2,000 are read. The dashboard can show On TV now, and logos stay legible. (DASH-359, DASH-312, DASH-313)
- **Dispatcharr from Starboard:** Settings, Apps, Dispatcharr sets up the Dispatcharr add-on without opening it: its admin and a key, your IPTV playlist or Xtream Codes server and guide, the channels, and Dispatcharr in Jellyfin as a tuner with its guide. (DASH-228)
- **Tdarr from Starboard:** Starboard gives Tdarr its key, and its settings have the basic choices: which libraries, save space or check only, how many at once, and any time or in quiet hours. With the Tdarr plug-in, films and series are converted in a folder on the media disks, so working copies never fill the system disk. (DASH-306, OPS-19)
- **Recommended Jellyfin plug-ins:** Settings, Apps, Jellyfin offers skipping intros and credits (from downloaded times, or analysed here in quiet hours only), Playback Reporting, Merge Versions and Trakt, each installed and set up through Jellyfin and shown with its version. Choosing another deactivates the old one; nothing is uninstalled. (DASH-404)
- **Kavita in Install apps:** Kavita, the ebook reader, is in the Ebooks group. It reads the media folder only and has a Still to set up step.
- **Full backups without media:** System, Backup and restore makes a full backup of Starboard, its plug-ins, the set-up files and every app's settings and database, encrypted with a password you choose, on another disk, keeping the newest 5; it says which disk and warns when the folder is on the system disk. When backups are made can be Manual, Weekly or Nightly, and Copies off this computer sends each backup to another disk, a network share or your own rclone remote. A backup restores onto a fresh install in both set-ups. (DASH-260, DASH-17, DASH-380)
- **Clean up:** System, Clean up lists what is left over (removed plug-ins, an unfinished backup's work folder, older update copies) with sizes and moves what you choose to the holding folder, where each thing can be put back, or deleted for good after you confirm with your password. Settings, Updates, Restore keeps the copies of the last 5, 10 or 20 versions. (DASH-77, DASH-109)
- **After an unexpected shutdown:** After a power cut or a crash, Starboard checks once the folders it watches, the pool, any pool job or full backup that stopped part way, and the apps, then says what it found on System, Overview and through Alerts. (DASH-88)
- **Server care from the terminal:** ./settings.sh changes settings through Starboard with your password, starting with automatic updates, and sudo deploy/headless.sh readies a computer to run with no screen (never sleeping, the lid ignored, starting again after a crash), showing each change first and with --undo to put them back. (DASH-89, DASH-90)
- **Where you are and your keyboard first:** The Run first script and both set-ups ask where the computer is and which keyboard it has, as lists you move through with the arrow keys, then set the time zone, keyboard layout and language; the apps take the time zone. The keyboard step says where symbols such as |, \ and # really are on UK, Irish, German, French, Spanish and Italian keyboards. (DASH-259, DASH-112)
- **Audio description in the first set-up:** Both set-ups' Jellyfin extras step offers Audio description, unticked. Ticking it makes Settings, Plug-ins offer the Audio description plug-ins from the Catalogue; Not now forgets it. (DASH-399)
- **Own style colours and design pictures:** Starboard's own style has six colours to choose from: Teal (the standard), Indigo, Forest, Plum, Ember and Graphite; Reset style comes back to them, and the own style comes first in the Styles gallery. Default design and Display's Design list show a small picture of each design. (DASH-388, DASH-315)
- **Moving in from other apps, step by step:** Move them into Reelix, Take over my apps, Roll back and Clear away open a dialog with each step and its result, and carry on if it is closed. Install apps can do the move too, more site keys are read for you, and after the move you can review the held sites, add titles that did not match (they wait with their IDs and are added once they match), choose Reelix's own requests or keep Seerr, and clear away the apps Reelix replaced into a holding folder. (DASH-127, DASH-128, DASH-129, DASH-190 to DASH-192, DASH-249 to DASH-254)
- **Restart in Manage apps:** Each app's menu has Restart. Restarting Gluetun also restarts the apps that use its network.
- **Comparisons in the help:** A new help section compares Starboard's stack with other media server stacks, with the memory and processor measured at rest, how the tests were run and how to repeat them. (DASH-398)

### Changed
- **Settings pages on the second menu:** The parts of Settings, General (now Names and apps, Appearance, Pages and lists, Download hours, and Logs and feedback), Downloads (VPN, Usenet, Download hours), Radio, Performance and Security are each a page of their own on the second menu, and each page asks only for what it shows. Style is now Appearance, with the accessibility options. Old links still work. (DASH-389, DASH-390, DASH-391)
- **Settings that work the same everywhere:** Every folder is chosen with the location picker; switches and choices apply at once with a saved note beside them instead of a pop-up message; typed text has one Save per section; lists such as Reelix's sites and API keys are rows that open; and danger zones come last. (DASH-308, DASH-310, DASH-353)
- **The same item for the same job everywhere:** Across Apps, the Dashboard, the Library, Discover, Coming up, Activity, System and Install apps: app cards show at most two chips and one button, filters that pick one of several are segmented controls, a state sits on its title's line, lists open in slide-outs instead of dialogs, and one primary button is in view. Apps, Updates updates the apps you tick, and Still to set up has one button and shows only the part each step needs. (DASH-309)
- **Both set-ups ask the same questions:** The browser and terminal set-ups ask the same things in the same order, with the same words. Let me choose starts from the recommended apps (Basics), films are Films, not movies, and Reelix's set-up code is read for you so you never see a second code. The set-ups now warn when the apps ticked need more memory than the computer has, leave out apps that do not run on a Raspberry Pi, and stop on a 32-bit system or with under 10 GB free. (DASH-83, DASH-96, DASH-114, DASH-271)
- **Lighter on memory and processor:** Heavy jobs (the watch history import, listening progress, Live TV and building Library lists) run in a short-lived process of their own, so the server stays small: building a 10,000-film list now leaves it at 35 MB. The hourly watch history import reads the whole library only when something changed (a run with nothing new from 1.7 seconds to 0.01), the Library keeps a list it has just read for 2 minutes (a search of 10,000 films from 172 ms to 13 ms), plug-in files are read once while unchanged, and an idle Live TV plug-in wakes 12 times a minute instead of 120. (DASH-79, DASH-397)
- **Load more as you scroll:** Library walls, Wanted and History load the next page as you scroll, say how many more are shown, leave focus where it was, and pause after three pages so the footer stays in reach; Show 40 more always works. (UX-52, DASH-277)
- **Footer, release notes and loading:** The footer says Upgrade available when a newer release is out, and its Release notes link says it opens a slide-out; Sign in and Set up have no footer. A thin line under the menu shows a page is loading, and Settings pages use the full width. (DASH-104, UX-50)
- **Network logos in their own colours:** Network logos keep their own colours, on a dark or light tile chosen by their tone.
- **Seerr, Overseerr and Jellyseerr:** Seerr is recognised wherever Overseerr or Jellyseerr are, including by its image when taking over your apps, and has its own icon. (DASH-405)
- **Memory figures in the help:** The help and Install apps give Reelix's and Jellyfin's memory at rest and while working, measured on a large library, so each install's range is wider and more honest. (DASH-405)
- **The plug-ins collection needs this release:** Most plug-ins in TheMightyTRex/starboard-plugins now ask for plug-in API 1.8 to 1.13, which this release brings; Starboard 0.16.5 and earlier had plug-in API 1.1.

### Removed
- **Note an issue:** The old Note an issue tester has gone; Send feedback replaced it. Notes it saved are still listed in Settings, General, Logs and feedback. (DEV-05)
- **Storyarr:** Storyarr, retired on 11 November 2026, is no longer offered by Install apps or the set-ups. A server that already runs it keeps it and still updates. (DASH-405)

### Fixed
- **An update could stop at its backup:** On a server with plug-ins, ./update.sh stopped before updating anything, because each plug-in's own data folder belongs to the plug-in's user and could not be read for the backup. The backup now leaves those folders out (the plug-ins' settings are still in it), and going back after a failed start keeps them with their plug-in. Updates from this version on use the fixed script.
- **Bringing in books, audiobooks and radio:** Bringing in audiobooks and books sends the quality profile Reelix needs, and their matches read well in the list; radio shows match only when the titles agree, with English stations first. (DASH-392)
- **Issues reported on GitHub:** Download states such as post_processing show as words (#7); a plug-in's Activate sits under its state (#8); Sign out is in the side menu (#9); Manage's rows and the Advanced settings switch line up (#10, #11, DASH-413); two-tone logos are legible (#12, #13); an opened collection takes the page heading with Add missing on its line (#14, #15); and Discover's buttons line up, its rows with arrows and fades (#16, #17).
- **Apps on the VPN after Gluetun restarts:** Apps on Gluetun's network rejoin it after Gluetun restarts or is made again, and the VPN apps check runs every 5 minutes whether or not Alerts is active. (DASH-394)
- **Accessibility:** 48 findings from the accessibility check are fixed, and a screen reader keeps its place: a page drawn again never sends focus to the top, whole lists are no longer read out, form slide-outs start in their first field and Show more moves to the first new row.
- **Backups and moves that fail:** A full backup that fails sends the backup alert and leaves no part copy behind. When qBittorrent stops accepting sign-ins after wrong passwords, the move says so, for how long and how to clear it, and the steps after a stopped move say they did not start. (DASH-78)
- **Plug-in pages:** A saved setting reaches a running plug-in at once, a button without an ID works, no stray null shows on pages with no introduction, and the Catalogue no longer scrolls sideways on a phone. (DASH-357)
- **API checks:** The API description, its reference, the contract tests and every example plug-in are checked in one command on every push; the description had fallen behind the routes. (DASH-281)

### Security
- **Folders checked where they are used:** The folder picker follows links and refuses a folder outside the usual places (a link under /mnt to /etc is refused), and a plug-in's folder must sit directly in Starboard's plug-ins folder. (code scanning)
- **Passwords kept out of logs:** The set-up password is hidden from every log line, even when an app repeats it in an error message. (code scanning)
- **Exact addresses for YouTube and Spotify:** A link counts as YouTube or Spotify only when its host is exactly theirs, so a link that mentions spotify.com in its path is not taken as Spotify. (code scanning)
- **No slow checks on crafted input:** The TMDB key check and the check of a plug-in's settings values (code scanning #53) no longer slow down on long crafted input: a 210 KB value is checked at once. (code scanning)
- **TLS 1.2 for news servers:** Connections to a news server over SSL need TLS 1.2 or newer. (code scanning)
- **Plug-ins see only what you approve:** A plug-in's key reads only what you approved when you added it, catalogue versions are checked against their checksums, and a plug-in that adds files to your media runs as the media folder's owner, never as root. (DASH-330, DASH-410)
- **API keys that cannot change your server:** No API key can change settings, keys, plug-ins or the install; each change made with a key is in the audit log; and the log a key can read has addresses, names and keys taken out. (DASH-274, DASH-76)
- **Backups and keys stay private:** Full backups are encrypted (AES-256-GCM) with a password Starboard never stores; a share's password and an rclone set-up stay in Starboard's own folder, never in a backup or sent to the page; site keys typed for a move are never stored or logged; and the rclone set-up handed to a copy is readable by Starboard alone (found by this release's scan). (DASH-260, DASH-380, DASH-128)
- **Checks:** The unit tests (also as another user), the browser journeys, the accessibility checks, the API contract tests and example plug-ins, the help check, the private details check and the full security scans, with CodeQL, ran on this release.

## [0.16.5] (11 November 2026)

### Added
- **Audiobooks and books already on disk:** Library, Audiobooks and Library, Books bring in the author folders already on disk through Reelix, each author matched on Open Library and following only the books you have, so Reelix never wants everything an author wrote. A folder is ticked only when the match is certain; the rest wait for you. Also in Still to set up.
- **Styles that change more:** A style from a plug-in may now also set the side menu, panel headers, the chosen button, count badges, status messages, chart colours and the logo, a heading font and weight, a thicker focus ring, more shadows, gradients and soft glows, textures (grain, dots, grid, lines), glass panels and rounded buttons and fields. Every colour text can sit on is checked for contrast (WCAG 2.2), glass panels as they look over the page behind them; Display's high contrast and a device set to reduce transparency turn the effects back to solid colours. Styles 1.1.0 uses them, with five new styles. Help: [Change text size, theme and other display settings](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/display-and-accessibility.md) and [Add a plug-in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-a-plugin.md).

### Changed
- **Plug-in API 1.1:** Plug-ins may ask for starboard_api >=1.1 to use the wider styles; plug-ins made for 1.0 work as before.

### Security
- **Image packages:** The image now takes every Alpine package's fixed version when it is built. This one fixes 16 high and 5 medium problems in krb5-libs (fixed in 1.22.3), found by the release's security scan.
- **Checks:** The unit tests (also as another user), the browser journeys, the API contract tests, the help check, the private details check, the design system copy check, the screenshots and the security scans ran on this release.

## [0.16.4] (10 November 2026)

### Added
- **Reset style:** Display has a Reset style button under the style list, and Settings, General has a Style section saying which style this browser uses, with Reset style and Choose a style. Reset style goes back to Starboard's standard colours and keeps your other Display choices. Help: [Change text size, theme and other display settings](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/display-and-accessibility.md).

### Fixed
- **Live TV guides that ran out:** Samsung TV Plus's guide covers about ten hours, so refreshing once a day left its channels empty by the evening. A guide is now fetched again when it has under 12 hours left, and Jellyfin reads new guides straight away. Help: [Set up free Live TV in Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-live-tv.md).
- **Each guide with its own channels:** With every guide set for every channel list, Jellyfin took programmes from the first guide only. Live TV now links each guide to its own list in Jellyfin, and puts right set-ups made before. Help: [Set up free Live TV in Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-live-tv.md).
- **Display's Reset left the style ticked:** Reset in Display now also unticks a style from a plug-in.
- **Bringing in radio shows looked stuck:** Finding your radio shows on Reelix's sources searched one show after another, which could take minutes with nothing on screen. It now searches five at once, ten to a page, and the button says it is finding them. Help: [Follow radio shows and podcasts](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/follow-radio-shows.md#bring-in-shows-you-already-have).

### Security
- **Checks:** The unit tests (also as another user), the browser journeys, the API contract tests, the help check, the private details check, the design system copy check and the security scans ran on this release.

## [0.16.3] (10 November 2026)

### Added
- **Radio shows you already have:** Library, Radio brings in the radio shows already in Audiobookshelf's Radio library: Starboard finds each one on Reelix's radio sources, ticks it when the title is the same, adds it, and asks Reelix to search for the episodes you do not have. Settings, Reelix, Radio connects Reelix to that library first, with the folder Audiobookshelf itself reports. Help: [Follow radio shows and podcasts](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/follow-radio-shows.md#bring-in-shows-you-already-have).

### Fixed
- **Still to set up keeps steps you did elsewhere:** Add a TMDB key and Point Reelix's radio at Audiobookshelf now go once Reelix has them, wherever they were done, not only from the set-up wizard. Radio is one step instead of two.
- **Folders of shows already in your library:** When bringing in films or series from disk, a folder whose match is already in your library (in another folder) says so and is unticked. Unticked folders are left out and no longer counted on Still to set up.
- **Radio set-up on older servers:** Set-up pointed Reelix's radio at /media/radio even where Audiobookshelf uses another folder, such as /radio; it now uses the folder Audiobookshelf reports.

### Security
- **Checks:** The unit tests (also as another user), the browser journeys, the API contract tests, the help check, the private details check, the design system copy check and the security scans ran on this release.

## [0.16.2] (10 November 2026)

### Changed
- **TV networks as a grid:** Library, TV, Networks shows each network as a square card with its logo, its name and how many series it has; a network's own page shows its logo too. Help: [Browse your library](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/browse-your-library.md).
- **The A to Z bar:** Letters with titles are filled buttons and letters with none are plain grey, so you can see at once which letters have anything.

### Fixed
- **Posters slow to show:** Starboard keeps a poster for every item in every library (it used to keep 400, fewer than a larger library has), fetches missing ones in the background when a list is rebuilt, and no longer lets the browser remember a busy image site as no picture for an hour. Reported in issue #5.
- **Network logos cut off:** A wide logo now fits inside its card, and logos are drawn in greys rather than flat black, so white words inside a shape (Cinemax, ABC) stay readable. Reported in issue #4.

### Security
- **Checks:** The unit tests (also as another user), the browser journeys, the API contract tests, the help check, the private details check, the design system copy check and the security scans ran on this release.

## [0.16.1] (10 November 2026)

### Added
- **The set-up helper with updates:** A server set up before 0.16.0 gets the set-up helper with this update, and later updates keep it. ./install.sh --no-starter turns it off for good, until ./install.sh --starter. Help: [Change what Starboard can access](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-what-starboard-can-access.md#the-set-up-helper).

### Fixed
- **Memory that grew with use:** Starboard kept every answer it had fetched for each search, item page and calendar range until it restarted, so its memory grew the more it was used. It now forgets answers once they are out of date and keeps at most 200. On the example server, 2,000 searches no longer add any memory.

### Security
- **Checks:** The unit tests (also as another user), the browser journeys, the API contract tests, the help check, the private details check, the design system copy check and the security scans ran on this release.

## [0.16.0] (10 November 2026)

### Added
- **Nothing to set up outside Starboard:** The installer adds Docker when it is missing, Starboard reads each app's API key itself (Jellyfin, Audiobookshelf, Bazarr, NZBGet and others), and a small set-up helper on the server starts the apps and makes the set-up's changes, so the Run first window can close. Help: [Change what Starboard can access](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-what-starboard-can-access.md#the-set-up-helper).
- **Make the change now:** The set-up's last page makes its change to the server for you, after your Starboard password, with a progress bar and the installer's words live in a slide-out.
- **Still to set up, done in place:** Each of Starboard's own steps opens its page inside the slide-out, at the right part, so the set-up is done there; Next step checks again and drops a step that is done. Help: [Finish what is still to set up](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/finish-setting-up.md).
- **Picture quality in full:** Settings, Reelix, Picture quality: choose a level, see what it does in plain words, and under Advanced settings put its qualities in order, tick the ones to accept, move Stop upgrading here, and set extras to Prefer, Neutral or Never. Help: [Change Reelix's settings in Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-reelix-settings.md).
- **The folder picker:** Folders are chosen with Browse, and each one is checked as you type: whether it is there, which disk it is on and how much is free.
- **App logs:** System, Logs shows each app's own log, so Dozzle is no longer needed. Help: [Read the log and report a problem](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/read-the-log.md).
- **New releases in Alerts:** A short weekly line through Alerts when a new Starboard is out. Help: [Activate alerts](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/activate-alerts.md).
- **Graphics chip found everywhere:** The browser set-up also finds an Intel or AMD graphics chip for Jellyfin when Starboard runs in Docker.
- **A simpler help centre:** Every article checked against this version, simpler, and linked to the exact part of each area it mentions, with six new articles: Find a setting, Finish setting up, Get what is missing, Live TV channel will not play, Use Starboard's API and Use the dashboard. Help: [Starboard help centre](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/README.md).
- **Plug-ins in their own place:** The plug-in collection lives at github.com/TheMightyTRex/starboard-plugins, with each plug-in's install address and zip. Help: [The plug-in collection](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/plugin-collection.md).

### Changed
- **Add-ons:** Dozzle, Wizarr and Dispatcharr are add-ons you tick in Install apps, not part of the Full install. Help: [Basics, Full install and Everything: what each one has](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-types.md).
- **The setup code:** Filled in from the installer's link, it is read only, with a note that Starboard uses it to continue.
- **Run one command:** When a command is still needed, it always shows, and the page says to run it in a terminal on the server.

### Fixed
- **Out-of-date words:** Thirteen places in Starboard's pages said where things used to be, such as Send feedback in the corner; they say where things are now, and links to parts under Advanced settings show those parts.
- **Settings, Reelix with Reelix Lite:** The word null no longer shows between Basic settings and Sites to search.
- **Pages in a slide-out:** The upgrade guide opened inside Starboard only on its first visit; it now opens every time.

### Security
- **Checks:** The unit tests (also as another user, as GitHub runs them), the browser journeys, the API contract tests, the help check, the private details check, the design system copy check and the security scans ran on this release. The set-up helper runs as your user and cannot use sudo.

## [0.15.5] (10 November 2026)

### Added
- **Send feedback in the side menu:** Feedback is now an item at the foot of the side menu, and on a phone a row in the menu, instead of a button floating over the page. Pages with no side menu, such as the set-up, keep the button in the corner. Help: [Send feedback about a page](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/send-feedback.md).

### Fixed
- **The ready-made image:** The ready-made Starboard image builds again. Since 0.15.2 a test that only passed on one computer stopped GitHub building it, so installs from the image stayed on 0.15.1. Help: [Install Starboard from the ready-made image](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-from-the-ready-made-image.md).

### Security
- **Checks:** The unit tests, the browser journeys, the API contract tests, the help check, the private details check and the security scans ran on this release.

## [0.15.4] (10 November 2026)

### Added
- **Still to set up, one at a time:** Go through them opens a slide-out that walks through each thing left to set up, with Do it now, Skip, Ignore, Done and Next step. It also opens by itself once in each browser session while anything is left.
- **Plug-in install addresses and downloads:** The plug-in collection in the help centre now gives each plug-in's install address, to paste into Add a plug-in, and a zip to download. The Styles plug-in lives in Starboard's own repository, under plugins-collection. Help: [The plug-in collection](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/plugin-collection.md) and [Add a plug-in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-a-plugin.md).

### Fixed
- **Links to apps in Still to set up:** Links in Still to set up, such as Tell Tdarr what to convert, open at the address you opened Starboard at, instead of 127.0.0.1, which another device cannot reach. Help: [Open Starboard from a phone or another computer](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/open-from-another-device.md).
- **Waiting for Linux's updates:** Run first no longer waits for Ubuntu's always-running shutdown helper as if it were updates, and its bar now says what is installing, how many are done and how much is downloaded. Help: [Set up everything with the Run first script](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first.md) and [RF-12](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md#rf-12).
- **Done on guided steps:** Done on a guided step, such as Tdarr's, now saves instead of failing.

### Security
- **Checks:** The unit tests, the browser journeys, the API contract tests, the help check, the private details check and the security scans ran on this release.

## [0.15.3] (10 November 2026)

### Fixed
- **Built-in plug-ins follow Starboard's updates:** Each time Starboard starts, its built-in plug-ins, such as Live TV, are set up again from the new version and started again, so they get its fixes.

### Security
- **Checks:** The unit tests, the browser journeys, the API contract tests, the help check, the private details check and the security scans ran on this release.

## [0.15.2] (10 November 2026)

### Added
- **Send feedback everywhere:** Send feedback, with Snaglist 0.4.0 and its QR code reports, is now on every page by default; deactivate it in Settings, General. Help: [Send feedback about a page](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/send-feedback.md).

### Fixed
- **Region and language in Settings, Reelix:** Saving Information with Region empty no longer fails with "not in the form it needs"; Language of details and Region are now lists with plain names, one choice each, as Reelix uses. Help: [Change Reelix's settings in Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-reelix-settings.md).
- **Plug-in data folders:** Starboard makes each plug-in's data folder for the user the plug-in runs as, so a plug-in can save its work; Live TV's first run on a real server could not.
- **Plug-in cards and buttons:** Starboard finds a plug-in at its address when it uses the computer's own network, so cards and buttons such as Run Live TV now answer.
- **Built-in plug-ins' health:** Built-in plug-ins check their own health instead of Starboard's, so Docker no longer marks them unhealthy.

### Security
- **Checks:** The unit tests, the browser journeys, the API contract tests, the help check, the private details check and the security scans ran on this release.

## [0.15.1] (10 November 2026)

### Fixed
- **Live TV's move:** Starboard's container now knows where the Live TV folder is on the computer, so Live TV moves into its plug-in as 0.15.0 meant to. Help: [Set up free Live TV in Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-live-tv.md).
- **Live TV and newer Jellyfin:** Live TV sends Jellyfin's key the way Jellyfin 10.11 and later expect, so it can add its channels and guides there. Help: [Set up free Live TV in Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-live-tv.md).
- **No channels twice:** When Live TV moves, it reads the folder from Jellyfin's own tuners, so it never adds the same channels again under another path. Help: [Set up free Live TV in Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-live-tv.md).

### Security
- **Checks:** The unit tests, the browser journeys, the API contract tests, the help check, the private details check and the security scans ran on this release.

## [0.15.0] (10 November 2026)

### Added
- **Live TV as a plug-in:** Live TV comes with Starboard as a built-in plug-in: add it in Settings, Plug-ins, with its own card, settings and Run Live TV now. It runs locked down on Starboard's own image. Help: [Set up free Live TV in Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-live-tv.md) and [The plug-in collection](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/plugin-collection.md#live-tv).
- **Waiting for Linux's updates:** Run first waits with a progress bar while Linux installs its own updates, and tries again by itself if they start part-way, instead of stopping with error RF-12. Help: [Set up everything with the Run first script](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first.md) and [RF-12](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md#rf-12).

### Changed
- **Your Live TV moves by itself:** If Live TV was on, Starboard moves it into the plug-in on its first start, with the same settings and folder; Jellyfin's channels and guides do not change. Where the plug-in cannot run, Live TV stays in Starboard as before. Help: [Set up free Live TV in Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-live-tv.md).

### Security
- **Checks:** The unit tests, the browser journeys, the API contract tests, the help check, the private details check and the security scans ran on this release.

## [0.14.1] (10 November 2026)

### Added
- **Choose now:** When an upgrade has something to choose, Choose now opens those choices in a slide-out over the page you are on; Open as a page still opens the full guide. Help: [Update Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-starboard.md#after-the-update).

### Fixed
- **API error links:** The links in the API's error answers open the new errors page in Starboard's repository.

### Security
- **Checks:** The unit tests, the browser journeys, the API contract tests, the help check, the private details check and the security scans ran on this release.

## [0.14.0] (10 November 2026)

### Added
- **Plug-ins:** Settings, Plug-ins adds a plug-in from its address, its file or its own installer, shows what it may do with a risk level and its test results first, and activates, deactivates or removes it, keeping its folder. Help: [Add a plug-in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-a-plugin.md) and [What a plug-in can change](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/what-plugins-can-change.md).
- **Styles from plug-ins:** A plug-in can add styles to Display, which Starboard checks for accessibility in light and dark and draws itself; the Styles plug-in has eight, each with a picture to choose from. Help: [The plug-in collection](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/plugin-collection.md#styles).
- **Plug-in tester:** Test a plug-in lists every issue with where it is and how to fix it, and always tests accessibility; the same tests run before any plug-in is added. Help: [Add a plug-in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-a-plugin.md#test-a-plug-in).
- **Plug-in cards:** Plug-ins can add cards to the dashboard that show a number, a list or a status, asked at most once a minute. Help: [Write a plug-in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/write-a-plugin.md#dashboard-cards).
- **Starboard's API:** A read-only API at /api/v1 for other apps, scripts and AI assistants, with its own keys made in Settings, Security and a published description.
- **The dashboard:** A dashboard of cards is the first page after signing in, in four layouts, with Edit dashboard to add, size and move cards.
- **Library actions:** Film and series pages have Get it, Follow, Stop following, Delete, Choose a download and watched or not watched from Jellyfin. Help: [Browse your library](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/browse-your-library.md).
- **Wanted, History and Issues:** Wanted shows what is missing or below the quality wanted, with Search; History and Issues are real pages; Requests shows Reelix's own requests.
- **Download now:** Wanted items can download straight away, outside download hours.
- **Basic and advanced settings:** Every Settings page opens on its basic settings, with an Advanced settings switch for the rest.
- **Settings, Downloads:** A new page for the VPN, the Usenet server and download hours, with Test buttons.
- **Reelix's settings, backups and logs:** Settings, Reelix covers its basics, folders, information, files and requests; System has Reelix's backups and log; Reelix can update automatically, off until you switch it on. Help: [Change Reelix's settings in Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-reelix-settings.md).
- **YouTube and Spotify:** With the full version of Reelix, downloads from a YouTube or Spotify link, with Connect Spotify. Help: [Switch between the two versions of Reelix](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/switch-reelix-version.md).
- **Apps set up for you:** Jellyfin, Audiobookshelf, Jellystat, qBittorrent, Bazarr and Gluetun are set up by Starboard, and Live TV's channels and guides are added to Jellyfin by itself. Help: [Install apps with Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-apps.md).
- **Guided steps:** The set-up checklist has short guided steps with Done for Tdarr, Wizarr, Dispatcharr and Soulseek.
- **More apps:** Soulseek through slskd and the No-IP updater in Install apps; FlareSolverr is offered only when a site needs it.
- **The graphics chip:** Jellyfin uses an Intel or AMD graphics chip to convert video when the computer has one.

### Changed
- **One set-up in each place:** The browser and terminal set-ups ask the same questions in the same order, including the TMDB key, the Usenet server, sites to search and the VPN.
- **First set-up only:** A new Starboard shows only the set-up until it is finished.
- **Wizarr and Dispatcharr:** They are add-ons in Install apps instead of part of the Full install. Installs that have them keep them. Help: [Basics, Full install and Everything: what each one has](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-types.md).
- **Long lists:** Library walls, Wanted and History load more as you near the end.
- **Plug-in words:** Plug-ins are activated and deactivated, in the house style.

### Fixed
- **Test scripts after the dashboard:** The help pictures, screenshots and browser journeys wait for the dashboard after signing in.

### Security
- **Settings by risk:** Each general setting has a level of access; network access, secure cookies, session length and the alert channel can never be changed by an API key.
- **Addresses Starboard calls:** Link-local and cloud metadata addresses are refused, and a request carrying an app's key never follows a redirect to another server.
- **Sign out everywhere:** It now asks for the password, so a session someone else has cannot sign everyone out. Help: [Sign out everywhere](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/sign-out-everywhere.md).
- **API keys:** Keys are shown once, stored only as a SHA-256 hash, sent only in a header, and every change is in an audit log.
- **Plug-ins locked down:** Plug-ins never get the Docker socket, the host network, devices or other apps' folders; containers are read only, without capabilities, not root and limited in memory and processor. Help: [What a plug-in can change](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/what-plugins-can-change.md#what-a-plug-in-can-never-do).
- **Checks:** The unit tests (600), the browser journeys (66), the API contract tests, the help check, the private details check and the security scans ran on this release.

## [0.13.2] (9 November 2026)

### Added
- **Update in the side menu:** the version is now at the bottom of the side menu, and when a newer Starboard is out, "Update" with a dot shows above it, linked to About and updates. The footer's About and updates says "(1)" too (DASH-104, DASH-105). Help: [Update Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-starboard.md#find-out-whether-an-update-is-out).

### Changed
- **The footer** is the design system's: Starboard's name and logo, then Help, Release notes, GitHub repository and About and updates, with the TheMightyTRexUK mark on the right (DASH-104).
- **Reelix's updates come from your fork:** Apps, Updates checks the Lite or full image Starboard installed, from TheMightyTRex's Reelix, and its What is new reads that branch's changelog. Reelix's own check of upstream's releases is no longer shown. Help: [Update your apps](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-your-apps.md#what-is-new-in-reelix).

### Fixed
- **Reelix's logo** now shows on its card on servers where Starboard had looked for an icon before 0.13.1 and found none.

## [0.13.1] (9 November 2026)

### Added
- **Reelix's warnings in Starboard:** Apps, each app's details and System now show Reelix's own warnings, such as a site to search that keeps failing or a download app it cannot reach, each with a link to the place in Starboard that puts it right. Reelix's Sonarr- and Radarr-style health answer is always empty, so Starboard now asks Reelix's own health check (DASH-176, DASH-160).
- **Tdarr on the dashboard:** a Full install's Tdarr is found and shown like the other apps (DASH-221).

### Changed
- **One Reelix card:** Apps shows Reelix once, with the queue, wanted and update of films, series, books and music together, instead of a card for each kind (DASH-256).
- **Reelix's logo** on its card comes from the running Reelix, as the icon collection has none (DASH-255).
- **FlareSolverr** is given to Reelix whenever it is installed, through the VPN when there is one, not only when searches go through the VPN (DASH-219).
- **Reelix never updates itself:** the set-up keeps Reelix's own installing of updates off, because Starboard updates Reelix on Apps, Updates (DASH-187). Help: [Update your apps](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-your-apps.md).
- **Starboard runs Reelix:** the set-up guides, messages and help now send you to Settings, Reelix in Starboard, not Reelix's own pages. The free TMDB key is the one thing still added in Reelix itself, until a later version asks for it (DASH-161). Help: [Change Reelix's settings in Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-reelix-settings.md).
- **SABnzbd in the set-up guide:** the guide no longer asks you to set SABnzbd's folders, API key and Reelix connection by hand on the wrong port; Starboard already does all three (DASH-215).
- **Help for going back to Reelix without YouTube and Spotify downloads** says what stops working (DASH-224). Help: [Switch between the two versions of Reelix](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/switch-reelix-version.md).
- **Accessible mode in the terminal** says "Still working" every 2 minutes during a long job, such as downloading the apps, so a screen reader is never silent for long (DASH-236).

### Fixed
- **Reelix's sites after a restart:** Reelix now starts once the VPN is ready, so its searches no longer fail for five minutes after the server restarts (DASH-262).
- **Apps that keep restarting:** after starting the apps, the installer looks again a few seconds later, so an app that keeps restarting, such as a VPN with a wrong key, is no longer counted as running (DASH-235).
- **A long row of filter chips** on a phone scrolls inside its toolbar, from the design system (DASH-244).

## [0.13.0] (9 November 2026)

### Added
- **Reelix's settings in Starboard:** Settings, Reelix now shows Reelix's sites to search, media servers and download apps, each with its state, and adds, changes, tests and removes them. The forms come from Reelix's own description of each setting, so a setting Reelix adds shows without a Starboard update. Each change asks for Reelix's admin password, signs in to Reelix for that change only and signs out again; Starboard still keeps only a manager key (DASH-154). Help: [Change Reelix's settings in Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-reelix-settings.md).
- **Sites to search:** Install apps and the terminal set-up have a new step, Sites to search, with the same questions in both: a short list of Reelix's public sites, none ticked unless you tick them, and your own Torznab or Newznab address. Settings, Reelix lists every site Reelix knows, with how many searches each has answered (DASH-155). Help: [Choose the sites Reelix searches](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-sites-to-search.md).
- **Searches through the VPN:** with the VPN installed, Reelix's searches go out through Gluetun, as Prowlarr's did, and wait when the VPN is down. Install apps sets it up, and Settings, Reelix has a switch for it. Gluetun's own proxy is activated for this (DASH-133). Help: [Choose the sites Reelix searches](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-sites-to-search.md).
- **Jellyfin and Audiobookshelf in Reelix:** Install apps connects Reelix to them with the API keys Starboard already has, so new files show in them at once. Settings, Reelix, Media servers connects them with one button (DASH-156). Help: [Connect Reelix to Jellyfin and Audiobookshelf](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/connect-reelix-to-media-servers.md).
- **The Library, from Reelix:** **Library** shows everything Reelix holds, as TV, Films, Music, Radio, Books and Audiobooks. Each is a wall of covers, A to Z, with a search for that kind, filters with their counts (such as **Missing** or **Coming soon**), sort (A to Z, Recently added, Year), Covers or List, three cover sizes and **Show 40 more**. The placeholder Library pages are gone (DASH-163). Help: [Browse your library](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/browse-your-library.md).
- **The A to Z list:** a row of letters above each wall. Letters with nothing under them are shown but cannot be chosen, and say so to screen readers. It stays in view as you scroll, marks the letter you are at, and takes one Tab stop: the arrow keys move along it and Enter jumps. A letter further on opens the wall at that letter, with **Show earlier titles** above it. The row comes from the TRex Design System. Help: [Browse your library](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/browse-your-library.md).
- **A page for each title:** a film, series, artist, radio show, book or audiobook opens its own page with its name, what it is, how much of it you have, and its episodes, albums, reading order or collection, then **About**. A series' episodes are grouped by season, the newest open, so a long series is not one long list. Radio shows link to Audiobookshelf to listen. Help: [Browse your library](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/browse-your-library.md).
- **Groups:** **Networks** for TV, **Collections** for films, **Stations** for radio, and **Series** and **Authors** for books and audiobooks, each opening the wall with only that group's titles. Help: [Browse your library](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/browse-your-library.md).
- **Save this view as default:** a changed sort, layout, cover size or filter can be saved as how that kind opens, for your account on every device. **Settings**, **General**, **Library views** lists them, with **Reset Library views**. Help: [Browse your library](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/browse-your-library.md#keep-your-favourite-view).
- **Search opens on your library:** before you type, Search shows what was recently added and each kind with its count. As you type, it searches your library first, then lists what Reelix can find under **Not in your library**, each kind as soon as it is ready, with **Add**, or **Follow** for radio shows and podcasts (DASH-162). Without Reelix, Search looks in Sonarr, Radarr, Lidarr and Readarr as before. Help: [Search for and add films, series, music and books](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/search-and-add.md).
- **Help:** new articles: Change Reelix's settings in Starboard, Choose the sites Reelix searches, Connect Reelix to Jellyfin and Audiobookshelf, and Browse your library; Install apps, Set up in the terminal, Search for and add, and Follow radio shows are updated for the new steps and the new Search. Each has marked-up screenshots.

### Changed
- **PrivadoVPN's link:** In both set-ups, the VPN step's PrivadoVPN link now goes to PrivadoVPN's sign-up page. It is an affiliate link, so the step says so in an Ad note before the list, and PrivadoVPN's line is marked Ad.
- **Adverts in the help centre take turns:** The help centre's advert now shows Newshosting on one page and PrivadoVPN on the next, in turn. Nothing changes while a page is open, and Hide hides both.
- **Search in the side menu** is now a link to the Search page on a computer. On a phone, the search button at the top of the screen and the search box in the menu work as before. The Search page stays in **Discover**.
- **TV's second tab** is now **Networks**, and Radio's **Series** tab is gone: a radio show's series are on its own page.
- **Posters on Coming up and the Library:** the setting in **Settings**, **Performance** now covers the Library's covers too. Help: [Find out what is coming up](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/coming-up.md#show-or-hide-posters).
- **The Library keeps a small list of each kind** in `data/library`, with only what a wall needs: about 210 bytes a film. It is read from disk for each request, never held in memory, rebuilt when you open a kind and it is more than five minutes old, and every 30 minutes while the Library is in use. Nothing runs when nobody uses the Library. With 5,000 made-up items, Starboard held 2.4 to 3.6 MB more memory after using every part of the Library than after opening the old pages, and at most 4.9 MB more while reading Reelix; at idle, 0.7 to 0.9 MB more.
- **Covers come through Starboard at a small size** (TMDB w185 on walls), are kept for a week (at most 400), and a missing picture is not asked for again for a day. Your browser never contacts the image sites.

### Fixed
- **Error numbers when a job does not finish:** In the terminal set-up, a job that did not finish, such as starting the apps, showed no error number in the boxed look, while accessible mode showed IN-33 only among the details. Both now show the number under the problem, with the address of its help on a line of its own, and Report this problem includes it (DASH-152). Help: [IN-33](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md#in-33).
- **The installer's own stops:** The Run first script showed RF-40 whenever the installer stopped, after the installer's own number, so a stop had two numbers, and some of the installer's stops had none. Every stop of the installer and the terminal set-up now has its own number (new: IN-35 to IN-38), and the Run first script ends on that number. RF-40 is kept for an installer that stopped without one, and stopping it yourself with q or Ctrl+C is no longer shown as an error (DASH-147). Help: [RF-40](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md#rf-40).
- **Waiting for the apps to answer:** After starting the apps, the terminal set-up waited the full two minutes, with nothing new on the screen, for apps that had not started, such as qBittorrent behind a VPN that had not connected. It now waits only for the apps that started, and Starboard adds the others itself once they answer (DASH-151).
- **The installer's sudo question after Run first:** On systems without `sg`, the installer starts itself again with your new Docker access through sudo, and sudo asked for your password with no word of why. It now says why first.
- **Long answers in accessible mode:** In the Run first script and the installer, accessible mode printed each answer of a question on one line, however long, so in an 80 column window the last letter ran onto a line of its own. Answers now wrap between words inside the window, the rest set in under the number.
- **The last page in accessible mode:** When the set-up in the terminal asked to change this computer, such as for disk health, the Run first script ran the installer again without accessible mode, so the very last page came back with boxes. That run is plain too now.
- **Docker access on Ubuntu 26.04:** When the installer starts itself again with your new Docker access through sudo, Ubuntu 26.04's sudo (sudo-rs) dropped all of Starboard's settings, so the second run lost accessible mode and the Run first script lost the installer's error number. The settings now go across by name.
- **The last card in a narrow window:** At the end of the set-up in the terminal, a window 60 columns wide cut the card's labels short, such as "On your other devic", and a long folder ran past the card's edge. In a narrow window each label now has its own line with the value under it, and a word too long for the line is broken inside the card.
- **The VPN list at 80 columns:** In the set-up in the terminal, PrivadoVPN's address in the VPN list ran past the right edge of a window 80 columns wide. When an address is too wide for its column, each provider's address now goes on the line under its name.
- **Keys pressed while a job runs in accessible mode:** An Enter pressed while a job ran answered the next question with its default. It is now thrown away when the job ends, as in the boxed look.
- **Live TV channels that would not play:** Jellyfin's FFmpeg refuses Live TV pieces whose address has no file ending, such as the ad links on Samsung TV Plus channels like U&Laughs, so 107 channels stopped playing. Install apps now runs Jellyfin's FFmpeg through a small Starboard file, `jellyfin/ffmpeg-wrap/ffmpeg` in your settings folder, which allows those addresses for Live TV only. Your library files and On demand links are played as before. Starting the apps, from Starboard, from the installer or by taking over your apps, puts the file in place, so running the guide again keeps the fix (DASH-169).
- **Error IN-34:** If the installer cannot put that file in Jellyfin's settings folder, it stops with error IN-34 rather than start a Jellyfin that cannot find FFmpeg. Help: [IN-34](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md#in-34).
- **Taking over Reelix while it reports a problem:** Reelix says it is unhealthy while a download app it was given cannot be reached, which is often what the takeover is about to fix. Starboard now carries on instead of waiting for it. Help: [Take over the apps you already run](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/take-over-your-apps.md).
- **Old apps left on the Apps page after a takeover:** apps added before Starboard marked its entries were not recognised, so Radarr and the others stayed on the Apps page. They are now found by their kind or name and taken off. Reelix's own entries are kept. Help: [Take over the apps you already run](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/take-over-your-apps.md).

### Security
- **Only image sites:** Starboard fetches covers only over https from TMDB, Open Library and Cover Art Archive, or from Reelix itself, and follows a redirect only to another of those sites. Adding from Search sends Reelix only the identifier from Reelix's own lookup and the choices in the panel.

## [0.12.2] (8 November 2026)

Moving your apps into Reelix works with any qBittorrent user name, and each step says what happened under its own buttons.

### Fixed
- **qBittorrent's user name:** Moving your apps into Reelix signed in to qBittorrent as admin, so a qBittorrent with another user name refused the right password. Starboard now reads the user name from qBittorrent's own settings, shows it, and gives it to Reelix. Help: [Move from Radarr, Sonarr and the others to Reelix](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/move-your-apps-to-reelix.md).
- **Messages under each step:** On Apps you already run, what happened after Show what moves, Move them into Reelix or Take over my apps appeared at the end of the section, out of sight. Each step now says it under its own buttons.

### Security
- **One line of qBittorrent's settings:** Starboard reads only qBittorrent's user name from its settings file, into a private temporary folder that it removes straight after.

## [0.12.1] (8 November 2026)

Reelix's set-up finishes after a start from the browser, and can be finished from Settings, Reelix.

### Added
- **Finish setting up Reelix:** When Reelix runs but its set-up did not finish, Settings, Reelix shows Finish setting up Reelix: your password makes its admin account, Starboard's key, its folders and its download apps. Your install sends you there when it is needed. Help: [Take over the apps you already run](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/take-over-your-apps.md).

### Fixed
- **Reelix set up after a start from the browser:** Reelix stayed waiting for its admin account when Install apps started the apps from the browser, because only the installer read its one-time set-up token. Starboard now reads the token from Reelix's log itself, through its Docker access.

### Security
- **Only the logs it needs:** Starboard reads only the Reelix log, and qBittorrent's only when it installed qBittorrent itself; the token and password go in data/stack/reelix-setup.json, which only you can read and which is removed once the set-up is done.

## [0.12.0] (8 November 2026)

Take over the apps you already run, move them into Reelix, and roll back if you need to.

### Added
- **Take over the apps you already run:** On a server set up by hand, Settings, Your install, Apps you already run takes your apps into Starboard. Their settings are copied, never moved, and each keeps its ports, the folders it uses, its devices, its own settings, its version and whether it runs through the VPN. Help: [Take over the apps you already run](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/take-over-your-apps.md).
- **Move your apps into Reelix:** The same page moves Radarr, Sonarr, Lidarr, Readarr, Prowlarr and Seerr into Reelix through Reelix itself, with each key read from the app, the keys Prowlarr hides read from its database, and qBittorrent connected with its password. Help: [Move from Radarr, Sonarr and the others to Reelix](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/move-your-apps-to-reelix.md).
- **Roll back or keep it:** Before anything stops, Starboard tags every app version and copies your Compose file and its own set-up. Roll back starts your old apps again exactly as they were; Keep it puts the way back aside without deleting anything. Help: [Take over the apps you already run](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/take-over-your-apps.md#roll-back).

### Changed
- **Your install keeps what each app relies on:** A later change in Your install keeps the ports, folders, devices and settings of apps Starboard took over, from data/stack/kept.json. Help: [Change your install](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-your-install.md).

### Fixed
- **Reelix problems on the page:** When Reelix answers with a problem, the page now says what Reelix said, instead of Something went wrong.
- **Coming up on a phone:** With many filter chips, such as Reelix radio, the page scrolled sideways on a phone. The chips now scroll in their own row.

### Security
- **Password for every change:** Taking over, rolling back, keeping and moving into Reelix each ask for your password again, and run one at a time with the other changes to your apps.
- **Secrets stay private:** Passwords and keys an app had in its Compose file go only in data/stack/.env, which only you can read; data/stack/kept.json holds their names, never their values. Prowlarr's database is read into a private temporary folder and removed straight after.
- **Old folders are never written to:** The takeover only reads your old settings folders, refuses a settings folder inside one of them, and never copies over a folder that has files.
- **zlib in the image:** The image takes Alpine's zlib 1.4 when it is built, which fixes CVE-2026-4738 (medium) in the base image's zlib 1.3.2.
- **Reelix joins your networks only for the move:** To read your old apps, Reelix joins their Docker networks for the move and leaves them afterwards, even when the move fails.

## [0.11.0] (8 November 2026)

Radio in Starboard, one terminal frame with error numbers, help in slide-outs, and the fixes from the terminal checks.

### Added
- **Radio in Starboard:** Install apps has a Radio group, which makes the radio folder and sets it up in Reelix. Episodes of the radio shows and podcasts you follow show in Coming up, radio downloads show in Downloads, and Discover links to the same search in Reelix radio. Help: [Follow radio shows and podcasts](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/follow-radio-shows.md).
- **One frame for the terminal:** The installer and the Run first script draw in the same frame, follow the same terminal rules, and redraw when the window changes size while a question waits.
- **Error numbers in the terminal:** Every way the Run first script and the installer can stop has an error number, such as RF-11, on a line of its own with the address of the help page that explains it. Help: [Run first and installer error numbers](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md).
- **Help in slide-outs:** Help with this step opens the help article in a slide-out beside the set-up, with square help icons, instead of a new tab.
- **Help pictures for the terminal:** Run first, the terminal set-up and the error numbers each have three marked-up pictures, and Install apps has pictures of what to set up, the VPN step and the Check table.

### Changed
- **Install apps:** The VPN step lists each provider with its site, required answers have a star, the Check table is tidier, and starting the apps shows how many are installed, then running. Help: [Install apps with Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-apps.md).
- **Numbered answers:** Yes or no questions in the terminal have numbered answers with the recommended one first, in place of [y/N].
- **App by app after Basics:** Choosing app by app after Basics starts with the Basics groups ticked.
- **Storage counts radio with audiobooks:** A folder named radio or podcasts now counts as Audiobooks and radio, not Everything else. Help: [Check free space and what is using it](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/check-storage.md#sort-the-space-by-type).
- **Storyarr 0.7.0:** Install apps installs Storyarr 0.7.0, which finds radio from torrent and Usenet sources.
- **The Screen logo:** The set-up and sign-in pages, the browser tab and the app use the Screen logo.

### Fixed
- **Run first on newer Ubuntu:** The script stopped with sg: command not found straight after allowing your user to use Docker. It now works without sg.
- **Running the installer straight after Run first:** The installer stopped with IN-22 because the docker group was not active yet. It now starts itself again inside the group. Help: [IN-22](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md#in-22).
- **Keys typed between questions:** Keys pressed while a job runs or between questions no longer move the lines or show a question twice.
- **The sudo password at the end:** Applying the changes asks for your sudo password in the window when sudo has forgotten it, instead of stopping with IN-16. Help: [IN-16](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md#in-16).
- **Text cut at the edge:** Stop messages, the checklist hint, the sign-out line, long questions and help addresses wrap instead of running off the edge.
- **A job that keeps failing:** A failing job is tried three times, then offers Show the details and Carry on.

### Security
- **Checks:** The unit tests and the help check ran on this release, and the terminal set-up was checked on fresh Ubuntu 26.04 machines at four window sizes. Nothing in this release changes what Starboard can reach.

## [0.10.0] (7 November 2026)

Reelix in place of the separate media apps, set up for you; Basics, Full install or Everything; NZBGet; and the fixes from testing on four systems.

### Added
- **Reelix in Install apps:** For a new server, Install apps installs Reelix, one app for films, series, books, audiobooks, music and radio, in place of Radarr, Sonarr, Lidarr, Bookshelf, Prowlarr and Seerr. Servers that run those keep them. Help: [What Reelix is](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/what-is-reelix.md) and [Install apps with Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-apps.md).
- **Reelix set up for you:** After the apps start, Starboard makes Reelix's admin account with your Starboard password, a manager key for itself, the library folders, and qBittorrent with a password of its own, then shows Reelix's queue and calendar on your dashboard.
- **Basics, Full install or Everything:** Both set-ups start by asking which install you want. Basics is Reelix Lite, Jellyfin, Audiobookshelf, subtitles, and qBittorrent and NZBGet through a VPN; Full install adds the full Reelix and more; Everything is every app. An app also brings what it needs. Help: [Basics, Full install and Everything: what each one has](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-types.md).
- **NZBGet:** NZBGet is the Usenet app in every install, lighter than SABnzbd, which Full install and Everything offer instead. Starboard makes up its password, sets its folders and connects it to Reelix, and shows its queue and speed, and pauses it with download hours. Help: [Choose a Usenet provider and add it](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-a-usenet-provider.md).
- **Settings, Your install:** Shows what is installed and changes it either way: a bigger or smaller install, NZBGet or SABnzbd, Reelix Lite or full. Your Usenet servers move across from SABnzbd to NZBGet, and the page explains each step. Help: [Change your install](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-your-install.md).
- **Usenet providers for SABnzbd:** When you choose SABnzbd, both set-ups list some Usenet providers. They are affiliate links, marked Ad, and the step says to download only files you have the right to. Help: [Choose a Usenet provider and add it](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-a-usenet-provider.md).
- **Help for moving to Reelix:** A new help page says what moves from Radarr, Sonarr and the others into Reelix, what does not, and what to type in afterwards. Help: [Move from Radarr, Sonarr and the others to Reelix](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/move-your-apps-to-reelix.md).
- **Passwords kept when the set-up is written again:** Running Install apps again, or changing your install, keeps the passwords Starboard made up for databases and NZBGet, so they keep working.
- **Help centre on the web.** The help is now web pages, one for each article, with search, a menu of every article, On this page beside each article and the same display settings as the app, at themightytrex.github.io/starboard/help. Help buttons, the set-ups' Help with this step and the terminal's ? help open the article for what you are doing.
- **New help pages.** How Starboard keeps your server safe, What Reelix is, Everything Starboard does, and What the installer asks.
- **Still starting.** For 15 minutes after apps start, the Apps page says they are still starting instead of showing them as not responding.

### Changed
- **One step list for both set-ups:** The browser and terminal set-ups read the same step names and order, and offer the recommended answer first.
- **Install apps explains Reelix:** Start here and the connect guide describe Reelix, a TMDB key and the sites to search, instead of the separate apps.
- **No affiliate note on the VPN step:** The terminal set-up said some VPN providers had affiliate links in the help; none do, so the note is gone.
- **A shorter README.** The README now has the quick start, what Starboard does, the three installs, Reelix, installing and security, each linked to the help centre.
- **Storyarr 0.6.1.** Install apps installs Storyarr 0.6.1 instead of 0.4.8.
- **One password in the browser set-up.** The password you type to write the files is used again to start the apps.

### Fixed
- **A fresh install ended with no apps running:** Without Docker access for Starboard, the apps were written but never started. The installer now starts them, and the browser set-up asks the Run first window to.
- **Only some apps reached the dashboard:** Starboard looked for new apps the moment they started. Both set-ups now keep looking until the list stops growing.
- **Sign out and back in:** On a fresh system the installer's second pass ran outside the new docker group and stopped. It now runs inside it.
- **Keys pressed together:** Over SSH, several key presses could arrive at once and the tick list ignored them. Each key is now read in turn.
- **Text cut at 80 columns:** The installer's explanations, long questions and Docker's messages now wrap at spaces.
- **Jellystat's database:** Starboard changed the owner of the database's folder while it was setting up, so Jellystat could never connect. Database folders are now left alone.
- **A download that broke off:** A broken download stopped every app. The installer tries again twice, and the terminal set-up offers Try again or Carry on without them.
- **Ubuntu 26.04's sudo:** Ubuntu 26.04 shows a star for each letter of the password; the help said nothing shows. Help: [The terminal: typing commands](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/the-terminal.md#when-a-command-asks-for-your-password).
- **qBittorrent 5.1.** Reelix is connected to qBittorrent again: qBittorrent 5.1 answers a right password differently, so the set-up said it was wrong.
- **NZBGet on the dashboard and in Reelix.** NZBGet is found and added to the dashboard, its downloads finish in the media folder, and series go to a tv category Reelix uses.
- **SABnzbd.** SABnzbd works as the Usenet app: its own port 8085 beside qBittorrent behind the VPN, the names Reelix uses, downloads in the media folder, a key Starboard made up, and its newer address for Starboard's checks.
- **Changes without Docker access.** After you run the command Settings, Your install shows, Starboard finishes the change: Reelix, the dashboard and moving your Usenet servers. Help: [Change your install](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-your-install.md#if-starboard-has-no-docker-access).
- **Ports kept.** Changing your install, or running Install apps again, keeps every app on its port instead of moving it to the next one up.
- **Keys pressed while Run first works.** Pressing Enter while a step runs no longer repeats the progress bar down the window.

### Security
- **Checks:** Tests, browser journeys, the help check and the private details check ran on this release. Reelix gets a manager key, never an admin key, and its one-time set-up token is deleted once used.
- **A password to write the set-up.** Writing the set-up file needs your password, as starting the apps does, because it decides which apps run on the computer.
- **The set-up file is checked before it starts.** The Run first window and ./install.sh --start-apps check the set-up file with Starboard's own rules before starting anything: only the apps Starboard offers, no privileged containers, and folders inside your settings and media folders.
- **One change at a time, and smaller reads.** Writing, starting and changing the install take turns; Docker answers over 64 MB are refused; old copies of the set-up are capped at ten; qBittorrent's temporary password is removed once used; NZBGet's sign-in goes only to the NZBGet Starboard set up.
- **Scans.** The six security scanners ran on this release; two warnings from the signed-in web scan were checked and found to be false alarms.

## [0.9.2] (5 November 2026)

Releases and Restore in Settings, Help that opens the right article, and a calmer terminal.

### Added
- **Releases:** Settings, Updates, Releases shows every version in its own section, newest first. The one you have is
  open; each shows how many changes of each type it has, then what was added, changed and fixed, in colour, and how to
  go back. Help: [Update Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-starboard.md#find-out-whether-an-update-is-out).
- **Restore:** Settings, Updates, Restore puts back a copy of your settings that Starboard saved, or one from a file,
  and shows the command to go back to the version before. Help: [Restore a saved copy of your settings](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/restore-a-saved-copy.md).
- **Sign out on every Settings page,** beside the page title.

### Changed
- **About and updates is now Update settings,** one of three pages under Settings, Updates.
- **Help opens the right article:** the Help button at the top of each page now opens the help centre article for
  that page, such as Check your disks' health on Disk health, instead of a general part of the help centre.
- **The terminal uses a wide window evenly:** the Run first script and the terminal set-up draw in a column up to 100
  characters wide, centred in a wider window, and move it when the window changes size.
- **Progress bars are drawn once:** each job has one bar, updated in place and cut to the window, so it never repeats
  down the page. When a job fails, its bar stays, marked "did not finish", and the problem and its choices (Try
  again, Show the details, Stop) are below it. Install apps shows a moving bar and the time taken while the apps
  start, in the same way.
- **Choosing several answers in the terminal:** Up and Down move, Space ticks or unticks, Enter carries on. Typing a
  number still works, and plain mode keeps typed numbers.

### Fixed
- **curl installed as a snap:** Docker's installer failed to download ("curl: (23) error on write"), because a snap is
  sandboxed. The Run first script now installs Ubuntu's usual curl beside it and explains the error in plain words;
  Show the details shows more of the log, wrapped, not cut off. Help: [RF-10](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first-errors.md#rf-10).
- **The quick start without curl:** Ubuntu Desktop does not include curl, so the README and the help now give the
  same command with `wget`, which Ubuntu, Linux Mint and Debian include. Help: [Quick start: one command sets up everything](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/guides/quick-start.md).
- **Disk health installs what it needs:** choosing disk health no longer stops with "install smartmontools first":
  the installer installs smartmontools itself (sudo asks for the password), and finds it in /usr/sbin, which is not on
  every user's path. Help: [Check your disks' health](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/check-disk-health.md).

## [0.9.1] (5 November 2026)

Updating works again after a long gap.

### Fixed
- **Updating after a long gap:** `./update.sh` stopped just after "What changed" when more than 30 changes had come
  since your version. It now lists 30 and says how many more. Until you have this version, Update Starboard in the help
  has the steps to update by hand. Help: [Update Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-starboard.md#if-it-does-not-work).
- **Typing the Run first script's command:** the help and README now say that the address is case-sensitive after
  the repository's name, and what a 404 means. The terminal basics page has a new section, Capital letters matter. Help: [The terminal: typing commands](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/the-terminal.md#capital-letters-matter).

### Security
- **Checks:** Trivy, OWASP ZAP (signed out), Gitleaks, Bandit, ShellCheck, Hadolint and CodeQL ran on this release;
  only update.sh and the help changed since 0.9.0's full checks.

## [0.9.0] (5 November 2026)

The Run first script, one order for both set-ups, and a security review of the set-up.

### Added
- **The Run first script:** once Linux is installed, one command sets up everything else. `run-first.sh` shows a
  welcome wizard with the logo, in the terminal set-up's style (heading box, progress bar, menu, help over the
  step), checks for git, Python, Docker, Docker Compose, Docker running and your user allowed to use Docker,
  installs only what is missing after you say yes, downloads Starboard and starts the installer. With a desktop it
  opens the set-up in your browser with the setup code filled in; with none, it carries on in the terminal.
  Accessible mode is asked first, in plain words, and goes on to the installer (`./install.sh --plain`). `--check`
  only reports. Find out more in **Set up everything with the Run first script**. Help: [Set up everything with the Run first script](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/run-first.md).
- **How to start, in both set-ups:** the browser set-up guide and the terminal set-up now start with the same
  question, New install, Move from apps you already run, or Restore a backup, with the recommended answer chosen from
  what Starboard finds on the computer. Restore takes a backup file and restores it after the password.
- **Storage, in both set-ups:** for a new install, where your media goes: this computer's main disk, a separate disk
  or a pool of several disks, with the media folder made for you when the apps start. Install apps uses the folder
  chosen there.
- **Alerts and disk health, and how much Starboard does, in the terminal set-up,** as in the browser.
- **Keyboard help for commands:** The terminal: typing commands now says where `|`, `~`, `\`, `"`, `@`, `$` and `&` are
  on US, UK and Ireland, German, French and Spanish keyboards, and warns that the `¦` key on a UK keyboard is a
  different character. The Run first script's command also comes in a version without `|`. Help: [The terminal: typing commands](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/the-terminal.md#symbols-that-are-in-different-places-on-different-keyboards).
- **Connect to the internet from the terminal:** a help topic for a server with no desktop: check it is online,
  connect a network cable (Debian included), or Wi-Fi with NetworkManager or on Ubuntu Server. The guide from a bare
  computer links to it after installing Linux. Help: [Connect to the internet, by cable or Wi-Fi](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/connect-to-the-internet.md).

### Changed
- **One order for every step,** the same in the browser and the terminal: your password, how to start, storage, your
  apps, VPN, the check, connecting the apps, download hours, alerts and disk health, how much Starboard does. Each
  thing is decided before what depends on it.
- **The installer asks less on a new install:** only your home network and Docker access, and drive pools when there
  is more than one drive. The dashboard's name moves into the set-up, beside the password. Free space for the media
  folder, the Live TV folder and disk health are chosen in the set-up and applied at the end with one installer
  command, which the Run first script runs for you. Help: [What the installer asks, and what each answer means](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/what-the-installer-asks.md).
- **The Run first script fits the window:** the logo is drawn at the size that fits, or left out in a small window;
  below 60 by 20 it uses plain lines and says why; help shows a page at a time; and a change of window size is drawn
  again at once.
- **It works quietly:** sudo asks for the password once, then a bar with an animation shows each job, and the
  installer builds Starboard quietly too. When something fails, it says what happened in plain words and offers to
  try again, show the details or stop.
- **The installer runs inside the Run first script's frame,** as its step 6, and the browser path ends on a Done page
  with the addresses and the setup code.
- **Text in the terminal wraps at any window size:** paragraphs, questions, answers, cards and warnings wrap between
  words, are wrapped again when the window changes size, and wrap in plain mode too. Long answers put their
  description under the name. In a narrow window the menu leaves out its hint so the keys fit.

### Security
- **What the set-up hands to the installer:** the Run first script passes on only the three options the set-up
  writes (free space for the media folder, the Live TV folder and disk health), each folder checked again, and never
  `/`, a system folder or a top folder such as `/home`.
- **The setup code:** read only from a regular file, never through a link, and only as the characters a code has.
- **Files the scripts write:** the hand-over is written to a new file and moved into place; Docker's installer and
  the logs go in private temporary files, not fixed names in `/tmp`.
- **Host names:** Starboard answers only to this computer's own name, alone or with a home-network ending such as
  `.local`, which stops DNS rebinding against a native install.
- **Disk health:** its report folder belongs to root, and the job never follows a link.
- **The first password:** two requests at the same moment cannot both choose it.
- **Checks:** Trivy, OWASP ZAP (signed out, and an active scan signed in), Gitleaks, Bandit, ShellCheck, Hadolint
  and CodeQL ran on this release, after a security review of every set-up wizard. ZAP's two signed-in warnings
  were false alarms, explained in docs/SECURITY-AND-TESTS.md.

## [0.8.0] (5 November 2026)

Set up in the terminal, drive pools, and feedback with a QR code.

### Added
- **Drive pools** (DASH-87): a new **Pool** tab on System, Storage, and a **Your drives** step in the terminal
  set-up. Add a drive to a mergerfs pool (keeping its files, or erasing and preparing it as ext4), balance the
  files by whole folders, take a drive out (its files move to the others first), and make a drive a backup drive:
  parity with SnapRAID (recommended: one drive protects them all) or a nightly rsync copy, whose deleted files go
  to a dated holding folder. A root helper, installed with sudo by `./install.sh`, does the work; Starboard only
  asks. Every change is checked first (a dry run with the exact commands), needs the password again, and erasing
  needs the end of the drive's serial number. `mergerfs.balance` can be chosen when it is installed, and is not
  installed by default. Diagrams in the help explain balancing and what happens without it. Tested in a
  throwaway VM with blank virtual drives (`tools/vm/vm.sh pool debian`). Find out more in **Add a drive to the pool**. Help: [Add a drive to the pool](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-a-drive-to-the-pool.md) and [What a drive pool is](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/what-is-a-drive-pool.md).
- **Set up in the terminal, with no browser** (DASH-86): `./install.sh --terminal` carries on once Starboard is
  running and asks the set-up questions in the same terminal: your password (typed hidden, with no setup code
  needed on the server itself), the apps for your media server (what you want, then the apps, folders and VPN
  details) and download hours. Enter takes the recommended answer, `?` shows help, `b` goes back a step with the
  last answers as the defaults, and `q` stops. It uses Starboard's own API, so every answer is checked as the
  browser checks it. Each step starts on a cleared screen with a heading box ("Starboard | step"), a progress bar
  and a menu on the bottom line; help opens as a box over the dimmed step. With `STARBOARD_PLAIN=1`, `--plain`, a
  small window or no terminal, it prints plain lines that never clear or redraw, which suit software that reads
  text aloud; `NO_COLOR` keeps the boxes without colour. Run it again with `python3 -m starboard.terminal_setup`.
  Find out more in **Set up Starboard in the terminal, with no browser**. Help: [Set up Starboard in the terminal, with no browser](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-in-the-terminal.md).
- **Feedback from the terminal set-up** (DASH-91): `f` at any question sends Snaglist's report about that step,
  in a box over it: what it is about (Snaglist's seven kinds), one or two of Snaglist's questions, then the whole
  report before any choice to send. It is a pre-filled GitHub issue with the step, Starboard's version, the system,
  the window size and the last error. Answers to the set-up, passwords, VPN details and the setup code are never
  in it, and email and network addresses, user names in paths and anything like a key are replaced. Send it as a
  QR code drawn in the terminal (a new standard-library encoder, `starboard/qr.py`), as the link, or saved to a
  file. Plain mode never draws a QR code. After a failure, `r` reports it with the error filled in. Help: [Set up Starboard in the terminal, with no browser](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-in-the-terminal.md#send-feedback-from-the-terminal).
- **What is new in Reelix:** on **Apps**, **Updates**, **What is new** beside **Update** lists the changes in a
  waiting Reelix update, from Reelix's own changelog, under Added, Changed, Fixed and the other kinds of change.
  After Reelix's version goes up, a notice on the Apps page and on Updates says so, with **What is new** for the
  versions it skipped. The changelog is downloaded only when you open What is new, and kept for 6 hours. Find
  out more in **Update your apps**. Help: [Update your apps](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-your-apps.md#what-is-new-in-reelix).
- **A guide from a bare computer:** the help centre's new guide, Get Starboard up and running, goes from
  installing Linux to Docker, then splits into a path for the browser and one for the terminal only. New topics:
  Install Linux on a computer, and Ask an AI assistant to help you set up, with prompts for a chat assistant and
  for one on the server. Help: [Get Starboard up and running, from a bare computer](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/guides/get-up-and-running.md) and [Ask an AI assistant to help you set up](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/ask-an-ai-for-help.md).

### Changed
- **The terminal set-up fits the window:** the heading box, the progress bar and the menu stay in place and only
  the lines between them scroll; the window is measured at every step and when it changes size. The QR code holds
  more of the report the larger the window is: the title in 80 by 24 (with a 2-module edge), a short report in
  80 by 30, the report without its technical details in 140 by 60. The line above the code says what it holds,
  and the whole report is always saved on the server.

### Security
- **The pool helper:** drive pools need a small helper that runs as root, installed only if you say yes in
  `./install.sh`. Starboard can only ask it for a fixed set of jobs, each checked first (a dry run with the exact
  commands), with the password again; erasing a drive needs the end of its serial number.
- **Feedback reports:** a report never holds answers to the set-up, passwords, VPN details or the setup code.
  Answers typed in the open are kept only as keyed fingerprints (HMAC-SHA-256 with a random key for each run), to
  take them out of a report; hidden answers are not kept at all. CodeQL's alerts on this were fixed, and two in
  the screenshot tool (values written into page scripts are now escaped beyond JSON).
- **Checks:** Trivy, OWASP ZAP (signed out, and an active scan signed in), Gitleaks, Bandit, ShellCheck, Hadolint
  and CodeQL ran on this release. One download address is now also checked to be https; ZAP's one signed-in
  warning was a false alarm, explained in docs/SECURITY-AND-TESTS.md.

## [0.7.7] (4 November 2026)

Lighter, from the performance review (DASH-79); each change measured before and after. Measured, not done: the
memory a weekly Live TV build leaves behind (25 MB to 54 MB) comes back once heavy jobs run in their own
short-lived process, the next step of DASH-79.

### Changed

- **Pages open faster:** HTTP/1.1 keep-alive with Nagle off, so a page and its files share one connection, and
  idle connections wait 10 seconds. Pages, scripts and styles link the CSS, scripts, icons and font with the
  linked file's hash, added when served, and those links are kept by the browser for a year. A first visit took
  10.5 ms of server processor and now 4.7 ms; a revisit 10.3 ms and 10 requests, now 1.7 ms and 3 requests.
- **Live TV guides** are downloaded to a temporary file and read as they unpack, and each finished entry is
  dropped: a made-up 147 MB guide peaked at 197 MB, now 36 MB.
- **The image** compiles Starboard's code at build time (start-up about 430 ms to 204 ms), and every
  `__pycache__` is left out of the build.
- **Smaller:** the processor model is read once, the temperature sensors are found every 10 minutes, the upgrade
  summary is kept until it changes, the listener wakes every 5 seconds instead of twice a second, and the health
  check runs every 60 seconds.

### Fixed

- **Live TV guides:** a DOCTYPE line is accepted (entity definitions are still refused), so the Samsung TV Plus
  and Pluto TV guides load again. They had failed every hour, with every stream tested again each time (559
  seconds and 20 seconds of processor an hour); the hourly check now does nothing. A guide that fails waits 12
  hours before the next try.

### Security

- **Error answers:** Python's own error answers (such as 501 for a request method Starboard does not handle)
  carry the same security headers as every other answer, found by OWASP ZAP; with a test.
- **Checks:** Trivy, OWASP ZAP (signed out, and an active scan signed in), Gitleaks, Bandit, ShellCheck, Hadolint
  and CodeQL ran on this release. ZAP's two signed-in warnings were false alarms, explained in
  `docs/SECURITY-AND-TESTS.md`.

## [0.7.6] (4 November 2026)

### Added

- **A new menu, in three levels:** a side menu beside every page has the Screen logo with Starboard underneath,
  Search, then five sections: Library, Discover, Activity, System and Settings. The level 1 menu along the
  top holds a section's pages, and the level 2 menu under it holds a page's own tabs, only when it has them.
  On phones the side menu is hidden and the menu drawer lists the sections with their pages. Every page
  keeps its address. Help: [What Starboard is](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/what-is-starboard.md#find-your-way-around).
- **Server name:** a new setting in Settings, General, up to 10 characters, shown in bold at the start of
  the level 1 menu (phones show only the logo). A dashboard name of 10 characters or fewer is copied across
  once. The dashboard name still names the browser tab and alerts.
- **Help for each section:** a Help button beside Display opens that section's help in a new tab. For now each
  one opens the matching part of the help index, while a new help centre is made; the addresses are kept in
  one place, `HELP` in `tools/apply_shell.py`.
- **Places for what Reelix will fill:** the Library (TV, Films, Radio, Books, Audiobooks), Trending,
  Recently finished, Wanted, History and Settings, Reelix have their pages in the menu, saying they come
  with Reelix.

### Changed

- **The help and the app's own text** name the new places, such as **Settings**, then **Apps**, then
  **Jellyfin**. What Starboard is has a new part, Find your way around. Help: [What Starboard is](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/basics/what-is-starboard.md#find-your-way-around).

### Removed

- **Shelf** no longer adds its own icon rail, because every design now has the side menu.

### Security

- **Checks:** Trivy, OWASP ZAP (signed out, and an active scan signed in), Gitleaks, Bandit, ShellCheck, Hadolint
  and CodeQL ran on this release. They found nothing to fix; ZAP's two warnings were false alarms, explained in
  `docs/SECURITY-AND-TESTS.md`.

## [0.7.5] (3 November 2026)

### Added

- **Send feedback** (Settings, General, Testing) replaces Note issues. It uses
  [Snaglist](https://github.com/TheMightyTRex/snaglist): report a problem, suggest something or check a page for
  accessibility problems, then open it as an issue on Starboard's GitHub page or save it in Starboard. Saved
  reports, and the older notes, are listed under Testing with Mark fixed, Remove and Download all. Help: [Send feedback about a page](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/send-feedback.md).

### Changed

- **Errors show where they happened:** a problem saving a setting, renaming a category or running an action
  now shows beside that control, in words, and clears on the next try. An error with nothing on the page to
  belong to is an error toast that stays until you close it (it used to fade like an information toast).
- **Apps, Updates:** the button says Check until the first check, then Check again.
- **Watch history:** a watch history file can now be up to 80 MB (was 512 MB): reading one takes about 4.5 times
  its size, and 80 MB is more than 250,000 films and episodes. Help: [Import watch history into Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/import-watch-history.md).

### Removed

- **Note issues:** Send feedback takes its place, and the older notes are listed with the new reports under
  Testing.

### Security

- **Limits:** the compose files and the service for `--native` cap Starboard at 512 MB of memory and 200
  processes, so a fault cannot take the whole server's (Docker Bench for Security, 3 November 2026).
- **CodeQL:** a saved copy's name is length-checked and matched only one way, so it cannot make the check slow;
  a header value with a line break is never sent; certificate checks need TLS 1.2 or newer. Each has a test.
  The other 15 alerts are explained in `docs/SECURITY-AND-TESTS.md` and dismissed with reasons.
- **Send feedback:** its reports are saved only with a key given to a signed-in browser, which stops working
  when that browser signs out. The content policy lets in only Snaglist's own stylesheet.
- **Checks:** Trivy, OWASP ZAP, Gitleaks, Bandit, ShellCheck, Hadolint and CodeQL ran on this release. What each
  found is in `docs/SECURITY-AND-TESTS.md`.

## [0.7.4] (3 November 2026)

### Added

- **Help centre** (`docs/help`): 53 topics, 8 guides and 7 basics articles for people new to home servers, with
  install guides for a Linux computer and a Raspberry Pi, and what you need for each set-up. Help in the footer
  of every page opens it.
- **Reset a forgotten password:** `./reset-password.sh` on the server (or `touch data/reset-password` and a
  restart with the ready-made image) removes the password, signs everyone out and starts with a new setup code. Help: [Reset a forgotten password](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/reset-a-forgotten-password.md).
- **Watch history:** applying it lists the films and episodes not in Jellyfin yet. A history file over 512 MB is
  refused before it uploads. Help: [Import watch history into Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/import-watch-history.md).
- **Tests:** backup and migration round trips, browser journeys (`tools/journeys.sh`), install tests in VMs on
  Ubuntu, Debian, Fedora and 64-bit ARM (`tools/vm/vm.sh`), and `docs/TESTING.md` with measured system use.
- **Testing aid:** Note issues (Settings, General) adds the shared Note an issue button to every page.

### Changed

- **Messages:** confirmations are cards in the corner (up to three, with Close); problems use the information
  style. Settings pages show "Saved at" and the time beside Save name, Save where alerts go, Save address and
  Change password. Words follow the shared content guide: settings are activated and deactivated.

### Fixed

- **Watch history:** a second run no longer counts episodes it applied before as missing. Help: [Import watch history into Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/import-watch-history.md).
- **Restore:** backups from before 0.6.0 are brought up to date; a design or choice that no longer exists goes
  to the default; an app of a kind Starboard no longer knows becomes a plain link. Help: [Back up and restore Starboard's settings](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/back-up-settings.md).
- **Disk health:** the page script works again (broken since 0.7.0).
- **Apps on a phone:** the Apps page works at 175% text.
- **Ready-made image:** Docker access works, as it needs the socket's group (`group_add` in `compose.image.yaml`). Help: [Change what Starboard can access](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-what-starboard-can-access.md#if-you-used-the-ready-made-image).
- **Address hint:** Manage apps now suggests 127.0.0.1 and the port.

### Security

- **Pillow 13.0.0** (58 known problems in 11.3.0), no pip in the image, logos read only as PNG, JPEG, GIF, WebP,
  BMP or ICO.
- **Sign-in:** the sign-in form posts, so the password never lands in the address.
- **Other sites:** new Cross-Origin-Resource-Policy and Cross-Origin-Opener-Policy headers.
- **Live TV playlists:** stream checks never open a `file:` link from a playlist.
- **Exact addresses:** an address that only starts like one of Starboard's own is now not found.
- **Checks:** `tools/security-scan.sh` runs Trivy, ZAP, Gitleaks, Bandit, ShellCheck and Hadolint; results in
  `docs/SECURITY-AND-TESTS.md`.

## [0.7.3] (2 November 2026)

### Changed

- **App cards:** the reply time sits on the right and takes only its own width, with a gap between the cells. An
  unknown version shows nothing; an app that does not answer shows N/A.

### Fixed

- **Long versions:** long versions such as Prowlarr's 2.7.0.5723 no longer run into the reply time. On a very
  narrow card a version breaks after a dot, never inside a number.

## [0.7.2] (2 November 2026)

### Changed

- **App cards (Health first and Tiles):** every card has the same rows in the same places. The status sits beside
  the name; then what the app is doing ("3 in the queue", "Nobody playing", "Nothing to report", "Cannot reach
  it"); the home address as a link that opens the app (now on phones too); warnings, in a row only when a card in
  that category has one; and along the bottom, under a line, Update available, the version and the reply time
  ("Not known" and "No reply" when the app does not answer). Each card takes its rows from the grid, so cards
  side by side are the same height. The Open button is in the app's details.
- **App logos** are shown on their own, without a tile (shared library); initials keep their tile.

### Fixed

- **Updates for test builds:** an image pinned to a test build such as `v0.4.9-dev.6`, which is not in its
  registry, is now offered the newest release (a test build counts as older than its release).

## [0.7.1] (2 November 2026)

### Changed

- **Updates:** each app has its logo beside its name (no tile, as tall as the name and the line under it);
  Installed and Latest are left-aligned; every category's table has the same column widths, so the
  columns line up down the page; and each row's cells sit on the middle of the row. Help: [Update your apps](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-your-apps.md).

### Fixed

- **Long API keys:** keys were cut to 200 characters when saved, so Audiobookshelf (whose keys are about 211
  characters) refused its key. Keys up to 2000 characters are now kept whole. If Audiobookshelf says the key is
  wrong, paste it again in Settings, Manage apps. Help: [Find an app's API key](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/find-an-api-key.md).
- **Log:** a connection that stayed idle until it timed out no longer writes an error to Docker's log.

## [0.7.0] (2 November 2026)

### Added

- **Install apps, for people who have never set up a media server:** The changes are listed below. Help: [Install apps with Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-apps.md).
  - **Start here:** what each app does (find, choose, download, sort, watch), how long it takes and what you
    need. **Advanced settings** (a tick, remembered) shows every app in each group, the settings folder, user
    and group numbers, time zone and the files; without it, the guide picks the apps and folders.
  - **Every step is checked**, with the problem shown by its field: at least one thing ticked (and a warning
    when nothing can download), a full media folder path, numbers and time zone in Advanced settings, and the
    VPN.
  - **VPN** is its own step: provider (with a list of common ones), WireGuard or OpenVPN as a segmented choice,
    and only that connection's fields, each saying where to find it. Only those fields are written to .env, and
    they are required.
  - **Pool drive:** "Join several drives into one" opens a pop-up listing the mounted drives (from Disk health's
    drive list, or typed in), and writes the mergerfs commands to run on the server. The pool becomes the media
    folder. Nothing is erased.
  - **Check** sums up every step with a Change link to it; the files are behind a disclosure (open in
    Advanced).
  - **Connect your apps:** after starting, numbered steps with the exact hosts, ports and folders for
    qBittorrent, SABnzbd, Radarr, Sonarr, Lidarr, Bookshelf, Prowlarr, Jellyfin, Seerr and Bazarr (gluetun
    when they go through the VPN).
  - **Storyarr** is offered by default (`ghcr.io/themightytrex/storyarr`, pinned, so Updates offers newer
    versions; `STARBOARD_STORYARR_IMAGE=none` leaves it out), and Install apps writes
    `starboard-before-update/storyarr.sh`, a database backup that runs before each update.
- **Copy app settings (Settings, Manage apps):** from one Sonarr, Radarr or Lidarr into another of the same kind
  and major version: tags, custom formats, quality profiles (format scores matched by name), root folders,
  download clients and remote path mappings, naming and media management. A preview says what will be added,
  what is already there and what will be replaced. Passwords the old app hides are asked for; without them a
  client is added switched off. Indexers: add the new app in Prowlarr. Help: [Copy settings from one app to another](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/copy-app-settings.md).
- **More detail, from the API gaps (DASH-19):**
  - Apps: Check again in a slide-out checks that app only; Recent checks (the last 20, in memory); "Not
    responding for 12 minutes"; the app's own warnings carry its id, when first seen and a How to fix it link.
  - Downloads: Remove (optionally blocking the release) and Find another; the added date; all messages.
  - Coming up: each item's overview and a link to its page in the app; Earlier and Later move a month at a time.
  - Search: In the library links open the item in its app.
  - Storage: the folder path and the disk (or pool members) it is on.
  - Disk health: rpm, the self-test history, every SMART attribute, events with their time and a status icon,
    and Download the full report.
  - Backups: what a saved copy holds, and downloading it (password first); downloading a server backup through
    a one-time link (streamed); earlier runs, what went in and what could not be read, when the server job
    reports them.
  - Settings: About shows when this version started.
- **Upgrade now from Storyarr:** `apps-updates.html?app=storyarr` checks at once and goes to that row.

### Changed

- **Slide-outs:** Display and accessibility is a slide-out; every slide-out header (and the phone menu's) is in
  the page background over a white or dark-surface body (library token `--color-slide-header`).
- **Categories:** renaming or removing a category is one save. Help: [Organise apps into categories](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/organise-categories.md).
- **Wrong passwords:** a wrong password in a dialog (or Install apps' Start) stays on the page: the server says
  `reason: "password"`.
- **Raspberry Pi:** images for 32-bit Raspberry Pi (linux/arm/v7). Pillow is installed only where a ready-made
  build exists.

## [0.6.0] (2 November 2026)

### Added

- **Listening progress (Settings, Audiobookshelf):** reads where everyone is in each audiobook from a Plex server
  (your own account, from libraries with book in their name or the Audnexus agent), a Jellyfin or Emby server
  (every user, from Books libraries) or another Audiobookshelf (every user). A book in several files becomes one
  position. Match each account to an Audiobookshelf user, then Apply now, or keep applying every hour so books get
  their progress once they are scanned in. Help: [Copy listening progress into Audiobookshelf](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/copy-listening-progress.md).
  - **Matching:** ASIN, then ISBN, then title and author (first author, ignoring punctuation and a leading The),
    then the book's folder. A position from a copy of a different length is scaled to fit. Books not found are
    listed, with their account.
  - **Safe by default:** progress a person already has in Audiobookshelf is never changed, and each book is
    written once. The admin key makes a key that acts as one person, ends by itself after 15 minutes, and is
    deleted as soon as that person's progress is written.

### Changed

- **Audiobookshelf app type:** its version on Apps, and an optional API key. Apps named Audiobookshelf move to the
  new type when you upgrade (settings schema 2; a backup is made first). The upgrade guide asks for the key.
- **Install apps:** the Listening progress offer is ready, and points to Settings, Audiobookshelf.

## [0.5.6] (2 November 2026)

From a design consistency review of Starboard and the shared component library (all 23 findings fixed).

### Changed

- **Names:** "Check again" for every refresh (it was also Check now and Check for updates); Storage's job is
  "Sort by type". "Run now" stays for server jobs.
- **Saving:** choices save as soon as they change (the default design no longer needs a button); text fields keep
  a secondary Save; one primary button per page (request rows, Updates rows and settings forms no longer each
  have one).
- **Buttons and dialogs:** compact buttons only in dense tables; Decline and Restore are danger buttons, as their
  dialogs are; every confirm dialog says Cancel; delete uses the bin icon.
- **Logs:** the filter is a segmented control; detailed logging is the same select as in Settings; the wording
  follows whether it is on.
- **Charts:** the pool bar's labels no longer stretch; chart and ring text follow Text size; the second line on
  System charts is dashed to match its legend; media colours come from the library's new series tokens, with a
  high contrast set.
- **Code:** old copies of library rules removed (rows, notices, panel heads, charts, stacks, focus); settings
  helpers moved into the library; Performance's wording fixed ("1 minute", "1 answering a page").

### Fixed

- **Layout:** no focus box on wizard headings; Performance's four presets in one row with their text lined up;
  space in the Jellyfin panel; headings at one level are one size; the guides show their Settings tab as current;
  an odd stat tile spans the row on phones; small legend rows no longer look muted.

## [0.5.5] (2 November 2026)

### Added

- **System, Logs:** what Starboard did (start-up, sign-ins, settings and apps changing, alerts, download hours,
  updates, storage readings, background jobs) and every problem it met, newest first, with Everything,
  Problems and Detailed, a search, Download and Delete logs. Help: [Read the log and report a problem](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/read-the-log.md#read-the-log).
  - Personal details are removed before anything is written, in both modes: passwords, API keys and tokens, IP
    addresses, host and computer names, email addresses, user names in folder paths and the dashboard's name.
- **Settings, General, Logs:** keep logs for 7 days to a year (60 by default); older days are removed once a day,
  with no thread of its own. **Detailed logging** (Off, For 24 hours, Until I turn it off) adds each page request
  and each call to your apps, and the full detail of errors. Help: [Read the log and report a problem](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/read-the-log.md).
- **Report a problem:** turn on detailed logging, do the thing again, then Copy the details (versions, how it
  runs, what is switched on, the kinds of apps, recent entries) and Open a new issue on GitHub, which uses a new
  issue template. Help: [Read the log and report a problem](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/read-the-log.md#report-a-problem).

### Changed

- **Docker's own log** now holds only start-up and problems, and both Compose files cap it at 3 files of 1 MB.

### Fixed

- **System, Overview:** the charts' history failed to load since 0.4.0 (found by the new log).

## [0.5.4] (2 November 2026)

### Changed

- **System, Overview:** Jellyfin's status chips sit beside its name, centred on the heading's line, with the
  version on the right. The pattern (`.title-status`) and the status icon after a name (`.status-icon`) are now
  in the shared component library, with a "where status goes" rule for both apps.

## [0.5.3] (2 November 2026)

### Added

- **Ready-made image** for amd64 and arm64 at `ghcr.io/themightytrex/starboard` (each version, its minor
  version and `latest`), published by a workflow for every release tag. `compose.image.yaml` runs it with no
  build. Help: [Install Starboard from the ready-made image](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-from-the-ready-made-image.md).

### Changed

- **Links:** the README's clone address and the licence now name the GitHub account (TheMightyTRex) and author
  (TheMightyTRexUK). The privacy check allows those two names and still catches everything else.

## [0.5.2] (2 November 2026)

### Fixed

- **Upgrade guide:** an upgrade from 0.4.0 or earlier now opens the upgrade guide with the 0.5.0 questions (new apps and Storage).
  Before, it assumed 0.5.0 and skipped them.

## [0.5.1] (2 November 2026)

### Fixed

- **Upgrade available:** looks for the newest version tag (what ./update.sh installs), and never offers an older
  version as an upgrade. Before, GitHub's last published release (0.1.8) could be offered.

## [0.5.0] (2 November 2026)

### Added

- **Search for new apps** (Settings, Manage apps): Starboard tries the usual port of about 40 apps, and every
  port a container publishes, on this computer only. It recognises each app by its page, leaves out the ones you
  have, and adds the ones you tick. With Docker access it reads the API keys of Sonarr, Radarr, Lidarr, Readarr,
  Prowlarr, SABnzbd and Seerr from their own settings files, if you tick "Fill in API keys for me". Help: [Search for apps already on your server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/search-for-new-apps.md).
  - It runs only when you press the button: no background work.
- **System, Storage** shows each pool as a bar (how full) and a ring (what fills it) by type: TV, films,
  audiobooks, music, books and comics, downloads waiting and everything else, with free space. Also each drive
  in the pool (fullest first), space used over time with a forecast of when it fills, and the biggest series and
  films. Every chart has a table view. Help: [Check free space and what is using it](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/check-storage.md).
  - Sorting by type reads every file name, so Settings, Performance (and the set-up and upgrade guides) choose
    when: only when you press Work it out (the default), when you open Storage if over a day old, every night or
    every week at 3 am, or off. It now reads a pool once, skipping its drives, and stays on one file system: on
    the test server, 105 seconds for 30 TB, down from reading it twice.
  - A daily record of used space (on; nothing noticeable) feeds the forecast. Storage page updates: only when you
    press Check again (the default), or every minute or 5 minutes while the page is open.
- **Install apps** (Settings, Manage apps, or the first step of the set-up guide): tick groups such as Movies,
  TV, Music, Ebooks, Audiobooks, Comics, Watching, Downloads, VPN and Subtitles, and change the apps inside each.
  Apps already running are left alone; ports in use move to the next free one; each app shows its memory use. Help: [Install apps with Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-apps.md).
  - Starboard writes `data/stack/compose.yaml` and `.env` (private, with database passwords made up for you),
    shows both, and keeps older copies. With Docker access, Start asks for your password, then makes the folders
    and starts the apps; without it, it gives you the one command to run.
  - It finds the folders your other apps already use for media and offers them, so nothing is moved. It offers
    watch history from Plex or Emby into a new Jellyfin; listening progress and copying app settings are next.
  - Apps that need their own settings file first (Unpackerr, Decluttarr, Janitorr) are written but not started.
- **Set-up guide** after the first password: apps, API keys, Jellyfin extras, download hours, alerts and how
  much Starboard does, with a summary and Change links at the end. Steps that do not apply are left out. Run it
  again from Settings, General.
- **Release notes** open from the version in the footer. "Upgrade available" shows there when GitHub has a newer
  release.
- **Upgrade guide:** after an upgrade that brings settings to choose, a notice opens a short guide with what is
  new and only those questions. "Remind me later" and "Keep the defaults and finish" are always there. Upgrades
  with nothing to choose do not interrupt.
- **Releases:** one process, in `docs/RELEASING.md`; `tools/release_notes.py` writes the GitHub notes.

### Fixed

- **System, Storage:** the stat tiles count a pool once, not once for the pool and again for its drives.

## [0.4.0] (2 November 2026)

A full security check found no critical issues. Its fixes are listed under Security.

### Added

- **Settings, Performance:** Starboard's own memory, processor and threads, measured live; four presets (Small
  server, Balanced, Everything, Custom); and every piece of background work with a switch, how often it runs
  and what it costs. Changing anything by hand makes it Custom. Help: [Make Starboard use less of your server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/make-starboard-lighter.md).

### Changed

- **Background threads** exist only while their feature is on: history, watching, download hours and the Jellyfin
  jobs each start when turned on and end when turned off. With Small server, Starboard runs only its web server. Help: [Make Starboard use less of your server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/make-starboard-lighter.md#background-work).
- **System history** can be off, or every 1, 5 or 15 minutes (5 by default, was 1), and no longer reads each
  container's use. The download hours check can run every 5 minutes. Downloads and Monitor update at the rate
  you choose, or Downloads only when you press Check again. Card numbers can be switched off.
- **Plex code:** the Plex database and XML code are loaded only when an import or a Live TV run needs them.

### Security

- **Request sizes:** a request with a negative size could make Starboard read without end and use up memory, signed out. Refused now.
- **Password guesses** sent all at once got past the 5-attempt limit. Attempts are now counted before the check, and
  at most two password checks run at once. X-Forwarded-For is believed only from the proxy itself.
- **Sign-in redirect:** the sign-in page's "next" address could send you to another site. Only pages on this dashboard now.
- **Saved keys:** a saved API key or alert token is not reused when an address points to a different server, and keys are not
  carried across a redirect to another server.
- **Apps, Updates:** Compose details from container labels are strictly checked and quoted, the folder can never be
  /, and the helper image is pinned to one exact build.
- **Requests:** dot-dot paths, idle connections (closed after 30 seconds, 64 requests at most), malformed requests, unknown
  host names (DNS rebinding; STARBOARD_ALLOWED_HOSTS adds names), size limits on uploads and downloads, Live TV
  channel data cleaned, Pluto's stream server checked, XML guides with a DOCTYPE refused, Pillow image limits.
- **Installer:** names with characters that would break .env or Compose files are refused. The disk health job
  writes in a private folder and never follows a planted link.

## [0.3.4] (2 November 2026)

### Added

- **Costs:** every setting that uses processor time or memory says what it costs, measured on a home server, so a small
  server can keep only what it needs. The access list on About and updates says the same for each item. Help: [Make Starboard use less of your server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/make-starboard-lighter.md#what-each-item-costs).

## [0.3.3] (2 November 2026)

### Changed

- **Live TV:** logos the folder already serves are used as they are, not processed again.

## [0.3.2] (2 November 2026)

### Changed

- **Live TV:** the guides refresh daily, but the channel lists are rebuilt (and every stream tested) only when a
  source's channel list changes, or once a week. Numbers and logos are redone only when a playlist changed.

### Fixed

- **Watch history import:** Jellyfin and Emby libraries are read 1,000 items at a time, so big libraries work.

## [0.3.1] (2 November 2026)

### Fixed

- **Jellyfin jobs:** send Jellyfin's API key the way newer Jellyfin versions need it.

## [0.3.0] (2 November 2026)

### Added

- **Settings, Jellyfin:** jobs moved in from the old launcher, each off until you turn it on.
  - **Live TV:** free channels and guides for Jellyfin (Free-TV, Samsung TV Plus, Pluto TV), Sky-style
    numbers, and white logos made with Pillow (switchable). Needs Jellyfin's Live TV folder (`./install.sh`). Help: [Set up free Live TV in Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-up-live-tv.md).
  - **Import watch history** into Jellyfin from a Plex database file, a Plex server, Emby, another Jellyfin or a
    history file, with account matching; applied once per item, and every hour if you choose. Help: [Import watch history into Jellyfin](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/import-watch-history.md).
  - **User defaults** for every Jellyfin user. Help: [Give every Jellyfin user the same defaults](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/jellyfin-user-defaults.md).

### Changed

- **Apps, Other services** lists Starboard's own jobs and whether each is on. Help: [Add a background service](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/add-a-background-service.md).
- **Set-up** offers the Jellyfin jobs when it finds Jellyfin.
- **Credits:** Pillow and the data sources are credited in THIRD-PARTY.md.

## [0.2.0] (2 November 2026)

Lightweight first: a dashboard for smaller servers that uses very little processor time and memory (about
14 MB while idle). Every page now uses the component library shared with Storyarr.

### Added

- **Alerts:** to ntfy, Gotify or a webhook when an app stops answering, a disk has a problem or gets full, a
  download is stuck, a backup fails or a certificate runs out; uptime history for each app; a weekly
  summary. Off until you turn it on. Help: [Activate alerts](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/activate-alerts.md) and [Get a weekly summary](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/weekly-summary.md).
- **Apps:** small numbers on each card; Updates is its own page again, with each app's container, Check for
  updates, Update all and Update (needs Docker access).
- **Downloads:** download hours for qBittorrent and SABnzbd, with Resume, Pause and Follow the hours;
  speeds and the VPN's state (Gluetun); Finished this week; Requests from Seerr with Approve and Decline. Help: [Download only at certain hours](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/set-download-hours.md) and [Approve or decline requests](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/approve-requests.md).
- **Coming up:** posters, a List or Calendar view, and how far ahead to look. Help: [Find out what is coming up](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/coming-up.md).
- **System:** Jellyfin's state, what is playing and what was added; server jobs with Run now; 30-day disk
  temperatures and the drive's own log; Read disks now; what is using the space; every drive; each app's
  processor and memory on Monitor; certificate expiry on Network.

### Changed

- **Lighter:** pages are compressed and the browser keeps them until they change; several tabs or devices
  share one answer from each app; hidden tabs stop refreshing; posters come from your own apps, kept for a
  week; background work starts only when needed.
- **Installer:** explains each step, and asks before each kind of access (home network, Docker for app
  updates, per-app use, folders for free space, Disk health). Run it again to change your answers.
  Settings, About and updates lists what Starboard can access, with the switch or command to change each. Help: [What the installer asks, and what each answer means](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/what-the-installer-asks.md) and [Change what Starboard can access](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-what-starboard-can-access.md).
- **Settings:** one column; Manage apps and the access list show each state as an icon beside the name;
  a new Alerts page; Coming up and Download hours settings in General.

## [0.1.8] (2 November 2026)

### Added

- **Backup and restore:** an option to include a rebuild prompt for an AI assistant with the server backup
  (the job is asked for `backup-with-prompt`). The page says what the server backup covers. Help: [Back up the whole server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/back-up-the-server.md).

## [0.1.7] (2 November 2026)

### Added

- **Storage:** each folder has a tag with its filesystem, such as ext4, NTFS or mergerfs.

## [0.1.6] (2 November 2026)

### Added

- **System, Backup and restore:** download Starboard's settings as a file, restore from a file or from a copy
  Starboard saved, and start the server's own backup job and see its result and files. Downloading or
  restoring needs your password again. Help: [Back up and restore Starboard's settings](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/back-up-settings.md) and [Back up the whole server](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/back-up-the-server.md).

### Changed

- **Apps:** the running and external access counts sit on the same row as Check again and Add an app, at the
  same height, with their coloured edge: "20/20 running at 23:47", "0/4 external access".

## [0.1.5] (2 November 2026)

### Added

- **Apps has a sub-menu:** Apps, Updates (each app's version, and whether Sonarr, Radarr, Lidarr, Readarr and
  Prowlarr have an update) and Other services (services with no web page; a service with no address can follow
  another app's status).
- **The Apps page opens with two cards:** how many apps are running, and how many outside addresses are reachable.
- **System has a sub-menu:** Overview, Storage, Disk health, Monitor and Network.
- **Charts:** Starboard records a reading every minute for 24 hours. Overview has tiles with trend lines and charts
  for processor, memory, network, disk activity and temperature over the last hour, 6 hours or 24 hours.
  Storage, Disk health and Network have their own charts. Every chart can be read with the arrow keys and
  shown as a table.
- **Disk health:** reads SMART reports saved by a small job on the server (`deploy/install-smart.sh`). Help: [Check your disks' health](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/check-disk-health.md).
- **Your own folders and disks** go in `compose.override.yaml`, which updates leave alone. Help: [What the installer asks, and what each answer means](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/what-the-installer-asks.md#your-own-folders-composeoverrideyaml).

## [0.1.4] (1 November 2026)

### Changed

- **New logo, Tile board:** three tiles and a star. In dark mode the star is lighter. Used in the header, the
  phone menu, the browser tab and the home-screen icon.

## [0.1.3] (1 November 2026)

### Added

- **Dashboard name:** the installer and the setup page ask you to name your dashboard. Change it in Settings, General.
- **App icons:** each app's own icon on its card, from the dashboard-icons collection. Starboard keeps a copy, so icons
  still show without the internet. Choose another icon in the app's settings. Help: [Change an app's icon](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/change-an-icon.md).
- **Apps are grouped by category:** Watch, listen and request; Find and organise; Search and download;
  Dashboards and tools. New apps get a category chosen for them; change it in the app's settings. Health
  first still puts apps that are not responding at the top. Help: [Organise apps into categories](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/organise-categories.md).
- **A footer on every page:** "Starboard: v" and the version, a link to the GitHub repository and to Updates.

### Changed

- **Looks like Storyarr:** its colours, its icons (Lucide) and its square tabs. The main menu and every sub-menu
  use the same tabs; on phones a menu drawer holds both.
- **Settings is four pages with a sub-menu:** Apps, General, Security and Updates. Old links still work.

### Security

- **The version** is only shown to people who have signed in.

## [0.1.2] (1 November 2026)

### Fixed

- **Updates:** `./update.sh` made the new version's files readable by you only, so the container could not start
  and the roll-back failed the same way. The image now makes its files readable whatever the host's
  permissions, and the updater only keeps the backup private.

## [0.1.1] (1 November 2026)

### Added

- **Remember me** on the sign-in and setup pages. Without it, you are signed out when the browser closes, or after
  a day. With it, you stay signed in for the number of days set in Settings, Security. Help: [Create your password and sign in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/create-your-password.md).

### Changed

- **Passwords** need 10 characters or more (was 12). Help: [Create your password and sign in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/create-your-password.md).
- **The setup code** stays the same when Starboard restarts or updates, so the code the installer printed keeps
  working until a password is set. Help: [Find the setup code](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/find-the-setup-code.md).

## [0.1.0] (1 November 2026)

### Added

- **Pages:** Apps, Search, Downloads, Coming up, System and Settings, each on its own page.
- **Search:** Search Sonarr, Radarr, Lidarr and Readarr at once and add what you find. Help: [Search for and add films, series, music and books](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/search-and-add.md#without-reelix).
- **Five designs:** Health first (the default), Tiles, Shelf, Command and Status board, plus the Display and
  accessibility panel. Help: [Choose a design for the Apps page](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-a-design.md) and [Change text size, theme and other display settings](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/display-and-accessibility.md).
- **Installer and updater:** installer (Docker or systemd) and updater with backup and automatic roll-back. Help: [Install Starboard with the installer](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/install-with-the-installer.md) and [Update Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/update-starboard.md).
- **Sign-in:** password sign-in with a one-time setup code; API keys never reach the browser. Help: [Create your password and sign in](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/create-your-password.md).
- **Home network:** open it from phones and other computers on your home network, or switch that off in Settings so only the
  computer it runs on can connect. Docker uses host networking for this. Help: [Choose who can open Starboard](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/choose-who-can-open-starboard.md) and [Open Starboard from a phone or another computer](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/open-from-another-device.md).
- **Phones:** phone layout on every page; add it to your home screen.
- **App addresses:** each app's home address and outside address on its card, each with a copy button. Both are on by default;
  turn them off in Settings, General. Apps saved as 127.0.0.1 open on the address your browser used, so they
  work from a phone.
- **Downloads:** show the download client's own state, so a paused client shows Paused. Help: [Pause, resume and remove downloads](https://github.com/TheMightyTRex/starboard/blob/main/docs/help/topics/manage-downloads.md).

[Unreleased]: https://github.com/TheMightyTRex/starboard/compare/v1.1.1...HEAD
[1.1.1]: https://github.com/TheMightyTRex/starboard/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/TheMightyTRex/starboard/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/TheMightyTRex/starboard/compare/v0.46.3...v1.0.0
[0.46.3]: https://github.com/TheMightyTRex/starboard/compare/v0.46.2...v0.46.3
[0.46.2]: https://github.com/TheMightyTRex/starboard/compare/v0.46.1...v0.46.2
[0.46.1]: https://github.com/TheMightyTRex/starboard/compare/v0.46.0...v0.46.1
[0.46.0]: https://github.com/TheMightyTRex/starboard/compare/v0.45.0...v0.46.0
[0.45.0]: https://github.com/TheMightyTRex/starboard/compare/v0.44.0...v0.45.0
[0.44.0]: https://github.com/TheMightyTRex/starboard/compare/v0.43.0...v0.44.0
[0.43.0]: https://github.com/TheMightyTRex/starboard/compare/v0.42.0...v0.43.0
[0.42.0]: https://github.com/TheMightyTRex/starboard/compare/v0.41.0...v0.42.0
[0.41.0]: https://github.com/TheMightyTRex/starboard/compare/v0.40.0...v0.41.0
[0.40.0]: https://github.com/TheMightyTRex/starboard/compare/v0.31.1...v0.40.0
[0.31.1]: https://github.com/TheMightyTRex/starboard/compare/v0.31.0...v0.31.1
[0.31.0]: https://github.com/TheMightyTRex/starboard/compare/v0.30.0...v0.31.0
[0.30.0]: https://github.com/TheMightyTRex/starboard/compare/v0.29.0...v0.30.0
[0.29.0]: https://github.com/TheMightyTRex/starboard/compare/v0.28.0...v0.29.0
[0.28.0]: https://github.com/TheMightyTRex/starboard/compare/v0.27.0...v0.28.0
[0.27.0]: https://github.com/TheMightyTRex/starboard/compare/v0.26.0...v0.27.0
[0.26.0]: https://github.com/TheMightyTRex/starboard/compare/v0.25.0...v0.26.0
[0.25.0]: https://github.com/TheMightyTRex/starboard/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/TheMightyTRex/starboard/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/TheMightyTRex/starboard/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/TheMightyTRex/starboard/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/TheMightyTRex/starboard/compare/v0.20.2...v0.21.0
[0.20.2]: https://github.com/TheMightyTRex/starboard/compare/v0.20.1...v0.20.2
[0.20.1]: https://github.com/TheMightyTRex/starboard/compare/v0.20.0...v0.20.1
[0.20.0]: https://github.com/TheMightyTRex/starboard/compare/v0.19.1...v0.20.0
[0.19.1]: https://github.com/TheMightyTRex/starboard/compare/v0.19.0...v0.19.1
[0.19.0]: https://github.com/TheMightyTRex/starboard/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/TheMightyTRex/starboard/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/TheMightyTRex/starboard/compare/v0.16.5...v0.17.0
[0.16.5]: https://github.com/TheMightyTRex/starboard/compare/v0.16.4...v0.16.5
[0.16.4]: https://github.com/TheMightyTRex/starboard/compare/v0.16.3...v0.16.4
[0.16.3]: https://github.com/TheMightyTRex/starboard/compare/v0.16.2...v0.16.3
[0.16.2]: https://github.com/TheMightyTRex/starboard/compare/v0.16.1...v0.16.2
[0.16.1]: https://github.com/TheMightyTRex/starboard/compare/v0.16.0...v0.16.1
[0.16.0]: https://github.com/TheMightyTRex/starboard/compare/v0.15.5...v0.16.0
[0.15.5]: https://github.com/TheMightyTRex/starboard/compare/v0.15.4...v0.15.5
[0.15.4]: https://github.com/TheMightyTRex/starboard/compare/v0.15.3...v0.15.4
[0.15.3]: https://github.com/TheMightyTRex/starboard/compare/v0.15.2...v0.15.3
[0.15.2]: https://github.com/TheMightyTRex/starboard/compare/v0.15.1...v0.15.2
[0.15.1]: https://github.com/TheMightyTRex/starboard/compare/v0.15.0...v0.15.1
[0.15.0]: https://github.com/TheMightyTRex/starboard/compare/v0.14.1...v0.15.0
[0.14.1]: https://github.com/TheMightyTRex/starboard/compare/v0.14.0...v0.14.1
[0.14.0]: https://github.com/TheMightyTRex/starboard/compare/v0.13.2...v0.14.0
[0.13.2]: https://github.com/TheMightyTRex/starboard/compare/v0.13.1...v0.13.2
[0.13.1]: https://github.com/TheMightyTRex/starboard/compare/v0.13.0...v0.13.1
[0.13.0]: https://github.com/TheMightyTRex/starboard/compare/v0.12.2...v0.13.0
[0.12.2]: https://github.com/TheMightyTRex/starboard/compare/v0.12.1...v0.12.2
[0.12.1]: https://github.com/TheMightyTRex/starboard/compare/v0.12.0...v0.12.1
[0.12.0]: https://github.com/TheMightyTRex/starboard/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/TheMightyTRex/starboard/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/TheMightyTRex/starboard/compare/v0.9.2...v0.10.0
[0.9.2]: https://github.com/TheMightyTRex/starboard/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/TheMightyTRex/starboard/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/TheMightyTRex/starboard/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/TheMightyTRex/starboard/compare/v0.7.7...v0.8.0
[0.7.7]: https://github.com/TheMightyTRex/starboard/compare/v0.7.6...v0.7.7
[0.7.6]: https://github.com/TheMightyTRex/starboard/compare/v0.7.5...v0.7.6
[0.7.5]: https://github.com/TheMightyTRex/starboard/compare/v0.7.4...v0.7.5
[0.7.4]: https://github.com/TheMightyTRex/starboard/compare/v0.7.3...v0.7.4
[0.7.3]: https://github.com/TheMightyTRex/starboard/compare/v0.7.2...v0.7.3
[0.7.2]: https://github.com/TheMightyTRex/starboard/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/TheMightyTRex/starboard/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/TheMightyTRex/starboard/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/TheMightyTRex/starboard/compare/v0.5.6...v0.6.0
[0.5.6]: https://github.com/TheMightyTRex/starboard/compare/v0.5.5...v0.5.6
[0.5.5]: https://github.com/TheMightyTRex/starboard/compare/v0.5.4...v0.5.5
[0.5.4]: https://github.com/TheMightyTRex/starboard/compare/v0.5.3...v0.5.4
[0.5.3]: https://github.com/TheMightyTRex/starboard/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/TheMightyTRex/starboard/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/TheMightyTRex/starboard/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/TheMightyTRex/starboard/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/TheMightyTRex/starboard/compare/v0.3.4...v0.4.0
[0.3.4]: https://github.com/TheMightyTRex/starboard/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/TheMightyTRex/starboard/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/TheMightyTRex/starboard/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/TheMightyTRex/starboard/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/TheMightyTRex/starboard/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/TheMightyTRex/starboard/compare/v0.1.8...v0.2.0
[0.1.8]: https://github.com/TheMightyTRex/starboard/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/TheMightyTRex/starboard/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/TheMightyTRex/starboard/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/TheMightyTRex/starboard/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/TheMightyTRex/starboard/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/TheMightyTRex/starboard/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/TheMightyTRex/starboard/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/TheMightyTRex/starboard/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/TheMightyTRex/starboard/releases/tag/v0.1.0
