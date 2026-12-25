# Maintainerr: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Maintainerr has no settings in Starboard. Everything else is set in the app itself, on its own page: open it with **Open Maintainerr** on its page.

## Buttons that run in Maintainerr

From version 1.2.0, Maintainerr's page has these buttons under **Actions**:

- **Run the rules now** fills Maintainerr's collections from its rules. It removes nothing.
- **Act on the collections now** does what each rule says to the films and series in its collections, which can remove
  them. It does not run at once. It waits under **What it asked other apps to do**, on the same page. You then select
  **Review**, read what it will do and give your Starboard password.

Maintainerr has no sign-in, so Starboard needs no key for it. Its own page is open to anyone on your home network, and
it shows the keys you give it, such as Jellyfin's. Give it a Jellyfin key made only for it, so you can stop that key in
Jellyfin at any time.

## Buttons

Maintainerr's page, in **Settings**, then **Apps and plug-ins**, then **Maintainerr**, has these buttons:

- **Open Maintainerr** opens its own page in a new tab. It is there while it is active.
- **Turn on** starts it, and Starboard chooses a free port for its page. **Turn off** stops it and keeps its folder.
- **Try again** starts it again when it did not start.
- **Check for an update** is there when this Starboard is newer than the version was made for.
- **Remove Maintainerr** stops it and takes it away. You choose where its folder goes; nothing is deleted.

## Things to note

- Maintainerr changes nothing until you give it keys and a rule with an action that removes.
- Starboard gives it no key and no media folder: anything it removes, it removes through Jellyfin or Seerr, with the keys you gave it.
- Maintainerr keeps its rules and choices in its own folder in Starboard's data, `data/plugins/maintainerr`.
- Its settings are kept when you update or turn it off, and when you remove it they stay in its folder.

## Find out more

- [Install](../maintainerr/install.md)
- [Dashboard card](../maintainerr/dashboard-card.md)
- [Problems](../maintainerr/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
