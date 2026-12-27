[Help centre](../README.md) · Alerts · how-to
<!-- help: use / alerts -->

# Turn on alerts

Starboard can send a message to your phone when an app stops answering or a disk has a problem or fills up. It can
also tell you when a download is stuck, a backup fails or a certificate runs out. Alerts are inactive until you turn
on watching.

## Before you begin

Choose where alerts go. Starboard can send them to one of these:

- **ntfy:** a free phone app that receives messages. Install ntfy on your phone and subscribe to a topic. A
  topic is a name; choose a long one that nobody could guess.
- **Gotify:** a message server you run yourself. You need its address and an application token from Gotify.
- **A webhook:** any service that accepts a message sent as JSON. Starboard sends a title, a message, a level
  and the source.

## Steps

### Choose where alerts go

1. Go to **Settings**, then **Display and alerts**, then **Alerts**.
2. Under **Where alerts go**, in **Send alerts to**, choose **ntfy**, **Gotify** or **A webhook (JSON)**.
3. In **Address**, enter the full address. For ntfy, that is the topic's address, such as
   `https://ntfy.sh/` followed by your topic's name.
4. In **Token**, paste the token if you have one. Gotify needs an application token. For ntfy and webhooks it
   is optional.
   - With a token, a webhook post also carries `X-Starboard-Timestamp` and `X-Starboard-Signature`.
   - The signature is `t=<time>,v1=<HMAC-SHA256>`, the HMAC of the time, a full stop and the body, keyed with the token.
   - A receiver that checks it should refuse a time more than 5 minutes old.
5. Select **Save where alerts go**. Starboard shows the time it saved, such as "Saved at 16:31".
6. Select **Send a test alert**. Starboard shows "Test alert sent. Check that it arrived."

   ![Settings, Display and alerts, Alerts, Where alerts go, with Send alerts to (step 2), Save where alerts go (step 5) and Send a test alert (step 6) outlined, with example data](../images/activate-alerts-1-where.png)

7. Check your phone. The test message says that alerts from Starboard reach you there.

### Turn on watching

The rest of the Alerts page is under **More settings**.

1. On the same page, turn on **More settings**.
2. Under **Watching**, turn on **Watch in the background**. Starboard now checks your apps with no page open.
3. In **How often**, choose how often it checks. **Every 5 minutes** is plenty for a home server.

   ![Settings, Display and alerts, Alerts, Watching, with Watch in the background (step 2) and How often (step 3) outlined, with example data](../images/activate-alerts-2-watching.png)

### Choose what to alert on

Under **What to alert on**, each alert is active unless you turn it off. Each change applies at once.

![Settings, Display and alerts, Alerts, What to alert on, the list of alerts that can be active or inactive, with example data](../images/activate-alerts-3-what.png)

- **An app stops answering:** after two checks in a row, so a restart does not alert. Another message comes
  when it answers again.
- **A disk reports a problem:** from Disk health, when a disk fails its health check or counts damaged areas.
  Read [Check your disks' health](check-disk-health.md).
- **A folder gets full:** choose **At 80%**, **At 85%**, **At 90%**, **At 95%** or **Off**, for the folders on
  System, Storage. Read [Check free space and what is using it](check-storage.md).
- **A download needs attention:** when it has needed attention for 30 minutes.
- **The server backup fails:** from Settings, Keep it healthy, Backups. Read
  [Back up the whole server](back-up-the-server.md).
- **A certificate runs out soon:** for apps with an outside `https://` address. Choose **7 days before**,
  **14 days before**, **30 days before** or **Off**. Starboard checks once a day.

### Choose what to alert on for the server itself

Under **The server itself**, each alert is off until you turn it on. Each has a limit and a time, so a
short spike never alerts. An alert fires only when the value stays at or over the limit for the whole time.

![Settings, Display and alerts, Alerts, The server itself, with The processor is too hot, its switch, limit and time outlined, with example data](../images/activate-alerts-4-server.png)

- **The processor is too hot:** its temperature, from 60 to 100 °C.
- **The processor is too busy:** how busy it is, from 70% to 100%.
- **Memory is nearly full:** the memory in use, from 70% to 95%.
- **A folder is nearly full for a long time:** any folder on System, Storage, from 80% to 98%. For one that
  alerts at once, use **A folder gets full** in the same list.
- **The disks are working hard:** all disks together, reading and writing, from 50 to 1,000 MB/s.
- **The outside address changes:** Every 10 minutes, Starboard checks the address that the No-IP updater and each
  VPN show to the internet. It says when one is not the one it showed before. The alert never says the address,
  and Starboard sends nothing to any other server.
- **A container stops with an error:** one list from Docker a minute. A container that you stopped on purpose,
  or that rests when not in use, does not raise an alert. Another message comes when it runs again.

The time can be 1, 5, 10, 15 or 30 minutes, or 1 or 2 hours. These work without **Watch in the background**.
While none is active, nothing runs. With every reading on, it costs about 2 milliseconds of processor a
minute.

## Things to note

- Each alert is sent once, and again only after the problem has cleared and come back.
- Starboard keeps the token on the server and never shows it again. To keep the saved token when you change the
  address, leave **Token** empty.
- Watching also keeps each app's uptime history, shown in the app's details.
- Watching costs little. Read [Make Starboard use less of your server](make-starboard-lighter.md#background-work).
- Anyone who knows your ntfy topic's name can read its messages, so keep the name long and private.
- An API key can never change where alerts go. Only someone signed in to Starboard can.

## If it does not work

- **Not sent** and a message: Starboard could not reach the address. Check the address and token, select
  **Save where alerts go**, then send another test.
- **No alerts arrive, but the test works:** check that **Watch in the background** is active, under
  **More settings**. Then check the alert you want is active under **What to alert on**.
- **A disk or folder alert never comes:** Disk health or the Storage folders may not be set up. Read
  [Check your disks' health](check-disk-health.md) and [Check free space and what is using it](check-storage.md).
- **A server alert never comes:** it needs the value to stay at or over the limit for the whole time. Choose a
  lower limit or a shorter time. For the container alert, Starboard needs access to Docker.

## Find out more

- [Get a weekly summary](weekly-summary.md)
- [Get told when something goes wrong](../guides/get-told-when-something-goes-wrong.md)
- [An app shows as not responding](app-not-responding.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
