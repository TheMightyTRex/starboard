# Lingarr: For developers
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

How Lingarr is built, for anyone who wants to change it or make one like it. It is MIT, by TheMightyTRexUK, and works with plug-in API `>=1.21 <2.0`.

## Its files

- [`starboard-plugin.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/lingarr/starboard-plugin.json)
- [`helper.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/lingarr/helper.py), the helper
- [`engine-start.sh`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/lingarr/engine-start.sh), which starts the engine with one language
- [`install.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/lingarr/install.py)
- [`logo.svg`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/lingarr/logo.svg)
- [`tests/test_lingarr_posterizarr.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_lingarr_posterizarr.py)
- [`tools/make_app_helpers.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tools/make_app_helpers.py), which copies `helper.py` and `engine-start.sh` into the manifest

## Containers

| Container | Network | Folders | Runs as | Starts | Limits |
|---|---|---|---|---|---|
| `main` | `default` | `data:/helper` | `10001:10001` | `always` | 64 MB, 0.25 core |
| `app` | `lan` | `data:/app/config`, `media/movies`, `media/tv` | `media` | `always` | 384 MB, 1 core, 128 processes |
| `engine` | `lan` | `data:/home/libretranslate/.local` | `10001:10001` | `always` | 512 MB, 1 core, 128 processes |

Each image is pinned by digest in the manifest:

- `main`: `docker.io/library/python@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89`, the official Python 3.12 image on Alpine
- `app`: `ghcr.io/lingarr-translate/lingarr@sha256:c448e581e0970525f6b29aad7db9e9389efe99d30e08b91498fddac68e831261`, Lingarr 1.5.0
- `engine`: `docker.io/libretranslate/libretranslate@sha256:21202863c71d6d0bd56c78a70e76503794e9c6faafd19f8e177ab520d5c21ec7`, LibreTranslate 1.10.0

## What Starboard calls

| Path | What it is |
|---|---|
| `GET /health` | Health: 200 while the helper runs |
| `GET /card` | The Subtitle translation card (stat) |
| `POST /translate` | The Translate now button |

## How it works

- **No image of ours.** The helper is Python's standard library only, in the manifest's `files` as `app-0.1.0.py`, run by `command` in the official Python image. The engine's start script is in its `files` as `start-0.1.0.sh`, run by its `entrypoint`.
- **Sign-in.** On the first start the helper completes Lingarr's onboarding and makes the user `starboard` with `{secret:web_password}`. It then turns Lingarr's sign-in on and makes an API key with `POST /api/auth/apikey/generate`. It keeps the key in `given.json` in its own folder and calls Lingarr with `X-Api-Key`.
- **Local only.** Every 5 minutes the helper reads `GET /api/translationservice`, deletes any service whose provider is not `libretranslate`, and sets `libretranslate_url` to `http://plugin-lingarr-engine:5000` with `PUT /api/translationservice/<id>/settings`. It also sends `telemetry_enabled` false.
- **Reelix as Radarr and Sonarr.** Reelix answers both APIs at `<Reelix>/radarr/api/v3` and `<Reelix>/sonarr/api/v3`. The helper saves the addresses with `POST /api/setting`, the key with `POST /api/setting/encrypted`, and starts the first read with `GET /api/schedule/job/movie` and `GET /api/schedule/job/show`.
- **Paths.** Reelix names files under `/data/media/movies` and `/data/media/tv`. Lingarr has no API for path mappings, so `app` starts with a small `entrypoint`. In a memory-only folder (`tmpfs`), it links `/data/media/movies` and `/data/media/tv` to the mounted `/media/movies` and `/media/tv`.
- **One language.** `engine-start.sh` reads `language` from `/run/starboard/settings.json` and starts LibreTranslate with `LT_LOAD_ONLY=en,<language>`. It checks again each minute and starts the engine again when the choice changes. Before a language is chosen it starts nothing.
- **Translate now** reads `GET /api/media/movies` and sends up to 10 films with an English subtitle and none in the chosen language to `POST /api/translate/bulk`.
- The card adds the last 7 days of `GET /api/statistics/daily/7` and counts `GET /api/translationrequest/active`.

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
