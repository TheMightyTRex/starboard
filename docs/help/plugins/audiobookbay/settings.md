# AudioBookBay (cached): Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Its settings are on its page in Settings: go to **Settings**, then **Find and download**, then **AudioBookBay (cached)**. Starboard draws them and keeps them. There is no account or password setting, because the site needs no sign-in for what is kept.

## The site

| Setting | What it does | Default |
|---|---|---|
| **Site address** | The address it reads. Only audiobookbay.lu, audiobookbay.is, audiobookbay.se, audiobookbay.fi and audiobookbay.ws are used. Only audiobookbay.lu answered on 16 December 2026. | `https://audiobookbay.lu` |
| **How it reaches the site** | **Through your VPN** is the way Reelix reaches its sites. **Directly from your home connection** goes out through Starboard and shows your home address to the site, so use it only to get round a VPN that cannot reach the site. | Through your VPN |

![Its settings in Starboard, with How it reaches the site outlined (step 1)](../../images/plugins/audiobookbay/settings-1-site.png)

## Reading the site

| Setting | What it does | Default |
|---|---|---|
| **How often it reads the site** | Every day, every 3 days, every week or every 2 weeks. Each read goes newest first and stops when it reaches audiobooks it already has, then goes a little further back. | Every 3 days |
| **Most requests in one read** | One page at a time, 20 to 40 seconds apart. 150 takes about 75 minutes. 20 to 500. | 150 |
| **Download links** | A download link is on each audiobook's own page, so it takes one request each. **Only when I add one** makes the fewest requests. | For the newest ones each read |

![Its settings on the Reading the site tab, with How often it reads the site outlined (step 1)](../../images/plugins/audiobookbay/settings-2-reading.png)

## What it keeps

| Setting | What it does | Default |
|---|---|---|
| **Most audiobooks kept** | The oldest by date go first. 1,000 to 100,000. | 25,000 |
| **What is in the cache** | How many audiobooks, how much space, how many are in each of the most common categories, and when it last read the site. Read only. | None |

## Buttons

- **Read the site now** starts a read at once, unless the site asked it to wait.
- **Empty the cache** removes everything it keeps. The next read starts again from the newest.

![Its Actions tab, with Read the site now outlined (step 1)](../../images/plugins/audiobookbay/settings-3-actions.png)

## How it keeps to the site's rules

- It reads `robots.txt` first and keeps to it.
- It stops the run on a refusal (403), a rate limit (429), a busy site (503), a bot check, or three errors in a row. It then leaves the site alone for the time the site asked, or a day.
- It never solves a CAPTCHA, never signs in and never works round a block.

## Find out more

- [Install](../audiobookbay/install.md)
- [Problems](../audiobookbay/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
