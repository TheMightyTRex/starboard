[Help centre](../README.md) · Apps · how-to
<!-- help: use / apps -->

# Change Reelix's settings in Starboard

**Settings**, **Apps**, **Reelix** shows Reelix's own settings, so you do not need Reelix's pages. Reelix keeps
them behind its admin password, so each section asks for it before it opens.

## Before you begin

- Reelix is on your dashboard. [Install apps with Starboard](install-apps.md) adds it, or
  add your own Reelix: read [Add an app](add-an-app.md).
- You know Reelix's admin password. If Starboard set Reelix up, it is the same as your Starboard password.

## Steps

### Open a section

1. Go to **Settings**. Each of Reelix's settings is in the group of its job, such as **Find and download**, then
   **Indexers**. Search on the Settings home finds any of them. The places are in
   [Which settings are where](#which-settings-are-where).
2. On **Settings**, **Apps and plug-ins**, **Reelix**, each setting is listed with a link to its page.
3. On the page, select the section's **Show** button, such as **Show indexers (sites to search)**.

   ![Settings, Reelix, with Show indexers (sites to search) (step 3) outlined](../images/change-reelix-settings-1-show.png)

4. Enter your **Reelix password**, then select **Continue**. If your Reelix admin user is not called `admin`,
   open **Another Reelix user** and enter its name first. You enter it once for each visit: the other sections
   open by themselves.

   ![The Enter your Reelix password dialog, with Reelix password (step 4) outlined](../images/change-reelix-settings-2-password.png)

### Change a site, media server or download app

**Indexers (sites to search)**, **Media servers**, **Download apps**, **Notifications** and **Lists** are lists, with each
one's state.

1. To change one, select **Edit** beside it: the **Change** panel opens. To add one, select the button under
   the list, such as **Add a site to search**, then choose one.
2. Change the fields. **More settings** holds the ones most people leave as they are.
3. Select **Test**. Reelix tries the settings and says whether **The test passed**.
4. Select **Save**.

   ![The Change 1337x panel, with Test (step 3) outlined beside Save, with example data](../images/change-reelix-settings-3-form.png)

### Change the other settings

- **Basic settings** save each change as soon as you choose it. The TMDB key has its own **Test the key** and
  **Save the key**.
- The other sections are forms. Change the fields, then select **Save**.

## Things to note

### Which settings are where

| Setting | Where it is |
|---|---|
| **Indexers (sites to search)** and **Site list updates** | **Find and download**, **Indexers**. Read [Choose Reelix's indexers (sites to search)](choose-sites-to-search.md). |
| **Download apps**, **Path mappings**, **YouTube and Spotify** (full version) | **Find and download**, **Download apps** |
| **Basic settings** (TMDB key, language, who can ask), **Picture quality**, **Information** | **Find and download**, **Quality** |
| **Folders** | **Set up your server**, **Media folders** |
| **Media servers** | **Watch and listen**, **Media server**. Read [Connect Reelix to your media server](connect-reelix-to-media-servers.md). |
| **Lists** (import lists) | **Watch and listen**, **Lists** |
| **Radio** | **Watch and listen**, **Radio** |
| **Requests** and **People** | **People and access**, **People** |
| **Notifications** | **Display and alerts**, **Alerts** |
| **Naming and background work**, **Files**, **Subtitles**, **Tags**, **Books** and **Music** | **More settings and about**, **Reelix extras** |

### Starboard keeps the sign-in, not the password

After you enter the password, Starboard keeps Reelix's sign-in for this browser. It lasts 15 minutes after you last
use it, and an hour at most. Signing out ends it, and so does **Lock Reelix's settings** on the Reelix page.
Starboard never keeps the password.

### Subtitles for Reelix and Bazarr

**Subtitles** sets Reelix and, when Starboard installed it beside Reelix, Bazarr, in one place.

- **Languages** and the kinds of subtitle (normal, for deaf and hard of hearing people, forced) are used by
  Reelix. Turn on **Bazarr uses these languages for new films and series** to give Bazarr the same ones. Bazarr
  keeps them as its language profile named Starboard, and keeps any other profile you made.
- The OpenSubtitles.com **User name** and **Password** go to both apps. The **API key** is for Reelix only.
- **Sources Bazarr asks** chooses the sites Bazarr asks for subtitles. Choose at least one.
- Reelix fetches subtitles as a film or episode arrives. Bazarr fetches them for what is already in your
  library. You can use both.
- To search for missing subtitles now, open **Bazarr tasks**. The link is under **Subtitles**, or search Settings for
  Bazarr. Choose **Run now** beside **Search for Missing Movies Subtitles** or another task. Bazarr keeps
  when each task runs, its other options and its wanted lists in its own page.
- To turn a subtitle into another language, add the Lingarr plug-in.

**Version** says which Reelix runs. Read [Switch between the two versions of Reelix](switch-reelix-version.md).

### Passwords and secrets

- Starboard does not keep Reelix's password. It signs in to Reelix for each change, then signs out. The page
  remembers the password for 5 minutes, so a few changes in a row ask once.
- A secret, such as an API key or a password, shows empty when you change something. Leave it empty to keep
  the one Reelix has. If you change the address, Reelix asks for the secret again.
- **Remove** asks first. Reelix stops using that one and forgets its settings.
- Reelix's warnings show on **Apps**, in Reelix's details and on **Your server**, each with a link to the section
  that fixes it.

## If it does not work

- **Reelix did not accept that password:** check it and enter it again. If you changed the admin password in
  Reelix, use that one.
- **Too many attempts:** wait 15 minutes, then try again.
- **Reelix is not on your dashboard:** add Reelix first. Read [Add an app](add-an-app.md).
- **Reelix could not be asked:** check that Reelix is running on **Apps**.

## Find out more

- [Choose Reelix's indexers (sites to search)](choose-sites-to-search.md)
- [Connect Reelix to your media server](connect-reelix-to-media-servers.md)
- [Switch between the two versions of Reelix](switch-reelix-version.md)
- [Update your apps](update-your-apps.md#updates-for-reelix)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
