[Help centre](../README.md) · Jellyfin and Audiobookshelf · how-to
<!-- help: use / media -->

# Run your media server from Starboard

Starboard can do the everyday jobs of Jellyfin, Plex and Emby, so you seldom need to open the server's own dashboard.
What it can do comes from what each server's own interface allows. Where a server cannot do a job through that
interface, or Starboard does not do it yet, the page says so. It links to the server's own page.

## Before you begin

- Add the media server in **Manage apps** with its address and key, and make it the one in use. Read
  [Choose your media server](choose-your-media-server.md).
- Starboard reads the server only when you ask. Opening the page asks it nothing.

## Read and run the server

1. Go to **Settings**, then **Watch and listen**, then the tab named for your media server.
   ![Settings, Watch and listen, Media server, with the Jellyfin tab (step 1) outlined, with example data](../images/run-your-media-server-from-starboard-1-tab.png)
2. Find **Administration**. It starts with the **Version** row: the version the server runs and what the last update check found. Then it has a part for each thing the server lets Starboard do. These parts are the same for every app Starboard runs this way.
   ![The Jellyfin page on its Administration tab, with the Administration heading (step 2) outlined, with example data](../images/run-your-media-server-from-starboard-2-administration.png)
3. Select the button of the part you want, such as **Read the libraries**. Starboard asks the server and shows the answer.
   ![Administration, with the Read the libraries button (step 3) outlined, with example data](../images/run-your-media-server-from-starboard-3-read.png)
4. To act, use the buttons in the list:
   - **Scan** beside a library asks the server to check for new and changed files. **Scan every library** does all of them.
   - **Refresh everything** asks you first, because the server reads every file and picture again and this can take a long time.
   - **Add a library** opens a slide-out. Enter its name, choose what it holds and choose its folder, then choose **Save changes**. Starboard asks
     first, then the server adds the library and scans the folder.
   - **Change** beside a library sets its name and folders the same way. Items in a folder you take away leave the
     library, and the files stay on the disk.
   - **Remove** beside a library asks first, then asks for your Starboard password. The server forgets the library and what people watched in
     it. The files in its folders stay on the disk.
   - **Empty the trash** (Plex) beside a library, or for every library, makes Plex forget the items whose files have gone. It asks first.
   - **Run now** beside a scheduled task starts it at once. For Plex, the maintenance tasks also list **Clean old bundles now** and **Optimise the database now**.
   - **Change when** beside a scheduled task sets when it runs. It can run at a set time every day or on one day a week, or every few hours.
     It can also run when the server starts, or only when you run it. A task that ran at more than one time keeps only the one you set.
   - Change when keeps the longest time a run may take, when the server sets one.
   - Under **Now playing**, choose **Read what is playing**, then tick a stream and choose **Stop**. It asks first. The stream ends for the person watching, and their device stays signed in.
   - **Show the end** beside a log file shows its last 300 lines.
   - Under **People**, choose **Read the people**, then search by name and tick one or more people. A bar appears with **Pause**, **Resume**,
     **Make administrator**, **End administrator**, **Remove** and **Change access**. **Remove** asks first, then asks for your Starboard password, because the server deletes the account and what it
     has watched. Starboard never leaves the server without an administrator who can sign in: a change that would is refused before anything is sent.
   - **Change access** in the same bar opens a slide-out for the people you ticked. Choose the libraries they can use and the highest rating
     they can watch. Then choose whether they can download or delete, and the most streams at once, and choose **Save changes**. Starboard
     asks first and changes nothing else about the account.
     ![The People part after Read the people, with the Search people box (step 4) outlined and five example accounts listed, with example data](../images/run-your-media-server-from-starboard-4-people.png)
     ![Two people ticked in the People list, with the bar of Pause, Resume, Make administrator, End administrator and Remove (step 4) outlined, with example data](../images/run-your-media-server-from-starboard-5-choose.png)
     ![The question asked before Remove, with the dialog (step 4) outlined, with example data](../images/run-your-media-server-from-starboard-6-remove.png)
   - **Video conversion**, **Network and remote access** and **Server name and sign-in message** are a few settings. Each choice applies at once, with a note beside it. Remote access and UPnP ask first, because turning them off can cut people off.
   - **Devices** and **API keys** are lists you tick. **Sign out** and **Revoke** ask first, and **Revoke** also asks for your Starboard password. Starboard never shows a key, only the app it was made for, and you cannot choose the key it uses itself.
   - **Back up now** under **Backups** asks the server to back up its own data. Restoring one stays in the server's own page, because a restore restarts the server.
5. Starboard says what it asked in a message under the heading. After a change, it reads the list again. It says the old and new state of each one, such as "Sam: active before, paused now". Each change is written to the audit log in **Settings**, **Security**.

## What each part shows

| Part | Jellyfin | Emby | Plex |
|---|---|---|---|
| Libraries | Name, kind and folders, with add, change and remove | Name, kind and folders, with add, change and remove | Name, kind, folders and number of items, with empty the trash |
| Scheduled tasks | Name, group, when it runs and its last result, with change when | Name, group, when it runs and its last result, with change when | The maintenance tasks and whether each is on, with clean old bundles and optimise the database now |
| Activity | Sign-ins, plays and changes | The same | What was watched, and by whom |
| Logs | The server's log files | The same | Not offered: Plex makes logs as a zip file in its own page |
| Video conversion | The hardware, hardware encoding, tone mapping and throttling | Not offered: Starboard has this ready and keeps it off until it is tried on a real Emby | Not offered: Plex sets it in its own settings |
| Devices | App, version and last active, with sign out | The same | Not offered: Plex lists devices at plex.tv |
| Network and remote access | Remote access and UPnP, with the ports shown | Not offered yet | Not offered: Plex holds remote access at plex.tv |
| API keys | The app each key was made for, with revoke | Not offered yet | Not offered: Plex has no keys in the server |
| Server name and sign-in message | Both, changed at once | Not offered yet | Not offered |
| Backups | List and make one (Jellyfin 10.11 or later) | Not offered: Emby has none through its interface | Not offered |
| People | Name, rights, last active and state, with pause, resume, administrator, access and remove | The same | Not offered: Plex keeps accounts at plex.tv |
| Now playing | What is playing, on which device, and whether it is converting, with stop | Not offered yet | The same, and stop needs Plex Pass |

