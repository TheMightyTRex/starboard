[Help centre](../README.md) · Install and update · how-to
<!-- help: use / updates -->

# Go back to an earlier version

If a new version of Starboard causes you a problem, go back to an earlier one with one command. Your settings are
backed up first, and you can update again when you are ready.

## Before you begin

- A terminal open on the server. Read [The terminal: entering commands](../basics/the-terminal.md).
- Know which version you had before, such as `v0.7.2`. The steps show how to list the versions.

## Steps if you used the installer

![Settings, Keep it healthy, Backups, Restore, with Go back to an earlier version outlined, with example data](../images/go-back-to-an-earlier-version-1-page.png)

1. Go to the Starboard folder:

   ```bash
   cd ~/starboard
   ```

2. List the versions you can go back to. The newest is last:

   ```bash
   git tag -l 'v*' --sort=v:refname
   ```

3. Install the version you want. Put its name in place of `v0.7.2`, with the `v` at the start:

   ```bash
   ./update.sh --to v0.7.2
   ```

   The updater backs up your settings, installs that version and restarts Starboard. The last line says "Updated to"
   and the version you chose.

   ![Go back to an earlier version, with the button that copies the command outlined, with example data](../images/go-back-to-an-earlier-version-2-copy.png)

4. Reload Starboard in your browser.

   ![Settings, Keep it healthy, Backups, Restore, with the choice of how many versions to keep outlined, with example data](../images/go-back-to-an-earlier-version-3-versions.png)

## Steps if you used the ready-made image

1. Go to the folder that holds `compose.image.yaml`:

   ```bash
   cd ~/starboard
   ```

2. Open the Compose file in the text editor nano:

   ```bash
   nano compose.image.yaml
   ```

3. Find the line that starts `image: ghcr.io/themightytrex/starboard:`. Change the word after the last colon, usually
   `latest`, to the version you want, without the `v`. For example:

   ```
   image: ghcr.io/themightytrex/starboard:0.7.2
   ```

4. Save with **Ctrl** and **O**, then Enter. Leave nano with **Ctrl** and **X**.
5. Download that version:

   ```bash
   docker compose -f compose.image.yaml pull
   ```

6. Start Starboard with it:

   ```bash
   docker compose -f compose.image.yaml up -d
   ```

## Go back to a version before 0.40.0

Starboard 0.40.0 changed how your settings are stored on purpose, and older versions may not understand them. You can still go back to a version before 0.40.0, such as `v0.31.0`, as usual, but some settings may then not match or be
ignored. The safe way is to put back the backup of your settings that the update to 0.40.0 saved. Settings you changed
after that update are lost when you do.

1. List the backups in the Starboard folder. The update to 0.40.0 saved the one made before it. Its name ends with
   the short code of the version you had then:

   ```bash
   ls -t backups
   ```

2. Go back and put that backup in place, with one command. This is the safe way. Put the version you want in place of `v0.31.0` and the name
   of the backup in place of the example:

   ```bash
   ./update.sh --to v0.31.0 --restore backups/starboard-data-2026-11-30-093000-a1b2c3d.tar.gz
   ```

   With `--restore`, the updater first saves the settings you have now, so nothing is lost, then installs that
   version and puts the backup back. The settings you had when you went back stay in the folder `data.failed-update`.
   Without `--restore`, the updater warns you in plain words that your settings may not match. It saves a fresh backup of them and goes on to install that version.

3. Reload Starboard in your browser.

Starboard 0.31.0 is the oldest version that can update to 0.40.0. If you have an older one, update to 0.31.0 first.
Read [Update Starboard](update-starboard.md#update-to-0400-from-an-older-version).

## Go forward again

- **With the installer:** run `./update.sh` on its own. It installs the newest release.
- **With the ready-made image:** change the version in the `image:` line back to `latest`, then run the commands in
  Steps 5 and 6 again.

## Going back for Reelix, apps and plug-ins

- **Starboard:** when a new version does not start, Starboard goes back by itself, whether you used **Update now**,
  the automatic update or `./update.sh`. Going back later is done on the server, with the steps on this page.
- **Reelix:** when its automatic update, or an update through Starboard's API, is not healthy within five minutes,
  Starboard puts the version before back by itself. Its settings from before are in `reelix-before-update.tgz`
  beside the set-up files. Read [Updates for Reelix](update-your-apps.md#updates-for-reelix).
- **Your other apps:** an update through Starboard's API goes back by itself when the new version does not run
  within two minutes. Read [Update your apps](update-your-apps.md#update-from-a-script-or-an-ai-assistant).
- **Plug-ins:** select **Roll back to** on the plug-in's page at any time, with no download, and its settings go back
  to how they were. A plug-in also goes back by itself when its new version does not start or answer. Read
  [Roll back to the version you had](update-a-plugin.md#roll-back-to-the-version-you-had).

## Things to note

- Staying on an older version means you miss fixes, including security fixes. Go forward again once the problem is
  solved.
- A newer version can change how settings are stored; when it does, Starboard keeps a copy of the old settings in
  `data/backups` first. If something is wrong on the older version, put back the backup from before the update: read
  [If it does not work](#if-it-does-not-work). From 0.40.0, going back past it is safest with that backup: read [Go
  back to a version before 0.40.0](#go-back-to-a-version-before-0400).
- Tell the people who make Starboard what went wrong, so it can be fixed. Read
  [Read the log and report a problem](read-the-log.md).

## If it does not work

- **"Stopped: there is no release called":** the version name is wrong. Check it in the list from Step 2, including the
  `v` at the start.
- **Settings are wrong on the older version (installer):** each update saved your `data` folder in the `backups` folder. The file is named with the date and time, such as `starboard-data-2026-11-01-093000-a1b2c3d.tar.gz`. To put
  one back:
  1. List the backups. The names include the date and time:

     ```bash
     ls backups
     ```

  2. Stop Starboard:

     ```bash
     docker compose down
     ```

  3. Move the current settings aside, so nothing is lost:

     ```bash
     mv data data.newer
     ```

  4. Unpack the backup from before the update that caused the problem. The newest backup was made when you went
     back, so use the one before it. Put its file name in place of the example:

     ```bash
     tar -xzf backups/starboard-data-2026-11-01-093000-a1b2c3d.tar.gz
     ```

  5. Start Starboard again:

     ```bash
     docker compose up -d
     ```

  The backup holds your settings, without posters, icons, logs or the Library's lists. Starboard fetches the
  pictures and makes the lists again as you open each page. The logs from before are in `data.newer/logs`.

  If you installed with `--native`, use `systemctl --user stop starboard` and `systemctl --user start starboard` in
  place of the two docker commands.
- **Settings are wrong on the older version (ready-made image):** do the same with the copy you made before updating,
  `starboard-data-before-update.tar.gz`. Use the commands `docker compose -f compose.image.yaml down` and `docker
  compose -f compose.image.yaml up -d`.

## Find out more

- [Update a plug-in and roll it back](update-a-plugin.md)
- [Update Starboard](update-starboard.md)
- [Back up and restore Starboard's settings](back-up-settings.md)
- [Restore a saved copy of your settings](restore-a-saved-copy.md)
- [Read the log and report a problem](read-the-log.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
