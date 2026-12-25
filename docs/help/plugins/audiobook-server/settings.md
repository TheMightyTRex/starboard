# Audiobook server: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Audiobook server's page is in **Settings**, then **Watch and listen**, then **Audiobook server**. It has one page and one button.

## Address for your listening app

The OPDS address to add in a listening app on your home network, such as `http://192.0.2.10:8097/opds`. It shows **Home network only**: the catalogue asks for no password yet, so only use it at home.

## Scan now

Reads the audiobooks folder again straight away, so newly added books are listed. It also reads the folder when it starts and every hour. A scan reads folder names only and changes nothing. It runs at most once a minute.

## How books are found

| In the folder | Is listed as |
|---|---|
| `Author/Title/` with sound files | One book by Author, its files in order as its parts |
| `Author/Series/Title/` with sound files | One book by Author, in that series |
| `Author/Title.m4b` | One book by Author |
| A picture in the book's folder | Its cover, one called `cover` or `folder` first |
| Audiobookshelf's `metadata.json` in the book's folder | Its title, authors, narrators, series and description |

Shop numbers in square brackets, such as `[B0CMXTZZN2]`, and a leading year, such as `2019 - `, are taken out of titles.

## Find out more

- [Install](../audiobook-server/install.md)
- [Problems](../audiobook-server/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
