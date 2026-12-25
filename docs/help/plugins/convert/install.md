# Convert: Install
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Add Convert from Starboard's **Catalogue**, where it is listed under **Jellyfin**. Starboard shows what it may do and tests it before anything is added. At the end, Convert is active but converts nothing until you turn on **Convert files**.

## Before you begin

- Starboard with plug-in API 1.24 or later.
- Films in `media/movies` or series in `media/tv`.
- Free room in your media folder for one new copy of your largest film while it is made. Leave room too for the originals the holding folder keeps.
- Your Starboard password. Adding and removing a plug-in ask for it.

## What it may do

Starboard lists these before you add it, each with its risk.

| Permission | Risk |
|---|---|
| Move films and series from your library into the holding folder in your media folder, and put them back (`library:holding`) | High |

What it runs:

- **main:** FFmpeg and Netflix's VMAF tool, with a small helper. It reaches only Starboard: no home network and no internet. It reads and writes your media folder, as the media folder's owner, and its own folder in Starboard's data (`data/plugins/convert`).

What it changes: a film or episode is replaced only when its new copy saves at least 20% and passes VMAF. The original moves to `media/.holding/convert`, at the same place it was. Nothing is deleted except a new copy that did not pass, which only Convert made.

Like every plug-in, it runs read only, as a user that is not root, with no extra rights.

## Memory and processor

- **main:** 2048 MB of memory and 4 processor cores at most, at the lowest priority. It uses the number of cores you choose in **Processor cores** (2 by default). It asks for the permission **Use more of this computer**, which needs Starboard with plug-in API 1.35.

Measured, as Starboard runs it (22 December 2026): about 14 MiB at rest.

On 1 core, a 20-second 720p test film took 76 seconds to convert to HEVC and check with VMAF, using up to 266 MiB. A two-hour 1080p film took about 17 hours. With 2 to 4 cores it is about two to four times faster. It is off by default.

## Add it

1. Go to **Settings**, then **Plug-ins**, then **Catalogue**.
2. Under **Jellyfin**, select **Convert**, then **Add**.
3. Read what it may do, enter your Starboard password and select **Add**.
4. On its page, choose its settings, turn on **Convert files** and select **Save**.

## Remove it

1. On its page, select **Remove**.
2. Enter your Starboard password and select **Remove**.

Converted files stay as they are. The originals stay in `media/.holding/convert` until you move or delete them.

## Find out more

- [Settings](../convert/settings.md)
- [Dashboard card](../convert/dashboard-card.md)
- [Problems](../convert/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
