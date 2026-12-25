### Changed
- **A faster done-check (DASH-899):** a pull request runs the slow browser steps only when its files need them, and they run side by side in the three heavy-job slots. The summary names each step left out and why. `FULL=1` runs every step, as before every release.
