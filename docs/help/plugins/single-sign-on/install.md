# Single sign-on: Install
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Add Single sign-on from Starboard's **Catalogue**, where it is listed under **System**. Starboard shows what it may do and tests it before anything is added. At the end, Single sign-on is added and off, so nothing changes until you choose.

This is the first version. It holds an on and off switch and the Tailscale name the sign-in provider will live at. The provider is not in it yet.

## Before you begin

- Starboard with plug-in API 1.21 or later.
- The Tailscale name of your server, which ends in `.ts.net`. Read [Settings](../single-sign-on/settings.md) for where to find it and why you set it only once.
- Your Starboard password. Adding and removing a plug-in ask for it.

## What it may do

Starboard lists these before you add it.

| Permission | Risk |
|---|---|
| None | Nothing beyond its own folder |

What it runs:

- **main:** it has no network access beyond Starboard's own. It can use its own folder in Starboard's data (`data/plugins/single-sign-on`). It rests after 5 minutes with nothing to do, and Starboard wakes it when its card asks.

Like every plug-in, it runs read only, as a user that is not root, with no extra rights. This version makes no network call, and it never asks Tailscale.

## Memory and processor

- **main:** 32 MB of memory and 0.1 of a processor core at most, and only while its card is being asked. At rest it uses nothing: its container is stopped.

## Add it

1. Go to **Settings**, then **Plug-ins**, then **Catalogue**.
2. Under **System**, find **Single sign-on** and select **Install…**.

![The Catalogue under System, with Install… beside Single sign-on (step 2) outlined](../../images/plugins/single-sign-on/install-1-catalogue.png)

3. A slide-out opens with what it can read, change and reach. Read it all.

![The Install Single sign-on? slide-out, with its list of what it may do (step 3) outlined](../../images/plugins/single-sign-on/install-2-what-it-may-do.png)

4. Enter your Starboard password and select **Install Single sign-on**. To stop, select **Cancel**: nothing is installed.

![The foot of the install slide-out, with Your Starboard password filled in and Install Single sign-on (step 4) outlined](../../images/plugins/single-sign-on/install-3-password.png)

5. Its own page opens under **Settings**, then **People and access**. Read [Settings](../single-sign-on/settings.md), choose the Tailscale name, then select **Turn on**.

### Add it by its address

On the **Catalogue** page, under **Add one from elsewhere**, paste this into **The plug-in's manifest address**. Then select **What it does** and carry on from step 3:

```text
https://raw.githubusercontent.com/TheMightyTRex/starboard-plugins/main/single-sign-on/starboard-plugin.json
```

Or run its installer, `install.py` in its folder, on any computer with Python, and give your Starboard's address.

## Remove it

1. Go to **Settings**, then **People and access**, then **Single sign-on**.
2. Under **Remove**, select **Remove Single sign-on**.
3. Choose where its folder goes: **Keep it with Starboard's data** (in `data/plugins/.removed`) or **Move it to the holding folder**. The holding folder is listed in **System**, **Clean up**, where you can put it back or delete it for good.
4. Enter your Starboard password and select **Remove**.

Its container stops and goes. Your apps and the people in **Settings**, **People** are not touched.

## Find out more

- [What Single sign-on does](../single-sign-on/README.md)
- [Settings](../single-sign-on/settings.md)
- [Problems](../single-sign-on/problems.md)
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
