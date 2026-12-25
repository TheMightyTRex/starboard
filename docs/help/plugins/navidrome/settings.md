# Navidrome: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

From version 1.2.0, Navidrome has three settings in Starboard, and from 1.3.0 two more for **Scan now**. Everything else is set in the app itself, on its own page.

- **Scan the music folder**: only when files change (the default), every hour, every 6 hours or once a day. Navidrome
  notices new files as they arrive either way; a timed scan also finds what it missed.
- **Let people download music**: on by default.
- **Let people share links to music**: off by default. A shared link plays for anyone who has it.

Starboard gives these to Navidrome when it starts, so a change takes effect after you turn Navidrome off and on again.

## Scan now

From version 1.3.0, **Scan now** on Navidrome's page asks Navidrome to scan the music folder straight away. Navidrome has
no API key, so Starboard signs in as one of its admins:

1. In Navidrome, make a note of an admin's user name and password. The first account you made is an admin.
2. On Navidrome's page in Starboard, under **Scan now**, enter the **Admin user name** and **Admin password**.
3. Select **Save**, then enter your Starboard password.
4. Select **Scan now**. Starboard says when Navidrome has started the scan.

Starboard keeps the password encrypted and never shows it again. It sends Navidrome a token made from it for each
scan, never the password itself. If you change the password in Navidrome, enter the new one here too. Scan now runs
at most 6 times an hour.

## Things to note

- Navidrome reads `music` in your media folder, read only, so it never changes or deletes a file.
- Its accounts and settings are kept in its own folder, `data/plugins/navidrome`.
- Starboard chooses its port, 4533 when it is free, and shows it in **Its web page**.
- Jellyfin also plays music. Navidrome is for Subsonic apps on phones and in the car.
- Everything it keeps stays when you update or turn it off, and when you remove it, it stays in its folder.

## Find out more

- [Install](../navidrome/install.md)
- [Dashboard card](../navidrome/dashboard-card.md)
- [Problems](../navidrome/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
