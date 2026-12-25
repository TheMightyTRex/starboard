# AudioBookBay (cached): Install
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Add AudioBookBay (cached) from Starboard's **Catalogue**, where it is listed under **Downloads**. It is optional: nothing in Starboard needs it. Starboard shows what it may do and tests it before anything is added.

## Before you begin

- Starboard with plug-in API 1.29 or later, and the VPN (Gluetun) that Starboard sets up in **Install apps**. The plug-in reads the site through your VPN, the way Reelix reaches its sites.
- Reelix, with at least one torrent site turned on, if you want **Add** to send a book to your downloads.
- Your Starboard password. Adding and removing a plug-in ask for it.
- You need no AudioBookBay account. The plug-in has nowhere to type one and never signs in.

## What it keeps

On your server, in the plug-in's own folder, for each audiobook: its title, author, narrator, series, language, categories, format, size and date. Once its page has been read, it also keeps the torrent's info hash and trackers, and the web addresses of its cover and its page.

It keeps no password, no description, no picture and no file. At most 25,000 audiobooks are kept, about 40 MB, and the oldest go first. **Empty the cache** on the plug-in's page removes it all.

## What it may do

Starboard lists these before you add it, each with its risk.

| Permission | Risk |
|---|---|
| Run inside your VPN connection (`network:vpn`) | Medium |
| Fetch from the AudioBookBay sites it names, through Starboard (`fetch`) | Medium |

The `fetch` permission is used only if you choose **Directly from your home connection**, which is off by default. Like every plug-in, it runs read only, as a user that is not root, with no extra rights.

## Memory and processor

- **main:** 64 MB of memory and 0.3 of a processor core at most. At rest with an empty cache it measured about 26 MiB on the host; it is busy only while it reads the site.

## Add it

1. Go to **Settings**, then **Plug-ins**, then **Catalogue**.
2. Under **Downloads**, find **AudioBookBay (cached)** and select **Install…**.

![The Catalogue under Downloads, with Install… beside AudioBookBay (cached) (step 2) outlined](../../images/plugins/audiobookbay/install-1-catalogue.png)

3. A slide-out opens with what it can read, change and reach. Read it all.

![The Install AudioBookBay (cached)? slide-out, with the line naming the only sites it can reach (step 3) outlined](../../images/plugins/audiobookbay/install-2-what-it-may-do.png)

4. Enter your Starboard password and select **Install AudioBookBay (cached)**. To stop, select **Cancel**: nothing is installed.

![The foot of the install slide-out, with Your Starboard password filled in and Install AudioBookBay (cached) (step 4) outlined](../../images/plugins/audiobookbay/install-3-password.png)

5. Its page opens under **Settings**, then **Find and download**. The first read starts within 6 hours, or select **Read the site now**.
6. When it has read some of the site, **Discover** has a new page named **AudioBookBay**.

### Add it by its address

On the **Catalogue** page, under **Add one from elsewhere**, paste this into **The plug-in's manifest address**. Then select **What it does** and carry on from step 3:

```text
https://raw.githubusercontent.com/TheMightyTRex/starboard-plugins/main/audiobookbay/starboard-plugin.json
```

Or run its installer, `install.py` in its folder, on any computer with Python, and give your Starboard's address.

## Remove it

1. Go to **Settings**, then **Find and download**, then **AudioBookBay (cached)**.
2. Under **Remove**, select **Remove AudioBookBay (cached)**.
3. Choose where its folder goes: **Keep it with Starboard's data** or **Move it to the holding folder**. The folder holds the cache.
4. Enter your Starboard password and select **Remove**.

Nothing in Reelix or in your downloads is changed.

## Find out more

- [What it does](../audiobookbay/README.md)
- [Settings](../audiobookbay/settings.md)
- [Problems](../audiobookbay/problems.md)
- [Add a plug-in, in Starboard's help](../../topics/add-a-plugin.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
