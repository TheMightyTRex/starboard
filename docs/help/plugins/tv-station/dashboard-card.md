# Create your own TV channel: Dashboard card
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Create your own TV channel adds 1 card you can put on your dashboard. It starts with a band: Create your own TV channel's logo and name and a status in words. A footer says when it last changed.

## What is on now

Shows each channel on air. For each one it shows the number and name. It also shows the programme on now and how far through it is, and what is next with its time. A channel being watched shows its number of viewers after its name.

- **How often it updates:** every minute while the dashboard is open and in view. Nothing is asked while the browser tab is hidden.
- **Its status:** **Running** with how many channels are playing, or **OK** and "Nothing streaming".
- **Example:** 1 Comedy (1 viewer). Test Pattern Show, Series 1, episode 2: The Middle, 20:30 to 21:00. Next: Colour Bars, 21:00
- **With no channels yet:** it says to add one in **Settings**, then **Watch and listen**, then **Create your own TV channel**, then **Channels**, with **Needs setting up**.
- **With a problem:** **Warning**, and a sentence saying what to do, such as opening the plug-in's web page once.

The card works out what is on from the schedule, as the guide does. It starts no stream and asks Jellyfin nothing.

## Add it

1. On your dashboard, select **Edit dashboard**.
2. In **Add a card**, choose **What is on now (Create your own TV channel)**.
3. Select **Save**.
4. To change its size, choose a size on the card while you edit, then select **Save**. Small shows the title **On now**.

![Edit dashboard, with What is on now (Create your own TV channel) chosen in Add a card (step 2) and Save (step 3) outlined](../../images/plugins/tv-station/dashboard-card-1-add.png)

![The What is on now card in the light theme: the band with Create your own TV channel's logo and 1 channel playing, the programme on now with its progress, and what is next](../../images/plugins/tv-station/dashboard-card-2-light.png)

![The What is on now card in the dark theme: the same band, programme and next programme](../../images/plugins/tv-station/dashboard-card-3-dark.png)

## Find out more

- [Settings](../tv-station/settings.md)
- [Use and change the dashboard, in Starboard's help](../../topics/use-the-dashboard.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
