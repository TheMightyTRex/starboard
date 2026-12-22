# AudioBookBay (cached): Accessibility
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Starboard draws everything this plug-in shows: its settings, buttons, card and messages, and its Discover page, with the same parts as the rest of Starboard. They follow your **Display** choices: text size, spacing, theme, **High contrast**, underlined links and reduced motion.

## What was checked

- **The plug-in tester:** accessibility passed, checking settings, the card and the actions. Starboard runs it before the plug-in is added, every time.
- **Its Discover page** is Starboard's own page. Its search box has a label, its views are a group of radio buttons that work with the arrow keys, each result is a list item with a heading, **Add** names the book it adds, and a message after Add or a search is spoken by a screen reader without moving your place. After you open a category, or turn a page, focus goes to the heading of the new list.
- **Its logo,** a pair of headphones, has the text description "AudioBookBay (cached) logo" where it is shown without its name. Beside its name, screen readers skip it, so the name is read once.
- **Its card** says its status in words with an icon, never by colour alone. Nothing on the card interrupts a screen reader when it refreshes.
- **Covers** are pictures with no description, because the title and author beside each one say the same thing.
- **Starboard's own parts** are checked with axe, a keyboard walk and the reading order in each Starboard release. Read [How Starboard is tested](../../accessibility/overview.md).

## Find out more

- [Accessibility in Starboard](../../accessibility/overview.md)
- [Problems](../audiobookbay/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
