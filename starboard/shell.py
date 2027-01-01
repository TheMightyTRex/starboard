"""The page shell: the shared header, side menu, phone menu and Display panel of every page in web/.

The pages hold only an empty pair of shell markers; static_file() in server.py fills them with shell(page) when a
page is first served, and keeps the result in memory. Before, tools/apply_shell.py wrote the same 34 KB into each of
the 96 pages (95% of all the pages' bytes); what reaches the browser is the same.

Edit the menus here. tools/apply_shell.py adds the markers to a new page and checks every page has help.
Each page is its own HTML file, so every page and sub-page has a real address you can link to.
Three levels, named as in the design system (docs/DESIGN-SYSTEM.md): the side menu (the logo with Starboard
underneath, Search (a link to the Search page; phones keep the search field in the menu and the header button) and the
five sections), the level 1 menu (header row 1, starting with the server name: a
section's pages) and the level 2 menu (header row 2: a page's own tabs, only when it has them). On phones the
side menu is hidden and the menu drawer holds the sections with their level 1 pages.
"""

import functools
import json
import os
import re

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
MARKERS = re.compile(r"<!-- shell:start[^>]*-->\n?(.*?)<!-- shell:end -->", re.S)
START = "<!-- shell:start (filled in by starboard/shell.py; edit the menus there) -->"


@functools.cache
def _icons():
    """Icons come from web/icons/sprite.svg: the shared library's Lucide set plus Starboard's own (tools/lucide_icons.py)."""
    with open(os.path.join(WEB, "icons", "sprite.svg"), encoding="utf-8") as f:
        return dict(re.findall(r'<symbol id="i-([^"]+)"[^>]*>(.*?)</symbol>', f.read(), re.S))


