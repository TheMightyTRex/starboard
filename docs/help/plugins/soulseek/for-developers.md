# Soulseek: For developers
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

How Soulseek is built, for anyone who wants to change it or make one like it. It is MIT, by TheMightyTRexUK, and works with plug-in API `>=1.15 <2.0`. slskd itself is AGPL-3.0 and runs unmodified, pinned by digest.

## Its files

- [`starboard-plugin.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/soulseek/starboard-plugin.json)
- [`app.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/soulseek/app.py)
- [`sbplugin.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/soulseek/sbplugin.py)
- [`Dockerfile`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/soulseek/Dockerfile)
- [`install.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/soulseek/install.py)
- [`logo.svg`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/soulseek/logo.svg)
- [`CHANGELOG.md`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/soulseek/CHANGELOG.md)
- [`tests/test_soulseek.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_soulseek.py)

## How it works

- Two containers share the VPN's network (`network: vpn`): `main`, the helper Starboard talks to, and `app`, slskd. Starboard reaches `main` through Gluetun at port 5039 and publishes slskd's port 5030 on Gluetun.
- Starboard can fill `env` only with fixed text and its own `{secret:...}` values, so it cannot pass your Soulseek password to slskd. The helper does: it signs in to slskd's web API as a user Starboard made for it and sends your settings as YAML with `PUT /api/v0/options/yaml`, only when they changed.
- slskd needs a folder where it can run its bundled programs: `tmpfs: ["/run"]` is the one place Starboard allows that, and `DOTNET_BUNDLE_EXTRACT_BASE_DIR` points there.
- slskd keeps an SQLite database, which fails on a pooled (FUSE) disk, so `data:/app` must be on a normal disk. Starboard's data folder is.

## Find out more

- [Plug-in API reference](../../developers/plugin-api-reference.md)
- [Settings](../soulseek/settings.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
