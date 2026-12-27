[Help centre](../README.md) · Before you install · reference
<!-- help: start / before -->

# What you need to run Starboard

Starboard runs on four Linux systems, each in the version named here or any later one. Starboard itself is small, so what your computer needs depends on the media apps you run beside it. The figures here are for a whole
media server with the default install: Starboard, Reelix Lite, Jellyfin, Audiobookshelf and the download apps.

## The four systems

| System | Best for | Minimum | Recommended | Start here |
|---|---|---|---|---|
| **Linux Mint 22.3 (recommended)** | A computer with a screen: the set-up opens in its browser | 2 cores, 4 GB of memory, 40 GB for the system | 4 cores, 8 GB, an SSD of 120 GB or more | [Start Starboard on Linux Mint](start-on-linux-mint.md) |
| Debian 13 | A server with no screen, or an older or smaller computer | 2 cores, 2 GB, 20 GB | 4 cores, 4 GB or more, an SSD of 64 GB or more | [Start Starboard on Debian](start-on-debian.md) |
| Ubuntu Server 26.04 LTS | A server with no screen, with 5 years of updates | 2 cores, 3 GB, 20 GB | 4 cores, 8 GB, an SSD of 64 GB or more | [Start Starboard on Ubuntu Server](start-on-ubuntu-server.md) |
| Raspberry Pi OS (64-bit), Trixie | A small, quiet server on a Raspberry Pi | Raspberry Pi 4 with 4 GB, a 32 GB card | Raspberry Pi 5 with 8 GB, starting from an SSD | [Start Starboard on Raspberry Pi OS](start-on-raspberry-pi-os.md) |

Every system needs a 64-bit processor. Keep your media on a separate disk of 1 TB or more. To convert video for
phones and browsers, choose an Intel processor from 2018 or later, which has video hardware (Quick Sync).

Downloads:

- Linux Mint: [linuxmint.com](https://linuxmint.com/download.php), the Cinnamon Edition
- Debian: [debian.org](https://www.debian.org/download), the netinst file for 64-bit PC
- Ubuntu Server: [ubuntu.com](https://ubuntu.com/download/server)
- Raspberry Pi OS: [Raspberry Pi Imager](https://www.raspberrypi.com/software/)

## Starboard on its own

These are measured, with 20 apps added and every page opened in a browser.

![free -h on the server, with the memory outlined, and df -h with the media disk's free space](../images/what-you-need-1-memory.png)

| | Starboard needs | Measured |
|---|---|---|
| Memory | 32 MB | About 15 MB when idle on its own and about 30 MB with typical use (Starboard 0.45.0, 15 December 2026), and 37 MB at its busiest (an earlier version, every page open). Read [How lean Starboard is](how-lean-starboard-is.md). It ran without problems when Docker limited it to 24 MB. The compose files cap it at 512 MB, for room to read a large watch history. |
| Processor | Any | 2 seconds of processor time to open every page once. Close to nothing when nobody has it open. |
| Disk space | 150 MB | The image is 117 MB. Settings, logs and history add about 3 MB. |
| Download | 30 MB | 29 MB for 64-bit computers and 64-bit Raspberry Pi systems, 21 MB for 32-bit Raspberry Pi systems. |
| System | One of **The four systems** | Tested on clean copies of each, and on 64-bit ARM with 1 GB and with 512 MB of memory. |

Docker itself adds about 60 to 100 MB of memory, and the system needs its own share. So Starboard on its own runs on a computer with **512 MB of memory**, such as a Raspberry Pi Zero 2 W. A whole media server needs the minimum in **The four systems**.

## Which computer for which set-up

Apart from Starboard on its own, these figures are guidance for the other apps, not measurements. Each app's own
documentation has the final word.

![System, Overview, with the processor and memory tiles outlined, with example data](../images/what-you-need-2-overview.png)

| What you want | Memory | Examples |
|---|---|---|
| Starboard only, watching apps on other computers | 512 MB or more | Raspberry Pi Zero 2 W, Raspberry Pi 3, any old PC |
| Starboard and Reelix Lite with a download app | 1 GB or more | Raspberry Pi 4 or 5 with 2 GB, a small PC |
| **Basics:** Reelix Lite, Jellyfin, Audiobookshelf, Bazarr, qBittorrent and NZBGet through a VPN (about 0.5 to 1.6 GB idle, depending mostly on the size of your library; read [what each install has](install-types.md)) | 2 GB or more | Raspberry Pi 4 or 5 with 4 GB, a small PC |
| **Full install** (about 1.1 to 2.6 GB idle) or **Everything** (about 1.9 to 3.4 GB idle) | 4 GB or more; 6 GB for Everything | Raspberry Pi 5 with 8 GB, a small PC |
| All of that, plus Jellyfin playing to one or two people without converting video | 4 GB or more | Raspberry Pi 5 with 4 GB, a small PC |
| A full media server for a household, converting video for phones and browsers | 8 GB or more, and a processor with video hardware | A small PC with an Intel processor from 2018 or later (Quick Sync), or a home server |

A Raspberry Pi is fine for the first three rows. For converting video, a PC with an Intel processor does much
better than a Raspberry Pi.

### Every app at once

These figures were measured on a newly installed copy of each system, before Reelix replaced six of the separate
apps, so Everything now uses less:

- **Memory:** about 3.5 GB in use when the apps are idle. With 4 GB, everything starts, but almost nothing is left
  over, so choose 6 GB or more, or 8 GB on a Raspberry Pi.
- **Disk:** about 20 GB for the apps, before any media.
- **Time:** about 25 minutes on a fast connection, most of it downloading. On a Raspberry Pi, or a slow
  connection, allow an hour or more.

## Raspberry Pi and other small devices

- **A whole media server** needs a Raspberry Pi 4 with 4 GB of memory or more. A Raspberry Pi 5 with 8 GB is recommended. Read [Start Starboard on Raspberry Pi OS](start-on-raspberry-pi-os.md).
- **A Raspberry Pi 3 or Zero 2 W** runs Starboard on its own, watching apps on other computers. Starboard's install was tested on an emulated 64-bit ARM system. The tests used 1 GB of memory, like a Pi 3, and 512 MB, like a Zero 2 W.
- **Only 64-bit Raspberry Pi OS is supported.** Docker no longer updates the 32-bit system, and many apps no
  longer publish 32-bit versions.
- The Raspberry Pi 1, 2 and the original Zero and Zero W are not supported.
- Keep media on a USB disk, not the microSD card. Cards wear out quickly with constant writing.
- On a Pi with 1 GB of memory or less, choose the **Small server** preset:
  [Make Starboard use less of your server](make-starboard-lighter.md).

![System, Monitor, with the processor use of the last few minutes outlined, and memory beside it, with example data](../images/what-you-need-3-monitor.png)

## Things to note

- Windows and Mac are not supported. Read [Can I use Windows or a Mac?](windows-and-mac.md)
- Your media needs its own space. Plan for 1 TB or more for films and series.
- A network cable is more reliable than Wi-Fi for a server.

## Find out more

- [Basics, Full install and Everything: what each one has](install-types.md)
- [What a home server is](../basics/what-is-a-home-server.md)
- [Install Linux on a computer](install-linux.md)
- [Install Starboard on a Linux computer](../guides/install-on-a-linux-computer.md)
- [Install Starboard on a Raspberry Pi](../guides/install-on-a-raspberry-pi.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
