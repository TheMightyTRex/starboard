"""Where the VPN connects to (DASH-678): the locations Gluetun can use for the provider the install has, and the one
that answers quickest.

What Gluetun really offers (version 3.41, read from its own image on 29 November 2026):
- It chooses a server from SERVER_COUNTRIES, SERVER_REGIONS and SERVER_CITIES (comma separated, not case
  sensitive) and from a list of servers that is built into it. A value that is not in that list stops Gluetun
  starting, so Starboard offers only values from the list, never typed ones.
- The list is printed by its own command, `gluetun-entrypoint format-servers -<provider> -format json`, run here
  inside the running container. It gives the country, region and city of each server, its addresses and whether it
  is WireGuard or OpenVPN. It has no speed, no load and no distance.
- The control server has no route to change the location. A change means new environment values and a new
  container, which is what Settings, Downloads, VPN does for the other details.
- Gluetun does not choose the quickest server itself. Starboard's "best" is the server that answers a ping soonest
  from this server (not how fast downloads are), and some providers' servers do not answer pings.
"""
import ipaddress
import json
import select
import socket
import struct
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from . import containers

CONTAINER = "gluetun"
MAX_TARGETS = 160  # addresses asked in each step of a search
TIMEOUT = 1.0
BUDGET = 20.0  # seconds for the whole search

_lock = threading.Lock()
_cache = {"key": None, "at": 0.0, "value": None}
CACHE_SECONDS = 3600  # the list is built into Gluetun, so it changes only when Gluetun is updated


class LocationError(ValueError):
    pass


def flag(provider):
    """The format-servers option for a provider ("private internet access" is -private-internet-access)."""
    name = "-".join(str(provider or "").strip().lower().split())
    return name if name and name.replace("-", "").isalnum() else ""


def possible(provider, container=CONTAINER):
    """Whether the Location block is worth drawing: a provider with a list, Docker reachable and Gluetun running.
    Cheap (one small Docker answer), so Settings can ask when it opens. The list itself is asked for later."""
    option = flag(provider)
    if not option or option == "custom" or not containers.available():
        return False
    try:
        return bool(((containers.docker("GET", f"/containers/{container}/json", timeout=5) or {}).get("State") or {}).get("Running"))
    except containers.DockerError:
        return False


def _records(text):
    """The server records one at a time, so a long list (NordVPN's is 3.6 MB) is never all in memory as objects."""
    decoder, i, n = json.JSONDecoder(), text.index("[") + 1, len(text)
    while True:
        while i < n and text[i] in " \t\r\n,":
            i += 1
        if i >= n or text[i] == "]":
            return
        record, i = decoder.raw_decode(text, i)
        yield record


def _distil(records, kind):
    """The places in a server list for one connection type: {"groups": "country" or "region" or "", "options", "ips"}.
    An option is {"group", "city"}; "ips" has one address for each place, for the search."""
    seen, ips, countries, regions = {}, {}, 0, 0
    use = []
    for r in records:  # kept small: only the four things the list needs
        if isinstance(r, dict) and r.get("vpn") in (kind, None, ""):
            countries += bool(r.get("country"))
            regions += bool(r.get("region"))
            use.append((str(r.get("country") or "").strip(), str(r.get("region") or "").strip(), str(r.get("city") or "").strip(),
                        next((a for a in r.get("ips") or [] if _public_v4(a)), "")))
    group_field = "country" if countries else "region" if regions else ""
    for country, region, city, v4 in use:
        group = (country if group_field == "country" else region) if group_field else ""
        if (group_field and not group) or any(c in x for x in (group, city) for c in ",'\"\n\r"):
            continue
        for key in {(group, ""), (group, city)}:
            if key == ("", "") or (key[1] == "" and not group_field):
                continue
            seen.setdefault(key, None)
            if v4 and not ips.get(key):
                ips[key] = v4
    options = [{"group": g, "city": c} for g, c in sorted(seen, key=lambda k: (k[0].lower(), k[1].lower()))]
    return {"groups": group_field, "options": options, "ips": ips}


def _public_v4(text):
    try:
        a = ipaddress.ip_address(text)
    except ValueError:
        return ""
    return str(a) if a.version == 4 and a.is_global else ""


def load(provider, kind, now=None, container=CONTAINER, run=None):
    """The places for this provider and connection type, from Gluetun's own list (cached for an hour, small:
    the list itself is read, used and dropped). Raises LocationError with a plain reason when it cannot."""
    now = time.time() if now is None else now
    key = (provider, kind)
    with _lock:
        if _cache["key"] == key and now - _cache["at"] < CACHE_SECONDS:
            return _cache["value"]
    option = flag(provider)
    if not option or option == "custom":
        raise LocationError("Starboard has no list of servers for this VPN provider")
    run = run or containers.exec_output
    try:
        text = run(container, ["/gluetun-entrypoint", "format-servers", f"-{option}", "-format", "json"])
        records = _records(text)
        value = _distil(records, kind)
    except containers.DockerError:
        raise LocationError("Starboard could not ask Gluetun for its list of servers. It must be running") from None
    except (ValueError, IndexError, TypeError):
        raise LocationError("Gluetun has no list of servers for this VPN provider") from None
    del text
    if not value["options"]:
        raise LocationError("Gluetun's list has no places to choose for this provider and connection")
    with _lock:
        _cache.update(key=key, at=now, value=value)
    return value


