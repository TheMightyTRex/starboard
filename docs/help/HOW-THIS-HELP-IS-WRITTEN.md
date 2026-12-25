# How this help is written

Starboard's help follows the shared guides in the design system, which Starboard uses:

- [Help writing guide](https://github.com/TheMightyTRex/design-system/blob/main/docs/HELP-WRITING.md): the three
  tiers (topics, guides and the basics) and the layout of each. It also has the rules for help and screenshots, and how
  to get an AI to write instructions.
- [Screenshots in help](https://github.com/TheMightyTRex/design-system/blob/main/docs/SCREENSHOTS.md): when a
  screenshot earns its place, and made-up data only. It shows the red outline, curved arrow and step-number mark-up,
  and has a short version to give an AI tool. Mark screenshots up with the design system's `tools/annotate.js`.

  Make them from a
  preview with example data (`tools/screenshots.sh`), and keep them in `docs/help/images`.
- [Content design guide](https://github.com/TheMightyTRex/design-system/blob/main/docs/CONTENT-DESIGN.md): voice,
  words and punctuation for everything on screen and in the help. For example, you turn on and turn off
  settings, and never use the words for a light switch.

## Only in Starboard

- **Folders:** `topics/` (tier 1), `guides/` (tier 2) and `basics/` (tier 3). Every article is listed in the
  [help centre home](README.md), and the footer of every Starboard page links to it.
- **The first line** of every article is `[Help centre](../README.md) · <Area>`, followed by the kind for a topic
  (how-to, reference or troubleshooting).
- **The second line** says where the article is listed in the help centre's side menu:
  `<!-- help: <area> / <group> -->`, such as `<!-- help: fix / apps -->`. The areas are the design system's six, beside Home
  (`start`, `use`, `plugins`, `a11y`, `fix`, `dev`). The groups are in `help-centre.json`, and a new group goes there
  first. The journey, the newest thing and the problem solver on the help centre's home page are there too.
- **Flow chart first:** every troubleshooting topic starts with a flow chart in a `flow` block, straight after its
  opening sentences. Each numbered answer is a section of its own, named on the chart's line with `#its-id`.

  Guides show their steps as a flow chart too (a `flow` block, or the Mermaid flowcharts they already have). The
  format is in the design system's
  [help writing guide, section 11.4](https://github.com/TheMightyTRex/design-system/blob/main/docs/HELP-WRITING.md#114-flow-charts).
  New Fix a problem articles go in the problem solver in `help-centre.json`.
- **The help centre's pages** at https://themightytrex.github.io/starboard/help/ come from these files, which
  the design system's help centre builder (`tools/help_centre`) builds. We publish them when a change reaches main.
  Each article is its own page, and the app's Help buttons open them (`starboard/shell.py`).
- **Made-up examples:** use `192.168.1.20` or `192.168.1.21` for addresses, and `starboard-pi` for a Raspberry Pi.
  Use names such as Sam and Alex. `tools/check-private.sh` allows exactly these, and refuses any other home
  network address.
- **Screenshots: at least 3 in every topic** (tier one). Make them from the example server with made-up data, and mark them
  up to the design system's screenshot rules. Retake them whenever the page or the help changes.
  `python3 tools/check-help.py --list-screenshots` lists the topics that still have fewer.
- **Check before committing:** `python3 tools/check-help.py` checks every link, the layout of each tier and the
  writing rules that a machine can check. It also runs `tools/check-help-links.py`. That checks that every link
  into the help, from the articles, the release notes, the pages and the code, reaches a heading that exists.
- **Link to the exact heading:** an article may mention another task or page that has its own article or
  heading. Link straight to it, such as `set-download-hours.md#before-you-begin`. An anchor is the heading in
  lower case, with punctuation left out and spaces as hyphens.

  Keep headings stable, because release notes link
  to them. If you must change one, update its links in `CHANGELOG.md` and `docs/releases`.

## The footer on every page

Every page ends with the same footer: download only what you have the right to. The README has it too.

Do not write it by hand. Run `python3 tools/help_footer.py` after you add or change a page. It adds or refreshes the footer
between its two markers.

`tools/check-help.py` fails when a page has no footer or an old one. The wording follows the
installer's Usenet note, widened to every download app. Change it in `tools/help_footer.py` only.

## The plug-ins' pages

`docs/help/plugins/` is a copy of the help in the [starboard-plugins](https://github.com/TheMightyTRex/starboard-plugins)
repository, where it is written (DASH-426). It holds every plug-in's README, its seven pages, and the catalogue.

Change them there, then run `python3 tools/sync-plugin-help.py <starboard-plugins checkout>`. That also copies the plug-in groups
into `help-centre.json`. `tools/check-help.py` checks the copy. With `STARBOARD_PLUGINS` set to a checkout, it also
checks that the copy matches.