# The menu: side menu sections -> level 1 pages -> level 2 pages.
# Section: (key, label, icon, [level 1 item]). Level 1 item: (label, icon, [(page, level 2 label, icon)]).
# A level 1 item opens its first page; it has a level 2 menu only when it has more than one page.
MENU = [
    ("home", "Home", "house", [
        ("Dashboard", "layout-dashboard", [("dashboard.html", "Dashboard", "layout-dashboard")]),
    ]),
    # One order everywhere: Films, TV, Music, Radio, Books, Audiobooks (owner, 30 December 2026, DASH-943).
    ("library", "Your media", "library", [
        ("Films", "film", [("library-films.html", "My library", "library"), ("library-films-collections.html", "Collections", "layers"),
                            ("upcoming-films.html", "Coming up", "calendar-days")]),
        ("TV", "tv", [("library-tv.html", "My library", "library"), ("library-tv-networks.html", "Networks", "layers"),
                         ("upcoming-tv.html", "Coming up", "calendar-days")]),
        ("Music", "music", [("library-music.html", "My library", "library")]),
        ("Radio", "radio", [("library-radio.html", "My library", "library"), ("library-radio-stations.html", "Stations", "radio")]),
        ("Books", "book-open", [("library-books.html", "My library", "library"), ("library-books-series.html", "Series", "layers"),
                                ("library-books-authors.html", "Authors", "users")]),
        ("Audiobooks", "headphones", [("library-audiobooks.html", "My library", "library"),
                                      ("library-audiobooks-series.html", "Series", "layers"),
                                      ("library-audiobooks-authors.html", "Authors", "users"),
                                      ("library-audiobooks-narrators.html", "Narrators", "mic")]),  # DASH-261
    ]),
    ("discover", "Find more", "compass", [
        # One Discover entry: its six media pages are its own level 2 tabs, in the one order (owner, 30 December 2026).
        ("Discover", "compass", [("discover-films.html", "Films", "film"), ("discover-tv.html", "TV", "tv"),
                                 ("discover-music.html", "Music", "music"), ("discover-radio.html", "Radio", "radio"),
                                 ("discover-books.html", "Books", "book-open"), ("discover-audiobooks.html", "Audiobooks", "headphones")]),
        # Search the sites directly (DASH-213): a page people come back to, so its own page under Search.
        ("Search all", "search", [("search.html", "Search", "search"), ("search-sites.html", "Search the sites", "globe")]),
        # A Discover page a plug-in adds (API 1.29, DASH-840): hidden until a plug-in with one is added; common.js names it
        ("Plug-in pages", "puzzle", [("discover-plugin.html", "Plug-in pages", "puzzle")]),
    ]),
    ("activity", "Downloads", "download", [
        ("Queue", "download", [("downloads.html", "Queue", "download"), ("downloads-finished.html", "Recently finished", "history"),
                               ("downloads-direct.html", "From a link", "link")]),
        # A level 2 item for each media type, with Missing and Below the quality wanted as tabs (12 November 2026)
        # All wanted first (DASH-759, 12 December 2026): a card for each type, with Search again for everything
        ("Wanted", "list-checks", [("wanted-all.html", "All wanted", "list-checks"), ("wanted-films.html", "Films", "film"), ("wanted-tv.html", "TV", "tv"),
                                   ("wanted-music.html", "Music", "music"), ("wanted-books.html", "Books", "book-open"),
                                   ("wanted-audiobooks.html", "Audiobooks", "headphones")]),
        ("Requests", "inbox", [("downloads-requests.html", "Requests", "inbox"), ("downloads-issues.html", "Issues", "circle-alert")]),
        ("History", "history", [("history.html", "History", "history"), ("history-apps.html", "Across apps", "layout-grid"),
                                ("discover-ondemand.html", "On demand history", "calendar-clock")]),
    ]),
    ("system", "Your server", "server", [
        ("Overview", "layout-dashboard", [("system.html", "Overview", "layout-dashboard"), ("system-monitor.html", "Monitor", "gauge"),
                                                                                   ("system-busy.html", "Busy now", "activity")]),
        ("Apps", "layout-grid", [("index.html", "Apps", "layout-grid"), ("apps-services.html", "Other services", "server-cog"),
                                 ("install-apps.html", "Install apps", "download")]),
        ("Storage", "hard-drive", [("system-storage.html", "Storage", "hard-drive"), ("system-pool.html", "Pool", "layers"),
                                   ("system-disks.html", "Disk health", "heart-pulse")]),
        ("Network", "network", [("system-network.html", "Network", "network")]),
        ("Logs and clean up", "scroll-text", [("system-logs.html", "Logs", "scroll-text"),
                                              ("system-cleanup.html", "What is left over", "trash-2"),
                                              ("system-holding.html", "Holding folder", "archive")]),
    ]),
    ("settings", "Settings", "settings", [
        # The Settings home (DASH-777, owner, 15 December 2026): search and the eight groups in the wizard's order. The rest of
        # this menu is as it was: the groups are in the side tree on the home and the breadcrumbs of every Settings page.
        ("Settings home", "house", [("settings-home.html", "Settings home", "house")]),
        # Level 2 is the eight groups of the Settings home, in the wizard's order (DASH-779, owner, 15 December 2026:
        # "check all the settings and work out where everything should be"). Each setting is on the page of its job;
        # an old address opens the new place (MOVED_PAGES in server.py, RX_MOVED in settings-reelix-page.js).
        ("Set up your server", "server-cog", [("settings-general.html", "General", "tags"),
                                               ("settings-install.html", "Your install", "layers"),
                                               ("settings-folders.html", "Media folders", "folder")]),
        # Indexers first (owner, 15 December 2026: the item he could not find); Download hours is one page (it was also in General).
        ("Find and download", "download", [("settings-indexers.html", "Indexers", "search"),
                                           ("settings-download-apps.html", "Download apps", "download"),
                                           ("settings-downloads.html", "VPN", "lock"), ("settings-downloads-usenet.html", "Usenet", "server"),
                                           ("settings-quality.html", "Quality", "sliders-horizontal"),
                                           ("settings-downloads-hours.html", "Hours", "clock"),
                                           ("settings-downloads-speed.html", "Speed limits", "gauge"),
                                           ("settings-kapowarr.html", "Comics", "book-open")]),
        # The media server's tab keeps one name (decision 7, 15 December 2026); the server's own name is in its heading.
        ("Watch and listen", "tv", [("settings-jellyfin.html", "Media server", "tv"),
                                    ("settings-audiobookshelf.html", "Audiobooks", "headphones"),
                                    ("settings-radio.html", "Radio", "cast"), ("settings-radio-link.html", "Add a show", "link"),
                                    ("settings-radio-library.html", "Podcasts", "library"), ("settings-radio-logos.html", "Station logos", "layout-grid"),
                                    ("settings-dispatcharr.html", "Live TV", "radio"),
                                    ("settings-general-lists.html", "Lists", "list")]),
        # Level 2: Your apps, Reelix (a page of links to where its settings are), Plug-ins and Catalogue; a plug-in's own
        # settings page has no tab (TAB_OF).
        ("Apps and plug-ins", "app-window", [("settings.html", "Your apps", "app-window"), ("settings-reelix.html", "Reelix", "film"),
                                             ("settings-plugins.html", "Plug-ins", "list-checks"),
                                             ("settings-plugins-catalogue.html", "Catalogue", "layout-grid")]),
        # Owner, 26 November 2026 (DASH-589, single sign-on stage 1): the people who use the apps and their passwords in each.
        ("People and access", "users", [("settings-people.html", "People", "users"),
                                        ("settings-security.html", "Who can open", "network"),
                                        ("settings-security-password.html", "Password", "key-round"),
                                        ("settings-security-signin.html", "Sign-in methods", "shield-check"),
                                        ("settings-security-keys.html", "API keys", "lock"),
                                        ("settings-security-ai.html", "Connect an AI tool", "bot"),
                                        ("settings-security-sessions.html", "Sign out everywhere", "log-out")]),
        ("Display and alerts", "sun", [("settings-general-appearance.html", "Appearance", "sun"),
                                       ("settings-general-alerts.html", "Alerts", "bell")]),
        # DASH-780: one Updates page with tabs Starboard, Apps and Plug-ins (it was four places); Restore is on Backups;
        # Logs and feedback is its own page; About left Updates.
        ("Keep it healthy", "heart-pulse", [("settings-updates.html", "Updates", "circle-arrow-up"),
                                            ("settings-general-backup.html", "Backups", "archive-restore"),
                                            ("settings-logs.html", "Logs", "scroll-text"),
                                            ("settings-general-performance.html", "Performance", "gauge")]),
        ("More settings and about", "info", [("settings-about.html", "About", "info"),
                                             ("settings-releases.html", "Releases", "list"),
                                             ("settings-reelix-extras.html", "Reelix extras", "film"),
                                             ("settings-media-extras.html", "Media server extras", "tv")]),
    ]),
]
HOME = "index.html"  # the logo opens it