def env_for(value, group, city):
    """The vpn choice fields for one place: only the one kind is set, so no old value stays behind and clashes."""
    out = {"countries": "", "regions": "", "cities": city or ""}
    if group:
        out["countries" if value["groups"] == "country" else "regions"] = group
    return out


def find(value, group, city):
    if not group and not city:
        return {"group": "", "city": ""}  # no place: the provider picks
    for o in value["options"]:
        if o["group"].lower() == str(group or "").lower() and o["city"].lower() == str(city or "").lower():
            return o
    return None


def match(value, here):
    """The list's place for the saved one. A saved city with no country (as older set-ups wrote) matches when only
    one place in the list has that city."""
    if not here:
        return None
    found = find(value, here["group"], here["city"])
    if found or here["group"] or not here["city"]:
        return found
    same = [o for o in value["options"] if o["city"].lower() == here["city"].lower()]
    return same[0] if len(same) == 1 else None


def current(choice_vpn):
    """The place the install is set to now, from its saved values: {"group", "city"} when it is one place that
    Starboard's list can name, else None (set by hand, several countries or an empty value)."""
    v = choice_vpn or {}
    groups = [x.strip() for x in (v.get("countries") or v.get("regions") or "").split(",") if x.strip()]
    cities = [x.strip() for x in (v.get("cities") or "").split(",") if x.strip()]
    if len(groups) > 1 or len(cities) > 1:
        return None
    if not groups and not cities:
        return {"group": "", "city": ""}
    return {"group": groups[0] if groups else "", "city": cities[0] if cities else ""}


def describe(choice_vpn):
    """The saved place in words, whatever it is, for the settings page."""
    v = choice_vpn or {}
    parts = [x.strip() for x in ((v.get("cities") or "").split(",") + (v.get("countries") or v.get("regions") or "").split(",")) if x.strip()]
    return ", ".join(parts)


# The quickest to answer ------------------------------------------------------------------------------------


def rtt(ip, timeout=TIMEOUT):
    """Milliseconds for one ICMP echo to answer, or None. Uses the kernel's unprivileged ping socket (no extra
    rights; it fills in the checksum and the number). Raises PermissionError or OSError when this computer does
    not allow it."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_ICMP)
    try:
        s.setblocking(False)
        packet = struct.pack("!BBHHH", 8, 0, 0, 0, 1) + b"starboard-vpn-location-0123456789ab"
        sent = time.monotonic()
        s.sendto(packet, (ip, 0))
        end = sent + timeout
        while True:
            left = end - time.monotonic()
            if left <= 0 or not select.select([s], [], [], left)[0]:
                return None
            data, addr = s.recvfrom(1024)
            if addr[0] == ip and len(data) >= 8 and data[0] == 0:
                return round((time.monotonic() - sent) * 1000, 1)
    finally:
        s.close()


def best(value, ping=None, limit=5, now=time.monotonic):
    """The places that answer soonest: {"asked", "answered", "best": [{"group", "city", "ms"}]}, quickest first.
    Two steps so the search stays small: one address for each country (or region), then the cities of the three
    quickest. One try each, two when the first does not answer, and no more than BUDGET seconds in all. Raises
    PermissionError when this computer does not let Starboard ping."""
    ping = ping or rtt
    started = now()
    ips = value["ips"]

    def run(keys):
        def one(key):
            for _ in range(2):
                if now() - started > BUDGET:
                    return key, None
                ms = ping(ips[key])
                if ms is not None:
                    return key, ms
            return key, None
        with ThreadPoolExecutor(max_workers=12) as pool:
            return [(k, ms) for k, ms in pool.map(one, keys) if ms is not None]
    first = [k for k in ips if (k[1] == "" if value["groups"] else True)][:MAX_TARGETS]
    asked = len(first)
    got = run(first)
    ranked = sorted(got, key=lambda x: x[1])
    if value["groups"]:
        top = {k[0] for k, _ in ranked[:3]}
        more = [k for k in ips if k[1] and k[0] in top][:MAX_TARGETS]
        asked += len(more)
        ranked = ranked + run(more)
        refined = {k[0] for k, _ in ranked if k[1]}
        ranked = sorted((r for r in ranked if r[0][1] or r[0][0] not in refined), key=lambda x: (x[1], 0 if x[0][1] else 1))  # a country shows only when none of its cities answered
    return {"asked": asked, "answered": len(ranked),
            "best": [{"group": k[0], "city": k[1], "ms": ms} for k, ms in ranked[:limit]]}
