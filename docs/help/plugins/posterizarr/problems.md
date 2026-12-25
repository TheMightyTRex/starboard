# Posterizarr: Problems
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Find what is wrong with Posterizarr, then follow the numbered answer.

```flow
title: Find your answer
start: Posterizarr is not working as it should
q: What does its page say?
  Did not start -> 1
  Needs an update -> 2
  Active, but something is wrong -> q2
q2: What is wrong?
  The card says Off -> 3
  The card says Needs a TMDB token -> 4
  The card says No Jellyfin -> 5
  An item still has no artwork -> 6
  Its page does not open -> 7
1: Start it again #start-it-again
2: Update it or update Starboard #update-it-or-update-starboard
3: Turn on Make posters #turn-on-make-posters
4: Add a TMDB token #add-a-tmdb-token
5: Add Jellyfin to Starboard #add-jellyfin-to-starboard
6: Find why an item has no artwork #find-why-an-item-has-no-artwork
7: Open its page #open-its-page
```

## Start it again

Its page says **Did not start** when Posterizarr did not start, or stopped answering.

1. On Posterizarr's page, read the message under its state: it says why it stopped.
2. Select **Try again**.
3. If it stopped soon after an update, select **Roll back to** and the version you had. Read [Updates](../posterizarr/updates.md).
4. Still failing: go to **System**, then **Logs**, and find its name.

## Update it or update Starboard

Your Starboard's plug-in API is outside what this version of Posterizarr works with, so Starboard stopped it.

1. Select **Check for an update** on its page.
2. If there is none, update Starboard. Read [Update Starboard](../../topics/update-starboard.md).

## Turn on Make posters

Posterizarr does nothing until you turn it on.

1. On Posterizarr's page, under **Posters**, turn on **Make posters**.
2. Select **Save**.
3. Select **Run now**, or wait for the nightly hour.

## Add a TMDB token

1. Make a free account at themoviedb.org.
2. In its **Settings**, then **API**, copy the **API Read Access Token**, the long one.
3. On Posterizarr's page, under **Artwork sources**, paste it into **TMDB read access token** and select **Save**.

## Add Jellyfin to Starboard

The card says "Starboard has no Jellyfin to give yet: add Jellyfin in Settings, Apps."

1. Go to **Settings**, then **Apps**.
2. Add Jellyfin, or check it has its API key.
3. Wait up to 5 minutes: Starboard gives Posterizarr Jellyfin's address and key by itself.

## Find why an item has no artwork

1. Wait for the next run: a new film or series gets artwork on the run after Jellyfin adds it.
2. Check the item has its TMDB number in Jellyfin. Posterizarr finds artwork by it.
3. Open Posterizarr's page and its **Assets** list: items without artwork are listed there, and you can choose a picture by hand.

## Open its page

Posterizarr's page is on your home network, at this computer's address and the port Starboard chose for it. The port is not always 8000.

1. Check Posterizarr's page says **Active**.
2. Open **Sign in to Posterizarr** on its page for the user name and password.
3. Under **Its web page**, select **Open Posterizarr**, and sign in.
4. Open it from a device on your home network. It does not open from away from home.

## Report a problem

If none of these helps, tell its maker, with what its page and the card say: [the plug-ins' issues on GitHub](https://github.com/TheMightyTRex/starboard-plugins/issues).

## Find out more

- [Settings](../posterizarr/settings.md)
- [Updates](../posterizarr/updates.md)
- [If a plug-in will not add, in Starboard's help](../../topics/add-a-plugin.md#if-it-does-not-work)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
