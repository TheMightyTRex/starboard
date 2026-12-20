"""Tdarr, Dispatcharr and the plain Jellyfin parts on the shared settings model (DASH-856): one route, one checker."""
import types
import unittest
from unittest import mock

from starboard import dispatcharr, settings_pages, settings_schema, tdarr


class Handler:
    def __init__(self, extras=None, password_ok=True):
        cfg = types.SimpleNamespace(data={"services": [], "extras": dict(extras or {})}, data_dir="/nowhere")
        cfg.update_general = lambda incoming: cfg.data["extras"].update(incoming.get("extras", {}))
        self.app = types.SimpleNamespace(config=cfg, data_dir="/nowhere", jobs=None)
        self.password_ok, self.asked = password_ok, 0

    def check_password(self, body):
        self.asked += 1
        if body.get("password") != "right":
            from starboard.server import PasswordProblem
            raise PasswordProblem(401, "That password is not right")


def act(h, app, page, action, **body):
    return settings_pages.act(h, settings_pages.adapter(app, page), page, action, body)


class TdarrPage(unittest.TestCase):
    def setUp(self):
        self.have = {"libraries": {"films": True, "series": False}, "mode": "save_space", "at_once": 2, "night": True,
                     "quiet_hours": "02:00 to 05:00", "quiet_from_download_hours": False}
        self.saved = []
        patches = [mock.patch.object(tdarr, "state", lambda cfg: dict(self.have)),
                   mock.patch.object(tdarr, "save", lambda cfg, c: self.saved.append(c) or {"done": ["Saved"], "state": {}})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_open_and_an_at_once_change(self):
        h = Handler()
        v = act(h, "tdarr", "choices", "open")
        self.assertEqual(v["values"], {"libraries": ["films"], "mode": "save_space", "at_once": "2", "when": "night"})
        self.assertEqual(v["schema"]["groups"][0]["save"], "now")
        self.assertIn("02:00 to 05:00", v["schema"]["groups"][0]["fields"][3]["choices"][1]["hint"])
        act(h, "tdarr", "choices", "save", values={"when": "any"})
        self.assertEqual(self.saved[-1], {"mode": "save_space", "at_once": 2, "night": False, "libraries": {"films": True, "series": False}})
        self.assertEqual(h.asked, 0)  # ordinary settings never ask for the password
        with self.assertRaises(settings_schema.Invalid):
            act(h, "tdarr", "choices", "save", values={"at_once": "9"})


class DispatcharrPage(unittest.TestCase):
    def setUp(self):
        self.saved = []
        state = {"installed": True, "connected": True, "source": {"kind": "xc", "url": "https://iptv.example", "username": "sam", "max_streams": 2},
                 "guide": None}
        patches = [mock.patch.object(dispatcharr, "state", lambda cfg, d: state),
                   mock.patch.object(dispatcharr, "save", lambda cfg, d, c: self.saved.append(c) or {"done": ["Updated"], "state": state})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_the_password_is_never_sent_and_addresses_ask_for_starboards_password(self):
        h = Handler()
        v = act(h, "dispatcharr", "source", "open")
        self.assertEqual(v["values"]["password"], {"set": True})
        with self.assertRaises(Exception) as e:
            act(h, "dispatcharr", "source", "save", values={"url": "https://other.example"}, password="wrong")
        self.assertEqual(e.exception.status, 401)
        self.assertEqual(self.saved, [])
        act(h, "dispatcharr", "source", "save", values={"url": "https://other.example"}, password="right")
        self.assertEqual((self.saved[-1]["url"], self.saved[-1]["password"], self.saved[-1]["username"]), ("https://other.example", "", "sam"))
        act(h, "dispatcharr", "source", "save", values={"password": {"value": "new"}}, password="right")
        self.assertEqual(self.saved[-1]["password"], "new")
        act(h, "dispatcharr", "source", "save", values={"max_streams": 3})  # a plain number asks for nothing
        self.assertEqual(h.asked, 3)

    def test_xtream_codes_needs_a_user_name(self):
        with self.assertRaises(settings_schema.Invalid) as e:
            act(Handler(), "dispatcharr", "source", "save", values={"username": ""})
        self.assertEqual(e.exception.errors[0]["key"], "username")


class JellyfinPlainParts(unittest.TestCase):
    def test_defaults_and_your_user(self):
        h = Handler({"defaults": False, "jellyfin_user": "kim"})
        self.assertEqual(act(h, "jellyfin", "defaults", "open")["values"], {"defaults": False})
        act(h, "jellyfin", "defaults", "save", values={"defaults": True})
        self.assertTrue(h.app.config.data["extras"]["defaults"])
        v = act(h, "jellyfin", "you", "open")
        self.assertIn({"value": "kim", "label": "kim"}, v["schema"]["groups"][0]["fields"][0]["choices"])
        act(h, "jellyfin", "you", "save", values={"jellyfin_user": ""})
        self.assertEqual(h.app.config.data["extras"]["jellyfin_user"], "")
        with self.assertRaises(LookupError):
            settings_pages.adapter("jellyfin", "playback")


if __name__ == "__main__":
    unittest.main()
