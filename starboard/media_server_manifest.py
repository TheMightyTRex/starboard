"""The manifest side of a media server plug-in that has its own container (plug-in API 1.27, #296): the field `provides`
and the block `media_server`. Jellyfin, Emby and Plex come with Starboard and need neither. Kept apart from plugins.py so
the checks and the adapter (starboard/mediaservers/container.py) read the same limits."""

PROVIDES = ("media-server",)
# What a media server in its own container may offer beyond the nine calls every one answers. A page draws a part only when it
# is listed; the others are said as "No" with the reason (never hidden).
CAPABILITIES = ("admin_libraries",)
BLOCK = {"capabilities", "limits", "keys", "name"}
KEY_FIELDS = ("what", "where", "kept")


def _text(v, limit):
    return isinstance(v, str) and 0 < len(v.strip()) <= limit


def problems(m, perms, builtin):
    """What is wrong with the media server parts of a manifest, in words. `perms` is its permission list."""
    out = []
    slot = "slot:media-server" in perms
    if builtin:  # the ones inside Starboard answer in its own process and say nothing of this
        return [f"{k} is for a media server with its own container (API 1.27); the built-in ones do not use it" for k in ("provides", "media_server") if k in m]
    if "provides" in m and m["provides"] not in PROVIDES:
        out.append("provides must be \"media-server\" (API 1.27)")
    elif "provides" not in m or not slot:
        out.append("A media server with its own container needs provides: \"media-server\" and the permission slot:media-server together (API 1.27)")
    block = m.get("media_server")
    if block is None:
        if "provides" in m:
            out.append("provides: \"media-server\" needs a media_server block with what it offers (API 1.27)")
        return out
    if "provides" not in m:
        out.append("media_server is for a plug-in that provides \"media-server\" (API 1.27)")
    if not isinstance(block, dict):
        return out + ["media_server must be an object"]
    for k in sorted(set(block) - BLOCK):
        out.append(f"media_server: unknown field {k}")
    caps = block.get("capabilities", [])
    if not (isinstance(caps, list) and len(set(caps)) == len(caps) and all(c in CAPABILITIES for c in caps)):
        out.append("media_server.capabilities must list only: " + ", ".join(CAPABILITIES))
        caps = []
    limits = block.get("limits", {})
    if not (isinstance(limits, dict) and all(k in CAPABILITIES and _text(v, 200) for k, v in limits.items())):
        out.append("media_server.limits must say, in up to 200 characters each, why a part is not offered, for: " + ", ".join(CAPABILITIES))
    elif any(k in caps for k in limits):
        out.append("media_server.limits names a part that capabilities offers")
    keys = block.get("keys", [])
    if not (isinstance(keys, list) and len(keys) <= 4 and all(isinstance(k, dict) and set(k) == set(KEY_FIELDS) and all(_text(k[f], 80) for f in KEY_FIELDS) for k in keys)):
        out.append("media_server.keys must list up to 4 items, each with what, where and kept in up to 80 characters")
    if "name" in block and not _text(block["name"], 40):
        out.append("media_server.name must be text of up to 40 characters")
    containers = m.get("containers")
    if not (isinstance(containers, list) and containers and isinstance(containers[0], dict) and containers[0].get("port")):
        out.append("A media server plug-in's first container must give the port it answers on, at /media-server/")
    return out
