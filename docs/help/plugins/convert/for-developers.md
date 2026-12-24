# Convert: For developers
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

How Convert is built, for anyone who wants to change it or make one like it. It is MIT, by TheMightyTRexUK, and works with plug-in API `>=1.24 <2.0`.

## Its files

- [`starboard-plugin.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/convert/starboard-plugin.json)
- [`app.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/convert/app.py), the helper
- [`Dockerfile`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/convert/Dockerfile), FFmpeg and the VMAF tool
- [`install.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/convert/install.py)
- [`logo.svg`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/convert/logo.svg)
- [`tests/test_convert.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_convert.py)

## Containers

| Container | Network | Folders | Runs as | Starts | Limits |
|---|---|---|---|---|---|
| `main` | `default` | `data`, `media:holding` | `media` | `always` | 2048 MB, 4 cores, 256 processes (with `resources:more`, plug-in API 1.35) |

Its image is `ghcr.io/themightytrex/starboard-plugin-convert`, built by `.github/workflows/convert-image.yml` only when started by hand, at release, and then pinned by digest.

## What Starboard calls

| Path | What it is |
|---|---|
| `GET /health` | Health: 200 while it runs |
| `GET /card` | The Convert card (stat, bytes) |
| `GET /held` and `POST /held` | The Holding folder page, with Put back (`restore`) |
| `GET /results` | The Last files tried page |
| `POST /stop` | The Stop converting button |
| `POST /update/before` and `/update/after` | The update steps, from `sbplugin.py` |

## How it works

- **The image.** Alpine's FFmpeg, and Netflix's `vmaf` tool built from its 3.0.0 source, checked by SHA-256. Neither Alpine's nor Debian's FFmpeg has the `libvmaf` filter, so FFmpeg decodes both files into two pipes in `/tmp` and the tool scores them, every 5th frame.
- **One at a time.** Once a minute, when on and in its hours, it starts the largest file not tried yet, under `nice -n 19`. HEVC is `libx265` CRF 24, preset medium; AV1 is `libsvtav1` CRF 32, preset 8. The first video stream is converted; sound, subtitles and attachments are copied.
- **The swap.** The new file is made in `media/.holding/convert/.work`. When kept, two renames on one mount: the original into `media/.holding/convert/<same place>`, then the new file into its name. If the second fails, the first is undone.
- **Removing.** The only removal in its code is `_remove_own`, for a file in its own work folder.

## Find out more

- [The plug-in collection's developer pages](https://themightytrex.github.io/starboard-plugins/help/developers/plug-in-api.html)
- [Plug-in manifest reference](../../developers/plugin-manifest-reference.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
