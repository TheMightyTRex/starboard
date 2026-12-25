# Lingarr: Dashboard card
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Lingarr adds 1 card you can put on your dashboard. It starts with a band: Lingarr's logo and name and a status in words. A footer says when it last changed.

## Subtitle translation

Shows how many subtitles were translated in the last 7 days, and how many films still have an English subtitle and none in your language.

- **How often it updates:** every 10 minutes while the dashboard is open. Nothing is asked while the browser tab is hidden.
- **Example:** 12 translated this week. 38 films still without French.

**Translate now**, on its page, asks Lingarr to translate up to 10 of those films. A message says how many it asked for.

## What the status says

| Status | Means |
|---|---|
| **OK** | Lingarr reads your films and series from Reelix and translates on this server. |
| **Working** | The band says "Translating": Lingarr is translating now. |
| **Needs setting up** | The band says "Choose a language". Choose **Translate into** in its settings. |
| **Waiting** | It started moments ago and Lingarr is not answering yet. The band says "Starting". |
| **Warning** | Something stops it. The band says "No Reelix" or "Problem", and the card says why, such as "Starboard has no Reelix key to give yet: add Reelix in Settings, Apps." |

It asks Lingarr every 5 minutes, starting 15 seconds after it starts.

## Add it to your dashboard

1. Select **Edit dashboard**.
2. In **Add a card**, choose the card. Its name ends with (Lingarr): **Subtitle translation (Lingarr)**.
3. Select **Save**.

Lingarr must be added and active first. Read [Install](../lingarr/install.md).

## Find out more

- [Use and change the dashboard, in Starboard's help](../../topics/use-the-dashboard.md)
- [Settings](../lingarr/settings.md)
- [Problems](../lingarr/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
