[Help centre](../README.md) · The basics
<!-- help: start / before -->

# What Starboard is

Starboard is a dashboard for a home media server. It is one place that shows all your media apps, whether each one is
working, and what they are doing.

Think of it as the front desk of a hotel. Behind it, many rooms are busy. But
you only need to visit the desk to find out what is going on and to ask for something.

## The problem it solves

A home media server runs several apps. One finds what you want, another downloads it, and another plays it on your
television. Each app has its own address and its own settings. Starboard installs them, sets them up and puts them
all in one place, behind one password.

## What you can do with it

- **Start from your dashboard.** The **Dashboard** shows cards for your apps, downloads and server. Read
  [Use and change the dashboard](../topics/use-the-dashboard.md).
- **Every app at a glance.** The **Apps** page shows each app, and whether it is responding.
- **Search once.** **Search** finds films, series, music and books, and adds what you choose. Read
  [Search for and add films, series, music and books](../topics/search-and-add.md).
- **Follow downloads.** **Downloads**, **Queue** lists what is downloading, and can pause and resume it.
- **What is coming up.** **Find more**, **Coming up** lists new episodes, films and albums due soon.
- **Check the server.** **Your server** shows free space, disk health, what each app is using and the log.
- **Get alerts.** Starboard can send you a message when an app stops answering or a disk gets full.

For the full list, read [Everything Starboard does](../topics/everything-starboard-does.md).

If these app names are new to you, read [The apps Starboard works with](the-apps.md).

## Find your way around

Starboard has a side menu, a header and, on some pages, a row of tabs:

1. **The side menu**, beside every page on a computer, holds every page. **Search** is at the top. The pages are
   grouped by task, and one group is open at a time. The group of the page you are on is open when the page loads.
   The groups are **Home**, **Your media**, **Find more**, **Downloads**, **Your server** and **Settings**. Each
   group's heading has a round dot with the number of pages in it. The dot is filled when the group is open. The
   page you are on has a dot before its name, and its name is bold. A button at the top folds the menu to icons
   only. Starboard keeps your choice in this browser. When it is folded, a name shows beside an icon on hover and on
   keyboard focus. At the foot are **Sign out** and the version.
2. **The header** starts with your server's name, if you gave it one in **Settings**. At its end are **Help**,
   **Plug-in store**, **Feedback** (when it is turned on), **Display** and **Your settings**. **Your settings** opens
   the page where you change your password.
3. **The tabs**, in a second row of the header, are a page's own tabs, such as **My library**, **Collections** and
   **Series**. Only pages with tabs have them.

In this help, a place is written as its path. **Settings**, then **Watch and listen**, then **Media server** means the
Settings group, its Apps page, then the Jellyfin tab.

On a phone, select the menu button in the header. It opens the same side menu as a drawer, with **Search** at the top.
Escape or a press outside the drawer closes it.

**Your media** and a few other places say they come with Reelix. They fill in once Starboard reads Reelix.

## Light on your server

Starboard is built for smaller servers, such as a Raspberry Pi or an old laptop. It uses about 15 MB of memory on its own while it is idle. With typical use that grows to about 30 MB (measured on 0.45.0, 14 December 2026).
It uses little of the processor, so your server's power goes to your apps.

**Settings**, then **Keep it healthy**, then **Performance**, shows what Starboard uses. You can turn off each piece of background
work there. Read [Make Starboard use less of your server](../topics/make-starboard-lighter.md).

## Safe by default

Starboard asks before it is given any access to your computer, and every kind of access is optional. One
password protects it. Your API keys stay on the server and are never sent to your browser.

By default, only phones and computers on your home network can open it. To use it away from home, read
[Use Starboard away from home safely](../guides/use-starboard-away-from-home.md).

## What this means for Starboard

Starboard does not replace your media apps. It sits in front of them and talks to each one through its API. If
you do not have any media apps yet, Starboard can install them: read
[Install apps with Starboard](../topics/install-apps.md).

## Find out more

- [What a home server is](what-is-a-home-server.md)
- [The apps Starboard works with](the-apps.md)
- [What you need to run Starboard](../topics/what-you-need.md)
- [Install Starboard on a Linux computer](../guides/install-on-a-linux-computer.md)
- [Build a media server from nothing](../guides/build-a-media-server-from-nothing.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
