# Posterizarr
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Posterizarr makes posters, backgrounds and title cards for every Jellyfin library, with the style you choose. It is off until you turn on Make posters.

An app plug-in for Starboard (plug-in API 1.21 or later). Posterizarr runs outside the main install, in Starboard's locked-down containers. It has its own page on your home network. Starboard chooses the port (8000 when it is free) and shows the address on the plug-in's page with **Open**.

## Who it is for

People who want every film and series in Jellyfin to have artwork in one style. Posterizarr fetches artwork from TMDB (and Fanart.tv and TheTVDB, if you add their keys). It adds the title, a border and shading if you want them, and sends each picture to Jellyfin.

## Set it up

1. Make a free account at themoviedb.org and copy its API Read Access Token.
2. In the plug-in's settings, under **Artwork sources**, enter the **TMDB read access token**. Fanart.tv and TheTVDB keys are optional.
3. Choose the **Style**, then turn on **Make posters** and select **Save**.
4. It runs each night at the hour you chose. To start now, select **Run now** on its card or page.

Every Jellyfin library is included. Starboard gives Posterizarr Jellyfin's address and key, so you do not enter them.

## What it may do

- It can change: Its own folder in Starboard's data (data/plugins/posterizarr), where it keeps the artwork it makes. Also the artwork of your Jellyfin items, through Jellyfin's API.
- It can use: Jellyfin's API key, kept by Starboard.
- It can reach: Other computers on your home network, and the internet (TMDB, Fanart.tv and TheTVDB).
- It can reach: Its own web page on your home network. Anyone on your home network can open it, at this computer's address and a port Starboard chooses. It asks for a user name and password.

It never changes your media folders. It runs read only, as a user that is not root, with no extra rights, like every plug-in. Its telemetry is off. Its images, pinned by digest:

- `main`: `docker.io/library/python@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89` (Python 3.12 on Alpine)
- `app`: `ghcr.io/fscorrupt/posterizarr@sha256:31e5b387c96a2c4baa9aca03db0df193fe650dc9e248e77e6d14ac856f347efb` (Posterizarr 4.0.12)

## Memory and processor

- **main:** 64 MB of memory and 0.25 of a processor core at most.
- **app:** 1024 MB of memory and 1 processor core at most, and 256 processes.

Measured, as Starboard runs it (22 December 2026):

- 186 MiB at rest, with Make posters off: main 14.4 MiB and app 171.7 MiB. Under 0.5% of a processor core.
- A run that stopped early (no Jellyfin to reach) went up to about 380 MiB. A full run with ImageMagick takes more, up to its 1024 MB limit.

Its image is about 0.9 GB to download, as it brings PowerShell and ImageMagick.

## Help

[Posterizarr's help pages](https://themightytrex.github.io/starboard-plugins/help/plugins/posterizarr/index.html): install, settings, the card, updates, accessibility and problems.

## Licence

The plug-in is MIT, by TheMightyTRexUK. Posterizarr is made by others, under its own licence (GPL-3.0).

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
