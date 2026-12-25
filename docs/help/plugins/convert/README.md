# Convert
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Convert re-encodes films and series to HEVC or AV1 at night. It keeps a new file only when it saves at least 20% and passes a VMAF check; originals go to the holding folder. Off until turned on.

A plug-in for Starboard (plug-in API 1.24 or later), in its own container with FFmpeg and Netflix's VMAF tool. It has no page of its own: everything is on its page in **Settings**, then **Watch and listen**, then **Convert**.

## Who it is for

People whose films and series take more room than they need, and who want to save it without losing picture quality. Tdarr does much more, with its own page and rules. Convert does one thing, with two checks before it changes anything.

## How it decides

For each file, one at a time, largest first:

1. It makes a new copy in HEVC or AV1 in its own holding folder. Sound, subtitles and chapters are copied as they are.
2. **Saving:** the new copy must be at least 20% smaller, or more if you choose. If not, the original stays and the copy is removed.
3. **Picture:** Netflix's VMAF compares the new picture with the original, out of 100. Under 93, or the score you choose, the original stays and the copy is removed.
4. **Kept:** the original moves to `media/.holding/convert`, at the same place it was, and the new copy takes its name, so Jellyfin and Reelix follow it.

Originals are never deleted. **Put back**, on **Holding folder**, returns one. To free the space for good, delete them from the holding folder yourself.

It skips files that are already HEVC or AV1, smaller than 200 MB or larger than 1080p. It also skips files changed in the last hour, or not `.mkv`, `.mp4` or `.m4v`. Each file is tried once.

## Set it up

1. Choose **Convert to**: **HEVC** plays on most devices; **AV1** makes smaller files that play on newer devices.
2. Choose **Films**, **Series** or both, and the hours: **Start from** and **Start nothing after**.
3. Turn on **Convert files** and select **Save**.

## What it may do

- It can change: your media folder, read and write (`library:holding`, high risk). It moves originals into its holding folder (`media/.holding/convert`) and puts the new file in their place.
- It can change: its own folder in Starboard's data (`data/plugins/convert`), with the list of files it tried.
- It can reach: Starboard only. It has no internet and no home network.

It runs read only, as the media folder's owner (not root), with no extra rights, like every plug-in. Its image is built from this folder at release; until then the catalogue lists it as coming soon.

## Memory and processor

- **main:** 512 MB of memory and 1 processor core at most, at the lowest priority.

Measured, as Starboard runs it (22 December 2026): about 14 MiB at rest. While converting it uses its whole core.

A 20-second 720p test film took 76 seconds to convert to HEVC and check with VMAF, using up to 266 MiB. At that pace a two-hour 1080p film takes about 17 hours, at the lowest priority, so it can run on well past its hours. This is why it is off by default.

## Help

[Convert's help pages](https://themightytrex.github.io/starboard-plugins/help/plugins/convert/index.html): install, settings, the card, updates, accessibility and problems.

## Licence

The plug-in is MIT, by TheMightyTRexUK. FFmpeg (LGPL and GPL parts) and VMAF (BSD-2-Clause-Patent, by Netflix) are made by others, under their own licences.

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
