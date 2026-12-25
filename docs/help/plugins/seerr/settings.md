# Seerr: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Seerr has no settings in Starboard. Everything else is set in the app itself, on its own page: open it with **Open Seerr** on its page.

## Buttons that run in Seerr

From version 1.2.0, Seerr's page has these buttons under **Actions**. Each runs one of Seerr's own jobs:

- **Scan the Jellyfin libraries now** reads every Jellyfin library again.
- **Check what was added recently** reads only what Jellyfin added lately, which is quicker.
- **Check what is available now** marks requests as available when the film or series has arrived.

They work once Seerr is set up on its own page. Starboard reads Seerr's key from Seerr's folder each time, uses it only
for these jobs, and never shows it or hands it to the plug-in. Each job can run 12 times an hour, and what they did is
listed under **What it asked other apps to do**.

## Buttons

Seerr's page, in **Settings**, then **People and access**, then **Seerr**, has these buttons:

- **Open Seerr** opens its own page in a new tab. It is there while it is active.
- **Turn on** starts it, and Starboard chooses a free port for its page. **Turn off** stops it and keeps its folder.
- **Try again** starts it again when it did not start.
- **Check for an update** is there when this Starboard is newer than the version was made for.
- **Remove Seerr** stops it and takes it away. You choose where its folder goes; nothing is deleted.

## Things to note

- Reelix already has requests in Starboard, in **Downloads**, **Requests**. If you use both, choose one place for people to ask.
- Seerr reaches Jellyfin on this computer at `http://host.docker.internal:8096`.
- Seerr keeps its users, requests and choices in its own folder in Starboard's data, `data/plugins/seerr`.
- Its settings are kept when you update or turn it off, and when you remove it they stay in its folder.

## Find out more

- [Install](../seerr/install.md)
- [Dashboard card](../seerr/dashboard-card.md)
- [Problems](../seerr/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
