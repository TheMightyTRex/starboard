# Lingarr: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Lingarr's settings are on its page in Settings: go to **Settings**, then **Watch and listen**, then **Lingarr**. Starboard draws them and keeps them. Lingarr has no page of its own, so everything is set here.

## Translating

| Setting | What it does | Default |
|---|---|---|
| **Translate into** | Lingarr makes a subtitle in this language from each English one: French, German, Spanish, Italian, Dutch, Portuguese or Polish. The engine fetches this language once, about 200 MB, and keeps it. | None: choose one |
| **Translate new subtitles by itself** | Each night at 04:00 Lingarr translates up to 10 new English subtitles. Off, it translates only when you select **Translate now**. | Off |

The helper passes a change to Lingarr within 5 minutes of **Save**. When you choose another language, the engine starts again with it within a minute, and fetches it the first time.

## Things to note

- **Nothing leaves your server.** The only translation service Lingarr may use is LibreTranslate, in this plug-in. Every 5 minutes the helper removes any other service, points Lingarr at the engine and keeps Lingarr's telemetry off.
- **Nothing to enter for Reelix.** Starboard gives Lingarr Reelix's address and key as its Radarr and Sonarr, because Reelix answers both APIs. Lingarr reads them each night at 04:00, and once when it is first set up.
- **From English only.** Lingarr translates English subtitle files. A film with no English subtitle is skipped.
- **Machine translation.** The translations are made by a computer, not a person. They are good enough to follow a film, not perfect.
- **Where the files go.** Each translated subtitle is written beside the English one, named with the language, such as `.fr.srt`. Jellyfin finds it there.
- Settings are kept when you update or turn it off, and when you remove it they stay in its folder.

## Find out more

- [Install](../lingarr/install.md)
- [Dashboard card](../lingarr/dashboard-card.md)
- [Problems](../lingarr/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
