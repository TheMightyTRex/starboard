[Help centre](../README.md) · Your server · how-to
<!-- help: use / server -->

# Find out what each app is using

The Monitor page shows, live, how hard your server is working: its processor, memory, temperature, network and
disks. With one install option, it also lists how much processor and memory each app is using.

## Before you begin

- To list each app's use, answer Yes to **Show each app's processor and memory use?** when you run
  `./install.sh`. Run it again at any time to change your answer. Read
  [Change access with the installer](change-what-starboard-can-access.md#change-access-with-the-installer).
- Without that option, Monitor shows the whole server only.

## Steps

1. Go to **Your server**, then **Overview**, then **Monitor**. The charts start after a few seconds, and show the
   last 3 minutes.
2. Read the charts: **Processor**, **Memory**, **Processor temperature**, **Network** and **Disk activity**.

   ![System, Overview, Monitor, with the charts (step 2) outlined, with example data](../images/monitor-apps-1-charts.png)

   ![Monitor, with the Network chart (step 2) outlined, with example data](../images/monitor-apps-2-network.png)

3. Find **Apps**. It lists the 12 busiest apps, with each one's **Processor** and **Memory**.
4. Optional: select **Pause** to hold the charts still while you read them. Select **Pause** again to carry on.

   ![Monitor with the charts paused, with Pause (step 4) outlined, with example data](../images/monitor-apps-3-pause.png)

## Things to note

- Monitor reads the server only while the page is open and in view. Nothing runs when you close it.
- It reads every 2 seconds unless you change it. To read less often, go to **Settings**, then **Keep it healthy**, then **Performance**.
  Turn on **More settings**, then change **Monitor page readings**.
- With Docker access as well, the **Apps** list shows each app's name. Without it, it shows a short ID for each
  app instead. Read [Change what Starboard can access](change-what-starboard-can-access.md).
- **Processor threads** shows how busy each part of the processor is.
- To list the busiest containers and processes only when you ask, use [Find out what is using the processor](find-out-what-is-using-the-processor.md).
- **Processor temperature** appears only when the server reports one.
- To find out how much Starboard itself uses, go to **Settings**, then **Keep it healthy**, then **Performance**. Turn on **More
  settings**, then read **Starboard now**.

## If it does not work

- **No Apps list:** the per-app option is inactive. Run `./install.sh` again and answer Yes to **Show each app's
  processor and memory use?**
- **The installer says per-app use stays inactive:** this computer does not support it, so Monitor shows the whole
  server only.
- **Could not read the server:** Starboard could not take a reading. Select **Pause** twice to try again, or
  reload the page.

## Find out more

- [Make Starboard use less of your server](make-starboard-lighter.md)
- [Check free space and what is using it](check-storage.md)
- [Change what Starboard can access](change-what-starboard-can-access.md)
- [What Docker is](../basics/what-is-docker.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
