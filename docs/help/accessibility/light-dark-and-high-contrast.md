[Help centre](../README.md) · Accessibility · how-to
<!-- help: a11y / change -->

# Choose light, dark or high contrast

**Theme** sets Starboard's colours to light or dark, or to match your device. **High contrast** makes text,
borders and the focus outline stronger in either. Both are in **Display**, apply at once, and are kept in the
browser you use.

## Who it helps

- **Dark theme:** people who find a bright page tiring or glaring, people with light sensitivity or migraine, and
  anyone using Starboard in a dark room.
- **High contrast:** people with low vision or colour vision differences, and anyone in bright light or using a
  display with poor contrast.

## Steps

1. Select **Display**, the last button in the header. The **Display and accessibility** slide-out opens.
2. Under **Theme**, choose one:
   - **Light** (the default), **Dark** and **Soft dark** stay as they are, whatever the device does. Soft dark is a gentler dark page for people who find near-black and bright white text harsh; it has blue-grey surfaces and soft white text.
   - **Match device** follows the light or dark setting of your phone or computer, and changes when it does.
3. To make everything stronger, turn on **High contrast**. Turn it off to go back.
4. Select **Done**, or press Escape.

![The Display and accessibility slide-out, with Theme (step 2) and High contrast (step 3) outlined](../images/a11y-panel-theme.png)

The same choices are in **Settings**, then **Display and alerts**, then **Appearance**, under **Accessibility**. **Reset** in
Display puts every choice back to its default.

## Light and dark

Both themes meet the WCAG 2.2 AA contrast levels. Text has at least 4.5 to 1, and the edges of controls
and the focus outline at least 3 to 1. They are checked for every colour pair in the design system.

![The Apps page with example data in the Light theme: dark text on a pale page](../images/a11y-theme-light.png)

![The same Apps page in the Dark theme: light text on a dark blue page](../images/a11y-theme-dark.png)

## What high contrast changes

- Text is near-black on white, or white on black in the dark theme. Secondary text is darker or lighter to match.
- Every card, field and button gets a solid black or white border, and shadows are taken away.
- The focus outline turns magenta in the light theme and yellow in the dark theme.
- Charts change to stronger colours, and states keep their words and icons.
- Styles from plug-ins are set aside while it is active. The accent colour stays, in a stronger shade.

![The Apps page with High contrast turned on in the Light theme: near-black text, black borders round every card and button, and no shadows](../images/a11y-contrast-light.png)

![The Apps page with High contrast turned on in the Dark theme: white text and white borders on black](../images/a11y-contrast-dark.png)

## Styles and colours for everyone

- **Styles from plug-ins:** a style changes Starboard's colours and shape. Starboard checks every style for
  contrast in light and dark before it can be chosen. Read
  [Choose a style from a plug-in](../topics/display-and-accessibility.md#choose-a-style-from-a-plug-in).
- **Accent colour:** Starboard's own style is Mica, with a Blue accent. Another accent (Teal, Dusk, Lime, Rose,
  Amber or Graphite) can be chosen for everyone on the server, in **Settings**, then **Display and alerts**, then **Appearance**.
  Dusk, Lime, Rose and Amber also tint the page and its cards in light and dark; high contrast keeps white or black.
  Every one of them passes the same contrast checks, in light, dark and high contrast.

## Things to note

- Theme and high contrast are kept in this browser only. Each phone, computer and browser has its own.
- With Windows' own contrast themes (forced colours), Starboard leaves the colours to Windows and keeps the focus
  outline visible.
- Pictures, such as covers, keep their own colours in every theme.

## Find out more

- [Accessibility in Starboard](overview.md)
- [Change text size, theme and other display settings](../topics/display-and-accessibility.md)
- [Underline links](underline-links.md)
- [Latest test results](latest-test-results.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
