[Help centre](../README.md) · Apps · reference
<!-- help: use / apps -->
<!-- Made by tools/controls_page.py from tools/controls.json and Starboard's own lists. Change those, then run it. -->

# What Starboard controls

For every app and plug-in Starboard installs, this page says what you can change in Starboard, and what stays in the app's own pages. Open an app's own pages from the Apps page.

Each app has up to four lists:

- **In Starboard:** you change it in Starboard, which reads the change back from the app and says what changed.
- **In the app:** it stays in the app's own pages. It is rare or risky, or the app has no safe way to change it from outside.
- **Not in Starboard yet:** planned for a later version. Until then, change it in the app.
- **Nobody can:** the app does not allow it, from Starboard or anywhere else on your server.

Risky changes, such as removing something or changing the network, ask you first, and some ask for Starboard's password again. Read [Change what Starboard can access](change-what-starboard-can-access.md).

## Media servers

The media server you chose plays your films, series and music. Its page is Settings, Watch and listen, Media server.

![Settings, with Apps and plug-ins outlined: every app Starboard controls, with example data](../images/what-starboard-controls-1-groups.png)

### Jellyfin

![The Jellyfin page on its Administration tab, with the Administration heading outlined, with example data](../images/what-starboard-controls-2-jellyfin.png)

**In Starboard:**

- Libraries: list, scan new and changed files, refresh everything. In Settings, Apps, Jellyfin, under Administration.
- Libraries: add, rename or remove one, and change its folders. In Settings, Apps, Jellyfin, under Administration, Libraries.
- People: their passwords. Settings, People makes and changes a password for each person.
- People: pause or resume an account, make or end an administrator, remove an account. In Settings, Apps, Jellyfin, under Administration, People.
- People: the libraries each can use, the highest rating, download and delete rights, and streams at once. In Settings, Apps, Jellyfin, under Administration, People, Change access.
- People: add an account. Settings, People adds a person to every app at once.
- Scheduled tasks: read, and run now. In Settings, Apps, Jellyfin, under Administration.
- Scheduled tasks: change when they run. In Settings, Apps, Jellyfin, under Administration, Scheduled tasks, Change when.
- Activity and server logs. In Settings, Apps, Jellyfin, under Administration.
- Video conversion: test which kind works. System, Overview has the test.
- Video conversion: the kind of hardware, hardware encoding, tone mapping and throttling. In Settings, Apps, Jellyfin, under Administration, Video conversion.
- Remote access and UPnP. In Settings, Apps, Jellyfin, under Administration, Network.
- Jellyfin's own plug-ins and their updates. Settings, Apps, Jellyfin, Recommended plug-ins, and Ready to update.
- Devices: list and sign out. In Settings, Apps, Jellyfin, under Administration, Devices.
- API keys: list and revoke (a key is never shown). In Settings, Apps, Jellyfin, under Administration, API keys. Jellyfin shows a new key only in its own Dashboard.
- Server name and the sign-in message. In Settings, Apps, Jellyfin, under Administration, Server name and sign-in message.
- Update the server. Ready to update changes its container and waits while anyone is watching.
- Restart. System, Restart where needed.
- Backup of the server's own data: list and make one. In Settings, Apps, Jellyfin, under Administration, Backups. Needs Jellyfin 10.11 or later and has not been tried on a real one yet.
- Settings: User defaults. In Settings, Watch and listen, Media server.
- Settings: Your Jellyfin user. In Settings, Watch and listen, Media server.

**In the app:**

- Video conversion: the temporary folder, thread count and every other option. Rare, and a wrong thread count can stall playback, so these stay in Jellyfin's Dashboard, Playback.
- Language, custom style and the rest of the General settings. Custom style is free text Starboard cannot check, so these stay in Jellyfin's Dashboard, General.
- Backup of the server's own data: restore one. A restore restarts the server, so it stays in Jellyfin's Dashboard, Backups. Starboard's backups also copy its settings folder.

**Not in Starboard yet:**

- Libraries: the options of each, such as subtitle downloads and trickplay. Use Jellyfin's Dashboard, Libraries.
- Ports, subnets, the base address and HTTPS. Use Jellyfin's Dashboard, Networking.
- API keys: make a new one. Use Jellyfin's Dashboard, API Keys.

### Plex

**In Starboard:**

