# Style eras: For developers
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

How Style eras is built. It is MIT, by TheMightyTRexUK, and works with plug-in API `>=1.14 <2.0`.

## Its files

- [`starboard-plugin.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/style-eras/starboard-plugin.json): the 32 styles
- [`eras.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/style-eras/eras.json): era notes and each era's motion
- [`logo.svg`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/style-eras/logo.svg)
- [`CHANGELOG.md`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/style-eras/CHANGELOG.md)

## How it works

Each style is one entry in `styles`, with a light and a dark set of colours and the shape fields of API 1.2. These are radius, font, shadow, card, button, tab, header, side menu and chip styles, texture, gradient and glass. Starboard writes the CSS itself and checks contrast. A manifest may carry at most 32 styles, which is why these are not in the Styles plug-in.

## Motion

The styles API has no motion fields. `eras.json` records each era's motion for the gallery and for a future API.

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
