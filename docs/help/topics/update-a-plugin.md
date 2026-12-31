[Help centre](../README.md) · Plug-ins · how-to
<!-- help: plugins / looking-after -->

# Update a plug-in and roll it back

When a plug-in has a newer version, update it from its own page. Before anything changes, Starboard shows what is new
and how the update is kept safe. It keeps the version you had, and goes back to it by itself if the new one does not
work. You can roll back to the version you had at any time.

## Before you begin

- The plug-in is added. Read [Add a plug-in](add-a-plugin.md) if it is not.
- You know your Starboard password. Updating and rolling back ask for it.
- Starboard reads the plug-in catalogues again every 6 hours. To check now, select **Check now**. It is on
  **Settings**, **Updates**, **Plug-ins**, on **Settings**, **Plug-ins**, **Manage**, on the **Catalogue** and on each
  plug-in's **Versions**.

## Check for new versions and update several at once

**Settings**, **Plug-ins**, **Manage** is one list with a row for each plug-in you added. A row shows whether the plug-in is active, its version and any newer version, with its buttons. To show only the plug-ins with a new version, select **Needs an update**. Select **All plug-ins** to show every row again.

**Settings**, **Updates**, **Plug-ins** lists the same plug-ins with their update history. Both lists work like **Your server**, **Apps**, **Updates**.

1. Select **Check now**. Starboard reads every catalogue again and says when it did, how many plug-ins
   have a new version, and which catalogue did not answer and why. You can select it again after 30 seconds.

   ![Settings, Keep it healthy, Updates, Plug-ins, with Check now (step 1) outlined, with example data](../images/update-a-plugin-6-check.png)

2. Read each row. It shows the version you have beside the new version, and **What is new** shows the maker's notes. A
   plug-in that asks for **New permissions** says what they are, with their risk. It waits for you: select **Update on
   its page** to read the warning and update it there.

3. Select **Update all** to update every plug-in that does not wait for you. Or tick some plug-ins and select **Update
   chosen**.

   ![The plug-in list, with Update all (step 3) outlined, with example data](../images/update-a-plugin-7-list.png)

4. Enter your Starboard password once. Starboard shows what will update, in order, and what is held back for you.
   Select **Install** and the number of updates.
5. Starboard updates one plug-in at a time. Each has a copy made first and a check afterwards. A plug-in that does
   not answer goes back by itself, and the rest carry on. The panel says what each plug-in is doing, and the page reads
   out each change.

On **Settings**, **Updates**, **Plug-ins**, **Update by themselves** turns on automatic updates for plug-ins.
**History** lists the last updates, each with **Roll back to** when an earlier version is kept.

## Update a plug-in