- Libraries: list, scan new and changed files, refresh everything. In Settings, Apps, Plex, under Administration.
- Scheduled tasks (maintenance): read, and run now. In Settings, Apps, Plex, under Administration.
- Maintenance: empty the trash, clean old bundles and optimise the database now. In Settings, Apps, Plex, under Administration, Libraries and Scheduled tasks.
- Now playing: what is playing, and stop a stream. In Settings, Apps, Plex, under Administration, Now playing. Stopping a stream needs Plex Pass.
- Activity: what was watched. In Settings, Apps, Plex, under Administration.
- Update the server. Ready to update changes its container and waits while anyone is watching.
- Backup of the server's own database. In Settings, Apps, Plex, under Administration, Scheduled tasks: run Plex's own Back up database task now. Starboard's backups also copy its settings folder.

**In the app:**

- Server logs. Plex makes its logs as a zip file in its own settings page. System, Logs has the container's log.
- Video conversion. Hardware conversion needs Plex Pass and is set in Plex's settings, Transcoder.
- Live TV and recording. Needs Plex Pass and is set up in Plex's settings, Live TV and DVR.

**Not in Starboard yet:**

- Libraries: add, rename or remove one, and change its folders and options. Use Plex's settings, Manage, Libraries.
- Scheduled tasks: change when they run. Use Plex's settings, Scheduled Tasks.
- Ports, network and server name. Use Plex's settings, Network and General.

**Nobody can:**

- People: accounts, sharing and their rights. Plex keeps these at plex.tv, not in the server, so Starboard cannot do them. Use your Plex account's Users and sharing page.
- Remote access. Plex's remote access is held by plex.tv, which a person signs in to. Use Plex's settings, Remote Access.
- Plex's own plug-ins. Plex retired its plug-ins in 2018, so there is nothing to manage.
- Devices, sessions and API keys. Plex has one token for each account at plex.tv and no list of keys in the server. Devices are listed in your Plex account.

### Emby

**In Starboard:**

- Libraries: list, scan new and changed files, refresh everything. In Settings, Apps, Emby, under Administration.
- Libraries: add, rename or remove one, and change its folders. In Settings, Apps, Emby, under Administration, Libraries.
- People: pause or resume an account, make or end an administrator, remove an account. In Settings, Apps, Emby, under Administration, People.
- People: the libraries each can use, the highest rating, download and delete rights, and streams at once. In Settings, Apps, Emby, under Administration, People, Change access.
- Scheduled tasks: read, and run now. In Settings, Apps, Emby, under Administration.
- Scheduled tasks: change when they run. In Settings, Apps, Emby, under Administration, Scheduled tasks, Change when.
- Activity and server logs. In Settings, Apps, Emby, under Administration.
- Devices: list and sign out. In Settings, Apps, Emby, under Administration, Devices.
- Update the server. Ready to update changes its container and waits while anyone is watching.

**In the app:**

- Video conversion. Hardware conversion needs Emby Premiere and is set in Emby's dashboard, Transcoding.
- Emby's own plug-ins and their updates. Emby Premiere and its plug-in catalogue are Emby's own. Use Emby's dashboard, Plugins.
- Live TV and recording. Needs Emby Premiere, and is set up in Emby's dashboard, Live TV.

**Not in Starboard yet:**

- Libraries: the options of each. Use Emby's dashboard, Library.
- People: their passwords. Starboard's change of an Emby password is built but stays hidden until it is tried on a real Emby. Use Emby's dashboard, Users.
- People: add an account. Use Emby's dashboard, Users.
- Remote access, ports and the network. Use Emby's dashboard, Network.
- Sessions and API keys. Use Emby's dashboard, API Keys.
- Server name, language and branding. Use Emby's dashboard, Settings.

**Nobody can:**

- Backup of the server's own database. Emby has no way to do it through its interface. Starboard's backups copy its settings folder.

## Films, series, music and books

### Reelix

**In Starboard:**

