# Create your own TV channel: Problems
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Find what is wrong with Create your own TV channel, then follow the numbered answer.

```flow
title: Find your answer
start: Create your own TV channel is not working as it should
q: Where is the problem?
  Its page says Failed or Not answering -> 1
  The channels are not in Jellyfin -> 2
  A channel will not play -> q2
  A channel has nothing on -> 4
  Branding was not used -> 6
  There are no coming-up trailers -> 7
  The studio does not open -> 8
  Jellyfin's Live TV has no programmes -> 9
  The waiting screen or music was refused -> 10
  A series starts from an episode I have watched -> 11
q2: What happens?
  Jellyfin says no tuner is free -> 3
  It starts, then stops -> 5
  It shows only a card with the station's and channel's names -> 12
1: Start it again #start-it-again
2: Give Jellyfin its address #give-jellyfin-its-address
3: Let more channels play at once #let-more-channels-play-at-once
4: Add something to the channel #add-something-to-the-channel
5: Check the stream #check-the-stream
6: Fix the pack and upload it again #fix-the-pack-and-upload-it-again
7: Give coming-up trailers what they need #give-coming-up-trailers-what-they-need
8: Open the studio #open-the-studio
9: Check Jellyfin has the guide #check-jellyfin-has-the-guide
10: Choose a file it can use #choose-a-file-it-can-use
11: Count what you have watched #count-what-you-have-watched
12: Update the plug-in #update-the-plug-in
```

## Start it again

1. On Create your own TV channel's page, read the message under its state: it says why it stopped.
2. Select **Try again**.
3. If it stopped soon after an update, select **Roll back to** and the version you had. Read [Updates](../tv-station/updates.md).
4. Still failing: go to **System**, then **Logs**, and find its name.

## Give Jellyfin its address

Jellyfin reads the channel list and the guide from Create your own TV channel's own web page. So Create your own TV channel needs the address that Jellyfin can reach it at.

1. Check Starboard is 0.23.0 or later, in **Settings**, **Updates**: it gives Create your own TV channel its address on your home network by itself. With an older Starboard, go to Create your own TV channel's page and select **Open**, next to its web page's address. A page with the station's name opens.
2. Within a minute, Create your own TV channel adds its tuner and guide to Jellyfin and starts Jellyfin's guide refresh.
3. If Jellyfin runs on another computer, go to **Station**. In **Address Jellyfin uses to reach this plug-in**, enter the address it reaches this server at. Then select **Read the channels from Jellyfin again**.
4. In Jellyfin, go to **Dashboard**, then **Live TV**: the tuner has the station's name. Select **Refresh guide data** if the channels have no programmes.

## Let more channels play at once

Each channel someone watches uses your server, and **Channels playing at once** is 2 unless you change it. People watching the same channel share one, so it is the number of different channels at once.

1. In **Station**, raise **Channels playing at once**. Each one adds about 0.9 of a processor core at 720p.
2. Or choose **Lighter (720p)** in **Picture quality**.

## Add something to the channel

A channel with nothing in **What it shows**, or whose series and films Jellyfin no longer has, has nothing to play.

1. In the studio, open the channel under **Networks and channels** and add a series, film, collection or playlist.
2. Select **Read the channels from Jellyfin again**.
3. Open **Schedule**, then **Next 24 hours**, and check the channel has programmes.

## Check the stream

