"""Every route Starboard asks of an app with the Reelix icon, checked against Reelix's compatible (Sonarr, Radarr, Readarr
and Lidarr style) routes (DASH-823, Starboard issue 521).

Why: the Recently finished list showed "not JSON" for Reelix books and music because Reelix had no history route there and
answered its web page (DASH-819). A route Starboard asks and Reelix lacks should fail a test, not a page.

Three saved lists, all in tests/reelix:
  compat-routes.json   the routes Reelix's compatible API has (read from crates/reelix-api/src/routes/arr, and which ones
                       answer an empty list).
  starboard-calls.json every compatible-API call Starboard makes, with the apps it is made on and where; known_missing holds
                       the calls Reelix does not answer yet, each with a reason; elsewhere holds the calls that are not made on a
                       Reelix-icon app.
The tests fail when: Starboard makes a call that is not listed; a listed call is no longer in the code; a call is neither in
Reelix's list nor in known_missing; or a known_missing call is now in Reelix's list (remove it, the gap is closed).

Make the Reelix list again after a Reelix change:  python3 tests/test_reelix_compat_routes.py --write PATH_TO_REELIX_CHECKOUT
With REELIX_SRC set to a checkout, the test also fails when the saved list differs from that checkout. Nothing here starts
a server or reads a key."""
import ast
import json
import os
import pathlib
import re
import subprocess  # nosec B404: only git rev-parse on a checkout the person names
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
FOLDER = pathlib.Path(__file__).parent / "reelix"
ROUTES = FOLDER / "compat-routes.json"
CALLS = FOLDER / "starboard-calls.json"
PREFIX = {"sonarr": "/sonarr/api/v3", "radarr": "/radarr/api/v3", "readarr": "/readarr/api/v1", "lidarr": "/lidarr/api/v1"}
ARR_DIR = pathlib.Path("crates/reelix-api/src/routes/arr")
VERBS = {"r_get": "GET", "get": "GET", "post": "POST", "put": "PUT", "delete": "DELETE"}
# The first argument names Starboard gives an app when it calls the same route on every kind of app.
GENERIC = {"service", "s", "arr", "target"}


def norm(path):
    """/queue/{id} for /queue/{int(item_id)} and /queue/{id}; no query."""
    return re.sub(r"\{[^}]*\}", "{id}", str(path).split("?")[0])


# ---- reading Reelix ------------------------------------------------------------------------------------------------

def _args(text, start):
    """The text inside the parentheses that open at text[start - 1]."""
    depth, i = 1, start
    while depth and i < len(text):
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        i += 1
    return text[start:i - 1]


def _routes_in(text):
    """{"GET /path": handler name} for the .route("/path", verb(handler)...) calls in this part of a Rust file."""
    found = {}
    for m in re.finditer(r"\.route\(", text):
        body = _args(text, m.end())
        path = re.match(r'\s*"([^"]+)"\s*,(.*)', body, re.S)
        if not path:
            continue
        for verb, handler in re.findall(r"(?<![A-Za-z_])(r_get|get|post|put|delete)\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", path.group(2)):
            found[f"{VERBS[verb]} {norm(path.group(1))}"] = handler
    return found


def _function(text, name):
    start = text.index(name)
    return text[start:text.index("\n}\n", start)]


def read_reelix(src):
    """The compatible routes of a Reelix checkout: {app: {"GET /path": {"empty": true}?}}."""
    arr = pathlib.Path(src) / ARR_DIR
    mod, content = (arr / "mod.rs").read_text(), (arr / "content.rs").read_text()
    history = _routes_in(_function((arr / "content_history.rs").read_text(), "fn routes()"))
    top = _function(mod, "pub fn routes()")
    common = _routes_in(top[top.index("let common"):top.index("let video")])
    video = _routes_in(top[top.index("let video"):top.index("Router::new()\n        .nest(")])
    parts = {
        "radarr": {**common, **video, **_routes_in(_function((arr / "radarr.rs").read_text(), "fn routes()"))},
        "sonarr": {**common, **video, **_routes_in(_function((arr / "sonarr.rs").read_text(), "fn routes()"))},
        "readarr": {**common, **_routes_in(_function(content, "fn readarr_routes()")), **history},
        "lidarr": {**common, **_routes_in(_function(content, "fn lidarr_routes()")), **history},
    }
    return {app: {k: ({"empty": True} if h == "empty_list" else {}) for k, h in sorted(routes.items())} for app, routes in parts.items()}


