# Picture shrinker: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Picture shrinker's settings are on its page in Settings: go to **Settings**, then **Keep it healthy**, then **Picture shrinker**. Starboard draws them and keeps them; secrets are never shown again once saved.

## Settings

| Setting | What it does | Default |
|---|---|---|
| **Space saved** | A page of its own: how much space it has saved, how many pictures it has shrunk and when it runs next, then a table of each run with what started it, how many pictures were shrunk, left as they were or could not be read, and how it ended. Pictures it could not read are listed under **Could not read**, with the reason. You can read it, but not change it. | None |
| **Saved by type** | A page of its own: the space each type of picture has saved, such as posters, backdrops and photos of cast and crew, with how many were shrunk, their size before and their size now, then all types together. The figures are kept after each run, so the page opens at once. Pictures shrunk before version 1.2.2 were not counted by type and share one row. Before anything is shrunk, it says what to do first. You can read it, but not change it. | None |
| **When to shrink** | Every day, week or month, at a time. It works at the lowest priority, so a time when the server is quiet is best. In a month without the date you chose, such as the 31st in April, it runs on the last day. | Every week on Sunday at 03:30 |
| **Sizes and quality** | One choice for every size and the quality. **Balanced**: posters up to 900 pixels tall, backdrops up to 1920 wide, quality 85, sharp on a 1080p display. **Gentle**: larger pictures and quality 92, so less is saved. **Maximum saving**: smaller pictures and quality 75, a little softer on a large display. **Custom**: you set each number yourself in **Custom sizes and quality**. Updating from an earlier version chooses Custom for you, so nothing changes until you pick another. | Balanced |
| **Posters no taller than** | In **Custom sizes and quality**, used only when **Sizes and quality** is Custom. A poster taller than this is shrunk to this height. 900 pixels is sharp on a television. A number from 300 to 3,000 pixels. | 900 pixels |
| **Photos of people no wider than** | In **Custom sizes and quality**, used only when **Sizes and quality** is Custom. A photo of a cast or crew member wider than this is shrunk to this width. A number from 100 to 2,000 pixels. | 400 pixels |
| **Original pictures** | **Keep a backup copy of each original**, or **Shrink without a backup**. Nothing is shrunk until you choose. With a backup, each original is copied once to the plug-in's own folder before its first shrink, so **Restore original pictures** can put it back. With no backup, **Start again** has Jellyfin download the pictures again instead. | None: you choose, after you add it and after the update to 1.2.0 |
| **Shrink all picture types** | In **What to shrink**. Shrinks every type of picture in one setting. Turn it off to choose types one by one with the ticks under it. | Turned on |
| **Posters**, **Photos of cast and crew**, **Backdrops**, **Thumbnails**, **Logos**, **Banners**, **Disc art**, **Clear art** | In **What to shrink**. Each type, used when **Shrink all picture types** is off. | All turned on |
| **Backdrops no wider than**, **Thumbnails no wider than**, **Logos no wider than**, **Banners no wider than**, **Disc art no wider than** and **Clear art no wider than** | In **Custom sizes and quality**, used only when **Sizes and quality** is Custom. A picture of that type wider than this is shrunk to this width. 1920 pixels for backdrops is sharp on a 1080p television or display and a little softer full-page on a 4K one. Backdrops and thumbnails from 640 and 480 to 3,840 pixels; logos and clear art from 300 to 2,000; banners from 300 to 3,000; disc art from 200 to 2,000. | 1920, 1280, 800, 1000, 500 and 800 pixels |
| **Quality** | In **Custom sizes and quality**, used only when **Sizes and quality** is Custom. For JPEG and WebP pictures, a number from 50 to 100. 85 keeps them sharp; lower saves more space. PNG pictures stay lossless. | 85 |
| **Shrink new pictures in quiet hours** | Each hour of quiet hours, shrinks the posters and photos Jellyfin saved since the last pass, so they never build up. Turned on or turned off. | Turned off |

## Buttons

These are on Picture shrinker's page.

- **Shrink now** starts a run straight away, at the lowest priority. If a run is already going, it says "Already shrinking". The card and the **Space saved** page say how far it has gone. **Run now** in **System**, then **Jobs**, does the same.
- **Stop shrinking** stops the run after the picture it is on. The next run carries on where it stopped.
- **Restore original pictures** puts every original from the backup back in Jellyfin. The backup is kept.
- **Delete backup** removes the backup for good, after asking you.
- **Start again: the pictures it shrinks** deletes the backup and the records. It moves each picture of every type it shrinks aside and has Jellyfin download it again at full size. It puts a picture back if Jellyfin cannot download it again within a day.
- **Start again: every picture** deletes the backup and the records and has Jellyfin replace every picture, backdrops and logos included. It downloads much more and can take many hours.

## Things to note

- A change to the sizes is used from the next run; you do not need to turn it off first. A smaller number saves more space. A picture already shrunk is not made larger again if you choose a larger number.
- A run stops itself after 115 minutes, and the next one carries on. Pictures already shrunk are only opened, never written again.
- It shrinks every type of picture Jellyfin saves, unless you leave a type out in **What to shrink**.
- **System**, then **Jobs**, shows when it runs next.
- The pictures it shrank stay shrunk when you remove it. Choose **Restore original pictures** or **Start again** first to have them full size again.
- Settings are kept when you update or turn it off, and when you remove it they stay in its folder.

## Find out more

- [Install](../picture-shrinker/install.md)
- [Dashboard card](../picture-shrinker/dashboard-card.md)
- [Problems](../picture-shrinker/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