# Pages that belong to a plug-in (owner, 12 November 2026: "All plug-in menu items should only show when installed").
# Their menu items are written hidden, with the plug-in's id; common.js shows them when /api/session lists it as added.
PLUGIN_PAGES = {"discover-ondemand.html": "on-demand"}


def plugin_attr(page):
    if page == "discover-plugin.html":
        return " data-plugin-discover hidden"
    pid = PLUGIN_PAGES.get(page)
    return f' data-plugin="{pid}" hidden' if pid else ""

# Help for each page, from the Help button in the header: the help centre article for what the page does, or the
# help index's section when no one article covers the page. Page: (path in docs/help, what the help is about). Every
# page with the header must be here (check_help_links in tools/apply_shell.py). Change them here, in one place.
HELP_BASE = "https://themightytrex.github.io/starboard/help/"  # the help centre's pages (the design system's help centre builder (tools/help_centre))


def help_page(path):
    """topics/x.md#part (in the help folder) -> topics/x.html#part on the help centre; README.md is its index page."""
    file, _, anchor = path.partition("#")
    page = file[:-len("README.md")] + "index.html" if file.endswith("README.md") else file[:-3] + ".html"
    return page + ("#" + anchor if anchor else "")
EVERYDAY = ("README.md#everyday-use", "everyday use")
HELP = {
    **{page: ("topics/browse-your-library.md", "browsing your library") for page in (
        "library-tv.html", "library-tv-networks.html", "library-films.html", "library-films-collections.html",
        "library-music.html", "library-radio.html", "library-radio-stations.html", "library-books.html",
        "library-books-series.html", "library-books-authors.html", "library-audiobooks.html",
        "library-audiobooks-series.html", "library-audiobooks-authors.html", "library-audiobooks-narrators.html",
        "library-film.html", "library-tv-show.html",
        "library-artist.html", "library-radio-show.html", "library-book.html", "library-audiobook.html")},
    "search.html": ("topics/search-and-add.md", "searching for and adding films, series, music and books"),
    "search-sites.html": ("topics/search-and-add.md", "searching the sites directly"),
    **{f"discover-{a}.html": ("topics/search-and-add.md", "discovering and adding films, series, music, radio and books")
       for a in ("films", "tv", "music", "radio", "books", "audiobooks")},
    "upcoming.html": ("topics/coming-up.md", "finding out what is coming up"),
    "upcoming-films.html": ("topics/coming-up.md", "finding out what is coming up"),
    "upcoming-tv.html": ("topics/coming-up.md", "finding out what is coming up"),
    "discover-ondemand.html": ("topics/search-and-add.md", "searching for and adding films, series, music and books"),
    "discover-plugin.html": ("topics/search-and-add.md", "discovering and adding from a plug-in's page"),
    "downloads.html": ("topics/manage-downloads.md", "pausing, resuming and removing downloads"),
    "downloads-finished.html": ("topics/manage-downloads.md", "pausing, resuming and removing downloads"),
    "wanted-all.html": ("topics/get-what-is-missing.md", "finding and getting what is missing"),
    "wanted-films.html": ("topics/get-what-is-missing.md", "finding and getting what is missing"),
    "wanted-tv.html": ("topics/get-what-is-missing.md", "finding and getting what is missing"),
    "wanted-music.html": ("topics/get-what-is-missing.md", "finding and getting what is missing"),
    "wanted-books.html": ("topics/get-what-is-missing.md", "finding and getting what is missing"),
    "wanted-audiobooks.html": ("topics/get-what-is-missing.md", "finding and getting what is missing"),
    "downloads-requests.html": ("topics/approve-requests.md", "approving or declining requests"),
    "downloads-issues.html": ("topics/approve-requests.md", "issues people report"),
    "downloads-direct.html": ("topics/manage-downloads.md#download-from-a-youtube-or-spotify-link", "downloading from YouTube and Spotify"),
    "history.html": EVERYDAY,
    "history-apps.html": ("topics/check-what-happened-across-your-apps.md", "checking what was added, failed and upgraded across your apps"),
    "system.html": ("README.md#your-server", "your server"),
    "system-monitor.html": ("topics/monitor-apps.md", "finding out what each app is using"),
    "settings-home.html": ("topics/find-a-setting.md", "finding a setting"),
    "settings-group.html": ("topics/find-a-setting.md", "finding a setting"),
    "settings-people.html": ("topics/add-the-people-who-use-your-apps.md", "adding the people who use your apps"),
    "system-busy.html": ("topics/find-out-what-is-using-the-processor.md", "finding out what is using the processor"),
    "index.html": ("README.md#apps", "apps"),
    "apps-services.html": ("topics/add-a-background-service.md", "adding a background service"),
    "install-apps.html": ("topics/install-apps.md", "installing apps with Starboard"),
    "system-storage.html": ("topics/check-storage.md", "checking free space and what is using it"),
    "system-pool.html": ("basics/what-is-a-drive-pool.md", "the disk pool"),
    "system-disks.html": ("topics/check-disk-health.md", "checking your disks' health"),
    "system-network.html": ("topics/open-from-another-device.md", "opening Starboard from another device"),
    "settings-general-backup.html": ("topics/back-up-settings.md", "backups, logs and feedback"),
    "system-logs.html": ("topics/read-the-log.md", "reading the log and reporting a problem"),
    "system-cleanup.html": ("topics/remove-starboard.md", "removing what Starboard leaves behind"),
    "system-holding.html": ("topics/remove-starboard.md", "removing what Starboard leaves behind"),
    "settings-general.html": ("topics/organise-categories.md", "organising apps into categories"),
    "settings-general-appearance.html": ("topics/display-and-accessibility.md", "the display, colours and accessibility"),
    "settings-general-lists.html": ("topics/coming-up.md", "what Coming up and the lists show"),
    "settings.html": ("topics/change-or-remove-an-app.md", "changing or removing an app"),
    "settings-install.html": ("topics/change-your-install.md", "changing your install"),
    "settings-reelix.html": ("topics/change-reelix-settings.md", "changing Reelix's settings"),
    # Reelix's settings by job (DASH-779)
    "settings-indexers.html": ("topics/choose-sites-to-search.md", "choosing Reelix's indexers (sites to search)"),
    "settings-download-apps.html": ("topics/control-your-download-apps.md", "your download apps"),
    "settings-quality.html": ("topics/change-reelix-settings.md", "changing Reelix's settings"),
    "settings-folders.html": ("topics/change-reelix-settings.md", "changing Reelix's settings"),
    "settings-reelix-extras.html": ("topics/change-reelix-settings.md", "changing Reelix's settings"),
    "settings-media-extras.html": ("topics/find-a-setting.md", "finding a setting"),
    "settings-jellyfin.html": ("topics/choose-your-media-server.md", "your media server"),  # the active media server's tab (Jellyfin, Plex or Emby)
    "settings-audiobookshelf.html": ("README.md#jellyfin-and-audiobookshelf", "Jellyfin and Audiobookshelf"),
    "settings-tdarr.html": ("README.md#jellyfin-and-audiobookshelf", "Jellyfin and Audiobookshelf"),
    "settings-dispatcharr.html": ("topics/set-up-live-tv.md", "setting up Live TV"),
    "settings-bazarr.html": ("topics/change-reelix-settings.md#subtitles-for-reelix-and-bazarr", "subtitles for Reelix and Bazarr"),
    "settings-janitorr.html": ("topics/set-clean-up-rules.md", "setting clean-up rules"),
    "settings-kapowarr.html": ("topics/get-comics-with-kapowarr.md", "getting comics with Kapowarr"),
    "settings-general-alerts.html": ("topics/activate-alerts.md", "turning on alerts"),
    "settings-general-performance.html": ("topics/make-starboard-lighter.md", "making Starboard use less of your server"),
    "settings-security.html": ("topics/choose-who-can-open-starboard.md", "choosing who can open Starboard"),
    "settings-security-password.html": ("topics/change-your-password.md", "changing your password"),
    "settings-security-signin.html": ("topics/set-up-a-two-step-code.md", "setting up a two-step code"),
    "settings-security-keys.html": ("topics/use-starboards-api.md", "API keys for Starboard's API"),
    "settings-security-ai.html": ("topics/connect-an-ai-tool.md", "connecting an AI tool"),
    "settings-security-sessions.html": ("topics/sign-out-everywhere.md", "signing out everywhere"),
    "settings-downloads.html": ("topics/change-your-install.md", "your install and its VPN"),
    "settings-downloads-usenet.html": ("topics/choose-a-usenet-provider.md", "your Usenet provider"),
    "settings-downloads-hours.html": ("topics/set-download-hours.md", "setting download hours"),
    "settings-downloads-speed.html": ("topics/set-speed-limits.md", "setting speed limits"),
    "settings-downloads-qbittorrent.html": ("topics/control-your-download-apps.md", "changing your download apps' settings"),
    "settings-plugins.html": ("topics/add-a-plugin.md", "plug-ins"),
    "settings-radio.html": ("topics/follow-radio-shows.md", "following radio shows and where they come from"),
    "settings-radio-link.html": ("topics/follow-radio-shows.md#find-and-follow-a-show", "following a show"),
    "settings-radio-library.html": ("topics/follow-radio-shows.md#bring-in-shows-you-already-have", "shows you already have"),
    "settings-radio-logos.html": ("topics/add-a-plugin.md", "station logos"),
    "settings-plugins-catalogue.html": ("topics/add-a-plugin.md", "adding a plug-in"),
    "settings-plugin.html": ("topics/add-a-plugin.md", "a plug-in's settings"),
    "dashboard.html": ("topics/use-the-dashboard.md", "your dashboard"),
    "settings-updates.html": ("topics/update-starboard.md", "updating Starboard"),
    "settings-releases.html": ("topics/update-starboard.md", "updating Starboard"),
    "settings-logs.html": ("topics/read-the-log.md", "reading the log"),
    "settings-about.html": ("topics/how-lean-starboard-is.md", "how lean Starboard is"),
    "setup-guide.html": ("guides/set-up-your-dashboard.md", "setting up your dashboard"),
    "upgrade.html": ("topics/update-starboard.md", "updating Starboard"),
    "copy-settings.html": ("topics/copy-app-settings.md", "copying settings from one app to another"),
    "bring-in.html": ("topics/bring-in-media-you-already-have.md", "bringing in media you already have"),
    "settings-add-site.html": ("topics/choose-sites-to-search.md#add-a-site-step-by-step", "adding a site step by step"),
}


