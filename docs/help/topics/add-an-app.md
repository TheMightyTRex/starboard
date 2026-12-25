[Help centre](../README.md) · Apps · how-to
<!-- help: use / apps -->

# Add an app

Give Starboard the app's name, its address and, for most apps, its API key. The app then has a card on the Apps page
with its status. Starboard adds the apps it installs for you, so use this topic for an app you run yourself, such as
Jellyfin on another computer.

## Before you begin

- You have the app installed and running. If you have no apps yet, read [Install apps with Starboard](install-apps.md).
- You know the app's port, such as 8096 for Jellyfin. Read [Addresses and ports](../basics/addresses-and-ports.md)
  if ports are new to you.
- You have the app's API key to hand. Read [Find an app's API key](find-an-api-key.md).

A plug-in with a web page on your home network, such as Kavita, is listed on the Apps page by itself. It has a card in the **Plug-ins** group, with its address and **Open**. You do not add it here. Turn the plug-in off or remove it and its card goes.

Tip: for an app on the same computer as Starboard,
[Search for apps already on your server](search-for-new-apps.md) finds it and fills in these details.

## Steps

1. Go to **Settings**, then **Apps and plug-ins**, then **Your apps**.
2. Select **Add an app**. A side panel called **Add an app** opens.

   ![Settings, Apps and plug-ins, Your apps, with Manage apps (step 1) and Add an app (step 2) outlined](../images/add-an-app-1-manage-apps.png)

3. In **Kind of app**, choose the app, such as **Jellyfin**, **Plex** or **Emby**. For an app that is not in the list, choose
   **Other app**.
4. In **Name**, enter the name for its card, such as `Jellyfin`.
5. In **Address Starboard uses**, enter the address with `http://` and the port. For an app on the same
   computer as Starboard, use `127.0.0.1`, such as `http://127.0.0.1:8096` for Jellyfin. For an app on another computer,
   use that computer's address, such as `http://192.168.1.20:8096`.

   ![The Add an app panel, with Kind of app set to Jellyfin (step 3), Name (step 4) and Address Starboard uses (step 5) outlined, with example data](../images/add-an-app-2-connection.png)

6. In **API key**, paste the app's API key. The hint under the field says where that app keeps it.
   **Other app** has no API key field.
7. Select **Test connection**. Starboard shows **Connected** and the app's version when the address and key
   are right.

   ![The Add an app panel, with API key (step 6) and Test connection (step 7) outlined, and Connected shown under it, with example data](../images/add-an-app-3-test.png)

8. Optional: under **On the dashboard**, choose a **Category** and an **Icon**. Read
   [Organise apps into categories](organise-categories.md) and [Change an app's icon](change-an-icon.md).
9. Select **Add app**.

## Apps from an existing set-up: Sonarr, Radarr, Lidarr and Readarr

A new install has Reelix in place of these apps. If you run them already, Starboard searches them from the Search
page too. For these four, the last button is **Save and continue**, and the panel moves on to **Adding options**.
Starboard uses these choices when you add a film, series, album or book from the Search page.

1. In **Quality profile**, choose the profile to use. The list comes from the app itself.
2. In **Folder**, choose the folder new items go in.
3. For Lidarr and Readarr, choose a **Metadata profile**.
4. To make the app search straight away, keep **Search as soon as something is added** active.
5. Select **Save adding options**. To choose later, select **Skip for now**. Starboard then uses the first choice in
   each list.

## Things to note

- Docker container names, such as `http://jellyfin:8096`, usually do not work, because Starboard uses the
  computer's own network. Use `127.0.0.1` and the port instead.
- Starboard keeps API keys on the server and never sends them to your browser. When you edit an app later,
  **API key** is empty. Leave it empty to keep the saved key.
- An app saved with `127.0.0.1` still opens from a phone, because Starboard swaps in the address you used to open
  Starboard. To use another address, enter it in **Address to open in your browser**.
- **Outside address** is optional. Use it for an address that works away from home, such as your own domain.
- An app with no web page of its own, such as a VPN (virtual private network), is a background service. Read
  [Add a background service](add-a-background-service.md).

## If it does not work

- **Cannot connect:** check the port, and that the address starts with `http://`. Open the address in a
  browser on the server to check the app is running.
- **The address must start with http:// or https://:** add `http://` to the start of the address.
- **Starboard does not call** followed by an address: Starboard refuses link-local addresses (they start with
  `169.254`) and cloud metadata addresses. No media app uses them. Use the app's address on your home network
  instead.
- **The key is refused:** copy the API key again from the app. Read
  [Find an app's API key](find-an-api-key.md#where-each-app-keeps-its-key).
- **Could not load the profiles and folders:** the app did not send its lists. Select **Skip for now**, check
  the app is running, then edit the app again.

## Find out more

- [Change or remove an app](change-or-remove-an-app.md)
- [Search for apps already on your server](search-for-new-apps.md)
- [Set up your dashboard after installing](../guides/set-up-your-dashboard.md)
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
