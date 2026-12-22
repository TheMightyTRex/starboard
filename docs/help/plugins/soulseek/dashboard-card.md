# Soulseek: Dashboard card
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Soulseek adds 1 card you can put on your dashboard. It starts with a band: Soulseek's logo and name and a status in words. A footer says when it last changed.

## Soulseek

Shows whether slskd is signed in to Soulseek, and how many downloads and uploads are going.

- **How often it updates:** every minute while the dashboard is open. Nothing is asked while the browser tab is hidden.
- **Example:** Signed in as example_user. 2 downloads, 0 uploads.

![The Soulseek card in the light theme: the band with Soulseek's logo and Signed in, and the sentence under it](../../images/plugins/soulseek/dashboard-card-2-light.png)

## What the status says

| Status | Means |
|---|---|
| **Signed in** | slskd is signed in to Soulseek and nothing is downloading. |
| **Downloading** | At least one download is going. |
| **Not signed in** | slskd is running but Soulseek has not accepted the sign-in. Check the name and the password. |
| **Starting** | slskd is starting or not answering. It can take a minute after a start. |
| **Needs setting up** | No name or password is saved, or **I understand how Soulseek works** is off. |
| **Problem** | slskd answered with an error. The card says why. |

## Add it to your dashboard

1. Select **Edit dashboard**.
2. In **Add a card**, choose **Soulseek (Soulseek)**.
3. Select **Save**.

![Edit dashboard, with Soulseek (Soulseek) chosen in Add a card (step 2) and Save (step 3) outlined](../../images/plugins/soulseek/dashboard-card-1-add.png)

Soulseek's plug-in must be added and active first. Read [Install](../soulseek/install.md).

## Find out more

- [Use and change the dashboard, in Starboard's help](../../topics/use-the-dashboard.md)
- [Settings](../soulseek/settings.md)
- [Problems](../soulseek/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
