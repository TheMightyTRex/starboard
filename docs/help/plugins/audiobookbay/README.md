# AudioBookBay (cached)
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

An optional, searchable copy of AudioBookBay's listings, read gently every few days through your VPN. It adds a Discover page and a search source for audiobooks, and Add sends a book to Reelix.

A Starboard plug-in by TheMightyTRexUK, MIT licence. It is not made by or connected to AudioBookBay.

## Optional, and what it keeps

This plug-in is optional. Nothing in Starboard needs it. What it keeps, for each audiobook, in its own folder on your server:

- title, author, narrator, series, language, categories, format, size and date;
- the torrent's info hash and trackers (so Add can make a magnet link), once its page has been read;
- the cover's web address and the page's address.

It keeps no account, no password, no descriptions, no pictures and no files. At most 25,000 audiobooks are kept (you can change that), about 40 MB, and the oldest go first. **Empty the cache** on the plug-in's page removes everything.

## No sign-in

On 16 December 2026 the listings, the info hash and the trackers were all shown without signing in. So the plug-in has no account setting and never signs in. If the site ever asks for a sign-in, the plug-in stops and waits. It never signs in, solves a CAPTCHA or works round a block.

## How it reads the site

- One request at a time, 20 to 40 seconds apart, with a clear User-Agent that names Starboard.
- It reads robots.txt first and keeps to it.
- It stops for the run on a 403, a 429, a 503, a bot check, or three errors in a row. Then it leaves the site alone for the time the site asked (a day when it did not say).
- Every 3 days (you choose) it reads the newest listings until it meets audiobooks it already has, then goes a little further back. At most 150 requests a run (you choose), about 20 minutes.
- It goes out through your VPN, the way Reelix reaches its sites. **Directly from your home connection** is a setting that is off by default and shows your home address to the site.

## What it may do

- It runs inside your VPN connection and uses its own folder in Starboard's data.
- It asks Starboard to fetch pages only when you choose the direct route.
- It runs one small container (64 MB at most).

## You need

- Starboard with plug-in API 1.29 or later, Reelix for Add, and your VPN (Gluetun) from Install apps.

## On the dashboard and in Starboard

- **AudioBookBay (cached)**: a status card.
- **Discover, AudioBookBay**: newest, categories, authors, series and search, with Add.
- **Search the sites**: under **Audiobooks**, Starboard asks the cache first and names its matches "AudioBookBay (cached)". When the cache has nothing for the words, is turned off or does not answer, Starboard searches the sites through Reelix instead and says so. **Get** sends a cached book to Reelix the same way as **Add**. This needs the Starboard release after 0.46.3.

## Settings

- **Site address**, **How it reaches the site**, **How often it reads the site** and **Most requests in one read**. Also **Download links**, **Most audiobooks kept**, **What is in the cache**.

## Add it

In Starboard, go to **Settings**, then **Plug-ins**, then **Catalogue**, and find it under Downloads, or paste this into **Add one from elsewhere**:

`https://raw.githubusercontent.com/TheMightyTRex/starboard-plugins/main/audiobookbay/starboard-plugin.json`

Or run `python3 install.py` in this folder.

## Help

[AudioBookBay (cached) in the plug-ins help centre](https://themightytrex.github.io/starboard-plugins/help/plugins/audiobookbay/index.html)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
