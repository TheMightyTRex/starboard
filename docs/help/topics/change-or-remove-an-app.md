[Help centre](../README.md) · Apps · how-to
<!-- help: use / apps -->

# Change or remove an app

Change an app's address, API key or card, hide it from the dashboard, move it in the list, or remove it from
Starboard. Nothing you do here changes the app itself.

## Before you begin

- The app is already in Starboard. If it is not, read [Add an app](add-an-app.md).

## Steps

### Change an app's details

1. Go to **Settings**, then **Apps and plug-ins**, then **Your apps**.
2. Select **Edit** for the app, or select its name. A side panel opens, such as **Edit Jellyfin**.
3. Change what you need, such as **Address Starboard uses** or **API key**. Leave **API key** empty to keep the
   saved key.
4. Select **Test connection** to check that the app still answers.
5. Select **Save app**. For Sonarr, Radarr, Lidarr and Readarr the button is **Save and continue**: check the
   **Adding options**, then select **Save adding options**.

   ![The Edit Jellyfin panel, with Test connection (step 4) and Save app (step 5) outlined, with example data](../images/change-or-remove-an-app-1-edit.png)

### Hide an app without removing it

1. In **Manage apps**, select **More actions** (three dots) for the app.

   ![Manage apps with the More actions menu open, with More actions (step 1) outlined, with example data](../images/change-or-remove-an-app-2-more.png)

2. Select **Hide from the dashboard**. The app stays in **Manage apps**, marked hidden from the dashboard.
3. To bring it back, open the same menu and select **Show on the dashboard**.

### Change the order of apps

1. In **Manage apps**, select **More actions** for the app.
2. Select **Move up** or **Move down**. The app moves one place within its category.

### Remove an app

1. In **Manage apps**, select **More actions** for the app, then **Remove**. The app's **Edit** panel also
   has **Remove**.

   ![The More actions menu of an app, with Remove (step 1) outlined, with example data](../images/change-or-remove-an-app-3-remove.png)

2. Starboard asks you to confirm. Select **Remove** and the app's name, such as **Remove Jellyfin**.

## Things to note

- Removing an app takes it off the dashboard and, for Sonarr, Radarr, Lidarr and Readarr, off the Search page.
  The app, its files and its settings stay as they are. You can add it again at any time.
- An icon beside each app's name in **Manage apps** shows its state: **Connected**, **Cannot connect** or
  **Hidden from the dashboard**. For a background service, it shows **Running** or **Not running**.
- To move an app to another category, change **Category** in its **Edit** panel. Read
  [Organise apps into categories](organise-categories.md).

## Find out more

- [Add an app](add-an-app.md)
- [Change an app's icon](change-an-icon.md)
- [An app shows as not responding](app-not-responding.md)
- [Add a background service](add-a-background-service.md)
- [Find an app's API key](find-an-api-key.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