# Every page: (section key, level 1 index).
PAGES = {}
for key, _, _, items in MENU:
    for n, (_, _, pages) in enumerate(items):
        for page, _, _ in pages:
            PAGES.setdefault(page, (key, n))
# Pages with no tab of their own show the page they open from as current: the guides open from Settings,
# General, and Copy settings from Manage apps.
TAB_OF = {"upcoming.html": "upcoming-films.html",  # the all-apps page (linked from the dashboard) sits under Films (DASH-1027: Films and TV each have their own Coming up page)
          "setup-guide.html": "settings-general.html", "settings-plugin.html": "settings-plugins.html", "settings-tdarr.html": "settings-plugins.html", "settings-bazarr.html": "settings-reelix.html", "settings-janitorr.html": "settings.html", "upgrade.html": "settings-general.html", "copy-settings.html": "settings.html", "settings-group.html": "settings-home.html",
          # qBittorrent is a download app: its page opens from Download apps (DASH-779).
          "settings-downloads-qbittorrent.html": "settings-download-apps.html",
          # An item's page shows its Library tab as current.
          "library-film.html": "library-films.html", "library-tv-show.html": "library-tv.html", "library-artist.html": "library-music.html",
          "library-radio-show.html": "library-radio.html", "library-book.html": "library-books.html",
          "library-audiobook.html": "library-audiobooks.html",
          "bring-in.html": "library-films.html",
          "settings-add-site.html": "settings-indexers.html"}  # Add a site (DASH-936): opened from Indexers  # Bring in media (DASH-455): opened from Library and Still to set up