- Settings: Books. How Reelix handles books and audiobooks. In Settings, Apps and plug-ins, Reelix.
- Settings: Files. How Reelix moves finished downloads into your library. In Settings, Apps and plug-ins, Reelix.
- Settings: Information. Where Reelix finds details about films and series. In Settings, Apps and plug-ins, Reelix.
- Settings: Music. How Reelix handles albums. In Settings, Apps and plug-ins, Reelix.
- Settings: Requests. What happens when someone asks for something. In Settings, Apps and plug-ins, Reelix.
- Settings: Subtitles. Which subtitles Reelix and Bazarr fetch, in which languages, and from where. In Settings, Apps and plug-ins, Reelix.
- Install, update, start and stop, and the choice of Reelix Lite or the full edition. Settings, Set up your server, Your install.
- Sites to search: add, change, test and remove. Settings, Apps and plug-ins, Reelix.
- Download apps, media servers, notifications, tags, people and their roles. Settings, Apps and plug-ins, Reelix. Starboard connects them for you at install.
- Picture quality, the largest file, and the extras preferred or never taken. Settings, Apps and plug-ins, Reelix.
- Folders for each kind of media, and the season folder. Settings, Apps and plug-ins, Reelix.
- Lists to import, tasks, backups, logs, health and updates. Settings, Apps and plug-ins, Reelix, and System.
- Library, search, wanted, requests, the download queue and history. The Library, Downloads and Requests pages.
- Radio: the library, the shows you follow and their review. Settings, Watch and listen, Radio.

**In the app:**

- Permissions on files, delay and release profiles, quality size limits, custom formats in full, the site proxy, metadata files and music metadata profiles. Settings for experts. Starboard sets safe values at install.
- Sign-in methods, the port and address, the style of its pages, the set-up wizard, events and each person's own profile. Set once, or personal to each person.

**Not in Starboard yet:**

- Naming for films, series, books and music, and Calibre. Planned after version 1. Starboard sets safe names at install.
- Import list exclusions, and radio tokens and sources. Planned after version 1.

### Audiobookshelf

**In Starboard:**

- Libraries: read, scan, add, edit, remove. In Settings, Apps, Audiobookshelf, on the shared pages.
- Scheduled tasks: read, run, schedule. In Settings, Apps, Audiobookshelf, on the shared pages.
- Backups: read, make. In Settings, Apps, Audiobookshelf, on the shared pages.
- People: add, pause, remove, the libraries each can use and the right to download. Settings, People.
- Match books and tidy their details, and listening progress. Settings, Apps, Audiobookshelf.
- Update. Settings, Keep it healthy, Updates.

**In the app:**

- Restore a backup, server settings, notifications, single sign-on, the cache, API keys, podcasts, share links, logs, the port and address. Rare, risky or set once.

**Not in Starboard yet:**

- Each person's detailed rights. Planned after version 1.

### Kavita

**In Starboard:**

- Libraries: read, scan, add, edit, remove. In Settings, Apps, Kavita, on the shared pages.
- Scheduled tasks: read, run, schedule. In Settings, Apps, Kavita, on the shared pages.
- Install, update, start and stop. Settings, Keep it healthy, Updates, and the Apps page.
- Scan the libraries now, and clean up covers and the cache. The Kavita plug-in's tab.

**In the app:**

- The host name, port and address, email, statistics, single sign-on, metadata settings and Kavita+. Set once, or Kavita's own pages show them best.

**Not in Starboard yet:**

- People, their roles and passwords, folder watching, backups, and the OPDS and Kobo switches. Planned after version 1.

### Kapowarr

**In Starboard:**

- Settings: Comics. What Kapowarr needs to find comics and download them. Starboard changes these in Kapowarr and leaves its other settings as they are. In Settings, Apps, Kapowarr.
- Install, update, restart and stop. Settings, Keep it healthy, Updates, and the Apps page.

**In the app:**

- Comic folders, naming, sites and their sign-ins, adding a volume, import, the block list, renaming, logs, the port and password. Kapowarr's API is not documented yet, and adding a volume needs matching by eye.

**Not in Starboard yet:**

- Tasks: list and run now. Planned after version 1, once Kapowarr documents its API.

## Downloads

### qBittorrent

**In Starboard:**

- Categories and their folders: read, add, edit, remove. In Settings, Apps, qBittorrent, on the shared pages.
- Settings: Folders, queueing and seeding. Starboard writes these into qBittorrent and reads them back. qBittorrent's own page still shows everything. In Settings, Find and download, qBittorrent.
- Download and upload speed limits, and the slower limits on or off. Settings, Find and download, Speed limits.
- Pause, resume, remove and repair a download. The Downloads page.
- The listening port, set from the VPN. Starboard sets it for you.

