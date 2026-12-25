# Create your own TV channel: Accessibility
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Starboard draws the one page the plug-in has there, **Studio**, with the link that opens the studio. It uses the same parts as the rest of Starboard and follows your **Display** choices. The studio is the plug-in's own page, made for a computer, and it keeps to the same rules. Its **Display preferences** set the theme, **High contrast**, text size up to 175%, spacing, motion and shadows, and are kept in this browser.

## What was checked

- **The plug-in tester:** accessibility passed, checking settings, cards and actions. Starboard runs it before the plug-in is added, every time.
- **The studio** with axe (WCAG 2.2 AA), on every view, at 1280 and 1024 pixels wide. This was in light, dark, high contrast light, high contrast dark and forced colours.

  Also the reading order, a Tab walk, where focus goes after each change, and what a screen reader is told after each. Every control was checked for a name that holds its shown words, and for a height of at least 44 pixels.
- **A change saves in place.** Focus stays on what you changed and a status line, read out once, says what was saved, such as "Size: saved". A value out of range or a name left empty is an alert in words, with the field marked as invalid and focus on it.
- **After you choose a page,** focus goes to its heading and the browser's title names the page. **Tab** reaches the areas, the list of channels and each channel's sections. **Enter** or **Space** opens and closes the tree of channels.
- **The guide** is a real table for each channel. It has column headings, and the time is each row's heading, so a screen reader names each programme by its time.
- **Coming-up trailers for viewers who cannot read the picture** (0.7.0): with **Audio description on coming-up trailers** turned on, a voice says each coming-up trailer's words. It also says the title, channel, day and time. It is not active unless you turn it on. [Audio description on coming-up trailers](../tv-station/settings.md#studio) says what is said.
- **New or Repeat** is in words, in the guide, on the card and on the television, never by colour alone. Each channel's colour has its name beside it: colour is never the only sign.
- **Its logo**, a television with an aerial, has the text description "Create your own TV channel logo" where it is shown without its name.

## Managing channels

- **The list of channels** is an ordered list named "Channels in order". Each row has **Move up** and **Move down**, each named for its channel, so the order never needs dragging (WCAG 2.2, 2.5.7). Dragging the handle is a third way.

  After a move, focus stays on the same button of the moved row. A line says where the channel is now and what its number is. A move that cannot go further says so.
- **On air** is a switch in each row, named for its channel. Turning it on or off is said in words and focus stays on the switch. An off channel says "off air" in its row's text, not only by being muted.
- **A search box and a filter** appear from nine channels. While one is on, the move buttons are off and a line says why.
- **Add a channel and Remove** are dialogs. Focus moves into the dialog, stays inside it, and goes back to the button that opened it when you press **Escape** or close it. An empty name or a number another channel has is an alert in words, with focus on the field. **Remove** names the channel on its main button and says it cannot be undone.
- **The ten colours** are radio buttons in a group, each with its swatch and its name. The swatch keeps its colour in forced colours.
- **The channel's own logo** is a file picker with the file's name and size beside it. A logo that is not a PNG is refused in an alert in words.
- **What it shows** is the same kind of list as the channels, with **Remove**, named for each source, and **Undo** in a status notice. A source Jellyfin no longer has says so in words in a chip.
- **The library picker** is a slide-out that holds focus, closes with **Escape** or **Cancel**, and gives focus back to **Choose from your library**. The kinds are pressed buttons. Each item is a tick box named by its title and described by what it is.

  The count of what is shown and ticked is read out as it changes. What the channel has already says **Already shown** and cannot be ticked.

## Adding a pack from a zip

- **The file picker** shows the file's name and size. **Upload and check** waits for a file.
- **The check** is a real table with a caption and column headings. Each row says **Passed**, **Warning** or **Problem** in words with its own mark, never by colour alone, and says what to do. A pack that fails is an alert and changes nothing; one that passes is a status notice. Focus goes to the check's heading.
- **Replacing a pack** in use asks first, in a dialog that names the pack.
- **The downloads** are links named for what they are, such as "Download The template (template.zip)".

## The schedule and the breaks

- **Nothing needs dragging** (WCAG 2.2, 2.5.7). Each programme in the week grid has **Move 15 minutes earlier** and **Move 15 minutes later**. It also has **Move to** a day and time, and **Pick it up, then choose a time**.
- **Every step is said** in a status line, and a refusal is an alert. Focus goes to the programme after each move.
- **The break grids** are lists and groups, not a grid role. Each column is a group named by its heading, with an ordered list of its items. Pick an item up with Space or Enter, move it with the arrow keys, then drop it with Space or Enter, or cancel with Escape.

  The buttons **Add to**, **Move up**, **Move down**, **Move to** and **Remove** do the same. After a move, focus is on the same button at the item's new place.
- **The studio is made for a computer.** On a phone or a narrow window, it says so in one notice and stays out of the way. Targets are at least 44 by 44 pixels, focus is a clear outline in every theme, and nothing depends on colour. Motion is left out when your device asks or when you choose **Keep still**.

## On the television

- **Contrast on any picture.** Words on the television have a dark outline. The dark box behind the logo puts a dark box behind the corner logo, the clock and the labels. It is on unless you change it.

  Coming up next cards darken their picture to a third of its brightness. White words on them then have at least 7 to 1 contrast, whatever the picture.
- **The font** is Atkinson Hyperlegible Next, made to be clear to people with low vision, as in Starboard.
- **Inside the safe area** keeps the corner logo and the title bars in the picture on every television.
- **Branding:** words drawn on a pack's backgrounds have the same dark outline. Choose backgrounds that are dark where the words go, or set the text colour in `pack.json`; the placement guides show the title safe area. The example pack's words are white and amber on dark navy, at least 7 to 1.
- **Not carried through yet:** audio description tracks and subtitles. A channel plays the programme's default sound track. These are planned for a later version.

## Find out more

- [Accessibility in Starboard](../../accessibility/overview.md)
- [Problems](../tv-station/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
