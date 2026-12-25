# Posterizarr: Install
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Add Posterizarr from Starboard's **Catalogue**, where it is listed under **Apps you can add**. Starboard shows what it may do and tests it before anything is added. At the end, Posterizarr is active but makes nothing until you turn on **Make posters**.

## Before you begin

- Starboard with plug-in API 1.21 or later.
- Jellyfin added to Starboard, in **Settings**, then **Apps**. Starboard gives Posterizarr Jellyfin's address and key, so you do not enter them.
- A free TMDB account, for its API Read Access Token. Fanart.tv and TheTVDB keys are optional.
- About 1 GB free for its image, and room in Starboard's data for the artwork it keeps.
- Your Starboard password. Adding and removing a plug-in ask for it.

## What it may do

Starboard lists these before you add it, each with its risk.

| Permission | Risk |
|---|---|
| Use Jellyfin's API key, kept by Starboard (`jellyfin:key`) | High |
| Reach other computers on your home network, and the internet (`network:lan`) | Medium |
| Open its own web page on your home network, at a port Starboard chooses (`network:port`) | Medium |

What it runs:

- **main:** a small helper. It reaches only Starboard and Posterizarr, on its own network: it cannot reach your home network or the internet. It can use its own folder in Starboard's data (`data/plugins/posterizarr`).
- **app:** Posterizarr. It reaches Jellyfin and the internet (TMDB, Fanart.tv and TheTVDB). It can use its own folder in Starboard's data, where it keeps the artwork it makes. Its web page is on your home network at port 8000 when that port is free, or the next free one.

What it changes: the artwork of your Jellyfin items, through Jellyfin's API, once **Make posters** is on. It never changes your media folders. Removing the plug-in leaves the artwork in Jellyfin.

Like every plug-in, it runs read only, as a user that is not root, with no extra rights. Its images are pinned by digest, so what you approved is what runs.

## Memory and processor

- **main:** 64 MB of memory and 0.25 of a processor core at most.
- **app:** 1024 MB of memory and 1 processor core at most, and 256 processes.

Measured, as Starboard runs it (22 December 2026):

- 186 MiB at rest, with Make posters off: main 14.4 MiB and app 171.7 MiB. Under 0.5% of a processor core.
- A run that stopped early (no Jellyfin to reach) went up to about 380 MiB. A full run with ImageMagick takes more, up to its 1024 MB limit.

Its image is about 0.9 GB to download, as it brings PowerShell and ImageMagick.

## Add it

1. Go to **Settings**, then **Plug-ins**, then **Catalogue**.
2. Under **Apps you can add**, find **Posterizarr** and select **Install…**.
3. A slide-out opens with what it can read, change and reach. Read it all.
4. Enter your Starboard password and select **Install Posterizarr**. To stop, select **Cancel**: nothing is installed.
5. Posterizarr's own page opens under **Settings**, then **Watch and listen**, and Starboard turns it on. Under **General**, its **State** says **Active**. **Make posters** is off, so it makes nothing yet.

### Add it by its address

On the **Catalogue** page, under **Add one from elsewhere**, paste this into **The plug-in's manifest address**. Then select **What it does** and carry on from step 3:

```text
https://raw.githubusercontent.com/TheMightyTRex/starboard-plugins/main/posterizarr/starboard-plugin.json
```

Or run its installer, `install.py` in its folder, on any computer with Python, and give your Starboard's address.

## Set it up

1. On Posterizarr's page, under **Artwork sources**, enter the **TMDB read access token**.
2. Under **Posters**, choose the **Style** and the hour it runs each night.
3. Turn on **Make posters** and select **Save**.
4. To start now, select **Run now**. The first run reads every library and can take an hour or more.
5. To open Posterizarr's own page, open **Sign in to Posterizarr** on its page for the user name and password. Then select **Open Posterizarr** under **Its web page**.

## Remove it

1. Go to **Settings**, then **Watch and listen**, then **Posterizarr**.
2. Under **Remove**, select **Remove Posterizarr**.
3. Choose where its folder goes. **Keep it with Starboard's data** (in `data/plugins/.removed`) or **Move it to the holding folder**. The holding folder is listed in **System**, **Clean up**, where you can put it back or delete it for good.
4. Enter your Starboard password and select **Remove**.

Its containers stop and go. Nothing is deleted: the artwork stays in Jellyfin.

To stop it making posters for a while, turn off **Make posters** and select **Save**. To stop it altogether, select **Turn off** on its page: its settings and folder are kept.

## Find out more

- [What Posterizarr does](../posterizarr/README.md)
- [Settings](../posterizarr/settings.md)
- [Problems](../posterizarr/problems.md)
- [Add a plug-in, in Starboard's help](../../topics/add-a-plugin.md)
- [What a plug-in can change, in Starboard's help](../../basics/what-plugins-can-change.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
