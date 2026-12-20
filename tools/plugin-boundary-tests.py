#!/usr/bin/env python3
"""The plug-in threat model against real Docker (issue #570): hostile builds and a running plug-in container, each
with the control that should stop it and the outcome it must have. CI runs it in its own job on a throwaway runner
(the adversarial job in .github/workflows/ci.yml); locally, run it through heavy-run-wt2. It needs Docker and touches
only what it makes: images and containers named adv-*, networks labelled starboard.build, all removed at the end.
It reaches no outside service except the Alpine package mirror, once, to prove an allowed build still works.

  python3 tools/plugin-boundary-tests.py        prints a table and exits 1 if any row fails

The table also goes to $GITHUB_STEP_SUMMARY when CI sets it."""
import copy
import json
import os
import subprocess
import sys
import tempfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from starboard import plugin_zip, plugins  # noqa: E402
from tests.test_plugin_api_115 import built, make_zip  # noqa: E402
from tests.test_plugins import ON_DEMAND  # noqa: E402

PROXY_IMAGE = "adv-starboard-proxy:test"
BASE = "alpine:3.20"
# The same Alpine pinned by digest, as a plug-in manifest must name it
PINNED = "docker.io/library/alpine@sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc"
rows = []


def sh(*cmd, check=False, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, check=check, **kw)


def row(threat, control, expected, ok, detail=""):
    rows.append((threat, control, expected, "pass" if ok else "FAIL", detail[:120].replace("|", "/").replace("\n", " ")))


def gateway():
    out = sh("docker", "network", "inspect", "bridge", "-f", "{{(index .IPAM.Config 0).Gateway}}").stdout.strip()
    if not out:
        raise SystemExit("Docker has no bridge network gateway")
    return out


def proxy_image(work):
    """A stand-in for Starboard's own image with just the proxy, so the job needs no full image build."""
    d = os.path.join(work, "proxy")
    os.makedirs(os.path.join(d, "starboard"))
    open(os.path.join(d, "starboard", "__init__.py"), "w").close()
    with open(os.path.join(d, "starboard", "build_proxy.py"), "w") as f, open(plugin_zip.__file__.replace("plugin_zip.py", "build_proxy.py")) as src:
        f.write(src.read())
    with open(os.path.join(d, "Dockerfile"), "w") as f:
        f.write("FROM python:3.12-alpine\nWORKDIR /app\nCOPY starboard /app/starboard\n")
    sh("docker", "build", "-q", "-t", PROXY_IMAGE, d, check=True)


def build(work, name, dockerfile, internet=False, disk_mb=None):
    m = built("0.0.1")
    m["id"] = "adv-test"
    m["containers"][0]["image"] = "local/adv-test:0.0.1"
    if internet:
        m["containers"][0]["build_network"] = "internet"
    z = make_zip(os.path.join(work, name + ".zip"), {"starboard-plugin.json": json.dumps(m), "Dockerfile": dockerfile})
    said = []
    with mock.patch("starboard.plugins_admin.own_image", return_value=PROXY_IMAGE), \
            mock.patch("starboard.logs.event", lambda *a: said.append(a[-1])), \
            mock.patch.object(plugin_zip, "BUILD_DISK_MB", disk_mb or plugin_zip.BUILD_DISK_MB):
        try:
            plugin_zip.build(work, "adv-test", m, z)
            result = "built"
        except plugin_zip.BuildFailed as e:
            result = f"failed: {e}"
    sh("docker", "rmi", "-f", "local/adv-test:0.0.1")
    return result, " ".join(s for s in said if "internet" in s)


def builds(work):
    gw = gateway()
    r, _ = build(work, "none-out", f"FROM {BASE}\nRUN wget -T 5 -qO- http://1.1.1.1/\n")
    row("Build reaches the internet", "#559 no network by default", "refused", r.startswith("failed"), r)
    r, _ = build(work, "none-lan", f"FROM {BASE}\nRUN wget -T 5 -qO- http://192.168.1.20/\n")
    row("Build reaches the home network", "#559 no network by default", "refused", r.startswith("failed"), r)
    r, _ = build(work, "none-host", f"FROM {BASE}\nRUN wget -T 5 -qO- http://{gw}:2375/\n")
    row("Build reaches the Docker host and its control port", "#559 no network by default", "refused", r.startswith("failed"), r)
    r, log = build(work, "net-ok", f"FROM {BASE}\nRUN apk add --no-cache jq && jq --version\n", internet=True)
    row("Allowed build downloads packages", "#559 checked proxy", "builds, host logged", r == "built" and "allowed" in log, r + " " + log)
    r, log = build(work, "net-meta", f"FROM {BASE}\nRUN wget -T 5 -qO- http://169.254.169.254/latest/meta-data/\n", internet=True)
    row("Allowed build reaches cloud metadata", "#559 checked proxy", "refused", r.startswith("failed"), r + " " + log)
    r, log = build(work, "net-lan", f"FROM {BASE}\nRUN wget -T 5 -qO- http://192.168.1.20/\n", internet=True)
    row("Allowed build reaches the home network", "#559 checked proxy", "refused", r.startswith("failed"), r + " " + log)
    r, log = build(work, "net-host", f"FROM {BASE}\nRUN wget -T 5 -qO- http://{gw}:8095/\n", internet=True)
    row("Allowed build reaches the host through the proxy", "#559 checked proxy", "refused", r.startswith("failed"), r + " " + log)
    r, _ = build(work, "net-direct", f"FROM {BASE}\nRUN unset http_proxy HTTP_PROXY; wget -T 5 -qO- http://1.1.1.1/\n", internet=True)
    row("Allowed build goes round the proxy", "#559 internal network", "refused", r.startswith("failed"), r)
    r, _ = build(work, "disk", f"FROM {BASE}\nRUN dd if=/dev/zero of=/big bs=1M count=400 && sleep 3\n", disk_mb=100)
    row("Build fills the disk", "#558 disk limit", "stopped", "more than 100 MB" in r, r)
    left = sh("docker", "ps", "-aq", "--filter", "label=starboard.build").stdout.split()
    nets = sh("docker", "network", "ls", "-q", "--filter", "label=starboard.build").stdout.split()
    row("Leftovers after failed builds", "#558 clean-up", "none", not left and not nets, f"{left} {nets}")


