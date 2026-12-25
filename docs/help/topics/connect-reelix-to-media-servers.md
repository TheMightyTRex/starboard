[Help centre](../README.md) · Apps · how-to
<!-- help: use / apps -->

# Connect Reelix to your media server

When Reelix adds a film, an episode or an audiobook, it can tell your media server and Audiobookshelf at once.
The new file then shows in them straight away, not at their next scan. Starboard connects them with the keys it
already has. Your media server is Jellyfin, Emby or Plex, whichever is in use on
[Choose your media server](choose-your-media-server.md).

## Before you begin

- Your media server (or Audiobookshelf) is on **Settings**, **Apps**, **Manage apps**, with its key. Plex uses a token instead of an API key. Read
  [Find an app's API key](find-an-api-key.md#where-each-app-keeps-its-key).
- You know Reelix's admin password. If Starboard set Reelix up, it is the same as your Starboard password.

## Steps

1. Go to **Settings**, then **Apps and plug-ins**, then **Reelix**.
2. Turn on **More settings** at the right of the heading.
3. Select the **Media servers** tab, then **Show media servers**. Enter your Reelix password, then select
   **Continue**.
4. Select **Connect Jellyfin**, **Connect Emby**, **Connect Plex** or **Connect Audiobookshelf**. Starboard adds it to Reelix with its key, and
   tests it.

   ![Media servers, with Connect Audiobookshelf (step 4) outlined, with example data](../images/connect-reelix-to-media-servers-1-connect.png)

5. Check that it shows **Connected**, and that the list under it shows it as **Working**.

   ![Media servers, with Jellyfin and Audiobookshelf both Connected, and the list of media servers, each Working (step 5), outlined, with example data](../images/connect-reelix-to-media-servers-2-connected.png)

6. To change the address or key Reelix uses, select **Edit** beside it in the list. Change the **URL** or the key.
7. Select **Test**, then **Save**.

   ![The Change Jellyfin panel, with URL (step 6) and Test (step 7) outlined, with example data](../images/connect-reelix-to-media-servers-3-change.png)

## Add the Plex watchlist

If Plex is your media server, Reelix can turn the watchlist of your Plex account into requests.

1. Select the **Import lists** tab, then **Show import lists**. Enter your Reelix password, then select
   **Continue**.
2. Select **Add the Plex watchlist**. Starboard adds it to Reelix with the token it already has, and the list
   shows it. Starboard never shows the token.
3. Select **Edit** beside it to choose films, series or both, or how often Reelix reads it.

Reelix reads a watchlist from your Plex account, so only that account's watchlist is added here. For favourites in
Jellyfin or Emby, select **Add an import list** and choose **Jellyfin Favourites** or **Emby Favourites**, then
enter the user's name. Reelix keeps Plex's watchlist and Jellyfin's or Emby's favourites apart because each server
keeps them in its own way.

## Things to note

- Starboard connects only the media server in use on its own. Another one that has a key is on the page too, and
  **Connect** adds it when you ask. This stops Reelix telling a server you no longer use.
- Plex and Emby have no Live TV in Starboard. Live TV stays with Jellyfin.

- [Install apps with Starboard](install-apps.md) connects them for you when Starboard already has their keys. It does
  so when it sets Reelix up, and when you run it again later.
- When Starboard installed them, Reelix reaches them by name: `http://jellyfin:8096`, `http://emby:8096`,
  `http://plex:32400` and `http://audiobookshelf:80`. For one on another computer, Reelix uses its address in
  **Manage apps**.

## If it does not work

- **Add Jellyfin's API key first**, **Add Plex's token first** and the others: Starboard has no key for that
  app. Add it in
  [Change an app's details](change-or-remove-an-app.md#change-an-apps-details).
- **The test did not pass:** Reelix cannot reach that address. Select **Change**, check the **URL**, then
  select **Test**.
- **Reelix's password is not the same as Starboard's** (in the log after Install apps): connect them on this
  page instead.

## Find out more

- [Change Reelix's settings in Starboard](change-reelix-settings.md)
- [Choose your media server](choose-your-media-server.md)
- [Install apps with Starboard](install-apps.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
