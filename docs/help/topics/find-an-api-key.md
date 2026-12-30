[Help centre](../README.md) · Apps · how-to
<!-- help: use / apps -->

# Find an app's API key

Each app keeps its API key in its own settings. This table says where to find it in the apps Starboard works
with. Copy the key, then paste it into **API key** when you [add an app](add-an-app.md).

## Before you begin

- The app is running and you can open its web page.
- If API keys are new to you, read [What an API key is](../basics/what-is-an-api-key.md).

## Where each app keeps its key

Starboard gives the apps it installs their keys for you, so you need this table only for an app you run yourself.

| App | Where the key is in the app |
|---|---|
| Jellyfin | **Dashboard**, then **API keys**. Make a new key and name it Starboard. |
| Audiobookshelf | **Settings**, then **API Keys**, signed in as an admin user. |
| Emby | **Dashboard**, then **Advanced**, **API Keys**, then **New API Key**. |
| Plex | Plex has a token, not a key. In **Manage apps**, select **Sign in with Plex**, enter the code it shows at plex.tv/link and wait. Or paste the token: in the Plex web app open any item, select **Get Info**, then **View XML**, and copy what follows `X-Plex-Token=` in the address. |
| qBittorrent | **Options**, then **Web UI**, **API key**. This needs qBittorrent 5.2 or later. |
| NZBGet | NZBGet has no key. Enter its control user name and password as `user:password`, from **Settings**, then **People and access**, **ControlUsername** and **ControlPassword**. |
| Bazarr | **Settings**, then **Set up your server**, then **General**, **API Key** |
| SABnzbd | **Config**, then **General**, **API Key** |

### Apps from an existing set-up

A new install has Reelix in place of these apps. If you run them already:

| App | Where the key is in the app |
|---|---|
| Sonarr, Radarr, Lidarr, Readarr and Prowlarr | **Settings**, then **Set up your server**, then **General**, **API Key** |
| Seerr, Jellyseerr or Overseerr | **Settings**, then **Set up your server**, then **General**, **API Key** |

The hint under **API key** in Starboard also says where the key is for the kind of app you chose.

## Steps

1. Open the app's own web page.

   ![Manage apps, with Edit beside Jellyfin outlined, with example data](../images/find-an-api-key-3-manage.png)

2. Go to the place the table names for that app.
3. Copy the key. Some apps have a copy button beside it. Otherwise, select the whole key and copy it.

   ![Search for new apps, which reads each key from the app's own settings, with Add the ticked apps outlined, with example data](../images/find-an-api-key-2-search.png)

4. In Starboard, paste the key into **API key** and select **Test connection**.

   ![The Edit Jellyfin panel, with API key and Test connection (step 4) outlined, with example data](../images/find-an-api-key-1-field.png)

## Things to note

- Jellyfin and Audiobookshelf keys are optional. Jellyfin's key adds what is playing and what was added to
  **Your server**. Emby and Plex need theirs to show libraries, what is playing and what was added. Audiobookshelf's key is needed only to
  [copy listening progress](copy-listening-progress.md).
- **Other app** has no API key. Starboard only checks that its page answers.
- With Docker access, **Search for new apps** can read the keys of Sonarr, Radarr, Lidarr, Readarr, Prowlarr,
  SABnzbd and Seerr for you. It never reads Plex's token from the Plex container: use **Sign in with Plex** or paste the token. Read [Search for apps already on your server](search-for-new-apps.md).
- Treat an API key like a password. Anyone with it can control that app.
- Menu names can differ a little between versions of an app. If the key is not where the table says, try the
  app's general or security settings.

## Find out more

- [Add an app](add-an-app.md)
- [What an API key is](../basics/what-is-an-api-key.md)
- [The apps Starboard works with](../basics/the-apps.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
