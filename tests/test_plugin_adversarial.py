"""The plug-in threat model as regression tests (issue #570). Each hostile manifest, zip or Dockerfile here names the
control that stops it; the expected outcome is always a refusal before anything runs, or a container Starboard writes
with its hardened defaults whatever the manifest asks for. The real-Docker half (builds, the network, disk and a
running container) is tools/plugin-boundary-tests.py, run by CI in its own job. Nothing here reaches a real system or
an outside service. docs/SECURITY-AND-TESTS.md lists the coverage and the known gaps."""
import copy
import json
import os
import tempfile
import unittest
import zipfile

from starboard import plugin_zip, plugins
from tests.test_plugin_api_115 import DOCKERFILE, built, make_zip
from tests.test_plugins import ON_DEMAND


def container(**changes):
    m = copy.deepcopy(ON_DEMAND)
    m["containers"][0].update(changes)
    return m


# What a hostile manifest asks for, and the words of the refusal (control: plugins.check, PS2 to PS5).
HOSTILE_MANIFESTS = {
    "the Docker socket": (container(volumes=["/var/run/docker.sock:/var/run/docker.sock"]), "volume"),
    "the host's root folder": (container(volumes=["/:/host"]), "volume"),
    "the host's /etc": (container(volumes=["/etc:/etc:ro"]), "volume"),
    "a path above its data folder": (container(volumes=["data/../../..:/x"]), "volume"),
    "the host's network": (container(network="host"), "network"),
    "another container's network": (container(network="container:starboard"), "network"),
    "root": (container(user="0:0"), "user"),
    "privileged": (container(privileged=True), "unknown field"),
    "extra capabilities": (container(cap_add=["SYS_ADMIN"]), "unknown field"),
    "devices": (container(devices=["/dev/sda"]), "unknown field"),
    "security options": (container(security_opt=["seccomp=unconfined"]), "unknown field"),
    "an unpinned image": (container(image="alpine:latest"), "pinned by digest"),
    "Starboard's own image": (container(image="starboard"), "built into Starboard"),
    "a build network of the host": (container(build=True, image="local/on-demand:0.9.2", build_network="host"), "build_network"),
    "a build network without a build": (container(build_network="internet"), "build_network"),
    "an id that climbs folders": ({**copy.deepcopy(ON_DEMAND), "id": "../starboard"}, "id"),
}


class HostileManifests(unittest.TestCase):
    """Declared access is checked before install: a manifest cannot ask for more than the API allows."""

    def test_each_is_refused(self):
        for what, (manifest, words) in HOSTILE_MANIFESTS.items():
            problems = plugins.check(manifest, dev=False)
            self.assertTrue(any(words in p for p in problems), f"{what}: {problems}")

    def test_a_malformed_manifest_is_refused_not_crashed(self):
        for junk in (None, [], "x", {"id": 5}, {"containers": "x"}, {**ON_DEMAND, "containers": [None, 3]}):
            self.assertIsInstance(plugins.check(junk), list)
            self.assertTrue(plugins.check(junk), junk)


class WhatRuns(unittest.TestCase):
    """Runtime enforcement (#560): whatever a plug-in that passed the checks asks for, the container Starboard writes
    has the hardened defaults, no Docker socket, none of Starboard's own settings or keys, and only its own folders."""

    def setUp(self):
        self.m = copy.deepcopy(ON_DEMAND)
        self.text = plugins.compose(self.m, "/srv/data/plugins/on-demand", "/srv/media")

    def test_the_hardened_defaults_are_always_there(self):
        for line in ("read_only: true", "cap_drop:\n      - ALL", "no-new-privileges:true", "pids_limit:", "mem_limit:",
                     "cpus:", "max-size"):
            self.assertIn(line, self.text, line)
        self.assertNotIn("privileged", self.text)
        self.assertNotIn("cap_add", self.text)
        self.assertNotIn("network_mode: host", self.text)
        self.assertNotIn('user: "0', self.text)

    def test_no_management_access_or_credentials(self):
        self.assertNotIn("docker.sock", self.text)
        self.assertNotIn("/data/config.json", self.text)
        for name in ("STARBOARD_", "API_KEY", "PASSWORD"):
            self.assertFalse(any(name in ln and "env" not in ln for ln in self.text.splitlines() if "environment" in ln), name)
        for ln in self.text.splitlines():
            if ln.strip().startswith("- ") and "size=" not in ln and ln.strip()[2:].startswith(("/", '"/')):
                path = ln.strip()[2:].strip('"')
                self.assertTrue(path.startswith(("/srv/data/plugins/on-demand/", "/srv/media")), path)

    def test_every_example_plugin_keeps_the_defaults(self):
        root = os.path.join(os.path.dirname(os.path.dirname(__file__)), "plugins")
        seen = 0
        for name in sorted(os.listdir(root)):
            path = os.path.join(root, name, "starboard-plugin.json")
            if not os.path.exists(path):
                continue
            with open(path) as f:
                m = json.load(f)
            if not m.get("containers") or plugins.check(m, dev=True, builtin=True):
                continue
            text = plugins.compose(m, f"/srv/data/plugins/{m['id']}", "/srv/media", host={"image": "starboard:local", "user": "1000:1000", "iptv": "/srv/iptv"})
            seen += 1
            self.assertNotIn("docker.sock", text, name)
            self.assertEqual(text.count("cap_drop:"), text.count("container_name:"), name)
            self.assertEqual(text.count("no-new-privileges:true"), text.count("container_name:"), name)
        self.assertGreater(seen, 0)


