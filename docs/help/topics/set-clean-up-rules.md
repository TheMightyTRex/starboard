[Help centre](../README.md) · Apps · how-to
<!-- help: use / apps -->

# Set clean-up rules for Janitorr

Janitorr removes films and series seasons a set number of days after they came in to Reelix, so your disks do not
fill up. Starboard keeps it on preview only until you say otherwise. A preview lists exactly what the rules would
remove, and what Janitorr removes goes to Reelix's recycle bin, so you can put it back.

## Before you begin

- Janitorr is on your server. New installs no longer include it: the Library clean-up plug-in does the same job and
  moves files to a holding folder.
- Reelix and Jellyfin are on your dashboard with their keys. Read [Find an app's API key](find-an-api-key.md).
- Reelix has a recycle bin. Read [Change Reelix's settings in Starboard](change-reelix-settings.md): it is in
  **Files**.

## Steps

1. Go to **Settings**, then search for **Clean-up rules**.
2. Select **Change the rules**. Choose how many days films and series seasons stay. Then choose whether Janitorr
   removes them whenever they reach that age, or only while free space is low. Select **Save changes**.

   ![Clean-up rules, with Change the rules (step 2) outlined, with example data](../images/set-clean-up-rules-1-change.png)

3. Select **Make a preview**. Starboard runs a copy of Janitorr once, on preview only, and lists each film and
   season the rules would remove. Nothing is changed. This takes about a minute.

   ![Clean-up rules, with Make a preview (step 3) outlined, with example data](../images/set-clean-up-rules-2-preview.png)

4. Check the list. To keep something, give it a keep tag in Reelix (at first **janitorr_keep**), or mark it
   as a favourite in Jellyfin. Then make a new preview.

   In **Change the rules** you can add more tags and choose whose favourites count.
5. When the list is right, under **Removing files**, choose **Remove files**. Starboard says what will happen
   and asks for your password.

   ![Clean-up rules, Removing files, with Remove files (step 5) outlined, with example data](../images/set-clean-up-rules-3-remove.png)

Janitorr then runs at once, and again every hour.

## Things to note

- Janitorr deletes only the files. The film or series stays in Reelix, no longer followed, so Reelix does not
  download it again.
- Removed files go to Reelix's recycle bin. Reelix keeps them for the number of days set in **Files**, or until you
  empty it when that is 0.
- Jellyfin is never asked to delete anything, and nothing is added to an exclusion list.
- A file that a torrent still shares is kept.
- Janitorr has no rule for a folder. To keep a whole folder, give what is in it a keep tag in Reelix.
- Changing the rules puts Janitorr back on preview only. Make a new preview, then choose **Remove files** again.
- Removing files needs a preview of the same rules from the last day.
- Janitorr counts from when each film or season came in, not from when it was last watched.
- Starboard writes Janitorr's whole settings file. A file you wrote yourself is kept once beside it as
  `application.yml.before-starboard`.

## If it does not work

- **Janitorr is not installed:** there is no Janitorr container on this server.
- **Reelix has no recycle bin:** set one in **Settings**, **Apps**, **Reelix**, **Files**. Until then Janitorr stays
  on preview only.
- **The preview did not finish:** the page shows what Janitorr said. Check that Reelix and Jellyfin are running, then
  make a new preview.

## Find out more

- [Change Reelix's settings in Starboard](change-reelix-settings.md)
- [Find an app's API key](find-an-api-key.md)
- [Read the log and report a problem](read-the-log.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
