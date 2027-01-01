[Help centre](../README.md) · Your server · reference
<!-- help: use / server -->

# How lean Starboard is

Starboard aims to leave your server's power for your apps. This topic gives the memory and processor each app used while
idle on 15 December 2026, and what that means for a small server. It also gives the figures on **Settings**,
**Updates**, **About**, and says how to measure your own server and what the figures leave out.

## When would you use it

- You want to know what Starboard costs your server, in memory, processor, disk space and page size.
- You run a small server and want to know whether Starboard fits.
- You want to compare Starboard and Reelix with the apps they replace.
- You want to repeat the measurement on your own server.

## What was measured

![Settings, More settings and about, About, with How lean Starboard is outlined, with example data](../images/how-lean-starboard-is-1-about.png)

On 15 December 2026, each app ran alone in Docker on the home server that runs Starboard. Each had a new, empty
volume and no way out to the internet. The server was busy with its normal work.
Every figure is **idle**, with **an empty library**, so a real library, a scan or a download uses more.

Starboard 1.1.0 was read on 1 January 2027: 14.61 MiB when idle. Version 1.0.0 read 14.59 MiB on 26 December 2026, and it started in 0.431 seconds.

These are readings of one server, so yours will differ.

| App | Version | Memory when idle (MiB) | Processor, mean (% of one core) | Image on disk |
|---|---|---|---|---|
| Starboard | 1.0.0 | 14.6 | 0.05 | 110 MB |
| Reelix Lite | 0.8.7 | 15.2 (15.0 to 15.4) | 0.08 | 426 MB |
| Reelix, full | 0.8.7 | 26.6 | 0.09 | 1.11 GB |

Starboard and the two Reelix apps were read again on 16 December 2026, so the first three rows are those readings. On 15 December they were 15.0 MiB, 16.3 and 26.5.
Reelix Lite read between 15.0 and 15.4 in three stacks. Together, Starboard and Reelix Lite took about 30 MiB (29.5 by Docker, 27.6 anon).

The chart has the same three readings and the other apps' readings of 15 December.

![Memory when idle for each app, from the smallest to the largest: Starboard 14.6 MiB, Reelix Lite 15.2, Reelix full 26.6, Jellyfin 149.8, Seerr 259.0](../images/idle-memory.svg)

The chart shows each app measured that day, from the smallest to the largest. It leaves out Plex, because its reading
was not steady. The apps do different work, so a small figure does not make a better app. The next sections say what
each one does.

## The apps Starboard and Reelix Lite replace

Starboard shows your server and runs its set-up. Reelix Lite finds, downloads and sorts films, series, music and books,
and takes requests. Together they do the work of the five apps in this table:

| App | What it does | Memory when idle (MiB) | Processor, mean (% of one core) |
|---|---|---|---|
| Sonarr 4.0.20 | Series | 73.1 | 0.23 |
| Radarr 7.0.3 | Films | 89.0 | 0.49 |
| Lidarr 3.1.6 | Music | 103.2 | 0.30 |
| Prowlarr 3.1.0 | The list of sites to search | 80.7 | 0.40 |
| Seerr 3.5.2 | Requests from other people | 259.0 | 0.00 |
| **The five together** | 5 containers | **605.0** | **1.42** |
| **Starboard and Reelix Lite together** | 2 containers | **31.3** | **0.13** |

On 15 December the five used about 19 times the memory of Starboard and Reelix Lite together, in 5 containers instead of 2.
On 16 December the memory the programs hold themselves (anon) was 342 MiB for the five, about 12 times the 27.6 MiB of the two. Overseerr
1.35.0, which Seerr follows, idled in 241.2 MiB. Readarr has no image to pull, so it is not in the sum.

Be fair to the five. They are separate apps, each with its own settings and its own page, and some people prefer that.
This table shows what they cost while idle, not which is better.

Starboard and Reelix Lite cover the same jobs: finding,
downloading and sorting films, series, music and books, searching your sites, and taking requests. Starboard also
sets up and watches every app, and holds the dashboard, alerts and backups.

