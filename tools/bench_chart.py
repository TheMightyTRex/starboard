#!/usr/bin/env python3
"""Draws the idle memory chart (DASH-791) as plain SVG: docs/help/images/idle-memory.svg, from the idle readings in
tools/bench/2026-12-15/results-items.csv. Every bar is written as words and numbers, and Starboard's parts are told apart
by an outline and the words "Starboard part", never by colour alone. Plex is left out because its reading was not steady
(see tools/bench/2026-12-15/README.md). Run: python3 tools/bench_chart.py"""
import csv
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tools/bench/2026-12-15/results-items.csv"
OUT = ROOT / "docs/help/images/idle-memory.svg"
INK, MUTED, BAR, OURS, BG = "#1d2238", "#4a5068", "#c3c9dc", "#f3c37a", "#ffffff"
FONT = 'font-family="Atkinson Hyperlegible Next, Atkinson Hyperlegible, Verdana, sans-serif"'
NAMES = {"starboard": "Starboard", "reelix-lite": "Reelix Lite", "reelix-full": "Reelix (full)", "qbittorrent": "qBittorrent",
         "nzbget": "NZBGet", "audiobookshelf": "Audiobookshelf", "flaresolverr": "FlareSolverr", "sonarr": "Sonarr",
         "prowlarr": "Prowlarr", "radarr": "Radarr", "lidarr": "Lidarr", "emby": "Emby", "jellyfin": "Jellyfin",
         "bazarr": "Bazarr", "overseerr": "Overseerr", "seerr": "Seerr"}
OURS_KEYS = {"starboard", "reelix-lite", "reelix-full"}


def main():
    rows = [(r["name"], float(r["mem_median_mib"])) for r in csv.DictReader(SRC.open()) if r["name"] in NAMES]
    # The three readings of 16 December 2026 (design/GATE-FIGURES-2026-12-16.md): Reelix Lite read 15.0 to 15.4.
    latest = {"starboard": 14.6, "reelix-lite": 15.2, "reelix-full": 26.6}
    rows = [(n, latest.get(n, m)) for n, m in rows]
    rows.sort(key=lambda r: r[1])
    w, left, top, rh = 760, 150, 60, 28
    scale = (w - left - 130) / 260
    h = top + rh * len(rows) + 50
    out = ['<text x="20" y="28" font-size="18" font-weight="700">Memory when idle, empty library (MiB)</text>',
           f'<text x="20" y="48" font-size="13" fill="{MUTED}">Each app alone in Docker, measured on one server on 15 December 2026 (Reelix Lite and Reelix on 16 December, Starboard 1.0.0 on 26 December)</text>']
    for i, (name, mib) in enumerate(rows):
        y = top + i * rh
        ours = name in OURS_KEYS
        out.append(f'<text x="{left - 10}" y="{y + 18}" font-size="14" text-anchor="end" font-weight="{700 if ours else 400}">{NAMES[name]}</text>')
        out.append(f'<rect x="{left}" y="{y + 4}" width="{mib * scale:.1f}" height="20" fill="{OURS if ours else BAR}" '
                   f'stroke="{INK if ours else "none"}" stroke-width="2"/>')
        label = f"{mib:.1f}" + ("  (Starboard part)" if ours else "")
        out.append(f'<text x="{left + mib * scale + 8:.1f}" y="{y + 19}" font-size="14" font-weight="{700 if ours else 400}">{label}</text>')
    out.append(f'<text x="20" y="{h - 14}" font-size="12" fill="{MUTED}">Plex is not shown: its reading was not steady. The apps differ in what they do; see the table beside this chart.</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">'
           f'<title id="t">Memory when idle, in MiB</title><desc id="d">Bars from the smallest to the largest: '
           + ", ".join(f"{NAMES[n]} {m:.1f}" for n, m in rows)
           + f'.</desc><rect width="{w}" height="{h}" fill="{BG}"/><g {FONT} fill="{INK}">' + "".join(out) + "</g></svg>\n")
    OUT.write_text(svg)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
