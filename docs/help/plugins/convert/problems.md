# Convert: Problems
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Find what is wrong with Convert, then follow the numbered answer.

```flow
title: Find your answer
start: Convert is not working as it should
q: What does its page say?
  Did not start -> 1
  Needs an update -> 2
  Active, but something is wrong -> q2
q2: What is wrong?
  Nothing is converted -> 3
  A file was kept as it was -> 4
  A converted file has poor picture or sound -> 5
  The media folder is filling up -> 6
1: Start it again #start-it-again
2: Update it or update Starboard #update-it-or-update-starboard
3: Check it is on and in its hours #check-it-is-on-and-in-its-hours
4: Read why it was kept #read-why-it-was-kept
5: Put the original back #put-the-original-back
6: Empty the holding folder yourself #empty-the-holding-folder-yourself
```

## Start it again

Its page says **Did not start** when Convert did not start, or stopped answering.

1. On its page, read the message under its state: it says why it stopped.
2. Select **Try again**.
3. Still failing: go to **System**, then **Logs**, and find its name.

## Update it or update Starboard

Your Starboard's plug-in API is outside what this version works with, so Starboard stopped it.

1. Select **Check for an update** on its page.
2. If there is none, update Starboard.

## Check it is on and in its hours

1. Check **Convert files** is on, and **Films** or **Series**.
2. Check the time now is between **Start from** and **Start nothing after**. The card says "Waits for" and the start time when it is not.
3. Open **Last files tried**. It skips files already HEVC or AV1, under 200 MB, or changed in the last hour. It skips files over 1080p unless **4K files** is on.

## Read why it was kept

Open **Last files tried**. Each file says why, such as "Saved only 12%, less than 20%" or "VMAF 89.5, under 93". The original was not changed. Each file is tried once.

## Put the original back

1. Open **Holding folder** and find the file.
2. Select **Put back**. The original returns to where it was, and the converted copy moves to `media/.holding/convert/.replaced`.
3. To stop the same thing happening again, raise **Keep only with a VMAF score of at least**.

## Empty the holding folder yourself

Convert never deletes an original. Once you are happy with the converted files, delete their originals from `media/.holding/convert` yourself. Until then they use the same room as before.

## Find out more

- [Settings](../convert/settings.md)
- [Install](../convert/install.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
