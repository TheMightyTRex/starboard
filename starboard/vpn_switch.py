"""Start and stop the VPN from Starboard (DASH-861, batch A2): Gluetun's control server, PUT /v1/vpn/status with
{"status": "running" | "stopped"}, with the key Starboard gave it (checked on a Gluetun v3 test container).

Stopping is a kill switch: the apps that go through the VPN lose the internet until it starts again, and never fall back
to your own address. So stopping asks for a plain confirmation and Starboard's password (owner, 19 December 2026:
network changes); starting asks for neither. Each change is read back from Gluetun and said in words, with the state
before and after, and written to the audit log. Nothing is asked of Gluetun until a person opens the page or presses a
button. Gluetun may start a stopped VPN again by itself when its health check is set to; the read back says so.
"""
from . import logs, services

WORDS = {"running": "running", "starting": "starting", "stopping": "stopping", "stopped": "stopped", "crashed": "stopped after an error"}


def service(services_list):
    """The saved Gluetun with an address, or LookupError in words."""
    s = next((x for x in services_list or [] if isinstance(x, dict) and x.get("type") == "gluetun" and x.get("enabled", True) and x.get("url")), None)
    if s is None:
        raise LookupError("Your install has no VPN that Starboard can reach. Add one in Settings, Your install")
    return s


def state(services_list):
    """{status, words}: what Gluetun says now."""
    one = services.vpn_one(service(services_list))
    status = one.get("status") or "unknown"
    return {"status": status, "words": f"The VPN is {WORDS.get(status, 'in a state Gluetun did not name')}", "running": status == "running"}


def switch(handler, services_list, body):
    """Starts or stops the VPN as the body asks ({run: true | false}), gated, read back, said and audited."""
    run = body.get("run")
    if not isinstance(run, bool):
        raise ValueError("Say whether to start or stop the VPN")
    s = service(services_list)
    if not run:
        if body.get("confirmed") is not True:
            raise ValueError("Confirm that downloads stop until you start the VPN again")
        handler.check_password(body)  # PasswordProblem: 401 or 429
    before = state(services_list)
    outcome = services.gluetun_run(s, run)
    services.forget("gluetun")
    after = state(services_list)
    if run:
        said = "The VPN is starting. Downloads carry on once it connects" if after["status"] != "running" else "The VPN is running"
    elif after["status"] in ("running", "starting"):
        said = "Gluetun started the VPN again by itself, so downloads still go through it. Its health check restarts a stopped VPN"
    else:
        said = "The VPN is stopped. The apps that go through it have no internet until you start it again"
    said += f". Before: {WORDS.get(before['status'], before['status'])}. Now: {WORDS.get(after['status'], after['status'])}"
    from .api_v1 import audit
    audit(handler.app.data_dir, "vpn_start" if run else "vpn_stop", session=handler.session_label(), outcome=str(outcome)[:40])
    logs.event("info", "downloads", said)
    return {"said": said, **after}
