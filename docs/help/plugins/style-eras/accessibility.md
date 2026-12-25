# Style eras: Accessibility
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Starboard checks every style in light and dark before it can be added, and Style eras was also checked in the browser.

## What was checked

- Text on every surface is at least 4.5 to 1, and edges, controls and the focus ring at least 3 to 1 (WCAG 2.2 AA).
- Buttons and fields stay 44 pixels high in every style, because a style cannot make them smaller.
- The focus ring shows in every style, in light and dark.
- Text at 175 percent does not scroll sideways.
- The styles add no movement. Reduced motion, high contrast and underlined links in **Display** always win.
- An automated check (axe) found no problems on a sample page in any of the 32 styles in light and dark.

## Not checked

A screen reader was not used on every style. Some retro styles use a monospace font or heavy frames, which some people find harder to read. To make text clearer, choose **Large and clear** in the Styles plug-in, or a larger text size.

## Bold styles and accessibility

Version 0.2 made the styles bolder on purpose, because they are for fun. The style changes; the rules do not. Where an authentic colour would fail the contrast rule, the style keeps the design and changes the text colour. For example, the orange on blue in the Amiga style is a lighter orange.

Decoration such as stripes, hatching and checkers sits behind or around words, never under them. Nothing flashes, and the gallery's few movements play once and stop. Reduced motion, high contrast and large text in **Display** always win.

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
