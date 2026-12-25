# Soulseek: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Soulseek's settings are on its page in Settings: go to **Settings**, then **Find and download**, then **Soulseek**. Starboard draws them and keeps them; secrets are never shown again once saved.

## Before you start

| Setting | What it does | Default |
|---|---|---|
| **I understand how Soulseek works** | Soulseek is a network where people share files. Other users can tell your Soulseek name and, without the VPN, your internet address. Downloading music or books you have no right to may be against the law where you live. You choose what you download. Nothing signs in until this is on. | Off |

## Your Soulseek account

| Setting | What it does | Default |
|---|---|---|
| **Soulseek name** | Your own free Soulseek account. Choose a name nobody else uses: the first sign-in makes the account. Required. | Empty |
| **Soulseek password** | Use a password you do not use anywhere else. It is kept only in this plug-in's own folder on your server, in slskd's settings file, and Starboard never shows it again. Required. | Empty |

![Soulseek's settings, with Soulseek name outlined](../../images/plugins/soulseek/settings-1-account.png)

## Sharing

| Setting | What it does | Default |
|---|---|---|
| **What you share** | **Nothing (recommended)** or **One folder I choose**. Soulseek expects people to share, and some users refuse people who share nothing. Sharing is where most legal risk is, so it is off until you choose. | Nothing |
| **Folder to share** | Used only when you share one folder. It is shared read only, inside `media/music`. The downloads folder (`media/music/slskd`) is never shared. | Empty |

![Soulseek's settings, with What you share outlined](../../images/plugins/soulseek/settings-2-sharing.png)

## Use it in Reelix

On the same page, **Use it in Reelix** lists what to give Reelix. That is this server's address, port 5030, the API key and the downloads folder.

In Reelix, go to **Settings**, then **Download clients**, then **Add**, and choose **slskd (Soulseek)**. Give it those values and leave **Also add the slskd indexer** on. Soulseek never changes Reelix for you. Keep the API key private.

## Apply settings now

The helper sends your settings to slskd about once a minute, and when they change. **Apply settings now** does it at once and says what happened.

## Good to know

- Downloads go to `media/music/slskd`. Reelix reads them from there and moves, links or copies them into your library.
- Soulseek runs inside the VPN, so other people get the VPN's address. The VPN does not forward a port for it, so some people cannot connect to you. Searching and downloading still work, with fewer sources and sometimes a longer wait in a queue.
- Changing the name or the password changes slskd's settings file and signs in again.

## Find out more

- [Dashboard card](../soulseek/dashboard-card.md)
- [Problems](../soulseek/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
