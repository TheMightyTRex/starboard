# Lingarr: Install
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Add Lingarr from Starboard's **Catalogue**, where it is listed under **Apps you can add**. Starboard shows what it may do and tests it before anything is added. At the end, Lingarr is active and reads your films and series from Reelix.

## Before you begin

- Starboard with plug-in API 1.21 or later.
- Reelix added to Starboard, in **Settings**, then **Apps**. Starboard gives Lingarr Reelix's address and key, so you do not enter them.
- English subtitle files beside your films and series, such as `Film (2020).en.srt`. Lingarr translates from English only.
- About 2 GB free in Starboard's data for the app and one language.
- Your Starboard password. Adding and removing a plug-in ask for it.

## What it may do

Starboard lists these before you add it, each with its risk.

| Permission | Risk |
|---|---|
| Use Reelix's API key, kept by Starboard (`reelix:key`) | High |
| Reach other computers on your home network, and the internet (`network:lan`) | Medium |

What it runs:

- **main:** a small helper. It reaches only Starboard, Lingarr and the engine, on its own network: it cannot reach your home network or the internet. It can use its own folder in Starboard's data (`data/plugins/lingarr`).
- **app:** Lingarr. It reaches Reelix on your home network. It can use its own folder in Starboard's data and the `movies` and `tv` folders in your media folder, as the media folder's owner. It has no web page on your home network.
- **engine:** LibreTranslate, the translation engine. It reaches the internet only to fetch the language you chose. It can use its own folder in Starboard's data, where it keeps that language. It reads no media.

What it changes in your media folders: it adds a translated subtitle file beside each English one, such as `Film (2020).fr.srt`. It changes no film, no English subtitle and deletes nothing there. Removing the plug-in leaves the translated files where they are.

No subtitle text leaves your server: Lingarr may use only the engine in this plug-in. Read [Settings](../lingarr/settings.md).

Like every plug-in, it runs read only, as a user that is not root, with no extra rights. Its images are pinned by digest, so what you approved is what runs.

## Memory and processor

- **main:** 64 MB of memory and 0.25 of a processor core at most.
- **app:** 384 MB of memory and 1 processor core at most, and 128 processes.
- **engine:** 512 MB of memory and 1 processor core at most, and 128 processes.

Measured, as Starboard runs it (22 December 2026):

- 267 MiB at rest, with French chosen: main 14.3 MiB, app 80.2 MiB and engine 172.7 MiB. About 0.1% of a processor core.
- While translating, the engine grew to about 395 MiB and Lingarr to about 114 MiB, and went back down after.

The images are about 1.5 GB to download together (Lingarr 0.5 GB, LibreTranslate 1 GB). Each language the engine fetches takes about 200 MB in its folder.

## Add it

1. Go to **Settings**, then **Plug-ins**, then **Catalogue**.
2. Under **Apps you can add**, find **Lingarr** and select **Install…**.
3. A slide-out opens with what it can read, change and reach. Read it all.
4. Enter your Starboard password and select **Install Lingarr**. To stop, select **Cancel**: nothing is installed.
5. Lingarr's own page opens under **Settings**, then **Watch and listen**. It needs a language first: choose **Translate into**, select **Save**, then select **Turn on**.

### Add it by its address

On the **Catalogue** page, under **Add one from elsewhere**, paste this into **The plug-in's manifest address**. Then select **What it does** and carry on from step 3:

```text
https://raw.githubusercontent.com/TheMightyTRex/starboard-plugins/main/lingarr/starboard-plugin.json
```

Or run its installer, `install.py` in its folder, on any computer with Python, and give your Starboard's address.

## Set it up

1. Wait up to 5 minutes for its **Subtitle translation** card or page to say **Ready**. The first start fetches the language, about 200 MB.
2. Select **Translate now** to translate up to 10 films that have an English subtitle and none in your language.
3. To translate new subtitles each night, turn on **Translate new subtitles by itself** and select **Save**.

## Remove it

1. Go to **Settings**, then **Watch and listen**, then **Lingarr**.
2. Under **Remove**, select **Remove Lingarr**.
3. Choose where its folder goes. **Keep it with Starboard's data** (in `data/plugins/.removed`) or **Move it to the holding folder**. The holding folder is listed in **System**, **Clean up**, where you can put it back or delete it for good.
4. Enter your Starboard password and select **Remove**.

Its containers stop and go. Nothing is deleted: the translated subtitles stay beside your films and series, and Jellyfin carries on offering them.

To stop it for a while instead, select **Turn off** on its page: its settings and folder are kept.

## Find out more

- [What Lingarr does](../lingarr/README.md)
- [Settings](../lingarr/settings.md)
- [Problems](../lingarr/problems.md)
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
