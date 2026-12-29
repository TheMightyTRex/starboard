"""The add a site wizard (DASH-936, DASH-934): what Starboard asks of Reelix to set a site up in steps.

Three jobs, all through the Reelix admin sign-in in reelix_admin.py:

  * login_of() says how a site is signed in to (public, account, cookie or address), from Reelix's own definition.
  * cookie_help() builds the cookie guide from the definition, so every cookie site has one (DASH-934).
  * test() and save() run Reelix's test and turn its one answer into three plain-word checks. save() tests again
    and saves only when the test passes, so a site is never saved half set up and never paused by an empty cookie.
"""
import datetime
import re

CHECKS = (("reached", "Reached the site"), ("signed-in", "Signed in"), ("searched", "Searched the site"))

# What a failed test says, in Reelix's words, to the kind of failure it is (the same kinds as Reelix's failure_kind).
_KINDS = (
    ("captcha", re.compile(r"captcha", re.I)),
    ("cookie_missing", re.compile(r"cookie (is )?(required|missing|empty)|no cookie|a cookie is required", re.I)),
    ("unread_messages", re.compile(r"unread|private message|read your message", re.I)),
    ("rate_limit", re.compile(r"\b429\b|rate.?limit|too many requests|slow down", re.I)),
    ("login_redirect", re.compile(r"redirect|sign.?in page|log.?in page|login required|not logged in|auth", re.I)),
    ("no_results", re.compile(r"no results|nothing found|empty (result|list)|returned no", re.I)),
    ("network", re.compile(r"could not reach|timed out|timeout|dns|connection (refused|reset|closed)|error sending request|network|unreachable|tls|certificate", re.I)),
)

WORDS = {
    "cookie_missing": "The cookie is missing. Paste the cookie from your browser and test again.",
    "login_redirect": "The site sent Reelix to its sign-in page. The sign-in is missing, wrong or has run out. Sign in again and test again.",
    "unread_messages": "The site wants you to read its messages first. Sign in to the site in your browser, read them, then test again.",
    "rate_limit": "The site is limiting how often Reelix can ask. Wait a few minutes and test again.",
    "captcha": "This site asks for a code from a picture when you sign in, and Reelix cannot read it yet. Copy a cookie from your browser instead.",
    "network": "Reelix could not reach the site. Check the address, then test again.",
    "no_results": "The site answered, but a search found no results. Check the categories the site allows, then test again.",
    "other": "The site did not give Reelix what it needed.",
}


def login_of(schema, privacy):
    """public, account (user name and password), cookie or address (a Torznab or Newznab address with a key)."""
    names = {f.get("name") for f in (schema.get("fields") or []) if isinstance(f, dict)}
    if "cookie" in names:
        return "cookie"
    if privacy and privacy != "public":
        return "account"
    if privacy == "public":
        return "public"
    return "address"


def cookie_help(schema):
    """What the cookie guide needs, from the definition's own cookie field: its words, and the cookie names it mentions."""
    field = next((f for f in schema.get("fields") or [] if isinstance(f, dict) and f.get("name") == "cookie"), None)
    if not field:
        return None
    words = " ".join(str(field.get(k) or "") for k in ("help", "placeholder", "default"))
    names = []
    for n in re.findall(r"([A-Za-z_][\w.-]{1,40})=", words):
        if n.lower() not in ("cookie", "value") and n not in names:
            names.append(n)
    return {"label": field.get("label") or "Cookie", "help": str(field.get("help") or ""), "names": names[:6],
            "site_url": site_url(schema)}


def site_url(schema):
    for f in schema.get("fields") or []:
        if isinstance(f, dict) and f.get("name") in ("base_url", "url") and str(f.get("default") or "").startswith("http"):
            return str(f["default"])
    return str(schema.get("info_url") or "")


def kind_of(result):
    """The kind of failure in a Reelix test answer, or "" when it passed."""
    if not isinstance(result, dict) or result.get("ok"):
        return ""
    said = " ".join([str(result.get("message") or "")] + [str(c.get("message") or "") for c in result.get("checks") or [] if isinstance(c, dict) and not c.get("ok")])
    for kind, rx in _KINDS:
        if rx.search(said):
            return kind
    return "other"


def _row(i, state, detail):
    return {"id": CHECKS[i][0], "title": CHECKS[i][1], "state": state, "detail": detail}