def write_list(src):
    head = os.environ.get("REELIX_COMMIT") or subprocess.run(["git", "-C", str(src), "rev-parse", "--short", "HEAD"],
                                                              capture_output=True, text=True).stdout.strip()  # nosec B603 B607
    data = {"about": "The routes Reelix's compatible API answers, per app, read from crates/reelix-api/src/routes/arr by "
                     "tests/test_reelix_compat_routes.py --write. 'empty' marks a route that answers an empty list, not real data.",
            "reelix_commit": head, "prefix": PREFIX,
            "apps": read_reelix(src)}
    ROUTES.write_text(json.dumps(data, indent=1) + "\n")


# ---- reading Starboard ---------------------------------------------------------------------------------------------

def _literal(node):
    """The path in a string or f-string, with {id} for each part that is filled in; None when it is built another way."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return norm(node.value)
    if isinstance(node, ast.JoinedStr):
        return norm("".join(p.value if isinstance(p, ast.Constant) else "{id}" for p in node.values))
    return None


def _is_generic(node):
    if isinstance(node, ast.Name):
        return node.id in GENERIC
    return (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "item"
            and isinstance(node.slice, ast.Constant) and node.slice.value == "service")


def source_calls():
    """{path: [file, ...]} for each call of services._api (or _api) whose first argument is one of the generic names and
    whose path is written in the call."""
    found = {}
    for f in sorted((REPO / "starboard").glob("*.py")):
        for node in ast.walk(ast.parse(f.read_text())):
            if not (isinstance(node, ast.Call) and len(node.args) >= 2 and _is_generic(node.args[0])):
                continue
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            path = _literal(node.args[1])
            if name == "_api" and path and path.startswith("/"):
                found.setdefault(path, []).append(f"starboard/{f.name}")
    return found


def source_text_paths(file):
    """Every path written anywhere in a file, for the entries whose call builds its path in a variable."""
    out = set()
    for node in ast.walk(ast.parse((REPO / file).read_text())):
        p = _literal(node) if isinstance(node, (ast.Constant, ast.JoinedStr)) else None
        if p and p.startswith("/"):
            out.add(p)
    return out


def key(call):
    return f"{call['method']} {norm(call['path'])}"


class CompatRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reelix = json.loads(ROUTES.read_text())
        cls.calls = json.loads(CALLS.read_text())

    def test_the_lists_are_whole(self):
        self.assertEqual(sorted(self.reelix["apps"]), sorted(PREFIX))
        for app, routes in self.reelix["apps"].items():
            self.assertGreater(len(routes), 15, f"{app} has too few routes: read Reelix again")
            self.assertIn("GET /system/status", routes)
        for c in self.calls["calls"]:
            self.assertTrue(set(c["apps"]) <= set(PREFIX), c)
            self.assertIn(c["method"], ("GET", "POST", "PUT", "DELETE"), c)
            self.assertTrue(c["what"] and c["file"], c)

    def test_every_call_in_the_code_is_listed(self):
        listed = {norm(c["path"]) for c in self.calls["calls"]} | set(self.calls["elsewhere"])
        unlisted = {p: f for p, f in source_calls().items() if p not in listed}
        self.assertEqual(unlisted, {}, "Starboard asks an app for a route that tests/reelix/starboard-calls.json does not list: add it "
                                       "(under calls with the apps, or under elsewhere when no Reelix-icon app is asked)")

    def test_every_listed_call_is_still_in_the_code(self):
        by_file = {}
        for c in self.calls["calls"]:
            by_file.setdefault(c["file"], set()).add(norm(c["path"]))
        gone = []
        for file, paths in by_file.items():
            have = source_text_paths(file)
            gone += [f"{file} {p}" for p in sorted(paths) if p not in have and p.rsplit("/{id}", 1)[0] not in have]
        self.assertEqual(gone, [], "Listed in tests/reelix/starboard-calls.json but no longer in the code: take them out")

    def test_every_call_is_answered_by_reelix_or_known_to_be_missing(self):
        missing = []
        known = {(m["call"], app) for m in self.calls["known_missing"] for app in m["apps"]}
        for c in self.calls["calls"]:
            for app in c["apps"]:
                have = self.reelix["apps"][app].get(key(c))
                if have is None and (key(c), app) not in known:
                    missing.append(f"{app} {key(c)} ({c['file']}: {c['what']})")
                elif have and have.get("empty") and (key(c), app) not in known:
                    missing.append(f"{app} {key(c)} answers an empty list ({c['file']}: {c['what']})")
        self.assertEqual(missing, [], "Reelix's compatible API has no answer for these: add them to Reelix, or to known_missing "
                                      "with the reason and the task that fixes it")

    def test_a_known_gap_that_is_closed_must_be_taken_out(self):
        asked = {(key(c), app) for c in self.calls["calls"] for app in c["apps"]}
        closed, stray = [], []
        for m in self.calls["known_missing"]:
            self.assertTrue(m.get("reason") and m["apps"], m)
            for app in m["apps"]:
                if (m["call"], app) not in asked:
                    stray.append(f"{app} {m['call']}")
                    continue
                have = self.reelix["apps"][app].get(m["call"])
                if have is not None and not (m.get("empty") and have.get("empty")):
                    closed.append(f"{app} {m['call']}")
        self.assertEqual(stray, [], "known_missing names a call that is not in calls")
        self.assertEqual(closed, [], "Reelix now answers these: take them out of known_missing in tests/reelix/starboard-calls.json")

    def test_the_gaps_being_fixed_in_reelix_are_listed(self):
        """Author and artist lookup and add, and the Readarr and Lidarr calendar (DASH-821, DASH-822)."""
        known = {(m["call"], app) for m in self.calls["known_missing"] for app in m["apps"]}
        for call, app in (("GET /author/lookup", "readarr"), ("POST /author", "readarr"), ("GET /artist/lookup", "lidarr"),
                          ("POST /artist", "lidarr"), ("GET /calendar", "readarr"), ("GET /calendar", "lidarr")):
            self.assertIn((call, app), known)

    def test_calls_not_made_on_a_reelix_app_say_why(self):
        for path, why in self.calls["elsewhere"].items():
            self.assertTrue(path.startswith("/") and len(why) > 10, path)

    @unittest.skipUnless(os.environ.get("REELIX_SRC"), "set REELIX_SRC to a Reelix checkout to compare the saved list with it")
    def test_the_saved_list_is_what_that_reelix_has(self):
        self.assertEqual(read_reelix(os.environ["REELIX_SRC"]), self.reelix["apps"],
                         "Reelix's routes changed: run python3 tests/test_reelix_compat_routes.py --write REELIX_SRC")


class ReadingReelix(unittest.TestCase):
    """The reader is checked on a small piece of Rust, so a change in how Reelix writes its routes shows here first."""

    def test_verbs_chains_and_merges_are_read(self):
        text = '''
            .route("/movie", r_get(movies).post(add_movie))
            .route("/movie/{id}", r_get(movie).put(update_movie).delete(delete_movie))
            .route("/episode/monitor", axum::routing::put(monitor_episodes))
            .route(
                "/qualityprofile",
                get(quality_profiles).post(create_quality_profile),
            )
            .route("/calendar", r_get(empty_list))
        '''
        got = _routes_in(text)
        self.assertEqual(got["GET /movie"], "movies")
        self.assertEqual(got["POST /movie"], "add_movie")
        self.assertEqual({k for k in got if k.endswith("/movie/{id}")}, {"GET /movie/{id}", "PUT /movie/{id}", "DELETE /movie/{id}"})
        self.assertEqual(got["PUT /episode/monitor"], "monitor_episodes")
        self.assertIn("POST /qualityprofile", got)
        self.assertEqual(got["GET /calendar"], "empty_list")

    def test_paths_are_written_the_same_way(self):
        self.assertEqual(norm("/queue/{int(item_id)}?x=1"), "/queue/{id}")
        self.assertEqual(_literal(ast.parse('f"/series/{int(series_id)}/episodes"', mode="eval").body), "/series/{id}/episodes")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--write":
        write_list(sys.argv[2])
        print("wrote", ROUTES)
    else:
        unittest.main()
