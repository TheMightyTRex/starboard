# Wizarr: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

From version 1.2.0, Wizarr has two settings in Starboard and one button. Everything else is set in the app itself, on its own page: open it with **Open Wizarr** on its page.

## Make an invitation

1. In Wizarr, open **Settings**, then **API keys**, and make a key named Starboard.
2. In Starboard, paste it into **Wizarr API key** on Wizarr's page and select **Save**. Starboard asks for your password, keeps the key and never shows it again.
3. Choose **Days an invitation lasts**: 1, 7 or 30 days.
4. Select **Make an invitation**. Starboard makes one in Wizarr for every media server Wizarr knows, and says its code.
5. Open Wizarr, **Invitations**, to copy its link and send it.

Starboard can make 20 invitations an hour. Each is listed under **What it asked other apps to do**, without the key.
To stop Starboard making invitations, delete its key in Wizarr.

## Buttons

Wizarr's page, in **Settings**, then **People and access**, then **Wizarr**, has these buttons:

- **Open Wizarr** opens its own page in a new tab. It is there while it is active.
- **Turn on** starts it, and Starboard chooses a free port for its page. **Turn off** stops it and keeps its folder.
- **Try again** starts it again when it did not start.
- **Check for an update** is there when this Starboard is newer than the version was made for.
- **Remove Wizarr** stops it and takes it away. You choose where its folder goes; nothing is deleted.

## Things to note

- Starboard does not give Wizarr Jellyfin's key. Make one for it in Jellyfin's **Dashboard**, **API keys**, so you can stop it there at any time.
- Wizarr reaches Jellyfin on this computer at `http://host.docker.internal:8096`.
- Invitation links work on your home network only, unless you use the [Remote access](../remote-access/install.md) plug-in or your own address.
- Wizarr keeps its invitations and choices in its own folder in Starboard's data, `data/plugins/wizarr`.
- Its settings are kept when you update or turn it off, and when you remove it they stay in its folder.

## Find out more

- [Install](../wizarr/install.md)
- [Dashboard card](../wizarr/dashboard-card.md)
- [Problems](../wizarr/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
