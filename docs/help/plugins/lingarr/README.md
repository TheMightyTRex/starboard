# Lingarr
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Lingarr translates the English subtitles of your films and series into the language you choose, with a translation engine on this server. No subtitle text leaves your server.

An app plug-in for Starboard (plug-in API 1.21 or later). Lingarr runs outside the main install, in Starboard's locked-down containers, with LibreTranslate as its translation engine beside it. It has no page of its own: you set it up and use it from Starboard.

## Who it is for

People who watch with subtitles in a language other than English. Reelix and Jellyfin often find English subtitles only. Lingarr reads each English subtitle file and writes a translated one beside it, such as `Film (2020).fr.srt`, which Jellyfin offers like any other.

## Set it up

1. Turn it on. Within 5 minutes Starboard gives Lingarr Reelix's address and key, as its Radarr and Sonarr: nothing to enter.
2. In the plug-in's settings, choose **Translate into**. The engine fetches that language once, about 200 MB.
3. Select **Translate now** on its card or page, or turn on **Translate new subtitles by itself**.

## Your subtitles stay on this server

- The only translation service Lingarr may use is the LibreTranslate engine in this plug-in. Each round, the helper removes any other service and points Lingarr at the engine. Lingarr's telemetry stays off.
- Lingarr has no page on your home network, so nobody can choose a hosted service there.
- The engine reaches the internet only to fetch the language you chose. It sends no subtitle text anywhere.

## What it may do

- It can change: Its own folder in Starboard's data (data/plugins/lingarr), and the `movies` and `tv` folders in your media folder, as the media folder's owner. It adds a translated subtitle file beside each English one and changes nothing else there.
- It can use: Reelix's API key, kept by Starboard, to read the films and series Reelix has.
- It can reach: Other computers on your home network, and the internet (to fetch a language for the engine).

It runs read only, as a user that is not root, with no extra rights, like every plug-in. Its images, pinned by digest:

- `main`: `docker.io/library/python@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89` (Python 3.12 on Alpine)
- `app`: `ghcr.io/lingarr-translate/lingarr@sha256:c448e581e0970525f6b29aad7db9e9389efe99d30e08b91498fddac68e831261` (Lingarr 1.5.0)
- `engine`: `docker.io/libretranslate/libretranslate@sha256:21202863c71d6d0bd56c78a70e76503794e9c6faafd19f8e177ab520d5c21ec7` (LibreTranslate 1.10.0)

## Memory and processor

- **main:** 64 MB of memory and 0.25 of a processor core at most.
- **app:** 384 MB of memory and 1 processor core at most, and 128 processes.
- **engine:** 512 MB of memory and 1 processor core at most, and 128 processes.

Measured, as Starboard runs it (22 December 2026):

- 267 MiB at rest, with French chosen: main 14.3 MiB, app 80.2 MiB and engine 172.7 MiB. About 0.1% of a processor core.
- While translating, the engine grew to about 395 MiB and Lingarr to about 114 MiB, and went back down after.

The images are about 1.5 GB to download together (Lingarr 0.5 GB, LibreTranslate 1 GB). Each language the engine fetches takes about 200 MB in its folder.

## Help

[Lingarr's help pages](https://themightytrex.github.io/starboard-plugins/help/plugins/lingarr/index.html): install, settings, the card, updates, accessibility and problems.

## Licence

The plug-in is MIT, by TheMightyTRexUK. Lingarr and LibreTranslate are made by others, under their own licences (both AGPL-3.0).

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
