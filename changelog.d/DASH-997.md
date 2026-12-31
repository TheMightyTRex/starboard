### Added
- **A plug-in can need another plug-in (DASH-997, plug-in API 1.41):** a manifest may add a version range to a `needs_plugins` entry (`radio >=0.3.0`). Install shows "This plug-in needs Radio. It will be installed too, first." and installs Radio first from the catalogue.
- Starboard checks an update against every need, and will not remove a plug-in that another needs. It names the plug-in. It also says in plain words when a needed plug-in is missing, too old or in a circle.