**In the app:**

- The schedule for slower limits, connection limits, tags, the network interface, trackers, RSS, search plug-ins, programs to run and its own backup. Starboard's download hours already pause and resume downloads.

**Not in Starboard yet:**

- Add a magnet link, check a download again, its priority, and a new web page password. Planned after version 1.

### SABnzbd

**In Starboard:**

- Categories and their folders: read, add, edit, remove. In Settings, Apps, SABnzbd, on the shared pages.
- News servers: read, add, edit, remove, test. In Settings, Apps, SABnzbd, on the shared pages.
- Settings: Folders. Starboard writes these into SABnzbd and reads them back. SABnzbd's own page still shows everything. In Settings, Find and download, Usenet.
- Pause and resume, the queue, warnings, logs and restart. The Downloads page, and Settings, Find and download, Download hours.
- Your Usenet provider. Settings, Find and download, Usenet.
- Pause when the disk is nearly full. Settings, Find and download, Usenet, the SABnzbd folders: Pause when free space is under, in GB. 0 means it never pauses.

**In the app:**

- The speed limit, post-processing, notifications, its own schedule, RSS, the web page sign-in and its own backup. A speed limit as a share of line speed can mislead, Reelix imports the files and Starboard has its own alerts and hours.

**Not in Starboard yet:**

- Pause for a set time. Planned after version 1.

### NZBGet

**In Starboard:**

- Categories and their folders: read, add, edit, remove. In Settings, Apps, NZBGet, on the shared pages.
- News servers: read, add, edit, remove, test. In Settings, Apps, NZBGet, on the shared pages.
- Settings: Folders. Starboard writes these into NZBGet and reads them back. NZBGet's own page still shows everything. In Settings, Find and download, Usenet.
- Speed limit, pause and resume, the queue, logs, health, backup and restart. The Downloads page, and Settings, Find and download.

**In the app:**

- Connections, the article cache, post-processing, scripts, its own schedule, RSS and the web page sign-in. Settings for experts; Reelix imports the files.

### Soulseek (slskd)

**In Starboard:**

- Connect, disconnect and logs. Settings, Find and download, Soulseek, and System, Logs.
- Speed limits, upload slots, up to three shared folders with Scan again, and the downloads folder. The Soulseek plug-in's settings.

**In the app:**

- The listen port, user groups, search, rooms and chat, other people, the web page sign-in, filters, integrations and old searches. Search and chat belong in slskd's own pages.

**Not in Starboard yet:**

- Transfers: list, cancel and clear finished ones. Planned after version 1.

### Gluetun

**In Starboard:**

- Provider, kind of VPN, sign-in details, country, region and city. Settings, Find and download, VPN.
- Port forwarding, the forwarded port, the proxy, health, the kill switch and which apps go through the VPN. Settings, Find and download, VPN.
- Start and stop the VPN. Settings, Find and download, VPN. Stop asks first and needs Starboard's password.

**In the app:**

- A port set by hand, the server list update and DNS settings. Starboard sets ports for you, and Gluetun updates its own list.

**Not in Starboard yet:**

- The firewall lists, to read. Planned after version 1.

### FlareSolverr

**In Starboard:**

- Health, version, its address in Reelix, its proxy, memory and restart. Settings, Set up your server, Your install, and System.

**In the app:**

- Log level, time-out and the captcha solver. Rare.

**Not in Starboard yet:**

- Clear stuck sessions. Planned after version 1. A restart clears them now.

### Bazarr

**In Starboard:**

- Scheduled tasks: read, run. In Settings, Apps, Bazarr, on the shared pages.
- Its connection to Reelix, health and logs. Starboard connects it at install.
- Kinds of subtitle, languages and where they come from. Settings, Apps and plug-ins, Reelix, Subtitles.

**In the app:**

- Its schedule, sync options, wanted lists, search for one item, sign-in throttling, path mapping, notifications, its sign-in and its own backup. Bazarr's defaults suit most people.

## Watching extras

### Seerr

**In Starboard:**

