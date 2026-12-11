# Create your own TV channel: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Create your own TV channel's settings are on its tab in **Settings**, then **Plug-ins**. Choices save as soon as you make them. It has seven tabs of its own: **Station**, **Logo, title bars and trailers**, **Channels**, **What plays between programmes**, **What plays when**, **Branding** and **Choose a style for my channel**. **Streaming** is part of **Station**. **Guide** is inside **What plays when**. **Break layouts** and **File lists** are inside **What plays between programmes**. **Animation** is inside **Branding**. A change saves in place: the page stays where it was, with the channel open, and says what was saved beside what you changed.

These pages are for a computer screen. They are not made for phones, and the plug-in's own pages say so on a narrow screen.

Each section here says what each setting does, its choices and the one it starts with, and shows an example of the result. The examples are drawn by the plug-in's own code over a made-up picture, with the example pack, Example TV.

## Settings at a glance

![Create your own TV channel's settings in Starboard, with Station name outlined (step 1)](../../images/plugins/tv-station/settings-1-station.png)


| Section | Where it is | What it sets |
|---|---|---|
| [Channels](#channels) | **Channels** | Add, name, number and order your channels |
| [What each channel shows](#what-each-channel-shows) | **Channels**, the **What it shows** card | The series, films, collections, playlists, genres and decades on each channel |
| [Shows at set times](#shows-at-set-times) | **What plays when** | What plays at what time, such as a show at 19:00 on weekdays |
| [Schedule grid](#schedule-grid) | **What plays when** | A week for each channel, in 15 minute steps |
| [Break layouts](#break-layouts) | **What plays between programmes**, then **Break layouts** | What plays In between programmes and in Breaks inside programmes, as columns you fill |
| [Where breaks go inside a programme](#where-breaks-go-inside-a-programme) | **Channels**, the **Breaks** card | At silence, at set times or at the end of a scene, and how many |
| [Breaks and short title clips](#breaks-and-short-title-clips) | **Channels**, the **Breaks** and **Waiting screen and coming-up trailers** cards, and **What plays between programmes** | What plays between programmes |
| [Corner logo](#corner-logo) | **Logo, title bars and trailers**, and each channel's **Corner logo and branding** card | The logo in the corner of the picture, the clock and the label |
| [Title bars and cards](#title-bars-and-cards) | **Logo, title bars and trailers** | The programme's name, Up next, and the Coming up next and Later cards |
| [Coming-up trailers](#coming-up-trailers) | **Logo, title bars and trailers** | Short trailers for programmes coming up |
| [Branding](#branding) | **Branding** | Your own branding for every channel |
| [Animation](#animation) | **Branding**, then **Animation**, and each channel's **Animation** card | How things drawn over the picture come on and go off |
| [Streaming](#streaming) | **Station** | Picture size and how many channels play at once |
| [Station](#station) | **Station** | The station's name, its language, numbers and the guide |

The station's settings are for every channel. A channel's own choice, on its page in **Channels**, comes first; **Station default** on a channel uses the station's choice, which the option names.

## Channels

**Channels** lists your channels, each on a card with its number, its name, whether it is on air and what is on now. Select a channel to open it. An opened channel has four cards, and each card says what it is for:

- **Name and number**
- **What it shows**
- **What plays between programmes**, with its **Break style**
- **What plays when**, with **Plan the week for me** and the next three programmes

**More** is a menu on the same channel. It holds **Breaks, one by one**, **Next 24 hours**, **Corner logo and branding**, **Animation**, **Waiting screen and coming-up trailers** and **Played on this channel**. About 20 rows show on a channel without opening **More**, down from 76.

### Add a channel

1. In **Add a channel**, enter its name, such as Comedy, and select **Add a channel**. It is on air from the start.
2. Open it, and choose what it shows, as [What each channel shows](#what-each-channel-shows) says.
3. In Jellyfin's Live TV, your channels are first in the list.

### Name and number

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **On air** | Puts the channel in Jellyfin's Live TV. **Up** and **Down** move it in the list, which sets its number. **Remove** takes it off; its settings are kept in the plug-in's folder | Turned on |
| **Name** | Select **Rename**. Shown in Jellyfin, in the guide, on the cards and coming-up trailers, and as the corner logo when that is **The channel's name** | Up to 40 characters |
| **Number** | Select **Change number**. Leave it empty to number it by its place in the list | Empty, so numbered from **First channel number** |
| **Colour** | Used on its Coming up next cards, its made logo and its plain coming-up trailers | **Blue**, **Green**, **Red**, **Purple**, **Orange**, **Teal**, **Pink**, **Grey**, **Gold** or **Navy**. Each new channel has the next colour in turn |

A change to what a channel shows, its order or its times starts after the programme on air ends, so nobody watching meets a jump.

## What each channel shows

On the channel's **What it shows** card:

1. Select **Choose from your library**. A slide-out opens.
2. Select **Series**, **Films**, **Collections**, **Playlists**, **Genres** or **Decades**: each lists every one Jellyfin has, 100 at a time, with **Show more** for the rest. Enter words in **Search by name** to narrow the list.
3. Tick each one you want. Ticks are kept as you change kind or search, and the ones on the channel already show as added.
4. Select **Add the ticked ones**. The slide-out closes, focus goes back to **Choose from your library**, and the card says what was added.

With Starboard before 0.24.0 there is no slide-out: the card has **Add a series**, **Add a film** and the rest, each taking a name.

Its line-up is read from Jellyfin straight away. The programmes for today and tomorrow are listed at the end of the channel's page, under **Today and tomorrow**.

| Setting | What it does | Choices, and the one it starts with | Example result |
|---|---|---|---|
| Each series, film, collection, playlist, genre or decade | **Up** and **Down** set the order; **Remove** takes it off | As many as you like | Two series and a collection of films |
| **Order** | **In order** plays each series in aired order, taking turns. **Shuffled** plays them in a new order each time round | **In order** or **Shuffled**. **In order** | In order: series A episode 1, series B episode 1, series A episode 2 |
| **Episodes of a series in a row** | How many episodes of one series play before the next has its turn | 1 to 6. **1** | 2: series A episodes 1 and 2, then series B episodes 1 and 2 |
| **Plan the week for me** | Makes a week from this channel's own series and films, watched or not: series one after another on weekdays, each the next episode every day, and films at the weekend. Check **Hours to fill** and confirm. The week waits in the schedule grid as a suggestion to change, then **Save the suggestion**; a grid you saved before stays as it is until then. **Open the schedule grid** on the row goes there | **Hours to fill**: weekdays 18:00 to 23:00 and weekends 12:00 to 23:00, on the quarter hour | Monday to Friday evenings of series, and films on Saturday and Sunday afternoons |

New episodes join the line-up at the end of the programme on air. **Read the channels from Jellyfin again**, in [Actions](#actions), reads them now; it also runs each night at 04:40.

### What a channel has played

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Count what this channel has played as watched** | For **From the next episode not watched**, an episode this channel played to someone watching, 70% or more of it, counts as watched, as well as the ones Jellyfin says were played | **Yes** |
| The last 5 programmes | When each was on, and how many of its minutes were played to someone watching: **Watched** at 70% or more, else **Part watched** | Listed on the **Played on this channel** card |
| **The record of what it has played** | **Remove**, in its More menu, forgets everything this channel has played, after you confirm. Jellyfin is not changed | Kept until you remove it |

A channel streams only while someone is watching it in Jellyfin's Live TV, so what it plays is what was watched. For each episode and film, it keeps when it was on and how much of it was played. It keeps the newest 5,000 programmes in its own small file in the plug-in's folder. It never tells Jellyfin, so Jellyfin's watched marks and **Continue watching** stay as they were.

## Guide

In **What plays when**, the menu **What is on in the next 24 hours** starts by saying when Jellyfin last read the guide, and how many programmes on how many channels it had. This tells you that Jellyfin has the guide. Then each channel lists what is on in the next 24 hours. Each row shows the programme, its time, its episode, and whether it is New or a Repeat. Jellyfin's own guide has as many days as **Days in Jellyfin's guide** says. An episode or film first shown in the last 30 days is New. Anything older is a Repeat.

## Shows at set times

**What plays when** lists your channels under **Shows at set times**. Each has an **Open the set times** link, which opens a page of the plug-in's own in a new tab. The same link is on the channel's **What plays when** card. The page is for a computer screen. It is not made for phones.

A time says what plays when, in a sentence such as "Harbour lights, Monday to Friday at 19:00, 2 episodes". A channel with no times plays automatically, one programme after another.

To add a time:

1. In **Find a show or film**, enter part of its name and select **Find**.
2. Choose one result.
3. Choose **Starts at**, which is on the quarter hour, and **Episodes in a row**. A film plays once.
4. Choose the days, or select **Monday to Friday**, **Saturday and Sunday** or **Every day**.
5. Select **Add the time**.

If a show would overlap another on the grid, nothing is added and a sentence says which show it would run into. Move or remove that one first. To remove a time, select **Remove** beside it. A series carries on from the episode due now, so removing a time never loses its place.

The times are read from the channel's week grid, so nothing else is kept. A grid you made before still shows as times. A set of slots that does not repeat in a pattern shows as one time for each. The **More: plan every slot on a grid** group opens the week grid for exact control, copying a day, or a suggested week.

## Schedule grid

In **What plays when**, under **More: plan every slot on a grid**, each channel has an **Open the schedule grid** link, which opens its grid in a new tab on the plug-in's own page. Use a desktop browser. From Starboard 0.24.0 the link uses the address you opened Starboard with.

The grid is a week, Monday to Sunday, in 15 minute steps. Films and series you place on it play at those times every week. The time between them keeps the channel's automatic line-up, with whole programmes only, and the rest is a break. A channel with nothing on its grid is as it was. The guide in Jellyfin follows the grid.

| On the grid | What it does | Example result |
|---|---|---|
| **Channel**, **Show** and **Day** | Which channel, and the whole week or one day | Comedy, the whole week |
| **Add a programme**, or an empty time | Search Jellyfin, choose a film or series, its day and time and, for a series, where it starts | A series at 21:00 on Monday, every Monday |
| Drag a programme to an empty time | Moves it. Everything a drag does can also be done without one: select a programme for **Move 15 minutes earlier**, **Move 15 minutes later**, **Move to** a day and time, or **Pick it up, then choose a time** and select an empty time | Monday 21:00 moved to 21:15 |
| **Stripe across the week** | On a series: the same time on the weekdays you choose, 1 to 4 episodes each day, Saturday and Sunday too if you choose. Each slot plays the next episode in order, and the next week carries on | 2 episodes at 19:00, Monday to Friday: episodes 1 and 2 on Monday, 3 and 4 on Tuesday |
| **Where the series starts** | The first episode, the next episode not watched, or a series and episode you choose, from this week | Series 2, episode 4 |
| **Copy a day** | Copies one day to the days you choose, in place of what was on them | Monday copied to Tuesday to Friday |
| **Suggest a schedule** | Asks what to make the week from, then proposes it, the most watched first. **This channel's line-up**: every series and film the channel shows, in its order, watched or not. **Watch history**: the channel's own series and films people have watched. **General watch history**: everything anyone has watched, whatever the channel shows. **All TV**: series from the whole library, every day. **All films**: films from the whole library. **TV and Films**: series on weekdays and films at the weekend, from the whole library. Then **Hours to fill**: **Fill weekdays** and **Fill Saturday and Sunday**, each **From** and **To**, in half hours; a programme that would run past the end is left out. The choices and hours are remembered for each channel. Nothing is saved until you select **Save the suggestion**; **Discard the suggestion** keeps the grid as it was | TV and Films, weekdays 18:00 to 23:00: five evenings of series and a weekend of films |
| **Undo** | Takes back the last change | The last move undone |

A programme takes the time of its longest episode, rounded up to 15 minutes, so programmes never run into each other. The grid refuses a change that would overlap another programme, and the message names it. In the grid, the arrow keys move between times and days. Page Up and Page Down move by an hour. Enter opens a programme's actions, or adds one at an empty time.

## Break layouts

**Break layouts** lists each channel's two grids. Each has an **Open the grid** link, which opens it in a new tab on the plug-in's own page (Starboard 0.24.0 and later). The link also shows on each channel's **Breaks** card. **In between programmes** is what plays after a programme, before the next one starts. **Breaks** is what plays in a break inside a programme, where a programme stops for your own short videos ([Where breaks go inside a programme](#where-breaks-go-inside-a-programme) says more).

A channel that has not changed its grids plays what it always has. The grid shows that order as its starting point. It is a very short title clip, **Coming-up trailer** (as many as **Coming-up trailers and clips in each break** says), **Your own short videos**, the waiting screen and a short title clip. Nothing is saved until you change the grid. **Use the standard order again** takes a grid back to that.

![The In between programmes grid with its mode set to Sequence and 3 columns: step 1 marks How a break picks its column, step 2 Number of columns](../../images/plugins/tv-station/grid-between-modes.png)

### How a break picks its column

| Choice | Columns | What it does |
|---|---|---|
| **Random** | 1 to 7, as many as you choose | Each break picks one column at random. Each column is an alternative. The same programme always gets the same one |
| **Sequence** | 1 to 7, as many as you choose | The columns play in turn, column 1 first, then 2, and round again |
| **Day of week** | 7: Monday to Sunday | Each break plays the column for the day it is on |
| **Morning, afternoon and evening** | 3 | The column for the time of day: morning before 12:00, afternoon from 12:00, evening from 18:00 |

Changing the choice loses nothing: columns the new choice does not use are kept, and come back if you change it back.

### The items

![The list of items beside the columns: Very short title clip, Coming-up trailer, Your own short videos, Short title clip and the rest, each with Add to a column and Add; Short title clip picked up, with a blue line showing where it will go in Column 2](../../images/plugins/tv-station/grid-between-pick-up.png)

| Item | What plays | Times shown |
|---|---|---|
| **Very short title clip** | A very short version of the short title clip with no music, from the branding | 1 to 6 |
| **Coming-up trailer** | A coming-up trailer, a trailer or one of your clips, chosen at random | 1 to 6 |
| **Your own short videos** | One of your your own short videos, chosen at random | 1 to 6, or **Fit** |
| **Short title clip** | A short title clip with its music | 1 to 6 |
| **Other channel coming-up trailer** | A coming-up trailer for a programme on one of your other channels (**Show coming-up trailers for your other channels** must be active) | 1 to 6 |
| **Coming soon coming-up trailer** | A Coming soon coming-up trailer for a programme on this channel | 1 to 6 |
| **Public message** | A public service announcement: one of your own videos with a sound track, chosen at random ([Public messages](#public-messages)) | 1 to 6 |
| **Waiting screen countdown** | The waiting screen with the time to the programme's start. It takes the time that is left. The clock counts through everything after it (a very short title clip, a coming-up trailer, a short title clip, an other channel coming-up trailer or a Coming soon coming-up trailer) and reaches 0:00 as the programme starts, so the slide ends early by the length of what follows | Once |
| **Back soon** | The waiting screen with Back soon. It takes the time that is left, and ends early enough for what follows it | Once |

Each coming-up trailer, clip or video plays once at most in a break. So **Coming-up trailer** with 3 times shown is 3 different ones, or fewer when there are fewer. The grid leaves out an item with nothing to play, or nothing that fits the time. A column has one waiting screen at most. When the column has none, or the channel has no waiting screen, Coming up next cards or a slate fill the time. They play before the short title clips that end the break. The grid also leaves out a coming-up trailer for a programme that has started.

### Fit, and a break length for each column

**Fit** is a choice beside the numbers for **Your own short videos**, in **Times shown**. It adds as many whole your own short videos as the break has room for. The other items in the column keep their counts and their places. The your own short videos then go where the **Fit** item is, each at most once. The order turns by one each break, so over a day every own short video has a turn first. An own short video is never cut short, and nothing runs past the programme's start. **Waiting screen countdown** (or Back soon) takes whatever time is left over, so the countdown's own length changes from break to break. When too little is left for even the shortest own short video, the countdown has it.

Each column also has a **Break length**: **Automatic**, or 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25 or 30 minutes. In **In between programmes**, **Automatic** is the gap the schedule leaves. A set length is the most that plays besides the countdown or the cards, which take the rest of the gap. In **Breaks**, **Automatic** is the longest break set for the channel (**Breaks inside programmes**). A set length replaces it, as far as the programme has room. A column that was saved before 0.9.0 is **Automatic**.

If a column's items need more time than its break length, the column says so in words. For example: "These items need at least 2 minutes 35 seconds, but the break is 2 minutes. Some are left out so the programme starts on time." The message is read out after the change that caused it. The programme still starts on time. The least wanted items go first: coming-up trailers, then your own short videos, then very short title clips. A short title clip is the last to go.

### Moving things: three ways

- **Drag:** drag an item from the list, or from a column, to where you want it.
- **Keyboard:** Tab to an item and press Space or Enter to pick it up. Left and Right choose the column, Up and Down the place in it. Space or Enter drops it, and Escape cancels. Each step is said aloud: "Column 2, position 1 of 3", and "Very short title clip added to Column 2, position 1 of 3". Tab away and it is put back. With nothing picked up, the arrow keys move between items.
- **Buttons:** in the list, **Add to** a column and **Add**. On a placed item, **Times shown**, and under **Move or remove**: **Move up**, **Move down**, **Move to** a column with **Move**, and **Remove**. Focus stays on the button you used, so you can press it again.

![A column with Times shown for Your own short videos set to Fit (1) and its Break length set to 3 minutes (2)](../../images/plugins/tv-station/grid-fit-times.png)

![A column whose items need more time than its Break length, with the warning in words under the length](../../images/plugins/tv-station/grid-length-warning.png)

![A column's item with Times shown set to 3, and its Move or remove actions open: Move up, Move down, Move to and Remove](../../images/plugins/tv-station/grid-breaks-item-actions.png)

![The Breaks grid with its mode set to Day of week](../../images/plugins/tv-station/grid-breaks-days.png)

![The Breaks grid set to Morning, afternoon and evening: step 1 marks Morning, step 2 Afternoon](../../images/plugins/tv-station/grid-breaks-times-of-day.png)

## Public messages

A **Public message** (public service announcement) is a kind of item beside **Very short title clip**, **Coming-up trailer**, **Your own short videos** and the rest. You drag it into the grids in the same way, and set how many times it is shown. Its files are your own videos. Add them with **Add a public message** in **What plays between programmes** (for every channel) or on a channel's own page (for that channel only). The plug-in checks each file when you add it. It must be a real video that FFmpeg can read. It must have a picture, a length and a sound track, and be no more than 10 minutes and 90 MB. The plug-in refuses a file with no sound track, and the message says so. A channel's **Public messages** choice says whether it plays its own, the station's, both or none. A Public message is listed with the other files in [File lists](#file-lists).

Not in 0.9.0: choosing a public message from a folder on the server with a file picker, and levelling a public message's sound to the channel's loudness. The plug-in can only reach the files you add to it for now.

## File lists

In **What plays between programmes**, the menu **All your files in one list** opens one page for all your files, in a new tab (Starboard 0.24.0 and later). It lists every **Short title clip**, **Coming-up trailer clip**, **Your own short videos** and **Public message** file, 50 at a time, so a long list is as quick as a short one.

![The file lists: Search by name (1), Sort by (2), a tick box on each file (3) and Add to the channel (4)](../../images/plugins/tv-station/files-list.png)

| Control | What it does |
|---|---|
| **Search by name** | Shows the files whose name has the words you type |
| **Kind** | One kind of file, or all |
| **Channel** and **Show** | **All channels**, **This channel** (the files kept by it or played by it), or **Not used by any channel** |
| **Length** | **Too short** (under 5 seconds) or **Too long** (over 2 minutes) |
| **Sound** | Files with a sound track, or without |
| **Sort by** and **Order** | **Name**, **Length**, **Date added** or **Size**, either way round. A file with no size or date comes last |

![The kind, Show and Length choices, with Your own short videos and Not used by any channel chosen](../../images/plugins/tv-station/files-filters.png)

Each row shows the file's name, kind, length, whether it has sound, size and the date it was added. It also shows where the file is **Kept in** (the station, or a channel) and which channels play it. To change a list:

1. Tick the files you want. The box in the heading ticks the whole page. Ticks stay while you change page or filter.
2. Choose **Channel to change**. Choose **The station** to change the station's list.
3. Select **Add to the channel** to copy each file into that channel's own list. Or select **Remove from the channel** to take it off that list.

**A file is never deleted**: it stays in the plug-in's folder. Each change is said aloud once, such as "Added to Comedy: 2 files".

![The Public message files in the list](../../images/plugins/tv-station/files-psa.png)

Not in 0.9.0: a picture or first frame for each file. The plug-in does not yet keep the times played and last played for a clip, so the lists do not show them. A folder for each channel (DASH-551) is also still to come.

## Where breaks go inside a programme

These are on each channel's **Breaks** card, next to **Breaks inside programmes**, which says how long each break is (**Off** unless chosen).

![The Breaks card: Breaks inside programmes (1) and Where breaks go inside a programme (2)](../../images/plugins/tv-station/grid-ads-where.png)

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Where breaks go inside a programme** | **At silence**: the quiet moments in the sound, with Jellyfin's own Commercial markers first when it has them; a moment with a black picture is preferred. **At set times**: spread evenly between 20% and 85% of the programme. **At the end of a scene**: each set time snaps to the nearest change of scene, within half the space between breaks. A break with no place found goes to its set time | **At silence**, **At set times**, **At the end of a scene**. **At silence** |
| **Breaks in each 30 minutes** | For series and other programmes: this many for every 30 minutes, at least 1, so a 60 minute episode has twice as many as a 30 minute one | **Automatic**, **1 break** to **4 breaks**. **Automatic**: 1 up to 40 minutes, 2 up to 75 minutes, 3 after that |
| **Breaks in a film** | How many breaks a film has, whatever its length | **Automatic** or **1 break** to **6 breaks**. **Automatic** |

![The Breaks card: Breaks in each 30 minutes (1) and Breaks in a film (2)](../../images/plugins/tv-station/grid-ads-how-many.png)

![The Breaks card: the In between programmes grid (1) and the Breaks grid (2), each with its link and Standard order](../../images/plugins/tv-station/grid-ads-grid-links.png)

The plug-in finds the places once for each programme. It does this in the quiet hours, for programmes on in the next 48 hours, at the lowest priority, and never while anyone is watching. It keeps them in a small file, so a change to any of these settings needs no new search. Nothing is searched for while a channel streams. **At set times** needs no search at all. On the computer where this was measured, a 30 minute programme (a 640 by 360 file) took about 8 processor seconds for **At silence**. It took 2 for **At the end of a scene**. A programme that is not searched yet has no breaks until the next quiet hour, except with **At set times**. A programme under 15 minutes has none. Each break's time comes from the break after the programme, so many breaks in a short slot need a longer **Break between programmes**.

## Breaks and short title clips

A break fills the time between programmes. It opens with a very short title clip. Then come coming-up trailers, trailers and clips, then one short video of your own, then the waiting screen or Coming up next cards. It ends with one short title clip immediately before the next programme. A transition from the branding plays at each cut between a programme and a break.

![Three pieces from the Example TV pack: a short title clip with its logo on teal, the logo with music, and a wipe transition part way across a made-up landscape](../../images/plugins/tv-station/pack-pieces.jpg)

### Break styles

A style sets how long the break after each programme is and what plays in it. There are three:

| Style | Break after each programme | What plays |
|---|---|---|
| **Quiet** | 1 minute | A short title clip, then up to 2 coming-up trailers and clips |
| **Classic TV** | 2 minutes | A short title clip, then up to 3 coming-up trailers and clips, then one of your own short videos |
| **Busy** | 5 minutes | A short title clip, then up to 6 coming-up trailers and clips, one of your own short videos, and trailers of the channel's films |

In **What plays between programmes**, **Station break style** sets the style for every channel that uses it. A channel that already has its own style or its own settings is not changed, and the answer says how many were. A new channel uses the station style from the start.

On a channel's **What plays between programmes** card, **Break style** says in words what the channel does now, such as "Uses the station style: Classic TV". Choose **Use the station style** to follow the station again, one of the three styles for this channel alone, or **Your own settings**.

The rows a style sets are under **More**, then **Breaks, one by one**. Change one and the channel has its own settings. Its earlier settings are kept when you choose a style, and **Your own settings** brings them back. A channel saved before styles existed is not changed: it shows **Your own settings** when it has changed a break setting, and **Use the station style** when it has not. Nothing changes until you choose a style.

### Each channel's breaks

On the channel's page, under **More**, then **Breaks, one by one**:

| Setting | What it does | Choices, and the one it starts with | Example result |
|---|---|---|---|
| **Programmes start** | When each programme starts, with a break filling the time to it | **Back to back**, **On the quarter hour**, **On the half hour** or **On the hour**. **On the half hour** | On the half hour: a programme ending at 20:52 has an 8 minute break, then the next starts at 21:00 |
| **Break between programmes** | Added after each programme. With programmes on the half hour, the break also fills the rest of the slot | **No break**, **1 minute**, **2 minutes**, **3 minutes** or **5 minutes**. **No break** | 3 minutes, back to back: a programme ending at 20:40 is followed by a break, and the next starts at 20:43 |
| **Breaks inside programmes** | Where a break goes inside a programme, a short break plays there ([Where breaks go inside a programme](#where-breaks-go-inside-a-programme) says more): a very short title clip, coming-up trailers, trailers or clips, one short video of your own, the waiting screen with Back soon, and a very short title clip. There is no short title clip. Their time comes from the break after the programme, so the schedule never moves | **Off**, **Up to 1 minute each**, **Up to 2 minutes each** or **Up to 3 minutes each**. **Off** | Up to 2 minutes each: a 45 minute episode with two fades to black has two short breaks |
| **Short title clips** | Whose short title clips play before each programme | **None**, **This channel's**, **The station's** or **This channel's and the station's**. **This channel's and the station's** | One short title clip, then the programme |
| **Short title clips play** | The order short title clips play in. Branding's short title clips always play in a random order | **In order** or **In a random order**. **In order** | In order: short title clip 1, then 2, then 3 |
| **Trailers** | Jellyfin's own trailers of the films on this channel | **None** or **Trailers of its films, from Jellyfin**. **None** | A film's trailer in the break |
| **Your clips** | Whose clips play | **None**, **This channel's**, **The station's** or **This channel's and the station's**. **This channel's and the station's** | A clip you added |
| **Coming-up trailers and clips in each break** | Each coming-up trailer, trailer and clip plays once at most in a break, in a random order, after the very short title clip. The waiting screen fills the rest. Once a [break layout](#break-layouts) is changed, its **Coming-up trailer** number is used in its place | **Up to 2**, **Up to 3**, **Up to 4** or **Up to 6**. **Up to 3** | Up to 3: a coming-up trailer, a trailer and a clip |
| **Your own short videos** | One plays at random after the coming-up trailers in each break, when it fits | **None**, **This channel's**, **The station's** or **This channel's and the station's**. **This channel's and the station's** | A 2 minute short film |
| **Add a short title clip**, **Add a clip** | Choose a video of up to 60 MB, or enter the name of a Jellyfin collection or folder of them. A clip can be up to 10 minutes | Videos you add | A 10 second short title clip |
| **Add a short video of your own** | Select **Upload a short video of your own** and choose a video of up to 10 minutes and 90 MB. Add as many as you like. **Remove** in its More menu takes one off | Videos you add | A 5 minute music video |

### Waiting screen

The waiting screen loops at the end of each break, after the coming-up trailers, until the next programme starts, so the channel never shows black. With none, breaks end on Coming up next cards.

On the channel's **Waiting screen and coming-up trailers** card:

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Waiting screen** | Which slide this channel uses | **The station's waiting screen**, **Its own waiting screen** or **No waiting screen**. **The station's waiting screen** |
| **Its own waiting screen** | Select **Upload a waiting screen** and choose a PNG or JPEG picture, or a video of up to 120 seconds and 90 MB, which loops. It is checked with FFmpeg first | A picture or video you add |
| **Words on the slide** | What is written low in the middle of the slide, on a dark plate | **A countdown to the next programme**, **Back soon** or **No words**. **Station default** uses the choice in **What plays between programmes** |
| **Preview the waiting screen** | Opens a frame of the slide with its words, in a new tab | None |

![A waiting screen with the Example TV logo, and under it Next programme in 4:32 and Kestrel Valley: Series 1, episode 1: First light](../../images/plugins/tv-station/holding-countdown.jpg)

*A countdown to the next programme: it reaches 0:00 as the programme starts, with the programme's name under it.*

![Three waiting screens: with a countdown and the next programme's name, with Back soon, and with no words](../../images/plugins/tv-station/holding-words.jpg)

*Each choice for **Words on the slide**.*

### What plays between programmes: the station's files

**What plays between programmes** holds what every channel can use between programmes. It lists the parts in the order a break plays them: short title clips, clips, music, the waiting screen, then more things. Each part has its own **Add** row, and a one-line sentence says what it is. When nothing is added yet, **Use the example files** adds ready-made branding, and you can stop using it again.

Channels that choose **The station's** or **This channel's and the station's** use these. A short title clip or clip can be a video of up to 60 MB, or the name of a Jellyfin collection or folder of them.

| Part | What it does | Choices, and the one it starts with |
|---|---|---|
| **Short title clips** | A few seconds of video with your station name | None until you add one |
| **Clips** | Short videos of a film or series, played after the short title clip | None until you add one |
| **Music the coming-up trailers use** | Which music coming-up trailers choose from. A channel's own music comes first. With no music of the kind chosen, the other is used | **Your music and the branding's**, **Only your music** or **Only the branding's music**. **Your music and the branding's** |
| **Add music** | Select **Upload music** and choose an MP3, M4A, OGG or FLAC file of 5 seconds to 10 minutes and up to 60 MB, up to 20 tracks. Each is checked with FFmpeg and played at the same loudness as the rest | Files you add |
| **The station's waiting screen** | Select **Upload a waiting screen** and choose a PNG or JPEG picture, or a video of up to 120 seconds and 90 MB. Every channel without its own uses it | None until you add one |
| **Words on the waiting screen** | The words for every channel left at **Station default** | **A countdown to the next programme**, **Back soon** or **No words**. **A countdown to the next programme** |
| **More: your own short videos** | Select **Upload a short video of your own** and choose a video of up to 10 minutes and 90 MB, as many as you like | Videos you add |
| **More: public messages** | A short video with a message, such as a safety tip. Up to 10 minutes and 90 MB, with a sound track | Videos you add |
| **More: background loops** | Select **Upload a background loop** and choose a video of 2 to 60 seconds that loops, or a PNG or JPEG picture, 1920 by 1080 and up to 90 MB, up to 20 loops. Every channel's coming-up trailers choose from them | Files you add |

With music or a background loop here, a channel gets plain coming-up trailers if its pack has no coming-up trailer or it has no pack. A plain coming-up trailer shows the programme's clips and words on a loop, or on the channel's colour.

## Corner logo

The logo in a corner of the picture, as on broadcast television (also called the DOG, or bug). The station's choices are for every channel. Each channel can choose its own on its **Corner logo and branding** card, where every setting starts at **Station default**.

![A made-up evening landscape with the Example TV logo in its corner, Top right, on a dark box](../../images/plugins/tv-station/dog-default.jpg)

*Every setting as it starts: the channel's logo, **Top right**, medium, inside the safe area, at 80% with the dark box behind the logo.*

### Corner logo setting

What the logo is. **The channel's logo** is the logo added on the channel's page, or else the branding's `logo/dog.png`. With neither, the plug-in draws the channel's name in its place.

Choices: **The channel's logo** (the one it starts with), **The channel's name**, **The station's name** or **No corner logo**.

![Four frames: the Example TV logo, the channel's name Comedy, the station's name Home TV, and no logo](../../images/plugins/tv-station/dog-kinds.jpg)

### Corner

Which corner of the picture it sits in. The clock and the label sit beside it, away from the edge, and the title bars go in the other bottom corner.

Choices: **Top right** (the one it starts with), **Top left**, **Bottom right** or **Bottom left**.

![Four frames with the Example TV logo in each corner: Top right, Top left, Bottom right and Bottom left](../../images/plugins/tv-station/dog-corners.jpg)

### Size

How tall it is, as a share of the picture's height.

Choices: **Small**, 6% (65 pixels at 1080); **Medium**, 8.5% (92 pixels), the one it starts with; or **Large**, 12% (130 pixels).

![The corner of the picture with the Example TV logo small, medium and large](../../images/plugins/tv-station/dog-sizes.jpg)

### Distance from the edge

How far it sits from the top or bottom, and from the side. Some televisions cut the edges of the picture, so **Inside the safe area** keeps it in the picture on every television.

Choices: **Close**, 2.5% in; **Inside the safe area**, 5% in, the one it starts with; or **Further in**, 7.5% in.

![The corner of the picture with the Example TV logo close to the edge, inside the safe area, and further in](../../images/plugins/tv-station/dog-distance.jpg)

### Opacity

How solid it is: 100% is solid, and less lets the picture show through.

Choices: 30% to 100%. It starts at 80%.

![The corner of the picture with the Example TV logo at 30%, 80% and 100% opacity](../../images/plugins/tv-station/dog-opacity.jpg)

### When it shows

Which parts of the channel it shows on. Clips are short title clips, trailers and your own clips.

Choices: **Always** (the one it starts with); **Only during programmes**; or **Programmes and cards, not clips**, which also shows it on the waiting screen. With the last two, it comes on as a programme starts and goes off as it ends, as [Animation](#animation) says.

Example result: with **Only during programmes**, the logo is on the programme but not on the short title clip before it or the trailer after it.

### Fades in after the opening

Keeps a programme's opening titles clear: the logo appears after that time.

Choices: **No, at once** (the one it starts with), **After 30 seconds**, **After 1 minute** or **After 2 minutes**.

Example result: with **After 1 minute**, the first minute of each programme has no logo, then it fades in and stays.

### Clock and Label

**Clock** writes the time beside the logo, from the server's clock. It starts turned off.

**Label** writes New or Repeat, or Live, in words, for the first 2 minutes of each programme. New is an episode or film first shown in the last 30 days, as in the guide. Choices: **No label** (the one it starts with), **New or Repeat** or **Live**.

![The corner of the picture: the logo with the clock under it; with the clock and New; and with Live](../../images/plugins/tv-station/dog-clock-label.jpg)

### Dark box behind the logo

A dark, partly transparent box behind the logo, the clock and the label, so they are clear on any picture, even a bright one. It starts turned on.

![On a bright snowy picture: the channel's name and the clock on a dark plate, and the same with no plate, harder to read](../../images/plugins/tv-station/dog-plate.jpg)

### Logo, Branding and the previews

On the channel's **Corner logo and branding** card:

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Logo** | Select **Add logo** and choose a PNG with a clear background, at least 256 pixels tall. It is used in place of the pack's logo. With neither, a logo with its number and name is made. The logo in use shows on the card as a small picture. **Remove the logo** takes it off | The pack's logo |
| **Branding** | Which pack this channel uses, as [Use branding](https://themightytrex.github.io/starboard-plugins/help/use/use-a-broadcast-pack.html) says | **The station's pack**, **Its own pack** or **No pack**. **The station's pack** |
| **Its own pack** | Select **Upload its own pack** and choose a zip made from the template, then choose **Its own pack** in **Branding**. **Remove its pack** takes it off | None |
| **Preview a frame** | Opens a frame of what is on now, drawn with the settings, in a new tab | None |
| **Preview a Coming up next card** | Opens the next card, in a new tab | None |

## Title bars and cards

The station's choices. A channel can choose its own on its **Corner logo and branding** card.

### Programme name at the start

The programme's name, with its series and episode, in a title bar low in the corner for 8 seconds as each programme starts. It starts turned on.

![A made-up landscape with the title bar Tidewater Lane: Series 2, episode 4: The crossing, low in the corner](../../images/plugins/tv-station/strap-programme-name.jpg)

### Up next during the end credits

The next programme and its time, in a title bar low in the corner, during the end credits of each programme. It starts turned on.

**Up next shows for** sets how long, until the programme ends: 5 to 120 seconds. It starts at 30 seconds.

![A made-up landscape with the title bar Up next at 21:00: Kestrel Valley, low in the corner](../../images/plugins/tv-station/strap-up-next.jpg)

### Coming up next and Later cards

In the breaks: the programme's picture, its title, its series and episode, the date and time it is shown and a short synopsis. The card for the next programme says Coming up next; a card for one after that says Later on and the channel's name. Off, a break with no clips shows the station's name. It starts turned on.

With no branding, the plug-in draws the card on the programme's own picture, with a bar in the channel's colour. It darkens the picture to a third of its brightness so the words are clear.

![A Coming up next card with no pack: Kestrel Valley, Series 1, episode 1: First light, Today at 21:00 and a synopsis, on the programme's darkened picture](../../images/plugins/tv-station/card-plain.jpg)

With branding, the plug-in draws the card on the pack's Coming up next background. The programme's picture goes in its clip area, and each field goes where `pack.json` places it.

![A Coming up next card from the Example TV pack: the words beside the programme's picture in a yellow frame](../../images/plugins/tv-station/card-pack.jpg)

![A Later on Comedy card from the Example TV pack, for Kestrel Valley at 22:00](../../images/plugins/tv-station/card-pack-later.jpg)

## Coming-up trailers

Coming-up trailers are short trailers for programmes coming up. The plug-in makes them in quiet hours. It makes them for channels whose branding has a coming-up trailer background. It also makes them for any channel that has music or a background loop for coming-up trailers, in **What plays between programmes** or on the channel.

A coming-up trailer has a few short clips of the programme in its clip area, with its sound. It also has a background music, and the title, the day and time and the channel. It gives the day and time, such as Sunday at 21:00, as it is made days before it plays.

![A coming-up trailer from the Example TV pack: Coming soon, Kestrel Valley, Sunday at 21:00 and Comedy, with a clip of the programme in a yellow frame](../../images/plugins/tv-station/promo-pack.jpg)

*A coming-up trailer made with the example pack's coming-up trailer background.*

![A plain coming-up trailer on the channel's teal colour: Coming soon, Kestrel Valley, Sunday at 21:00, Comedy, and a clip of the programme](../../images/plugins/tv-station/promo-plain.jpg)

*A plain coming-up trailer, for a channel with no pack coming-up trailer: on the channel's colour, or on a background loop you added.*

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Make coming-up trailers in quiet hours** | In Starboard's quiet hours, one at a time at the lowest priority, and never while anyone is watching | Turned on |
| **Coming-up trailer length** | How long each coming-up trailer is. Longer coming-up trailers show more clips | **As the pack says (15 seconds unless it says otherwise)**, **10 seconds**, **15 seconds**, **20 seconds**, **30 seconds**, **45 seconds** or **60 seconds**. **As the pack says** |
| **Clips in each coming-up trailer** | Short clips from different parts of the programme, clear of its opening titles and end credits | **By its length (about one every 5 seconds)**, or **2 clips** to **6 clips**. **By its length** |
| **Use the programme's sound in coming-up trailers** | Each clip plays with its own sound, at the same loudness as the rest. A programme with no sound has the music alone | Turned on |
| **Music under the programme's sound** | How loud the music is while a clip's sound plays. It is at full before the first clip and after the last | **10%**, **20%**, **30%** or **50%**. **20%** |
| **Show the station's logo on coming-up trailers** | Coming-up trailers made with a channel's own pack, or a plain design, show the station pack's logo, small, in a corner, clear of the clip and the words. Coming-up trailers made with the station's pack carry it in their design already | Turned on |
| **Audio description on coming-up trailers** | A voice says each coming-up trailer's words, for viewers who cannot read them. [Audio description on coming-up trailers](#audio-description-on-coming-up-trailers) says what is said | Not turned on |
| **Coming-up trailers kept for each channel** | Old ones are replaced, so they never pile up | 1 to 6. **3** |
| **Replace each coming-up trailer after** | A coming-up trailer is also replaced once its programme has started. When a channel's pack changes, its coming-up trailers made with the old pack stop showing at once and are made again in the next quiet hour | **1 day**, **2 days**, **3 days** or **7 days**. **2 days** |
| **Show coming-up trailers for your other channels** | Each channel's breaks show the coming-up trailers of your other channels too | Turned on |

![A plain coming-up trailer on purple with the station's Example TV logo, small, on a dark plate in the corner](../../images/plugins/tv-station/promo-station-logo.jpg)

*Show the station's logo on coming-up trailers, on a plain coming-up trailer for a channel with no pack of its own.*

### Audio description on coming-up trailers

A coming-up trailer is clips of a programme, music, and words on the picture: the title, the channel, the day and the time. A
viewer who cannot read the picture hears only music. With **Audio description on coming-up trailers** turned on, a voice says the
words.

- **What is said.** The voice reads the words in the order they appear on the picture: **Coming soon**, the title,
  the series and episode, the day and time, and the channel's name. When the coming-up trailer is long enough, the first sentence of the
  programme's description follows. A coming-up trailer too short for all of it says the title, the day and time and the channel.
- **How it sounds:** the voice starts in the coming-up trailer's first second. The music and the programme's sound fall to about a
  third while it speaks, and rise again after it. It is part of the coming-up trailer's one sound track, so it plays in every
  app, with nothing to choose.
- **The voice** is eSpeak NG, a small speech program inside the plug-in. It is made on your server, and nothing is
  sent anywhere. It speaks the station's [Language](#language), with a voice for each of the ten. It is clear but
  plainly a machine's voice.
- **A programme with a described sound track** plays that track in its clips, in the station's language when it has
  one. The plug-in knows a described track by its name, such as **English (Audio Description)** or **AD**. It learns
  the name the next time it reads the channels from Jellyfin, which it does by itself each night.
- **What it costs:** a few hundredths of a second of the processor for each coming-up trailer, in the quiet hours when the coming-up trailer
  is made. Nothing runs for it at any other time. The plug-in's image is about 6 MB larger for the speech program.
- **When it changes:** turning on or turning it off makes each channel's coming-up trailers again in the next quiet hours.

On a channel's **Waiting screen and coming-up trailers** card, **Coming-up trailers** says how its coming-up trailers are made. **Add music for its coming-up trailers** takes music for this channel only, an MP3, M4A, OGG or FLAC file of 5 seconds to 10 minutes. **Add a background loop for its coming-up trailers** takes a loop or picture for this channel only, as many as 20.

## Choose a style for my channel

This page is for a computer. It is not made for phones. In Starboard, open **Settings**, **Plug-ins**, **Create your own TV channel**, then **Choose a style for my channel**, and select **Choose a style for my channel**. It opens in a new tab. Nothing is sent anywhere: the plug-in checks your files and makes the branding on your own server.

### Make a style here

Use this when you have no files of your own. It is the first choice on the page, and it takes four steps.

1. **Choose a style.** Clean, Evening, Retro, Bold or Plain. Each card says in a line what it draws.
2. **Name and colours.** Enter your channel's name (up to 40 characters) and choose two colours. Add a logo if you have one: a PNG with a clear background. With none, the name is drawn as the logo. Three pictures show how it will turn out: a short title clip, the Coming up next card and a bumper. They change when you change a choice, and nothing is made as video yet. The words are black or white. If they would be hard to read on a colour, that colour is made a little darker or lighter, so the words reach 7 to 1. **Make the clips with no movement** holds every clip still, for people who ask for it.
3. **Make the style.** It makes 4 short title clips, 2 bumpers, the Coming up next card background, the coming-up trailer background and the logo. It takes about a minute. It uses one processor thread at the lowest priority, makes one thing at a time, and stops at once if anyone starts to watch a channel.
4. **Use the style.** Use it for every channel without a pack of its own, or for one channel only.

The styles and what they draw are free to use under the MIT licence, and the pack says so in LICENCE.txt. Nothing flashes: no clip moves faster than a half second fade or a one second slide.

### Import a kit

Use this when you made your title clips, logo or cards in Canva, Figma, Descript, Adobe Express or another tool. Export them as video or picture files, or put them in a zip, then follow the five steps.

1. **Add your files.** Choose videos (MP4, MOV, WebM or MKV), pictures (PNG or JPG), sounds (MP3, M4A, WAV, FLAC, OGG or OPUS) or a zip of them. A file can be up to 90 MB and a zip up to 60 MB. The plug-in reads each file to find out what it really is, so a picture renamed to end in .mp4 is refused. SVG pictures are refused, because they can hold links and scripts. Export a PNG instead. A Lottie animation (a JSON file up to 1 MB, from LottieFiles, After Effects or another tool) can be a short title clip or a bumper. It is checked before anything is drawn: it may hold shapes only, with no expressions (scripts), links, pictures, text or sound, be at most 1920 by 1080 and 10 seconds long. Its most used colour becomes your main colour and every other colour your second colour, and your channel's name is drawn over a short title clip. A zip that is already a finished branding pack skips step 2.
2. **What is each file?** Say whether a file is a short title clip, a bumper, a logo, the background for the Coming up next card, the background for coming-up trailers, or music for trailers. The plug-in guesses from the name and length. Choose **Leave it out** for any file you do not want. A still picture used as a short title clip becomes a 5 second clip that fades in and out. Used as a bumper, it becomes a 2 second clip.
3. **Where did each file come from?** Choose **I made it**, **A free stock site**, **A template or kit from a design tool** or **Something else**, and add the address of the page if you have it. The plug-in never opens the address. It writes your answers into a file called LICENCE.txt inside the branding. It cannot check them. For **Something else** it reminds you to check that you have the right to use the file.
4. **Name it and make the branding.** Enter the channel name and choose two colours. If you added no logo, the name is drawn as the logo. The plug-in checks the branding with the same checks as an uploaded pack, and says what to change if one fails. It makes the branding at the lowest priority, with one FFmpeg thread, one job at a time, and never while someone is watching a channel. If someone starts to watch, it stops and you make it again later.
5. **Use the branding.** Use it for every channel without a pack of its own (the station's pack), or for one channel only.

The branding holds a kit.json file as well as LICENCE.txt. It names the channel, the two colours and where each file came from, so you can share a style as a file. If you add a zip that holds a kit.json, its name, colours and answers are filled in for you to check.

### A warning for fast flashing

Every video the plug-in makes, adds or imports is checked for fast changes in brightness. If a clip flashes more than 3 times in one second, the plug-in says so in plain words and tells you from when. Fast flashing can make some people ill. The check does not stop you using the clip. It is a guard, not the full test that broadcasters use, so it measures the whole picture and each quarter of it, and it reads only the first 90 seconds. It also runs when you add a clip on **Idents, clips and music**.

### Sound

Sound in an imported title clip or music is measured and played at the same level as everything else (-23 LUFS), by up to 12 dB. The notes after the check list any file that is changed.

## Branding

Your own branding for every channel. It can have the corner logo, the logo with its music, short title clips, very short title clips and transitions. It can also have backgrounds for the Coming up next card and the coming-up trailers, with music for the coming-up trailers. [Use branding](https://themightytrex.github.io/starboard-plugins/help/use/use-a-broadcast-pack.html) says how to add one, and [Make branding](https://themightytrex.github.io/starboard-plugins/help/use/make-a-broadcast-pack.html) how to make one.

**Branding** is one choice with three answers: **Plain**, **Example TV** and **My own branding**. **Plain** shows your channel name in the corner and nothing else. **Example TV** is ready-made branding with a logo, short title clips, cards and music. **My own branding** is a zip file you or a designer made from the template. The file format has not changed, so branding you made before still works.

| Row | What it does | Choices, and the one it starts with |
|---|---|---|
| **Branding** | Which branding every channel without its own uses. **My own branding** needs a zip uploaded first. Your upload stays while another is chosen, so you can go back to it | **Plain**, **Example TV** or **My own branding**. **Plain** |
| **Branding in use** or **My own branding** | Select **Upload branding** and choose a zip of up to 60 MB made from the template. It is checked first; when it passes, every channel without branding of its own uses it. **Stop using my branding** takes it off | None |
| **The last pack checked** | What the check found: each problem with a zip that was not used, or notes on one that was, such as a picture scaled to fit | Empty until a zip is uploaded |
| **Downloads** | The template (folders, `pack.json`, its schema and a README), the placement guides for the Coming up next card, the coming-up trailer and the corner logo, and the example as a zip | None |
| **The logo in the corner** | Says where the logo is and how big. **Preview a frame** opens one frame with the logo in a new tab. Change the corner, size and clock in **Logo, title bars and trailers** | **Top right**, **Medium** |
| **Coming-up trailers kept** | Each coming-up trailer, with its programme, its day and time and its channel | None yet |
| **Each channel's branding** | Which branding each channel uses. Change it on the channel's page, under **More** | **The station's branding** |
| **Music for your channel** | Says how many tracks are in the music pool. **Open Music for your channel** opens the page that chooses music for short title clips and coming-up trailers, and adds or removes music volumes. [Choose music for your channel](https://themightytrex.github.io/starboard-plugins/help/use/choose-music-for-your-channel.html) says how | **No pool yet** |
| **Music credits** | Says how many tracks are in use. **Open the Music credits** lists each track's credit line, to copy | **None in use** |

The first time you choose **Example TV**, it takes about 2 minutes to make, while no channel is playing. Then every channel without branding of its own uses it.

### Packs ready to use

Needs Starboard 0.41.0 or later. Another plug-in, such as Online sources, can leave a pack in a shared folder for this plug-in. Open **Branding**. A pack that is waiting is listed under **Packs ready to use**, with where its files came from. Starboard did not check it: this plug-in checks it, with the same checks as an uploaded pack, before it uses it. Turn it on to use it for every channel without a pack of its own. The zip is taken out of the folder only after it has been checked and installed. **Remove** takes it out of the folder without using it. A pack with no logo gets one drawn from its name.

## Animation

**Animation** sets how each thing drawn over the picture comes on and goes off, for every channel. A channel can choose its own on its **Animation** card, where each starts at **Station default**.

| Thing | When it animates |
|---|---|
| **Coming up next and Later cards** | The words, the bar and the programme's picture come on as each card starts and go off by its end. The background stays still |
| **Title bars** | The programme's name as it starts, and Up next during the end credits |
| **Corner logo** | As a programme starts and ends, when **When it shows** is only during programmes or programmes and cards; and when it appears after the opening, with **Fades in after the opening**. When it shows always, it stays where it is |
| **Clock** | With the corner logo |
| **New, Repeat or Live label** | On as the programme starts, off at 2 minutes |
| **Words on the waiting screen** | On as the slide starts, off by the time the next programme starts |

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Coming on** | How it comes on | **The branding's, or none** (the one it starts with), **None**, **Fade in**, **Slide in from the left**, **Slide in from the right**, **Slide up from the bottom**, **Wipe on from the left** or **Grow from the centre** |
| **Going off** | How it goes off | **The branding's, or none** (the one it starts with), **None**, **Fade out**, **Slide off to the left**, **Slide off to the right**, **Slide down off the bottom**, **Wipe off to the right** or **Shrink to the centre** |
| **Speed** | How long it takes | **The branding's, or normal** (the one it starts with), **Quick, 0.3 seconds**, **Normal, 0.6 seconds** or **Slow, 1 second** |
| **Preview** | On each thing's **Coming on** row: opens a few seconds of it coming on and going off, in a new tab, drawn over a made-up picture with the choices saved | None |

Example result, from the example pack:
- Its cards slide in from the left and fade out.
- Its title bars wipe on and off.
- Its logo and clock fade, slowly.
- Its label slides in from the right, quickly.
- The words on its waiting screen slide up from the bottom and fade out.

Timing stays exact. Each thing comes on from its start and has gone by its end, so an animation never makes a break or a title bar longer. If something is shown for less time than its two animations need, both are made shorter to fit. The plug-in draws each thing on its own layer only while it moves, so it costs little. Measured at 720p, a programme with everything animating used no more processor than one without. A card with animation used about half the processor of a plain one. A **Preview a frame** picture shows each thing where it rests.

## Streaming

These settings are in **Station**. The first three are the choices most people make: **Picture quality**, **Channels playing at once** and **Stop a channel when nobody is watching**. The others have good answers already, and each says you can leave it as it is.

| Setting | What it does | Choices, and the one it starts with |
|---|---|---|
| **Picture quality** | The size of the stream while a channel is watched. Lighter uses less of your server. Sharper has a clearer picture but needs about twice the work | **Lighter (720p)** or **Sharper (1080p)**. **Lighter (720p)** |
| **Channels playing at once** | Each channel someone watches uses your server. People watching the same channel share it | 1 to 6. **2** |
| **Stop a channel when nobody is watching** | The channel stops this many seconds after the last person leaves. Nothing runs while nobody watches | 5 to 300 seconds. **30 seconds** |
| **Play programmes as they are when nothing is drawn on them** | A channel with no corner logo, no clock, no label and no title bars plays its programmes as they are, with no converting | Turned on |
| **Leave out 3D films** | A 3D film plays as two pictures, side by side or one over the other. Films Jellyfin marks as 3D, or whose file name says 3D, are left out of every channel. Each film on a channel is also checked once, in quiet hours and never while anyone is watching, and one found to be 3D is left out too | Turned on |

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

- **Words on the picture and in the guide.** These are the programme's name title bar with its series and episode, and **Up next** at a time. They also include the **Coming up next** and **Later on** cards with the day and time. They also include the **New**, **Repeat** or **Live** label, **Coming soon** on coming-up trailers, and **Back soon** or the countdown on the waiting screen. In German, for example, a card says Als Nächstes and Morgen um 21:00. The clock stays 24-hour. The plug-in's own pages in Starboard stay in English.
- **Sound track:** a programme with more than one sound track plays the one in this language, else its default track, as before. A line-up read before 0.6.0 knows each track's language after its next read, each night at 04:40 or with **Read the channels from Jellyfin again**.
- **Titles and descriptions.** For a language other than English, the plug-in reads a film's title and description, and a series' name, in this language. It gets them from the film database (TMDB) through Jellyfin. It reads them only for programmes about to be shown. These are the next 3 hours of a channel someone is watching, the guide's days each night, and each coming-up trailer as it is made. It reads at most 60 an hour and keeps each one, so a new language takes a day or so to reach the whole guide. A programme the film database has nothing for keeps Jellyfin's own title. Nothing in Jellyfin is changed.

Jellyfin cannot give an episode's own name and plot in another language this way, so they stay as Jellyfin has them. To have those in your language too, set the library's language in Jellyfin:

1. In Jellyfin's **Dashboard**, select **Libraries**, then the library.
2. Set **Preferred download language**.
3. Refresh the library's metadata in Jellyfin.

After a change of language, each channel's coming-up trailers are made again in the next quiet hours, with the new words.

## Actions

- **Try the example pack:** makes Example TV, if it is not made yet, and uses it for every channel without a pack of its own.
- **Make coming-up trailers now:** makes any coming-up trailers that are due, one at a time at the lowest priority, unless someone is watching. They are also made each hour of Starboard's quiet hours.
- **Refresh Jellyfin's guide:** asks Jellyfin to read the channel list and the guide again now. The **Guide** page says when Jellyfin last read the guide and how many programmes it had.
- **Read the channels from Jellyfin again:** reads every channel's line-up now. It also runs each night at 04:40, so new episodes join.
- **Stop every channel playing:** stops every stream now. Anyone watching can choose the channel again.

## Find out more

- [Use branding](https://themightytrex.github.io/starboard-plugins/help/use/use-a-broadcast-pack.html)
- [Make branding](https://themightytrex.github.io/starboard-plugins/help/use/make-a-broadcast-pack.html)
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