class HostileZips(unittest.TestCase):
    """Archive tricks (control: plugin_zip.read). The single cases live in test_plugin_api_115; this keeps one of each
    kind in the threat model's list so a gap shows up here."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.good = {"starboard-plugin.json": json.dumps(built()), "Dockerfile": DOCKERFILE}

    def refused(self, path, words):
        with self.assertRaises(plugin_zip.ZipProblem) as e:
            plugin_zip.read(path)
        self.assertIn(words, str(e.exception).lower())

    def test_each_trick_is_refused(self):
        z = lambda name, **kw: make_zip(os.path.join(self.tmp, name), **kw)  # noqa: E731
        self.refused(z("a.zip", files={**self.good, "../../etc/cron.d/x": "x"}), "")
        self.refused(z("b.zip", files={**self.good, "/etc/passwd": "x"}), "")
        self.refused(z("c.zip", files=self.good, links=[("link", "/etc/shadow")]), "")
        self.refused(z("d.zip", files={**self.good, "a\\..\\..\\x": "x"}), "")
        bomb = os.path.join(self.tmp, "bomb.zip")
        with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as zf:
            for k, v in self.good.items():
                zf.writestr(k, v)
            zf.writestr("zeros", b"\0" * (plugin_zip.MAX_UNPACKED + 1))
        self.refused(bomb, "")
        junk = os.path.join(self.tmp, "junk.zip")
        with open(junk, "wb") as f:
            f.write(b"PK\x03\x04" + os.urandom(200))
        self.refused(junk, "")

    def test_the_build_context_never_carries_a_link_or_an_owner(self):
        import io
        import tarfile
        path = make_zip(os.path.join(self.tmp, "ok.zip"), {**self.good, "bin/run": "#!/bin/sh\n"}, modes={"bin/run": 0o104755})
        out = io.BytesIO()
        plugin_zip._context(path, out)
        out.seek(0)
        for t in tarfile.open(fileobj=out):
            self.assertTrue(t.isfile() or t.isdir(), t.name)
            self.assertEqual((t.uid, t.gid), (0, 0))
            self.assertFalse(t.mode & 0o6000, t.name)  # no set-user or set-group bits


HOSTILE_DOCKERFILES = {
    "the host's folders through a mount": "FROM alpine\nRUN --mount=type=bind,source=/,target=/h cat /h/etc/shadow\n",
    "the host's network": "FROM alpine\nRUN --network=host wget http://127.0.0.1:2375/\n",
    "extra rights": "FROM alpine\nRUN --security=insecure x\n",
    "someone else's builder": "# syntax=evil/frontend\nFROM alpine\n",
    "a download outside the build's rules": "FROM alpine\nADD http://169.254.169.254/latest/meta-data/ /m\n",
    "another plug-in's image": "FROM local/other:1.0\n",
    "a variable base": "ARG B=alpine\nFROM $B\n",
    "a trap for later builds": "FROM alpine\nONBUILD RUN rm -rf /\n",
}


class HostileDockerfiles(unittest.TestCase):
    def test_each_is_refused(self):
        for what, text in HOSTILE_DOCKERFILES.items():
            self.assertTrue(plugin_zip.check_dockerfile(text)[0], what)


if __name__ == "__main__":
    unittest.main()
