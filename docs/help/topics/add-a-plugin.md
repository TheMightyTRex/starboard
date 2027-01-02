[Help centre](../README.md) · Plug-ins · how-to
<!-- help: plugins / adding -->

# Add a plug-in

Add a plug-in to give Starboard something new, such as Live TV or more styles to choose from. Starboard shows
what the plug-in may do and tests it before anything is added. At the end, the plug-in is active and what it adds
is ready to use.

## Before you begin

- The plug-in is in the **Catalogue**, or you have its manifest address, its `starboard-plugin.json` file or its
  installer. Plug-ins you can add are also listed in [The plug-in collection](../basics/plugin-collection.md), and you can browse them in the [Stallboard plug-in store](https://themightytrex.github.io/stallboard/).
- A plug-in the store lists has a **Store page** link in the Catalogue and in Manage. It opens in a new tab. A plug-in with no listing shows no link. **Plug-in store** in the footer opens the store.
- You know your Starboard password. Adding and removing a plug-in ask for it.
- To understand what a plug-in can and cannot do first, read
  [What a plug-in can change](../basics/what-plugins-can-change.md).

## Steps

1. Go to **Settings**, then **Apps and plug-ins**, then **Catalogue**. The catalogue lists the plug-ins built into
   Starboard, the Starboard plug-ins collection by kind, and the plug-ins in any catalogue you added.
2. Find the plug-in and select **Install…**. For a plug-in built into Starboard, select **Add** and its name.
   A plug-in that is not in any catalogue can be added by its address: read
   [Add a plug-in by its address](#add-a-plug-in-by-its-address).
3. A slide-out opens. It says the plug-in is installed at your own risk. It lists what it **can read**, what it **can
   change**, what it **can reach**, what it runs and what it can never reach. Read it all.

   ![Settings, Apps and plug-ins, Catalogue, with the install slide-out for a made-up plug-in open: the warning, and It can read (step 3) outlined](../images/add-a-plugin-1-preview.png)

4. To go ahead, enter your Starboard password and select **Install** and the plug-in's name. To stop, select
   **Cancel**: nothing is installed.
5. The plug-in's own page opens, and Starboard turns it on: its state is
   **Active**. A plug-in that needs settings first says what to enter: save them, then select **Turn on**. To stop it
   later, select **Turn off** on the **General** tab, under **State**.

   When you turn a plug-in on again, Starboard first shows what it can read, change and reach, and what it runs.
   Select **Turn on** there to give it that access again.

   ![The Styles plug-in's own page, with its state and Turn off (step 5) outlined](../images/add-a-plugin-2-active.png)

6. For a plug-in with styles: select **Display** in the header of any page, then choose a style under **Style**.
   The page changes straight away. You can also select **Use this style** on the plug-in's own page. Read
   [Change text size, theme and other display settings](display-and-accessibility.md#choose-a-style-from-a-plug-in).

   ![The Display panel, with the Style list (step 6) outlined](../images/add-a-plugin-3-style.png)

### Manage your plug-ins

**Settings**, then **Apps and plug-ins**, then **Plug-ins** lists every plug-in you added, with its state, **Settings**,
**Turn on** or **Turn off**, and **Remove**. Each plug-in has its own page. Its first
tab, **General**, has a card each for **State**, **Versions**, **Jobs** (when it has any), **What it may do** and
**Remove**. Its other tabs hold its settings, its own screens and its styles.

### Find a plug-in's settings

A plug-in has no tab of its own in the menu. Its settings sit in the Settings group of the job they do. A plug-in
that finds sites to search is in **Find and download**, and Live TV is in **Watch and listen**. A plug-in that names
no group is in **Apps and plug-ins**.

1. Go to **Settings**, then **Apps and plug-ins**, then **Plug-ins**.
2. Under **Settings by plug-in**, each plug-in you added is listed with its icon, its group and a **Plug-in** tag.
   A bell is **Notifications**, for example. A plug-in with no icon of its own shows a puzzle piece.
3. Select a plug-in to open its page.

You can also search for the plug-in's name on the Settings home, or open its group. Read
[What is in each Settings page](find-a-setting.md).

### When a plug-in needs another plug-in

Some plug-ins need another plug-in to work, such as Create your own radio station, which needs Radio. When you choose
**Install**, the panel says so, for example "This plug-in needs Radio. It will be installed too, first." It lists what goes in.
Enter your password and Starboard installs Radio, then the plug-in.

If it cannot, the panel says why and **Install** stays off. Perhaps no catalogue has the plug-in, or its version there
is too old. Perhaps your copy is too old, so update it first. Perhaps two plug-ins need each other.

To remove a plug-in that another plug-in needs, remove the other plug-in first. Starboard says which one.
The **State** card on a plug-in's own page lists the plug-ins it needs, with their versions.

### Check which system a plug-in needs

Some plug-ins work with one system only, such as a plug-in for Jellyfin. Starboard says so in words, next to the
plug-in's name, so you know before you install it. The tag is in three places: the **Catalogue**, and the list under
**Settings**, **Plug-ins**, **Manage**. The third is the plug-in's own **General** tab, in the **State** card, on the
**What it needs** line.

1. In the **Catalogue**, find the tag under the plug-in's description, such as **Jellyfin only**, **Plex or Emby** or
   **Needs Reelix**.
2. When that system is not on this Starboard, a line under the tag says why, such as "Needs Jellyfin, which this
   Starboard does not use". You can still install the plug-in, for example to add Jellyfin next.
3. A plug-in you already installed whose system has gone says **Waiting** on its **General** tab and in **Manage**. It is not
   stopped, and it keeps its settings. It carries on when that system is back. **Ready to update** shows the same tag.

![Settings, Apps and plug-ins, Catalogue, with a plug-in row that says Jellyfin only (step 1) outlined](../images/add-a-plugin-7-needs.png)

![Settings, Apps and plug-ins, Catalogue, with the Works with choices (Everything, What I use, Jellyfin, Plex and Emby) outlined (step 1), with example data](../images/add-a-plugin-10-works-with.png)

A plug-in's maker can name the system in its manifest. For older plug-ins Starboard works it out from what they may use,
such as Jellyfin's key. Read [The `requires` field](../developers/plugin-manifest-reference.md#what-it-needs-requires).

### Add the Stallboard catalogue

Stallboard is a second catalogue, run by TheMightyTRexUK, that lists plug-ins made by other people. A person reads
each plug-in's files and what it asks for before it is listed. The **Reviewed** mark on Stallboard's own pages names
who read it and when. It is off until you tick it, and ticking it installs nothing: each plug-in still shows what it
asks for before you install it.

1. Go to **Settings**, then **Apps and plug-ins**, then **Catalogue**.
2. Under **Catalogue sources**, tick **Stallboard catalogue**. Starboard says "Stallboard catalogue added".
3. Open the new **Stallboard** tab, which lists its plug-ins by kind. Select **Install** next to one to read its warning.

![Settings, Apps and plug-ins, Catalogue, Catalogue sources, with the Stallboard catalogue tick outlined (step 2)](../images/add-a-plugin-5-stallboard-tick.png)

![The Stallboard tab of the Catalogue, with its plug-ins outlined (step 3)](../images/add-a-plugin-6-stallboard-list.png)

To stop reading it, clear the tick. Plug-ins you already installed from it stay. Starboard reads it at most once a day,
like any other catalogue.

### Add a catalogue from a link

A catalogue is a list of plug-ins that someone publishes as one file, `catalogue.json`. Add one, and its
plug-ins show on the **Catalogue** page next to the Starboard plug-ins collection. Adding a catalogue installs
nothing: each plug-in still shows its warning before it is installed.

1. On the page of the person or project that makes the plug-ins, copy the catalogue's address. It starts with
   `https://` and usually ends with `catalogue.json`, such as
   `https://raw.githubusercontent.com/TheMightyTRex/starboard-plugins/main/catalogue.json`.
2. Go to **Settings**, then **Apps and plug-ins**, then **Catalogue**.
3. Under **Catalogue sources**, paste the address into **Catalogue address**, then select **Add catalogue**.
   Starboard reads it and says how many plug-ins it lists.
4. Its plug-ins appear in their own section of the Catalogue, named after the catalogue.

Starboard reads each catalogue at most once a day, and at most 10 catalogues. To take one off, select **Remove** next
to it under **Catalogue sources**. Plug-ins you already installed from it stay. The Starboard plug-ins collection is
always there and cannot be removed.

Only add catalogues from people you trust. Starboard did not make the plug-ins in them.

### Add a plug-in by its address

On the **Catalogue** page, go to **Add one from elsewhere**. Paste the address of the plug-in's
`starboard-plugin.json` into **The plug-in's manifest address**, or choose the file in **Or its manifest file**.
Select **What it does**, read the test results, then select **Install** and its name. Carry on from step 3.

### From a zip file

A private plug-in, such as On demand, comes as a zip file instead of an address. On the **Catalogue** page, under
**Upload a zip file**, choose the zip and select **Check the zip**. Read
[Add a plug-in from a zip file](add-a-plugin-from-a-zip-file.md).

### With the plug-in's own installer

Some plug-ins come with an installer. Run it on any computer with Python, such as `python3 install.py`, and enter
your Starboard's address, such as `http://192.168.1.20:8095`. Your browser opens the **Catalogue** page with the
plug-in already shown under **Add one from elsewhere**. Select **Install** and its name, then carry on from step 3.


### Add a plug-in to Reelix

Some plug-ins, such as a download app, can add themselves to Reelix. Their page has **Add to Reelix**.

1. Select **Review what it adds**. A slide-out lists each thing it would add to Reelix, with every value. A key or
   password is said to be there, but not shown.
2. Enter your Reelix password, then select **Add to Reelix**. Starboard signs in to Reelix for this change only, then
   signs out.
3. The slide-out shows what Reelix has now, read back from Reelix.

Starboard adds only what the slide-out listed. If the plug-in changes what it offers in between, Starboard adds nothing and asks
you to review it again.

## Set up a plug-in with its wizard

Some plug-ins have a setup wizard. It asks only what Starboard cannot work out. It fills in the rest, such as the address of this server, the address of another plug-in like Radio, and the folders it finds.

1. Open the plug-in's page. A plug-in with a wizard shows **Set-up** in its **State** card, and right after you add it, a
   notice, **Set this up now?**. Select **Set up**, or **Later** to leave it.
2. In the slide-out, answer each step and select **Continue**. Starboard tests the step first and says in words whether it
   worked. If it did not, fix the answer, or select **Continue anyway** to keep it.
3. If the plug-in needs another plug-in that was never set up, such as Radio, its questions come first. Each is marked with
   that plug-in's name and is saved for that plug-in, so you answer nothing twice.
4. An optional step has **Skip this step**. **Skip set-up for now** closes the wizard. Your answers are kept, and
   **Continue set-up** on the page carries on where you stopped.
5. On **Check your answers**, select the button at the end. Starboard saves everything and shows what it did.

To go through it again, select **Run setup again**. Each answer shows how it is now.

## Test a plug-in

If you make plug-ins, test one before you share it. In **Settings**, then **Apps and plug-ins**, then **Catalogue**, under **Test a plug-in**,
choose its `starboard-plugin.json` and select **Test it**. Starboard lists every issue with where it is, what is wrong and
how to fix it. Accessibility is always tested: every style in light and dark, and the words people read.

![Test a plug-in, with a style that fails contrast: the list of issues, each with how to fix it, is outlined](../images/add-a-plugin-4-test.png)

## Things to note

- Each plug-in says which system it works with, in words, such as **Works with Jellyfin only** or **Needs Reelix**.
  At the top of the list, **Works with** narrows it: **Everything**, **What I use**, **Jellyfin**, **Plex** or
  **Emby**. **Everything** is the choice when you open the page.
- **What I use** keeps plug-ins that need nothing named, or whose system this Starboard has. A plug-in whose system is
  not here can still be installed: the reason is shown first, and it waits until that system is here.
- Styles apply to the browser you choose them in, like the rest of **Display**.
- Some plug-ins add cards to the dashboard. Read [Use and change the dashboard](use-the-dashboard.md).
- **High contrast**, text size, wider spacing, underlined links and reduced motion always win over a style.
- **Remove** and the plug-in's name stops the plug-in and its containers, and stops its key working. Its folder
  is kept in `data/plugins/.removed`, so you decide when to delete it. Starboard will not remove a plug-in that another
  plug-in needs. Remove that one first.
- **Turn off all plug-ins** turns off every active plug-in at once, if something goes wrong.
- A plug-in can ask Starboard to pause downloads in qBittorrent, SABnzbd or NZBGet, or change a Jellyfin library's
  options. It never gets those apps' keys or sign-in. A change to Jellyfin's
  settings waits on the plug-in's page until you review it and give your Starboard password. Each request is listed
  under **What it asked other apps to do**.

## If it does not work

- **"This plug-in cannot be added":** read the test results under it. The plug-in's maker needs to fix each error.
- **"That is not a plug-in catalogue":** the address is not a `catalogue.json`. Check you copied the catalogue's
  address, not the address of its web page.
- **"This catalogue did not answer":** Starboard shows the list from the last time it did, and tries again the
  next day.
- **"Starboard has no access to Docker here":** plug-ins that run containers need Docker access. Read
  [Change what Starboard can access](change-what-starboard-can-access.md). Plug-ins with only styles do not.
- **A style does not change anything:** check that **High contrast** is inactive in **Display**, and that the
  plug-in is **Active**.

## Find out more

- [Add a plug-in from a zip file](add-a-plugin-from-a-zip-file.md)
- [Write a plug-in](../basics/write-a-plugin.md)
- [What a plug-in can change](../basics/what-plugins-can-change.md)
- [The plug-in collection](../basics/plugin-collection.md)
- [How Starboard keeps your server safe](../basics/how-starboard-keeps-you-safe.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
