# Posterizarr: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Posterizarr's settings are on its page in Settings: go to **Settings**, then **Watch and listen**, then **Posterizarr**. Starboard draws them and keeps them; secrets are never shown again once saved. Posterizarr's own page has many more choices.

## Posters

| Setting | What it does | Default |
|---|---|---|
| **Make posters** | Off, Posterizarr does nothing. On, it makes artwork for every Jellyfin library each night and when you select **Run now**. | Off |
| **Style** | What Posterizarr adds on top of each picture it fetches: **Title, border and shading**, **Border and shading, no title**, or **The artwork alone**. It applies to posters, season posters, backgrounds and title cards. | Title, border and shading |
| **Run each night at** | The hour of the nightly run, from 0 to 23. | 3 o'clock |

## Artwork sources

| Setting | What it does | Default |
|---|---|---|
| **TMDB read access token** | Needed. Make a free account at themoviedb.org, then copy the API Read Access Token from Settings, API. | Empty |
| **Fanart.tv API key** | Optional. A free personal key from fanart.tv gives more choice of artwork. | Empty |
| **TheTVDB API key** | Optional. A key from thetvdb.com helps with series artwork. | Empty |

## Settings

| Setting | What it does | Default |
|---|---|---|
| **Sign in to Posterizarr** | A page of its own with the user name and password Posterizarr's own page asks for. You can read them, but not change them. | None |

## Things to note

- **Every library.** Posterizarr makes artwork for every Jellyfin library. To leave one out, use its own page.
- **Nothing to enter for Jellyfin.** Starboard gives Posterizarr Jellyfin's address and key.
- **When a change arrives.** The helper passes a change to Posterizarr within 5 minutes of **Save**. Left empty, a key you entered in Posterizarr's own page stays.
- **Its own timer stays off.** The helper starts each run, so Posterizarr's own schedule is turned off each round.
- **No telemetry.** Posterizarr's telemetry is off.
- Settings are kept when you update or turn it off, and when you remove it they stay in its folder.

## Find out more

- [Install](../posterizarr/install.md)
- [Dashboard card](../posterizarr/dashboard-card.md)
- [Problems](../posterizarr/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
