[Help centre](../README.md) · Apps · how-to
<!-- help: use / apps -->

# Choose Reelix's indexers (sites to search)

Reelix finds films, series, books and music by searching indexers, which are sites that list them, such as a torrent
site or a Usenet site. It then hands the best copy to your download app. Nothing is added unless you add it.

Add, test, turn off and remove indexers in **Settings**, **Apps**, **Reelix**, under **Indexers (sites to search)**.
From **Settings**, **General**, select **Open indexers (sites to search)** to go straight there.

## Before you begin

- Reelix is on your dashboard.
- You know Reelix's admin password. If Starboard set Reelix up, it is the same as your Starboard password.
- For a site that needs an account, you have its user name and password, or its API key.

## Steps

1. Go to **Settings**, then **Apps and plug-ins**, then **Reelix**.
2. Select the **Indexers (sites to search)** tab, then **Show indexers (sites to search)**. Enter your Reelix password, then select
   **Continue**.
3. Read the list. The chip beside each site says whether it is **Working**, **Failed last time**, **Not
   working** or **Inactive**. The line under its name says how many searches it answered, how many downloads Reelix chose from it,
   and how long it takes to answer.

   ![Indexers (sites to search), with the list (step 3) and Add an indexer (step 4) outlined, with example data](../images/choose-sites-to-search-1-list.png)

4. Select **Add an indexer**. Enter part of a site's name, or choose **No account needed** to list only
   public sites. **Only sites in English** is ticked to start with. **Suggested** marks the sites Install apps
   offers.
5. Select a site. Its form opens: select **Test**, then **Save**.

   ![The Add an indexer panel, with the search and No account needed (step 4) and a site (step 5) outlined, with example data](../images/choose-sites-to-search-2-add.png)

6. Optional: to add a search site of your own, read [Add your own search site](#add-your-own-search-site). Most
   people do not need one.
7. Under **How Reelix searches**, keep **Search through the VPN** active if you have the VPN. It is
   recommended.

   ![How Reelix searches, with Search through the VPN (step 7) outlined, with example data](../images/choose-sites-to-search-3-vpn.png)

8. Optional: to check on the sites later without signing in to Reelix, open **Apps**. When some sites are failing,
   the **Reelix** card says so, such as "1 of 3 sites failing". Select those words to go to **Indexers (sites to search)**.

   ![Apps, with the Reelix card's line about failing sites (step 8) outlined, with example data](../images/choose-sites-to-search-4-card.png)

## Add a site step by step

Choose **Add a site step by step** in **Settings, Indexers** to add a site with a test at every step.

1. **Choose the site.** Each site says whether it needs no account, an account, a cookie or an address.
2. **Your account.** For a private site, say whether you have an account. If not, the site's own sign-up page opens in a new tab.
3. **Copy your cookie.** For a cookie site, choose your browser. Numbered steps show how to copy the cookie, built from the site's own set-up. Paste it in the box.
4. **Test the site.** Three checks run: reached the site, signed in, and searched the site. Each says passed, failed or not run, with the reason in words.
5. **Categories.** Choose which categories to search, where the site has them. This step is optional.
6. **Check your answers.** Select **Add** to save the site.

Starboard saves the site only after a passing test. A site that fails is not saved, so it cannot be paused by an empty cookie. If a step fails, the page says what to fix and takes you back to it.

A cookie is a small note your browser keeps so the site knows it is you. Treat it like a password. Starboard never shows it again.

## What each site's state means

**Settings, Indexers** shows every site as one of three states:

- **Working:** Reelix searches it as normal.
- **Paused until a time:** Reelix paused it after a failure, such as a network error, and tries again by itself at that time. The reason is written under the name.
- **Needs your attention:** waiting will not help. The cookie or sign-in is missing or has run out. Choose **Set up again**.

Choose **Reset and retry** to clear a pause at once. Choose **Test** to run the three checks again. A passing test also clears a pause. **Reset and retry** needs a Reelix that has been updated since 29 December 2026. An older Reelix says so.

## Add your own search site

For your own Jackett or Prowlarr, or a Usenet search site you have an account with:

1. On **Indexers (sites to search)**, select **Add your own Torznab or Newznab address**.
2. Choose **Torznab** or **Newznab**, then enter its address and API key.

## Things to note

- **Search through the VPN** sends only Reelix's searches through Gluetun. Your internet provider can tell only that you use the
  VPN, which matters because some providers block these sites. If the VPN is down, searches wait rather than go
  out without it. Starboard turns it on when it installs Reelix with the VPN.
- **Addresses on your network** lets Reelix reach a site at home, such as your own Jackett. Searching through
  the VPN needs it too. Otherwise, leave it inactive.
- The line on the **Reelix** card comes from Reelix's own health checks, read only when the card refreshes. They name
  each site resting after failures, so Starboard can count them, but not how many sites there are. The total in "1 of
  3" is the number you had when you last opened **Indexers (sites to search)** and signed in. After a week the card
  leaves the total out and says "1 site failing"; with no answer from Reelix, it says nothing about its sites.
- **Resting until** means the indexer failed several times, so Reelix waits before it tries again.
- **Not working** means the indexer has failed five or more searches in a row. The line under its name says how many times
  and why, such as a site that is down or has moved. Select **Turn off** to stop Reelix trying it, or **Edit** to change
  its address or remove it. Turn it on again in **Edit** if the site comes back.
- The **Sites to search** step in Install apps and the terminal set-up offers a short list of public sites and
  your own address. Nothing is ticked for you.
- Use these sites only for files you have the right to download where you live.

## If it does not work

- **The test did not pass:** the site may be down, or blocked by your internet provider. Turn on **Search
  through the VPN**, then test again.
- **Reelix does not reach addresses on your own network:** turn on **Addresses on your network**, then add
  the site again.
- **Needs an account:** add the user name and password, or the API key, from your account on that site.

## Find out more

- [Change Reelix's settings in Starboard](change-reelix-settings.md)
- [Install apps with Starboard](install-apps.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
