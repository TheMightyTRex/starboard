# Audiobook server: Updates
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Audiobook server 0.1.0 is the latest version. It needs Starboard with plug-in API 1.16 or later.

## Versions

| Version | Needs plug-in API | Released |
|---|---|---|
| 0.1.0 | 1.16 or later | 22 December 2026 |

The catalogue offers each Starboard the newest version it can run.

## What is new in 0.1.0

Added:

- An OPDS catalogue of your audiobooks folder for listening apps on your home network. It has All audiobooks, By author, Newest and a search, with covers and every part of each book.
- It reads the folder only and asks for no password yet, so it is for your home network only.

## How an update is kept safe

- It has no step before an update: Starboard stops it, installs the new version and starts it again. An app that was playing picks up again when it asks for the next part.
- Starboard waits for it to answer its health check. If it does not, Starboard goes back to the version you had by itself.
- **Roll back** brings back the older version. Your audiobooks are never touched.

## Update it

1. Go to **Settings**, then **Plug-ins**. When a newer version is known, Audiobook server has an **Update** chip in **Manage**.
2. Select **Audiobook server** to open its page.
3. In **Versions**, select **Update to** and the new version.
4. Read **What is new since** your version, enter your Starboard password, and select **Update Audiobook server**.
5. When the dialog says it is updated, select **Done**.

## Roll it back

1. On its page, in **Versions**, select **Roll back to** and the version you had.
2. Enter your Starboard password and select **Roll back**.
3. When the dialog says it is back on that version, select **Done**.

## Find out more

- [Update a plug-in and roll it back, in Starboard's help](../../topics/update-a-plugin.md)
- [Audiobook server's changes, in full](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobook-server/starboard-plugin.json)
- [Problems](../audiobook-server/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
