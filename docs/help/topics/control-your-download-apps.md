[Help centre](../README.md) · Everyday use · how-to
<!-- help: use / library -->

# Change your download apps' settings

You can change the settings of your download apps, qBittorrent, SABnzbd and NZBGet, from Starboard, without opening their own pages. Starboard writes each
change into the app, reads it back and says what changed, with a keyboard and a screen reader in mind.

## Before you begin

- The app is in Starboard with its API key. Read [Add an app](add-an-app.md) and
  [Find an app's API key](find-an-api-key.md#where-each-app-keeps-its-key).
- qBittorrent must be version 5.2 or later, because older versions have no API key.

## qBittorrent

1. Go to **Settings**, then **Find and download**, then **Download apps**.
2. In **Folders**, choose the **Downloads folder**. To keep downloads in progress apart, turn on
   **Keep downloads in progress in another folder** and choose that folder. Select **Save changes**.

   ![qBittorrent's settings, Folders, with Downloads folder (step 2) outlined, with example data](../images/control-your-download-apps-1-folder.png)

3. In **Queueing**, choose how many torrents run at once. The rest wait their turn. 0 means no limit.

   ![qBittorrent's settings, with the Queueing tab (step 3) outlined and its settings below, with example data](../images/control-your-download-apps-2-queueing.png)

4. In **Seeding limits**, choose when a finished torrent stops sharing: at a share ratio, after a time, or both. Then
   choose what qBittorrent does when a torrent reaches a limit. One choice deletes the torrent's files, so Starboard
   asks for your password before it changes.

Each folder is the path inside qBittorrent's container, such as /data/downloads. **Browse** shows the
folders on your server and gives back the right one.

## SABnzbd and NZBGet

1. Go to **Settings**, then **Find and download**, then **Usenet**.
2. Under **Folders**, choose the **Finished downloads folder**, the **Downloads in progress folder** and the
   **Watched folder**. Starboard saves each change at once and reads it back. If the app could not use a folder,
   Starboard says so.
3. Under **News servers**, select **Read the news servers**. Each server shows its port, its encryption and its
   connections.

   ![Settings, Usenet, Administration, with Read the news servers (step 3) outlined, with example data](../images/control-your-download-apps-3-servers.png)

4. To add one, select **Add a news server** and enter the details your Usenet provider gave you. Select **Test**: the
   app signs in to the server and says whether it worked.
5. Select **Save changes**. Starboard asks for your password.
6. To change a server, select **Change** beside it. Leave the password as it is to keep the saved one.
7. To check a saved server, select **Test** beside it.

The app keeps each news server's password. Starboard never shows it again.

### Pause SABnzbd when the disk is nearly full

A full disk can stop your other apps, and a small server fills up fast. On the SABnzbd folders page, under
**Disk space**, set **Pause when free space is under**, such as 20 GB. SABnzbd pauses downloading when the downloads in
progress folder has less free space than this.

0, the default, means it never pauses. When you have made room, resume SABnzbd.

## Categories and their folders

Reelix sends each download with a category, such as films or series. Each category can have its own folder.

1. On the app's page, under **Administration**, select **Read the categories**.
2. To add one, select **Add a category**, enter its name and, if you like, its folder. Leave the folder empty to use the
   app's own downloads folder and the category's name.
3. To give a category another folder, select **Change** beside it. A category cannot be renamed. SABnzbd keeps
   category names in small letters.
4. To remove a category, select **Remove**. Starboard asks for your password. Downloads in it stay where they are.

## Things to note

- Starboard asks the apps only when you open a page or a part, and when you change something. It does nothing in the
  background.
- Apps that Reelix uses still need the same category names in Reelix. Change them together, or keep the names
  Starboard set up.

## If it does not work

- **The page says the app did not answer:** check that the app is running, then open the page again.
- **A folder does not stay:** the app could not make or reach it. Choose a folder inside one of the app's own folders.

## Find out more

- [Limit how fast your downloads go](set-speed-limits.md)
- [Download only at certain hours](set-download-hours.md)
- [Choose a Usenet provider](choose-a-usenet-provider.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