- People: read, remove, access, add. In Settings, Apps, Seerr, on the shared pages.
- Scheduled tasks: read, run, schedule. In Settings, Apps, Seerr, on the shared pages.
- Notifications: read, edit, test. In Settings, Apps, Seerr, on the shared pages.
- Requests: list, approve and decline. The Requests page.
- Its connections to Reelix, version, update and backup. Starboard connects it at install.
- Scan the Jellyfin libraries now, and check what was added and what is available. The Seerr plug-in's tab.

**In the app:**

- Retry, delete or change a request, issues, its media server connection, the cache, the network and Discover sliders. Reelix does requests for Starboard installs; the connection is made once.

### Wizarr

**In Starboard:**

- People: read, remove, access. In Settings, Apps, Wizarr, on the shared pages.
- Invitations: read, add, remove. In Settings, Apps, Wizarr, on the shared pages.
- Update and backup. Settings, Keep it healthy, Updates.
- Make an invitation. The Wizarr plug-in's tab.

**In the app:**

- Media server connections, activity, the wizard's steps and text, Discord, sign-in methods, its admin account and request apps. Set once in Wizarr.

### Jellystat

**In Starboard:**

- Install, its connection to Jellyfin, its admin account, API key and update. Starboard sets it up at install.

**In the app:**

- Statistics, restore, the activity interval, time zone, webhooks, people and logs. Jellystat's own pages show these best.

**Not in Starboard yet:**

- Sync now, and which libraries are counted. Planned after version 1.

### Jellystat (version 1)

Jellystat version 1 is archived. Starboard offers a guided move to version 2.

**In Starboard:**

- Move to Jellystat version 2. Settings, Apps, Manage apps.

**In the app:**

- Everything else. Version 1 gets no new controls.

### Dispatcharr

**In Starboard:**

- Scheduled tasks: read, run, schedule. In Settings, Apps, Dispatcharr, on the shared pages.
- Backups: read, make. In Settings, Apps, Dispatcharr, on the shared pages.
- Settings: Your IPTV source. Your provider's playlist and guide. Starboard adds them to Dispatcharr. In Settings, Apps, Dispatcharr.
- Admin account and key, playlists, guide sources, channels from streams, and Jellyfin's tuner and guide. Settings, Apps, Dispatcharr.
- Version and update. Settings, Keep it healthy, Updates.

**In the app:**

- Channel names, numbers, groups, logos and order, stream profiles, core settings, restore, people, plug-ins, recordings and notifications. Dispatcharr's own editors are large; the TV studio does Starboard's own channels.

### Tdarr

**In Starboard:**

- Libraries: read, scan. In Settings, Apps, Tdarr, on the shared pages.
- Scheduled tasks: read, run, pause, resume. In Settings, Apps, Tdarr, on the shared pages.
- Settings: What Tdarr does. Starboard writes these into Tdarr, so you never sign in to it. Tdarr's own page still shows everything. In the Tdarr plug-in's settings.
- Pause and resume. The Tdarr plug-in's tab.

**In the app:**

- Extra libraries and their plug-ins, flows, other computers, notifications, the port and address. Tdarr's flow editor is large.

## Server care

### Janitorr

**In Starboard:**

- Settings: What Janitorr does. Preview only lists what the rules would remove and changes nothing. In Settings, Clean-up rules.
- Settings: Clean-up rules. Janitorr goes back to preview only whenever these change, so nothing is removed until you check a new preview. In Settings, Clean-up rules.
- A safe first file with dry run on, and its connections to Jellyfin, Reelix and Jellystat. Starboard writes them.
- Protect by Reelix keep tag, and Jellyfin favourites: everyone's, or only those of the people you choose. Settings, Clean-up rules.
- Make a preview, which runs Janitorr once and changes nothing, then Remove files, which asks for Starboard's password. Settings, Clean-up rules. Janitorr then runs at once and every hour.

**Not in Starboard yet:**

- Its schedule and the Leaving soon collection. Planned after version 1.

**Nobody can:**

- Protect a folder. Janitorr has no rule for a folder. Tag what is in it in Reelix instead.

### Dozzle

**In Starboard:**

- Read, search and copy a log, container stats, start, stop and restart. System, Logs, and System.

**In the app:**

- Live follow, a shell in a container, its sign-in and other hosts. Starboard never reads at rest, and a shell or sign-in is too risky to put on the dashboard.

**Not in Starboard yet:**

- Download a log. Planned after version 1. Copy for a report works now.

### No-IP updater