for page, parent in TAB_OF.items():
    PAGES[page] = PAGES[parent]


@functools.cache
def _registry():
    """The Settings registry (DASH-777): web/settings-registry.json, one static list that the home, its search and these breadcrumbs read."""
    with open(os.path.join(WEB, "settings-registry.json"), encoding="utf-8") as f:
        return json.load(f)


def breadcrumbs(page):
    """Settings / group / item on every Settings page; the group page's own name is put in by settings-home.js."""
    reg = _registry()
    groups = {g["id"]: g["title"] for g in reg["groups"]}
    if page == "settings-home.html":
        trail = [("Settings", "")]
    elif page == "settings-group.html":
        trail = [("Settings", "/settings-home.html"), ("Group", "")]
    else:
        gid, name = reg["pages"][page]
        trail = [("Settings", "/settings-home.html"), (groups[gid], f"/settings-group.html?group={gid}"), (name, "")]
    items = "".join(f'<li><a href="{href}">{label}</a></li>' if href else f'<li aria-current="page">{label}</li>' for label, href in trail)
    return f'<nav class="breadcrumbs crumbs" aria-label="Breadcrumb"><ol>{items}</ol></nav>'


def icon(name, size=18):
    icons = _icons()
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{icons[name]}</svg>')


def tab(href, label, icon_name, current):
    here = (' aria-current="page"' if current else "") + plugin_attr(href)
    return f'<a class="tabs__tab" href="/{href}"{here}>{label}</a>'