## Audiobookshelf

**Settings**, then **Watch and listen**, then **Audiobooks** has the same **Administration** parts, for what Audiobookshelf allows:

- **Libraries:** each library with its kind, folders and how many items it holds. **Scan** finds new and changed files.
- **Add a library** and **Change** ask for the name and folders, as named inside Audiobookshelf, such as /media/audiobooks.
  Starboard checks that Audiobookshelf can reach each folder first.
- **Remove** needs your Starboard password. The files stay on the disk.
- **Scheduled tasks:** the backup and each library's scan, with when each runs. **Run now** starts one.
- **Change when** sets a time on every day or one day a week, or only when you run it. For the backup, it also sets how
  many backups Audiobookshelf keeps.
- **Backups:** Audiobookshelf's own backups, newest first, with **Back up now**. A restore replaces everything and restarts
  Audiobookshelf, so it stays in Audiobookshelf's own page.

## Tdarr and Dispatcharr

**Settings**, then **Watch and listen**, then **Video conversion** has **Administration** under its own settings:

- **Libraries:** **Scan** finds new and changed files in one library, and **Scan every library** in all of them.
- **Scheduled tasks:** **Convert and check files** shows whether Tdarr is working. **Pause** stops it starting new work;
  what is running finishes. **Resume** lets it start again.
- **Try failed files again** shows how many conversions and health checks failed, and puts them back in Tdarr's queue.

**Settings**, then **Watch and listen**, then **Live TV** has **Administration** too:

- **Backups:** Dispatcharr's own backups, newest first, with **Back up now**.
- **Scheduled tasks:** **Back up Dispatcharr** with when it runs. **Change when** sets every day or one day a week, the time and
  how many backups Dispatcharr keeps. A restore restarts Dispatcharr, so it stays in Dispatcharr's own page.

## Kavita

Kavita runs as a plug-in. Its page, under **Settings**, then **Watch and listen**, then **Kavita**, has the same **Administration** parts:

- **Libraries:** each library with its kind and folders. **Scan** finds new and changed files.
- **Add a library** and **Change** ask for the name and folders, as named inside Kavita, such as /media/books/manga.
  Starboard checks that Kavita can reach each folder first.
- **Remove** needs your Starboard password. Kavita reads your media folder only, so no file is touched.
- **Scheduled tasks:** the scan, the backup and the clean-up, with how often each runs, and two jobs you run yourself.
  **Change when** sets every day, every week or only when you run it. Kavita picks the time of day.

## Wizarr and Seerr

The Wizarr plug-in's page has **Administration**. Starboard uses the Wizarr API key you saved in the plug-in's settings:

- **People:** the accounts people made with a Wizarr link, with when their access ends. **Change access** sets a last day, or no
  end. **Remove** needs your Starboard password and removes the account from the media server too.
- **Invitations:** each link, whether someone used it, and when it ends. **Remove** ends a link.
- **Make an invitation** asks how long the link works and whether it is for one person. It also asks how long their
  access lasts and which libraries they can use.
- To pause or resume an account, use **People** in Starboard, which pauses it on the media server itself.

The Seerr plug-in's page has **Administration** too, once Seerr is set up:

- **People:** **Add people from Jellyfin** brings in people who are not in Seerr yet. **Change access** sets what each
  person can do, such as request films or series. Seerr's owner keeps every right, and Starboard never removes it.
- **Scheduled tasks:** Seerr's jobs. **Run now** starts one; **Change when** picks how often it runs.
- **Notifications:** Discord, Slack, Telegram, Pushover, Gotify, ntfy or a webhook. Email stays in Seerr.
- **Change** fills one in and turns it on or off, and needs your Starboard password. Starboard never shows a token
  again. **Test** sends a message now.

## Where each job is done

The last part of **Administration**, **Where each job is done**, is a table of every administration job the server has. Each row is one of
four things:

- **In Starboard:** you can do it here.
- **Not in Starboard yet:** Starboard can do it through the server's interface, but has not been built to. Use the server's page, which the row links to.
- **In the server's own page:** it needs something Starboard cannot reach, such as a paid licence, so you do it in the server.
- **Not possible:** the server gives no way to do it through its interface. For Plex, people and sharing, remote access and devices are
  held by plex.tv, the Plex account service, which a person signs in to themselves.

Some jobs need a paid licence: hardware video conversion and Live TV need Emby Premiere or Plex Pass.

## If something goes wrong

- **The server did not answer:** check that it is running, and that its address and key are right in **Manage apps**. Then select the button again.
- **A part is missing:** the server does not give Starboard that part. **What each can do** on the same tab says why.
- **Plex or Emby behaves differently from this page:** Starboard has tried Emby's libraries, people, devices and
  when tasks run on a real Emby 4.10. It tried the other calls only against recorded answers from each server's documented interface. Say so on the Starboard
  Discord support server.

## Find out more

- [Choose your media server](choose-your-media-server.md)
- [Move to another media server](move-to-another-media-server.md)
- [Add the people who use your apps](add-the-people-who-use-your-apps.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
