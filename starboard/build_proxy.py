"""The checked proxy for a plug-in build that asks for the internet (issue #559, plug-in API 1.30).

A zip's build runs with no network at all, unless its container says "build_network": "internet". Then the build
runs on a network of its own with no way out (a Docker internal network whose bridge has no address, so it cannot
reach this computer either) and with one neighbour: this proxy, in a container of Starboard's own image, which is
also on Docker's ordinary network. Docker hands the build HTTP_PROXY and HTTPS_PROXY, which package tools (apk,
apt, pip, npm, go) follow.

What the proxy allows: ports 80 and 443 only, to names that resolve to public addresses only. Every address of a
name is checked and the proxy connects to the checked address, so a name cannot be pointed somewhere else between
the check and the connection. Refused: this computer, the home network and every other private range, link-local
addresses (cloud metadata services), multicast, and Docker's own addresses. Each allowed or refused host is printed
as one line, which Starboard writes to its log after the build, so the person can read where the build went.

Run as: python -m starboard.build_proxy [port]"""
import ipaddress
import select
import socket
import sys
import threading
import urllib.parse

PORT = 3128
PORTS = (80, 443)
MAX_CONNECTIONS = 32
IDLE_SECONDS = 120
MAX_HEADER = 16 * 1024
_slots = threading.BoundedSemaphore(MAX_CONNECTIONS)


def public(ip):
    """True when an address is a public one: never this computer, the home network or a metadata service."""
    try:
        a = ipaddress.ip_address(ip.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        a = a.ipv4_mapped
    return a.is_global and not (a.is_multicast or a.is_link_local or a.is_private or a.is_loopback or a.is_reserved)


def resolve(host, port, lookup=socket.getaddrinfo):
    """The public addresses of host, or (None, why). Every address must be public: a name that also points inside is
    refused, so a build cannot reach the home network by a name with two answers."""
    if port not in PORTS:
        return None, f"port {port} is not 80 or 443"
    try:
        infos = lookup(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return None, "the name does not resolve"
    addrs = [i[4][0] for i in infos]
    if not addrs:
        return None, "the name does not resolve"
    if not all(public(a) for a in addrs):
        return None, "it is on this computer, the home network or another private address"
    return addrs, ""


def target(head):
    """(method, host, port, the request line to send on) from the first line of a request, or None."""
    try:
        method, url, version = head.split(" ", 2)
    except ValueError:
        return None
    if method == "CONNECT":
        host, _, port = url.rpartition(":")
        if not host or not port.isdigit():
            return None
        return method, host.strip("[]"), int(port), None
    if not url.startswith("http://"):
        return None
    try:
        u = urllib.parse.urlsplit(url)
        port = u.port or 80
    except ValueError:
        return None
    if not u.hostname or u.username or u.password:
        return None
    path = (u.path or "/") + (f"?{u.query}" if u.query else "")
    return method, u.hostname, port, f"{method} {path} {version}"


def _pipe(a, b):
    socks = [a, b]
    while True:
        ready, _, _ = select.select(socks, [], [], IDLE_SECONDS)
        if not ready:
            return
        for s in ready:
            data = s.recv(65536)
            if not data:
                return
            (b if s is a else a).sendall(data)


def handle(client, say=print, connect=socket.create_connection, lookup=socket.getaddrinfo):
    try:
        client.settimeout(IDLE_SECONDS)
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = client.recv(4096)
            if not chunk or len(buf) > MAX_HEADER:
                return
            buf += chunk
        head, _, body = buf.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        t = target(lines[0])
        if not t:
            client.sendall(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n")
            return
        method, host, port, first = t
        addrs, why = resolve(host, port, lookup)
        if not addrs:
            say(f"refused {host[:200]}:{port}: {why}")
            client.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
            return
        upstream = None
        for addr in addrs:
            try:
                upstream = connect((addr, port), timeout=15)
                break
            except OSError:
                continue
        if upstream is None:
            client.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
            return
        say(f"allowed {host[:200]}:{port}")
        with upstream:
            if method == "CONNECT":
                client.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
                if body:
                    upstream.sendall(body)
            else:
                kept = [ln for ln in lines[1:] if not ln.lower().startswith(("proxy-", "connection:"))]
                upstream.sendall(("\r\n".join([first, *kept, "Connection: close"]) + "\r\n\r\n").encode("latin-1") + body)
            _pipe(client, upstream)
    except OSError:
        pass
    finally:
        client.close()


def _one(client):
    try:
        handle(client, lambda m: print(m, flush=True))
    finally:
        _slots.release()


def own_address(subnet, probe=None):
    """This container's address on the sealed build network (the subnet Docker gave it), or None. The proxy also
    sits on Docker's default network to reach the internet, so it listens only here, never on every network (CodeQL
    #93): other containers on the default network cannot use it."""
    try:
        net = ipaddress.ip_network(str(subnet), strict=False)
    except ValueError:
        return None
    if net.version != 4 or net.num_addresses < 4 or not net.is_private or net.is_loopback or net.is_link_local:
        return None
    if probe is None:
        def probe(dest):
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
                u.connect((dest, 9))  # sends nothing: asks the kernel which address it would use to reach the network
                return u.getsockname()[0]
    try:
        mine = probe(str(net.network_address + 1))
    except OSError:
        return None
    try:
        inside = ipaddress.ip_address(mine) in net
    except ValueError:
        return None
    return mine if inside and mine != str(net.network_address) else None


def serve(port=PORT, subnet=""):
    where = own_address(subnet)
    if not where:
        print(f"not started: no address on the build network {str(subnet)[:40]}", flush=True)
        raise SystemExit(2)
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((where, port))
    s.listen(64)
    print(f"ready on {where}:{port}", flush=True)
    while True:
        client, _ = s.accept()
        if not _slots.acquire(blocking=False):
            client.close()
            continue
        threading.Thread(target=_one, args=(client,), daemon=True).start()


if __name__ == "__main__":
    serve(int(sys.argv[1]) if len(sys.argv) > 1 else PORT, sys.argv[2] if len(sys.argv) > 2 else "")
