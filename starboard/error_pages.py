"""The page a signed-in person sees when an address is missing, refused or broken (DASH-715, from the design system's
error page pattern). Plain words, the right status code, a way out and a Go back button; never a path, a name or a
message from inside Starboard. It loads the files every page already has (the browser keeps them), so it adds no new
request and only this small amount of text."""
import html

# status: (title, heading, what it means, what to do)
PAGES = {
    403: ("Not allowed", "You cannot open this page from here",
          "Starboard does not answer this page on this connection.", "Open it from the computer Starboard runs on, or ask the person who runs this Starboard."),
    404: ("Page not found", "Page not found",
          "There is no page at this address. It may have moved, or the address may have a mistake in it.", ""),
    500: ("Something went wrong", "Something went wrong on the server",
          "Starboard could not show this page.", "Try again in a moment. If it keeps happening, the details are in System, Logs."),
    503: ("Not ready yet", "Starboard is not ready for this page yet",
          "It cannot read this page right now.", "Wait a moment, then try again."),
}


def wants_page(method, path, headers):
    """A browser asking for a page: GET or HEAD, an address that ends in .html or has no file ending (Starboard adds .html to those) and an
    Accept header that names text/html. The API, the public API and the files a page loads keep their plain answers."""
    if method not in ("GET", "HEAD") or path.startswith(("/api/", "/iptv/")):
        return False
    if not path.endswith(".html") and "." in path.rsplit("/", 1)[-1]:  # a file (.js, .png, .json): not a page
        return False
    return "text/html" in (headers.get("Accept") or "")


def render(status):
    """(status, body bytes) for 403, 404, 500 or 503; anything else is a 500."""
    status = status if status in PAGES else 500
    title, heading, meaning, advice = PAGES[status]
    e = html.escape
    advice_html = f"<p>{e(advice)}</p>" if advice else ""
    page = f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="referrer" content="no-referrer">
<title>{e(title)} · Starboard</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/css/tokens.css">
<link rel="stylesheet" href="/css/components.css">
<link rel="stylesheet" href="/css/app.css">
<script src="/js/components.js"></script>
<script src="/js/common.js"></script>
</head>
<body class="page-auth">
<a class="skip-link" href="#main">Skip to main content</a>
<header class="site-header site-header--no-rail"><div class="site-header__bar"><a class="site-header__brand" href="/"><img src="/favicon.svg" width="28" height="28" alt="">Starboard</a></div></header>
<main id="main" tabindex="-1">
<div class="error-page" data-code="{status}">
<p class="error-page__code">Error {status}</p>
<h1>{e(heading)}</h1>
<p>{e(meaning)}</p>
{advice_html}
<div class="actions"><a class="btn btn--primary" href="/">Go to the dashboard</a><button class="btn" type="button" data-history-back>Go back</button></div>
</div>
</main>
</body>
</html>
"""
    return status, page.encode()
