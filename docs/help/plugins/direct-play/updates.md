# Direct play: Updates
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Direct play 1.0.5 is the latest version. It needs Starboard with plug-in API 1.14 or later.

## Versions

| Version | Needs plug-in API | Released |
|---|---|---|
| 1.0.5 | 1.14 or later | 9 December 2026 |
| 1.0.4 | 1.14 or later | 26 November 2026 |
| 1.0.3 | 1.14 or later | 17 November 2026 |
| 1.0.2 | 1.14 or later | 17 November 2026 |
| 1.0.1 | 1.14 or later | 16 November 2026 |
| 1.0.0 | 1.14 or later | 14 November 2026 |

The catalogue offers each Starboard the newest version it can run, so an older Starboard keeps an earlier version.

## What is new in 1.0.5

Changed:

- **Clearer settings:** devices are in two groups (streaming boxes and sticks, televisions and browsers), the slow work is in Re-encode large files, and each setting says whether it only repackages a file or re-encodes the picture.
- **Safer requests:** it refuses a request that is too large or has a bad length, and a sender that stalls cannot hold it up. Its base image is pinned to an exact version.

Fixed:

- **A full disk:** when the disk has no room to write its progress, it no longer stops working until it is restarted. The progress it could not write is kept and written as soon as there is room, a file that ran out of room is not marked as failed, and half-written files are removed. The page says the disk is full.

## What is new in 1.0.3

Changed:

- **Clearer words:** **Look at the library now** is now **Check the library now**. The size settings are now **Shrink 1080p files over**, **Shrink 720p files over** and **Shrink smaller files over**. Its messages put the names of settings in quotation marks.
- **Logo description:** where its logo stands on its own, a screen reader says "Direct play logo", the plug-in's name. It no longer describes the symbol.

## What is new in 1.0.2

Fixed:

- **Jellyfin 12:** it sends Jellyfin's key the way Jellyfin 12 asks for it. Jellyfin no longer refuses its library refreshes and other requests where legacy authorisation is off. Older Jellyfin still works.

## What is new in 1.0.1

Changed:

- **Lighter at rest:** it wakes about once a minute while nothing asks it anything, not twice a second. It writes nothing to its folder when a run goes well.
- **Starts faster:** its image comes with Python's modules already compiled, so a start takes about a quarter of the processor time.
- **Lighter dashboard card:** the cards and the minute's check for work no longer read every file's details each time. With 50,000 files the card answers in about 4 ms instead of 230 ms, and it holds about 45 MB less memory.

## What is new in 1.0.0

Added:

- **Plays directly on the devices you choose:** Rokus, Fire TV Sticks, Chromecast, smart TV apps, web browsers, Apple TV and Nvidia Shield
- **Four fixes, cheapest first:** it repackages the wrong container and adds a sound track your devices play beside the original. It also shrinks large H.264 files and converts old formats to H.264.
- **Checked before it replaces:** it checks the length, the picture, the first sound track and where sound and picture start. It leaves a file that fails as it was.
- **One file at a time, at the lowest priority:** at weekends, in quiet hours or any time, with Pause and Resume
- **On the dashboard:** it shows what it is converting, what is next and how much space it has saved
- **A logo and a status on its cards:** the grey band on each card says if it is converting, waiting, paused or done. It also says when that last changed.
- **Updates safely:** before an update it stops the file it is converting and starts no new one. It converts that file again afterwards.

## How an update is kept safe

- **Before the update** Starboard asks Direct play to get ready. It stops the file it is converting, removes its unfinished copy and starts no new file, as **Pause fixing** does. The original stays as it was. If a file is still being converted after 30 seconds, it says "A file is still being converted. Try again in a minute" and nothing changes.
- **After the update,** or after a Roll back, it carries on. It converts that file again from the start.
- Starboard waits for the new version to answer. If it does not, Starboard goes back to the version you had by itself, with your settings as they were.
- Starboard keeps your settings and its folder.

## Update it

1. Go to **Settings**, then **Plug-ins**. When a newer version is known, Direct play shows an **Update** chip in **Manage**.
2. Select **Direct play** to open its tab.
3. In **Versions**, select **Update to** and the new version.
4. Read **What is new since** your version and **How the update is kept safe**, enter your Starboard password, and select **Update Direct play**.
5. When the dialog says it is updated, select **Done**.

## Roll it back

1. On Direct play's tab, in **Versions**, select **Roll back to** and the version you had.
2. Enter your Starboard password and select **Roll back**.
3. When the dialog says it is back on that version, select **Done**.

Rolling back needs no download, and only one earlier version is kept.

## Find out more

- [Update a plug-in and roll it back, in Starboard's help](../../topics/update-a-plugin.md)
- [Direct play's changes, in full](https://github.com/TheMightyTRex/starboard-plugins/blob/main/direct-play/CHANGELOG.md)
- [Problems](../direct-play/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
