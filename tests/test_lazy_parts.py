"""Starboard's parts load the first time something uses them, not all at start (DASH-750)."""
import ast
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The only work done as a module loads, each checked by hand: the shared guard on requests (needed from the start,
# so services is never loaded late), opener and task list objects that start nothing, and small file reads.
ALLOWED = {("services", "urllib.request.install_opener"), ("library", "tls.opener"), ("cloud_connect", "Runner"),
           ("reelix_move", "tasklist.Tasks"), ("takeover", "tasklist.Tasks"), ("reelix_sites", "_read_list"),
           ("mediaserver", "ADAPTERS.update"), ("plugin_watch", "time.time"), ("containers", "', '.join"),
           ("oidc", "bytes.fromhex"), ("server", "mimetypes.add_type"), ("server", "threading.RLock"),
           ("server", "_Later"), ("server", "map"), ("terminal_settings", "HELP.update"),
           ("terminal_settings", "HELP_PAGES.update"), ("terminal_setup", "_vpn_table"), ("terminal_setup", "os.urandom"),
           ("terminal_setup", "_step_table"), ("bring_in", "'\\nnice")}
PLAIN = ("threading.", "re.compile", "os.environ.get", "frozenset", "set", "dict", "collections.", "os.path.", "tuple",
         "_LazyPool", "namedtuple", "object", "int", "float", "dt.timedelta", "list", "sorted", "len", "logs.")


class Lazy(unittest.TestCase):
    def test_importing_server_loads_few_parts(self):
        code = "import sys; from starboard import server; print(','.join(sorted(k for k in sys.modules if k.startswith('starboard.'))))"
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
        loaded = set(out.stdout.strip().split(","))
        for name in ("takeover", "reelix_setup", "migrate", "oidc", "signin", "library", "watch"):
            self.assertNotIn(f"starboard.{name}", loaded, out.stderr[-300:])
        self.assertIn("starboard.services", loaded)

    def test_names_pass_through_and_become_the_module(self):
        from starboard import server
        from starboard import takeover
        server.takeover._test_mark = 1  # setting a name sets it on the module (as mock.patch.object does)
        try:
            self.assertEqual(takeover._test_mark, 1)
            self.assertIs(server.takeover, takeover)
        finally:
            del takeover._test_mark

    def test_modules_do_no_work_as_they_load(self):
        found = []
        for f in sorted(os.listdir(os.path.join(ROOT, "starboard"))):
            if not f.endswith(".py"):
                continue
            mod = f[:-3]
            with open(os.path.join(ROOT, "starboard", f), encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for node in tree.body:
                value = node.value if isinstance(node, (ast.Expr, ast.Assign, ast.AnnAssign)) else None
                if isinstance(value, ast.Call):
                    call = ast.unparse(value)
                    if not call.startswith(PLAIN) and not any(mod == m and call.startswith(c) for m, c in ALLOWED):
                        found.append(f"{f}:{node.lineno} {call[:60]}")
        self.assertEqual(found, [], "a module does work as it loads: a lazy import of it could wait on a lock")


if __name__ == "__main__":
    unittest.main()