## The apps that stay

Starboard does not replace these. Every install keeps the ones it needs. Starboard sets them up and shows them. Their
figures show where the memory goes.

| App | What it does | Memory when idle (MiB) | Processor, mean (% of one core) |
|---|---|---|---|
| NZBGet 26.3 | Usenet downloads | 7.0 | 0.01 |
| qBittorrent 5.3.0 | Torrent downloads | 7.8 | 0.03 |
| Audiobookshelf 2.39.0 | Audiobooks and podcasts | 48.1 | 0.03 |
| FlareSolverr | Gets past a site's check when a search needs it | 72.3 | 0.01 |
| Emby 4.10.3 | Plays your library, an alternative to Jellyfin | 106.2 | 0.04 |
| Jellyfin 12.4 | Plays your library | 149.8 | 0.05 |
| Bazarr 1.6.3 | Subtitles, which Reelix does not get itself | 216.3 | 0.10 |

The media server is the largest part of most servers. Starboard does not play films or music. It sets up your media
server and shows its status, and Jellyfin, Emby or Plex plays the files.

## Plug-ins

On 15 December 2026, we also measured the 36 plug-ins from the **Stallboard** store that run a container. They were idle,
with empty data, and ran as Starboard runs them, with their own memory limits.

- **24 of the 36 used 12.0 to 19.9 MiB.** Most are Starboard's own small plug-ins, such as Notifications (12.3), Library
  health (12.1), Disk forecast (13.2) and VPN check (13.2).
- **The other 12 used 25.8 to 341.2 MiB.** Most of these wrap a whole app, so the figure is that app's own. The largest were Kavita (341.2), Tdarr (320.6), Jellystat with its database (218.0), Seerr (211.0) and
  Calibre-Web (207.9).
- Two plug-ins, Styles and Style eras, run no container.

The larger figures vary more from run to run, because Docker counts some file cache in them.

## What does this mean for a small server

- **On a Raspberry Pi or an old laptop, the dashboard and the apps that find your files cost little.** Starboard and
  Reelix Lite together idled in about 30 MiB, which leaves the memory for your media server, downloads and plug-ins.
- **Your media server and your downloads are the big spend, not Starboard.** On this server, Jellyfin idled in about 150
  MiB with an empty library. That is about five times Starboard and Reelix Lite together, and it grows with a library.
- **Choose plug-ins as you would choose apps.** A small helper adds about 12 to 20 MiB. A whole app such as Kavita adds
  hundreds. You can switch a plug-in off when you do not need it.
- **Idle is not busy.** Scanning a library, converting video or a download uses more memory and processor, in every app.
  These figures say what an app costs while it waits, which is most of the time on a home server.
- **The total depends on what you add.** This topic gives no total for a whole stack, because those readings moved too
  much to publish. We will measure them again after the next release, on a quiet server.

