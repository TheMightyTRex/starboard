# Audiobook server
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Audiobook server shares your audiobooks folder as an OPDS catalogue, so a listening app on your home network can browse, search and play them. It only reads the folder.

An app plug-in for Starboard (plug-in API 1.16 or later). It runs outside the main install, in Starboard's locked-down containers. Starboard chooses its port on your home network (8097 when it is free). It shows the address to give your app on the plug-in's page, under **Address for your listening app**.

## Who it is for

People who keep audiobooks in Starboard's `audiobooks` folder. They want to play them in an app that reads OPDS catalogues, without running a whole audiobook app. Audiobookshelf stays the choice for listening progress, accounts and a web player.

## Set it up

1. Add it from Starboard's **Catalogue**, under **Books**.
2. Go to **Settings**, then **Watch and listen**, then **Audiobook server**, and copy the address under **Address for your listening app**.
3. In your listening app, add an OPDS catalogue with that address. No user name or password is needed.

It reads the folder when it starts and every hour. Select **Scan now** after adding books to list them straight away.

## How it reads the folder

- A folder with sound files in it is one book, with its files in order as its parts: `Author/Title` or `Author/Series/Title`.
- A sound file straight in an author's folder is a book of its own.
- A picture in the book's folder is its cover; one called `cover` or `folder` comes first.
- When a book has Audiobookshelf's `metadata.json`, its title, authors, narrators, series and description are used.
- Sound files: M4B, M4A, MP3, Ogg, Opus, FLAC, AAC and WAV. Hidden folders and files are skipped.

## What it may do

- It can read: `media/audiobooks`, read only. It never changes, adds or removes a file.
- It can change: its own folder in Starboard's data (`data/plugins/audiobook-server`), which holds only its program.
- It can reach: other computers on your home network.
- It can reach: its own catalogue on your home network, at this computer's address and a port Starboard chooses. **No password is asked for yet**, so anyone on your home network can browse and play your audiobooks. Passwords and listening progress come in a later version.

It runs read only, as a user that is not root, with no extra rights, like every plug-in. Its image, pinned by digest:

- `main`: `docker.io/library/python@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89` (Python 3.12 on Alpine)

## Memory and processor

- **main:** 64 MB of memory and 0.25 of a processor core at most.

Measured, as Starboard runs it (22 December 2026), with 446 books by 109 authors: about 16 MiB at rest, and no processor at rest.

## Help

[Audiobook server's help pages](https://themightytrex.github.io/starboard-plugins/help/plugins/audiobook-server/index.html): install, settings, the card, updates, accessibility and problems.

## Licence

MIT, by TheMightyTRexUK.

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
