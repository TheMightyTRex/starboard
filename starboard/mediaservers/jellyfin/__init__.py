"""Jellyfin's own parts (DASH-565, #296): the Jellyfin plug-in updater and restart, the metadata move, Play, Watched and the
transcoding check. They live here, in Starboard's image, and are imported only when something asks for them, so a
Starboard that does not use Jellyfin never loads them. Routes and saved settings did not change when they moved."""
