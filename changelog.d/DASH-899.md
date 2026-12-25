### Changed
- **A faster done-check (DASH-899):** a pull request runs the slow browser steps only when its files need them. They run side by side in the three heavy-job slots, and the summary names each step left out. Every step still runs before a release, with `FULL=1`.