To be sure for your server, [measure it yourself](#how-to-measure-your-own-server).

## What About shows

![The table of measured figures on About, outlined, with example data](../images/how-lean-starboard-is-2-table.png)

The table on **About** has readings from 15:48 UTC on 16 December 2026, on Starboard 0.45.0, taken on the live server.
The page size is the one from 22 November 2026.

| What | Measured | How |
|---|---|---|
| Memory of Starboard's container | 21.3 MiB | The memory column of `docker stats`, six readings 5 seconds apart, all the same |
| Memory of Starboard's process | 19.1 MiB | The resident size (RSS) of its one Python process, from `docker top` |
| Processor, six readings | 0.00% five times, 0.01% once | The processor column of `docker stats`, as a percentage of one processor |
| Processor over 34 hours 18 minutes | 252.8 seconds, 0.20% of one processor | The container's total processor time (`usage_usec` in its control group's `cpu.stat`) divided by the time since it started |
| Starboard's image | 110 MB | `docker images`, which shows the size on disk, uncompressed |
| Median page, compressed (22 November 2026) | 132,649 bytes | Read [Page size](#page-size) |

These readings are of the live server with its real data, so they are not a like-for-like comparison with the empty
readings of 15 December.

## Page size

Page size is the number of bytes a browser downloads for a page. That is its HTML, its styles and its scripts, as
Starboard sends them, compressed with gzip at its highest level.

The change that loads the design system's new parts
only on the pages that use them (DASH-507, 20 November 2026) came with a measurement. The median across Starboard's
pages fell from 148,865 to 132,649 bytes, which is 10.9% less. The Dashboard fell from 145,349 to 128,364 bytes.

The same figure, checked again from the files on 22 November 2026, gave a median of 132,627 bytes. That check applied
gzip level 9 to each of the 99 pages with the styles and scripts it names. The smallest page is 114,497 bytes and the
largest 219,800 bytes.

The 22 bytes between the two figures are 0.02% of the page. The figures leave out fonts and pictures.

## How to measure your own server

1. Memory and processor, as Docker counts them. On the server, run this and read the line for `starboard`:

   ```bash
   docker stats --no-stream
   ```

2. Run it a few times, a few seconds apart. A single reading of the processor is a snapshot of the moment.
3. The processor over a longer time. The first number is the container's processor time in microseconds, and the
   second is how long it has run, in seconds:

   ```bash
   docker inspect starboard --format '{{.State.StartedAt}}'
   cat /sys/fs/cgroup/system.slice/docker-$(docker inspect starboard --format '{{.Id}}').scope/cpu.stat | head -1
   ```

   Divide the processor time by the seconds, and by 1,000,000. On a server that does not use that folder for its
   control groups, the second command shows nothing.

4. The size of the image:

   ```bash
   docker images starboard
   ```

To repeat the whole comparison, with each app alone on a new, empty volume, use the scripts and readings in
[`tools/bench/2026-12-15`](https://github.com/TheMightyTRex/starboard/tree/main/tools/bench/2026-12-15).

## What these figures do not show

- **A different day gives different figures.** Memory depends on what else the server is doing. Linux takes back its
  file cache when memory is short, and Docker counts part of that cache in a container's memory. The same app read
  differently between runs: Sonarr read 73 MiB alone and 169 MiB in one whole stack.
- **Only idle, only empty.** Every app had an empty library and nothing to do. A real library, a scan, a download or a
  person watching uses more.
- **Other apps' figures change with their versions.** These are the versions of 15 December 2026, listed in the table.
- **Whole stacks are not shown.** Whole-stack totals were too unsteady to publish, and so was Plex's reading. Only
  Jellyfin and Emby are compared, each alone.
- **The page size leaves out pictures and fonts.** It is the code a page needs, not the posters it shows.
- **The earlier comparison tests are separate.** [Memory and processor](../comparisons/memory-and-processor.md) has the
  readings of 13 November 2026, with its own method.

## How Starboard stays light

![Settings, More settings and about, About, with the Accessibility section outlined, with example data](../images/how-lean-starboard-is-3-access.png)

- It uses Python's standard library and plain HTML, CSS and JavaScript. The only package it needs, Pillow, turns Live
  TV logos white, and only while that is active.
- It does no work unless a page you have open, or a schedule you turned on, needs it. Read
  [Make Starboard use less of your server](make-starboard-lighter.md) for what each background job costs, and how to
  turn it off.
- It asks your apps only for what a page shows, and only reaches what you allow.
- A page loads a part of the design system only when it uses it.

## Find out more

- [Make Starboard use less of your server](make-starboard-lighter.md)
- [Memory and processor: Starboard against other stacks](../comparisons/memory-and-processor.md)
- [How the tests were run, and how to repeat them](../comparisons/how-the-tests-were-run.md)
- [What Starboard does not do](../comparisons/what-starboard-does-not-do-yet.md)
- [What Starboard is](../basics/what-is-starboard.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