**In Starboard:**

- Your No-IP sign-in, the host names to keep up to date, status, start, stop and restart, and port forwarding checks. Settings, Set up your server, Your install.

**In the app:**

- The check interval, and the host names in your No-IP account. Five minutes suits everyone; the account is No-IP's own.

**Not in Starboard yet:**

- Update now. Planned after version 1. A restart does it now.

## Apps Reelix replaced

Reelix does the work of these apps for new installs. Starboard keeps each one running on a server that already has it, and installs, updates, starts and stops it. Every setting stays in the app.

The apps:

- Radarr
- Sonarr
- Lidarr
- Bookshelf
- Prowlarr
- Profilarr
- Decluttarr
- Unpackerr
- Storyarr (retired)

## Plug-ins

You add, set up, turn on and turn off every plug-in in Settings, Apps and plug-ins, Plug-ins. Read [Add a plug-in](add-a-plugin.md).

![Settings, Plug-ins, Manage, with Jellyfin and its state outlined, with example data](../images/what-starboard-controls-3-plugins.png)

These plug-ins work only through Starboard, so all of what they do is in Starboard:

- Audio description
- Audio description tracks
- Audiobook server
- AudioBookBay (cached)
- Calibre library maker
- Convert
- Create your own TV channel
- Direct play
- Disk forecast
- Download summary
- Library clean-up
- Library health
- Line speed
- Live TV
- Most watched
- Notifications
- Picture shrinker
- Single sign-on
- Style eras
- Styles
- Uptime and status
- VPN check
- Watch statistics
- Watching now

These plug-ins install an app that has its own heading on this page:

- Jellystat: listed under Watching extras, Jellystat.
- Kavita: listed under Films, series, music and books, Kavita.
- Seerr: listed under Watching extras, Seerr.
- Soulseek: listed under Downloads, Soulseek (slskd).
- Tdarr: listed under Watching extras, Tdarr.
- Wizarr: listed under Watching extras, Wizarr.

### Ad blocking

**In Starboard:**

- The dashboard card. The Ad blocking plug-in.

**In the app:**

- Block lists, clients, the query log, DHCP and upstream servers. Pi-hole's or AdGuard Home's own pages. The query log lists every site your household opens, so it stays there.

### Backups watch

**In Starboard:**

- The dashboard card and alert. The Backups watch plug-in.

**In the app:**

- Restore, prune and repositories. Backrest's or Kopia's own pages, because they are risky.

**Not in Starboard yet:**

- Run a backup now. Planned after version 1.

### Calibre-Web

**In Starboard:**

- Install, update, start and stop. Settings, Apps and plug-ins, Plug-ins.

**In the app:**

- People, book details, covers and email. Calibre-Web's admin pages offer no API.

### Checkrr

**In Starboard:**

- When it checks, and the report of damaged files. The Checkrr plug-in's settings and tab.

**In the app:**

- Its other settings. Rare.

### Home Assistant

**In Starboard:**

- The things shown on the dashboard. The Home Assistant plug-in's settings.

**In the app:**

- Everything else. Home Assistant's own pages.

**Not in Starboard yet:**

- Turn a scene on. Planned after version 1.

### Immich

**In Starboard:**

- Dashboard cards and job queues. The Immich plug-in.

**In the app:**

- People, quotas, settings and photos. Immich's own pages.

### Lingarr

**In Starboard:**

- Install, the language to translate to, and when it runs. The Lingarr plug-in's settings.

**In the app:**

- Its other settings. Lingarr's own pages.

### Maintainerr

**In Starboard:**

- Connect it to Jellyfin. The Maintainerr plug-in's settings.
- Run the rules now, and act on the collections, which asks for Starboard's password because it can remove media. The Maintainerr plug-in's tab.

**In the app:**

- The rule editor. Its condition builder is large.

**Not in Starboard yet:**

- Each rule on or off. Planned after version 1.

### Navidrome

**In Starboard:**

- When it scans the music folder, downloads and sharing. The Navidrome plug-in's settings.
- Scan now. The Navidrome plug-in's tab. Starboard keeps Navidrome's admin password, encrypted.

**In the app:**

- People, playlists and transcoding. Navidrome's own API for these is not documented.

### Philips Hue

**In Starboard:**

- Your lights. The Philips Hue plug-in.

**In the app:**

