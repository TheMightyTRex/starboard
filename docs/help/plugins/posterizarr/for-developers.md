# Posterizarr: For developers
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

How Posterizarr is built, for anyone who wants to change it or make one like it. It is MIT, by TheMightyTRexUK, and works with plug-in API `>=1.21 <2.0`.

## Its files

- [`starboard-plugin.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/posterizarr/starboard-plugin.json)
- [`helper.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/posterizarr/helper.py), the helper
- [`config.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/posterizarr/config.json), Posterizarr's first settings
- [`install.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/posterizarr/install.py)
- [`logo.svg`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/posterizarr/logo.svg)
- [`tests/test_lingarr_posterizarr.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_lingarr_posterizarr.py)
- [`tools/make_app_helpers.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tools/make_app_helpers.py), which copies `helper.py` and `config.json` into the manifest

## Containers

| Container | Network | Folders | Runs as | Starts | Limits |
|---|---|---|---|---|---|
| `main` | `default` | `data:/helper` | `10001:10001` | `always` | 64 MB, 0.25 core |
| `app` | `lan` | `data:/config`, `data/assets:/assets` | `10001:10001` | `always` | 1024 MB, 1 core, 256 processes |

Each image is pinned by digest in the manifest:

- `main`: `docker.io/library/python@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89`, the official Python 3.12 image on Alpine
- `app`: `ghcr.io/fscorrupt/posterizarr@sha256:31e5b387c96a2c4baa9aca03db0df193fe650dc9e248e77e6d14ac856f347efb`, Posterizarr 4.0.12

## What Starboard calls

| Path | What it is |
|---|---|
| `GET /health` | Health: 200 while the helper runs |
| `GET /card` | The Posters card (stat) |
| `POST /run` | The Run now button |
| `GET /sign-in` | The Sign in to Posterizarr page, only with the plug-in's own key in `X-Api-Key` |

## How it works

- **No image of ours.** The helper is Python's standard library only, in the manifest's `files` as `app-0.1.0.py`, run by `command` in the official Python image.
- **First settings.** `config.json` is in the app's `files`, written once before its first start. It turns on Posterizarr's sign-in with the user `starboard` and `{secret:web_password}`, turns telemetry and self-updating off, and leaves no Jellyfin library out (`LibstoExclude` empty). Posterizarr adds the rest of its settings itself on the first start.
- **The switch.** `switch` is `enabled`, off by default. While it is off, the helper starts nothing and refuses **Run now**.
- **Settings.** The helper reads `GET /api/config`. It sets Jellyfin's address and key (`{jellyfin:url}` and `{jellyfin:key}`), the keys from the plug-in's settings and the style. It sends this back with `POST /api/config`, once each time they change.

  It calls Posterizarr with basic sign-in.
- **Runs.** The helper turns Posterizarr's own schedule off (`POST /api/scheduler/disable`) and starts each run with `POST /api/run/normal`: once a night at the chosen hour, and with **Run now**. It checks `GET /api/status` first, so a run is never started twice.
- **The card** adds `posters`, `backgrounds`, `seasons` and `titlecards` from `GET /api/assets/stats`, and takes the items still without artwork from `GET /api/assets/overview`.

## Find out more

- [The plug-in collection's developer pages](https://themightytrex.github.io/starboard-plugins/help/developers/plug-in-api.html)
- [App plug-ins](https://themightytrex.github.io/starboard-plugins/help/developers/app-plug-ins.html)
- [Plug-in manifest reference](../../developers/plugin-manifest-reference.md)
- [Plug-in API reference](../../developers/plugin-api-reference.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
