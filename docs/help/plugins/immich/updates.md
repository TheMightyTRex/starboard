# Immich: Updates
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Immich 0.2.1 is the latest version. It needs Starboard with plug-in API 1.17 or later.

## Versions

| Version | Needs plug-in API | Released |
|---|---|---|
| 0.2.1 | 1.17 or later | 9 December 2026 |
| 0.2.0 | 1.17 or later | 27 November 2026 |
| 0.1.1 | 1.17 or later | 26 November 2026 |
| 0.1.0 | 1.17 or later | 25 November 2026 |

## What is new in 0.2.1

Changed:

- **Safer requests:** it refuses a request that is too large or has a bad length, and a sender that stalls cannot hold it up. Its base image is pinned to an exact version. How it works has not changed.

## What is new in 0.2.0

Added:

- **A page for the job queues:** in **Settings**, **Apps and plug-ins**, **Immich**. Each queue has a switch to pause or resume it, and a choice to clear its failed jobs. You no longer need Immich's own pages, which are hard to use with a keyboard or a screen reader.
- **Only when open:** Starboard asks Immich for the queues only while the page is open.

Changed:

- To pause, resume or clear a queue, give the API key the permission `queue.update` (`job.create` on an older Immich). The cards work as before without it.

## What is new in 0.1.0

Added:

- **Three cards for Immich:** how many photos and videos, where the space goes and how full the disk is. The third shows what the job queues are doing.
- **Failed jobs** are said on the jobs card, so a stuck queue does not hide.
- **Light:** it runs only when a card asks, keeps each answer for a minute, and rests five minutes after; nothing at rest.
- **You choose** the address and an API key with only the permissions it needs.

## How an update is kept safe

- **Before the update** Starboard asks Immich to get ready: it starts nothing new and lets anything running finish, for up to 60 seconds. If it is not ready, nothing changes and Starboard says why.
- **After the update,** or after a Roll back, it carries on with its work.
- Starboard waits for the new version to answer. If it does not, Starboard goes back to the version you had by itself, with your settings as they were.
- Your settings and its folder are kept.

## Update it

1. Go to **Settings**, then **Plug-ins**. When a newer version is known, Immich has an **Update** chip in **Manage**.
2. Select **Immich** to open its page.
3. In **Versions**, select **Update to** and the new version.
4. Read **What is new since** your version and **How the update is kept safe**, enter your Starboard password, and select **Update Immich**.
5. When the dialog says it is updated, select **Done**.

## Find out more

- [Settings](../immich/settings.md)
- [Problems](../immich/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
