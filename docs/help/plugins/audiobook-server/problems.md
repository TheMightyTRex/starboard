# Audiobook server: Problems
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Find what is wrong with Audiobook server, then follow the numbered answer.

```flow
title: Find your answer
start: Audiobook server is not working as it should
q: What does its page say?
  Did not start -> 1
  Needs an update -> 2
  Active, but something is wrong -> q2
q2: What is wrong?
  The card says No folder -> 3
  A book is missing or split up -> 4
  My app cannot reach the address -> 5
1: Start it again #start-it-again
2: Update it or update Starboard #update-it-or-update-starboard
3: Make the audiobooks folder #make-the-audiobooks-folder
4: Put the book in its own folder #put-the-book-in-its-own-folder
5: Reach it from your app #reach-it-from-your-app
```

## Start it again

Its page says **Did not start** when it did not start, or stopped answering.

1. On its page, read the message under its state: it says why it stopped.
2. Select **Try again**.
3. Still failing: go to **System**, then **Logs**, and find its name.

## Update it or update Starboard

Your Starboard's plug-in API is outside what this version works with, so Starboard stopped it.

1. Select **Check for an update** on its page.
2. If there is none, update Starboard.

## Make the audiobooks folder

The card says **No folder** when there is no `audiobooks` folder in your media folder.

1. Make a folder called `audiobooks` in your media folder, with a folder for each author.
2. Select **Scan now** on its page.

## Put the book in its own folder

Each folder with sound files is one book, and a file straight in an author's folder is a book of its own.

1. Put all the parts of one book in one folder: `Author/Title/`.
2. Select **Scan now**.

## Reach it from your app

1. Copy the address again from **Address for your listening app**: the port may have changed.
2. Check the phone or computer is on your home network, not mobile data.
3. Add it as an OPDS catalogue in the app, with no user name or password.

## Find out more

- [Settings](../audiobook-server/settings.md)
- [Install](../audiobook-server/install.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
