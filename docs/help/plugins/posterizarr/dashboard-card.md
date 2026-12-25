# Posterizarr: Dashboard card
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Posterizarr adds 1 card you can put on your dashboard. It starts with a band: Posterizarr's logo and name and a status in words. A footer says when it last changed.

## Posters

Shows how many pictures Posterizarr has made, and how many items are still without artwork.

- **How often it updates:** every 10 minutes while the dashboard is open. Nothing is asked while the browser tab is hidden.
- **Example:** 1,240 pictures made. 12 items still without artwork.

**Run now**, on its page, starts a run straight away. A message says whether it started.

## What the status says

| Status | Means |
|---|---|
| **OK** | **Make posters** is on and Posterizarr is ready for its next run. |
| **Working** | The band says "Making posters": a run is going now. |
| **Inactive** | The band says "Off": **Make posters** is off, so nothing runs. |
| **Needs setting up** | The band says "Needs a TMDB token". Enter it in its settings. |
| **Waiting** | It started moments ago and Posterizarr is not answering yet. The band says "Starting". |
| **Warning** | Something stops it. The band says "No Jellyfin" or "Problem", and the card says why. |

It asks Posterizarr every 5 minutes, starting 20 seconds after it starts.

## Add it to your dashboard

1. Select **Edit dashboard**.
2. In **Add a card**, choose the card. Its name ends with (Posterizarr): **Posters (Posterizarr)**.
3. Select **Save**.

Posterizarr must be added and active first. Read [Install](../posterizarr/install.md).

## Find out more

- [Use and change the dashboard, in Starboard's help](../../topics/use-the-dashboard.md)
- [Settings](../posterizarr/settings.md)
- [Problems](../posterizarr/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
