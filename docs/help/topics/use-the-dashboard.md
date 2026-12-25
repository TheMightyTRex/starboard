[Help centre](../README.md) · Everyday use · how-to
<!-- help: use / dashboard -->

# Use and change the dashboard

The dashboard is the first page after you sign in. It shows your server at a glance, as cards in one of
four layouts. You can choose another layout, add and remove cards, and change each card's size and place.

## Before you begin

- Most cards need an app with its API key, such as Jellyfin for **Now playing**. Read
  [Find an app's API key](find-an-api-key.md).

## Steps

### Change the dashboard

1. Go to **Home**, then **Dashboard**.
2. Select **Edit dashboard**. Nothing changes until you save.

   ![The dashboard with example data, with Home in the side menu (step 1) and Edit dashboard (step 2) outlined](../images/use-the-dashboard-1-edit.png)

3. Optional: in **Layout**, choose **At a glance**, **Watch and listen**, **Downloads and storage** or
   **Compact**. The cards change to that layout's own.
4. Optional: in **Add a card**, choose a card from **Add a card…**. It is added at the end, at **Half** size.
5. Optional: change a card with the controls under its band:
   - Choose its size: **Small**, **Medium**, **Half**, **Wide** or **Full width**. Some plug-in cards have a
     shorter title at a smaller size, such as **Space saved** for Picture shrinker's **Pictures: space saved**.
   - Select the up or down arrow to move it earlier or later.
   - Select **Remove** to take it off the dashboard.

   ![Edit dashboard with example data, with a card's size, arrows and Remove (step 5) outlined](../images/use-the-dashboard-3-card.png)

6. Select **Save**. Starboard confirms with **Saved at** and the time, beside **Edit dashboard**.

   ![Edit dashboard with example data, with Layout (step 3), Add a card (step 4) and Save (step 6) outlined](../images/use-the-dashboard-2-layout.png)

To start again, select **Back to the layout's own**, then **Save**. To leave without changing anything, select
**Cancel**.

### Add a plug-in's card

Some plug-ins add a card, such as Live TV. The plug-in must be added and active. Read
[Add a plug-in](add-a-plugin.md).

1. Select **Edit dashboard**.
2. In **Add a card**, choose the card. Its name ends with the plug-in's name in brackets, such as
   **Live TV (Live TV)**.
3. Select **Save**.

### Show system load as graphs or as text

**System load** shows graphs and **Load as text** shows words. You can have either one, both or neither. You add **Network traffic** and **Disk activity** the same way.

1. Select **Edit dashboard**.
2. To turn on a card, choose it in **Add a card**. A card that is already on the dashboard is not in the list.
3. To turn off a card, select **Remove** on that card.
4. Select **Save**.

Each graph is a line for the last few minutes. Under it, the numbers are written out: where it started, where it is
now, the lowest and the highest. A screen reader reads those words, so nothing depends on the picture. The line
does not move on its own.

![The System load card with example data: the processor and the memory each as a small line for the last 13 minutes, with the numbers in words under each line, the first line's words outlined](../images/use-the-dashboard-5-load-graphs.png)

The graph cards keep the last 30 minutes of readings in the page, in memory only. It asks for nothing extra: it
uses the answer the card already asks for once a minute. For the first minute after you open the dashboard it says
**Collecting readings**, because a line needs two readings. When Starboard keeps a reading every minute in
**Settings**, **General**, **Performance**, the graph starts with the last half hour at once.

A dashboard you saved before that had the text **System load** now has the graphs in its place. The text version is still there: choose **Load as text** in **Add a card**.

## The cards

- **Still to set up:** what is left to set up. Read [Finish what is still to set up](finish-setting-up.md).
- **Now playing:** what people are watching in Jellyfin.
- **Downloads:** the first few downloads, with how far along they are.
- **Coming up:** what is due in the next days. Read [Find out what is coming up](coming-up.md).
- **Recently added:** what came into your library this week.
- **Disk space** and **Transfer speed:** free space, and download speeds.
- **System load:** the processor and the memory as two small graphs of the last few minutes, with the numbers in words under each. This is the card you get unless you choose otherwise.
- **Load as text:** the same processor and memory as plain words, with no graph.
- **Network traffic** and **Disk activity:** two more graph cards, off until you add them. Each has two graphs: network in and out, and disk reads and writes.
- **VPN:** whether your VPN is connected, and its country. Without one, it says **No VPN**, with **Add a VPN**.
- **Service health:** how many apps are running, and which are not responding.
- **Requests:** what is waiting for approval. Read [Approve or decline requests](approve-requests.md).
- **Alerts:** the last few problems in the logs.
- **Quick links:** a button for each of your apps.

Each card has a grey band across the top with a logo and the card's name. A card about one app shows that app's logo,
such as Jellyfin's on **Now playing**. A plug-in's card shows the plug-in's logo, or its initials, such as **WS** for
Watch statistics. Starboard's own cards, and cards that combine several apps, show a Starboard icon.

When the card has something to say, the right of the band shows a status, such as **Nearly full** on **Disk space**. It also shows when the card was updated. A small card shows only the status's icon, so the band stays on one line. **Still
to set up** has **Go through them** at the right of its band.

![The small cards at the foot of the dashboard with example data, each with its grey band, the VPN card's band outlined](../images/use-the-dashboard-4-band.png)

## Things to note

- Your choice is saved to your account, so the dashboard is the same on each device you sign in from.
- **Still to set up** stays first while anything is left to set up, and cannot be removed. It goes by itself
  when everything is done.
- Cards update once a minute while the page is in view. A hidden tab asks for nothing.
- A plug-in's card says **Its plug-in is not active.** when you turn off the plug-in.

## Find out more

- [Finish what is still to set up](finish-setting-up.md)
- [Set up your dashboard after installing](../guides/set-up-your-dashboard.md)
- [Choose a design for the Apps page](choose-a-design.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
