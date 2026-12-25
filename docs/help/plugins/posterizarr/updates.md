# Posterizarr: Updates
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Posterizarr 0.1.0 is the latest version. It needs Starboard with plug-in API 1.21 or later.

## Versions

| Version | Needs plug-in API | Released |
|---|---|---|
| 0.1.0 | 1.21 or later | 22 December 2026 |

The catalogue offers each Starboard the newest version it can run.

## What is new in 0.1.0

Added:

- Posterizarr as a plug-in for every Jellyfin library, with three styles to choose from and a Run now button. It is off until you turn on Make posters.

## How an update is kept safe

- Posterizarr has no step before an update: Starboard stops it, installs the new version and starts it again. A run that was going stops, and the next one starts at the nightly hour or with Run now.
- Starboard waits for its helper to answer its health check. If it does not, Starboard goes back to the version you had by itself.
- Your settings, its folder and the artwork in Jellyfin are kept.
- **Roll back** brings back the older Posterizarr and your settings. It does not bring back its folder as it was. If the newer app changed its own data, that stays.

## Update it

1. Go to **Settings**, then **Plug-ins**. When a newer version is known, Posterizarr has an **Update** chip in **Manage**.
2. Select **Posterizarr** to open its page.
3. In **Versions**, select **Update to** and the new version.
4. Read **What is new since** your version and **How the update is kept safe**, enter your Starboard password, and select **Update Posterizarr**.
5. When the dialog says it is updated, select **Done**.

## Roll it back

1. On Posterizarr's page, in **Versions**, select **Roll back to** and the version you had.
2. Enter your Starboard password and select **Roll back**.
3. When the dialog says it is back on that version, select **Done**.

Rolling back needs no download, and only one earlier version is kept.

## Find out more

- [Update a plug-in and roll it back, in Starboard's help](../../topics/update-a-plugin.md)
- [Posterizarr's changes, in full](https://github.com/TheMightyTRex/starboard-plugins/blob/main/posterizarr/starboard-plugin.json)
- [Problems](../posterizarr/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