def search_form(id_, cls, form_id=""):
    form_id = f' id="{form_id}"' if form_id else ""
    return (f'<form class="{cls}"{form_id} action="/search.html" role="search">'
            f'<label class="visually-hidden" for="{id_}">Search films, series, music and books</label>'
            f'<input class="input" id="{id_}" name="q" type="search" placeholder="Search films, series, music and books">'
            f'<button type="submit" class="search-field__btn">{icon("search", 18)}<span class="visually-hidden">Search</span></button></form>')


# The Screen logo (DASH-73): a screen with four tiles and a star.
LOGO = ('<svg viewBox="0 0 32 32" width="{s}" height="{s}" aria-hidden="true" focusable="false">'
        '<path fill-rule="evenodd" fill="var(--color-logo-tile)" d="M1.5 6h26v19.5h-26z M3.8 8.3v14.9h21.4V8.3z"/>'
        '<path fill="var(--color-logo-tile)" d="M9.5 26.6h10v2.2h-10z"/>'
        '<path fill="var(--color-logo-tile)" d="M6.2 10.6h7.6v5.2H6.2z M15.2 10.6h7.6v5.2h-7.6z M6.2 17.4h7.6v3.9H6.2z M15.2 17.4h7.6v3.9h-7.6z"/>'
        '<path fill="var(--color-logo-star)" d="M25.2 0.2L26.8 4.9L31.8 5.0L27.8 8.0L29.3 12.8L25.2 10.0L21.1 12.8L22.6 8.0L18.6 5.0L23.6 4.9Z"/></svg>')


