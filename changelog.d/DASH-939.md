### Added
- **Plug-in updates from GitHub (DASH-939):** a plug-in added from a zip file, such as On demand, now finds its updates by itself. Its manifest's homepage must be a public GitHub repository. Starboard then checks that repository's latest release, its zip file and its `.sha256`, every 6 hours at most. Check now looks again, never twice within 10 minutes.
- The new version shows in Updates, Plug-ins like any other, with its new permissions and big-change holds. It installs through the same zip build, with a copy first and a way back. It never installs by itself or in Install all updates.
- Nothing is sent but the repository's name, no token is stored, and a private repository is not checked. The setting Plug-ins: check their GitHub repositories turns it off.