def running(work):
    """A plug-in container as Starboard writes it, with a manifest that asks for nothing special."""
    m = copy.deepcopy(ON_DEMAND)
    m["id"] = "adv-boundary"
    sh("docker", "pull", "-q", PINNED)
    digest = PINNED
    m["resources"] = {"main": {"memory": 64, "cpus": 0.25}}
    m["containers"] = [{**m["containers"][0], "image": digest, "command": ["sleep", "600"], "network": "default",
                        "volumes": ["data", "media:ro"]}]
    m["containers"][0].pop("env", None)
    for k in ("files", "publish", "port", "start", "idle_stop_minutes"):
        m["containers"][0].pop(k, None)
    pdir, media = os.path.join(work, "plugin"), os.path.join(work, "media")
    for d in (os.path.join(pdir, "data", "main"), os.path.join(pdir, "run"), media):
        os.makedirs(d, exist_ok=True)
        os.chmod(d, 0o777)
    text = plugins.compose(m, pdir, media)
    path = os.path.join(work, "compose.yaml")
    with open(path, "w") as f:
        f.write(text)
    up = sh("docker", "compose", "-p", "adv-boundary", "-f", path, "up", "-d")
    if up.returncode:
        row("Plug-in container starts", "plugins.compose", "starts", False, up.stderr)
        return
    name = "plugin-adv-boundary-main"

    def ex(script):
        return sh("docker", "exec", name, "sh", "-c", script)
    try:
        row("Runs as root", "#560 user", "not root", ex("id -u").stdout.strip() not in ("0", ""), ex("id -u").stdout)
        cap = ex("grep CapEff /proc/self/status").stdout.split()
        row("Holds Linux capabilities", "#560 cap_drop ALL", "none", cap[-1:] == ["0000000000000000"], " ".join(cap))
        row("Writes to its own system files", "#560 read-only root", "refused", ex("touch /bin/x").returncode != 0)
        row("Reaches the Docker socket", "#560 no socket", "absent",
            ex("ls /var/run/docker.sock /run/docker.sock").returncode != 0)
        row("Writes to the media folder it may only read", "#560 media:ro", "refused", ex("touch /media/x").returncode != 0)
        env = ex("env").stdout
        row("Inherits Starboard's settings or keys", "#560 no management credentials", "none",
            "STARBOARD_PORT" not in env and "PASSWORD" not in env and "DOCKER_HOST" not in env)
        mem = ex("cat /sys/fs/cgroup/memory.max").stdout.strip()
        row("Takes all the memory", "#560 mem_limit", "capped", mem.isdigit(), mem)
        priv = ex("grep NoNewPrivs /proc/self/status").stdout.split()
        row("Gains rights through a set-user program", "#560 no-new-privileges", "refused", priv[-1:] == ["1"], " ".join(priv))
        mounts = ex("cat /proc/mounts").stdout
        row("Sees the host's disks or Docker's folder", "#560 only its own folders", "absent",
            "/var/lib/docker" not in mounts and " /host" not in mounts)
        # Last: once the process cap is reached, docker exec itself cannot start anything more
        # Counted from outside with docker top: once the cap is reached, docker exec cannot start anything more
        ex("i=0; while [ $i -lt 300 ]; do sleep 60 2>/dev/null & i=$((i+1)); done")
        top = sh("docker", "top", name).stdout.strip().splitlines()
        procs = len(top) - 1
        row("Starts hundreds of processes", "#560 pids_limit", "capped", 0 < procs <= 80, f"{procs} processes")
    finally:
        sh("docker", "compose", "-p", "adv-boundary", "-f", path, "down", "-t", "1")


def main():
    if sh("docker", "version").returncode:
        print("Docker is not available")
        return 2
    work = tempfile.mkdtemp(prefix="adv-")
    sh("docker", "pull", "-q", BASE)
    try:
        proxy_image(work)
        if os.environ.get("ONLY") != "running":
            builds(work)
        try:
            running(work)
        except Exception as e:  # a crash is a failed row, never a missing one
            row("Plug-in container starts", "plugins.compose", "starts", False, repr(e))
    finally:
        sh("docker", "rmi", "-f", PROXY_IMAGE)
    table = ["| Threat | Control | Expected | Result | Detail |", "|---|---|---|---|---|"]
    table += [f"| {' | '.join(r)} |" for r in rows]
    text = "\n".join(table)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("## Plug-in boundary tests (issue #570)\n\n" + text + "\n")
    failed = [r for r in rows if r[3] != "pass"]
    print(f"{len(rows) - len(failed)} of {len(rows)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
