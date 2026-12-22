# AudioBookBay (cached): Updates
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

AudioBookBay (cached) 0.1.4 is the latest version. It needs Starboard with plug-in API 1.29 or later.

## Versions

| Version | Needs plug-in API | Released |
|---|---|---|
| 0.1.4 | 1.29 or later | 20 December 2026 |
| 0.1.3 | 1.29 or later | 17 December 2026 |
| 0.1.2 | 1.29 or later | 17 December 2026 |
| 0.1.1 | 1.29 or later | 17 December 2026 |
| 0.1.0 | 1.29 or later | 16 December 2026 |

## What is new in 0.1.4

Changed:

- **Clearer help:** under **Audiobooks** in **Search the sites**, Starboard asks the cache first and names its matches "AudioBookBay (cached)". How it works has not changed.

## What is new in 0.1.3

Changed:

- **Gentler on the site.** The gap between two requests is now 20 to 40 seconds, not 5 to 10.

## What is new in 0.1.2

Added:

- **How many audiobooks are in each category.** What is in the cache lists the count for each of the most common categories. These count your cache, not the site.

## What is new in 0.1.1

Added:

- **A log of what it is doing.** The latest line is at the end of the card's text.

Fixed:

- **A short wait when the site does not answer at all,** such as when the VPN is not ready: 30 minutes, not 6 hours.

## What is new in 0.1.0

Added:

- **A searchable copy of AudioBookBay's listings,** read gently every 3 days through your VPN. No sign-in is needed, and it keeps no account.
- **A Discover page and a search source** for audiobooks, with Add sending a book to Reelix.

## How an update is kept safe

- **Before the update** Starboard asks it to get ready: it starts no new read and lets one that is running stop between two requests, for up to 60 seconds. If it is not ready, nothing changes and Starboard says why.
- **After the update,** or after a Roll back, it carries on with its work.
- Starboard waits for the new version to answer. If it does not, Starboard goes back to the version you had by itself, with your settings as they were.
- Your settings and the cache are kept.

## Update it

1. Go to **Settings**, then **Plug-ins**. When a newer version is known, it has an **Update** chip in **Manage**.
2. Select **AudioBookBay (cached)** to open its tab.
3. In **Versions**, select **Update to** and the new version.
4. Read **What is new since** your version, enter your Starboard password, and select **Update AudioBookBay (cached)**.
5. When the dialog says it is updated, select **Done**.

## Find out more

- [Settings](../audiobookbay/settings.md)
- [Problems](../audiobookbay/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
