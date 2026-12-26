[Help centre](../README.md) · Apps · how-to
<!-- help: start / move -->

# Copy settings from one app to another

**Copy app settings** copies tags, quality settings, folders, download clients and naming from one Sonarr,
Radarr or Lidarr into another. Use it to set up a new app beside an old one, or a second copy such as a 4K
Radarr. You find out what will change before anything is copied.

This is for an existing set-up with these apps. A new install has Reelix in their place and does not need it. To move
them into Reelix, read [Move from Radarr, Sonarr and the others to Reelix](move-your-apps-to-reelix.md).

## Before you begin

- Both apps are in **Manage apps**, each with its API key. Read [Add an app](add-an-app.md).
- Both apps are the same kind and the same major version, such as two Radarr version 5.
- You have the passwords of any download clients the old app uses, such as qBittorrent.

## Steps

1. Go to **Settings**, then **Apps and plug-ins**, then **Your apps**, and select **Copy app settings**.

   ![Settings, Your apps, with Copy app settings (step 1) outlined, with example data](../images/copy-app-settings-1-open.png)

2. In **Copy from**, choose the old app. In **Copy to**, choose the new one.

   ![Copy app settings, with Copy from Sonarr and Copy to Sonarr 4K (step 2) outlined, with example data](../images/copy-app-settings-2-apps.png)

3. Under **What to copy**, tick the parts you want. **Naming** and **Media management** are unticked to start
   with, because they replace the new app's settings.
4. Select **Check what will be copied**. For each part, Starboard lists every item as **Will be added**,
   **Already there** or **Will be replaced**.

   ![Copy app settings, with the parts ticked under What to copy and Check what will be copied (step 4) outlined, with example data](../images/copy-app-settings-3-parts.png)

5. Under **Passwords the old app keeps hidden**, enter each download client's password. Leave one empty to
   add that client inactive.
6. Select **Copy**. Starboard shows **Copied**, with what it did, or **Copied, with problems**, with what went
   wrong.

## Things to note

- Nothing already in the new app is changed or removed. An item that is already there by name is left as it is.
  **Naming** and **Media management** are the exception: copying them replaces the new app's.
- **Root folders** must exist inside the new app's container.
- Indexers (the sites your apps search) are not copied. Add the new app in Prowlarr's own **Settings**, **Apps**
  instead, which keeps them in step.
- A download client added inactive needs its password entered in the new app before it works.

## If it does not work

- **Add the new app first:** Starboard needs two apps of the same kind, each with its API key. Add the second
  one in [Add an app](add-an-app.md).
- **Copy only between the same major version:** update the older app first. Read
  [Update your apps](update-your-apps.md#steps).
- **Give** the app **its API key in Manage apps first:** edit the app and paste its key. Read
  [Find an app's API key](find-an-api-key.md#where-each-app-keeps-its-key).

## Find out more

- [Add an app](add-an-app.md)
- [Install apps with Starboard](install-apps.md)
- [Move Starboard to a new computer](../guides/move-starboard-to-a-new-computer.md)
- [The apps Starboard works with](../basics/the-apps.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