def checks_of(result, login, kind=None):
    """The three plain-word checks, each passed, failed or not run, with why. `kind` overrides what the answer says."""
    kind = kind if kind is not None else kind_of(result)
    if not kind:
        return [_row(0, "passed", "The site answered."),
                _row(1, "passed", "This site needs no sign-in." if login in ("public", "address") else "Signed in. The sign-in works."),
                _row(2, "passed", "Reelix asked the site for its newest titles and got an answer.")]
    said = WORDS[kind]
    other = str((result or {}).get("message") or "").strip()
    if kind == "other" and other:
        said = f"{said} The site said: {other}"
    later = "Runs once the check before it passes."
    if kind in ("network", "rate_limit"):
        return [_row(0, "failed", said), _row(1, "not-run", later), _row(2, "not-run", later)]
    if kind == "cookie_missing":
        return [_row(0, "not-run", "Reelix checks the site once there is a cookie to send."), _row(1, "failed", said), _row(2, "not-run", later)]
    if kind == "no_results":
        return [_row(0, "passed", "The site answered."), _row(1, "passed", "Signed in. The sign-in works."), _row(2, "failed", said)]
    return [_row(0, "passed", "The site answered."), _row(1, "failed", said), _row(2, "not-run", later)]


def _item(item):
    return item if isinstance(item, dict) else {}


def test(reelix, admin, item):
    """Tests the site as it is set up in the wizard and says what passed. Nothing is saved."""
    item = _item(item)
    schema = admin.schema_of(reelix, "indexers", str(item.get("implementation", "")))
    login = login_of(schema, _privacy_of(reelix, admin, item))
    settings = item.get("settings") if isinstance(item.get("settings"), dict) else {}
    if login == "cookie" and not item.get("id") and not str(settings.get("cookie") or "").strip():
        rows = checks_of(None, login, "cookie_missing")
        return {"ok": False, "kind": "cookie_missing", "message": WORDS["cookie_missing"], "checks": rows}
    result = admin.test(reelix, "indexers", item)
    kind = kind_of(result)
    return {"ok": not kind, "kind": kind or None, "message": WORDS.get(kind) if kind else "All three checks passed.",
            "checks": checks_of(result, login, kind)}


def save(reelix, admin, item):
    """Saves the site only when its test passes now. Returns the test, and the saved site when it was saved."""
    out = test(reelix, admin, item)
    if not out["ok"]:
        return {**out, "saved": None}
    return {**out, "saved": admin.save(reelix, "indexers", item)}


def _privacy_of(reelix, admin, item):
    impl = str(item.get("implementation", ""))
    for c in admin.catalogue(reelix, "indexers"):
        if c.get("implementation") == impl:
            return c.get("privacy")
    return None


# Sites to search: each site's state in plain words, and Reset and retry (DASH-936) ------------------------------------

NEEDS_YOU = ("cookie_missing", "login_redirect", "unread_messages", "captcha")
DEAD_AFTER = 5  # an older Reelix does not pause a site that keeps failing, so this many failures in a row needs you
UPDATE_REELIX = "Your Reelix is too old for Reset and retry. Update Reelix, then try again."


def _future(text):
    try:
        when = datetime.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when > datetime.datetime.now(datetime.timezone.utc) else None


def state_of(item):
    """working, paused, needs_attention or off for one saved site, with why in words. Reelix 0.x says it in `status`
    (state, paused_until, failure_kind, failure_message); an older Reelix gets the same from its last failure text."""
    st = item.get("status") if isinstance(item.get("status"), dict) else {}
    if item.get("error"):
        return {"state": "needs_attention", "kind": "other", "message": str(item["error"]), "until": None}
    if not item.get("enabled"):
        return {"state": "off", "kind": None, "message": "", "until": None}
    until = st.get("paused_until") or st.get("disabled_until")
    state, kind, message = st.get("state"), st.get("failure_kind"), st.get("failure_message")
    if state not in ("working", "paused", "needs_attention"):  # an older Reelix: work it out from the last failure
        reason = str(st.get("last_failure_reason") or "")
        kind = kind_of({"ok": False, "message": reason}) if reason else None
        dead = int(st.get("failure_count") or 0) >= DEAD_AFTER
        state = "needs_attention" if kind in NEEDS_YOU or (dead and not _future(until)) else "paused" if _future(until) else "working"
        if dead and not message and kind not in NEEDS_YOU:
            message = f"It failed {st.get('failure_count')} times in a row. The last said: {reason}" if reason else f"It failed {st.get('failure_count')} times in a row."
    if state == "working":
        until = None
    return {"state": state, "kind": kind, "until": until if state == "paused" else None,
            "message": str(message or (WORDS.get(kind, "") if kind else ""))}


def reset(reelix, admin, site_id):
    """Clears the back-off of one site at once (Reelix's POST /indexers/{id}/reset). A Reelix without the route says to update."""
    try:
        reelix.call("POST", f"/indexers/{int(site_id)}/reset", {})
    except admin.reelix_setup.ReelixError as e:
        if "said 404 " not in f"{e} ":
            raise
        _, have = reelix.call("GET", "/indexers")
        if admin.find(have or [], site_id):
            raise ValueError(UPDATE_REELIX) from None
        raise ValueError("Reelix no longer has that site. Load the page again") from None