- Adding lights and firmware. The Hue app.

**Not in Starboard yet:**

- A guided pairing. Planned after version 1.

### Posterizarr

**In Starboard:**

- Install, the libraries it works on, and when it runs. The Posterizarr plug-in's settings.

**In the app:**

- Its other settings. Posterizarr's own pages.

### Remote access

**In Starboard:**

- Which apps you reach from away, and the service it uses. The Remote access plug-in's settings.

**In the app:**

- Tailscale's and Cloudflare's own consoles. Your account with them.

**Not in Starboard yet:**

- A guided sign-in. Planned after version 1.

### Themearr

**In Starboard:**

- Your RapidAPI key and when it runs. The Themearr plug-in's settings.

**Not in Starboard yet:**

- Retry one film. Planned after version 1.

### UPS and power

**In Starboard:**

- The dashboard card and alert. The UPS and power plug-in.

**In the app:**

- Your UPS's own settings. NUT or PeaNUT.

### Uptime Kuma

**In Starboard:**

- Install, update, start and stop. Settings, Apps and plug-ins, Plug-ins.

**In the app:**

- Monitors and status pages. Uptime Kuma offers them only over its own live connection, with no API. The Uptime and status plug-in does this job in Starboard.

## What plug-ins can ask Starboard to do in an app

A plug-in never holds an app's key. It asks Starboard to run one of these. Starboard checks each request, keeps to a limit on how often, and writes it in the activity log.

**Jellyfin:**

- List the libraries in Jellyfin.
- List Jellyfin's scheduled tasks and how each last ran.
- List what is playing in Jellyfin, without who is watching.
- Refresh a library or an item in Jellyfin.
- Scan all libraries in Jellyfin for new files.
- Tell Jellyfin a file or folder was added, changed or removed.
- Ask Jellyfin to read its Live TV guides again.
- Add one of Live TV's own channel lists to Jellyfin.
- Add or link one of Live TV's own guides in Jellyfin.
- List the channel lists in Jellyfin's Live TV.
- List the guides in Jellyfin's Live TV.
- List the films, series or episodes in a Jellyfin library, 500 at a time.
- List the people who use Jellyfin.
- Run one of Jellyfin's scheduled tasks. A person confirms it with Starboard's password first.
- List Jellyfin's libraries with their options.
- Change a Jellyfin library's options. A person confirms it with Starboard's password first.
- List the plug-ins in Jellyfin.
- Read a Jellyfin plug-in's settings, without keys or passwords.
- Change one setting of a Jellyfin plug-in. A person confirms it with Starboard's password first.

**Kavita:**

- Scan every library in Kavita for new and changed files.
- Run Kavita's clean-up of its covers, cache and old backups.

**Maintainerr:**

- Run Maintainerr's rules now, which fills its collections.
- Let Maintainerr act on its collections now, which can remove media. A person confirms it with Starboard's password first.

**Navidrome:**

- Scan the music folder for new and changed music.

**NZBGet:**

- Pause all downloads in NZBGet.
- Resume all downloads in NZBGet.
- Pause one download in NZBGet.
- Resume one download in NZBGet.

**qBittorrent:**

- Pause a torrent in qBittorrent, or all of them.
- Resume a torrent in qBittorrent, or all of them.
- Check a torrent's files again in qBittorrent.

**Reelix:**

- List what Reelix is downloading.
- List what Reelix still wants.
- Start a search in Reelix for one film, episode or series.

**SABnzbd:**

- Pause all downloads in SABnzbd.
- Resume all downloads in SABnzbd.
- Pause all downloads in SABnzbd for some minutes.
- Pause one download in SABnzbd.
- Resume one download in SABnzbd.

**Seerr:**

- Run one of Seerr's jobs now, such as a Jellyfin library scan.

**Tdarr:**

- List Tdarr's nodes and whether each is paused.
- Pause Tdarr's node, so it starts no new work.
- Let Tdarr's node start work again.

**Wizarr:**

- List the media servers Wizarr invites people to.
- Make an invitation in Wizarr for one person to join your media server.

## Find out more

- [The apps Starboard works with](../basics/the-apps.md)
- [Everything Starboard does](everything-starboard-does.md)
- [Change or remove an app](change-or-remove-an-app.md)
- [Add a plug-in](add-a-plugin.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
