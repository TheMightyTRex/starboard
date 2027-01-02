[Help centre](../README.md) · Your server · how-to
<!-- help: use / server -->

# Make Starboard use less of your server

Starboard is built to be light, but some of its features do work in the background. On the Performance page, choose a
preset, or turn each piece of work on or off one by one.

## Steps

1. Go to **Settings**, then **Keep it healthy**, then **Performance**.
2. Under **Preset**, choose one. The change applies at once.
   - **Small server:** for a small or busy server. No history, no watching, no card numbers, no posters, no hourly
     Jellyfin or Audiobookshelf jobs, and slower pages.
   - **Balanced:** the default. History every 5 minutes, card numbers, posters and normal page updates.
   - **Everything:** everything on and as fresh as it goes, including watching every 5 minutes with a weekly
     summary.
   - **Custom:** your own choices. Changing any single item yourself makes the preset **Custom**.

   ![Settings, Keep it healthy, Performance, with the presets Small server and Balanced (step 2) outlined, with example data](../images/make-starboard-lighter-1-preset.png)

3. Optional: to change single items, turn on **More settings**. Then change any item under
   **Background work** or **While a page is open**. Each one applies at once.

   ![Settings, Keep it healthy, Performance, with the Background work tab (step 3) outlined, with example data](../images/make-starboard-lighter-2-background.png)

With **More settings** active, **Starboard now** also shows Starboard's own **Memory**, its **Processor** use
and what is **Running**.

![Settings, Keep it healthy, Performance, Starboard now, showing the memory, processor and what is running, with example data](../images/make-starboard-lighter-3-now.png)

## Keep pictures on this server

Starboard saves each poster, cover and logo on your server the first time a page shows it. Pages then fill quickly, your
browser keeps each picture for a month, and no image site is asked again. This is on by default, and the pictures use
a few megabytes on the disk. Memory and processor use stay the same.

1. Go to **Settings**, then **Keep it healthy**, then **Performance**, then **Pictures**.
2. Under **Keeping pictures**, choose **Most space the pictures may use**: 50 MB, 100 MB, 250 MB (the default), 500 MB,
   1 GB or 2 GB. When the limit is reached, the oldest pictures are removed first.
3. To stop saving pictures, turn off **Keep pictures on this server**. Each picture is then fetched again whenever a page
   needs it, and nothing new is written to the disk.

If a picture does not arrive at once because an image site is busy, the page asks again twice before it shows the
plain tile. To remove every saved picture, use **Clear the picture cache** on the same page.

## Remove drop shadows

Drop shadows cost a little processor on every scroll, so removing them helps small and older computers. In **Display**, turn on **Remove drop shadows**: cards, covers, menus and slide-outs keep their borders and lose
their shadows. The set-up asks about it too, and a Reelix Lite install starts with the shadows removed. Read
[Remove drop shadows](display-and-accessibility.md#remove-drop-shadows).

## What each item costs

Each item on the page says what it costs, measured on a home server. In short:

### Background work

This runs with no page open.

- **System history:** readings for the charts on System, Overview. Under 0.01% of the processor and up to 1.5 MB
  of memory.
- **Watching and alerts:** checks your apps and sends alerts. About 0.02 seconds of processor per check, and
  under 1 MB of memory. Read [Turn on alerts](activate-alerts.md).
- **Download hours check:** every minute or every 5 minutes, only while download hours are in use. Every 5
  minutes uses a fifth of the requests. Read [Set download hours](set-download-hours.md).
- **Keep applying imported history:** up to 40 MB more memory for about 20 seconds an hour.
- **Jellyfin user defaults:** two small requests per Jellyfin user an hour.
- **Keep applying listening progress:** one reading of Audiobookshelf an hour, under a second of processor.
- **Work out what uses the space:** reads every file name in your folders. A few minutes for a large disk, so
  it runs only when you choose. Read [Check free space and what is using it](check-storage.md#sort-the-space-by-type).
- **Daily record of used space:** one size check a day. Nothing noticeable.
- **Posters on Coming up and the Library:** a small download per new poster, kept on the server (read
  [Keep pictures on this server](#keep-pictures-on-this-server)). When it is
  inactive, Coming up shows each app's icon and the Library shows titles on plain tiles.

### While a page is open

This runs only while the page is open and in view. A hidden tab asks for nothing.

- **Downloads page updates:** how often Downloads asks your download apps, or **Only when I press Check
  again**.
- **Storage page updates:** how often Storage checks each folder's size.
- **Monitor page readings:** every 2, 5 or 10 seconds.
- **Numbers on app cards:** such as 3 in the queue, on Apps. One small request per app when Apps opens.

## Things to note

- Features you chose for what they do, such as Live TV and download hours, stay as they are when you choose a
  preset. A preset changes only how often and how much.
- Starboard uses about 15 MB of memory while it is idle, and about 30 MB with typical use (measured on 0.45.0, 14 December 2026). Read
  [What you need to run Starboard](what-you-need.md#starboard-on-its-own).
- To find out what the rest of your server is doing, read [Find out what each app is using](monitor-apps.md).

## Find out more

- [Find out what each app is using](monitor-apps.md)
- [Turn on alerts](activate-alerts.md)
- [What you need to run Starboard](what-you-need.md)
- [What a home server is](../basics/what-is-a-home-server.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