# Display and accessibility: one template for every page (DASH-601). shell() writes it; Sign in and Set up, which have
# no menus, carry the marker <!-- display-panel --> and the server puts the same template there (server.static_file).
DISPLAY_PANEL = '''<template id="display-panel">
  <form class="form-stack" data-display-form>
      <fieldset><legend>Theme</legend>
        <div class="segmented">
          <label><input type="radio" name="theme" value="system"><span>Match device</span></label>
          <label><input type="radio" name="theme" value="light"><span>Light</span></label>
          <label><input type="radio" name="theme" value="dark"><span>Dark</span></label>
          <label><input type="radio" name="theme" value="soft-dark"><span>Soft dark</span></label>
        </div>
      </fieldset>
      <fieldset><legend>Text size</legend>
        <div class="segmented">
          <label><input type="radio" name="text" value="100"><span>100%</span></label>
          <label><input type="radio" name="text" value="125"><span>125%</span></label>
          <label><input type="radio" name="text" value="150"><span>150%</span></label>
          <label><input type="radio" name="text" value="175"><span>175%</span></label>
        </div>
      </fieldset>
      <fieldset><legend>Reduce motion</legend>
        <div class="segmented">
          <label><input type="radio" name="motion" value="device"><span>Match device</span></label>
          <label><input type="radio" name="motion" value="on"><span>On</span></label>
          <label><input type="radio" name="motion" value="off"><span>Off</span></label>
        </div>
      </fieldset>
      <label class="switch" for="pref-contrast"><span>High contrast</span><input type="checkbox" role="switch" id="pref-contrast" name="contrast"></label>
      <label class="switch" for="pref-underline"><span>Underline links</span><input type="checkbox" role="switch" id="pref-underline" name="underline"></label>
      <label class="switch" for="pref-spacing"><span>Wider text spacing</span><input type="checkbox" role="switch" id="pref-spacing" name="spacing"></label>
      <fieldset><legend>Design</legend>
        <p class="hint">Applies to this browser only. Set the default for everyone in Settings, General, Appearance.</p>
        <div class="option-cards" data-design-options></div>
      </fieldset>
  </form>
</template>'''
DISPLAY_MARKER = "<!-- display-panel -->"


def side_group(k, label, ic, items, key, at, page_current):
    """One group of the side menu: <details name> so the browser keeps one open at a time; the current page's group starts open."""
    here = k == key
    links = "".join(
        f'<li{plugin_attr(pages[0][0])}><a class="side-nav__link" href="/{pages[0][0]}"{" aria-current=\"page\"" if here and n == at else ""}>'
        f'{icon(i2, 18)}<span class="side-nav__label">{l.replace("-", chr(0x2011))}</span></a></li>'
        for n, (l, i2, pages) in enumerate(items))
    count = sum(1 for _, _, pages in items if not plugin_attr(pages[0][0]))
    chev = icon("chevron-down", 16)
    return (f'<details class="side-nav__group" name="side-nav"{" open data-current" if here else ""}>'
            f'<summary><span class="side-nav__count" aria-hidden="true"></span><span class="side-nav__icon">{icon(ic, 20)}</span>'
            f'<span class="side-nav__label">{label}<span class="visually-hidden">, <span data-side-nav-pages>{count}</span> <span data-side-nav-unit>{"page" if count == 1 else "pages"}</span></span></span>'
            f'<span class="side-nav__chev" aria-hidden="true">{chev}</span></summary>'
            f'<ul class="side-nav__list">{links}</ul></details>')


