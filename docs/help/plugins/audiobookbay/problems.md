# AudioBookBay (cached): Problems
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Find what is wrong, then follow the numbered answer.

```flow
title: Find your answer
start: AudioBookBay (cached) is not working as it should
q: What does its card say?
  Not read yet -> 1
  Waiting -> 2
  Stopped early -> 3
  Ready, but Discover is empty -> 4
  Add does not work -> 5
  Search the sites does not show it -> 6
1: Start the first read #start-the-first-read
2: The site asked it to wait #the-site-asked-it-to-wait
3: Find out why it stopped #find-out-why-it-stopped
4: Check the cache #check-the-cache
5: Check Reelix #check-reelix
6: Check Search the sites #check-search-the-sites
```

## Start the first read

The first read starts within 6 hours of turning it on. To start it now, go to **Settings**, **Plug-ins**, **AudioBookBay (cached)** and select **Read the site now**. A read takes about 20 minutes.

## The site asked it to wait

The site refused, slowed it down or showed a bot check. The plug-in stopped, as it always does, and leaves the site alone until the time on the card, a day when the site gave none. It never solves a bot check and never works round one. You can do nothing but wait.

## Find out why it stopped

The card says why: a refusal, a rate limit, a bot check, three errors in a row, or that an update was about to start. After errors, check that your VPN is up and that the site address in **Settings** is one that answers. If the VPN cannot reach the site, you can choose **Directly from your home connection**, which shows your home address to the site.

## Read its log

It keeps a log of what it is doing: when a read starts, why it stopped and how long it waits, and when it finishes. The latest line is at the end of the card's text. For the whole log, run `docker logs plugin-audiobookbay-main` on the server, or ask the plug-in for its `/log` page from inside its container. The last 300 lines are also kept in the `activity.log` file in its data folder.

## Check the cache

Under **What is in the cache** the number of audiobooks should be more than 0. If it is 0 after a read, the site address may be wrong, or the page may have changed so that it cannot be read.

## Check Reelix

**Add** sends a book to Reelix. Reelix needs at least one torrent site turned on, and a download app. Starboard says in words what Reelix said. A book with no download link yet is fetched when you add it, which needs the site to answer.

## Check Search the sites

Under **Discover**, **Search**, **Search the sites**, choose **Audiobooks** and leave the site choice on all sites. Starboard asks the cache first. If the page says "Not in the cache; searched the sites through Reelix", the cache had no match for the words, the plug-in is turned off, or it did not answer, and the page gives the reason when there is one. Use at least 2 letters, and words from the title or the author. A book the plug-in has not read yet is not in the cache, so **Read the site now** in **Settings**, **Plug-ins**, **AudioBookBay (cached)** may help. This needs the Starboard release after 0.46.3.

## Find out more

- [Settings](../audiobookbay/settings.md)
- [Install](../audiobookbay/install.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
