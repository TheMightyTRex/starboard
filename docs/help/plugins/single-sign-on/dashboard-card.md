# Single sign-on: Dashboard card
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Single sign-on adds 1 card you can put on your dashboard. It starts with a band: its logo and name and a status in words. A footer says when it last changed.

## Single sign-on

Shows whether single sign-on is off, needs a name, has a name that changed, or is waiting for the provider.

- **How often it updates:** every 5 minutes while the dashboard is open. Nothing is asked while the browser tab is hidden.
- **Example:** The provider will live at your server's Tailscale name, with `https://` in front. Passkeys will be tied to this address. The provider is not in this version yet.

![The Single sign-on card in the light theme: the band with its logo and Waiting for provider, and the address](../../images/plugins/single-sign-on/dashboard-card-2-light.png)

![The Single sign-on card in the dark theme: the same band and address](../../images/plugins/single-sign-on/dashboard-card-3-dark.png)

## What the status says

| Status | Means |
|---|---|
| **Off** | Single sign-on is off. Nothing runs for it and nothing is asked of Tailscale. |
| **Needs a name** | It is on, but the Tailscale name is empty or is not a full Tailscale name. The card says what is wrong. |
| **Waiting for provider** | The name is good and kept. The provider is not in this version yet. |
| **Name changed** | The name in the settings differs from the one kept. Passkeys made at one address do not work at another. |

## Add it to your dashboard

1. Select **Edit dashboard**.
2. In **Add a card**, choose **Single sign-on (Single sign-on)**.
3. Select **Save**.

![Edit dashboard, with Single sign-on (Single sign-on) chosen in Add a card (step 2) and Save (step 3) outlined](../../images/plugins/single-sign-on/dashboard-card-1-add.png)

The plug-in must be added and active first. Read [Install](../single-sign-on/install.md).

## Find out more

- [Use and change the dashboard, in Starboard's help](../../topics/use-the-dashboard.md)
- [Settings](../single-sign-on/settings.md)
- [Problems](../single-sign-on/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->