def shell(current):
    page = current
    key, at = PAGES[current]
    help_path, help_about = HELP[current]
    current = TAB_OF.get(current, current)
    section = next(s for s in MENU if s[0] == key)
    level1 = section[3]

    groups = "\n    ".join(side_group(k, label, ic, items, key, at, current) for k, label, ic, items in MENU)
    level2 = ""
    label, _, pages = level1[at]
    if page in ("settings-home.html", "settings-group.html"):
        # Settings home and its group pages: a Level 2 strip of the eight groups (DASH-970). settings-home.js marks the open group.
        icons = {l: i for k, _, _, its in MENU if k == "settings" for l, i, _ in its}
        reg = _registry()
        links = [("settings-home.html", "All settings", "house")] + [(f"settings-group.html?group={g['id']}", g["title"], icons.get(g["title"], "settings")) for g in reg["groups"]]
        tabs = "\n      ".join(tab(h, l, ic, h == page) for h, l, ic in links)
        level2 = f'''
  <div class="site-header__tabs">
    <nav class="tabs tabs--links tabs--overflow" aria-label="Settings groups" data-settings-groups>
      <div class="tabs__list">
      {tabs}
      </div>
    </nav>
  </div>'''
    elif len(pages) > 1:
        tabs = "\n      ".join(tab(page, l, ic, page == current) for page, l, ic in pages)
        level2 = f'''
  <div class="site-header__tabs">
    <nav class="tabs tabs--links tabs--overflow" aria-label="{label}">
      <div class="tabs__list">
      {tabs}
      </div>
    </nav>
  </div>'''

    # The side menu (DASH-943, owner, 30 December 2026): every page, grouped by task, with Search at the top. On phones it is the
    # drawer from the Menu button. Header row 1: the server's name, then Help, Plug-in store, Feedback, Display and the person's
    # own settings (Display stays a button beside them, as an icon, so the row stays short).
    return f'''<a class="skip-link" href="#main">Skip to main content</a>
<nav class="side-nav" id="side-nav" aria-label="Side menu" data-side-nav data-fold-key="starboard.side-menu-folded">
  <div class="side-nav__top">
    <a class="side-nav__brand" href="/{HOME}">{LOGO.format(s=28)}<span class="side-nav__brand-name">Starboard</span></a>
    <button type="button" class="icon-btn side-nav__fold" data-side-nav-fold aria-expanded="true" aria-controls="side-nav" title="Fold the menu"><span class="i-fold">{icon("panel-left-close", 20)}</span><span class="i-unfold">{icon("panel-left-open", 20)}</span><span class="visually-hidden">Fold the menu</span></button>
  </div>
  {search_form("side-search-input", "side-nav__search search-field", "side-search")}
    {groups}
  <div class="side-nav__end">
    <button type="button" class="side-nav__tool" data-sign-out>{icon("log-out", 20)}<span class="side-nav__label">Sign out</span></button>
    <a class="side-nav__version" href="/settings-updates.html" data-version-link><span class="update-dot" data-update-available hidden aria-hidden="true"></span><span data-version-short></span></a>
  </div>
</nav>
<div class="side-nav__backdrop" data-side-nav-backdrop hidden></div>
<header class="site-header">
  <div class="site-header__bar">
    <button type="button" class="icon-btn phone-menu-button" data-side-nav-open aria-expanded="false" aria-controls="side-nav">{icon("menu", 20)}<span class="visually-hidden">Menu</span></button>
    <a class="site-header__brand" href="/{HOME}" aria-label="Starboard">{LOGO.format(s=28)}<span>Starboard</span></a>
    <span class="site-header__server" data-server-name hidden></span>
    <div class="site-header__actions">
      <a class="icon-btn" href="{HELP_BASE}{help_page(help_path)}" target="_blank" rel="noopener noreferrer" data-help-link>{icon("help-new-tab", 20)}<span class="label">Help</span><span class="visually-hidden"> with {help_about} (opens in a new tab)</span></a>
      <a class="icon-btn" href="/settings-plugins-catalogue.html">{icon("store", 20)}<span class="label">Plug-in store</span></a>
      <button type="button" class="icon-btn" data-feedback-open hidden>{icon("message-square-text", 20)}<span class="label">Feedback</span><span class="visually-hidden"> (send feedback)</span></button>
      <button type="button" class="icon-btn" data-display-toggle aria-haspopup="dialog" aria-expanded="false">{icon("sun", 20)}<span class="visually-hidden">Display</span></button>
      <a class="icon-btn" href="/settings-security-password.html" aria-label="Your settings" title="Your settings">{icon("circle-user-round", 22)}</a>
    </div>
  </div>{level2}
</header>
<!-- Display and accessibility: a slide-out (common.js builds it from this template when Display is pressed). -->
{DISPLAY_PANEL}
<div id="announcer" class="visually-hidden" aria-live="polite"></div>
{breadcrumbs(page) if key == "settings" else ""}'''


def block(page):
    """The whole shell of a page, between its markers."""
    return f"{START}\n{shell(page)}\n<!-- shell:end -->"


def fill(page, text):
    """A page's HTML with its shell filled in; pages with no markers, or not in the menu, come back as they are."""
    m = MARKERS.search(text)
    if not m or page not in PAGES or m.group(1).strip():
        return text
    return text[:m.start()] + block(page) + text[m.end():]
