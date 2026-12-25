# AudioBookBay (cached): For developers
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

How it is built, for anyone who wants to change it or make one like it. It is MIT, by TheMightyTRexUK, and works with plug-in API `>=1.29 <2.0`. It is not made by or connected to AudioBookBay.

## Its files

- [`starboard-plugin.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/starboard-plugin.json)
- [`app.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/app.py): routes, settings, the two ways out
- [`abbscraper.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/abbscraper.py): the gentle reader and its stop rules
- [`abbparse.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/abbparse.py): reads listing and details pages
- [`abbstore.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/abbstore.py): SQLite with a full-text index
- [`sbplugin.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/sbplugin.py), [`Dockerfile`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/Dockerfile), [`install.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/install.py), [`logo.svg`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/audiobookbay/logo.svg)
- [`tests/test_audiobookbay.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_audiobookbay.py) and saved pages in `tests/fixtures/audiobookbay`

## How it works

- One container on the VPN network, Python's standard library only. It reads the site through the VPN, or, if you choose, through Starboard's fetch (`fetch` permission and the site names in `fetch`).
- A Starboard job runs every 6 hours and only starts a read when one is due (every 3 days by default). The read runs in the background.
- Search is SQLite FTS5: every word that is not a stop word must match, best match first, with the title and author counting most.
- The Discover page is Starboard's `discover` field (API 1.29): Starboard POSTs `/discover` for each view and search, and `/item` for Add.

  The answer to `/item` is a magnet link, which Starboard sends to Reelix. The plug-in never has Reelix's key.
- `POST /search` is for Search the sites. Starboard sends `{"q": "words", "limit": 20}` under **Audiobooks** before it asks Reelix, and the plug-in answers `{"source", "total", "results"}`. Each result has a text `id` (the one `/item` takes), `title` (with the author), `size` in bytes, `published`, `info_url` (the audiobook's page) and `categories` (`[3030]`). Fewer than 2 letters gives no results, and `limit` is at most 100.
- When the cache answers with no results, is turned off or does not answer, Starboard searches the sites through Reelix as before. **Get** on a cached row goes through `/item`, the same as **Add** on Discover.

## Find out more

- [Plug-in API reference](../../developers/plugin-api-reference.md)
- [Settings](../audiobookbay/settings.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
