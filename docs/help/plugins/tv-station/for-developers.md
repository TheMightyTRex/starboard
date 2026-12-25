# Create your own TV channel: For developers
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

How Create your own TV channel is built, for anyone who wants to change it or make one like it. It is MIT, by TheMightyTRexUK, and works with plug-in API `>=1.25 <2.0`.

## Its files

- [`starboard-plugin.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/starboard-plugin.json)
- [`app.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/app.py): the web server, Starboard's one page and card, the studio's JSON API (reads, changes and uploads), and Jellyfin
- [`studiopage.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/studiopage.py), [`studiopacks.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/studiopacks.py): the studio's page, its fields and its pack cards
- [`studio/`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/studio): the studio's front end, a small Preact app built in CI to `studio.js` and `studio.css`. The file `channels.jsx` has the list of channels, Basics, What it shows and the library picker. The file `packs.jsx` has Broadcast packs and Add a pack from a zip. The file `common.jsx` has the dialog, the slide-out and the sortable list's drag.
- [`schedule.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/schedule.py): the schedule and the breaks, with no input or output
- [`guide.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/guide.py): the channel list (M3U) and the guide (XMLTV)
- [`dog.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/dog.py): the on-screen logo, straps and cards as FFmpeg filters
- [`stream.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/stream.py): one FFmpeg for each channel being watched, shared by its viewers
- [`library.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/library.py): line-ups and clips from Jellyfin
- [`pack.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/pack.py): broadcast packs: the zip rules, the checks with ffprobe, loudness, the placement guides and the template
- [`pack.schema.json`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/pack.schema.json): the JSON Schema for a pack's `pack.json`, checked with no library
- [`promo.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/promo.py): which promos to make and replace, and the FFmpeg command for one
- [`grid.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/grid.py): the schedule grid. Every change is a function on a small JSON document; it works out the week, and the channel that follows it. The studio's Schedule area calls it.
- [`suggest.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/suggest.py): suggests a week from watch history; also a script: `python3 suggest.py --url <Jellyfin> --key <key>`
- [`example_pack.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/example_pack.py): makes the Example TV pack with FFmpeg alone: `python3 example_pack.py <folder> --zip <file>`
- [`sbplugin.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/sbplugin.py)
- [`Dockerfile`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/Dockerfile)
- [`install.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/install.py)
- [`logo.svg`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/logo.svg)
- [`atkinson-hyperlegible-next.woff2`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/atkinson-hyperlegible-next.woff2), the font on the television, with its licence, [`LICENSE-OFL.txt`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/LICENSE-OFL.txt)
- [`CHANGELOG.md`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tv-station/CHANGELOG.md)
- [`tests/test_tv_station.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_tv_station.py), [`tests/test_tv_station_pack.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_tv_station_pack.py) and [`tests/test_tv_station_p9.py`](https://github.com/TheMightyTRex/starboard-plugins/blob/main/tests/test_tv_station_p9.py) (managing channels and adding a pack from a zip)

## Containers

| Container | Network | Folders | Runs as | Starts | Limits |
|---|---|---|---|---|---|
| `main` | `lan`, published (it tries port 8790 first) | `data` | `10001:10001` | `always` | 768 MB, 2 cores |

Its image is built for amd64, arm64 and arm/v7 by `.github/workflows/tv-station-image.yml`, and pinned by digest in the manifest when it is published.

## How the schedule works

A channel is a function from time to programme, an idea from [Clickarr](https://github.com/thegregstengel/clickarr) (MIT); no code is copied. A channel keeps eras.

Each era is a frozen line-up (every programme and its length), the moment it starts, a seed, and the channel's order and times. The plug-in works out what is on at any moment from those. So the guide, the card and the stream always agree, and nothing is kept or run between viewings.

- **Shuffled** uses a SplitMix64 random number generator of its own, so a shuffle is the same on every computer.
- **Episodes in a row and two-part episodes** (1.0.1) are kept in each era, only when set. They are `runs`, a series' own number in a row, up to 12, and `parts`. With `parts`, a run never ends between two parts of one story, known from the episode names. An era from before has neither, so it plays as it did; a change of either starts a new era.
- **By release date** (1.0.1) sorts the whole line-up by premiere date, the same each time round. An episode with no date takes the date of the episode before it in its series.
- **Rules** (1.0.1) are kept on the channel as `rules` (`field`, `op`, `value`) and `rules_match` (`all` or `any`).

  The function `library.lineup` asks Jellyfin for the fields the rules need with the line-up. It also asks for each series once, for an episode's series rating, network, cast and tags.

  It filters each page as it comes, and keeps only the usual line-up fields. With rules and no sources it reads the whole library's films and episodes, up to 5,000. Two source kinds, `person` and `studio`, use Jellyfin's own `PersonIds` and `StudioIds` filters.
- **Schedules by date** (1.0.1) are kept on the channel as `dated` (`id`, `name`, `when`). Each has its own grid file, `<channel>.d-<id>.json`, with its own draft and Undo.

  The class `grid.DatedChannel` answers each moment from the schedule whose days match the local date, the first in the list winning.

  At a midnight between two schedules, the programme on air keeps its slot. Its break runs to the new schedule's first programme that starts at midnight or after. All of this is worked out from the time.
- **The presets** (1.0.1, first made for Make a channel for me) are `presets.py`. Each preset fills in a new channel's `sources`, `rules`, `order`, `run`, `start_on` and `parts`, the same settings the studio changes. Its choices come from Jellyfin's own lists (`/Genres`, `/Years`, `/Studios`) and search (`/Persons`, by words only). Nothing is written before **Make the channel**.
- **Set up a channel or network** (1.0.1, DASH-854) is `wizard.py` and the studio's `setup.jsx`. The call `GET setup` gives every step's choices, and `GET setup/ready` the ready check. The call `GET setup/fill` is Fill it for me: three small reads of Jellyfin (the films' count, `/Genres` with `ItemCounts`, `/Years`).

  The page keeps the draft and sends it once as the op `setup` (`kind` channel or network, `network`, `channels`). First `wizard.draft` checks every answer, and raises `SetupError` with the step (and the channel's index in a network). Then `app.setup_make` makes it with `model.change` and `choose` on the station read for that call. It saves once, so a failure keeps nothing.

  Breaks map to `break_seconds`, `mid_break_seconds`, `trailers` and a `break_grids` column; sound to one `tracks` rule. No schedule code changed, so a line-up is still a pure function of the time, the line-up and the seed.
- **A new line-up** starts at the end of the programme on air, carrying on from the programme that would have come next.
- **Breaks** are planned from the same inputs. They use a broadcast pack's logo with music, an ident, trailers, clips and promos that fit. Later and Coming up next cards fill the rest. The plug-in chooses a pack's idents at random from the break's seed, so the same break always has the same ident.
- **The break cooldown** (1.0.1) narrows each choice of break item to those not shown for the channel's cooldown, else to the one shown longest ago. It reads the last 4 showings of each file that `plays.json` keeps, and counts only those before the programme started. So a programme's breaks stay the same however often they are worked out.
- **Transitions** sit on each cut between programme and break. The last half of a piece that ends on a cut plays as a piece of its own. So each FFmpeg run starts its transition at its own start, paced like the piece, and never holds frames waiting.
- **The stream** carries on from the end of what it has sent, within 8 seconds of the clock. So FFmpeg's first burst never sends anything twice, and a slow start never passes anything over. Every looped input is cut a second after its piece.

## Broadcast packs and promos

- **A pack** is unpacked to a new folder and checked. Only then does it take the place of the one in use, in `/data/packs/station`, `/data/packs/example` or `/data/packs/ch-<channel>`. What the stream uses is kept as `checked.json` beside it. [Make a broadcast pack](https://themightytrex.github.io/starboard-plugins/help/use/make-a-broadcast-pack.html) has the specification.
- **Promos** are made by `POST /jobs/promos`, which Starboard calls each hour of its quiet hours. It runs one FFmpeg at a time, at the lowest priority with one thread, and stops at once when a channel starts. They are kept in `/data/promos`.

## The music pool

- **A pool volume** is a zip of `pool.json`, `LICENCE.txt` and `tracks/<first 16 of sha256>.m4a`. The module `pool.py` checks it (`pool.check`), installs it into `/data/music-pool` with each track kept once by its hash, and removes it. It never removes it while a channel uses a track.

  A track is 30 to 60 seconds and at most 1.5 MB. It has a licence id from the allowed list, its exact credit line, a source link and tags from a fixed list. A volume holds up to 40 tracks and 25 MB; the pool holds up to 200 tracks and 160 MB.
- **The part of a track** for a short title clip is kept in the channel's settings (`music_uses`), never in the pool. The module `trim.py` checks it and cuts it once, when it is saved. That is one FFmpeg job, one thread, lowest priority, into `/data/music-pool/cuts`, named by a hash. The stream plays that file in place of the sound in the clip.
- **Credits** are written by `credits.py` into `LICENCE.txt` and `kit.json` when a pack is exported. `pack.json` and its schema do not change.
- **The builder** is `tools/build_music_pool.py`. It cuts each track and brings it to -23 LUFS, with a true peak no higher than -1 dBTP. It encodes AAC at 128 kbps, names the file by its hash and makes volumes that pass `pool.check`. The script `tools/add_pack_music.py` writes a pack's suggestions into its `kit.json`.

## What Starboard and Jellyfin call

| Path | Who | What it is |
|---|---|---|
| `GET /health` | Starboard | 200 while it runs |
| `GET /card` | Starboard | **What is on now**, a guide card |
| `GET /channels` | Starboard | Its one page, **Studio**, with the link that opens the studio; refused without the plug-in's own key in `X-Api-Key` |
| `POST /actions/example`, `/actions/promos`, `/actions/refresh`, `/actions/stop` | Starboard | Its four buttons |
| `GET /t/<token>/studio`, `/studio/assets/<file>` | People | The studio and its files |
| `GET /t/<token>/studio/api/<read>` | The studio | What it reads: `model`, `channel/<id>`, `sources/<id>`, `library/<id>`, `packs`, `schedule/<id>` and the rest |
| `POST /t/<token>/studio/api/op` | The studio | One change, as JSON: `channel_add`, `channel_set`, `channel_order`, `channel_remove`, `logo_remove`, `source_add`, `source_remove`, `source_order`, `pack_choose` and the rest; a refusal is a 400 with the words |
| `POST /t/<token>/studio/api/upload/<kind>` | The studio | A file streamed to its folder: `logo` (a PNG up to 2 MB), `packzip` (a pack zip up to 60 MB, checked, and a failed one changes nothing), `media`, `music`, `style` |
| `POST /jobs/refresh` | Starboard | The nightly line-up refresh, at 04:40 |
| `POST /jobs/promos` | Starboard | Promos, each hour of Starboard's quiet hours |
| `POST /update/before`, `/update/after` | Starboard | Stops every stream before an update |
| `GET /` | People | A small page; opening it tells Create your own TV channel its own address |
| `GET /t/<token>/channels.m3u` | Jellyfin | The channel list |
| `GET /t/<token>/guide.xml` | Jellyfin | The guide, 7 days |
| `GET /t/<token>/stream/<channel>.ts` | Jellyfin | A channel's stream, MPEG-TS |
| `GET /t/<token>/logo/<channel>.png`, `/art/<item>.jpg` | Jellyfin | Channel logos, and programme pictures from Jellyfin |
| `GET /t/<token>/preview/<channel>.png` | People | A frame with the on-screen logo, or `?kind=card`, `ident`, `sting` or `promo` |
| `GET /t/<token>/download/<file>` | People | `template.zip`, `placement-coming-next.png`, `placement-promo.png`, `placement-logo.png` and `example-pack.zip`, as downloads |

`<token>` is a random word kept in its folder, given only to Jellyfin.

## Tests

`python3 -m unittest discover -s tests -p "test_tv_station*.py"`, and `tools/tv_studio_build.sh test` for the studio's front end. `tools/tv_done_check.sh` runs both with the accessibility check and the memory measure.

The tests cover these parts.

- **The schedule:** the same answer for the same time, joining part way, boundaries, breaks filling the gap, and new episodes joining at the next boundary.
- **Other checks:** the guide and channel list, the on-screen logo options and the pages.
- **A real FFmpeg run,** where FFmpeg is installed. It tunes in part way through a made-up clip and checks the logo is drawn. Then two viewers share one stream that stops after they leave.
- **Packs:** `pack.json` against its schema. The zip rules (paths outside the folder, links, unknown names, zip bombs, size limits). The example pack made small and checked, and broken copies of it refused.

  A card drawn from it, the random ident choice, and the logo with music. Both halves of a transition at each cut, and which promos are made and replaced. A real promo made by FFmpeg and stopped when someone watches. Promos on the other channels, the placement guides' marks and the template.
- **The music pool:** `pool.check` and each reason it refuses a track, and each installed track kept once. Removing a volume while a track is in use. The builder on made-up tracks: the loud one and the quiet one both land at -23 LUFS. A licence that is not allowed is left out.

  **The part of a track:** every message, the limits at 2 seconds, the clip's length and the track's end. The FFmpeg command (one thread, fades, gain), a real cut, and the cached file.

  **Export with the music I use:** a round trip through the pack check, and the credits word for word. A track with no known licence is left out. **The page:** the answers, a track served in ranges, and an upload.
- **Managing channels:** add, rename, number, order, turn off and remove, the number rules, and what a channel shows (add, order, remove, put back). The library picker's page, a logo of its own, and a pack zip that fails or passes, with its limits.
- **The grid:** the store, every change and its alternative to dragging, copy a day, stripe, and where a series starts. Also the guide following the grid, the suggester with made-up history, and the page's answers.

## Find out more

- [Plug-in API](https://themightytrex.github.io/starboard-plugins/help/developers/plug-in-api.html)
- [App plug-ins](https://themightytrex.github.io/starboard-plugins/help/developers/app-plug-ins.html)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