1. A programme that will not play is replaced by a slate with the station's name for 20 seconds, then the channel goes on.
2. In the studio, open the channel, then **Troubleshoot**, and select **Run the channel once**. The channel's FFmpeg runs for about 6 seconds, as the stream would run it now, with its picture sent nowhere.

   The page then shows whether it played, and the settings that made its command. It shows what the programme's file holds: its picture, sound and subtitle tracks, and whether it is HDR. It also shows FFmpeg's log with errors and warnings marked, and the command itself.

   The Jellyfin key is hidden in both. It runs only when you select the button, and counts as one of the channels playing at once while it runs.

   ![A channel's Troubleshoot section before a run, with Run the channel once outlined (step 2)](../../images/plugins/tv-station/troubleshoot-a-channel-1.png)

3. The first error in the log usually names the fault. It may be a file Jellyfin cannot find, a missing sound or subtitle track, or Jellyfin not answering.

   ![The Troubleshoot report after Run the channel once on a channel whose Jellyfin cannot be reached, with the notice It did not play cleanly and the count of FFmpeg's log lines, 4 errors and 0 warnings, outlined. The first error says the Jellyfin address could not be found](../../images/plugins/tv-station/troubleshoot-a-channel-2.png)

4. Check **System**, then **Logs**, for Create your own TV channel.
5. If the server is busy, choose **Lighter (720p)** in **Picture quality**. Or turn off the corner logo and the title bars for that channel, so it copies its programmes with no converting.

## Fix the pack and upload it again

The pack is checked before anything in it is used, and the pack in use stays when it does not pass.

1. In the studio, open **Broadcast packs** and read the message on the pack's card. It names a file and what to change. For example, a logo may have no transparent parts, or a file name may not be one the pack uses.
2. Change those files. [Make branding](https://themightytrex.github.io/starboard-plugins/help/use/make-a-broadcast-pack.html) has every name, size and length.
3. Zip the folder again and add it as a pack, in the studio's **Media library** or **Broadcast packs**.
4. Still refused: take the template from **Broadcast packs**, put your files in its folders with the same names, and upload that.

## Give coming-up trailers what they need

1. Check the channel has something to make coming-up trailers with. Its **Waiting screen and coming-up trailers** area in the studio says how they are made. Branding with a coming-up trailer works, and so does music.

   To add music, add some in the studio's **Media library**, or choose a pack that has a coming-up trailer. The channel then gets plain coming-up trailers on its colour.
2. Check **Make coming-up trailers in quiet hours** is on, in the studio's **Station settings**, under **Coming-up trailers**.
3. Coming-up trailers are made in Starboard's quiet hours while nobody is watching anything in Jellyfin. To make them now, select **Make coming-up trailers now** on the plug-in's page, with nothing playing.
4. A channel needs programmes in the next 6 days that start at least 2 hours from now.

## Open the studio

The studio is on the plug-in's own page on your home network, not inside Starboard, so it opens in a new tab.

1. Under **Settings**, **Watch and listen**, **Create your own TV channel**, **Studio**, select **Open the studio**. Use a desktop browser: on a phone or tablet the studio says to use a computer.
2. If there is no link, the plug-in does not know its address yet. On the plug-in's page, under **Its web page**, select **Open** once, then try again.
3. A browser that reaches Starboard another way, such as by a name or from outside your home, may not reach the plug-in's port. Open Starboard from a computer on your home network.
4. If the studio says to add a channel first, add one under **Networks and channels**.

## Check Jellyfin has the guide

1. In Jellyfin, go to **Dashboard**, then **Live TV**, and check the guide shows programmes for your channels.
2. If Jellyfin has not read it, or not lately, select **Refresh Jellyfin's guide** in **Actions**, and wait a minute.
3. In Jellyfin, the channels are under **Live TV**, then **Channels** or **Guide**. Some Jellyfin apps keep the guide for a while; close the app and open it again.
4. Still nothing: [Give Jellyfin its address](#give-jellyfin-its-address).

## Choose a file it can use

Every file is checked with FFmpeg before it is used, and the message says what was wrong.

- **A waiting screen:** a PNG or JPEG picture, or a video (MP4, MOV, WEBM or MKV) of 1 to 120 seconds. It can be up to 90 MB (with Starboard 0.24.1 or later; 60 MB before) and 4096 pixels across.
- **Music for coming-up trailers:** an MP3, M4A, OGG or FLAC file with sound, of 5 seconds to 10 minutes and up to 60 MB. You can have up to 20 tracks for the station and 20 for each channel. Remove one first when there are 20.

## Count what you have watched

A series in the studio's schedule can be set to **From the next episode not watched**. It then starts at the first episode, in the channel's order, that Jellyfin says was not played. The channel must also not have played it to someone watching. The channel never tells Jellyfin what it played, so an episode watched on the channel is not marked as played in Jellyfin.

1. An episode counts once 70% or more of it was played to someone watching on the channel.
2. For an episode watched somewhere else, mark it as played in Jellyfin.
3. In the studio, open **Schedule**, select the series and choose **From the next not watched** again. Where it starts is worked out when you choose it.

## Update the plug-in

A channel that shows only a card with the station's and channel's names is replacing each programme it could not start.

1. Update Create your own TV channel to 0.5.4 or later. Before 0.5.4, a programme with a subtitle file beside it could
   not start, because the plug-in asked for the subtitle in place of its sound.
2. Select **Read the channels from Jellyfin again** on the plug-in's **General** tab, so each programme's sound is read
   again. This also happens every night.
3. If the card stays, follow [Check the stream](#check-the-stream).

## Find out more

- [Settings](../tv-station/settings.md)
- [A plug-in is not working](https://themightytrex.github.io/starboard-plugins/help/fix/a-plug-in-is-not-working.html)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
