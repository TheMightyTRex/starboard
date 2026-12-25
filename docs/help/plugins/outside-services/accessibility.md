# Uptime and status: Accessibility
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Starboard draws everything Uptime and status shows in Starboard: its settings, its Checks and Groups lists, buttons, cards and messages. It uses the same parts as the rest of Starboard. They follow your **Display** choices: text size, spacing, theme, **High contrast**, underlined links and reduced motion.

## What was checked

- **The plug-in tester:** accessibility passed, checking settings, cards and actions.
- **Its logo**, a heartbeat line across a circle, has the text description "Uptime and status logo" where it is shown without its name.
- **Its cards** say their status in words with an icon, never by colour alone. The Response times card gives each line's latest, lowest and highest in words; the line itself is hidden from screen readers. Nothing on a card interrupts a screen reader when it refreshes.
- **The status page** is made with the TRex Design System. It has a skip link, one main heading, a heading for each group, and a table for each group. Each table has a caption and the check's name as each row's header.

  Status chips use words, shape and colour. It follows the device's light or dark choice. It does not refresh by itself, so a screen reader keeps its place; it says when it was written.

  It was checked with axe (WCAG 2.2 AA), a keyboard walk and its reading order.

## Find out more

- [Accessibility in Starboard](../../accessibility/overview.md)
- [Problems](../outside-services/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
