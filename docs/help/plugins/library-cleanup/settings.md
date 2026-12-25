# Library clean-up: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Library clean-up's settings are on its page in Settings: go to **Settings**, then **Apps and plug-ins**, then **Library clean-up**. Starboard draws them and keeps them; secrets are never shown again once saved.

## Rules

| Setting | What it does | Default |
|---|---|---|
| **Films watched by everyone** | A film every person has watched, and the last time anyone watched it was longer ago than **Last watched more than**. Turned on or turned off. | Turned on |
| **Last watched more than** | For films watched by everyone and series that ended: how long ago anyone last watched it. A number from 7 to 3,650 days. | 90 days |
| **Series that ended, every episode watched** | A series Jellyfin says has ended, with every episode watched by everyone, the last longer ago than **Last watched more than**. Turned on or turned off. | Turned on |
| **Films and series nobody watches** | Nobody has watched it for the time in **Not watched for**, and it was added longer ago than that, so nothing new is moved. Turned on or turned off. | Turned on |
| **Not watched for** | For films and series nobody watches: how long since anyone watched it. A number from 1 to 120 months. | 12 months |
| **People to leave out** | Jellyfin user names whose watching does not count, such as a guest account. Everyone else who can sign in to Jellyfin counts. | Nobody |


## Libraries

| Setting | What it does | Default |
|---|---|---|
| **Libraries** | A page of its own that lists each film and series library in Jellyfin. Choose **Turn off** for a library the rules should leave alone, such as a children's library. It then says **Left alone**; **Turn on** brings it back. | Every library turned on |

![Library clean-up's Libraries, with Children's films Left alone and Turn on beside it outlined, with example data](../../images/plugins/library-cleanup/settings-4-libraries.png)

## Always keep

| Setting | What it does | Default |
|---|---|---|
| **Favourites** | Anything someone has marked as a favourite in Jellyfin stays. Turned on or turned off. | Turned on |
| **Something someone is part way through** | A film or series in anyone's **Continue watching**, or a series someone has started, stays. Turned on or turned off. | Turned on |
| **Films in a collection** | A film in one of Jellyfin's collections, such as a film series you keep together, stays. Turned on or turned off. | Turned on |
| **Keep tag** | Anything with this tag in Jellyfin stays. Change the word, or leave it empty to use no tag. | `keep` |

## Preview and Holding folder

| Setting | What it does | Default |
|---|---|---|
| **Preview** | A page of its own that lists every film and series the rules would move now, with why and how much space each frees, and the total at the top. It is worked out in the background when you open it, when a setting changes, after six hours, or with **Preview again**. Nothing moves from it. | Not a setting |
| **Holding folder** | A page of its own that lists everything Library clean-up moved, newest first, with when, why and its size, and a **Put back** button beside each. | Not a setting |

![Library clean-up's Preview, with the total it would free at the top and one film's row, with why it would move and its space, outlined, with example data](../../images/plugins/library-cleanup/settings-2-preview.png)

![Library clean-up's Holding folder, three items in holding, with Put back beside the first outlined, with example data](../../images/plugins/library-cleanup/settings-3-holding-folder.png)

## Turn on last

| Setting | What it does | Default |
|---|---|---|
| **Move items each day** | Off until you turn it on. Do it last: open **Preview** first and read the list. Nothing moves on its own until you have opened **Preview** with the rules as they are now, and it asks again whenever you change a rule. Once a day in quiet hours it moves what the rules find. Nothing is ever deleted: each item goes to the holding folder and can be put back. Turned on or turned off. | Turned off |

![Library clean-up's Rules, with Move items each day, turned off, outlined](../../images/plugins/library-cleanup/settings-1-rules.png)

## Buttons

These are on Library clean-up's page.

- **Preview again** works out **Preview** again straight away, in the background. The page updates by itself.
- **Put back**, beside an item on **Holding folder**, returns it to the same folder. Reelix follows it again exactly as before (the same episodes), and Jellyfin is told, so it is back in your library within a minute. If something else is in its place now, it stays in the holding folder and the page says so.
- **Run now** in **System**, then **Jobs**, beside **Move items to the holding folder**, runs the move straight away. It works only when **Move items each day** is on.

## Things to note

- To keep a film for good, add the keep tag to it in Jellyfin: open the film, choose **Edit metadata**, and add `keep` under **Tags**.
- "Everyone" means each person who can sign in to Jellyfin. If someone never watches, add them to **People to leave out**, or **Films watched by everyone** never finds anything.
- A run moves up to 200 items, within 50 minutes; the next run carries on.
- An item moves to `media/.holding/library-cleanup`, keeping the folders it was in: `media/movies/A Film (2001)` goes to `media/.holding/library-cleanup/movies/A Film (2001)`. A film with no folder of its own moves with its subtitles and the other files that share its name.
- A move is a rename inside the media folder, so it is instant and needs no free space. A move that would have to copy is not made, and something with the same name already in the holding folder is never overwritten.
- It never deletes. The space is still used until you delete a folder in `media/.holding/library-cleanup` yourself, with your computer's file manager or a terminal.
- Settings are kept when you update or turn it off, and when you remove it they stay in its folder.

## Find out more

- [Install](../library-cleanup/install.md)
- [Dashboard card](../library-cleanup/dashboard-card.md)
- [Problems](../library-cleanup/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
