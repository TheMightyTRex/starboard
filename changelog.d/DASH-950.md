### Changed
- **Pages jump less while they load (DASH-950):** a block that is still loading keeps a minimum height. The footer waits until the page has loaded. Lists that a script fills keep room, and a hidden Select all keeps its place.
- Of the 110 example pages, 55 moved by more than 0.1 while loading at desktop width, and now 19 do. On a phone it fell from 80 to 39. `tools/layout-shift.sh` measures this.
