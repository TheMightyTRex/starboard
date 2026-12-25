# Lingarr: Problems
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Find what is wrong with Lingarr, then follow the numbered answer.

```flow
title: Find your answer
start: Lingarr is not working as it should
q: What does its page say?
  Did not start -> 1
  Needs an update -> 2
  Active, but something is wrong -> q2
q2: What is wrong?
  The card says No Reelix -> 3
  The card says Choose a language -> 4
  A film has no translated subtitle -> 5
  A translation failed -> 6
1: Start it again #start-it-again
2: Update it or update Starboard #update-it-or-update-starboard
3: Add Reelix to Starboard #add-reelix-to-starboard
4: Choose a language #choose-a-language
5: Find why a film has no translation #find-why-a-film-has-no-translation
6: When a translation fails #when-a-translation-fails
```

## Start it again

Its page says **Did not start** when Lingarr did not start, or stopped answering.

1. On Lingarr's page, read the message under its state: it says why it stopped.
2. Select **Try again**.
3. If it stopped soon after an update, select **Roll back to** and the version you had. Read [Updates](../lingarr/updates.md).
4. Still failing: go to **System**, then **Logs**, and find its name.

## Update it or update Starboard

Your Starboard's plug-in API is outside what this version of Lingarr works with, so Starboard stopped it.

1. Select **Check for an update** on its page.
2. If there is none, update Starboard. Read [Update Starboard](../../topics/update-starboard.md).

## Add Reelix to Starboard

The card says "Starboard has no Reelix key to give yet: add Reelix in Settings, Apps."

1. Go to **Settings**, then **Apps**.
2. Add Reelix, or check it has its API key.
3. Wait up to 5 minutes: Starboard gives Lingarr Reelix's address and key by itself.

## Choose a language

1. On Lingarr's page, under **Translating**, choose **Translate into**.
2. Select **Save**.
3. Wait up to 5 minutes. The first time, the engine fetches the language, about 200 MB.

## Find why a film has no translation

1. Check the film has an English subtitle file beside it, named with `.en`, such as `Film (2020).en.srt`. Lingarr translates from English only.
2. Check the film is in Reelix and has its file. Lingarr reads Reelix each night at 04:00.
3. Select **Translate now**. It asks for up to 10 films at a time, so select it again when those are done.
4. If **Translate new subtitles by itself** is off, new films wait for **Translate now**.

## When a translation fails

1. Wait a minute and select **Translate now** again: the engine may still have been fetching the language.
2. Check Lingarr's **State** says **Active**, and that the engine started: go to **System**, then **Logs**, and find `plugin-lingarr-engine`.
3. If the engine stopped for want of memory, its log says so. Translate fewer at a time: turn off **Translate new subtitles by itself** and use **Translate now**.

## Report a problem

If none of these helps, tell its maker, with what its page and the card say: [the plug-ins' issues on GitHub](https://github.com/TheMightyTRex/starboard-plugins/issues).

## Find out more

- [Settings](../lingarr/settings.md)
- [Updates](../lingarr/updates.md)
- [If a plug-in will not add, in Starboard's help](../../topics/add-a-plugin.md#if-it-does-not-work)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
