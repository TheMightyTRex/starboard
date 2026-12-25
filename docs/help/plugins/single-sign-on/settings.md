# Single sign-on: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Its settings are on its page in Settings: go to **Settings**, then **People and access**, then **Single sign-on**. Starboard draws them and keeps them.

## Single sign-on

| Setting | What it does | Default |
|---|---|---|
| **Use single sign-on** | Leave it off on a server only you use. Off means nothing runs for it. To stop the plug-in completely, turn it off in Settings, Plug-ins, Manage. | Off |
| **This server's Tailscale name** | A name that ends in `.ts.net`, found in Tailscale's admin page under Machines. Set it once. Passkeys are tied to this address for ever. | Empty |

![Single sign-on's settings, with Use single sign-on outlined](../../images/plugins/single-sign-on/settings-1-switch.png)

![Single sign-on's settings, with This server's Tailscale name outlined](../../images/plugins/single-sign-on/settings-2-name.png)

## When other plug-ins need it

If another plug-in needs Single sign-on, Starboard asks before you turn it off or save its switch as inactive. The question names those plug-ins and says they will be turned off too. Nothing is deleted, and you can turn on each again. Choose **Cancel** to leave everything as it is.

## Passkeys are tied to the address for ever

A passkey is made for one web address. A passkey made at one Tailscale name does not work at any other address, and Starboard cannot move it. If the address changes, every person makes their passkeys again.

So choose the name once, and keep it:

- Use the full name that ends in `.ts.net`. You can write it with or without `https://`. A `100.` address, a port or a path is refused, with the reason in words.
- Find the name in Tailscale's admin page under **Machines**, or run `tailscale status` on the server.
- Tailscale needs **MagicDNS** and **HTTPS certificates** turned on in its admin page, under **DNS**, so the provider can have a secure address.
- The plug-in keeps the first valid name in its own folder. If the setting later differs, the card says **Name changed** and keeps the first name. Passkeys made at one address do not work at another.
- **Use the new address** (under **Actions**) asks first, then keeps the name now in the settings. Use it only to start again. No provider exists in this version, so no passkey is lost yet.

## Good to know

- **Check the name** (under **Actions**) says where the name stands. It does not ask Tailscale or any other computer.
- Turning single sign-on off keeps the name. Turning it on again later uses the same one.
- Starboard stays the one page you use and the one list of people: add the people in **Settings**, **People**. Read [Add the people who use your apps](../../topics/add-the-people-who-use-your-apps.md).

## Find out more

- [Dashboard card](../single-sign-on/dashboard-card.md)
- [Problems](../single-sign-on/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
