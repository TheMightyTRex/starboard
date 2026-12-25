# Audiobook server: Accessibility
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Starboard draws everything Audiobook server shows in Starboard with the same parts as the rest of Starboard. That covers its page, its card, the **Scan now** button, the **Address for your listening app** page and its messages. They follow your **Display** choices: text size, spacing, theme, **High contrast**, underlined links and reduced motion.

## What was checked

- **Its page, address page and card** were checked on 22 December 2026 with axe, the reading order and a keyboard walk with Tab. The check also covered where focus goes after **Scan now**, and the message a screen reader reads out.
- **Its logo**, headphones over an open book, has the text description "Audiobook server logo" where it is shown without its name. Beside its name, screen readers skip it, so the name is read once.
- **Its card** says its status in words with an icon, never by colour alone. Nothing on the card interrupts a screen reader when it refreshes.
- **Scan now** says what it did in a message that a screen reader reads out.

## Not checked

- **Your listening app** is made by others. How it reads out the catalogue is up to the app. Each book in the catalogue has its title, authors and, where known, narrators and a description in words. Each part is named, such as "Part 2 of 12".

## Find out more

- [Accessibility in Starboard](../../accessibility/overview.md)
- [Problems](../audiobook-server/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
