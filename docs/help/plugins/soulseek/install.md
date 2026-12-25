# Soulseek: Install
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Add Soulseek from Starboard's **Catalogue**, where it is listed under **Downloads**. Starboard shows what it may do and tests it before anything is added. Soulseek then needs your own free Soulseek account before it does anything.

## Before you begin

- Starboard with plug-in API 1.15 or later, and the VPN (Gluetun) that Starboard sets up in **Install apps**. Soulseek runs inside the VPN so other people on the network meet the VPN's address and not yours.
- A free Soulseek account: a name nobody else uses and a password you use nowhere else. The first time slskd signs in with a new name, Soulseek makes the account. Starboard never makes one for you and never asks for your password anywhere but this plug-in's own settings.
- Your Starboard password. Adding and removing a plug-in ask for it.
- Room: about 100 MB of memory while it runs, more while it downloads. Read [Memory and processor](#memory-and-processor).

## What it may do

Starboard lists these before you add it, each with its risk.

| Permission | Risk |
|---|---|
| Run inside your VPN connection (`network:vpn`) | Medium |
| Open a page on your home network (`network:port`) | Low |

What it runs:

- **main:** a small helper that gives slskd your settings. It can use its own folder in Starboard's data and your `media/music` folder.
- **app:** slskd, the Soulseek program. It can use its own folder, your `media/music` folder (it saves to `media/music/slskd`), and Soulseek's network through your VPN. Its web page opens on port 5030 of this server.

Like every plug-in, both run read only, as a user that is not root, with no extra rights. Starboard also warns you that this plug-in shares files with other people over the internet.

## Memory and processor

- **main:** 48 MB of memory and 0.2 of a processor core at most.
- **app:** 256 MB of memory and 1 processor core at most. Measured with no account signed in: about 93 MB and 1.5% of a core, resting. It uses more while it is signed in, searching and downloading.

## Add it

1. Go to **Settings**, then **Plug-ins**, then **Catalogue**.
2. Under **Downloads**, find **Soulseek** and select **Install…**.

![The Catalogue under Downloads, with Install… beside Soulseek (step 2) outlined](../../images/plugins/soulseek/install-1-catalogue.png)

3. A slide-out opens with what it can read, change and reach, and a warning that it shares files over the internet. Read it all.

![The Install Soulseek? slide-out, with the line about sharing files over the internet (step 3) outlined](../../images/plugins/soulseek/install-2-what-it-may-do.png)

4. Enter your Starboard password and select **Install Soulseek**. To stop, select **Cancel**: nothing is installed.

![The foot of the install slide-out, with Your Starboard password filled in and Install Soulseek (step 4) outlined](../../images/plugins/soulseek/install-3-password.png)

5. Soulseek's own page opens under **Settings**, then **Find and download**. Work through it in order: read the notice and turn on **I understand how Soulseek works**. Enter your Soulseek name and password, choose what you share (nothing is the default), save, then select **Turn on**. Read [Settings](../soulseek/settings.md).
6. Starboard adds Soulseek's page to the VPN's ports, which restarts the VPN apps once. Give it a minute, then the card says **Signed in**.

### Add it by its address

On the **Catalogue** page, under **Add one from elsewhere**, paste this into **The plug-in's manifest address**. Then select **What it does** and carry on from step 3:

```text
https://raw.githubusercontent.com/TheMightyTRex/starboard-plugins/main/soulseek/starboard-plugin.json
```

Or run its installer, `install.py` in its folder, on any computer with Python, and give your Starboard's address.

## Remove it

1. Go to **Settings**, then **Find and download**, then **Soulseek**.
2. Under **Remove**, select **Remove Soulseek**.
3. Choose where its folder goes: **Keep it with Starboard's data** (in `data/plugins/.removed`) or **Move it to the holding folder**. Its folder holds slskd's settings file, which has your Soulseek password in it. To delete it for good yourself, choose the holding folder.
4. Enter your Starboard password and select **Remove**.

Your downloads in `media/music/slskd` stay where they are. Nothing in Reelix is changed.

## Find out more

- [What Soulseek does](../soulseek/README.md)
- [Settings](../soulseek/settings.md)
- [Problems](../soulseek/problems.md)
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
