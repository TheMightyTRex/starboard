[Help centre](../README.md) · Jellyfin and Audiobookshelf · how-to
<!-- help: use / media -->

# Give every Jellyfin user the same defaults

Starboard can give every Jellyfin user the same starting choices, and new users get them too. There is one
default: Live TV opens on the Guide.

## Before you begin

- Jellyfin is on your dashboard with its API key. Read [Add an app](add-an-app.md) and
  [Find an app's API key](find-an-api-key.md).

## Steps

1. Go to **Settings**, then **Watch and listen**, then **Media server**.

   ![Settings, Jellyfin, with the User defaults tab (step 1) outlined, with example data](../images/jellyfin-user-defaults-1-tab.png)

2. In **User defaults**, turn on **Give every Jellyfin user the defaults**.

   ![User defaults, with Give every Jellyfin user the defaults (step 2) outlined, with example data](../images/jellyfin-user-defaults-2-switch.png)

3. To apply them straight away, select **Run Defaults now**. Otherwise, Starboard applies them within the
   hour.

   ![User defaults, with Run Defaults now (step 3) outlined, with example data](../images/jellyfin-user-defaults-3-run.png)

Starboard shows **Last run worked** and what it did.

## Things to note

- Starboard checks every hour, so people you add to Jellyfin later get the defaults too.
- A user who has chosen something else in Jellyfin keeps their own choice.
- Turn off the switch to stop. Choices already given stay as they are, and each person can change their own
  in Jellyfin.
- The hourly check makes two small requests to Jellyfin for each user.

## If it does not work

- **"Add Jellyfin first":** Starboard has no Jellyfin app with an API key. Select **Manage apps** in the
  message and add the key. Read [Find an app's API key](find-an-api-key.md).
- **"Last run failed":** read the reason next to it, then read
  [An app shows as not responding](app-not-responding.md).

## Find out more

- [Set up free Live TV in Jellyfin](set-up-live-tv.md)
- [Import watch history into Jellyfin](import-watch-history.md)
- [Read the log and report a problem](read-the-log.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
