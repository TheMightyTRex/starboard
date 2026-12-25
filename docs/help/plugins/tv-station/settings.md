# Create your own TV channel: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Create your own TV channel's page is under **Settings**, then **Watch and listen**. Choices save as soon as you make them. It has two parts: **Station**, with the few settings that belong to Starboard, and **Studio**, a page with the link that opens the studio. Everything else about your channels is in the studio.

The studio is for a computer screen. It is not made for phones, and it says so on a narrow screen.

## Settings at a glance

![Create your own TV channel's settings in Starboard, with Station name outlined (step 1)](../../images/plugins/tv-station/settings-1-station.png)

| Where | What it sets |
|---|---|
| [Studio](#studio) | The link that opens the studio |
| [Streaming](#streaming) | Picture size and how many channels play at once |
| [Station](#station) | The station's name, its language, numbers and the guide |
| [Actions](#actions) | Try the example pack, make coming-up trailers, refresh the guide, read the channels again and stop every channel |

## Studio

Under **Studio**, select **Open the studio**. It opens in a new tab. If the link is missing, the plug-in does not know its address yet: select **Open** once beside its web page's address, then try again.

In the studio, choose an area from the top:

- **Networks and channels:** add, name, number and order your channels, and say what each one shows. Set the logo, title bars, animation and break choices for a whole network or one channel. [Networks and channels](https://themightytrex.github.io/starboard-plugins/help/use/networks-and-channels.html) says how a value is chosen.
- **Schedule:** the week grid, shows at set times and the next 24 hours. [Schedule](https://themightytrex.github.io/starboard-plugins/help/use/schedule-three-views.html)
- **Broadcast packs:** your own branding for the channels. [Choose a broadcast pack](https://themightytrex.github.io/starboard-plugins/help/use/broadcast-packs.html)
- **Media library:** every short title clip, clip, waiting screen and music file. [The Media library](https://themightytrex.github.io/starboard-plugins/help/use/media-library.html)
- **Station settings:** the defaults every channel follows, such as the corner logo, the title bars, coming-up trailers and 3D films. [Station settings](https://themightytrex.github.io/starboard-plugins/help/use/station-settings.html)

The break grids, where breaks go inside a programme and the break styles are in the studio too. [Break grids](https://themightytrex.github.io/starboard-plugins/help/use/break-grids.html) has them.

## Streaming

These settings are in Starboard, in **Station**. These are the choices most people make: **Picture quality**, **Channels playing at once** and **Stop a channel when nobody is watching**. Their answers already suit most servers.

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Picture quality** | The size of the stream while a channel is watched. Lighter uses less of your server. Sharper has a clearer picture but needs about twice the work | **Lighter (720p)** or **Sharper (1080p)**. **Lighter (720p)** |
| **Channels playing at once** | Each channel someone watches uses your server. People watching the same channel share it | 1 to 6. **2** |
| **Stop a channel when nobody is watching** | The channel stops this many seconds after the last person leaves. Nothing runs while nobody watches | 5 to 300 seconds. **30 seconds** |

### HDR programmes

HDR covers HDR10, HDR10+, HLG, and Dolby Vision with an HDR10 base. Played as it is, an HDR film or episode is grey and washed out on a normal television. Some channels convert their programmes, for a corner logo, the clock, a label or title bars. On those, the plug-in turns an HDR programme into normal colour as it plays.

It does this only for programmes whose picture is HDR, which it knows from Jellyfin after the line-up's next read. A channel that copies its programmes as they are leaves them unchanged, so a television that shows HDR still gets it.

![A made-up test pattern as an HDR programme, played as it is, grey and washed out, beside the same picture turned into normal colour as the channel plays it, outlined](../../images/plugins/tv-station/hdr-to-normal-colour-1.png)

To check a programme, open the channel in the studio, then **Troubleshoot**, and select **Run the channel once**. **HDR** says whether the programme playing now is HDR and whether it is turned into normal colour.

![A channel's Troubleshoot report, with Converting, Yes, and HDR, Yes (smpte2084), tone mapped to normal colour, outlined in the settings](../../images/plugins/tv-station/hdr-to-normal-colour-2.png)

It costs almost nothing. It was measured at 720p on the plug-in's 2 cores, with a 1080p HDR10 film and a corner logo. It took 177% of one core with the change and 179% without it, the same within the measuring, and about 8 MiB more memory.

FFmpeg's exact method, which works in 32-bit colour, was measured too. It took 199% of one core and could not keep up with real time, so the stream would have stalled. Instead, the plug-in makes the picture smaller, then uses one table for each dot of it. The result is close to the exact method.

## Station

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Station name** | Shown in Jellyfin's Live TV, on the cards and as the corner logo when that is **The station's name**. A new name is given to its tuner in Jellyfin's Live TV too | Up to 40 characters. **Home TV** |
| **Language** | The words drawn on the picture and in the guide, the sound track where a programme has one in this language, and film and series titles and descriptions. [Language](#language) says what changes | **English**, **Français (French)**, **Deutsch (German)**, **Español (Spanish)**, **Italiano (Italian)**, **Português (Portuguese)**, **Nederlands (Dutch)**, **Svenska (Swedish)**, **Dansk (Danish)** or **Norsk bokmål (Norwegian)**. **English** |
| **First channel number** | 1 puts your channels first in Jellyfin's Live TV, before the free channels from 101 | 1 to 9000. **1** |
| **Address Jellyfin uses to reach this plug-in** | Filled in by itself: Starboard 0.23.0 and later give the plug-in its address on your home network. Enter one only if Jellyfin runs on another computer that reaches this one by another address | Filled in by itself |
| **Days in Jellyfin's guide** | Worked out when Jellyfin asks for it, about once a day | 1 to 14. **7** |

### Language

**Language** is for every channel. It changes three things, from the next piece that plays:

- **Words on the picture and in the guide.** These are the programme's name title bar with its series and episode, and **Up next** at a time. They include the **Coming up next** and **Later on** cards with the day and time.

  They also include the **New**, **Repeat** or **Live** label, **Coming soon** on coming-up trailers, and **Back soon** or the countdown on the waiting screen. In German, for example, a card says Als Nächstes and Morgen um 21:00. The clock stays 24-hour. The plug-in's own pages in Starboard stay in English.
- **Sound track:** a programme with more than one sound track plays the one in this language, else its default track, as before. A channel's own rules in **Sound and subtitles** come first ([Sound and subtitles on a channel](https://themightytrex.github.io/starboard-plugins/help/use/sound-and-subtitles.html)). A line-up read before 0.6.0 knows each track's language after its next read, each night at 04:40 or with **Read the channels from Jellyfin again**.
- **Titles and descriptions.** For a language other than English, the plug-in reads a film's title and description, and a series' name, in this language. It gets them from the film database (TMDB) through Jellyfin.

  It reads them only for programmes about to be shown. These are the next 3 hours of a channel someone is watching, the guide's days each night, and each coming-up trailer as it is made. It reads at most 60 an hour and keeps each one, so a new language takes a day or so to reach the whole guide.

  A programme the film database has nothing for keeps Jellyfin's own title. Nothing in Jellyfin is changed.

Jellyfin cannot give an episode's own name and plot in another language this way, so they stay as Jellyfin has them. To have those in your language too, set the library's language in Jellyfin:

1. In Jellyfin's **Dashboard**, select **Libraries**, then the library.
2. Set **Preferred download language**.
3. Refresh the library's metadata in Jellyfin.

After a change of language, each channel's coming-up trailers are made again in the next quiet hours, with the new words.

## Actions

- **Try the example pack:** makes Example TV, if it is not made yet, and uses it for every channel without a pack of its own.
- **Make coming-up trailers now:** makes any coming-up trailers that are due, one at a time at the lowest priority, unless someone is watching. They are also made each hour of Starboard's quiet hours.
- **Refresh Jellyfin's guide:** asks Jellyfin to read the channel list and the guide again now.
- **Read the channels from Jellyfin again:** reads every channel's line-up now. It also runs each night at 04:40, so new episodes join.
- **Stop every channel playing:** stops every stream now. Anyone watching can choose the channel again.

## Find out more

- [The studio for your TV channels](https://themightytrex.github.io/starboard-plugins/help/use/studio-overview.html)
- [Use branding](https://themightytrex.github.io/starboard-plugins/help/use/use-a-broadcast-pack.html)
- [Make branding](https://themightytrex.github.io/starboard-plugins/help/use/make-a-broadcast-pack.html)
- [Watch your channels in Kodi or TiviMate](https://themightytrex.github.io/starboard-plugins/help/use/watch-in-kodi-and-tivimate.html)
- [Sound and subtitles on a channel](https://themightytrex.github.io/starboard-plugins/help/use/sound-and-subtitles.html)
- [Dashboard card](../tv-station/dashboard-card.md)
- [Problems](../tv-station/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
