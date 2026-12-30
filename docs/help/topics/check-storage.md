[Help centre](../README.md) · Your server · how-to
<!-- help: use / server -->

# Check free space and what is using it

The Storage page shows how full each of your folders or disks is. It can sort the space by type, such as TV, films and
books. Use it to find out how much room is left before a disk fills up.

## Before you begin

Starboard can only read the folders you gave it. It reads them but never changes them. Give them in one of
these ways:

- **With the installer:** run `./install.sh` again and answer Yes to **Choose folders to show?** Enter each
  folder as a name and a path, such as `Media=/mnt/media`, one per line. An empty line finishes. Read
  [Change what Starboard can access](change-what-starboard-can-access.md#change-access-with-the-installer).
- **With the ready-made image:** take the `#` off the Storage lines in `compose.image.yaml`. Read
  [Change what Starboard can access](change-what-starboard-can-access.md#if-you-used-the-ready-made-image).

## Steps

1. Go to **Your server**, then **Storage**.
2. Read the tiles: **Total space**, how much is **Used**, and how many folders are over 90% full.

   ![System, Storage, with the tiles (step 2) outlined, with example data](../images/check-storage-1-tiles.png)

3. Find each folder in the list, fullest first. Each one says **Healthy**, **Nearly full** or **Not found**.

   ![System, Storage, with the list of folders and their state (step 3) outlined, with example data](../images/check-storage-2-folder.png)

4. Select a folder to read its path, its file system, and how much is used and free.

### Sort the space by type

1. On the Storage page, find **What is using the space**.
2. Select **Sort by type now**. The button says **Sorting by type…** while Starboard reads the folders.

   ![What is using the space, with Sort by type (step 2) outlined, with example data](../images/check-storage-3-sort.png)

3. Wait. A large disk can take a few minutes. The charts then show the space by type, with free space.

To sort again later, select **Sort by type again**.

## Things to note

- Sorting by type reads every file name in your folders, so it runs only when you choose. To run it on a
  schedule, change **Work out what uses the space** in **Settings**, **General**, **Performance**, under
  **More settings**. Read [Make Starboard use less of your server](make-starboard-lighter.md#background-work).
- **Space used over time** needs **Daily record of used space** active in the same place. It shows a forecast of
  when the space runs out, after a week of readings.
- **Disks in the pool** lists each disk in the pool, fullest first. Read
  [What a disk pool is](../basics/what-is-a-drive-pool.md).
- **Disks in this computer** lists every disk and where it is used. It needs Disk health set up. Read
  [Check your disks' health](check-disk-health.md).
- A file shared by a download and the library counts once, for the library.
- A disk with a Windows file system, such as NTFS, is marked as slower on Linux.

## If it does not work

- **No folders set up yet:** Starboard has no folders to show. Give it some as in [Before you begin](#before-you-begin).
- **Starboard cannot find this folder:** the folder is missing, or not shared with Starboard. Check the path,
  then run `./install.sh` again or check `compose.image.yaml`.
- **Sorting by type is inactive:** **Work out what uses the space** is set to **Off** in **Settings**,
  **Performance**, under **More settings**.
- **Nearly full:** free some space or add a disk before it fills. Downloads stop when there is no room. To be
  told before this happens, read [Turn on alerts](activate-alerts.md#choose-what-to-alert-on).

## Find out more

- [Check your disks' health](check-disk-health.md)
- [Add a disk to the pool](add-a-drive-to-the-pool.md)
- [Make Starboard use less of your server](make-starboard-lighter.md)
- [Change what Starboard can access](change-what-starboard-can-access.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