1. Go to **Settings**, then **Apps and plug-ins**, then **Plug-ins**. In **Your plug-ins**, a plug-in with a newer version shows an **Update available** chip and the new version in its row.

   ![Settings, Apps and plug-ins, Plug-ins with example data, with the Update available chip in Picture shrinker's row (step 1) outlined](../images/update-a-plugin-1-manage.png)

2. Select the plug-in's name to open its page.
3. In the **General** tab, go to **Versions**, then select **Update to** and the new version, such as **Update to 1.1.0…**.

   ![Picture shrinker's Versions, with Update to 1.1.0 (step 3) outlined, with example data](../images/update-a-plugin-2-versions.png)

4. A slide-out opens with the same warning as when you added it. Anything the new version may do that the one you
   have may not is marked **New**. Read the rest:
   - **What is new since** your version: each version's changes, under **Added**, **Changed**, **Fixed** and other
     headings.
   - **How the update is kept safe**: which of your settings move to the new version. It says whether Starboard asks the plug-in to finish its work first, and how long Starboard waits for the new version to answer.

   ![The Update Picture shrinker to 1.1.0 slide-out, with What is new since 1.0.0 (step 4) outlined, and How the update is kept safe under it, with example data](../images/update-a-plugin-3-warning.png)

5. To go ahead, enter your Starboard password and select **Update** and the plug-in's name. To stop, select
   **Cancel**: nothing changes.
6. A dialog shows each step with its state. The steps are **Asking it to get ready**, **Moving its settings** and **Installing the new version**. Then come **Waiting for it to answer** and **Asking it to tidy up**; a step the plug-in does not need is left out. It takes a few seconds, or up to a few minutes for a large plug-in.
7. When it ends, the dialog says **is updated** and the plug-in's name. Select **Done**.
8. The plug-in's **State**, on the **General** tab, shows **What is new** and the new version. Select **Got it** when
   you have read it: it is then hidden on every device.

   ![The Styles plug-in's State after an update, with What is new in 1.1.0 and Got it (step 8) outlined, with example data](../images/update-a-plugin-4-state.png)

Closing the dialog does not stop the update. The page says it is still running, with **Show progress**.

## Roll back to the version you had

1. On the plug-in's page, select **Roll back to** and the version you had, such as **Roll back to 1.0.0**. It is in
   **Versions** on the **General** tab. When the plug-in stopped working soon after an update, it is also on
   **State**.

   ![The Styles plug-in's Versions, with Roll back to 1.0.0 (step 1) outlined, with example data](../images/update-a-plugin-5-roll-back.png)

2. Enter your Starboard password and select **Roll back**.
3. A dialog shows each step. When it ends, it says **is back on** and the version. Select **Done**.

Rolling back needs no download. Your settings go back to how they were before the update. The newer version is kept,
so **Update** brings it back when you are ready.

## Update a plug-in from an address or a zip file

For a plug-in that is not in a catalogue, such as one from its maker's own page:

1. On the plug-in's page, on the **General** tab, under **Versions**, go to **Update from an address**.
2. Paste the address of the new version's `starboard-plugin.json` into **Address of the new version**.
3. Select **What is new**. The same slide-out opens: go on from step 4 of
   [Update a plug-in](#update-a-plug-in).

A plug-in you added from a zip file has **Update from a zip file** there instead. Choose the new version's zip, then
select **What is new**. Read [Add a plug-in from a zip
file](add-a-plugin-from-a-zip-file.md#update-it-from-a-newer-zip).

## Updates from a plug-in's GitHub repository

A plug-in you added from a zip file is in no catalogue. Its maker may name a public GitHub repository as its homepage.
Starboard then checks that repository's latest release at most every 6 hours. **Check now** checks again, never twice
within 10 minutes.

The release needs the plug-in's zip file and the same name with `.sha256` after it. Starboard keeps the zip only when it matches that checksum.

The new version then shows in **Settings**, **Updates**, **Plug-ins** like any other, with **What is new** from the
release notes. It waits for you when it asks for new permissions or is a big change.

It never updates by itself, and
**Update all** leaves it out: select **Update on its page**. It installs the way a zip file does, with a copy first and a
way back.

Starboard sends nothing but the repository's name and stores no token, so a private repository is not checked. To stop
the checks, turn off **Plug-ins: check their GitHub repositories**, under **Updates from GitHub** on
**Settings**, **Updates**, **Plug-ins**.

## Things to note

- If a new version needs a plug-in you do not have, or a newer one, or another plug-in needs the version you have, Starboard
  says so and does not update. Update or add the plug-in it names first.

- **If the new version does not work:** it may not start, or not answer within the time its maker set. Then Starboard
  goes back to the version you had by itself, with your settings as they were. The dialog says **went back to** and
  why, the plug-in's **State** says so, and you get an alert if alerts are active. Nothing is lost: the plug-in
  carries on as before.
- **If the plug-in is not ready:** a plug-in can ask Starboard to wait, for example while it is half way through a
  job. Nothing changes, and the dialog says why. Try again later.
- **Your settings:** when a setting is renamed or removed in the new version, its maker says how it moves. The
  slide-out lists it before you update. A setting you never changed may take the new version's default.
- **Only one earlier version is kept.** Updating again replaces it with the version you are on now.
- **Inactive plug-ins** are updated straight away, with no steps: the new version starts when you turn it on.
- **Plug-ins built into Starboard,** such as Live TV, update with Starboard. Read [Update Starboard](update-starboard.md).
- One update runs at a time, for Starboard, its apps and its plug-ins. To install every waiting update in one go, read
  [Install all updates at once](update-starboard.md#install-all-updates-at-once).
- **Your server**, **Logs and clean up** lists each update and roll back, and how it ended.

## If it does not work

- **"An update is already running":** wait for it to finish, then try again.
- **"No newer version is known":** select **Check now**, then open the plug-in's page again.
- **"The file changed since the catalogue listed it":** the catalogue and the file do not match, so Starboard did not
  use it. Try again tomorrow, or tell the plug-in's maker, at its support address.
- **The plug-in says Not answering after an update:** select **Roll back to** and the version you had, then tell the
  plug-in's maker.

## If a plug-in says Needs an update

This Starboard cannot run that plug-in as it is, so Starboard has stopped it. The plug-in's page says why. Its settings and data are kept.

Select **Check for an update**. If a newer version fits, update it and select **Turn on**. If none fits yet, the plug-in stays stopped until its maker updates it. [Our promise to plug-in developers](../developers/compatibility-promise.md) explains when this can happen.

## Find out more

- [Add a plug-in](add-a-plugin.md)
- [Update Starboard](update-starboard.md)
- [Update your apps](update-your-apps.md)
- [Go back to an earlier version](go-back-to-an-earlier-version.md)
- [What a plug-in can change](../basics/what-plugins-can-change.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
