# Style eras: Problems
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Find what is wrong with Style eras, then follow the numbered answer.

```flow
title: Find your answer
start: A style is not showing as it should
q: What does its page say?
  Not active -> 1
  Needs an update -> 2
  Active -> q2
q2: What happens?
  No Style in Display -> 3
  The style changes nothing -> 4
  Another device has no style -> 5
1: Turn it on #turn-it-on
2: Update it or update Starboard #update-it-or-update-starboard
3: Open Display again #open-display-again
4: Check High contrast #check-high-contrast
5: Choose it in each browser #choose-it-in-each-browser
```

## Turn it on

1. Go to **Settings**, then **Display and alerts**, then **Style eras**.
2. Select **Turn on**. Its state changes to **Active**.
3. Select **Display** in the header and choose a style under **Style**.

## Update it or update Starboard

Style eras needs plug-in API 1.14 or later. Update Starboard, then select **Update** on its page.

## Open Display again

Close **Display** and open it again. Styles show there only while a plug-in with styles is active.

## Check High contrast

**High contrast** in **Display** always wins over a style. Turn it off to use the style.

## Choose it in each browser

Your choice of style is kept in the browser you use. Choose it again on each phone, computer and browser.

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
