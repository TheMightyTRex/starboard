# Convert: Updates
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Convert 0.2.0 is the latest version. It needs Starboard with plug-in API 1.35 or later.

## Versions

| Version | Needs plug-in API | Released |
|---|---|---|
| 0.2.0 | 1.35 or later | Coming soon |
| 0.1.0 | 1.24 or later | Not released |

The catalogue offers each Starboard the newest version it can run.

## What is new in 0.2.0

Added:

- **Processor cores:** it may use 2, 3 or 4 cores, so a film converts in a few hours instead of most of a day.
- **4K files:** off by default. On, files larger than 1080p are converted too.

## What is new in 0.1.0

Added:

- Converts films and series to HEVC or AV1 in the hours you choose, one file at a time, at the lowest priority. Off until you turn on Convert files.
- Keeps a new file only when it saves at least 20% and passes a VMAF check against the original. Originals move to the holding folder, never deleted, with Put back.

## How an update is kept safe

- Before an update, Starboard asks Convert to finish. If a file is being converted, the update waits up to 50 seconds and then says it is busy, so a long conversion is never cut short by surprise. Select **Stop converting** first to update straight away.
- A half-made copy left when it stopped is removed when it starts again. Originals are never touched by an update.
- Starboard waits for it to answer its health check. If it does not, Starboard goes back to the version you had by itself.
- **Roll back** brings back the older version and your settings. The list of files tried and the holding folder are kept.

## Update it

1. Go to **Settings**, then **Plug-ins**. When a newer version is known, Convert has an **Update** chip in **Manage**.
2. Select **Convert** to open its tab.
3. In **Versions**, select **Update to** and the new version.
4. Read **What is new since** your version, enter your Starboard password, and select **Update Convert**.
5. When the dialog says it is updated, select **Done**.

## Roll it back

1. On its tab, in **Versions**, select **Roll back to** and the version you had.
2. Enter your Starboard password and select **Roll back**.
3. When the dialog says it is back on that version, select **Done**.

## Find out more

- [Update a plug-in and roll it back, in Starboard's help](../../topics/update-a-plugin.md)
- [Convert's changes, in full](https://github.com/TheMightyTRex/starboard-plugins/blob/main/convert/starboard-plugin.json)
- [Problems](../convert/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
