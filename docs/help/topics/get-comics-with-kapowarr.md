[Help centre](../README.md) · Apps · how-to
<!-- help: use / media -->

# Get comics with Kapowarr

Kapowarr finds comics and graphic novels, downloads them and files them in your comics folder. It needs two things
before it can do that: a Comic Vine API key, and a download app for torrents. Starboard gives Kapowarr both, so you
seldom need its own page.

## Before you begin

- Kapowarr is installed. Add it in **Settings**, then **Set up your server**, then **Your install**, under **Extras**.
- Make a free Comic Vine account, then make your API key at comicvine.gamespot.com/api.

## Give Kapowarr your Comic Vine key

1. Go to **Settings**, then **Find and download**, then **Comics**.

   ![Settings, Find and download, with Comics (step 1) outlined, with example data](../images/get-comics-with-kapowarr-1-tab.png)

2. Under **Comic Vine**, enter your key in **Comic Vine API key**, then select **Save changes**.

   ![Kapowarr's Comics settings, with Comic Vine API key (step 2) outlined, with example data](../images/get-comics-with-kapowarr-2-key.png)

3. Enter your Starboard password when it asks. A key is a secret, so Starboard asks again before it sends one.

Kapowarr checks the key with Comic Vine before it keeps it. If Comic Vine does not accept it, the page says so beside the
key. Kapowarr keeps the key. Starboard does not, and never shows it again.

## Send torrents to qBittorrent

1. On the same page, under **Download app**, turn on **Send torrents to qBittorrent**.

   ![Kapowarr's Comics settings, with Send torrents to qBittorrent (step 1 of Send torrents to qBittorrent) outlined, with example data](../images/get-comics-with-kapowarr-3-qbittorrent.png)

Kapowarr tries signing in to qBittorrent first. If it cannot, the page says why beside the switch and nothing changes.

Then Starboard gives Kapowarr the qBittorrent it installed, with its sign-in. It also points Kapowarr's download folder at
the folder qBittorrent uses. Turning it off removes qBittorrent from Kapowarr.

Kapowarr cannot use NZBGet or SABnzbd. It downloads from direct links by itself.

## If something goes wrong

- **Kapowarr has a password of its own:** Starboard needs Kapowarr's API key. Copy it from Kapowarr's own page, under
  Settings, Set up your server, General, into **Settings**, then **Apps and plug-ins**, then **Your apps**, Kapowarr.
- **Kapowarr cannot reach the shared download folder:** an install made before this change does not give Kapowarr that
  folder yet. Go to **Settings**, then **Set up your server**, then **Your install**, and apply your install again.
- **The switch cannot be turned on:** Starboard did not install qBittorrent, or qBittorrent was set up before Starboard
  made its password. Add a download app in Kapowarr's own page.

## Find out more

- [Change your install](change-your-install.md)
- [Find an app's API key](find-an-api-key.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
