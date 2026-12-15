# Idle comparison, 15 December 2026

The figures behind [How lean Starboard is](../../../docs/help/topics/how-lean-starboard-is.md) and the "How light is it"
section of the main README. They are readings of one server on one day, kept so anyone can repeat them.

## What is here

- `results-items.csv`: each app alone, idle, with an empty library. It has memory in MiB, processor as a percentage of
  one core, processes and how long the app took to answer.
- `results-plugins.csv`: each Starboard plug-in from the store, run as Starboard runs it, idle.
- `images.csv` and `images-plugins.csv`: the exact image, digest, version and size of each.
- `bench.py` and `measure.py`: the scripts that took the readings.
- `tools/bench_chart.py` draws the help centre's chart from `results-items.csv`.

Not here: the readings of whole stacks (Starboard against an \*arr stack, with Jellyfin, Plex or Emby), and every single
reading.
 
Docker's memory figure counts file cache. Sonarr read from 73 to 169 MiB between runs and Jellyfin from 124 to 313. The stack totals mostly show cache,
not the programs. We will measure them again
after the next release, on a quiet server, with the programs' own memory.

## How the readings were taken

- Every container had a `bench-...` name, on an internal Docker network with no way out, with no published ports and a
  fresh, empty volume. Empty libraries, so real use is higher for every app.
- Eight apps at a time. 150 seconds to settle, then one `docker stats --no-stream` every 10 seconds for 3 minutes (18
  readings). Memory is Docker's figure (the control group's memory minus its inactive file cache). Processor is the
  median of Docker's percentage and the mean over the window, from the control group's `cpu.stat`.
- The server was doing its normal work (load average about 1), so it was not a quiet computer.
- The images are the latest of 15 December 2026, with versions in `images.csv`. qBittorrent uses the version the live
  server runs. Readarr has no image to pull, so it is left out.
- Plex idled at 22 MiB alone and 87 MiB in a stack. It was probably still starting inside the window, so its reading is
  not published.

## Repeat it

You need Linux, Docker and Python 3, and a clone of [starboard-plugins](https://github.com/TheMightyTRex/starboard-plugins)
for the plug-in readings.

```
cd tools/bench/2026-12-15
export BENCH_PLUGINS=~/starboard-plugins BENCH_OUT=~/bench-out
python3 bench.py items      # every app alone
python3 bench.py plugins    # the plug-ins
python3 bench.py clean      # remove every bench- container, volume and network
```

It takes about an hour for the apps and the plug-ins. It touches only containers, volumes and the network named
`bench-`. Do not run it on a server you need to stay quick.
