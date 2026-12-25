# Calibre-Web: For developers
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

How Calibre-Web is built, for anyone who wants to change it or make one like it. It is MIT, by TheMightyTRexUK, and works with plug-in API `>=1.20 <2.0`.

## Its files

- [`starboard-plugin.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/calibre-web/starboard-plugin.json)
- [`install.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/calibre-web/install.py)
- [`start.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/calibre-web/start.py), the start-up Starboard writes into its data folder
- [`logo.svg`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/calibre-web/logo.svg)
- [`tools/sync_calibre_start.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tools/sync_calibre_start.py), which puts `start.py` into the manifest
- [`tests/test_calibre_web.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_calibre_web.py)
- [`tests/test_app_plugins.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_app_plugins.py), the checks it shares with the other app plug-ins

## How it works

- It runs the app's own image, pinned by digest, with the limits in `resources`, and one small start-up file of its own.
- Its container is on the `lan` network. It has `publish` set. `network:port` lets Starboard open its page on the home network. `host_port` is the port Starboard tries first. When that port is in use, Starboard takes the next free one and shows it on the page.
- It has no `settings`, `cards`, `actions` or `health`, so Starboard waits for its container to start after an update.
- It runs read only, as a user that is not root, with no extra rights. What it writes goes in its own folder, `data/plugins/calibre-web`.
- `entrypoint` starts `starboard-start-1.py` (`start.py`), which sets Calibre-Web up, then starts its `cps.py`. It skips the LinuxServer image's start-up, which needs root. `HOME` is `/tmp` and its cache is a `tmpfs`, so it runs read only. Starboard writes the file once, so a changed `start.py` gets a new file name.
- **First start only** (no `app.db` yet): Calibre-Web's own code makes `app.db`, then the start-up sets the admin password from `STARBOARD_ADMIN_PASSWORD` (a `{secret:admin_password}`). The start-up takes it out of the environment, never prints it and never puts it on a command line. It also turns uploads, public sign-up, anonymous browsing and remote sign-in off, and takes upload, edit and delete from the admin. It writes `starboard-first-sign-in.done`, the `ready_file` of `first_sign_in` (plug-in API 1.20), which lets Starboard show the password once.

  It also makes its data folder `711` at every start. That way Starboard (another user) can check that one file is there but cannot list the folder. If it cannot, it stops rather than start with the default password.
- **Every start:** if Calibre-Web has no working library and `/media/books-library` or `/media/books` has `metadata.db`, it is set. A library you chose that still works is never changed.
- `media/books:ro` and `media/books-library:ro` mount two folders, read only, at `/media/books` and `/media/books-library`. `CALIBRE_DBPATH` keeps its own database in `/config`, its folder in Starboard's data.

## Containers

| Container | Network | Folders | Runs as | Starts | Limits |
|---|---|---|---|---|---|
| `app` | `lan` | `data:/config`, `media/books:ro`, `media/books-library:ro` | `10001:10001` | `always` | 384 MB, 0.5 core, 128 processes |

Each image is pinned by digest in the manifest:

- `app`: `lscr.io/linuxserver/calibre-web@sha256:8eabbc9ac4d7fcbc252434493078ba22e4e8c3aa461e11b102020b040c5fc3e6`

## Find out more

- [The plug-in collection's developer pages](https://themightytrex.github.io/starboard-plugins/help/developers/plug-in-api.html)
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
